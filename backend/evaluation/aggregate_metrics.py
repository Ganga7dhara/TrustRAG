
"""
TrustRAG - Aggregate Retrieval Metrics

Calculate macro-average retrieval metrics across
multiple verified research questions.

Supported metrics:
- Precision@K
- Recall@K
- Mean Reciprocal Rank (MRR)
- nDCG@K
"""

from statistics import mean


METRIC_NAMES = (
    "precision_at_k",
    "recall_at_k",
    "reciprocal_rank",
    "ndcg_at_k",
)


def calculate_aggregate_metrics(
    evaluation_results,
):
    """
    Aggregate retrieval metrics across questions.

    Expected input:
    [
        {
            "question_id": "...",
            "configurations": {
                "bm25": {
                    "metrics": {...}
                },
                "dense": {
                    "metrics": {...}
                },
                ...
            }
        }
    ]

    Returns macro-average metrics per configuration.
    """

    if not isinstance(evaluation_results, list):
        raise ValueError(
            "evaluation_results must be a list"
        )

    if not evaluation_results:
        raise ValueError(
            "No evaluation results provided"
        )

    method_names = (
        "bm25",
        "dense",
        "hybrid_rrf",
        "hybrid_rrf_reranked",
    )

    collected_metrics = {
        method: {
            metric: []
            for metric in METRIC_NAMES
        }
        for method in method_names
    }

    expected_k = None

    for question_index, result in enumerate(
        evaluation_results,
        start=1,
    ):
        configurations = result.get(
            "configurations",
            {},
        )

        for method in method_names:

            if method not in configurations:
                raise ValueError(
                    f"Question {question_index}: "
                    f"missing configuration '{method}'"
                )

            metrics = configurations[method].get(
                "metrics",
                {},
            )

            if "k" not in metrics:
                raise ValueError(
                    f"Question {question_index}: "
                    f"missing k for '{method}'"
                )

            if expected_k is None:
                expected_k = metrics["k"]

            if metrics["k"] != expected_k:
                raise ValueError(
                    "All evaluations must use "
                    "the same top_k"
                )

            for metric in METRIC_NAMES:

                if metric not in metrics:
                    raise ValueError(
                        f"Question {question_index}: "
                        f"missing metric '{metric}' "
                        f"for '{method}'"
                    )

                value = metrics[metric]

                if (
                    isinstance(value, bool)
                    or not isinstance(
                        value,
                        (int, float),
                    )
                ):
                    raise ValueError(
                        f"Invalid value for {metric}"
                    )

                if not 0 <= value <= 1:
                    raise ValueError(
                        f"{metric} must be between 0 and 1"
                    )

                collected_metrics[method][
                    metric
                ].append(value)

    summary = {}

    for method in method_names:

        method_metrics = collected_metrics[method]

        summary[method] = {
            "precision_at_k": round(
                mean(
                    method_metrics["precision_at_k"]
                ),
                4,
            ),
            "recall_at_k": round(
                mean(
                    method_metrics["recall_at_k"]
                ),
                4,
            ),
            "mrr": round(
                mean(
                    method_metrics["reciprocal_rank"]
                ),
                4,
            ),
            "ndcg_at_k": round(
                mean(
                    method_metrics["ndcg_at_k"]
                ),
                4,
            ),
            "questions_evaluated": len(
                evaluation_results
            ),
        }

    return {
        "status": "success",
        "aggregation_method": "macro_average",
        "top_k": expected_k,
        "questions_evaluated": len(
            evaluation_results
        ),
        "configurations": summary,
        "note": (
            "Metrics are macro-averaged across "
            "the supplied questions. Results "
            "depend on the quality and completeness "
            "of human relevance labels."
        ),
    }
