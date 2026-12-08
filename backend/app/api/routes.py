from __future__ import annotations
import io
from typing import Optional

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import get_settings
from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    Citation,
    DocumentInfo,
    GraphData,
    HealthResponse,
)
from app.services import llm
from app.services.store import get_store
from app.utils.chunking import chunk_text

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health():
    ollama_ok = await llm.ollama_available()
    models = {}
    if ollama_ok:
        models["available"] = await llm.list_models()
        models["chat"] = get_settings().ollama_chat_model
        models["embed"] = get_settings().ollama_embed_model
    return HealthResponse(
        status="ok",
        ollama=ollama_ok,
        neo4j=get_settings().use_neo4j,
        models=models,
    )


@router.get("/documents", response_model=list[DocumentInfo])
async def list_documents():
    store = get_store()
    return [DocumentInfo(**d) for d in store.list_documents()]


@router.post("/documents/upload", response_model=DocumentInfo)
async def upload_document(file: UploadFile = File(...)):
    settings = get_settings()
    if not file.filename:
        raise HTTPException(400, "Missing filename")

    raw = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(raw) > max_bytes:
        raise HTTPException(400, f"File too large (max {settings.max_upload_mb} MB)")

    name = file.filename.lower()
    text = ""
    try:
        if name.endswith((".txt", ".md", ".csv", ".log")):
            text = raw.decode("utf-8", errors="replace")
        elif name.endswith(".pdf"):
            # optional dependency
            try:
                from pypdf import PdfReader

                reader = PdfReader(io.BytesIO(raw))
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
            except ImportError:
                raise HTTPException(
                    400,
                    "PDF support requires: pip install pypdf. Or upload a .txt file.",
                )
        elif name.endswith(".docx"):
            try:
                import docx

                doc = docx.Document(io.BytesIO(raw))
                text = "\n".join(p.text for p in doc.paragraphs)
            except ImportError:
                raise HTTPException(
                    400,
                    "DOCX support requires: pip install python-docx. Or upload a .txt file.",
                )
        else:
            # try as text
            text = raw.decode("utf-8", errors="replace")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, f"Could not read file: {e}")

    if not text.strip():
        raise HTTPException(400, "No extractable text found")

    store = get_store()
    # temporary id for chunking
    temp_id = "pending"
    chunks = chunk_text(
        text,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
        document_id=temp_id,
        filename=file.filename,
    )
    doc = store.add_document(
        filename=file.filename,
        content=text,
        chunks=chunks,
        size=len(raw),
    )

    # light entity extraction on first few chunks (non-blocking best-effort)
    try:
        sample = "\n".join(c["text"] for c in chunks[:3])
        entities = await llm.extract_entities(sample)
        for ent in entities[:30]:
            name_ = (ent.get("name") or "").strip()
            if name_:
                store.upsert_entity(name_, ent.get("type") or "Entity")
    except Exception:
        pass

    return DocumentInfo(**doc)


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    ok = get_store().delete_document(doc_id)
    if not ok:
        raise HTTPException(404, "Document not found")
    return {"deleted": True, "id": doc_id}


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    store = get_store()
    hits = store.search_chunks(req.message, top_k=req.top_k)
    chunks = [h[0] for h in hits]
    scores = {h[0]["chunk_id"]: h[1] for h in hits}

    history = [{"role": m.role, "content": m.content} for m in req.history]
    answer = await llm.answer_with_context(req.message, chunks, history)

    citations = [
        Citation(
            document_id=c.get("document_id", ""),
            filename=c.get("filename", ""),
            chunk_id=c.get("chunk_id", ""),
            text=c.get("text", "")[:500],
            score=float(scores.get(c.get("chunk_id", ""), 0)),
        )
        for c in chunks
    ]
    return ChatResponse(
        answer=answer,
        citations=citations,
        diagnostics={
            "retrieved": len(chunks),
            "top_score": max(scores.values()) if scores else 0,
            "ollama": await llm.ollama_available(),
        },
    )


@router.get("/graph", response_model=GraphData)
async def graph(limit: int = 150):
    data = get_store().graph_data(limit=limit)
    return GraphData(**data)
