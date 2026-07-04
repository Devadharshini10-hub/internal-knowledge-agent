import os
import json
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from groq import Groq
from ingest import load_docs
from embedder import get_embedding
from graph import run_agent
from utils import redact_pii

load_dotenv(override=True)

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

app = FastAPI()
store = None

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SIMILARITY_THRESHOLD = 1.2

@app.on_event("startup")
def startup():
    global store
    store = load_docs()

@app.get("/ask")
async def ask(question: str):
    # ... unchanged, leave exactly as is ...
    pass

@app.get("/ask-stream")
async def ask_stream(question: str):
    # ... unchanged, leave exactly as is ...
    pass

@app.get("/ask-agent")
async def ask_agent(question: str, authorized: bool = False):
    """
    v2 endpoint: routes the question through the multi-agent graph
    (router -> retrieval/tool -> synthesizer -> verifier) instead of the
    fixed RAG-only path used by /ask.

    authorized=True bypasses PII redaction (default: False, redacted)
    """
    try:
        result = run_agent(question, store)

        safe_answer = redact_pii(result["answer"], authorized=authorized)

        return {
            "answer": safe_answer,
            "route": result["route"],
            "sources": result.get("sources") or [],
            "tool_result": result.get("tool_result"),
            "verification": result.get("verification"),
            "retries": result.get("retry_count", 0),
            "pii_redacted": safe_answer != result["answer"],
        }
    except Exception as e:
        return {"error": str(e)}