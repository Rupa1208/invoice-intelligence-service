from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

from pydantic import BaseModel

class ExtractRequest(BaseModel):
    text: str

@app.post("/extract")
def extract(request: ExtractRequest):
    return {"received_characters": len(request.text)}