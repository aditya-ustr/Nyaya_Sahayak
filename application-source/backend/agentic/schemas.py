"""Structured-output schemas for the legal agents.

Every field is required (strict JSON-schema mode). Statutes and precedents
are referred to by ``source_id`` (the [n] number of a retrieved source), so
the service layer can map each claim back to a real document and drop
anything the model did not ground in the supplied sources.
"""

from typing import Literal

from pydantic import BaseModel, Field


class SourceRef(BaseModel):
    source_id: int = Field(description="Number of the source in the SOURCES list, e.g. 3 for [3]")
    point: str = Field(description="Why this source matters here, in one or two sentences")


class Step(BaseModel):
    title: str
    detail: str
    where: str = Field(description="Office, portal or court where this step happens")
    timeline: str = Field(description="When or how fast, or empty string")


class CaseAnalysis(BaseModel):
    case_type: str = Field(description="Short name of the matter, e.g. 'Cheque bounce (NI Act s.138)'")
    area_of_law: str
    summary: str = Field(description="Plain-language restatement of the problem")
    urgency: Literal["low", "medium", "high", "emergency"]
    urgency_reason: str
    applicable_laws: list[SourceRef]
    constitutional_provisions: list[SourceRef]
    rights: list[str] = Field(description="Rights the person has in this situation")
    steps: list[Step]
    documents_required: list[str]
    where_to_file: str
    time_limits: list[str]
    helplines: list[str]
    questions_for_lawyer: list[str]
    readiness_case_type: str = Field(description="Matching readiness checklist id from the allowed list, or 'none'")
    confidence: int = Field(description="0-100: how well the sources cover this situation")
    caveats: list[str]


class PrecedentUse(BaseModel):
    source_id: int
    point: str


class ResearchMemo(BaseModel):
    issue: str
    short_answer: str
    statutory_framework: list[SourceRef]
    supporting_precedents: list[PrecedentUse]
    contradicting_precedents: list[PrecedentUse]
    overruled_or_superseded_warnings: list[str]
    analysis: str = Field(description="Markdown analysis citing sources as [n]")
    open_questions: list[str]
    confidence: int


class Argument(BaseModel):
    point: str
    support: list[int] = Field(description="Source ids supporting the point")
    evidence: str


class CounterArgument(BaseModel):
    opponent_point: str
    rebuttal: str


class BenchQuestion(BaseModel):
    question: str
    suggested_answer: str


class EvidenceItem(BaseModel):
    item: str
    purpose: str
    status_hint: str


class HearingPrep(BaseModel):
    case_theory: str
    key_issues: list[str]
    arguments: list[Argument]
    counter_arguments: list[CounterArgument]
    bench_questions: list[BenchQuestion]
    evidence_checklist: list[EvidenceItem]
    authorities: list[SourceRef]
    risks: list[str]
    oral_submission_outline: str = Field(description="Markdown outline of oral submissions")


class Party(BaseModel):
    name: str
    role: str


class TimelineEvent(BaseModel):
    date: str = Field(description="YYYY-MM-DD if known, otherwise the date as written, or ''")
    event: str
    source_document: str


class EvidenceLink(BaseModel):
    evidence: str
    supports_fact: str
    offered_by: str
    source_document: str
    strength: Literal["strong", "moderate", "weak", "disputed"]


class Contradiction(BaseModel):
    statement_a: str
    source_a: str
    statement_b: str
    source_b: str
    significance: str


class Recommendation(BaseModel):
    suggested_outcome: str
    alternatives: list[str]
    confidence: int
    confidence_rationale: str


class JudgeBrief(BaseModel):
    case_summary: str
    parties: list[Party]
    issues_for_determination: list[str]
    petitioner_arguments: list[str]
    respondent_arguments: list[str]
    timeline: list[TimelineEvent]
    evidence_map: list[EvidenceLink]
    contradictions: list[Contradiction]
    applicable_law: list[SourceRef]
    precedents: list[SourceRef]
    reasoning_path: list[str]
    recommendation: Recommendation
    gaps_and_missing_evidence: list[str]


class SimulationEvaluation(BaseModel):
    petitioner_score: int = Field(description="0-100 strength of the petitioner's case as argued")
    respondent_score: int
    petitioner_strengths: list[str]
    petitioner_weaknesses: list[str]
    respondent_strengths: list[str]
    respondent_weaknesses: list[str]
    evidence_gaps: list[str]
    likely_objections: list[str]
    legal_gaps: list[str]
    predicted_outcome: str
    confidence: int
    advice_petitioner: list[str]
    advice_respondent: list[str]


class DetectedDocument(BaseModel):
    checklist_id: str
    evidence_quote: str = Field(description="Short quote from the uploaded text showing the document is present")


class ReviewIssue(BaseModel):
    severity: Literal["critical", "warning", "info"]
    issue: str
    fix: str


class DocumentReview(BaseModel):
    detected_documents: list[DetectedDocument]
    issues: list[ReviewIssue]
    summary: str
