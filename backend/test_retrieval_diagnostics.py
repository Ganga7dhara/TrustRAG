
from evaluation.retrieval_diagnostics import inspect_rankings


def make_results(ids):
    return [
        {
            "chunk_id": chunk_id,
            "page_number": 1,
            "score": 0.5,
            "text": f"Chunk {chunk_id}",
        }
        for chunk_id in ids
    ]


diagnostics = inspect_rankings(
    bm25_results=make_results([0, 1, 2, 3, 4]),
    dense_results=make_results([3, 4, 5, 6, 7]),
    fused_results=make_results([0, 3, 4, 1, 5]),
    hybrid_results=make_results([3, 5, 4, 0, 6]),
    relevant_chunk_ids=[1, 3],
)

assert diagnostics["bm25"]["relevant_retrieved"] == [1, 3]
assert diagnostics["dense"]["relevant_missing"] == [1]
assert diagnostics["rrf_before_reranking"]["relevant_missing"] == []
assert diagnostics["hybrid_after_reranking"]["relevant_missing"] == [1]

print("Retrieval diagnostics test passed!")
print()

for method, result in diagnostics.items():
    print(method)
    print("Retrieved relevant:", result["relevant_retrieved"])
    print("Missing relevant:", result["relevant_missing"])
    print()
