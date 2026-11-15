
from confidence.evidence_quality import (
    assess_evidence_quality
)


def calculate_confidence(
    query,
    evidence,
    verification,
    sources=None
):
    """
    Create an explainable evidence-quality assessment.

    Scores are heuristic diagnostics and must not
    be interpreted as factual accuracy probabilities.
    """

    quality = assess_evidence_quality(
        query,
        evidence
    )

    claims = verification.get("claims", [])
    total = len(claims)

    supported = sum(
        item.get("label") == "supported"
        for item in claims
    )

    contradicted = sum(
        item.get("label") == "contradicted"
        for item in claims
    )

    review_required = sum(
        bool(item.get("review_required"))
        for item in claims
    )

    support_ratio = (
        supported / total if total else 0.0
    )

    contradiction_ratio = (
        contradicted / total if total else 0.0
    )

    source_ids = {
        item.get("reference")
        for item in (sources or [])
        if item.get("reference")
    }

    claim_references = [
        ref
        for claim in claims
        for ref in claim.get("references", [])
    ]

    valid_references = sum(
        ref in source_ids
        for ref in claim_references
    )

    citation_validity = (
        valid_references / len(claim_references)
        if claim_references else None
    )

    # Heuristic composite diagnostic score
    # Not a probability of correctness.
    score = (
        0.35 * support_ratio
        + 0.25 * quality["average_relevance"]
        + 0.20 * (1.0 - contradiction_ratio)
        + 0.20 * (
            citation_validity
            if citation_validity is not None
            else 0.0
        )
    )

    score = round(score, 4)

    if total == 0 or not evidence:
        assessment = "insufficient_evidence"
    elif review_required > 0:
        assessment = "manual_review_required"
    elif contradicted > 0:
        assessment = "contradictions_detected"
    elif score >= 0.75:
        assessment = "strong_evidence_indicators"
    elif score >= 0.45:
        assessment = "moderate_evidence_indicators"
    else:
        assessment = "weak_evidence_indicators"

    return {
        "assessment": assessment,
        "heuristic_score": score,
        "claim_support_ratio": round(
            support_ratio, 4
        ),
        "contradiction_ratio": round(
            contradiction_ratio, 4
        ),
        "citation_validity_ratio": (
            round(citation_validity, 4)
            if citation_validity is not None
            else None
        ),
        "manual_review_claims": review_required,
        "evidence_quality": quality,
        "limitations": (
            "This is a heuristic diagnostic score, "
            "not a calibrated confidence probability. "
            "Lexical overlap does not establish "
            "semantic relevance, and citation existence "
            "does not establish factual support."
        )
    }
