
import re

from rank_bm25 import BM25Okapi


def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


class BM25Retriever:
    def __init__(self, chunks):
        self.chunks = chunks
        self.index = None

        if chunks:
            tokenized_corpus = [
                tokenize(chunk["text"])
                for chunk in chunks
            ]

            self.index = BM25Okapi(tokenized_corpus)

    def search(self, query, top_k=5):
        if self.index is None or not query.strip():
            return []

        scores = self.index.get_scores(tokenize(query))

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )

        results = []

        for i in ranked_indices[:top_k]:
            if scores[i] <= 0:
                continue

            results.append({
                **self.chunks[i],
                "score": float(scores[i]),
                "retrieval_method": "BM25"
            })

        return results
