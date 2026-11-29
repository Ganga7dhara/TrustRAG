"""Conservative sentence-level factual claim extraction with citation metadata.

This is not atomic claim decomposition. Callers can continue using
extract_claims(answer, max_claims=8) and reading claim_id/text.
"""
import re

CITATION_RE = re.compile(r"\[S([1-9]\d*)\]", re.IGNORECASE)
SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")

ABSTENTION_RE = re.compile(
    r"\b(?:i (?:do not|don't) know|i (?:cannot|can't) (?:answer|provide)|"
    r"not enough (?:information|evidence)|insufficient (?:information|evidence)|"
    r"(?:document|evidence|context) (?:does not|doesn't) (?:say|provide|contain)|"
    r"unable to (?:answer|determine))\b", re.IGNORECASE
)


def is_abstention(answer):
    """Detect common explicit non-answers; not a complete semantic classifier."""
    return bool(ABSTENTION_RE.search(str(answer or "")))


def extract_claims(answer, max_claims=8):
    """Return candidate factual sentences with their original citation IDs.

    The original claim_id/text fields are preserved for existing callers.
    Abstentions are omitted only when they form the entire sentence.
    """
    if not isinstance(answer, str) or not answer.strip():
        return []
    if not isinstance(max_claims, int) or max_claims < 1:
        raise ValueError("max_claims must be a positive integer")

    normalized = re.sub(r"\s+", " ", answer).strip()
    sentences = SENTENCE_BOUNDARY.split(normalized)
    claims = []
    for sentence in sentences:
        citations = list(dict.fromkeys(
            f"S{value}" for value in CITATION_RE.findall(sentence)
        ))
        cleaned = CITATION_RE.sub("", sentence).strip(" -\t\n")
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if not cleaned or cleaned.endswith("?"):
            continue
        # Avoid mistaking a standalone refusal for a factual claim.
        if is_abstention(cleaned):
            continue
        # Do not silently drop short factual sentences such as "Python is interpreted."
        if len(cleaned.split()) < 3:
            continue
        claims.append({
            "claim_id": f"C{len(claims) + 1}",
            "text": cleaned,
            "citations": citations,
        })
        if len(claims) >= max_claims:
            break
    return claims
