import json
from datetime import datetime

from llm import ask_llm


PROMPT = """You extract data from invoice text.
Return ONLY a JSON object, with no explanation and no markdown, in exactly this shape:
{{"vendor": "<vendor name or null>", "amount": <total payable as a number or null>, "subtotal": <amount before tax as a number or null>, "tax": <total tax (GST) as a number or null>, "date": "<YYYY-MM-DD or null>"}}
Rules:
- Dates in the text are written day first (day/month/year).
- Use the final total payable, not a subtotal or a pre-discount amount.
- Convert amounts written in words to numbers.
- If the text is not an invoice, or a value is missing, use null.
- subtotal is the amount before tax; tax is the total tax amount (GST) as a number.
- If subtotal or tax is not stated, use null. Do not calculate them.

Invoice text:
{text}"""




def parse_reply(reply):
    if not reply:
        return {}
    start, end = reply.find("{"), reply.rfind("}")
    if start == -1 or end == -1:
        return {}
    try:
        return json.loads(reply[start:end + 1])
    except json.JSONDecodeError:
        return {}

def format_amount(value):
    if isinstance(value, bool):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None

def get_result(text):
    for _ in range(2):
        result = parse_reply(ask_llm(PROMPT.format(text=text)))
        if result:
            return result
    return {}

def format_date(value):
    if isinstance(value, datetime):
        return value
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except (ValueError, TypeError):
        return None

def check_fields( vendor,amount, date, subtotal, tax):
    reasons=[]
    if vendor is None:
        reasons.append("MISSING_VENDOR")

    parsed_amount = format_amount(amount)
    if parsed_amount is None:
        reasons.append("MISSING_OR_BAD_AMOUNT")
    elif parsed_amount <= 0:
        reasons.append("INVALID_AMOUNT")

    parsed_date = format_date(date)
    if parsed_date is None:
        reasons.append("MISSING_OR_BAD_DATE")
    elif parsed_date.date() > datetime.now().date():
        reasons.append("FUTURE_DATE")

    parsed_subtotal = format_amount(subtotal)
    parsed_tax = format_amount(tax)
    if None not in (parsed_subtotal, parsed_tax, parsed_amount) and abs(
            parsed_subtotal + parsed_tax - parsed_amount
    ) > 1:
        reasons.append("TOTAL_MISMATCH")

    return reasons

def extract_invoice(text):
    result = get_result(text)
    vendor = result.get("vendor") or None
    amount = format_amount(result.get("amount"))
    date = format_date(result.get("date"))
    subtotal = format_amount(result.get("subtotal"))
    tax = format_amount(result.get("tax"))

    reasons = []
    if not result:
        reasons.append("EMPTY_OR_BAD_JSON")
    reasons.extend(check_fields(vendor,amount, date, subtotal, tax))
    return {
        "vendor": vendor,
        "amount": amount,
        "date": date.strftime("%Y-%m-%d") if date is not None else None,
        "subtotal": subtotal,
        "tax": tax,
        "needs_review": bool(reasons),
        "review_reasons": reasons,
    }