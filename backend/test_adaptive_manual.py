
from adaptive_retrieval.strategy import analyze_query

questions = [
    'What does "BM25" mean?',
    "Explain conversational memory",
    "How does hybrid retrieval improve accuracy?",
    "Compare BM25 and FAISS"
]

for question in questions:
    result = analyze_query(question)

    print("\nQuestion:", question)
    print("Strategy:", result["strategy"])
    print("Reason:", result["reason"])
