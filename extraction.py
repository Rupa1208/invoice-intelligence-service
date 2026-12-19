import os, json
from datetime import datetime
from dotenv import load_dotenv
import time
from openai import OpenAI, RateLimitError, APITimeoutError, APIConnectionError, APIStatusError


load_dotenv(override=True)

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

class LLMError(Exception):
    pass

def ask_llm(prompt, attempts=3):
    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")
    if not api_key or not model:
        raise LLMError("GROQ_API_KEY or GROQ_MODEL is missing")
    client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=api_key,
                    timeout=15, max_retries=0)
    last = None
    for attempt in range(attempts):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            return response.choices[0].message.content
        except (RateLimitError, APITimeoutError, APIConnectionError) as e:
            last = e
        except APIStatusError as e:
            if e.status_code < 500:
                raise LLMError(str(e))
            last = e
        except Exception as e:
            raise LLMError(str(e))
        print(f"LLM retry {attempt + 1}/{attempts}: {last}")
        time.sleep(2 ** attempt)   # 1s, 2s, 4s
    raise LLMError(f"LLM failed after {attempts} attempts: {last}")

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
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except (ValueError, TypeError):
        return None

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
    if vendor is None:
        reasons.append("MISSING_VENDOR")
    if amount is None:
        reasons.append("MISSING_OR_BAD_AMOUNT")
    elif amount <= 0:
        reasons.append("INVALID_AMOUNT")
    if date is None:
        reasons.append("MISSING_OR_BAD_DATE")
    elif date.date() > datetime.now().date():
        reasons.append("FUTURE_DATE")
    if None not in (subtotal, tax, amount) and abs(subtotal + tax - amount) > 1:
        reasons.append("TOTAL_MISMATCH")
    return {
        "vendor": vendor,
        "amount": amount,
        "date": date.strftime("%Y-%m-%d") if date is not None else None,
        "subtotal": subtotal,
        "tax": tax,
        "needs_review": bool(reasons),
        "review_reasons": reasons,
    }