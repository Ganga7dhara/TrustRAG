
from evaluation.retrieval_evaluator import compare_retrievers


# Synthetic retrieval results for integration testing.
bm25_results = [
    {"chunk_id": "chunk_1", "score": 3.2},
    {"chunk_id": "chunk_3", "score": 2.7},
    {"chunk_id": "chunk_2", "score": 1.5},
]

dense_results = [
    {"chunk_id": "chunk_2", "score": 0.92},
    {"chunk_id": "chunk_4", "score": 0.85},
    {"chunk_id": "chunk_1", "score": 0.78},
]

hybrid_results = [
    {"chunk_id": "chunk_2", "score": 0.032},
    {"chunk_id": "chunk_1", "score": 0.031},
    {"chunk_id": "chunk_4", "score": 0.016},
]

# Independently labeled relevant evidence.
relevant_chunk_ids = {
    "chunk_2",
    "chunk_4",
}

comparison = compare_retrievers(
    bm25_results=bm25_results,
    dense_results=dense_results,
    hybrid_results=hybrid_results,
    relevant_chunk_ids=relevant_chunk_ids,
    k=3,
)

print("\nTrustRAG Retrieval Comparison")
print("=" * 45)

for method, metrics in comparison.items():
    print(f"\nMethod: {method.upper()}")

    for metric, value in metrics.items():
        print(f"  {metric}: {value}")

assert comparison["bm25"]["precision_at_k"] == 0.3333
assert comparison["dense"]["precision_at_k"] == 0.6667
assert comparison["hybrid"]["precision_at_k"] == 0.6667

assert comparison["bm25"]["reciprocal_rank"] == 0.3333
assert comparison["dense"]["reciprocal_rank"] == 1.0
assert comparison["hybrid"]["reciprocal_rank"] == 1.0

print("\nAll retrieval comparison tests passed!")
