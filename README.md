# AI Invoice-to-Case Assistant

An Appian workflow plus a FastAPI service that extracts invoice fields with an LLM and flags invoices that need human review.

## Architecture

1. An Appian process sends invoice text to `POST /extract` on this service (hosted on Render) with an API key.
2. The service calls an LLM (Groq, `openai/gpt-oss-20b`) and returns vendor, amount, date, subtotal, tax, `needs_review` and `review_reasons`.
3. Appian creates a case and routes it by amount and review status.

**Who does what**
- Python: extraction, retries, review rules, tests.
- Appian: workflow, amount routing (Auto-Approved, Manager Approval, Finance Approval), human review.

## Endpoints

- `GET /health`: no key needed.
- `POST /extract`: requires header `X-API-Key`.
  - 200: returns `vendor`, `amount`, `date` (YYYY-MM-DD), `subtotal`, `tax`, `needs_review`, `review_reasons`
  - 401: wrong or missing key
  - 502: LLM call failed

## Review reasons

Decided in Python, never by the LLM.

| Reason | Meaning |
|---|---|
| EMPTY_OR_BAD_JSON | LLM reply was empty or not valid JSON |
| MISSING_VENDOR | No vendor found |
| MISSING_OR_BAD_AMOUNT | Amount missing or not a number |
| INVALID_AMOUNT | Amount is 0 or negative |
| MISSING_OR_BAD_DATE | Date missing or not parseable |
| FUTURE_DATE | Invoice date is in the future |
| TOTAL_MISMATCH | Subtotal + tax differs from total (tolerance 1) |

## Failure handling

- LLM call: up to 3 attempts with backoff on 429, 5xx and timeouts. No retry on other 4xx. Timeout is 15 seconds.
- Empty or bad JSON from the LLM: retried once, then flagged `EMPTY_OR_BAD_JSON`.
- If the LLM call still fails, the API returns 502 and Appian creates a placeholder case with status Needs Review.

## Environment variables

Set these in `.env` locally or in the Render dashboard. Never commit values.

- `GROQ_API_KEY`
- `GROQ_MODEL`
- `SERVICE_API_KEY`

## Run locally

```bash
pip install -r requirements-dev.txt
uvicorn main:app --reload
```

## Run tests

```bash
pytest
```

Tests mock the LLM, so they run offline and need no API keys.

## Known limitations

- An invoice with a discount gives a false `TOTAL_MISMATCH`.
- No currency check.
- Render free tier has a slow first call after idle (cold start).

## Stack

Appian Community Edition, Python, FastAPI, Groq, Render, pytest.