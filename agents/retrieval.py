"""
Retrieval Agent
---------------
Thin wrapper around your existing FAISS VectorStore (vectorstore.py / embedder.py).
Kept separate so the graph can call it as one node, and so it's easy to later
swap in hybrid search (FAISS + BM25 + cross-encoder re-rank) without touching
the router/synthesizer/verifier.
"""

from embedder import get_embedding

SIMILARITY_THRESHOLD = 1.2  # same threshold used in your original api.py


def retrieve(question: str, store, k: int = 3) -> dict:
    """
    Returns:
      {
        "context": str,         # formatted context block for the LLM prompt
        "sources": list[dict],  # raw chunks with line numbers + distance
        "no_match": bool
      }
    """
    q_emb = get_embedding(question)
    results = store.search(q_emb, k=k)

    best_distance = min(r["distance"] for r in results)
    no_match = best_distance > SIMILARITY_THRESHOLD

    sources = [
        {"line_number": r["line_number"], "text": r["text"], "distance": r["distance"]}
        for r in results
    ]

    if no_match:
        return {"context": "", "sources": sources, "no_match": True}

    context = "\n".join([f"[Line {r['line_number']}] {r['text']}" for r in results])
    return {"context": context, "sources": sources, "no_match": False}
