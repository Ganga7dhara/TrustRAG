
"""Diagnostic tools for comparing retrieval rankings."""


def inspect_rankings(
    bm25_results,
    dense_results,
    fused_results,
    hybrid_results,
    relevant_chunk_ids,
):
    """Compare ranked chunk IDs against human relevance labels."""

    relevant = set(relevant_chunk_ids)

    methods = {
        "bm25": bm25_results,
        "dense": dense_results,
        "rrf_before_reranking": fused_results,
        "hybrid_after_reranking": hybrid_results,
    }

    diagnostics = {}

    for method, results in methods.items():
        ranking = []

        for rank, result in enumerate(results, start=1):
            chunk_id = result["chunk_id"]

            ranking.append({
                "rank": rank,
                "chunk_id": chunk_id,
                "page_number": result.get("page_number"),
                "relevant": chunk_id in relevant,
                "retrieval_score": result.get("score"),
                "rerank_score": result.get("rerank_score"),
            })

        retrieved_ids = {
            item["chunk_id"]
            for item in ranking
        }

        diagnostics[method] = {
            "ranking": ranking,
            "relevant_retrieved": sorted(
                retrieved_ids & relevant
            ),
            "relevant_missing": sorted(
                relevant - retrieved_ids
            ),
        }

    return diagnostics
