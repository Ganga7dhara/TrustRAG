
from uuid import uuid4

from database.db import (
    initialize_database,
    save_document,
    get_document,
    get_chunks
)

from indexing.faiss_store import (
    build_faiss_index,
    search_faiss_index
)


def main():
    initialize_database()

    document_id = str(uuid4())

    pages = [
        {
            "page_number": 1,
            "text": "Hybrid retrieval combines keyword and semantic search."
        }
    ]

    chunks = [
        {
            "chunk_id": 0,
            "page_number": 1,
            "text": "Hybrid retrieval combines BM25 keyword search and FAISS semantic search."
        },
        {
            "chunk_id": 1,
            "page_number": 1,
            "text": "Conversational memory maintains useful context from earlier questions."
        }
    ]

    save_document(
        document_id,
        "storage_test.pdf",
        pages,
        chunks
    )

    stored_document = get_document(document_id)
    stored_chunks = get_chunks(document_id)

    print("Document saved:", stored_document["filename"])
    print("Stored chunks:", len(stored_chunks))

    index_path = build_faiss_index(
        document_id,
        stored_chunks
    )

    print("FAISS index saved:", index_path)

    results = search_faiss_index(
        document_id,
        "How does hybrid search work?",
        stored_chunks,
        top_k=2
    )

    for result in results:
        print("Chunk:", result["chunk_id"])
        print("Score:", round(result["score"], 4))
        print("Text:", result["text"])


if __name__ == "__main__":
    main()
