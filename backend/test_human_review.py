
from uuid import uuid4

from evaluation.human_review import (
    save_human_review,
    load_human_review,
    list_human_reviews
)


# Synthetic test data.
# These labels do not represent real research findings.

document_id = str(uuid4())
question_id = str(uuid4())

review = save_human_review(
    document_id=document_id,
    question_id=question_id,
    system="trustrag",
    generated_answer=(
        "Hybrid retrieval combines "
        "sparse and dense retrieval."
    ),
    reference_answer=(
        "Hybrid retrieval combines "
        "keyword-based and semantic retrieval."
    ),
    correctness_label="correct",
    evidence_label="supported",
    reviewer_notes="Synthetic test review only.",
    reviewer_id="test_reviewer"
)

assert review["correctness_label"] == "correct"

loaded = load_human_review(
    review["review_id"]
)

assert loaded["review_id"] == review["review_id"]

reviews = list_human_reviews(
    document_id=document_id,
    system="trustrag"
)

assert len(reviews) == 1

assert reviews[0]["question_id"] == question_id

print("HUMAN REVIEW MODULE TEST: PASS")
print("Review ID:", review["review_id"])
print("System:", review["system"])
print("Correctness:", review["correctness_label"])
print("Evidence:", review["evidence_label"])
print("Total matching reviews:", len(reviews))
