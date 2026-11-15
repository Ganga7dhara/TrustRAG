
from functools import lru_cache

from sentence_transformers import CrossEncoder


@lru_cache(maxsize=1)
def get_reranker():
    return CrossEncoder(
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )


def rerank_results(query, results, top_k=5):
    if not results or not query.strip():
        return []

    model = get_reranker()

    pairs = [
        (query, result["text"])
        for result in results
    ]

    scores = model.predict(pairs)

    ranked_results = []

    for result, score in zip(results, scores):
        ranked_results.append({
            **result,
            "rerank_score": float(score)
        })

    ranked_results.sort(
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    return ranked_results[:top_k]
