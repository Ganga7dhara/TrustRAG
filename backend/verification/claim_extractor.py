
import re


def extract_claims(answer, max_claims=8):
    """
    Extract candidate factual statements from an answer.

    This is sentence-level extraction, not full
    atomic factual claim decomposition.
    """

    if not answer or not answer.strip():
        return []

    cleaned = re.sub(
        r"\[S\d+\]",
        "",
        answer
    )

    cleaned = re.sub(
        r"\s+",
        " ",
        cleaned
    ).strip()

    sentences = re.split(
        r"(?<=[.!?])\s+",
        cleaned
    )

    claims = []

    for sentence in sentences:
        sentence = sentence.strip(" -\t\n")

        if not sentence:
            continue

        # Ignore headings and very short fragments
        if len(sentence.split()) < 5:
            continue

        if sentence.endswith("?"):
            continue

        claims.append({
            "claim_id": f"C{len(claims) + 1}",
            "text": sentence
        })

        if len(claims) >= max_claims:
            break

    return claims
