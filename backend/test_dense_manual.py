
from retrieval.dense import DenseRetriever


chunks = [
    {
        "chunk_id": 1,
        "page_number": 1,
        "text": "Retrieval augmented generation reduces hallucinations by grounding answers in documents."
    },
    {
        "chunk_id": 2,
        "page_number": 2,
        "text": "Conversational memory helps AI systems understand previous user questions."
    },
    {
        "chunk_id": 3,
        "page_number": 3,
        "text": "Hybrid retrieval combines keyword search and semantic vector search."
    }
]

retriever = DenseRetriever(chunks)

results = retriever.search(
    "How can AI remember earlier conversations?",
    top_k=2
)

for result in results:
    print("Page:", result["page_number"])
    print("Score:", round(result["score"], 4))
    print("Text:", result["text"])
    print("-" * 50)
