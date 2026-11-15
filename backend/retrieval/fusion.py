
def reciprocal_rank_fusion(
    bm25_results,
    dense_results,
    top_k=5,
    k=60
):
    fused = {}

    for method, results in [
        ("BM25", bm25_results),
        ("FAISS Dense", dense_results)
    ]:
        for rank, result in enumerate(results, start=1):
            chunk_id = result["chunk_id"]

            if chunk_id not in fused:
                fused[chunk_id] = {
                    **result,
                    "score": 0.0,
                    "retrieval_methods": []
                }

            fused[chunk_id]["score"] += 1 / (k + rank)

            fused[chunk_id]["retrieval_methods"].append(
                method
            )

    ranked = sorted(
        fused.values(),
        key=lambda item: item["score"],
        reverse=True
    )

    return ranked[:top_k]
