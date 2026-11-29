
"""
TrustRAG FAISS Vector Index Storage

Supports:
- Windows development
- Linux deployment
- Environment-based storage paths
- Document-specific FAISS indexes
- Existing retrieval API compatibility
"""

from pathlib import Path
from uuid import UUID

import faiss
import numpy as np

from config import settings
from embeddings.encoder import generate_embeddings


# ==========================================
# FAISS STORAGE CONFIGURATION
# ==========================================

INDEX_DIR = settings.index_dir


def ensure_index_directory():
    """Create the configured FAISS index directory."""
    INDEX_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


def get_index_path(document_id):
    """
    Return the FAISS index path for a document.

    UUID validation prevents document IDs from
    being used to access arbitrary file paths.
    """

    try:
        safe_document_id = str(UUID(str(document_id)))

    except (ValueError, TypeError, AttributeError) as error:
        raise ValueError(
            "Invalid document ID"
        ) from error

    return INDEX_DIR / f"{safe_document_id}.faiss"


# ==========================================
# BUILD FAISS INDEX
# ==========================================

def build_faiss_index(document_id, chunks):
    """
    Generate embeddings and save a FAISS index.

    Preserves the existing IndexFlatIP algorithm.
    """

    if not chunks:
        return None

    path = get_index_path(document_id)

    ensure_index_directory()

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    embeddings = generate_embeddings(texts)

    vectors = np.ascontiguousarray(
        embeddings,
        dtype=np.float32
    )

    if vectors.ndim != 2:
        raise ValueError(
            "Embeddings must be a 2D array"
        )

    if vectors.shape[0] != len(chunks):
        raise ValueError(
            "Embedding count does not match chunks"
        )

    dimension = vectors.shape[1]

    index = faiss.IndexFlatIP(dimension)

    index.add(vectors)

    faiss.write_index(
        index,
        str(path)
    )

    return str(path)


# ==========================================
# SEARCH FAISS INDEX
# ==========================================

def search_faiss_index(
    document_id,
    query,
    chunks,
    top_k=5
):
    """
    Search a document-specific FAISS index.

    The FAISS index must originate from a
    trusted application-controlled location.
    """

    if not chunks or not query.strip():
        return []

    if top_k < 1:
        raise ValueError(
            "top_k must be at least 1"
        )

    path = get_index_path(document_id)

    if not path.is_file():
        raise FileNotFoundError(
            "FAISS index not found. Reindex the document."
        )

    # FAISS files are binary artifacts.
    # Never load indexes from untrusted sources.
    index = faiss.read_index(
        str(path)
    )

    if index.ntotal != len(chunks):
        raise ValueError(
            "FAISS index and stored chunks do not match"
        )

    query_vector = np.ascontiguousarray(
        generate_embeddings([query]),
        dtype=np.float32
    )

    if (
        query_vector.ndim != 2
        or query_vector.shape[0] != 1
        or query_vector.shape[1] != index.d
    ):
        raise ValueError(
            "Query embedding dimension does not match FAISS index"
        )

    scores, indices = index.search(
        query_vector,
        min(top_k, len(chunks))
    )

    results = []

    for score, index_id in zip(
        scores[0],
        indices[0]
    ):
        if index_id < 0:
            continue

        results.append({
            **chunks[int(index_id)],
            "score": float(score),
            "retrieval_method": "FAISS Dense"
        })

    return results
