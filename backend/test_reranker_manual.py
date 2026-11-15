
from retrieval.reranker import rerank_results


results = [
    {
        "chunk_id": 1,
        "page_number": 1,
        "text": "Hybrid retrieval combines BM25 and semantic search."
    },
    {
        "chunk_id": 2,
        "page_number": 2,
        "text": "Conversational memory stores previous interactions."
    },
    {
        "chunk_id": 3,
        "page_number": 3,
        "text": "FAISS is used for vector similarity search."
    }
]

query = "How does hybrid retrieval combine search methods?"

ranked = rerank_results(query, results, top_k=3)

for item in ranked:
    print("Chunk:", item["chunk_id"])
    print("Rerank score:", round(item["rerank_score"], 4))
    print("Text:", item["text"])
    print("-" * 50)
