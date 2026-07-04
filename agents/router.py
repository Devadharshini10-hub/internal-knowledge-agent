"""
Router Agent — classifies incoming queries as either:
  - "lookup": needs document retrieval (RAG over docs.txt)
  - "action": needs live data (ticket status, on-call schedule, etc.)

This is the decision-making step that turns a plain RAG pipeline into
an agentic system: the LLM is choosing a path, not just retrieving.
"""
import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv(override=True)
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

ROUTER_PROMPT = """You are a routing classifier for an internal knowledge assistant.

Classify the user's question into exactly one category:
- "lookup": the question can be answered from internal documentation
  (policies, processes, definitions, how-to guides, general knowledge).
- "action": the question needs live, real-time data such as a specific
  ticket's status, who is currently on-call, or anything time-sensitive
  that a static document would not contain.

Examples:
Q: "What is our remote work policy?" -> lookup
Q: "What's the status of JIRA-101?" -> action
Q: "Who's on call today?" -> action
Q: "How do I request PTO?" -> lookup
Q: "What's the priority of ticket JIRA-102?" -> action

Respond with ONLY a JSON object, no other text:
{{"route": "lookup" or "action", "reasoning": "<one short sentence>"}}

User question: {question}
"""


def route_query(question: str) -> dict:
    """
    Returns a dict like:
      {"route": "lookup" | "action", "reasoning": "..."}
    Defaults to "lookup" if the LLM response can't be parsed,
    since document retrieval is the safer fallback.
    """
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "user", "content": ROUTER_PROMPT.format(question=question)}
            ],
            temperature=0,  # deterministic routing
        )
        raw = response.choices[0].message.content.strip()

        # Models sometimes wrap JSON in ```json fences — strip those defensively
        if raw.startswith("```"):
            raw = raw.strip("`")
            raw = raw.replace("json", "", 1).strip()

        parsed = json.loads(raw)
        if parsed.get("route") not in ("lookup", "action"):
            raise ValueError("invalid route value")
        return parsed

    except Exception as e:
        # Fail safe: default to lookup, surface the error for debugging/demo purposes
        return {
            "route": "lookup",
            "reasoning": f"Router fallback (parse error: {e})",
        }


if __name__ == "__main__":
    # Quick manual test — run with: python agents/router.py
    test_questions = [
        "What is our leave policy?",
        "What's the status of JIRA-101?",
        "Who's on call today?",
        "How do I set up the dev environment?",
    ]
    for q in test_questions:
        result = route_query(q)
        print(f"Q: {q}\n  -> {result}\n")