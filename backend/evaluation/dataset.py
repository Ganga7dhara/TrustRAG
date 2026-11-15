
import json
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR.parent / "data" / "evaluation"

DATASET_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def get_dataset_path(document_id):
    return DATASET_DIR / f"{document_id}_dataset.json"


def create_dataset(document_id, questions):
    """
    Create a ground-truth evaluation dataset.

    Reference answers and supporting evidence
    must be independently checked against the PDF.
    """

    if not questions:
        raise ValueError(
            "At least one evaluation question is required."
        )

    records = []

    for item in questions:
        query = str(item.get("query", "")).strip()
        reference_answer = str(
            item.get("reference_answer", "")
        ).strip()

        if not query or not reference_answer:
            raise ValueError(
                "Each question requires a query "
                "and a reference_answer."
            )

        records.append({
            "question_id": str(uuid4()),
            "query": query,
            "reference_answer": reference_answer,
            "supporting_pages": item.get(
                "supporting_pages", []
            ),
            "verified": False
        })

    dataset = {
        "document_id": document_id,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_questions": len(records),
        "questions": records,
        "review_status": "pending"
    }

    path = get_dataset_path(document_id)

    if path.exists():
        raise FileExistsError(
            "A dataset already exists for this document."
        )

    with path.open("w", encoding="utf-8") as file:
        json.dump(
            dataset,
            file,
            indent=2,
            ensure_ascii=False
        )

    return dataset


def load_dataset(document_id):
    path = get_dataset_path(document_id)

    if not path.exists():
        raise FileNotFoundError(
            "No evaluation dataset found."
        )

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)
