
"""Validated retrieval experiments for TrustRAG.

Runs existing ablation methods on verified research questions.
Compatible with Windows and Linux.
"""

from datetime import datetime, timezone
from uuid import UUID

from database.db import get_document, get_chunks
from evaluation.experiment_validation import validate_experiment_dataset
from evaluation.ablation_study import run_ablation_study
from evaluation.aggregate_metrics import calculate_aggregate_metrics


def run_validated_experiment(
    document_id,
    top_k=5,
    minimum_questions=1,
):
    """Run an ablation experiment with validated evidence labels."""

    try:
        safe_id = str(UUID(str(document_id)))
    except (ValueError, TypeError, AttributeError) as error:
        raise ValueError("Invalid document ID") from error

    if (
        isinstance(top_k, bool)
        or not isinstance(top_k, int)
        or not 1 <= top_k <= 20
    ):
        raise ValueError("top_k must be between 1 and 20")

    if get_document(safe_id) is None:
        raise FileNotFoundError("Document not found")

    chunks = get_chunks(safe_id)

    if not chunks:
        raise ValueError("Document has no processed chunks")

    available_chunk_ids = {
        chunk["chunk_id"]
        for chunk in chunks
    }

    validation = validate_experiment_dataset(
        document_id=safe_id,
        available_chunk_ids=available_chunk_ids,
        minimum_questions=minimum_questions,
    )

    results = []

    for question in validation["verified_questions"]:
        result = run_ablation_study(
            document_id=safe_id,
            query=question["query"],
            chunks=chunks,
            relevant_chunk_ids=question["relevant_chunk_ids"],
            top_k=top_k,
        )

        results.append({
            "question_id": question["question_id"],
            **result,
        })

    aggregate_metrics = calculate_aggregate_metrics(results)

    return {
        "status": "success",
        "experiment_type": "validated_retrieval_ablation",
        "document_id": safe_id,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "top_k": top_k,
        "questions_evaluated": len(results),
        "validation": {
            "total_questions": validation["total_questions"],
            "verified_questions_count": validation[
                "verified_questions_count"
            ],
            "excluded_questions_count": validation[
                "excluded_questions_count"
            ],
            "chunk_references_checked": validation[
                "chunk_references_checked"
            ],
        },
        "results": results,
        "aggregate_metrics": aggregate_metrics,
        "note": (
            "This experiment evaluates retrieval relevance, "
            "not hallucination reduction. Multiple independently "
            "verified questions and documents are needed "
            "for reliable research conclusions."
        ),
    }
