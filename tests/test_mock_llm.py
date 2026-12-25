import json
from fastapi.testclient import TestClient
from main import app
import review
from review import explain_case

client = TestClient(app)

def mock_llm(monkeypatch, payload):
    """Helper to replace review.ask_llm with a fixed return string."""
    if isinstance(payload, str):
        monkeypatch.setattr(review, "ask_llm", lambda text: payload)
    else:
        monkeypatch.setattr(review, "ask_llm", lambda text: json.dumps(payload))



## 1. Clean pass test case
def test_explain_clean_case(monkeypatch):
    mock_llm(
        monkeypatch,
        {
            "summary": "All invoice fields are valid and totals match.",
            "suggested_action": "approve",
        },
    )
    result = explain_case(
        vendor="Acme Corp",
        amount=110.0,
        date="2025-01-15",
        invoice_number="INV-1001",
        sub_total=100.0,
        review_reasons=[],
        tax=10.0
    )
    assert result["summary"] == "All invoice fields are valid and totals match."
    assert result["suggested_action"] == "approve"



## 2.  Bad Json Test case
def test_empty_or_bad_json(monkeypatch):
    mock_llm(monkeypatch, "not valid json")
    result = explain_case(vendor=None,
    amount=110.0,
    date="2025-01-15",
    invoice_number="INV-1002",
    sub_total=100.0,
    review_reasons=["MISSING_VENDOR"],
    tax=10.0)
    assert result["summary"] is None
    assert result["suggested_action"] == "manual_review"



# 3. Invalid action gives the fallback
def test_explain_invalid_action(monkeypatch):
    mock_llm(
        monkeypatch,
        {
            "summary": "Totals do not match on this invoice.",
            "suggested_action": "delete_invoice",
        },
    )
    result = explain_case(
        vendor="Acme Corp",
        amount=150.0,
        date="2025-01-15",
        invoice_number="INV-1003",
        sub_total=100.0,
        review_reasons=["TOTAL_MISMATCH"],
        tax=10.0
    )
    assert result["summary"] is None
    assert result["suggested_action"] == "manual_review"



# 4. API: a wrong key gives 401
def test_review_wrong_api_key(monkeypatch):
    monkeypatch.setenv("SERVICE_API_KEY", "correct-secret-key")

    payload = {
        "vendor": "Acme Corp",
        "amount": 110.0,
        "date": "2025-01-15",
        "invoice_number": "INV-1001",
        "sub_total": 100.0,
        "review_reasons": [],
        "tax": 10.0,
    }
    response = client.post(
        "/review",
        json=payload,
        headers={"X-API-Key": "wrong-key"},
    )

    assert response.status_code == 401