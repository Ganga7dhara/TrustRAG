"""Human reviews linked to an exported evaluation run and dataset question.

Corrections preserve previous labels in an append-only audit history inside
an active review. Research metrics read only the active review file.
"""
import hashlib
import json
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from config import settings

DATA_DIR = settings.evaluation_dir
REVIEW_DIR = DATA_DIR / "reviews"
RESULTS_DIR = DATA_DIR / "results"
VALID_SYSTEMS = {"vanilla_llm", "dense_rag", "trustrag"}
VALID_LABELS = {"correct", "partially_correct", "incorrect"}
VALID_EVIDENCE_LABELS = {"supported", "unsupported", "contradicted", "not_assessed"}


def get_run_path(run_id):
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run_id is required")
    if len(run_id) != 8 or any(c not in "0123456789abcdef" for c in run_id.lower()):
        raise ValueError("run_id must be an 8-character hexadecimal export ID")
    matches = list(RESULTS_DIR.glob(f"evaluation_*_{run_id.lower()}.json"))
    if len(matches) != 1:
        raise FileNotFoundError("Exactly one exported evaluation run must match run_id")
    return matches[0]


def load_run(run_id):
    with get_run_path(run_id).open("r", encoding="utf-8") as file:
        return json.load(file)


def get_review_path(run_id, question_id, system):
    key = json.dumps([run_id, question_id, system], separators=(",", ":"))
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return REVIEW_DIR / f"review_{digest}.json"


def save_human_review(
    document_id, question_id, system, correctness_label,
    evidence_label="not_assessed", reviewer_notes="", reviewer_id="anonymous",
    run_id=None, query=None, reference_answer=None
):
    if system not in VALID_SYSTEMS:
        raise ValueError("Invalid system")
    if correctness_label not in VALID_LABELS:
        raise ValueError("Invalid correctness label")
    if evidence_label not in VALID_EVIDENCE_LABELS:
        raise ValueError("Invalid evidence label")
    for name, value in {
        "document_id": document_id, "question_id": question_id,
        "reviewer_id": reviewer_id, "query": query,
        "reference_answer": reference_answer
    }.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} is required")

    exported = load_run(run_id)
    if exported.get("document_id") != document_id:
        raise ValueError("Evaluation run belongs to a different document")
    comparison = exported.get("comparison", {})
    results = comparison.get("results", {}).get(system, [])
    matches = [item for item in results if item.get("query", "").strip() == query.strip()]
    if len(matches) != 1:
        raise ValueError("Exactly one generated answer must match this dataset question in the run")
    generated_answer = matches[0].get("answer", "")
    if not isinstance(generated_answer, str) or not generated_answer.strip():
        raise ValueError("Saved evaluation run contains no generated answer")

    review = {
        "review_id": str(uuid4()), "run_id": run_id,
        "document_id": document_id, "question_id": question_id,
        "query": query, "system": system,
        "generated_answer": generated_answer,
        "reference_answer": reference_answer,
        "correctness_label": correctness_label,
        "evidence_label": evidence_label,
        "reviewer_notes": reviewer_notes,
        "reviewer_id": reviewer_id,
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "correction_history": [],
    }
    path = get_review_path(run_id, question_id, system)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as file:
            json.dump(review, file, indent=2, ensure_ascii=False)
    except FileExistsError:
        raise FileExistsError("This run/question/system already has a review")
    return review


def correct_human_review(
    review_id, document_id, run_id, question_id, system,
    correctness_label, evidence_label, reviewer_notes,
    reviewer_id, correction_reason,
):
    """Correct a review, preserving prior state in its audit history.

    The stable review_id remains unchanged so metrics continue to count one
    active review for each run/question/system combination.
    """
    if correctness_label not in VALID_LABELS:
        raise ValueError("Invalid correctness label")
    if evidence_label not in VALID_EVIDENCE_LABELS:
        raise ValueError("Invalid evidence label")
    if system not in VALID_SYSTEMS:
        raise ValueError("Invalid system")
    if not isinstance(reviewer_id, str) or not reviewer_id.strip():
        raise ValueError("reviewer_id is required")
    if not isinstance(correction_reason, str) or len(correction_reason.strip()) < 10:
        raise ValueError("A correction reason of at least 10 characters is required")
    if not isinstance(reviewer_notes, str):
        raise ValueError("reviewer_notes must be a string")

    path = get_review_path(run_id, question_id, system)
    if not path.is_file():
        raise FileNotFoundError("Review not found for this run/question/system")
    with path.open("r", encoding="utf-8") as file:
        review = json.load(file)
    for key, expected in {
        "review_id": review_id, "document_id": document_id,
        "run_id": run_id, "question_id": question_id, "system": system,
    }.items():
        if review.get(key) != expected:
            raise ValueError(f"Review {key} does not match the saved record")

    changed = any([
        review.get("correctness_label") != correctness_label,
        review.get("evidence_label") != evidence_label,
        review.get("reviewer_notes", "") != reviewer_notes,
    ])
    if not changed:
        raise ValueError("No review fields changed")

    timestamp = datetime.now(timezone.utc).isoformat()
    history = review.setdefault("correction_history", [])
    history.append({
        "correction_id": str(uuid4()),
        "corrected_at": timestamp,
        "corrected_by": reviewer_id.strip(),
        "correction_reason": correction_reason.strip(),
        "previous": {
            "correctness_label": review["correctness_label"],
            "evidence_label": review["evidence_label"],
            "reviewer_notes": review.get("reviewer_notes", ""),
            "reviewer_id": review["reviewer_id"],
            "reviewed_at": review["reviewed_at"],
        },
    })
    review["correctness_label"] = correctness_label
    review["evidence_label"] = evidence_label
    review["reviewer_notes"] = reviewer_notes
    review["reviewer_id"] = reviewer_id.strip()
    review["reviewed_at"] = timestamp

    # Write a complete temporary JSON file, then replace the active review.
    # For a multi-user production deployment, add a per-review lock or DB transaction.
    descriptor, temp_name = tempfile.mkstemp(prefix="review_update_", suffix=".tmp", dir=REVIEW_DIR)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            json.dump(review, file, indent=2, ensure_ascii=False)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_name, path)
    finally:
        Path(temp_name).unlink(missing_ok=True)
    return review


def load_human_review(review_id):
    for review in list_human_reviews():
        if review.get("review_id") == review_id:
            return review
    raise FileNotFoundError("Human review not found")


def list_human_reviews(document_id=None, system=None, run_id=None):
    if system is not None and system not in VALID_SYSTEMS:
        raise ValueError("Invalid system")
    reviews = []
    for path in REVIEW_DIR.glob("review_*.json"):
        with path.open("r", encoding="utf-8") as file:
            review = json.load(file)
        if document_id is not None and review.get("document_id") != document_id:
            continue
        if system is not None and review.get("system") != system:
            continue
        if run_id is not None and review.get("run_id") != run_id:
            continue
        reviews.append(review)
    return sorted(reviews, key=lambda item: item.get("reviewed_at", ""))
