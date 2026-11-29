
from uuid import uuid4

from database.db import (
    initialize_database,
    save_document,
    get_connection,
)

from evaluation.dataset import (
    create_dataset,
    load_dataset,
    get_dataset_path,
)

from evaluation.evidence_labels import save_evidence_labels


document_id = str(uuid4())

pages = [
    {
        "page_number": 1,
        "text": "TrustRAG research document.",
    }
]

chunks = [
    {
        "chunk_id": 0,
        "page_number": 1,
        "text": "TrustRAG uses hybrid retrieval.",
    },
    {
        "chunk_id": 1,
        "page_number": 1,
        "text": "Verification helps assess answer evidence.",
    },
]

initialize_database()

try:
    save_document(
        document_id,
        "test_evidence.pdf",
        pages,
        chunks,
    )

    dataset = create_dataset(
        document_id,
        [
            {
                "query": "What retrieval method does TrustRAG use?",
                "reference_answer": "Hybrid retrieval.",
                "supporting_pages": [1],
            }
        ],
    )

    question_id = dataset["questions"][0]["question_id"]

    updated = save_evidence_labels(
        document_id=document_id,
        question_id=question_id,
        relevant_chunk_ids=[0],
        reviewer_id="test_reviewer",
        verified=True,
    )

    assert updated["relevant_chunk_ids"] == [0]
    assert updated["verified"] is True

    loaded = load_dataset(document_id)

    assert loaded["review_status"] == "verified"
    assert loaded["questions"][0]["verified"] is True

    print("\nTrustRAG Evidence Labeling Test")
    print("--------------------------------")
    print("Document ID:", document_id)
    print("Question ID:", question_id)
    print("Relevant chunks:", updated["relevant_chunk_ids"])
    print("Verified:", updated["verified"])

    print("\nAll evidence labeling tests passed!")

finally:
    get_dataset_path(document_id).unlink(missing_ok=True)

    with get_connection() as connection:
        connection.execute(
            "DELETE FROM documents WHERE document_id = ?",
            (document_id,),
        )
