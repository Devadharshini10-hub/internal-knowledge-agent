from ingest import load_docs
from embedder import get_embedding

store = load_docs()
q = get_embedding("What is the contact email for IT support?")
results = store.search(q, k=7)

for r in results:
    print(r["line_number"], round(r["distance"], 3), "-", r["text"])