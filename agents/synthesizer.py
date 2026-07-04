"""
Synthesizer Agent
-----------------
Takes whatever combination of:
  - retrieved document chunks (from agents/retrieval.py)
  - live tool results (from agents/tool_agent.py)
and drafts a single coherent answer using Groq's llama-3.1-8b-instant.

Kept as its own module so the verifier can re-invoke it for a second pass
if grounding fails (e.g. "answer again, but only using the context below").
"""

import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv(override=True)
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SYNTH_PROMPT = """You are a helpful internal knowledge assistant.

Answer the user's question using ONLY the information provided below.
If document context is provided, cite line numbers like [Line X].
If tool results are provided, state them plainly (e.g. "Ticket TICKET-101 is currently In Progress, assigned to Priya Sharma").
If neither source contains enough information, say so honestly instead of guessing.

Document context:
{doc_context}

Tool results:
{tool_context}

Question: {question}

Answer:"""


def synthesize(question: str, doc_context: str = "", tool_result: dict = None) -> str:
    tool_context = "None"
    if tool_result and tool_result.get("tool"):
        tool_context = json.dumps(tool_result["result"], indent=2)

    prompt = SYNTH_PROMPT.format(
        doc_context=doc_context if doc_context else "None",
        tool_context=tool_context,
        question=question,
    )

    response = groq_client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content