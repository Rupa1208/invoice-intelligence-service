from datetime import datetime

def format_amount(value):
    if isinstance(value, bool):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None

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

