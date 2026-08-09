"""
Scholar Minds — Pydantic Schemas
Request/Response models for all API endpoints.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


# ── Health & Monitoring ──────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "ok"
    ollama: bool = False
    chromadb: bool = False
    model: str = ""
    embed_model: str = ""


class MemoryResponse(BaseModel):
    ram_total_mb: float = 0.0
    ram_used_mb: float = 0.0
    ram_free_mb: float = 0.0
    ram_percent: float = 0.0


# ── Papers ───────────────────────────────────────────────────────────────

class PaperMeta(BaseModel):
    name: str
    upload_time: str = ""
    num_chunks: int = 0
    num_pages: int = 0
    path: str = ""


class PaperListResponse(BaseModel):
    papers: List[PaperMeta] = []
    total: int = 0


class PaperUploadResponse(BaseModel):
    success: bool = True
    message: str = ""
    paper: Optional[PaperMeta] = None


class PaperDeleteResponse(BaseModel):
    success: bool = True
    message: str = ""


# ── Chat / Q&A ───────────────────────────────────────────────────────────

class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    source_filter: Optional[str] = None
    model: Optional[str] = None
    top_k: Optional[int] = None


class AskResponse(BaseModel):
    question: str
    answer: str
    source_filter: Optional[str] = None
    model: str = ""


# ── Report ───────────────────────────────────────────────────────────────

class ReportRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=500)
    num_questions: int = Field(default=3, ge=1, le=10)
    model: Optional[str] = None
    top_k: Optional[int] = None


class ReportSection(BaseModel):
    question: str
    answer: str


class ReportResponse(BaseModel):
    topic: str
    sections: List[ReportSection] = []
    report: str = ""
    model: str = ""


# ── Saved Chats ──────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: Optional[str] = None


class ChatSaveRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    messages: List[ChatMessage] = []


class SavedChat(BaseModel):
    name: str
    messages: List[ChatMessage] = []
    timestamp: str = ""


class ChatListResponse(BaseModel):
    chats: List[SavedChat] = []
    total: int = 0


class ChatDeleteResponse(BaseModel):
    success: bool = True
    message: str = ""
