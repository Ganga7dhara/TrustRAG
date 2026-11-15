
from confidence.confidence_scorer import (
    calculate_confidence
)

query = "What is hybrid retrieval?"

evidence = [
    {
        "reference": "S1",
        "page_number": 1,
        "chunk_id": 1,
        "text": (
            "Hybrid retrieval combines sparse "
            "keyword-based and dense semantic retrieval."
        )
    }
]

verification = {
    "claims": [
        {
            "claim_id": "C1",
            "claim": (
                "Hybrid retrieval combines sparse "
                "and dense retrieval."
            ),
            "label": "supported",
            "references": ["S1"],
            "review_required": False
        }
    ]
}

sources = [
    {
        "reference": "S1",
        "page_number": 1,
        "chunk_id": 1
    }
]

result = calculate_confidence(
    query=query,
    evidence=evidence,
    verification=verification,
    sources=sources
)

import json

print(json.dumps(result, indent=2))

assert result["claim_support_ratio"] == 1.0
assert result["citation_validity_ratio"] == 1.0
assert result["evidence_quality"]["evidence_count"] == 1

print("\nCONFIDENCE MODULE TEST: PASS")
