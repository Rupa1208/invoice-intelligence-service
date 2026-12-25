from extraction import check_fields
from datetime import datetime

def test_missing_vendor():
    review_reasons=check_fields(
        vendor=None,
        amount=100.0,
        date=datetime(2025, 1, 1),
        subtotal=90.0,
        tax=10.0,
    )
    assert "MISSING_VENDOR" in review_reasons


def test_missing_or_bad_amount():
    review_reasons = check_fields(
        vendor="ABC",
        amount="Not a number",
        date=datetime(2025, 1, 1),
        subtotal=90.0,
        tax=10.0,
    )
    assert "MISSING_OR_BAD_AMOUNT" in review_reasons


def test_invalid_amount():
    review_reasons = check_fields(
        vendor="ABC",
        amount=0,
        date=datetime(2025, 1, 1),
        subtotal=90.0,
        tax=10.0,
    )
    assert "INVALID_AMOUNT" in review_reasons


def test_missing_or_bad_date():
    review_reasons = check_fields(
        vendor="ABC",
        amount=0,
        date="Invalid Date",
        subtotal=90.0,
        tax=10.0,
    )
    assert "MISSING_OR_BAD_DATE" in review_reasons


def test_future_date():
    review_reasons = check_fields(
        vendor="ABC",
        amount=100,
        date=datetime(2027, 1, 1),
        subtotal=90.0,
        tax=10.0,
    )
    assert "FUTURE_DATE" in review_reasons


def test_total_mismatch():
    review_reasons = check_fields(
        vendor='ABC',
        amount=150,
        date=datetime(2025, 1, 1),
        subtotal=100.0,
        tax=10.0,
    )
    assert "TOTAL_MISMATCH" in review_reasons


def test_clean_invoice():
    review_reasons = check_fields(
        vendor='ABC',
        amount=150,
        date=datetime(2025, 1, 1),
        subtotal=140.0,
        tax=10.0,
    )
    assert review_reasons==[]
