
"""
Test TrustRAG aggregate retrieval metrics.
"""

from evaluation.aggregate_metrics import (
    calculate_aggregate_metrics,
)


def make_metrics(
    precision,
    recall,
    reciprocal_rank,
    ndcg,
):
    return {
        "precision_at_k": precision,
        "recall_at_k": recall,
        "reciprocal_rank": reciprocal_rank,
        "ndcg_at_k": ndcg,
        "k": 5,
    }


def make_question(
    question_id,
    bm25,
    dense,
    hybrid_rrf,
    hybrid_reranked,
):
    return {
        "question_id": question_id,
        "configurations": {
            "bm25": {
                "metrics": bm25,
            },
            "dense": {
                "metrics": dense,
            },
            "hybrid_rrf": {
                "metrics": hybrid_rrf,
            },
            "hybrid_rrf_reranked": {
                "metrics": hybrid_reranked,
            },
        },
    }


def test_aggregate_metrics():

    # Synthetic question 1
    question_1 = make_question(
        "q1",
        bm25=make_metrics(
            0.4, 1.0, 0.3333, 0.5438
        ),
        dense=make_metrics(
            0.2, 0.5, 1.0, 0.6131
        ),
        hybrid_rrf=make_metrics(
            0.2, 0.5, 0.3333, 0.3066
        ),
        hybrid_reranked=make_metrics(
            0.2, 0.5, 0.5, 0.3869
        ),
    )

    # Synthetic question 2
    question_2 = make_question(
        "q2",
        bm25=make_metrics(
            0.2, 0.5, 0.5, 0.5
        ),
        dense=make_metrics(
            0.4, 1.0, 1.0, 0.9
        ),
        hybrid_rrf=make_metrics(
            0.4, 1.0, 1.0, 0.85
        ),
        hybrid_reranked=make_metrics(
            0.4, 1.0, 1.0, 0.95
        ),
    )

    results = calculate_aggregate_metrics(
        [question_1, question_2]
    )

    assert results["status"] == "success"
    assert results["questions_evaluated"] == 2
    assert results["top_k"] == 5

    assert (
        results["configurations"]["bm25"][
            "recall_at_k"
        ] == 0.75
    )

    assert (
        results["configurations"]["dense"][
            "recall_at_k"
        ] == 0.75
    )

    assert (
        results["configurations"][
            "hybrid_rrf_reranked"
        ]["mrr"] == 0.75
    )

    assert len(
        results["configurations"]
    ) == 4

    print(
        "Aggregate metrics test passed!"
    )

    print()

    for method, metrics in results[
        "configurations"
    ].items():
        print(method, metrics)


if __name__ == "__main__":
    test_aggregate_metrics()
