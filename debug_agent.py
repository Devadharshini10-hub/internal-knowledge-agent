from ingest import load_docs
from graph import run_agent

store = load_docs()
result = run_agent("What is the contact email for IT support?", store)

print("Route:", result["route"])
print("Doc context:", repr(result.get("doc_context")))
print("Sources:", result.get("sources"))
print("Answer:", result["answer"])
print("Verification:", result["verification"])