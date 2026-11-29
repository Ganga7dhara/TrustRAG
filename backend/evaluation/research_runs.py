"""Persistent, human-review-compatible TrustRAG research experiment runs.

Portable across Windows and Linux. Does not modify datasets or prior runs.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID
import secrets

from config import settings
from evaluation.experiment_validation import validate_experiment_dataset

RESULTS_DIR = settings.evaluation_dir / "results"


def _safe_document_id(document_id):
    try:
        return str(UUID(str(document_id)))
    except (ValueError, TypeError, AttributeError) as error:
        raise ValueError("Invalid document ID") from error


def _make_run_path():
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    run_id = secrets.token_hex(4)
    return run_id, RESULTS_DIR / f"evaluation_{timestamp}_{run_id}.json"


def run_and_save_research_experiment(document_id, comparison_runner, available_chunk_ids=None, minimum_questions=1):
    """Validate a dataset, run existing comparison, and save its output.

    comparison_runner receives a list of question strings and must return
    a comparison dict with results for vanilla_llm, dense_rag and trustrag.
    Pass a runner bound to the document's existing retrieval pipeline.
    """
    safe_id = _safe_document_id(document_id)
    validation = validate_experiment_dataset(
        document_id=safe_id,
        available_chunk_ids=available_chunk_ids,
        minimum_questions=minimum_questions,
    )
    questions = validation["verified_questions"]
    queries = [question["query"] for question in questions]
    comparison = comparison_runner(queries)
    if not isinstance(comparison, dict) or not isinstance(comparison.get("results"), dict):
        raise ValueError("Comparison runner must return a results dictionary")

    expected_systems = ("vanilla_llm", "dense_rag", "trustrag")
    for system in expected_systems:
        items = comparison["results"].get(system)
        if not isinstance(items, list) or len(items) != len(questions):
            raise ValueError(f"Unexpected result count for {system}")
        for index, item in enumerate(items):
            if not isinstance(item, dict) or item.get("query") != queries[index]:
                raise ValueError(f"Question mismatch in {system} at index {index}")
            if not isinstance(item.get("answer"), str) or not item["answer"].strip():
                raise ValueError(f"Empty generated answer in {system} at index {index}")
            # Human review is required: never infer correctness from model output.
            item["correct"] = None
            item["question_id"] = questions[index]["question_id"]
            item["reference_answer"] = questions[index]["reference_answer"]
            item["relevant_chunk_ids"] = questions[index]["relevant_chunk_ids"]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents concurrent runs from overwriting each other.
    for _ in range(10):
        run_id, path = _make_run_path()
        record = {
            "document_id": safe_id,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "run_id": run_id,
            "experiment_type": "verified_three_system_comparison",
            "questions_evaluated": len(questions),
            "validation": {
                "verified_questions_count": len(questions),
                "chunk_references_checked": available_chunk_ids is not None,
            },
            "comparison": comparison,
        }
        try:
            with path.open("x", encoding="utf-8") as output:
                json.dump(record, output, indent=2, ensure_ascii=False)
            return {
                "status": "success",
                "run_id": run_id,
                "document_id": safe_id,
                "questions_evaluated": len(questions),
                "json_path": str(path),
                "systems": list(expected_systems),
                "human_review_required": True,
            }
        except FileExistsError:
            continue
    raise FileExistsError("Unable to allocate a unique research run ID")
