from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from extraction import extract_invoice, LLMError

app = FastAPI(title="Invoice Intelligence Service")

class ExtractRequest(BaseModel):
    text: str = Field(min_length=1)

class ExtractResponse(BaseModel):
    vendor: str | None
    amount: float | None
    date: str | None
    needs_review: bool

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/extract", response_model=ExtractResponse)
def extract(request: ExtractRequest):
    try:
        return extract_invoice(request.text)
    except LLMError as e:
        print("LLM error:", e)
        raise HTTPException(status_code=502, detail="The language model call failed. Please retry.")