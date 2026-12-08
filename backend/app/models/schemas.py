from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    ollama: bool
    neo4j: bool
    models: dict[str, Any] = {}


class DocumentInfo(BaseModel):
    id: str
    filename: str
    size: int
    chunks: int
    status: str
    uploaded_at: datetime
    error: Optional[str] = None


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: list[ChatMessage] = []
    top_k: int = Field(default=5, ge=1, le=20)


class Citation(BaseModel):
    document_id: str
    filename: str
    chunk_id: str
    text: str
    score: float = 0.0


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation] = []
    diagnostics: dict[str, Any] = {}


class GraphNode(BaseModel):
    id: str
    label: str
    type: str
    properties: dict[str, Any] = {}


class GraphEdge(BaseModel):
    source: str
    target: str
    type: str
    properties: dict[str, Any] = {}


class GraphData(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
