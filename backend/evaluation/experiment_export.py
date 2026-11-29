"""
TrustRAG - Research Experiment CSV Export

Exports:
1. Question-level retrieval metrics
2. Aggregate retrieval metrics

Uses Python's built-in CSV module.
"""

import csv
import json
from datetime import datetime, timezone
from uuid import UUID, uuid4

from config import settings


EXPORT_DIR = settings.export_dir

METHOD_NAMES = (
    "bm25",
    "dense",
    "hybrid_rrf",
    "hybrid_rrf_reranked",
)


def export_ablation_results(
    document_id,
    evaluation_results,
    aggregate_metrics,
):
    """Export per-question and aggregate ablation metrics as CSV."""

    try:
        safe_document_id = str(UUID(document_id))
    except (ValueError, TypeError, AttributeError) as error:
        raise ValueError("Invalid document ID") from error

    if not isinstance(evaluation_results, list):
        raise ValueError("evaluation_results must be a list")
    if not evaluation_results:
        raise ValueError("No evaluation results provided")
    if not isinstance(aggregate_metrics, dict):
        raise ValueError("aggregate_metrics must be a dictionary")

    configurations = aggregate_metrics.get("configurations")
    if not isinstance(configurations, dict):
        raise ValueError("Aggregate configurations are missing")

    top_k = aggregate_metrics.get("top_k")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("Invalid top_k in aggregate metrics")
    if aggregate_metrics.get("questions_evaluated") != len(evaluation_results):
        raise ValueError("Aggregate question count does not match results")

    question_rows = []
    for result in evaluation_results:
        question_id = result["question_id"]
        query = result["query"]
        methods = result["configurations"]
        if result.get("top_k") != top_k:
            raise ValueError("Question top_k does not match aggregate top_k")
        for method in METHOD_NAMES:
            if method not in methods:
                raise ValueError(f"Missing method: {method}")
            configuration = methods[method]
            metrics = configuration["metrics"]
            question_rows.append({
                "document_id": safe_document_id,
                "question_id": question_id,
                "query": query,
                "method": method,
                "top_k": top_k,
                "retrieved_chunk_ids": json.dumps(configuration["retrieved_chunk_ids"]),
                "precision_at_k": metrics["precision_at_k"],
                "recall_at_k": metrics["recall_at_k"],
                "reciprocal_rank": metrics["reciprocal_rank"],
                "ndcg_at_k": metrics["ndcg_at_k"],
            })

    aggregate_rows = []
    for method in METHOD_NAMES:
        if method not in configurations:
            raise ValueError(f"Missing aggregate method: {method}")
        metrics = configurations[method]
        aggregate_rows.append({
            "document_id": safe_document_id,
            "method": method,
            "top_k": top_k,
            "questions_evaluated": metrics["questions_evaluated"],
            "precision_at_k": metrics["precision_at_k"],
            "recall_at_k": metrics["recall_at_k"],
            "mrr": metrics["mrr"],
            "ndcg_at_k": metrics["ndcg_at_k"],
        })

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    export_id = str(uuid4())
    exported_at = datetime.now(timezone.utc).isoformat()
    question_path = EXPORT_DIR / f"{export_id}_questions.csv"
    aggregate_path = EXPORT_DIR / f"{export_id}_aggregate.csv"

    question_fields = [
        "document_id", "question_id", "query", "method", "top_k",
        "retrieved_chunk_ids", "precision_at_k", "recall_at_k",
        "reciprocal_rank", "ndcg_at_k",
    ]
    aggregate_fields = [
        "document_id", "method", "top_k", "questions_evaluated",
        "precision_at_k", "recall_at_k", "mrr", "ndcg_at_k",
    ]

    with question_path.open("x", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=question_fields)
        writer.writeheader()
        writer.writerows(question_rows)

    with aggregate_path.open("x", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=aggregate_fields)
        writer.writeheader()
        writer.writerows(aggregate_rows)

    return {
        "status": "success",
        "export_id": export_id,
        "document_id": safe_document_id,
        "exported_at": exported_at,
        "top_k": top_k,
        "questions_evaluated": len(evaluation_results),
        "methods_exported": list(METHOD_NAMES),
        "question_rows": len(question_rows),
        "aggregate_rows": len(aggregate_rows),
        "question_csv_path": str(question_path),
        "aggregate_csv_path": str(aggregate_path),
    }
