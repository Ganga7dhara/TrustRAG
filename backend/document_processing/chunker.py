
import re


def create_chunks(pages, chunk_size=150, overlap=30):
    """
    Split PDF text into overlapping word-based chunks.
    Preserve page numbers for source references.
    """
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap")

    chunks = []
    chunk_id = 0

    for page in pages:
        text = re.sub(r"\s+", " ", page["text"]).strip()
        words = text.split()

        step = chunk_size - overlap

        for start in range(0, len(words), step):
            selected_words = words[start:start + chunk_size]

            if not selected_words:
                continue

            chunks.append({
                "chunk_id": chunk_id,
                "page_number": page["page_number"],
                "text": " ".join(selected_words)
            })

            chunk_id += 1

            if start + chunk_size >= len(words):
                break

    return chunks
