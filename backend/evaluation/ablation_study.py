
"""Retrieval ablation study for TrustRAG."""

from retrieval.bm25 import BM25Retriever
from retrieval.fusion import reciprocal_rank_fusion
from retrieval.reranker import rerank_results
from indexing.faiss_store import search_faiss_index

from evaluation.retrieval_metrics import evaluate_retrieval


def run_ablation_study(
    document_id,
    query,
    chunks,
    relevant_chunk_ids,
    top_k=5,
):
    """
    Compare four retrieval configurations:
    1. BM25
    2. Dense
    3. Hybrid RRF
    4. Hybrid RRF + Cross-Encoder
    """

    if not isinstance(top_k, int) or isinstance(top_k, bool):
        raise ValueError("top_k must be an integer")

    if top_k < 1:
        raise ValueError("top_k must be positive")

    if not chunks:
        raise ValueError("Document has no chunks")

    candidate_count = min(
        len(chunks),
        max(top_k * 3, 10),
    )

    bm25_retriever = BM25Retriever(chunks)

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

    fused_candidates = reciprocal_rank_fusion(
        bm25_candidates,
        dense_candidates,
        top_k=candidate_count,
    )

    reranked_candidates = rerank_results(
        query,
        fused_candidates,
        top_k=top_k,
    )

    methods = {
        "bm25": bm25_candidates[:top_k],
        "dense": dense_candidates[:top_k],
        "hybrid_rrf": fused_candidates[:top_k],
        "hybrid_rrf_reranked": reranked_candidates,
    }

    results = {}

    for method_name, retrieved in methods.items():

        chunk_ids = [
            item["chunk_id"]
            for item in retrieved
        ]

        metrics = evaluate_retrieval(
            chunk_ids,
            relevant_chunk_ids,
            top_k,
        )

        results[method_name] = {
            "retrieved_chunk_ids": chunk_ids,
            "metrics": metrics,
        }

    return {
        "document_id": document_id,
        "query": query,
        "top_k": top_k,
        "candidate_count": candidate_count,
        "configurations": results,
    }
