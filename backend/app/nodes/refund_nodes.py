import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from app.config import get_settings
from app.tools import agent_tools

logger = logging.getLogger(__name__)


def _get_llm() -> ChatGroq | None:
    settings = get_settings()
    if not settings.groq_api_key:
        return None
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.llm_model,
        temperature=0.2,
    )


async def customer_lookup_node(state: dict[str, Any]) -> dict[str, Any]:
    logs = list(state.get("reasoning_logs", []))
    order_id = state["order_id"]

    customer = await agent_tools.get_customer(order_id)
    if customer:
        logs.append("Order Found")
        logs.append(f"Customer: {customer.get('name')}")
        if customer.get("membership") == "Premium":
            logs.append("Customer Premium Member")
    else:
        logs.append("Order Not Found")
        customer = None

    return {"customer": customer, "reasoning_logs": logs}


async def policy_retrieval_node(state: dict[str, Any]) -> dict[str, Any]:
    logs = list(state.get("reasoning_logs", []))
    query = state.get("user_message", "refund policy eligibility")

    customer = state.get("customer")
    if customer:
        reason = customer.get("refund_request", {}).get("reason", "")
        if reason:
            query = f"{reason} refund policy {query}"

    context = agent_tools.retrieve_policy(query)
    policies = [line for line in context.split("\n") if line.strip()]

    if context and "No policy documents" not in context:
        logs.append("Policy Match Found")
        logs.append("Relevant Policies Retrieved from ChromaDB")
    else:
        logs.append("No Policy Documents Retrieved")

    return {
        "policy_context": context,
        "policies_retrieved": policies[:5],
        "reasoning_logs": logs,
    }


async def eligibility_checker_node(state: dict[str, Any]) -> dict[str, Any]:
    logs = list(state.get("reasoning_logs", []))
    settings = get_settings()
    customer = state.get("customer")

    if not customer:
        logs.append("Eligibility Check Failed - No Customer")
        return {"eligibility": "denied", "reasoning_logs": logs}

    logs.append("Delivery Date Verified")
    days = agent_tools.calculate_days_since_delivery(customer.get("delivery_date", ""))
    max_days = settings.refund_window_days
    if customer.get("membership") == "Premium":
        max_days += settings.premium_extra_days
        logs.append(f"Premium Window Applied ({max_days} days)")

    if days < 0:
        logs.append("Invalid Delivery Date")
        return {"eligibility": "denied", "reasoning_logs": logs}

    if days <= max_days:
        logs.append("Refund Window Valid")
    else:
        logs.append("Refund Window Expired")
        return {"eligibility": "denied", "reasoning_logs": logs}

    if customer.get("is_digital"):
        logs.append("Digital Product - Not Refundable")
        return {"eligibility": "denied", "reasoning_logs": logs}

    reason = customer.get("refund_request", {}).get("reason", "")
    if reason == "Changed Mind":
        logs.append("Changed Mind - Not Eligible")
        return {"eligibility": "denied", "reasoning_logs": logs}

    eligible_reasons = [
        "Damaged Product",
        "Wrong Product",
        "Missing Item",
        "Defective Product",
        "Late Delivery",
    ]
    if reason in eligible_reasons:
        logs.append(f"Reason '{reason}' Eligible")
        return {"eligibility": "eligible", "reasoning_logs": logs}

    if reason == "Expired Refund Window":
        logs.append("Expired Refund Window Claim")
        return {"eligibility": "denied", "reasoning_logs": logs}

    logs.append("Reason Under Review")
    return {"eligibility": "review", "reasoning_logs": logs}


async def evidence_validation_node(state: dict[str, Any]) -> dict[str, Any]:
    logs = list(state.get("reasoning_logs", []))
    customer = state.get("customer")
    order_id = state["order_id"]

    if not customer:
        return {"evidence_valid": False, "reasoning_logs": logs}

    reason = customer.get("refund_request", {}).get("reason", "")
    has_evidence = await agent_tools.verify_uploaded_evidence(order_id)

    if reason == "Damaged Product":
        if has_evidence:
            logs.append("Damage Evidence Verified")
            return {"evidence_valid": True, "reasoning_logs": logs}
        logs.append("Damage Evidence Required - Not Provided")
        return {"evidence_valid": False, "reasoning_logs": logs}

    if reason == "Missing Item":
        logs.append("Order Verification for Missing Item")
        return {"evidence_valid": True, "reasoning_logs": logs}

    if reason in ("Wrong Product", "Defective Product"):
        if has_evidence:
            logs.append("Supporting Evidence Verified")
        else:
            logs.append("Evidence Recommended but Proceeding")
        return {"evidence_valid": True, "reasoning_logs": logs}

    logs.append("Evidence Check Complete")
    return {"evidence_valid": True, "reasoning_logs": logs}


async def decision_node(state: dict[str, Any]) -> dict[str, Any]:
    logs = list(state.get("reasoning_logs", []))
    eligibility = state.get("eligibility")
    evidence_valid = state.get("evidence_valid", False)
    customer = state.get("customer")

    if not customer:
        logs.append("Refund Denied - Order Not Found")
        return {"decision": "denied", "refund_status": "denied", "reasoning_logs": logs}

    if eligibility == "denied":
        logs.append("Refund Denied")
        return {"decision": "denied", "refund_status": "denied", "reasoning_logs": logs}

    if eligibility == "eligible" and evidence_valid:
        logs.append("Refund Approved")
        return {"decision": "approved", "refund_status": "approved", "reasoning_logs": logs}

    if eligibility == "eligible" and not evidence_valid:
        logs.append("Refund Denied - Insufficient Evidence")
        return {"decision": "denied", "refund_status": "denied", "reasoning_logs": logs}

    logs.append("Refund Pending Review")
    return {"decision": "pending", "refund_status": "pending", "reasoning_logs": logs}


async def explanation_generator_node(state: dict[str, Any]) -> dict[str, Any]:
    logs = list(state.get("reasoning_logs", []))
    decision = state.get("decision", "pending")
    customer = state.get("customer")
    policy_context = state.get("policy_context", "")
    user_message = state.get("user_message", "")

    llm = _get_llm()
    name = customer.get("name", "Customer") if customer else "Customer"
    reason = ""
    if customer:
        reason = customer.get("refund_request", {}).get("reason", "Not specified")

    system_prompt = f"""You are a helpful customer support refund agent.
                    Decision: {decision}
                    Customer: {name}
                    Refund Reason: {reason}

                    Use the following policy context (retrieved from knowledge base):
                    {policy_context}

                    Provide a clear, empathetic explanation for the customer. Include specific policy references.
                    If approved, mention 5-7 business day processing time.
                    If denied, explain why and suggest alternatives if applicable.
                    Keep response under 200 words."""

    if llm:
        try:
            response = await llm.ainvoke(
                [SystemMessage(content=system_prompt), HumanMessage(content=user_message or "Explain my refund status")]
            )
            explanation = response.content
        except Exception as e:
            logger.error("LLM explanation failed: %s", e)
            explanation = _fallback_explanation(decision, reason, customer)
    else:
        explanation = _fallback_explanation(decision, reason, customer)

    logs.append("Explanation Generated")
    return {"explanation": explanation, "reasoning_logs": logs}


async def logging_node(state: dict[str, Any]) -> dict[str, Any]:
    order_id = state["order_id"]
    session_id = state["session_id"]
    logs = state.get("reasoning_logs", [])
    decision = state.get("decision", "pending")
    explanation = state.get("explanation", "")

    await agent_tools.save_agent_logs(order_id, session_id, logs)
    await agent_tools.store_decision(order_id, session_id, decision, explanation, logs)

    if decision == "approved":
        await agent_tools.approve_refund(order_id, explanation, logs)
    elif decision == "denied":
        await agent_tools.deny_refund(order_id, explanation, logs)

    return {"reasoning_logs": logs}


def _fallback_explanation(decision: str, reason: str, customer: dict | None) -> str:
    name = customer.get("name", "there") if customer else "there"
    if decision == "approved":
        return (
            f"Hi {name}, your refund request for '{reason}' has been approved. "
            "Based on our policy review and your order details, you qualify for a full refund. "
            "The amount will be credited within 5-7 business days."
        )
    if decision == "denied":
        return (
            f"Hi {name}, after reviewing your refund request for '{reason}', "
            "we're unable to approve it at this time. This may be due to policy restrictions, "
            "missing evidence, or an expired refund window. Please contact support for alternatives."
        )
    return (
        f"Hi {name}, your refund request is under review. "
        "We'll notify you once a final decision is made."
    )
