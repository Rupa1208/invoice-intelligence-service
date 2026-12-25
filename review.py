
import json
from llm import ask_llm

ALLOWED_ACTIONS = {"approve", "reject", "ask_vendor", "escalate"}
FALLBACK_EXPLANATION = {
    "summary": None,
    "suggested_action": "manual_review",
}

def explain_case(vendor, amount, date,invoice_number,sub_total, review_reasons,tax):
    prompt = f"""
You are an invoice review assistant. Explain the invoice review status in 1-2 sentences based ONLY on these facts:
Here amount=subtotal+tax.
- Vendor: {vendor}
- Amount: {amount}
- Date: {date}
- Invoice Number:{invoice_number}
- Sub Total: {sub_total},
- Tax:{tax},
- Review reasons: {review_reasons}

Return ONLY valid JSON with two keys:
- "summary": a 1-2 sentence explanation
- "suggested_action": one of "approve", "reject", "ask_vendor", "escalate"
""".strip()

    try:
        raw_reply = ask_llm(prompt)
        data = json.loads(raw_reply)
    except Exception:
        return FALLBACK_EXPLANATION.copy()

    if not isinstance(data, dict):
        return FALLBACK_EXPLANATION.copy()

    summary = data.get("summary")
    suggested_action = data.get("suggested_action")

    if not isinstance(summary, str) or not summary.strip() or suggested_action not in ALLOWED_ACTIONS:
        return FALLBACK_EXPLANATION.copy()

    return {
        "summary": summary.strip(),
        "suggested_action": suggested_action,
    }
