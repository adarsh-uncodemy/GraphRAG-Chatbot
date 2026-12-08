from __future__ import annotations
import hashlib
import re
from typing import Iterator


def stable_id(*parts: str) -> str:
    h = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return h[:16]


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(
    text: str,
    *,
    chunk_size: int = 800,
    overlap: int = 120,
    document_id: str = "",
    filename: str = "",
) -> list[dict]:
    text = clean_text(text)
    if not text:
        return []

    # Prefer splitting on paragraph / sentence boundaries
    paragraphs = re.split(r"\n\s*\n", text)
    pieces: list[str] = []
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(para) <= chunk_size:
            pieces.append(para)
        else:
            # sentence-ish split
            sentences = re.split(r"(?<=[.!?])\s+", para)
            buf = ""
            for s in sentences:
                if len(buf) + len(s) + 1 <= chunk_size:
                    buf = (buf + " " + s).strip()
                else:
                    if buf:
                        pieces.append(buf)
                    buf = s
            if buf:
                pieces.append(buf)

    # sliding window with overlap if still too long
    chunks: list[dict] = []
    idx = 0
    i = 0
    while i < len(pieces):
        current = pieces[i]
        j = i + 1
        while j < len(pieces) and len(current) + 1 + len(pieces[j]) <= chunk_size:
            current = current + "\n\n" + pieces[j]
            j += 1

        chunk_id = stable_id(document_id, str(idx), current[:40])
        chunks.append(
            {
                "chunk_id": chunk_id,
                "document_id": document_id,
                "filename": filename,
                "index": idx,
                "text": current,
            }
        )
        idx += 1

        if j >= len(pieces):
            break
        # move forward but keep some overlap by stepping back one piece when possible
        i = max(i + 1, j - 1) if overlap > 0 else j

    return chunks
