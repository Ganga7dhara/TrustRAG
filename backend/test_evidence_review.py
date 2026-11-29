
from uuid import uuid4

from database.db import (
    initialize_database,
    save_document,
    get_connection,
)

from evaluation.evidence_review import (
    get_document_evidence,
    get_chunk_by_id,
)


document_id = str(uuid4())

pages = [
    {
        "page_number": 1,
        "text": "Test research content.",
    }
]

chunks = [
    {
        "chunk_id": 0,
        "page_number": 1,
        "text": (
            "TrustRAG combines sparse and dense retrieval."
        ),
    },
    {
        "chunk_id": 1,
        "page_number": 1,
        "text": (
            "Hybrid retrieval improves evidence discovery."
        ),
    },
]

initialize_database()

try:
    save_document(
        document_id=document_id,
        filename="test_research.pdf",
        pages=pages,
        chunks=chunks,
    )

    evidence = get_document_evidence(document_id)

    assert evidence["total_chunks"] == 2
    assert evidence["chunks"][0]["chunk_id"] == 0
    assert evidence["chunks"][1]["chunk_id"] == 1

    selected = get_chunk_by_id(document_id, 1)

    assert selected["page_number"] == 1
    assert "Hybrid retrieval" in selected["text"]

    print("\nTrustRAG Evidence Review Test")
    print("--------------------------------")
    print("Document:", evidence["filename"])
    print("Total chunks:", evidence["total_chunks"])
    print("Selected chunk:", selected)

    print("\nAll evidence review tests passed!")

finally:
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM documents WHERE document_id = ?",
            (document_id,),
        )
