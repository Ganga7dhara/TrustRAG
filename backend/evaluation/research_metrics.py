"""Descriptive metrics based on human labels, never automated verifier judgments."""
from collections import Counter
from evaluation.human_review import list_human_reviews, VALID_SYSTEMS, load_run


def calculate_research_metrics(reviews, expected_answers=None):
    if not isinstance(reviews, list):
        raise ValueError("reviews must be a list")
    if expected_answers is not None and (
        isinstance(expected_answers, bool) or not isinstance(expected_answers, int)
        or expected_answers < 0
    ):
        raise ValueError("expected_answers must be a non-negative integer")
    correctness = Counter()
    evidence = Counter()
    for review in reviews:
        label = review.get("correctness_label")
        support = review.get("evidence_label")
        if label not in {"correct", "partially_correct", "incorrect"}:
            raise ValueError("Invalid correctness label")
        if support not in {"supported", "unsupported", "contradicted", "not_assessed"}:
            raise ValueError("Invalid evidence label")
        correctness[label] += 1
        evidence[support] += 1

    total = len(reviews)
    assessed = total - evidence["not_assessed"]
    def pct(n, d):
        return round(n * 100 / d, 2) if d else None
    return {
        "total_reviewed": total,
        "expected_answers": expected_answers,
        "review_coverage_percent": pct(total, expected_answers) if expected_answers is not None else None,
        "correct_answers": correctness["correct"],
        "partially_correct_answers": correctness["partially_correct"],
        "incorrect_answers": correctness["incorrect"],
        "accuracy_percent": pct(correctness["correct"], total),
        "partial_correctness_rate_percent": pct(correctness["partially_correct"], total),
        "incorrect_rate_percent": pct(correctness["incorrect"], total),
        "evidence_assessed": assessed,
        "supported_answers": evidence["supported"],
        "unsupported_answers": evidence["unsupported"],
        "contradicted_answers": evidence["contradicted"],
        "evidence_not_assessed": evidence["not_assessed"],
        "unsupported_rate_percent": pct(evidence["unsupported"], assessed),
        "contradiction_rate_percent": pct(evidence["contradicted"], assessed),
    }


def compare_research_systems(document_id, run_id=None, expected_answers_per_system=None):
    if not isinstance(document_id, str) or not document_id.strip():
        raise ValueError("document_id is required")
    if run_id is not None:
        exported = load_run(run_id)
        if exported.get("document_id") != document_id:
            raise ValueError("Run belongs to a different document")
        expected_answers_per_system = len(
            exported.get("comparison", {}).get("results", {}).get("trustrag", [])
        )
    reviews = list_human_reviews(document_id=document_id, run_id=run_id)
    systems = {
        system: calculate_research_metrics(
            [review for review in reviews if review["system"] == system],
            expected_answers=expected_answers_per_system
        ) for system in sorted(VALID_SYSTEMS)
    }
    return {
        "document_id": document_id, "run_id": run_id,
        "total_reviews": len(reviews), "systems": systems,
        "limitations": (
            "Human labels are not independently validated. Rates describe reviewed answers only; "
            "review coverage and cross-system comparisons are most meaningful with run_id. "
            "Evidence labels are answer-level, not claim-level. "
            "No inter-reviewer agreement or significance testing is calculated."
        )
    }
