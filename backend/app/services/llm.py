from __future__ import annotations
import json
from typing import Any, Optional

import httpx

from app.config import get_settings


async def ollama_available() -> bool:
    s = get_settings()
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.get(f"{s.ollama_base_url}/api/tags")
            return r.status_code == 200
    except Exception:
        return False


async def list_models() -> list[str]:
    s = get_settings()
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{s.ollama_base_url}/api/tags")
            if r.status_code != 200:
                return []
            data = r.json()
            return [m.get("name", "") for m in data.get("models", [])]
    except Exception:
        return []


async def chat(
    messages: list[dict[str, str]],
    *,
    model: Optional[str] = None,
    temperature: float = 0.2,
) -> str:
    s = get_settings()
    model = model or s.ollama_chat_model
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature},
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        r = await client.post(f"{s.ollama_base_url}/api/chat", json=payload)
        r.raise_for_status()
        data = r.json()
        return data.get("message", {}).get("content", "").strip()


async def extract_entities(text: str) -> list[dict[str, Any]]:
    """Ask Ollama for simple entities; fall back to empty on failure."""
    prompt = (
        "Extract named entities and relationships from the text below. "
        "Return ONLY valid JSON with this shape:\n"
        '{"entities":[{"name":"...","type":"Person|Org|Tech|Concept|Other"}],'
        '"relations":[{"source":"...","target":"...","type":"RELATED_TO"}]}\n\n'
        f"Text:\n{text[:3000]}"
    )
    try:
        raw = await chat(
            [
                {"role": "system", "content": "You are a precise information extraction assistant. Output only JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.0,
        )
        # try to find JSON object
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(raw[start:end])
            return data.get("entities", [])
    except Exception:
        pass
    return []


async def answer_with_context(
    question: str,
    context_chunks: list[dict],
    history: list[dict[str, str]] | None = None,
) -> str:
    context_blocks = []
    for i, ch in enumerate(context_chunks, 1):
        context_blocks.append(
            f"[{i}] Source: {ch.get('filename', 'doc')} (chunk {ch.get('index', '?')})\n{ch.get('text', '')}"
        )
    context = "\n\n".join(context_blocks) if context_blocks else "(no retrieved context)"

    system = (
        "You are a helpful assistant for a GraphRAG knowledge base. "
        "Answer ONLY using the provided context. If the context is insufficient, say so clearly. "
        "Cite sources using [1], [2], etc. Be concise and accurate."
    )
    user = f"Context:\n{context}\n\nQuestion: {question}"

    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    if history:
        # keep last few turns
        for m in history[-6:]:
            if m.get("role") in ("user", "assistant") and m.get("content"):
                messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": user})

    try:
        return await chat(messages)
    except Exception as e:
        # graceful offline fallback
        if context_chunks:
            preview = "\n\n".join(c.get("text", "")[:300] for c in context_chunks[:3])
            return (
                f"(Ollama unavailable: {e})\n\n"
                f"Here are the most relevant passages I found:\n\n{preview}"
            )
        return f"Unable to reach the language model ({e}). Please ensure Ollama is running."
