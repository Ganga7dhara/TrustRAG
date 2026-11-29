
"""FastAPI endpoints for TrustRAG retrieval research evaluation."""

from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database.db import get_document, get_chunks

from evaluation.dataset import load_dataset
from evaluation.evidence_review import get_document_evidence
from evaluation.evidence_labels import save_evidence_labels
from evaluation.retrieval_evaluator import compare_retrievers
from evaluation.retrieval_diagnostics import inspect_rankings
from evaluation.ablation_study import run_ablation_study
from evaluation.aggregate_metrics import calculate_aggregate_metrics
from evaluation.experiment_export import export_ablation_results

from retrieval.bm25 import BM25Retriever
from retrieval.fusion import reciprocal_rank_fusion
from retrieval.reranker import rerank_results

from indexing.faiss_store import search_faiss_index


# ==========================================
# 1. ROUTER CONFIGURATION
# ==========================================

router = APIRouter(
    prefix="/evaluation",
    tags=["Retrieval Research Evaluation"],
)


# ==========================================
# 2. REQUEST MODELS
# ==========================================

class EvidenceLabelsRequest(BaseModel):
    document_id: str
    question_id: str
    relevant_chunk_ids: list[int]
    reviewer_id: str = Field(min_length=1)
    verified: bool = False


class RetrievalRunRequest(BaseModel):
    document_id: str
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
    )


# ==========================================
# 3. DOCUMENT HELPERS
# ==========================================

def load_document_chunks(document_id):
    try:
        safe_id = str(UUID(document_id))

    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid document ID",
        )

    if get_document(safe_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    return safe_id, get_chunks(safe_id)


def find_chunk_rank(results, chunk_id):
    """Return the 1-based rank of a chunk, or None."""

    for rank, result in enumerate(results, start=1):
        if result["chunk_id"] == chunk_id:
            return rank

    return None


def build_relevance_trace(relevant_ids, stages):
    """
    Track each relevant chunk through retrieval,
    fusion, and reranking stages.
    """

    trace = []

    for chunk_id in sorted(set(relevant_ids)):
        positions = {
            stage_name: find_chunk_rank(
                stage_results,
                chunk_id,
            )
            for stage_name, stage_results in stages.items()
        }

        trace.append({
            "chunk_id": chunk_id,
            "positions": positions,
            "retrieved_in_final_top_k": (
                positions["hybrid_top_k"] is not None
            ),
        })

    return trace


# ==========================================
# 4. EVIDENCE INSPECTION
# ==========================================

@router.get("/evidence/{document_id}")
def inspect_evidence(document_id: str):

    try:
        return {
            "status": "success",
            **get_document_evidence(document_id),
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error


# ==========================================
# 5. HUMAN EVIDENCE LABELING
# ==========================================

@router.post("/evidence/labels")
def submit_evidence_labels(
    request: EvidenceLabelsRequest
):

    try:
        question = save_evidence_labels(
            document_id=request.document_id,
            question_id=request.question_id,
            relevant_chunk_ids=request.relevant_chunk_ids,
            reviewer_id=request.reviewer_id,
            verified=request.verified,
        )

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    return {
        "status": "success",
        "question": question,
    }


# ==========================================
# 6. RETRIEVAL EVALUATION + DIAGNOSTICS
# ==========================================

@router.post("/retrieval/run")
def run_retrieval_evaluation(
    request: RetrievalRunRequest
):

    document_id, chunks = load_document_chunks(
        request.document_id
    )

    # Load evaluation dataset
    try:
        dataset = load_dataset(document_id)

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error

    # Evaluate only questions with verified labels
    verified_questions = [
        question
        for question in dataset["questions"]
        if question.get("verified") is True
        and question.get("relevant_chunk_ids")
    ]

    if not verified_questions:
        raise HTTPException(
            status_code=400,
            detail=(
                "No verified questions with "
                "relevant chunk labels"
            ),
        )

    available_chunk_ids = {
        chunk["chunk_id"]
        for chunk in chunks
    }

    results = []

    # Build BM25 retriever once per document
    bm25_retriever = BM25Retriever(chunks)

    for question in verified_questions:

        query = question["query"]
        relevant_ids = question["relevant_chunk_ids"]

        # Validate ground-truth chunk IDs
        invalid_ids = (
            set(relevant_ids) - available_chunk_ids
        )

        if invalid_ids:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Dataset contains chunk IDs "
                    "missing from the document: "
                    f"{sorted(invalid_ids)}"
                ),
            )

        # --------------------------------------
        # A. BM25 BASELINE
        # --------------------------------------

        bm25_results = bm25_retriever.search(
            query,
            request.top_k,
        )

        # --------------------------------------
        # B. DENSE BASELINE
        # --------------------------------------

        try:
            dense_results = search_faiss_index(
                document_id,
                query,
                chunks,
                request.top_k,
            )

            # ----------------------------------
            # C. HYBRID CANDIDATE RETRIEVAL
            # ----------------------------------

            candidate_count = min(
                len(chunks),
                max(request.top_k * 3, 10),
            )

            bm25_candidates = bm25_retriever.search(
                query,
                candidate_count,
            )

            dense_candidates = search_faiss_index(
                document_id,
                query,
                chunks,
                candidate_count,
            )

        except (FileNotFoundError, ValueError) as error:
            raise HTTPException(
                status_code=409,
                detail=str(error),
            ) from error

        # --------------------------------------
        # D. RECIPROCAL RANK FUSION
        # --------------------------------------

        fused_results = reciprocal_rank_fusion(
            bm25_candidates,
            dense_candidates,
            top_k=candidate_count,
        )

        rrf_top_k = fused_results[:request.top_k]

        # --------------------------------------
        # E. CROSS-ENCODER RERANKING
        # --------------------------------------

        # Keep the full reranked candidate list
        # for diagnostics. The final top-k is
        # identical to the existing pipeline.

        reranked_candidates = rerank_results(
            query,
            fused_results,
            top_k=candidate_count,
        )

        hybrid_results = reranked_candidates[
            :request.top_k
        ]

        # --------------------------------------
        # F. RETRIEVAL METRICS
        # --------------------------------------

        comparison = compare_retrievers(
            bm25_results=bm25_results,
            dense_results=dense_results,
            hybrid_results=hybrid_results,
            relevant_chunk_ids=relevant_ids,
            k=request.top_k,
        )

        # --------------------------------------
        # G. TOP-K RANKING DIAGNOSTICS
        # --------------------------------------

        diagnostics = inspect_rankings(
            bm25_results=bm25_results,
            dense_results=dense_results,
            fused_results=rrf_top_k,
            hybrid_results=hybrid_results,
            relevant_chunk_ids=relevant_ids,
        )

        # --------------------------------------
        # H. CANDIDATE STAGE DIAGNOSTICS
        # --------------------------------------

        stages = {
            "bm25_top_k": bm25_results,
            "dense_top_k": dense_results,
            "bm25_candidates": bm25_candidates,
            "dense_candidates": dense_candidates,
            "rrf_candidates": fused_results,
            "rrf_top_k": rrf_top_k,
            "reranked_candidates": reranked_candidates,
            "hybrid_top_k": hybrid_results,
        }

        relevance_trace = build_relevance_trace(
            relevant_ids,
            stages,
        )

        # --------------------------------------
        # I. STORE QUESTION RESULTS
        # --------------------------------------

        results.append({
            "question_id": question["question_id"],
            "query": query,
            "relevant_chunk_ids": relevant_ids,
            "comparison": comparison,
            "diagnostics": diagnostics,
            "candidate_diagnostics": {
                "candidate_count": candidate_count,
                "bm25_candidate_ids": [
                    item["chunk_id"]
                    for item in bm25_candidates
                ],
                "dense_candidate_ids": [
                    item["chunk_id"]
                    for item in dense_candidates
                ],
                "rrf_candidate_ids": [
                    item["chunk_id"]
                    for item in fused_results
                ],
                "reranked_candidate_ids": [
                    item["chunk_id"]
                    for item in reranked_candidates
                ],
                "relevant_chunk_trace": relevance_trace,
            },
        })

    # ==========================================
    # 7. FINAL RESPONSE
    # ==========================================

    return {
        "status": "success",
        "document_id": document_id,
        "top_k": request.top_k,
        "questions_evaluated": len(results),
        "hybrid_configuration": (
            "BM25 + Dense + RRF + Cross-Encoder"
        ),
        "diagnostics_enabled": True,
        "results": results,
        "note": (
            "Retrieval metrics and ranking diagnostics "
            "use human-verified chunk relevance labels. "
            "The results are per-question measurements, "
            "not aggregate research conclusions."
        ),
    }
# ==========================================
# RETRIEVAL ABLATION STUDY
# ==========================================

@router.post("/retrieval/ablation")
def run_retrieval_ablation(request: RetrievalRunRequest):

    document_id, chunks = load_document_chunks(
        request.document_id
    )

    try:
        dataset = load_dataset(document_id)
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    verified_questions = [
        question
        for question in dataset["questions"]
        if question.get("verified") is True
        and question.get("relevant_chunk_ids")
    ]

    if not verified_questions:
        raise HTTPException(
            status_code=400,
            detail="No verified questions with relevance labels"
        )

    available_ids = {
        chunk["chunk_id"] for chunk in chunks
    }

    results = []

    for question in verified_questions:
        relevant_ids = question["relevant_chunk_ids"]

        if not set(relevant_ids).issubset(available_ids):
            raise HTTPException(
                status_code=409,
                detail="Dataset contains invalid chunk IDs"
            )

        try:
            result = run_ablation_study(
                document_id=document_id,
                query=question["query"],
                chunks=chunks,
                relevant_chunk_ids=relevant_ids,
                top_k=request.top_k
            )
        except (FileNotFoundError, ValueError) as error:
            raise HTTPException(
                status_code=409,
                detail=str(error)
            ) from error

        results.append({
            "question_id": question["question_id"],
            **result
        })

    aggregate_metrics = calculate_aggregate_metrics(results)

    return {
        "status": "success",
        "document_id": document_id,
        "questions_evaluated": len(results),
        "top_k": request.top_k,
        "results": results,
        "aggregate_metrics": aggregate_metrics,
        "note": (
            "Ablation results use verified relevance labels. "
            "Multiple questions and documents are required "
            "for reliable research conclusions."
        )
    }

# ==========================================
# RETRIEVAL ABLATION CSV EXPORT
# ==========================================

@router.post("/retrieval/ablation/export")
def export_retrieval_ablation(request: RetrievalRunRequest):
    """Evaluate verified questions and export question/aggregate CSV files."""

    # Reuse the existing evaluation endpoint logic to keep metrics consistent.
    evaluation = run_retrieval_ablation(request)

    try:
        export = export_ablation_results(
            document_id=evaluation["document_id"],
            evaluation_results=evaluation["results"],
            aggregate_metrics=evaluation["aggregate_metrics"],
        )
    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error
    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to write research CSV export files",
        ) from error

    return {
        **export,
        "note": (
            "CSV files are saved on the backend server, not downloaded "
            "automatically to the browser. Results reflect the currently "
            "verified questions and do not establish research conclusions."
        ),
    }
