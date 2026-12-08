from __future__ import annotations
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.config import get_settings
from app.utils.chunking import stable_id


class DocumentStore:
    """Simple file + memory store. Optionally can be extended with Neo4j."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._docs: dict[str, dict] = {}
        self._chunks: dict[str, dict] = {}  # chunk_id -> chunk
        self._entities: dict[str, dict] = {}  # entity_id -> entity
        self._relations: list[dict] = []
        self._load()

    def _path(self) -> Path:
        return get_settings().storage_path / "store.json"

    def _load(self) -> None:
        p = self._path()
        if p.exists():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                self._docs = data.get("docs", {})
                self._chunks = data.get("chunks", {})
                self._entities = data.get("entities", {})
                self._relations = data.get("relations", [])
            except Exception:
                pass

    def _save(self) -> None:
        p = self._path()
        data = {
            "docs": self._docs,
            "chunks": self._chunks,
            "entities": self._entities,
            "relations": self._relations,
        }
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    def list_documents(self) -> list[dict]:
        with self._lock:
            return sorted(self._docs.values(), key=lambda d: d.get("uploaded_at", ""), reverse=True)

    def get_document(self, doc_id: str) -> Optional[dict]:
        with self._lock:
            return self._docs.get(doc_id)

    def add_document(
        self,
        *,
        filename: str,
        content: str,
        chunks: list[dict],
        size: int,
    ) -> dict:
        doc_id = stable_id(filename, content[:200], str(size))
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            # remove previous chunks of same doc if re-upload
            to_del = [cid for cid, c in self._chunks.items() if c.get("document_id") == doc_id]
            for cid in to_del:
                del self._chunks[cid]

            self._docs[doc_id] = {
                "id": doc_id,
                "filename": filename,
                "size": size,
                "chunks": len(chunks),
                "status": "ready",
                "uploaded_at": now,
                "error": None,
            }
            for ch in chunks:
                ch = dict(ch)
                ch["document_id"] = doc_id
                self._chunks[ch["chunk_id"]] = ch
            self._save()
            return self._docs[doc_id]

    def delete_document(self, doc_id: str) -> bool:
        with self._lock:
            if doc_id not in self._docs:
                return False
            del self._docs[doc_id]
            to_del = [cid for cid, c in self._chunks.items() if c.get("document_id") == doc_id]
            for cid in to_del:
                del self._chunks[cid]
            # keep entities for simplicity; a full system would prune orphans
            self._save()
            return True

    def all_chunks(self) -> list[dict]:
        with self._lock:
            return list(self._chunks.values())

    def get_chunk(self, chunk_id: str) -> Optional[dict]:
        with self._lock:
            return self._chunks.get(chunk_id)

    def search_chunks(self, query: str, top_k: int = 5) -> list[tuple[dict, float]]:
        """Very simple keyword scoring (no embedding required to run)."""
        q = query.lower().strip()
        if not q:
            return []
        terms = [t for t in q.split() if len(t) > 2]
        scored: list[tuple[dict, float]] = []
        with self._lock:
            for ch in self._chunks.values():
                text = ch.get("text", "").lower()
                if not text:
                    continue
                score = 0.0
                for t in terms:
                    if t in text:
                        score += text.count(t) * (1.0 + 0.1 * len(t))
                # bonus for phrase
                if q in text:
                    score += 5.0
                if score > 0:
                    scored.append((ch, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def upsert_entity(self, name: str, etype: str = "Entity", props: Optional[dict] = None) -> str:
        eid = stable_id(etype, name.lower().strip())
        with self._lock:
            self._entities[eid] = {
                "id": eid,
                "name": name.strip(),
                "type": etype,
                "properties": props or {},
            }
            self._save()
        return eid

    def add_relation(self, source_id: str, target_id: str, rel_type: str = "RELATED_TO") -> None:
        with self._lock:
            self._relations.append(
                {"source": source_id, "target": target_id, "type": rel_type, "properties": {}}
            )
            self._save()

    def graph_data(self, limit: int = 200) -> dict[str, Any]:
        with self._lock:
            nodes = []
            # document nodes
            for d in list(self._docs.values())[:50]:
                nodes.append(
                    {
                        "id": d["id"],
                        "label": d["filename"],
                        "type": "Document",
                        "properties": {"chunks": d.get("chunks", 0)},
                    }
                )
            # entity nodes
            for e in list(self._entities.values())[:150]:
                nodes.append(
                    {
                        "id": e["id"],
                        "label": e["name"],
                        "type": e.get("type", "Entity"),
                        "properties": e.get("properties", {}),
                    }
                )
            edges = self._relations[:limit]
            # link chunks to docs lightly
            for ch in list(self._chunks.values())[:80]:
                nodes.append(
                    {
                        "id": ch["chunk_id"],
                        "label": f"chunk-{ch.get('index', 0)}",
                        "type": "Chunk",
                        "properties": {},
                    }
                )
                edges.append(
                    {
                        "source": ch["document_id"],
                        "target": ch["chunk_id"],
                        "type": "HAS_CHUNK",
                        "properties": {},
                    }
                )
            return {"nodes": nodes[:limit], "edges": edges[:limit]}


_store: Optional[DocumentStore] = None


def get_store() -> DocumentStore:
    global _store
    if _store is None:
        _store = DocumentStore()
    return _store
