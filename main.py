import os
from fastapi import FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
from extraction import extract_invoice
from llm import LLMError
from review import explain_case

app = FastAPI(title="Invoice Intelligence Service")

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def verify_api_key(api_key: str | None = Security(api_key_header)):
    expected_key = os.getenv("SERVICE_API_KEY")
    if not expected_key:
        raise HTTPException(status_code=500, detail="Server API key not configured.")
    if api_key != expected_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")

class ExtractRequest(BaseModel):
    text: str | None

class ExtractResponse(BaseModel):
    vendor: str | None
    amount: float | None
    date: str | None
    needs_review: bool
    review_reasons: list[str] = []
    subtotal: float | None = None
    tax: float | None = None

class ReviewRequest(BaseModel):
    vendor: str | None = None
    amount: float | None = None
    date: str | None = None
    subtotal: float | None = None
    tax: float | None = None
    invoiceNumber: str | None = None
    review_reasons: str | None = None

class ReviewResponse(BaseModel):
    summary: str | None
    suggested_action: str


@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/extract", response_model=ExtractResponse,dependencies=[Security(verify_api_key)])
def extract(request: ExtractRequest):
    try:
        return extract_invoice(request.text)
    except LLMError as e:
        print("LLM error:", e)
        raise HTTPException(status_code=502, detail="The language model call failed. Please retry.")

@app.post("/review", response_model=ReviewResponse,dependencies=[Security(verify_api_key)])
def review(request: ReviewRequest):
    result = explain_case(
        vendor=request.vendor,
        amount=request.amount,
        date=request.date,
        sub_total=request.subtotal,
        invoice_number=request.invoiceNumber,
        tax=request.tax,
        review_reasons=request.review_reasons
    )
    return ReviewResponse(
        summary=result["summary"],
        suggested_action=result["suggested_action"],
    )

