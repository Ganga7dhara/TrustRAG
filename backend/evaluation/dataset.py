
"""
TrustRAG Evaluation Dataset Management.

Portable Windows/Linux dataset storage.
"""

import json
from datetime import datetime, timezone
from uuid import UUID, uuid4

from config import settings


DATASET_DIR = settings.evaluation_dir


def ensure_dataset_directory():
    """Create the configured evaluation directory."""
    DATASET_DIR.mkdir(parents=True, exist_ok=True)


def get_dataset_path(document_id):
    """Return a safe path for a document's dataset."""

    try:
        safe_id = str(UUID(str(document_id)))
    except (ValueError, TypeError, AttributeError) as error:
        raise ValueError(
            "Invalid document ID"
        ) from error

    return DATASET_DIR / f"{safe_id}_dataset.json"


def _validate_chunk_ids(chunk_ids):
    if not isinstance(chunk_ids, list):
        raise ValueError(
            "relevant_chunk_ids must be a list"
        )

    if any(
        isinstance(chunk_id, bool)
        or not isinstance(chunk_id, int)
        or chunk_id < 0
        for chunk_id in chunk_ids
    ):
        raise ValueError(
            "Chunk IDs must be non-negative integers"
        )

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError(
            "Duplicate relevant chunk IDs are not allowed"
        )

    return chunk_ids


def create_dataset(document_id, questions):
    """
    Create a ground-truth evaluation dataset.

    Reference answers and relevant chunk IDs must be
    independently checked against the source document.

    Newly created questions remain unverified.
    """

    path = get_dataset_path(document_id)

    if not isinstance(questions, list) or not questions:
        raise ValueError(
            "At least one evaluation question is required."
        )

    records = []

    for item in questions:
        if not isinstance(item, dict):
            raise ValueError(
                "Each question must be a dictionary"
            )

        query = str(item.get("query", "")).strip()
        reference_answer = str(
            item.get("reference_answer", "")
        ).strip()

        if not query or not reference_answer:
            raise ValueError(
                "Each question requires a query "
                "and a reference_answer."
            )

        supporting_pages = item.get(
            "supporting_pages", []
        )

        if not isinstance(supporting_pages, list):
            raise ValueError(
                "supporting_pages must be a list"
            )

        relevant_chunk_ids = _validate_chunk_ids(
            item.get("relevant_chunk_ids", [])
        )

        records.append({
            "question_id": str(uuid4()),
            "query": query,
            "reference_answer": reference_answer,
            "supporting_pages": supporting_pages,
            "relevant_chunk_ids": relevant_chunk_ids,
            "verified": False
        })

    dataset = {
        "document_id": str(UUID(str(document_id))),
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_questions": len(records),
        "questions": records,
        "review_status": "pending"
    }

    ensure_dataset_directory()

    # Exclusive creation prevents overwriting an
    # existing dataset, including concurrent requests.
    try:
        with path.open("x", encoding="utf-8") as file:
            json.dump(
                dataset,
                file,
                indent=2,
                ensure_ascii=False
            )
    except FileExistsError as error:
        raise FileExistsError(
            "A dataset already exists for this document."
        ) from error

    return dataset


def load_dataset(document_id):
    """Load an existing evaluation dataset."""

    path = get_dataset_path(document_id)

    if not path.is_file():
        raise FileNotFoundError(
            "No evaluation dataset found."
        )

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)
