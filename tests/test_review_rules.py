import json
import extraction
from extraction import extract_invoice


def mock_llm(monkeypatch, payload):
    """Helper to replace extraction.ask_llm with a fixed return string."""
    if isinstance(payload, str):
        monkeypatch.setattr(extraction, "ask_llm", lambda text: payload)
    else:
        monkeypatch.setattr(extraction, "ask_llm", lambda text: json.dumps(payload))


def test_empty_or_bad_json(monkeypatch):
    mock_llm(monkeypatch, "not valid json")
    result = extract_invoice("Sample invoice text")
    assert "EMPTY_OR_BAD_JSON" in result["review_reasons"]
    assert result["needs_review"] is True


def test_missing_vendor(monkeypatch):
    mock_llm(monkeypatch, {
        "vendor": None,
        "amount": 100.0,
        "date": "2024-01-15"
    })
    result = extract_invoice("Sample invoice text")
    assert "MISSING_VENDOR" in result["review_reasons"]
    assert result["needs_review"] is True


def test_missing_or_bad_amount(monkeypatch):
    mock_llm(monkeypatch, {
        "vendor": "Acme Corp",
        "amount": "not_a_number",
        "date": "2024-01-15"
    })
    result = extract_invoice("Sample invoice text")
    assert "MISSING_OR_BAD_AMOUNT" in result["review_reasons"]
    assert result["needs_review"] is True


def test_invalid_amount(monkeypatch):
    mock_llm(monkeypatch, {
        "vendor": "Acme Corp",
        "amount": 0,
        "date": "2024-01-15"
    })
    result = extract_invoice("Sample invoice text")
    assert "INVALID_AMOUNT" in result["review_reasons"]
    assert result["needs_review"] is True


def test_missing_or_bad_date(monkeypatch):
    mock_llm(monkeypatch, {
        "vendor": "Acme Corp",
        "amount": 100.0,
        "date": "invalid-date"
    })
    result = extract_invoice("Sample invoice text")
    assert "MISSING_OR_BAD_DATE" in result["review_reasons"]
    assert result["needs_review"] is True


def test_future_date(monkeypatch):
    mock_llm(monkeypatch, {
        "vendor": "Acme Corp",
        "amount": 100.0,
        "date": "2099-12-31"
    })
    result = extract_invoice("Sample invoice text")
    assert "FUTURE_DATE" in result["review_reasons"]
    assert result["needs_review"] is True


def test_total_mismatch(monkeypatch):
    mock_llm(monkeypatch, {
        "vendor": "Acme Corp",
        "subtotal": 100.0,
        "tax": 10.0,
        "amount": 150.0,  # 100 + 10 != 150
        "date": "2024-01-15"
    })
    result = extract_invoice("Sample invoice text")
    assert "TOTAL_MISMATCH" in result["review_reasons"]
    assert result["needs_review"] is True


def test_clean_invoice(monkeypatch):
    mock_llm(monkeypatch, {
        "vendor": "Acme Corp",
        "subtotal": 100.0,
        "tax": 10.0,
        "amount": 110.0,
        "date": "2024-01-15"
    })
    result = extract_invoice("Sample invoice text")
    assert result["needs_review"] is False
    assert result["review_reasons"] == []
