import json
from fastapi.testclient import TestClient
import extraction
from main import app

client = TestClient(app)


def test_missing_or_wrong_api_key(monkeypatch):
    monkeypatch.setenv("SERVICE_API_KEY", "test-secret-key")

    # Missing header
    res_missing = client.post("/extract", json={"text": "Invoice text"})
    assert res_missing.status_code == 401

    # Wrong key
    res_wrong = client.post(
        "/extract",
        json={"text": "Invoice text"},
        headers={"X-API-Key": "wrong-key"}
    )
    assert res_wrong.status_code == 401


def test_llm_error_returns_502(monkeypatch):
    monkeypatch.setenv("SERVICE_API_KEY", "test-secret-key")

    def raise_llm_error(text):
        raise extraction.LLMError("Groq API down")

    monkeypatch.setattr(extraction, "ask_llm", raise_llm_error)

    response = client.post(
        "/extract",
        json={"text": "Invoice text"},
        headers={"X-API-Key": "test-secret-key"}
    )
    assert response.status_code == 502


def test_extract_success(monkeypatch):
    monkeypatch.setenv("SERVICE_API_KEY", "test-secret-key")

    fake_reply = json.dumps({
        "vendor": "Acme Corp",
        "amount": 110.0,
        "subtotal": 100.0,
        "tax": 10.0,
        "date": "2024-01-15"
    })
    monkeypatch.setattr(extraction, "ask_llm", lambda text: fake_reply)

    response = client.post(
        "/extract",
        json={"text": "Invoice from Acme Corp for $110"},
        headers={"X-API-Key": "test-secret-key"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["vendor"] == "Acme Corp"
    assert data["amount"] == 110.0
    assert data["date"] == "2024-01-15"
    assert data["needs_review"] is False
    assert data["review_reasons"] == []
