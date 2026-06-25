import uuid
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.nodes import refund_nodes


class RefundAgentState(TypedDict, total=False):
    order_id: str
    session_id: str
    user_message: str
    customer: dict[str, Any] | None
    policy_context: str
    policies_retrieved: list[str]
    reasoning_logs: list[str]
    eligibility: str | None
    evidence_valid: bool
    decision: str | None
    explanation: str
    refund_status: str | None


def build_refund_graph():
    graph = StateGraph(RefundAgentState)

    graph.add_node("lookup_customer", refund_nodes.customer_lookup_node)
    graph.add_node("retrieve_policies", refund_nodes.policy_retrieval_node)
    graph.add_node("check_eligibility", refund_nodes.eligibility_checker_node)
    graph.add_node("validate_evidence", refund_nodes.evidence_validation_node)
    graph.add_node("decide", refund_nodes.decision_node)
    graph.add_node("generate_explanation", refund_nodes.explanation_generator_node)
    graph.add_node("save_logs", refund_nodes.logging_node)

    graph.set_entry_point("lookup_customer")
    graph.add_edge("lookup_customer", "retrieve_policies")
    graph.add_edge("retrieve_policies", "check_eligibility")
    graph.add_edge("check_eligibility", "validate_evidence")
    graph.add_edge("validate_evidence", "decide")
    graph.add_edge("decide", "generate_explanation")
    graph.add_edge("generate_explanation", "save_logs")
    graph.add_edge("save_logs", END)

    return graph.compile()


_refund_graph = None


def get_refund_graph():
    global _refund_graph
    if _refund_graph is None:
        _refund_graph = build_refund_graph()
    return _refund_graph


async def run_refund_agent(
    order_id: str,
    user_message: str,
    session_id: str | None = None,
) -> dict[str, Any]:
    graph = get_refund_graph()
    sid = session_id or str(uuid.uuid4())

    initial_state: RefundAgentState = {
        "order_id": order_id,
        "session_id": sid,
        "user_message": user_message,
        "reasoning_logs": [],
        "evidence_valid": False,
    }

    result = await graph.ainvoke(initial_state)
    return {
        "session_id": sid,
        "response": result.get("explanation", ""),
        "decision": result.get("decision"),
        "refund_status": result.get("refund_status"),
        "reasoning_logs": result.get("reasoning_logs", []),
        "policy_context": result.get("policy_context", ""),
    }
