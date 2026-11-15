
from uuid import uuid4

from evaluation.dataset import (
    create_dataset,
    load_dataset
)


# Use a temporary document ID for testing.
document_id = str(uuid4())

questions = [
    {
        "query": "What is hybrid retrieval?",
        "reference_answer": (
            "Hybrid retrieval combines sparse "
            "keyword-based retrieval and "
            "dense semantic retrieval."
        ),
        "supporting_pages": [1]
    },
    {
        "query": "What is dense retrieval?",
        "reference_answer": (
            "Dense retrieval uses vector "
            "representations to find "
            "semantically relevant content."
        ),
        "supporting_pages": [1]
    }
]

created = create_dataset(
    document_id,
    questions
)

loaded = load_dataset(
    document_id
)

assert created["total_questions"] == 2
assert loaded["document_id"] == document_id
assert len(loaded["questions"]) == 2
assert all(
    question["verified"] is False
    for question in loaded["questions"]
)

print("DATASET MODULE TEST: PASS")
print("Document ID:", document_id)
print("Questions:", loaded["total_questions"])
print("Review status:", loaded["review_status"])
