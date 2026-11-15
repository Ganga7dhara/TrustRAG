
from uuid import uuid4

from evaluation.human_review import (
    save_human_review
)

from evaluation.research_metrics import (
    calculate_research_metrics,
    compare_research_systems
)


# ==========================================
# TEST 1: METRIC CALCULATIONS
# ==========================================

sample_reviews = [
    {
        "correctness_label": "correct",
        "evidence_label": "supported"
    },
    {
        "correctness_label": "correct",
        "evidence_label": "supported"
    },
    {
        "correctness_label": "partially_correct",
        "evidence_label": "unsupported"
    },
    {
        "correctness_label": "incorrect",
        "evidence_label": "contradicted"
    }
]

metrics = calculate_research_metrics(
    sample_reviews,
    expected_answers=5
)

assert metrics["total_reviewed"] == 4
assert metrics["accuracy_percent"] == 50.0
assert metrics["partial_correctness_rate_percent"] == 25.0
assert metrics["incorrect_rate_percent"] == 25.0
assert metrics["unsupported_rate_percent"] == 25.0
assert metrics["contradiction_rate_percent"] == 25.0
assert metrics["review_coverage_percent"] == 80.0

print("METRIC CALCULATION TEST: PASS")


# ==========================================
# TEST 2: THREE-SYSTEM COMPARISON
# ==========================================

document_id = str(uuid4())

test_cases = [
    ("vanilla_llm", "incorrect", "unsupported"),
    ("dense_rag", "partially_correct", "supported"),
    ("trustrag", "correct", "supported")
]

for system, correctness, evidence in test_cases:

    save_human_review(
        document_id=document_id,
        question_id=str(uuid4()),
        system=system,
        generated_answer="Synthetic answer.",
        reference_answer="Synthetic reference answer.",
        correctness_label=correctness,
        evidence_label=evidence,
        reviewer_notes="Test data only.",
        reviewer_id="test_reviewer"
    )

comparison = compare_research_systems(
    document_id=document_id,
    expected_answers_per_system=1
)

systems = comparison["systems"]

assert (
    systems["vanilla_llm"]["accuracy_percent"]
    == 0.0
)

assert (
    systems["dense_rag"]["accuracy_percent"]
    == 0.0
)

assert (
    systems["trustrag"]["accuracy_percent"]
    == 100.0
)

assert comparison["total_reviews"] == 3

print("THREE-SYSTEM COMPARISON TEST: PASS")
print()
print("Synthetic accuracy results:")

for system, result in systems.items():

    print(
        f"{system}: "
        f"{result['accuracy_percent']}%"
    )

print()
print("RESEARCH METRICS MODULE TEST: PASS")
