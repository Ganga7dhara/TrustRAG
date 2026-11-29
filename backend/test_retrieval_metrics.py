
from evaluation.retrieval_metrics import evaluate_retrieval

retrieved_ids = [
    "chunk_1",
    "chunk_2",
    "chunk_3",
    "chunk_4",
    "chunk_5",
]

relevant_ids = {
    "chunk_2",
    "chunk_4",
    "chunk_7",
}

result = evaluate_retrieval(
    retrieved_ids=retrieved_ids,
    relevant_ids=relevant_ids,
    k=5,
)

print("\nTrustRAG Retrieval Evaluation")
print("----------------------------")

for metric, value in result.items():
    print(f"{metric}: {value}")

assert result["precision_at_k"] == 0.4
assert result["recall_at_k"] == 0.6667
assert result["reciprocal_rank"] == 0.5
assert result["ndcg_at_k"] == 0.4982

print("\nAll retrieval metric tests passed!")
