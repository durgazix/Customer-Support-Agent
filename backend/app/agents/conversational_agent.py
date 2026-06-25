import logging
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from app.agents.conversation_store import REASON_KEYWORDS, get_or_create_session, save_session
from app.config import get_settings
from app.nodes import refund_nodes
from app.tools import agent_tools

logger = logging.getLogger(__name__)


def _get_llm() -> ChatGroq | None:
    settings = get_settings()
    if not settings.groq_api_key:
        return None
    return ChatGroq(api_key=settings.groq_api_key, model=settings.llm_model, temperature=0.4)


def _detect_reason(text: str, messages: list[dict]) -> str | None:
    combined = " ".join(
        m["content"] for m in messages if m["role"] == "user"
    ).lower() + " " + text.lower()

    for reason, keywords in REASON_KEYWORDS.items():
        if any(kw in combined for kw in keywords):
            return reason
    return None


def _user_message_count(session: dict) -> int:
    return sum(1 for m in session["messages"] if m["role"] == "user")


async def _run_single_validation(session: dict[str, Any], user_message: str) -> list[str]:
    """Run at most ONE validation step for this conversation turn."""
    logs: list[str] = []
    phase = session["phase"]
    steps = session.setdefault("steps_done", [])
    order_id = session["order_id"]

    if phase == "greeting" and "order_lookup" not in steps:
        customer = await agent_tools.get_customer(order_id)
        session["customer"] = customer
        steps.append("order_lookup")
        if customer:
            logs.append("Order Found")
            logs.append(f"Customer: {customer.get('name')}")
            if customer.get("membership") == "Premium":
                logs.append("Customer Premium Member")
            crm_reason = customer.get("refund_request", {}).get("reason")
            if crm_reason and not session.get("refund_reason"):
                session["refund_reason"] = crm_reason
        else:
            logs.append("Order Not Found")
        session["phase"] = "listening"
        return logs

    if not session.get("refund_reason"):
        detected = _detect_reason(user_message, session["messages"])
        if detected:
            session["refund_reason"] = detected
            logs.append(f"Issue Identified: {detected}")

    if phase == "listening" and session.get("refund_reason") and "policy" not in steps:
        query = f"{session['refund_reason']} {user_message}"
        session["policy_context"] = agent_tools.retrieve_policy(query)
        steps.append("policy")
        logs.append("Relevant Policies Retrieved from ChromaDB")
        session["phase"] = "policy_explained"
        return logs

    if phase == "policy_explained" and "eligibility" not in steps:
        customer = dict(session.get("customer") or {})
        if session.get("refund_reason"):
            customer.setdefault("refund_request", {})
            customer["refund_request"]["reason"] = session["refund_reason"]
        state = {
            "order_id": order_id,
            "customer": customer,
            "reasoning_logs": [],
        }
        result = await refund_nodes.eligibility_checker_node(state)
        session["eligibility"] = result.get("eligibility")
        logs.extend(result.get("reasoning_logs", []))
        steps.append("eligibility")

        eligibility = session["eligibility"]
        reason = session.get("refund_reason", "")
        if eligibility == "denied":
            session["phase"] = "deciding"
        elif reason == "Damaged Product":
            session["phase"] = "evidence"
        else:
            session["phase"] = "deciding"
        return logs

    if phase == "evidence":
        customer = dict(session.get("customer") or {})
        if session.get("refund_reason"):
            customer.setdefault("refund_request", {})
            customer["refund_request"]["reason"] = session["refund_reason"]
        state = {
            "order_id": order_id,
            "customer": customer,
            "reasoning_logs": [],
        }
        result = await refund_nodes.evidence_validation_node(state)
        session["evidence_valid"] = result.get("evidence_valid", False)
        new_logs = result.get("reasoning_logs", [])
        logs.extend(new_logs)
        if session["evidence_valid"]:
            if "evidence" not in steps:
                steps.append("evidence")
            session["phase"] = "deciding"
        else:
            if not any("Awaiting" in l or "Required" in l for l in logs):
                logs.append("Awaiting Customer Evidence")
        return logs

    if phase == "deciding" and "decision" not in steps:
        customer = dict(session.get("customer") or {})
        if session.get("refund_reason"):
            customer.setdefault("refund_request", {})
            customer["refund_request"]["reason"] = session["refund_reason"]
        state = {
            "order_id": order_id,
            "customer": customer,
            "eligibility": session.get("eligibility"),
            "evidence_valid": session.get("evidence_valid", False),
            "reasoning_logs": [],
        }
        result = await refund_nodes.decision_node(state)
        session["decision"] = result.get("decision")
        session["refund_status"] = result.get("refund_status")
        logs.extend(result.get("reasoning_logs", []))
        steps.append("decision")

        explanation = await _build_decision_summary(session)
        await agent_tools.store_decision(
            order_id, session["session_id"], session["decision"], explanation, logs
        )
        if session["decision"] == "approved":
            await agent_tools.approve_refund(order_id, explanation, logs)
        elif session["decision"] == "denied":
            await agent_tools.deny_refund(order_id, explanation, logs)

        session["phase"] = "resolved"
        return logs

    return logs


async def _build_decision_summary(session: dict) -> str:
    decision = session.get("decision", "pending")
    reason = session.get("refund_reason", "your request")
    customer = session.get("customer") or {}
    name = customer.get("name", "Customer")
    return f"Refund {decision} for {name} — reason: {reason}"


async def _generate_reply(session: dict[str, Any], user_message: str, turn_logs: list[str]) -> str:
    llm = _get_llm()
    customer = session.get("customer") or {}
    name = customer.get("name", "there")
    product = customer.get("product", "your product")
    phase = session["phase"]
    reason = session.get("refund_reason") or "not yet specified"
    policy = session.get("policy_context") or ""
    decision = session.get("decision")
    eligibility = session.get("eligibility")

    phase_guidance = {
        "greeting": "Warmly greet the customer and ask what issue they're experiencing with their order.",
        "listening": "Show empathy. Ask clarifying questions about their issue. Do NOT announce a final decision yet.",
        "policy_explained": "Explain relevant policy in simple terms based on the context below. Tell them what happens next in the process.",
        "evidence": "Politely request photo or video evidence if not yet uploaded. Tell them to use the Upload Evidence button on screen. If they say they uploaded, acknowledge and say you're checking.",
        "deciding": "You are about to finalize — prepare them briefly.",
        "resolved": f"The refund decision is {decision}. Explain clearly and empathetically. Offer next steps.",
    }

    guidance = phase_guidance.get(phase, "Continue the conversation naturally as a support agent.")

    if phase == "listening" and not session.get("refund_reason"):
        guidance = "Ask the customer to describe their problem (damage, wrong item, late delivery, etc.). Be conversational."

    if phase == "resolved" and decision:
        if decision == "approved":
            guidance = "Confirm refund APPROVED. Mention 5-7 business days processing. Be warm and positive."
        elif decision == "denied":
            guidance = "Explain refund DENIED empathetically with policy reason. Suggest store credit or exchange if applicable."

    system = f"""You are a friendly, professional customer support refund agent having a REAL-TIME conversation.

Customer: {name}
Order product: {product}
Current conversation phase: {phase}
Refund reason so far: {reason}
Eligibility status: {eligibility or 'not checked yet'}
Decision: {decision or 'pending'}

Guidance for this turn: {guidance}

Policy context (use when relevant — cite naturally, don't dump raw text):
{policy[:2000] if policy else 'Not yet retrieved — do not cite specific policies yet.'}

Rules:
- Reply in 2-4 short sentences like a human agent on a call or chat
- ONE topic per reply — do not rush through all validations at once
- Do not mention internal systems, ChromaDB, or "phases"
- If asking for evidence, be specific (photos of damage, etc.)
- Be empathetic and conversational

Steps completed this session: {', '.join(session.get('steps_done', [])) or 'starting'}
This turn's checks: {', '.join(turn_logs) or 'none — just conversing'}"""

    history_messages = []
    for msg in session["messages"][-10:]:
        if msg["role"] == "user":
            history_messages.append(HumanMessage(content=msg["content"]))
        else:
            history_messages.append(AIMessage(content=msg["content"]))

    if llm:
        try:
            messages = [SystemMessage(content=system), *history_messages, HumanMessage(content=user_message)]
            response = await llm.ainvoke(messages)
            return response.content.strip()
        except Exception as e:
            logger.error("LLM reply failed: %s", e)

    return _fallback_reply(session, turn_logs)


def _fallback_reply(session: dict, turn_logs: list[str]) -> str:
    phase = session["phase"]
    customer = session.get("customer") or {}
    name = customer.get("name", "there")
    product = customer.get("product", "your order")

    if phase == "greeting" or (phase == "listening" and "order_lookup" in session.get("steps_done", [])):
        if session.get("customer"):
            return f"Hi {name}! I found your order for {product}. What issue are you experiencing?"
        return "I couldn't locate that order. Could you double-check the order ID?"

    if phase == "listening":
        return "I'm sorry you're having trouble. Could you describe what happened — was the item damaged, wrong, or missing?"

    if phase == "policy_explained":
        return f"Thank you for explaining. Based on our policy for {session.get('refund_reason', 'this issue')}, let me review your eligibility."

    if phase == "evidence":
        return "To proceed, please upload clear photos or video showing the damage using the upload button. I'll verify them right away."

    if phase == "resolved":
        d = session.get("decision")
        if d == "approved":
            return f"Great news, {name}! Your refund has been approved. You'll receive it within 5-7 business days."
        if d == "denied":
            return f"I'm sorry {name}, we're unable to approve this refund based on our policy. I can help with store credit or an exchange instead."

    return "I'm here to help. Could you tell me more about the issue with your product?"


async def process_conversation(
    order_id: str,
    user_message: str,
    session_id: str | None = None,
    channel: str = "text",
) -> dict[str, Any]:
    session = await get_or_create_session(order_id, session_id)
    session["messages"].append({"role": "user", "content": user_message})

    turn_logs = await _run_single_validation(session, user_message)

    if turn_logs:
        await agent_tools.save_agent_logs(order_id, session["session_id"], turn_logs)

    response = await _generate_reply(session, user_message, turn_logs)
    session["messages"].append({"role": "agent", "content": response})
    await save_session(session)

    return {
        "session_id": session["session_id"],
        "response": response,
        "decision": session.get("decision"),
        "refund_status": session.get("refund_status"),
        "reasoning_logs": turn_logs,
        "phase": session["phase"],
        "refund_reason": session.get("refund_reason"),
    }


async def process_evidence_uploaded(order_id: str, session_id: str) -> None:
    """Reset evidence step so next message re-validates."""
    session = await get_or_create_session(order_id, session_id)
    steps = session.get("steps_done", [])
    if "evidence" in steps:
        steps.remove("evidence")
    session["phase"] = "evidence"
    await save_session(session)
