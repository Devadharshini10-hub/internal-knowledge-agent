"""
Verifier Agent
--------------
Second LLM pass that checks whether the synthesizer's answer is actually
grounded in the provided context (document chunks and/or tool results).

This directly targets hallucination: rather than trusting the first answer,
a separate call is asked to audit it against the same evidence the
synthesizer saw, and flags anything unsupported.

Design choice: the verifier does NOT regenerate the answer itself, it grades
it. graph.py decides what to do with a "fail" grade (e.g. trigger one
re-retrieval/re-synthesis cycle, or surface the gap to the user honestly).
"""

import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv(override=True)
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

VERIFY_PROMPT = """You are a strict fact-checking auditor.

Below is a question, the evidence that was available to answer it, and a
draft answer. Check whether EVERY factual claim in the draft answer is
actually supported by the evidence. Minor phrasing/summarizing is fine;
invented facts, numbers, names, or statuses that don't appear in the
evidence are NOT fine.

IMPORTANT: if the evidence indicates that no matching record was found
(e.g. a tool result with "found": false, or empty document context), and
the draft answer honestly says the information wasn't found / doesn't
exist, that IS grounded — an honest "not found" is a correct, supported
answer, not a hallucination. Only mark "grounded": false if the answer
states something AS IF it were found in the evidence when it was not.

Respond with ONLY a JSON object in this exact format:
{{"grounded": true, "issues": []}}
or
{{"grounded": false, "issues": ["specific unsupported claim 1", "specific unsupported claim 2"]}}

Evidence (document context):
{doc_context}

Evidence (tool results):
{tool_context}

Question: {question}

Draft answer:
{answer}
"""


def verify(question: str, answer: str, doc_context: str = "", tool_result: dict = None) -> dict:
    tool_context = "None"
    if tool_result and tool_result.get("tool"):
        tool_context = json.dumps(tool_result["result"], indent=2)

    prompt = VERIFY_PROMPT.format(
        doc_context=doc_context if doc_context else "None",
        tool_context=tool_context,
        question=question,
        answer=answer,
    )

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        raw = response.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(raw)

        if "grounded" not in parsed:
            raise ValueError("missing 'grounded' key")
        return parsed

    except Exception as e:
        # Fail safe: if the verifier itself breaks, don't silently pass —
        # flag it so a human/dev notices rather than shipping an unchecked answer.
        return {"grounded": False, "issues": [f"verifier error, treat as unverified: {e}"]}