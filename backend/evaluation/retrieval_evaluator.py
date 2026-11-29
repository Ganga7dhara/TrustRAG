
"""Evaluate retrieval results against independently labeled evidence."""

from evaluation.retrieval_metrics import evaluate_retrieval


def extract_chunk_ids(results):
    """Extract unique chunk IDs from ranked retrieval results."""

    if not isinstance(results, list):
        raise ValueError("Retrieval results must be a list")

    chunk_ids = []

    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Each retrieval result must be a dictionary")

        chunk_id = result.get("chunk_id")

        if chunk_id is None or str(chunk_id).strip() == "":
            raise ValueError("Retrieval result is missing chunk_id")

        if chunk_id in chunk_ids:
            raise ValueError(
                f"Duplicate chunk_id in retrieval results: {chunk_id}"
            )

        chunk_ids.append(chunk_id)

    return chunk_ids


def evaluate_retriever_results(
    results,
    relevant_chunk_ids,
    k=5,
):
    """Evaluate one retriever's ranked results."""

    if relevant_chunk_ids is None:
        raise ValueError("relevant_chunk_ids are required")

    retrieved_ids = extract_chunk_ids(results)

    return evaluate_retrieval(
        retrieved_ids=retrieved_ids,
        relevant_ids=relevant_chunk_ids,
        k=k,
    )


def compare_retrievers(
    bm25_results,
    dense_results,
    hybrid_results,
    relevant_chunk_ids,
    k=5,
):
    """Compare three retrievers against the same ground truth."""

    if relevant_chunk_ids is None:
        raise ValueError("Verified relevant chunk IDs are required")

    relevant_chunk_ids = list(relevant_chunk_ids)

    return {
        "bm25": evaluate_retriever_results(
            bm25_results,
            relevant_chunk_ids,
            k,
        ),
        "dense": evaluate_retriever_results(
            dense_results,
            relevant_chunk_ids,
            k,
        ),
        "hybrid": evaluate_retriever_results(
            hybrid_results,
            relevant_chunk_ids,
            k,
        ),
    }
