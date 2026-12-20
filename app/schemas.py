from typing import Any, Literal
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=5)


class Citation(BaseModel):
    chunk_id: str
    source: str
    score: float
    excerpt: str


class ToolCallRecord(BaseModel):
    tool_name: str
    arguments: dict[str, Any]
    status: Literal["ok", "not_found", "error"]
    result: dict[str, Any] | None = None


class ChatResponse(BaseModel):
    status: Literal["answered", "insufficient_evidence", "tool_error"]
    route: Literal["rag", "tool", "hybrid"]
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)