
"""Retrieval evaluation metrics for TrustRAG.

Relevant document/chunk IDs must be supplied by a verified evaluation
dataset. Do not use the retrieval model's own predictions as ground truth.
"""

import math


def _validate_k(k):
    if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive integer")


def _prepare(retrieved_ids, relevant_ids, k):
    _validate_k(k)

    retrieved = list(retrieved_ids)
    relevant = set(relevant_ids)

    if len(retrieved) != len(set(retrieved)):
        raise ValueError("retrieved_ids must not contain duplicates")

    return retrieved[:k], relevant


def precision_at_k(retrieved_ids, relevant_ids, k=5):
    retrieved, relevant = _prepare(retrieved_ids, relevant_ids, k)

    hits = sum(item in relevant for item in retrieved)

    return round(hits / k, 4)


def recall_at_k(retrieved_ids, relevant_ids, k=5):
    retrieved, relevant = _prepare(retrieved_ids, relevant_ids, k)

    if not relevant:
        return None

    hits = sum(item in relevant for item in retrieved)

    return round(hits / len(relevant), 4)


def reciprocal_rank(retrieved_ids, relevant_ids, k=5):
    retrieved, relevant = _prepare(retrieved_ids, relevant_ids, k)

    if not relevant:
        return None

    for rank, item in enumerate(retrieved, start=1):
        if item in relevant:
            return round(1 / rank, 4)

    return 0.0


def ndcg_at_k(retrieved_ids, relevant_ids, k=5):
    retrieved, relevant = _prepare(retrieved_ids, relevant_ids, k)

    if not relevant:
        return None

    dcg = sum(
        1 / math.log2(rank + 1)
        for rank, item in enumerate(retrieved, start=1)
        if item in relevant
    )

    ideal_hits = min(len(relevant), k)

    idcg = sum(
        1 / math.log2(rank + 1)
        for rank in range(1, ideal_hits + 1)
    )

    return round(dcg / idcg, 4)


def evaluate_retrieval(retrieved_ids, relevant_ids, k=5):
    """Calculate retrieval metrics for one query."""

    retrieved_ids = list(retrieved_ids)
    relevant_ids = set(relevant_ids)

    return {
        "precision_at_k": precision_at_k(
            retrieved_ids, relevant_ids, k
        ),
        "recall_at_k": recall_at_k(
            retrieved_ids, relevant_ids, k
        ),
        "reciprocal_rank": reciprocal_rank(
            retrieved_ids, relevant_ids, k
        ),
        "ndcg_at_k": ndcg_at_k(
            retrieved_ids, relevant_ids, k
        ),
        "k": k,
        "retrieved_count": min(len(retrieved_ids), k),
        "relevant_count": len(relevant_ids),
    }
