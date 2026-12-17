import os, json
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)

PROMPT = """You extract data from invoice text.
Return ONLY a JSON object, with no explanation and no markdown, in exactly this shape:
{{"vendor": "<vendor name or null>", "amount": <total payable as a number or null>, "date": "<YYYY-MM-DD or null>"}}

Rules:
- Dates in the text are written day first (day/month/year).
- Use the final total payable, not a subtotal or a pre-discount amount.
- Convert amounts written in words to numbers.
- If the text is not an invoice, or a value is missing, use null.

Invoice text:
{text}"""

class LLMError(Exception):
    pass

def ask_llm(prompt):
    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")
    if not api_key or not model:
        raise LLMError("GROQ_API_KEY or GROQ_MODEL is missing")
    try:
        client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=api_key, timeout=30)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content
    except Exception as e:
        raise LLMError(str(e))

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

def is_bad_amount(value):
    if isinstance(value, bool):
        return True
    try:
        float(value)
        return False
    except (ValueError, TypeError):
        return True

def is_bad_date(value):
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return False
    except (ValueError, TypeError):
        return True

HIGH_VALUE_LIMIT = 100000   # change to your own threshold

def extract_invoice(text):
    result = parse_reply(ask_llm(PROMPT.format(text=text)))
    vendor = result.get("vendor") or None
    amount = result.get("amount")
    date = result.get("date")

    reasons = []
    if not result:
        reasons.append("EMPTY_OR_BAD_JSON")
    if vendor is None:
        reasons.append("MISSING_VENDOR")
    if amount is None:
        reasons.append("MISSING_OR_BAD_AMOUNT")
    elif amount <= 0:
        reasons.append("INVALID_AMOUNT")
    elif amount > HIGH_VALUE_LIMIT:
        reasons.append("HIGH_VALUE")
    if date is None:
        reasons.append("MISSING_OR_BAD_DATE")
    elif datetime.strptime(date, "%Y-%m-%d").date() > datetime.now().date():
        reasons.append("FUTURE_DATE")

    return {
        "vendor": vendor,
        "amount": amount,
        "date": date,
        "needs_review": bool(reasons),
        "review_reasons": reasons,
    }