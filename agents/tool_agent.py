"""
Tool-Use Agent
--------------
Gives the system the ability to call "live" internal tools.
For the portfolio demo this reads from data/tickets.json, but it's written
so the lookup functions are the seam where you'd swap in a real Jira/Confluence
API call later (same return shape, different implementation).

Two tools are exposed:
  - get_ticket_status(ticket_id)
  - get_on_call(date=None)

A tiny keyword-based dispatcher decides which tool to call based on the
question text. In a production system this dispatch would itself be an LLM
function-calling step; kept simple here so the demo is fast and inspectable.
"""

import json
import re
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "tickets.json"


def _load_data() -> dict:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_ticket_status(ticket_id: str) -> dict:
    data = _load_data()
    ticket = data["tickets"].get(ticket_id.upper())
    if not ticket:
        return {"found": False, "message": f"No ticket found with ID {ticket_id}"}
    return {"found": True, "ticket_id": ticket_id.upper(), **ticket}


def get_on_call(date: str = None) -> dict:
    data = _load_data()
    if date is None:
        return {"engineer": data["on_call"]["current"], "date": "today"}
    for entry in data["on_call"]["schedule"]:
        if entry["date"] == date:
            return {"engineer": entry["engineer"], "date": date}
    return {"engineer": None, "date": date, "message": "No schedule entry for that date"}


def call_tool(question: str) -> dict:
    """
    Very small dispatcher: inspects the question for a ticket ID pattern or
    on-call keywords and calls the right tool. Returns a dict with a 'tool'
    name and 'result' payload so the synthesizer can cite what was used.
    """
    ticket_match = re.search(r"TICKET-\d+", question, re.IGNORECASE)
    if ticket_match:
        ticket_id = ticket_match.group(0)
        return {"tool": "get_ticket_status", "result": get_ticket_status(ticket_id)}

    if "on call" in question.lower() or "on-call" in question.lower():
        return {"tool": "get_on_call", "result": get_on_call()}

    return {"tool": None, "result": {"message": "No matching tool found for this query."}}


if __name__ == "__main__":
    print(call_tool("What's the status of TICKET-101?"))
    print(call_tool("Who is on call today?"))
    print(call_tool("Something unrelated"))
    