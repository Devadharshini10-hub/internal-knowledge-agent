import faiss
import numpy as np

class VectorStore:
    def __init__(self, dim):
        self.index = faiss.IndexFlatL2(dim)
        self.texts = []

    def add(self, embedding, text):
        self.index.add(np.array([embedding]).astype('float32'))
        self.texts.append(text)

    def search(self, query_embedding, k=3):
        D, I = self.index.search(
            np.array([query_embedding]).astype('float32'), k
        )
        results = []
        for dist, idx in zip(D[0], I[0]):
            results.append({
                "text": self.texts[int(idx)],
                "line_number": int(idx) + 1,
                "distance": float(dist)
            })
        return results