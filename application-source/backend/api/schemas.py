"""Request bodies for the HTTP API."""

from typing import Literal

from pydantic import BaseModel, Field

Persona = Literal["citizen", "advocate", "judge", "student", "admin"]


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)
    persona: Persona = "citizen"
    language: str = Field(default="auto", max_length=40)


class AnalyzeRequest(BaseModel):
    description: str = Field(min_length=10, max_length=8000)
    persona: Persona = "citizen"
    language: str = Field(default="auto", max_length=40)
    state: str | None = Field(default=None, max_length=60)


class ConvertTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


class ResearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    facts: str = Field(default="", max_length=8000)
    include_repealed: bool = False
    language: str = Field(default="auto", max_length=40)


class DraftRequest(BaseModel):
    template_id: str
    fields: dict[str, str] = Field(default_factory=dict)
    language: str = Field(default="auto", max_length=40)
    instructions: str = Field(default="", max_length=2000)


class HearingPrepRequest(BaseModel):
    case_summary: str = Field(min_length=20, max_length=12000)
    side: Literal["petitioner", "respondent", "complainant", "accused", "plaintiff", "defendant", "appellant"] = "petitioner"
    court: str = Field(default="", max_length=200)
    stage: str = Field(default="", max_length=200)
    relief: str = Field(default="", max_length=2000)
    language: str = Field(default="auto", max_length=40)


class CaseDocument(BaseModel):
    name: str = Field(default="Document", max_length=200)
    text: str = Field(min_length=1, max_length=60000)


class JudgeRequest(BaseModel):
    documents: list[CaseDocument] = Field(min_length=1, max_length=8)
    focus: str = Field(default="", max_length=2000)
    language: str = Field(default="auto", max_length=40)


class SimulationRequest(BaseModel):
    facts: str = Field(min_length=20, max_length=8000)
    petitioner_brief: str = Field(default="", max_length=4000)
    respondent_brief: str = Field(default="", max_length=4000)
    court: str = Field(default="", max_length=200)
    rounds: int = Field(default=2, ge=1, le=4)


class ReadinessRequest(BaseModel):
    case_type: str
    documents_present: list[str] = Field(default_factory=list)
    not_applicable: list[str] = Field(default_factory=list)
    procedural_done: list[str] = Field(default_factory=list)
    dates: dict[str, str] = Field(default_factory=dict)
    prior_adjournments: int = Field(default=0, ge=0, le=100)
    next_hearing: str | None = None
    filing_date: str | None = None


class ReviewRequest(BaseModel):
    case_type: str
    documents: list[CaseDocument] = Field(min_length=1, max_length=8)
    language: str = Field(default="auto", max_length=40)


class CaseRecord(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    case_number: str | None = Field(default=None, max_length=100)
    case_type: str
    court: str | None = Field(default=None, max_length=200)
    stage: str = "Filing"
    filing_date: str | None = None
    next_hearing: str | None = None
    prior_adjournments: int = Field(default=0, ge=0, le=100)
    documents_present: list[str] = Field(default_factory=list)
    not_applicable: list[str] = Field(default_factory=list)
    procedural_done: list[str] = Field(default_factory=list)
    dates: dict[str, str] = Field(default_factory=dict)
    notes: str | None = Field(default=None, max_length=4000)


class CaseUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    case_number: str | None = Field(default=None, max_length=100)
    case_type: str | None = None
    court: str | None = Field(default=None, max_length=200)
    stage: str | None = None
    filing_date: str | None = None
    next_hearing: str | None = None
    prior_adjournments: int | None = Field(default=None, ge=0, le=100)
    documents_present: list[str] | None = None
    not_applicable: list[str] | None = None
    procedural_done: list[str] | None = None
    dates: dict[str, str] | None = None
    notes: str | None = Field(default=None, max_length=4000)
