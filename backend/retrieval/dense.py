
import numpy as np
import faiss

from embeddings.encoder import generate_embeddings


class DenseRetriever:

    def __init__(self, chunks):
        self.chunks = chunks
        self.index = None

        if not chunks:
            return

        texts = [
            chunk["text"]
            for chunk in chunks
        ]

        embeddings = generate_embeddings(texts)

        embeddings = np.asarray(
            embeddings,
            dtype=np.float32
        )

        dimension = embeddings.shape[1]

        self.index = faiss.IndexFlatIP(dimension)

        self.index.add(
            np.ascontiguousarray(embeddings)
        )

    def search(self, query, top_k=5):

        if self.index is None or not query.strip():
            return []

        query_embedding = generate_embeddings([query])

        query_embedding = np.ascontiguousarray(
            query_embedding,
            dtype=np.float32
        )

        scores, indices = self.index.search(
            query_embedding,
            min(top_k, len(self.chunks))
        )

        results = []

        for score, index in zip(scores[0], indices[0]):

            if index < 0:
                continue

            results.append({
                **self.chunks[int(index)],
                "score": float(score),
                "retrieval_method": "FAISS Dense"
            })

        return results
