
import re


def tokenize(text):
    return set(
        re.findall(r"\b\w+\b", str(text).lower())
    )


def assess_evidence_quality(query, evidence):
    """
    Calculate lexical relevance and evidence coverage.

    These are diagnostic measurements, not
    calibrated probabilities of correctness.
    """

    query_tokens = tokenize(query)

    if not evidence:
        return {
            "evidence_count": 0,
            "average_relevance": 0.0,
            "max_relevance": 0.0,
            "evidence_details": []
        }

    details = []

    for index, item in enumerate(evidence, start=1):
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

        details.append({
            "reference": item.get(
                "reference",
                f"S{index}"
            ),
            "page_number": item.get("page_number"),
            "chunk_id": item.get("chunk_id"),
            "lexical_relevance": round(overlap, 4)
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
        "evidence_details": details
    }
