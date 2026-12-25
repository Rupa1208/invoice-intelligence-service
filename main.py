import os
from fastapi import FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
from extraction import extract_invoice, LLMError
from review import check_fields

app = FastAPI(title="Invoice Intelligence Service")

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def verify_api_key(api_key: str | None = Security(api_key_header)):
    expected_key = os.getenv("SERVICE_API_KEY")
    if not expected_key:
        raise HTTPException(status_code=500, detail="Server API key not configured.")
    if api_key != expected_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")

class ExtractRequest(BaseModel):
    vendor: str | None
    amount: float | None
    date: str | None
    subtotal: float | None = None
    tax: float | None = None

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

class ReviewResponse(BaseModel):
    needsReview: bool
    reviewReasons: list[str]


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
    reasons = check_fields(
        vendor=request.vendor,
        amount=request.amount,
        date=request.date,
        subtotal=request.subtotal,
        tax=request.tax,
    )
    return ReviewResponse(
        needsReview=len(reasons) > 0,
        reviewReasons=reasons
    )

