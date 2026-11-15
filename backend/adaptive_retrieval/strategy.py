
import re


def analyze_query(query: str):
    """
    Select a retrieval strategy using
    transparent, rule-based query analysis.
    """

    query = query.strip()
    lower_query = query.lower()

    if not query:
        raise ValueError("Query cannot be empty")

    # Detect exact identifiers or quoted phrases
    exact_match = bool(
        re.search(r'"[^"]+"', query)
        or re.search(r"\b[A-Z]{2,}[-_]?\d+\b", query)
    )

    # Detect complex questions
    complex_terms = [
        "compare", "difference", "relationship",
        "advantages and disadvantages",
        "why", "how does", "explain in detail",
        "multiple", "analyze"
    ]

    is_complex = any(
        term in lower_query
        for term in complex_terms
    )

    if exact_match:
        strategy = "bm25"
        reason = "Query contains an exact phrase or identifier"

    elif is_complex:
        strategy = "hybrid"
        reason = "Query requires broader contextual retrieval"

    else:
        strategy = "dense"
        reason = "Semantic retrieval selected for general query"

    return {
        "strategy": strategy,
        "reason": reason,
        "query": query
    }
