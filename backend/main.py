from uuid import uuid4, UUID
from contextlib import asynccontextmanager
import time

import requests

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException
)

from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ==========================================
# DOCUMENT PROCESSING
# ==========================================

from document_processing.pdf_parser import extract_pdf_text
from document_processing.chunker import create_chunks

# ==========================================
# DATABASE
# ==========================================

from database.db import (
    initialize_database,
    save_document,
    get_document,
    get_chunks,
    get_connection
)

# ==========================================
# FAISS INDEXING
# ==========================================

from indexing.faiss_store import (
    build_faiss_index,
    search_faiss_index,
    get_index_path
)

# ==========================================
# RETRIEVAL
# ==========================================

from retrieval.bm25 import BM25Retriever
from retrieval.fusion import reciprocal_rank_fusion
from retrieval.reranker import rerank_results
from adaptive_retrieval.strategy import analyze_query

# ==========================================
# CONVERSATIONAL MEMORY
# ==========================================

from conversation_memory.memory import (
    initialize_memory_tables,
    create_conversation,
    save_message,
    get_history,
    get_relevant_memory,
    resolve_contextual_query,
    clear_conversation
)

# ==========================================
# LLM GENERATION
# ==========================================

from llm.generator import generate_answer

# ==========================================
# HALLUCINATION VERIFICATION
# ==========================================

from verification.evidence_checker import verify_answer

# ==========================================
# CONFIDENCE ASSESSMENT
# ==========================================

from confidence.confidence_scorer import calculate_confidence

# ==========================================
# RESEARCH EVALUATION
# ==========================================

from evaluation.evaluator import evaluate_systems

from evaluation.dataset import (
    create_dataset,
    load_dataset
)

from evaluation.research_runs import run_and_save_research_experiment
from evaluation.results_export import export_results
from evaluation.human_review import (
    save_human_review, list_human_reviews, correct_human_review
)
from evaluation.research_metrics import compare_research_systems
from evaluation.retrieval_api import router as retrieval_evaluation_router

# Configurable PDF storage (Windows and Linux)
from storage.pdf_storage import (
    MAX_UPLOAD_SIZE,
    ensure_upload_directory,
    get_pdf_path,
    validate_pdf_filename,
    validate_pdf_signature,
)


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

# Upload paths and limits are managed by storage.pdf_storage.


# ==========================================
# 2. APPLICATION STARTUP
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    ensure_upload_directory()
    initialize_database()
    initialize_memory_tables()

    yield


app = FastAPI(
    title="TrustRAG Research API",
    description=(
        "Context-Aware Hallucination Reduction "
        "Using Hybrid Retrieval-Augmented Systems"
    ),
    version="2.3.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Register retrieval evaluation API endpoints
app.include_router(retrieval_evaluation_router)

# ==========================================
# 3. REQUEST MODELS
# ==========================================

class SearchRequest(BaseModel):

    document_id: str
    query: str

    top_k: int = Field(
        default=5,
        ge=1,
        le=20
    )


class MessageRequest(BaseModel):

    conversation_id: str
    role: str
    content: str


class MemorySearchRequest(BaseModel):

    conversation_id: str
    query: str

    top_k: int = Field(
        default=3,
        ge=1,
        le=10
    )


class ContextualSearchRequest(BaseModel):

    document_id: str
    conversation_id: str
    query: str

    top_k: int = Field(
        default=5,
        ge=1,
        le=20
    )


class ChatRequest(BaseModel):

    document_id: str
    conversation_id: str

    query: str = Field(min_length=1)

    top_k: int = Field(
        default=3,
        ge=1,
        le=5
    )


class EvaluationRequest(BaseModel):

    document_id: str

    questions: list[str] = Field(
        min_length=1,
        max_length=10
    )

    top_k: int = Field(
        default=3,
        ge=1,
        le=5
    )


class ResearchRunRequest(BaseModel):
    document_id: str
    top_k: int = Field(default=3, ge=1, le=5)


class DatasetQuestion(BaseModel):

    query: str = Field(min_length=1)

    reference_answer: str = Field(min_length=1)

    supporting_pages: list[int] = Field(
        default_factory=list
    )


class DatasetCreateRequest(BaseModel):

    document_id: str

    questions: list[DatasetQuestion] = Field(
        min_length=1,
        max_length=100
    )


class HumanReviewRequest(BaseModel):
    document_id: str
    run_id: str = Field(min_length=1)
    question_id: str = Field(min_length=1)
    system: str
    correctness_label: str
    evidence_label: str = "not_assessed"
    reviewer_notes: str = ""
    reviewer_id: str = Field(min_length=1)
    ground_truth_confirmed: bool = False


class HumanReviewCorrectionRequest(BaseModel):
    document_id: str
    run_id: str = Field(min_length=1)
    question_id: str = Field(min_length=1)
    system: str
    review_id: str = Field(min_length=1)
    correctness_label: str
    evidence_label: str
    reviewer_notes: str = ""
    reviewer_id: str = Field(min_length=1)
    correction_reason: str = Field(min_length=10)
    ground_truth_confirmed: bool = False


# ==========================================
# 4. COMMON HELPER FUNCTIONS
# ==========================================

def elapsed_ms(start):

    return round(
        (time.perf_counter() - start) * 1000,
        2
    )


def validate_query(query):

    if not query.strip():

        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty"
        )


def validate_document_id(document_id):

    try:

        return str(UUID(document_id))

    except (
        ValueError,
        TypeError,
        AttributeError
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid document ID"
        )


def validate_conversation_id(conversation_id):

    try:

        safe_id = str(UUID(conversation_id))

    except (
        ValueError,
        TypeError,
        AttributeError
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID"
        )

    with get_connection() as connection:

        exists = connection.execute(
            """
            SELECT 1
            FROM conversations
            WHERE conversation_id = ?
            """,
            (safe_id,)
        ).fetchone()

    if not exists:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return safe_id


def get_stored_chunks(document_id):

    safe_id = validate_document_id(document_id)

    if get_document(safe_id) is None:

        raise HTTPException(
            status_code=404,
            detail="Document not found in SQLite"
        )

    return safe_id, get_chunks(safe_id)


# ==========================================
# 5. RETRIEVAL HELPER FUNCTIONS
# ==========================================

def run_dense_retrieval(
    document_id,
    query,
    chunks,
    top_k
):

    if not chunks:
        return []

    try:

        return search_faiss_index(
            document_id,
            query,
            chunks,
            top_k
        )

    except (
        FileNotFoundError,
        ValueError
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


def run_hybrid_retrieval(
    document_id,
    query,
    chunks,
    top_k
):

    if not chunks:
        return []

    candidate_count = min(
        len(chunks),
        max(top_k * 3, 10)
    )

    bm25_results = BM25Retriever(
        chunks
    ).search(
        query,
        candidate_count
    )

    dense_results = run_dense_retrieval(
        document_id,
        query,
        chunks,
        candidate_count
    )

    fused_results = reciprocal_rank_fusion(
        bm25_results,
        dense_results,
        top_k=candidate_count
    )

    return rerank_results(
        query,
        fused_results,
        top_k=top_k
    )


def run_adaptive_retrieval(
    document_id,
    query,
    chunks,
    top_k
):
    """
    Adaptive retrieval with CrossEncoder reranking.

    Supports:
    - BM25
    - Dense (FAISS)
    - Hybrid (BM25 + FAISS + RRF)

    All strategies return reranked evidence.
    """

    analysis = analyze_query(query)
    strategy = analysis["strategy"]

    if not chunks:
        return analysis, []

    candidate_count = min(
        len(chunks),
        max(top_k * 3, 10)
    )

    if strategy == "bm25":

        candidates = BM25Retriever(
            chunks
        ).search(
            query,
            candidate_count
        )

        results = rerank_results(
            query,
            candidates,
            top_k=top_k
        )

    elif strategy == "dense":

        candidates = run_dense_retrieval(
            document_id,
            query,
            chunks,
            candidate_count
        )

        results = rerank_results(
            query,
            candidates,
            top_k=top_k
        )

    elif strategy == "hybrid":

        # Hybrid retrieval already performs
        # fusion and CrossEncoder reranking.
        results = run_hybrid_retrieval(
            document_id,
            query,
            chunks,
            top_k
        )

    else:

        raise HTTPException(
            status_code=500,
            detail="Unsupported retrieval strategy"
        )

    return analysis, results


# ==========================================
# 6. SHARED CHAT PIPELINE
# ==========================================

def execute_chat_pipeline(request):

    validate_query(request.query)

    conversation_id = validate_conversation_id(
        request.conversation_id
    )

    document_id, chunks = get_stored_chunks(
        request.document_id
    )

    relevant_memory = get_relevant_memory(
        conversation_id,
        request.query,
        top_k=3
    )

    resolved_query = resolve_contextual_query(
        conversation_id,
        request.query
    )

    analysis, results = run_adaptive_retrieval(
        document_id,
        resolved_query,
        chunks,
        request.top_k
    )

    evidence = results[:3]

    generated = generate_answer(
        resolved_query,
        evidence
    )

    return {
        "document_id": document_id,
        "conversation_id": conversation_id,
        "original_query": request.query,
        "resolved_query": resolved_query,
        "selected_strategy": analysis["strategy"],
        "selection_reason": analysis["reason"],
        "relevant_memory": relevant_memory,
        "model": generated["model"],
        "answer": generated["answer"],
        "sources": generated["sources"],
        "retrieved_chunks": len(results),
        "_evidence": evidence
    }


def save_chat_exchange(result):

    save_message(
        result["conversation_id"],
        "user",
        result["original_query"]
    )

    save_message(
        result["conversation_id"],
        "assistant",
        result["answer"]
    )


def public_chat_result(result):

    return {
        key: value
        for key, value in result.items()
        if not key.startswith("_")
    }


def raise_llm_error(error):

    if isinstance(
        error,
        requests.exceptions.Timeout
    ):

        raise HTTPException(
            status_code=504,
            detail="Ollama request timed out"
        ) from error

    if isinstance(
        error,
        requests.exceptions.ConnectionError
    ):

        raise HTTPException(
            status_code=503,
            detail="Cannot connect to local Ollama"
        ) from error

    raise HTTPException(
        status_code=502,
        detail=(
            "LLM processing failed: "
            f"{type(error).__name__}"
        )
    ) from error


# ==========================================
# 7. HOME AND HEALTH
# ==========================================

@app.get("/")
def home():

    return {
        "project": "TrustRAG",
        "status": "running",
        "version": "2.3.0"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "TrustRAG API",
        "module": (
            "Hybrid RAG, Conversational Memory, "
            "Claim Verification, Confidence "
            "Assessment and Research Evaluation"
        )
    }


# ==========================================
# 8. DOCUMENT UPLOAD
# ==========================================

@app.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...)
):

    try:
        validate_pdf_filename(file.filename)
    except ValueError as error:
        await file.close()
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    document_id = str(uuid4())

    file_path = get_pdf_path(document_id)

    index_path = get_index_path(document_id)

    try:

        file_size = 0

        with file_path.open("wb") as output:

            while True:

                data = await file.read(
                    1024 * 1024
                )

                if not data:
                    break

                file_size += len(data)

                if file_size > MAX_UPLOAD_SIZE:

                    raise HTTPException(
                        status_code=413,
                        detail="PDF exceeds the 10 MB limit"
                    )

                output.write(data)

        try:
            validate_pdf_signature(file_path)
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error),
            ) from error

        pages = extract_pdf_text(
            str(file_path)
        )

        chunks = create_chunks(
            pages,
            chunk_size=150,
            overlap=30
        )

        if not chunks:

            raise HTTPException(
                status_code=422,
                detail="No searchable text found in PDF"
            )

        build_faiss_index(
            document_id,
            chunks
        )

        save_document(
            document_id,
            file.filename,
            pages,
            chunks
        )

        return {
            "status": "success",
            "document_id": document_id,
            "filename": file.filename,
            "total_pages": len(pages),
            "total_chunks": len(chunks),
            "index_status": "ready"
        }

    except HTTPException:

        file_path.unlink(missing_ok=True)
        index_path.unlink(missing_ok=True)

        raise

    except Exception as error:

        file_path.unlink(missing_ok=True)
        index_path.unlink(missing_ok=True)

        with get_connection() as connection:

            connection.execute(
                """
                DELETE FROM chunks
                WHERE document_id = ?
                """,
                (document_id,)
            )

            connection.execute(
                """
                DELETE FROM documents
                WHERE document_id = ?
                """,
                (document_id,)
            )

        raise HTTPException(
            status_code=500,
            detail=(
                "Document indexing failed: "
                f"{type(error).__name__}"
            )
        ) from error

    finally:

        await file.close()


# ==========================================
# 9. RETRIEVAL ENDPOINTS
# ==========================================

@app.post("/retrieval/bm25")
def search_bm25(request: SearchRequest):

    start = time.perf_counter()

    validate_query(request.query)

    document_id, chunks = get_stored_chunks(
        request.document_id
    )

    results = BM25Retriever(
        chunks
    ).search(
        request.query,
        request.top_k
    )

    return {
        "status": "success",
        "document_id": document_id,
        "retrieval_method": "BM25",
        "query": request.query,
        "total_chunks": len(chunks),
        "results_count": len(results),
        "results": results,
        "processing_time_ms": elapsed_ms(start)
    }


@app.post("/retrieval/dense")
def search_dense(request: SearchRequest):

    start = time.perf_counter()

    validate_query(request.query)

    document_id, chunks = get_stored_chunks(
        request.document_id
    )

    results = run_dense_retrieval(
        document_id,
        request.query,
        chunks,
        request.top_k
    )

    return {
        "status": "success",
        "document_id": document_id,
        "retrieval_method": "FAISS Dense",
        "query": request.query,
        "total_chunks": len(chunks),
        "results_count": len(results),
        "results": results,
        "processing_time_ms": elapsed_ms(start)
    }


@app.post("/retrieval/hybrid")
def search_hybrid(request: SearchRequest):

    start = time.perf_counter()

    validate_query(request.query)

    document_id, chunks = get_stored_chunks(
        request.document_id
    )

    results = run_hybrid_retrieval(
        document_id,
        request.query,
        chunks,
        request.top_k
    )

    return {
        "status": "success",
        "document_id": document_id,
        "retrieval_method": "Hybrid BM25 + FAISS",
        "fusion_method": "Reciprocal Rank Fusion",
        "reranking_method": "Cross-Encoder",
        "query": request.query,
        "total_chunks": len(chunks),
        "results_count": len(results),
        "results": results,
        "processing_time_ms": elapsed_ms(start)
    }


@app.post("/retrieval/adaptive")
def search_adaptive(request: SearchRequest):

    start = time.perf_counter()

    validate_query(request.query)

    document_id, chunks = get_stored_chunks(
        request.document_id
    )

    analysis, results = run_adaptive_retrieval(
        document_id,
        request.query,
        chunks,
        request.top_k
    )

    return {
        "status": "success",
        "document_id": document_id,
        "query": request.query,
        "selected_strategy": analysis["strategy"],
        "selection_reason": analysis["reason"],
        "total_chunks": len(chunks),
        "results_count": len(results),
        "results": results,
        "processing_time_ms": elapsed_ms(start)
    }


# ==========================================
# 10. CONVERSATION ENDPOINTS
# ==========================================

@app.post("/conversations")
def start_conversation():

    conversation_id = create_conversation()

    return {
        "status": "success",
        "conversation_id": conversation_id,
        "message": "Conversation created successfully"
    }


@app.post("/conversations/messages")
def add_conversation_message(
    request: MessageRequest
):

    conversation_id = validate_conversation_id(
        request.conversation_id
    )

    if request.role not in (
        "user",
        "assistant"
    ):

        raise HTTPException(
            status_code=400,
            detail="Role must be user or assistant"
        )

    if not request.content.strip():

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    save_message(
        conversation_id,
        request.role,
        request.content
    )

    return {
        "status": "success",
        "conversation_id": conversation_id,
        "role": request.role,
        "message": "Message saved successfully"
    }


@app.get(
    "/conversations/{conversation_id}/history"
)
def conversation_history(
    conversation_id: str
):

    conversation_id = validate_conversation_id(
        conversation_id
    )

    history = get_history(conversation_id)

    return {
        "status": "success",
        "conversation_id": conversation_id,
        "total_messages": len(history),
        "messages": history
    }


@app.post("/conversations/memory/search")
def search_conversation_memory(
    request: MemorySearchRequest
):

    conversation_id = validate_conversation_id(
        request.conversation_id
    )

    validate_query(request.query)

    results = get_relevant_memory(
        conversation_id,
        request.query,
        request.top_k
    )

    resolved_query = resolve_contextual_query(
        conversation_id,
        request.query
    )

    return {
        "status": "success",
        "conversation_id": conversation_id,
        "original_query": request.query,
        "resolved_query": resolved_query,
        "relevant_memory": results
    }


@app.delete(
    "/conversations/{conversation_id}/history"
)
def delete_conversation_history(
    conversation_id: str
):

    conversation_id = validate_conversation_id(
        conversation_id
    )

    clear_conversation(conversation_id)

    return {
        "status": "success",
        "conversation_id": conversation_id,
        "message": "Conversation history cleared"
    }


# ==========================================
# 11. CONTEXT-AWARE RETRIEVAL
# ==========================================

@app.post("/retrieval/contextual")
def search_contextual(
    request: ContextualSearchRequest
):

    start = time.perf_counter()

    validate_query(request.query)

    conversation_id = validate_conversation_id(
        request.conversation_id
    )

    document_id, chunks = get_stored_chunks(
        request.document_id
    )

    relevant_memory = get_relevant_memory(
        conversation_id,
        request.query,
        top_k=3
    )

    resolved_query = resolve_contextual_query(
        conversation_id,
        request.query
    )

    analysis, results = run_adaptive_retrieval(
        document_id,
        resolved_query,
        chunks,
        request.top_k
    )

    save_message(
        conversation_id,
        "user",
        request.query
    )

    return {
        "status": "success",
        "document_id": document_id,
        "conversation_id": conversation_id,
        "original_query": request.query,
        "resolved_query": resolved_query,
        "selected_strategy": analysis["strategy"],
        "selection_reason": analysis["reason"],
        "relevant_memory": relevant_memory,
        "total_chunks": len(chunks),
        "results_count": len(results),
        "results": results,
        "processing_time_ms": elapsed_ms(start)
    }


# ==========================================
# 12. CHAT ENDPOINTS
# ==========================================

@app.post("/chat/ask")
def chat_ask(request: ChatRequest):

    start = time.perf_counter()

    try:

        result = execute_chat_pipeline(request)

    except HTTPException:
        raise

    except (
        requests.exceptions.RequestException,
        ValueError
    ) as error:

        raise_llm_error(error)

    save_chat_exchange(result)

    return {
        "status": "success",
        **public_chat_result(result),
        "processing_time_ms": elapsed_ms(start)
    }


@app.post("/chat/verify")
def chat_verify(request: ChatRequest):

    start = time.perf_counter()

    try:

        result = execute_chat_pipeline(request)

        verification = verify_answer(
            result["answer"],
            result["_evidence"]
        )

    except HTTPException:
        raise

    except (
        requests.exceptions.RequestException,
        ValueError
    ) as error:

        raise_llm_error(error)

    save_chat_exchange(result)

    return {
        "status": "success",
        **public_chat_result(result),
        "verification": verification,
        "processing_time_ms": elapsed_ms(start)
    }


@app.post("/chat/analyze")
def chat_analyze(request: ChatRequest):

    start = time.perf_counter()

    try:

        result = execute_chat_pipeline(request)

        verification = verify_answer(
            result["answer"],
            result["_evidence"]
        )

        confidence = calculate_confidence(
            query=result["resolved_query"],
            evidence=result["_evidence"],
            verification=verification,
            sources=result["sources"]
        )

    except HTTPException:
        raise

    except (
        requests.exceptions.RequestException,
        ValueError
    ) as error:

        raise_llm_error(error)

    save_chat_exchange(result)

    return {
        "status": "success",
        **public_chat_result(result),
        "verification": verification,
        "confidence": confidence,
        "processing_time_ms": elapsed_ms(start)
    }


# ==========================================
# 13. EVALUATION COMPARISON HELPER
# ==========================================

def run_evaluation_comparison(request):

    document_id, chunks = get_stored_chunks(
        request.document_id
    )

    questions = []

    for question in request.questions:

        validate_query(question)

        questions.append({
            "query": question.strip()
        })

    # Baseline 2: FAISS retrieval

    def dense_retriever(query):

        return run_dense_retrieval(
            document_id,
            query,
            chunks,
            request.top_k
        )

    # Proposed system:
    # Adaptive retrieval + verification
    # + confidence assessment

    def trustrag_runner(query):

        analysis, results = run_adaptive_retrieval(
            document_id,
            query,
            chunks,
            request.top_k
        )

        evidence = results[:3]

        generated = generate_answer(
            query,
            evidence
        )

        verification = verify_answer(
            generated["answer"],
            evidence
        )

        confidence = calculate_confidence(
            query=query,
            evidence=evidence,
            verification=verification,
            sources=generated["sources"]
        )

        return {
            "answer": generated["answer"],
            "selected_strategy": analysis["strategy"],
            "verification": verification,
            "confidence": confidence
        }

    comparison = evaluate_systems(
        questions=questions,
        dense_retriever=dense_retriever,
        trustrag_runner=trustrag_runner
    )

    return document_id, comparison


# ==========================================
# 14. EVALUATION COMPARISON
# ==========================================

@app.post("/evaluation/compare")
def evaluation_compare(
    request: EvaluationRequest
):

    start = time.perf_counter()

    try:

        document_id, comparison = (
            run_evaluation_comparison(request)
        )

    except HTTPException:
        raise

    except requests.exceptions.RequestException as error:

        raise_llm_error(error)

    return {
        "status": "success",
        "document_id": document_id,
        "questions_evaluated": len(request.questions),
        **comparison,
        "processing_time_ms": elapsed_ms(start),
        "evaluation_limitations": (
            "Single-turn comparison only. "
            "Correctness requires independent labels. "
            "Verifier results are not ground truth."
        )
    }


# ==========================================
# 15. CREATE EVALUATION DATASET
# NEW IN V2.1.0
# ==========================================

@app.post("/evaluation/dataset")
def create_evaluation_dataset(
    request: DatasetCreateRequest
):

    document_id, _ = get_stored_chunks(
        request.document_id
    )

    questions = []

    for item in request.questions:

        validate_query(item.query)

        if not item.reference_answer.strip():

            raise HTTPException(
                status_code=400,
                detail="Reference answer cannot be empty"
            )

        if any(
            page < 1
            for page in item.supporting_pages
        ):

            raise HTTPException(
                status_code=400,
                detail=(
                    "Supporting page numbers "
                    "must be positive"
                )
            )

        questions.append({
            "query": item.query.strip(),
            "reference_answer": (
                item.reference_answer.strip()
            ),
            "supporting_pages": item.supporting_pages
        })

    try:

        dataset = create_dataset(
            document_id,
            questions
        )

    except FileExistsError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        ) from error

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    return {
        "status": "success",
        "message": (
            "Evaluation dataset created. "
            "Human verification is still required."
        ),
        "dataset": dataset
    }


# ==========================================
# 16. GET EVALUATION DATASET
# NEW IN V2.1.0
# ==========================================

@app.get(
    "/evaluation/dataset/{document_id}"
)
def get_evaluation_dataset(
    document_id: str
):

    safe_id = validate_document_id(
        document_id
    )

    try:

        dataset = load_dataset(
            safe_id
        )

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        ) from error

    return {
        "status": "success",
        "dataset": dataset
    }


# ==========================================
# 17. COMPARE AND EXPORT RESULTS
# NEW IN V2.1.0
# ==========================================

@app.post("/evaluation/compare/export")
def evaluation_compare_export(
    request: EvaluationRequest
):

    start = time.perf_counter()

    try:

        document_id, comparison = (
            run_evaluation_comparison(request)
        )

        exported = export_results(
            comparison,
            document_id
        )

    except HTTPException:
        raise

    except requests.exceptions.RequestException as error:

        raise_llm_error(error)

    return {
        "status": "success",
        "document_id": document_id,
        "questions_evaluated": len(request.questions),
        "summary": comparison["summary"],
        "export": exported,
        "processing_time_ms": elapsed_ms(start),
        "note": (
            "Results have been saved as JSON "
            "and CSV on the backend computer. "
            "Accuracy remains unavailable until "
            "independent correctness labels "
            "are assigned."
        )
    }


# ==========================================
# 18. HUMAN REVIEW AND RESEARCH METRICS
# NEW IN V2.3.0
# ==========================================

@app.post("/evaluation/review")
def submit_human_review(request: HumanReviewRequest):
    document_id, _ = get_stored_chunks(request.document_id)

    try:
        dataset = load_dataset(document_id)
    except FileNotFoundError as error:
        raise HTTPException(404, "Create an evaluation dataset first") from error

    question = next(
        (item for item in dataset.get("questions", [])
         if item.get("question_id") == request.question_id),
        None
    )
    if question is None:
        raise HTTPException(404, "Question ID is not in this document's dataset")

    if not request.ground_truth_confirmed:
        raise HTTPException(
            400,
            "Review the reference answer and supporting PDF pages, then set ground_truth_confirmed=true"
        )

    try:
        review = save_human_review(
            document_id=document_id,
            question_id=request.question_id,
            system=request.system,
            correctness_label=request.correctness_label,
            evidence_label=request.evidence_label,
            reviewer_notes=request.reviewer_notes,
            reviewer_id=request.reviewer_id,
            run_id=request.run_id,
            query=question["query"],
            reference_answer=question["reference_answer"]
        )
    except FileExistsError as error:
        raise HTTPException(409, str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(400, str(error)) from error

    return {"status": "success", "review": review}


@app.post("/evaluation/review/correct")
def correct_existing_human_review(request: HumanReviewCorrectionRequest):
    document_id, _ = get_stored_chunks(request.document_id)
    if not request.ground_truth_confirmed:
        raise HTTPException(400, "Confirm the reference and generated answer before correcting a review")
    try:
        corrected = correct_human_review(
            review_id=request.review_id,
            document_id=document_id,
            run_id=request.run_id,
            question_id=request.question_id,
            system=request.system,
            correctness_label=request.correctness_label,
            evidence_label=request.evidence_label,
            reviewer_notes=request.reviewer_notes,
            reviewer_id=request.reviewer_id,
            correction_reason=request.correction_reason,
        )
    except FileNotFoundError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    return {"status": "success", "review": corrected}


@app.get("/evaluation/reviews/{document_id}")
def get_evaluation_reviews(document_id: str, run_id: str | None = None):
    document_id, _ = get_stored_chunks(document_id)
    reviews = list_human_reviews(document_id=document_id, run_id=run_id)
    return {"status": "success", "total_reviews": len(reviews), "reviews": reviews}


@app.get("/evaluation/metrics/{document_id}")
def get_evaluation_metrics(document_id: str, run_id: str | None = None):
    document_id, _ = get_stored_chunks(document_id)
    try:
        return {
            "status": "success",
            **compare_research_systems(document_id, run_id=run_id)
        }
    except FileNotFoundError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


# ==========================================
# 19. VERIFIED RESEARCH EXPERIMENT RUN
# ==========================================

@app.post("/evaluation/research/run")
def evaluation_research_run(request: ResearchRunRequest):
    """Run and persist a verified three-system research comparison."""
    start = time.perf_counter()
    document_id, chunks = get_stored_chunks(request.document_id)

    # Validation must compare dataset evidence IDs with real stored chunks.
    available_chunk_ids = {
        chunk["chunk_id"]
        for chunk in chunks
        if isinstance(chunk, dict) and chunk.get("chunk_id") is not None
    }
    if not available_chunk_ids:
        raise HTTPException(
            status_code=409,
            detail="Document has no stored chunks with chunk IDs"
        )

    def comparison_runner(queries):
        # The existing EvaluationRequest supports at most ten questions.
        if len(queries) > 10:
            raise ValueError(
                "A research run supports at most 10 verified questions; "
                "split the dataset into smaller runs"
            )
        evaluation_request = EvaluationRequest(
            document_id=document_id,
            questions=queries,
            top_k=request.top_k
        )
        _, comparison = run_evaluation_comparison(evaluation_request)
        return comparison

    try:
        saved = run_and_save_research_experiment(
            document_id=document_id,
            comparison_runner=comparison_runner,
            available_chunk_ids=available_chunk_ids,
            minimum_questions=1
        )
    except HTTPException:
        raise
    except requests.exceptions.RequestException as error:
        raise_llm_error(error)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except FileExistsError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    return {
        **saved,
        "top_k": request.top_k,
        "processing_time_ms": elapsed_ms(start),
        "note": (
            "Research answers require independent human review; "
            "verification and confidence are not ground truth."
        )
    }
