from embedder import get_embedding
from vectorstore import VectorStore

def load_docs():
    store = VectorStore(dim=384)
    with open("data/docs.txt", "r", encoding="utf-8") as f:
        docs = f.readlines()
    for doc in docs:
        doc = doc.strip()
        if doc:
            emb = get_embedding(doc)
            store.add(emb, doc)
    return store