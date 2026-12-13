from typing import Literal

from pydantic import BaseModel, Field


class Employee(BaseModel):
    id: str
    name: str
    role: str
    languages: list[str] = ["English", "Kannada"]


class ChatRequest(BaseModel):
    tenant_id: str = Field(min_length=1, max_length=64)
    employee_id: str = "receptionist"
    question: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict[str, str]]
    needs_handoff: bool
    cache_hit: bool
    trace: list[dict[str, str]] = []
    handoff_id: str | None = None
    conversation_id: str | None = None


class AppointmentRequest(BaseModel):
    tenant_id: str = Field(min_length=1, max_length=64)
    customer_name: str = Field(min_length=1, max_length=100)
    contact: str = Field(min_length=3, max_length=120)
    preferred_time: str = Field(min_length=2, max_length=100)
    service: str = Field(min_length=2, max_length=160)


class QueueUpdate(BaseModel):
    status: Literal["open", "assigned", "resolved", "confirmed", "declined"]
    staff_note: str = Field(default="", max_length=500)


class FeedbackRequest(BaseModel):
    tenant_id: str = Field(min_length=1, max_length=64)
    employee_id: str = "receptionist"
    conversation_id: str | None = None
    question: str = Field(min_length=1, max_length=2000)
    rating: Literal["helpful", "not_helpful"]
    comment: str = Field(default="", max_length=500)


class DocumentInfo(BaseModel):
    id: str
    filename: str
    chunks_indexed: int
    characters_extracted: int


class AnalyzeRequest(BaseModel):
    tenant_id: str = Field(min_length=1, max_length=64)
    document_id: str = Field(min_length=1, max_length=64)
