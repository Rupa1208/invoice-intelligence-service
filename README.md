## Architecture

```mermaid
flowchart LR
  A[PDF upload] --> B[Appian classification skill]
  B -->|Invoice| C[Appian extraction skill]
  B -->|Other| H[Needs Review]
  C --> D[Appian rules: blank fields, low confidence, duplicates]
  D -->|flagged| E[Python /review: AI summary and suggested action]
  D --> F[Case created, routed by amount]
  E --> F
  F --> G[Review or Manager / Finance approval]
```

**Appian:** classification and extraction (AI skills), validation rules (blank fields, low confidence, duplicate check), routing by amount, review and approval.

**Python (FastAPI on Render):** `/review` writes an explanation and a suggested action for flagged cases. `/extract` (LLM text extraction with review rules) is kept as a fallback.

## POST /review

Requires header `X-API-Key`.
- Request: vendor, amount, date, invoice number, subtotal, tax, review reasons.
- Response: `summary` (1-2 sentences) and `suggested_action` (`approve`, `reject`, `ask_vendor`, `escalate`).
- The LLM only explains. The review reasons come from Appian.
- If the LLM fails or returns an invalid reply, the response is `summary: null` and `suggested_action: "manual_review"`.

## Failure handling (Appian side)

If the `/review` call fails, the case is still created, with a blank summary and `manual_review`.

## Limitations

- Appian Community Edition has no text-based AI, so documents are PDFs.
- Render free tier has a slow first call after idle.