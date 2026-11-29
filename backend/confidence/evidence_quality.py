
import re


def tokenize(text):
    """
    Convert text into a set of lowercase tokens.
    """
    return set(
        re.findall(r"\b\w+\b", str(text).lower())
    )


def assess_evidence_quality(query, evidence):
    """
    Assess retrieved evidence quality.

    Measurements:
    - Query lexical coverage
    - Evidence token count
    - Evidence metadata completeness
    - Duplicate evidence detection

    These are diagnostic measurements, not
    probabilities of factual correctness.
    """

    query_tokens = tokenize(query)

    if not evidence:
        return {
            "evidence_count": 0,
            "average_relevance": 0.0,
            "max_relevance": 0.0,
            "evidence_details": [],
            "duplicate_evidence_count": 0,
            "metadata_complete_count": 0
        }

    details = []
    seen_chunks = set()
    duplicate_count = 0
    metadata_complete_count = 0

    for index, item in enumerate(evidence, start=1):

        if not isinstance(item, dict):
            item = {"text": str(item)}

        text = str(
            item.get("text")
            or item.get("content")
            or item.get("excerpt")
            or ""
        )

        evidence_tokens = tokenize(text)

        overlap = (
            len(query_tokens & evidence_tokens)
            / len(query_tokens)
            if query_tokens else 0.0
        )

        chunk_id = item.get("chunk_id")
        page_number = item.get(
            "page_number",
            item.get("page")
        )

        reference = item.get("reference") or f"S{index}"

        # Detect duplicates by chunk ID when available,
        # otherwise by normalized evidence text.
        if chunk_id is not None and str(chunk_id).strip():
            duplicate_key = ("chunk", str(chunk_id))
        else:
            duplicate_key = (
                "text",
                " ".join(text.lower().split())
            )

        is_duplicate = duplicate_key in seen_chunks

        if is_duplicate:
            duplicate_count += 1
        else:
            seen_chunks.add(duplicate_key)

        metadata_complete = (
            page_number is not None
            and chunk_id is not None
            and str(chunk_id).strip() != ""
        )

        if metadata_complete:
            metadata_complete_count += 1

        details.append({
            "reference": reference,
            "page_number": page_number,
            "chunk_id": chunk_id,
            "lexical_relevance": round(overlap, 4),
            "token_count": len(evidence_tokens),
            "is_duplicate": is_duplicate,
            "metadata_complete": metadata_complete
        })

    scores = [
        item["lexical_relevance"]
        for item in details
    ]

    return {
        "evidence_count": len(details),
        "average_relevance": round(
            sum(scores) / len(scores), 4
        ),
        "max_relevance": round(max(scores), 4),
        "evidence_details": details,
        "duplicate_evidence_count": duplicate_count,
        "metadata_complete_count": metadata_complete_count
    }
