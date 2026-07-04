"""
Graph Orchestration
--------------------
Wires together: router -> (retrieval OR tool) -> synthesizer -> verifier
                                                                     |
                                                          (one retry on fail)

This is the file that turns five separate Python modules into an actual
agentic pipeline. Each node reads/writes a shared state dict, which is the
standard LangGraph pattern.
"""

from typing import TypedDict, Optional, Any
from langgraph.graph import StateGraph, END

from agents.router import route_query
from agents.retrieval import retrieve
from agents.tool_agent import call_tool
from agents.synthesizer import synthesize
from agents.verifier import verify

MAX_RETRIES = 1  # one re-attempt before giving up honestly


class AgentState(TypedDict):
    question: str
    store: Any
    route: Optional[str]
    doc_context: Optional[str]
    sources: Optional[list]
    no_match: Optional[bool]
    tool_result: Optional[dict]
    answer: Optional[str]
    verification: Optional[dict]
    retry_count: int


def router_node(state: AgentState) -> AgentState:
    decision = route_query(state["question"])
    state["route"] = decision["route"]
    return state


def retrieval_node(state: AgentState) -> AgentState:
    result = retrieve(state["question"], state["store"])
    state["doc_context"] = result["context"]
    state["sources"] = result["sources"]
    state["no_match"] = result["no_match"]
    state["tool_result"] = None
    return state


def tool_node(state: AgentState) -> AgentState:
    state["tool_result"] = call_tool(state["question"])
    state["doc_context"] = ""
    state["sources"] = []
    return state


def synthesizer_node(state: AgentState) -> AgentState:
    answer = synthesize(
        question=state["question"],
        doc_context=state.get("doc_context", ""),
        tool_result=state.get("tool_result"),
    )
    state["answer"] = answer
    return state


def verifier_node(state: AgentState) -> AgentState:
    verdict = verify(
        question=state["question"],
        answer=state["answer"],
        doc_context=state.get("doc_context", ""),
        tool_result=state.get("tool_result"),
    )
    state["verification"] = verdict
    return state


def route_decision(state: AgentState) -> str:
    """Conditional edge after router_node."""
    return "tool" if state["route"] == "action" else "retrieval"


def verification_decision(state: AgentState) -> str:
    """Conditional edge after verifier_node: retry once, then stop."""
    grounded = state["verification"].get("grounded", False)
    if grounded:
        return "end"
    if state["retry_count"] < MAX_RETRIES:
        return "retry"
    return "end"


def increment_retry(state: AgentState) -> AgentState:
    state["retry_count"] += 1
    return state


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("router", router_node)
    graph.add_node("retrieval", retrieval_node)
    graph.add_node("tool", tool_node)
    graph.add_node("synthesizer", synthesizer_node)
    graph.add_node("verifier", verifier_node)
    graph.add_node("increment_retry", increment_retry)

    graph.set_entry_point("router")

    graph.add_conditional_edges(
        "router",
        route_decision,
        {"retrieval": "retrieval", "tool": "tool"},
    )

    graph.add_edge("retrieval", "synthesizer")
    graph.add_edge("tool", "synthesizer")
    graph.add_edge("synthesizer", "verifier")

    graph.add_conditional_edges(
        "verifier",
        verification_decision,
        {"retry": "increment_retry", "end": END},
    )

    graph.add_conditional_edges(
        "increment_retry",
        route_decision,
        {"retrieval": "retrieval", "tool": "tool"},
    )

    return graph.compile()


compiled_graph = build_graph()


def run_agent(question: str, store) -> dict:
    """
    Entry point used by api.py.
    Returns the final state dict with answer, sources, route, and verification info.
    """
    initial_state: AgentState = {
        "question": question,
        "store": store,
        "route": None,
        "doc_context": None,
        "sources": None,
        "no_match": None,
        "tool_result": None,
        "answer": None,
        "verification": None,
        "retry_count": 0,
    }
    final_state = compiled_graph.invoke(initial_state)
    return final_state


if __name__ == "__main__":
    from ingest import load_docs
    store = load_docs()

    for q in [
        "What's the status of TICKET-101?",
        "Who is on call today?",
        "What is the company's remote work policy?",
    ]:
        print("=" * 60)
        print("Q:", q)
        result = run_agent(q, store)
        print("Route:", result["route"])
        print("Answer:", result["answer"])
        print("Verification:", result["verification"])