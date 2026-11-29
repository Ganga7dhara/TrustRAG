
"""Evidence inspection utilities for TrustRAG research evaluation."""

from uuid import UUID

from database.db import get_document, get_chunks


def get_document_evidence(document_id):
    """
    Return stored document chunks for manual evidence review.

    This function does not automatically assign relevance labels.
    """

    try:
        safe_id = str(UUID(document_id))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid document ID")

    document = get_document(safe_id)

    if document is None:
        raise FileNotFoundError(
            "Document not found in SQLite"
        )

    chunks = get_chunks(safe_id)

    return {
        "document_id": safe_id,
        "filename": document["filename"],
        "total_pages": document["total_pages"],
        "total_chunks": len(chunks),
        "chunks": [
            {
                "chunk_id": chunk["chunk_id"],
                "page_number": chunk["page_number"],
                "text": chunk["text"],
            }
            for chunk in chunks
        ],
    }


def get_chunk_by_id(document_id, chunk_id):
    """Retrieve a specific chunk for evidence verification."""

    if isinstance(chunk_id, bool) or not isinstance(chunk_id, int):
        raise ValueError("chunk_id must be an integer")

    evidence = get_document_evidence(document_id)

    for chunk in evidence["chunks"]:
        if chunk["chunk_id"] == chunk_id:
            return chunk

    raise ValueError(
        f"Chunk {chunk_id} not found in document"
    )
