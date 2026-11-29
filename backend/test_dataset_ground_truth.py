
from uuid import uuid4

from evaluation.dataset import (
    create_dataset,
    load_dataset,
    get_dataset_path,
)


document_id = f"test_{uuid4().hex}"

questions = [
    {
        "query": "What is the main objective?",
        "reference_answer": (
            "To improve retrieval relevance and accuracy."
        ),
        "supporting_pages": [1],
        "relevant_chunk_ids": [0, 2],
    }
]

try:
    created = create_dataset(
        document_id=document_id,
        questions=questions,
    )

    loaded = load_dataset(document_id)

    question = loaded["questions"][0]

    assert question["relevant_chunk_ids"] == [0, 2]
    assert question["verified"] is False
    assert question["query"] == questions[0]["query"]

    print("\nTrustRAG Ground-Truth Dataset Test")
    print("--------------------------------")
    print("Document ID:", document_id)
    print("Questions:", loaded["total_questions"])
    print("Relevant chunk IDs:", question["relevant_chunk_ids"])
    print("Verified:", question["verified"])
    print("\nAll dataset tests passed!")

finally:
    get_dataset_path(document_id).unlink(
        missing_ok=True
    )
