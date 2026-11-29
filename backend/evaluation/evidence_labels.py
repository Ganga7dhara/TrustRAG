
"""Human-verified evidence labeling for TrustRAG."""

import json
from datetime import datetime, timezone

from evaluation.dataset import (
    get_dataset_path,
    load_dataset,
)
from evaluation.evidence_review import get_document_evidence


def save_evidence_labels(
    document_id,
    question_id,
    relevant_chunk_ids,
    reviewer_id,
    verified=False,
):
    """Save human-reviewed relevant chunk IDs for one question."""

    if not isinstance(relevant_chunk_ids, list):
        raise ValueError("relevant_chunk_ids must be a list")

    if any(
        isinstance(chunk_id, bool)
        or not isinstance(chunk_id, int)
        or chunk_id < 0
        for chunk_id in relevant_chunk_ids
    ):
        raise ValueError("Chunk IDs must be non-negative integers")

    if len(set(relevant_chunk_ids)) != len(relevant_chunk_ids):
        raise ValueError("Duplicate chunk IDs are not allowed")

    if not isinstance(reviewer_id, str) or not reviewer_id.strip():
        raise ValueError("reviewer_id is required")

    if not isinstance(verified, bool):
        raise ValueError("verified must be a boolean")

    evidence = get_document_evidence(document_id)

    available_ids = {
        chunk["chunk_id"]
        for chunk in evidence["chunks"]
    }

    invalid_ids = set(relevant_chunk_ids) - available_ids

    if invalid_ids:
        raise ValueError(
            f"Chunk IDs do not exist: {sorted(invalid_ids)}"
        )

    if verified and not relevant_chunk_ids:
        raise ValueError(
            "Verified questions must have relevant evidence"
        )

    dataset = load_dataset(document_id)

    question = next(
        (
            item for item in dataset["questions"]
            if item["question_id"] == question_id
        ),
        None,
    )

    if question is None:
        raise ValueError("Question not found in dataset")

    question["relevant_chunk_ids"] = sorted(relevant_chunk_ids)
    question["verified"] = verified
    question["evidence_reviewer_id"] = reviewer_id.strip()
    question["evidence_reviewed_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    dataset["review_status"] = (
        "verified"
        if all(q.get("verified") for q in dataset["questions"])
        else "pending"
    )

    path = get_dataset_path(document_id)

    # Write to a temporary file before replacing the dataset.
    temporary_path = path.with_suffix(".tmp")

    try:
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(
                dataset,
                file,
                indent=2,
                ensure_ascii=False,
            )

        temporary_path.replace(path)

    finally:
        temporary_path.unlink(missing_ok=True)

    return question
