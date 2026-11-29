
from unittest.mock import patch

from evaluation.ablation_study import run_ablation_study


chunks = [
    {
        "chunk_id": index,
        "page_number": 1,
        "text": f"Test chunk {index}",
    }
    for index in range(6)
]


def fake_bm25_search(self, query, top_k):
    return [
        {**chunks[i], "score": 1.0}
        for i in [0, 1, 2, 3, 4, 5][:top_k]
    ]


def fake_dense_search(document_id, query, chunks, top_k):
    return [
        {**chunks[i], "score": 0.5}
        for i in [1, 2, 3, 4, 5, 0][:top_k]
    ]


def fake_rerank(query, results, top_k=5):
    return list(reversed(results))[:top_k]


with patch(
    "evaluation.ablation_study.BM25Retriever.search",
    fake_bm25_search,
), patch(
    "evaluation.ablation_study.search_faiss_index",
    fake_dense_search,
), patch(
    "evaluation.ablation_study.rerank_results",
    fake_rerank,
):
    result = run_ablation_study(
        document_id="test-document",
        query="What is the objective?",
        chunks=chunks,
        relevant_chunk_ids=[1, 3],
        top_k=5,
    )

    assert len(result["configurations"]) == 4

    for configuration in result["configurations"].values():
        assert "metrics" in configuration
        assert "retrieved_chunk_ids" in configuration

    print("Ablation study test passed!")

    for method, configuration in result["configurations"].items():
        print(method, configuration["metrics"])
