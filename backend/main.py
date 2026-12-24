"""Run from the project root: uvicorn backend.main:app --reload."""
from pathlib import Path
from typing import Literal
import base64
import binascii
import io
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pypdf import PdfReader

from .retrieval import retrieve, extractive_answer
from . import llm

app = FastAPI(title="S.A.L. — Sit and Learn", version="1.0.0", description="Document-grounded tutoring and PDF text extraction.")
origins = [s.strip() for s in os.getenv("SAL_ALLOWED_ORIGINS", "").split(",") if s.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

class Chunk(BaseModel):
    id: str = Field(max_length=150)
    label: str = Field(min_length=1, max_length=150)
    text: str = Field(min_length=1, max_length=12000)

class Document(BaseModel):
    id: str = Field(max_length=150)
    name: str = Field(min_length=1, max_length=150)
    chunks: list[Chunk] = Field(max_length=150)

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=16000)

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    documents: list[Document] = Field(max_length=12)
    history: list[Message] = Field(default_factory=list, max_length=8)

class ExtractRequest(BaseModel):
    name: str = Field(max_length=255)
    data: str = Field(max_length=7_000_000)

@app.middleware("http")
async def limit_request(request: Request, call_next):
    # Browsers provide Content-Length for JSON requests. Also enforce extraction
    # and model limits above. A production deployment should limit streamed bodies.
    raw = request.headers.get("content-length")
    if raw and raw.isdecimal() and int(raw) > 8_000_000:
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=413, content={"detail":"Request is too large."})
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

@app.get("/api/health")
def health():
    return {"ok": True, "llm_configured": llm.configured(), "retrieval": "BM25 lexical search"}

@app.post("/api/chat")
async def chat(body: ChatRequest):
    docs = [doc.model_dump() for doc in body.documents]
    total_chars = sum(len(c["text"]) for doc in docs for c in doc["chunks"])
    if total_chars > 3_000_000:
        raise HTTPException(413, "Study material is too large. Remove or split documents.")
    sources = retrieve(body.question, docs)
    if not sources or not llm.configured():
        answer, chosen = extractive_answer(sources, body.question)
        return {"answer":answer,"sources":chosen,"mode":"demo"}
    try:
        answer = await llm.generate(body.question, sources, [m.model_dump() for m in body.history])
    except Exception:
        # Keep provider URLs, response bodies, credentials and stack traces out of the browser.
        raise HTTPException(502, "The model did not return a usable, cited response. Check your model configuration and try again.")
    # Keep numbering stable: return all ranked passages, including ones the model
    # might not have cited. The interface lets users inspect the original passage.
    return {"answer":answer,"sources":sources,"mode":"llm"}

@app.post("/api/extract")
def extract(body: ExtractRequest):
    if not body.name.lower().endswith(".pdf"):
        raise HTTPException(400,"Only PDF files are accepted.")
    try:
        raw = base64.b64decode(body.data, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400,"Invalid base64 file data.")
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(413,"PDF exceeds 5 MB.")
    if not raw.startswith(b"%PDF-"):
        raise HTTPException(400,"The file does not look like a PDF.")
    try:
        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted:
            raise HTTPException(400,"Encrypted PDF files are not supported.")
        if len(reader.pages) > 100:
            raise HTTPException(400,"PDF exceeds 100 pages.")
        pages = []
        for i, page in enumerate(reader.pages):
            text=(page.extract_text() or "").strip()
            if text:
                pages.append(f"Page {i+1}\n{text}")
        combined = "\n\n".join(pages)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400,"PDF could not be read.")
    if not combined.strip():
        raise HTTPException(422,"No text found. Scanned PDFs require OCR, which is not included.")
    if len(combined)>200_000:
        raise HTTPException(413,"Extracted text exceeds the 200,000 character limit.")
    return {"text":combined,"pages":len(reader.pages)}

app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "dist", html=True), name="frontend")
