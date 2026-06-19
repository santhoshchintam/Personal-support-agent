import json
import re
from api.config import ESCALATION_CONFIDENCE_THRESHOLD, SENSITIVE_KEYWORDS

def check_escalation_needed(
    user_query: str, 
    context_chunks: list, 
    confidence_threshold: float = None
) -> tuple[bool, str]:
    """
    Evaluates whether the user's message warrants escalation to a human support agent.
    Returns a tuple (is_escalated, escalation_reason).
    """
    threshold = confidence_threshold if confidence_threshold is not None else ESCALATION_CONFIDENCE_THRESHOLD
    query_lower = user_query.lower()

    # 1. Check for manual/explicit human request keywords
    human_keywords = ["human", "support representative", "live agent", "real person", "person", "representative", "operator", "talk to someone"]
    for kw in human_keywords:
        pattern = r'\b' + re.escape(kw) + r'\b'
        if re.search(pattern, query_lower):
            return True, "User explicitly requested human assistance."

    # 2. Check for sensitive topics (e.g. billing, refunds, duplicate charges, legal threats)
    for word in SENSITIVE_KEYWORDS:
        pattern = r'\b' + re.escape(word) + r'\b'
        if re.search(pattern, query_lower):
            return True, "Sensitive issue detected (billing, refund, payment, or legal)."

    # 3. Check for low retrieval confidence / insufficient context
    if not context_chunks:
        return True, "No relevant documents found in the knowledge base."
        
    best_score = max(chunk["score"] for chunk in context_chunks)
    if best_score < threshold:
        return True, f"Retrieval confidence score ({best_score:.2f}) is below the required threshold ({threshold:.2f})."

    return False, ""

def generate_handoff_report(
    user_query: str, 
    persona: str, 
    context_chunks: list, 
    reason: str
) -> dict:
    """
    Generates a structured JSON-compatible handoff dictionary for the human agent.
    """
    best_score = max(chunk["score"] for chunk in context_chunks) if context_chunks else 0.0
    retrieved_sources = list(set(chunk["source"] for chunk in context_chunks)) if context_chunks else []
    
    # Formulate recommendations based on reason
    if "Sensitive issue" in reason:
        recommendation = "Verify account transaction logs, identify any active billing invoices, and check refund eligibility."
    elif "low" in reason.lower() or "no relevant documents" in reason.lower():
        recommendation = "Provide standard troubleshooting or coordinate with the engineering team for unreleased guides."
    else:
        recommendation = "Address customer's request directly. Keep in mind they classified as a " + persona + "."

    handoff_data = {
        "status": "escalated",
        "escalation_reason": reason,
        "customer_persona": persona,
        "raw_query": user_query,
        "confidence_score": round(best_score, 4),
        "referenced_sources": retrieved_sources,
        "recommended_action": recommendation
    }
    
    return handoff_data
