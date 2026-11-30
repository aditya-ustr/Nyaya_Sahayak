"""HTTP routes for the library, AI modules and court administration."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import StreamingResponse

from api.schemas import (
    AnalyzeRequest,
    CaseRecord,
    CaseUpdate,
    ConvertTextRequest,
    DraftRequest,
    HearingPrepRequest,
    JudgeRequest,
    ResearchRequest,
    ReadinessRequest,
    ReviewRequest,
    SimulationRequest,
)
from knowledge.acts import CATEGORIES, MAPPING_ACTS
from knowledge.citations import convert_citations, extract_entities
from knowledge.corpus import LawCorpus
from knowledge.retriever import Retriever
from knowledge.vector_index import VectorIndex
from orchestration.security.privacy import redact, redaction_notice
from orchestration.service import analysis_service, court_service, judge_service, readiness_service
from orchestration.service.common import llm_configured
from orchestration.service.document_service import DocumentError, extract_document
from orchestration.service.simulation_flow import CourtroomSimulation
from orchestration.storage.database import recent_audit

router = APIRouter()
SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}


def _clean(request: Request, text: str) -> str:
    """Redact sensitive IDs and remember what was removed for the response/audit."""
    result = redact(text)
    if result.found:
        found = getattr(request.state, "redactions", {})
        for key, value in result.found.items():
            found[key] = found.get(key, 0) + value
        request.state.redactions = found
    return result.text


def _privacy(request: Request) -> dict[str, Any]:
    found = getattr(request.state, "redactions", {})
    return {"privacy_notice": redaction_notice(found)} if found else {}


# ------------------------------------------------------------------ system
@router.get("/health", tags=["system"])
def health() -> dict[str, Any]:
    vectors = VectorIndex.get()
    return {
        "status": "ok",
        "llm_configured": llm_configured(),
        "semantic_search": vectors.available,
        "semantic_status": vectors.reason,
        "corpus": LawCorpus.get().stats(),
    }


@router.get("/meta", tags=["system"])
def meta() -> dict[str, Any]:
    corpus = LawCorpus.get()
    return {
        "stats": corpus.stats(),
        "categories": CATEGORIES,
        "helplines": analysis_service.HELPLINES,
        "data_sources": [
            {"name": "India Code (Legislative Department, Government of India)", "url": "https://www.indiacode.gov.in/",
             "use": "Official bare-act text (via NyayaLabs98/nyaya-statute-db)"},
            {"name": "NyayaLabs98/nyaya-statute-db (Hugging Face)", "url": "https://huggingface.co/datasets/NyayaLabs98/nyaya-statute-db",
             "use": "BNS, BNSS, BSA, Constitution, 24 other acts, official IPC/CrPC/IEA mapping tables, procedural guidance"},
            {"name": "civictech-India/Indian-Law-Penal-Code-Json (GitHub)", "url": "https://github.com/civictech-India/Indian-Law-Penal-Code-Json",
             "use": "Repealed IPC, CrPC and Evidence Act text; CPC; Indian Divorce Act"},
            {"name": "Nyay Sahayak curated landmark judgments", "url": None,
             "use": f"{corpus.stats()['cases']} Supreme Court / Privy Council decisions with precedent relations (editorial summaries)"},
            {"name": "Indian Kanoon API (optional)", "url": "https://api.indiankanoon.org/",
             "use": "Live judgment search when INDIAN_KANOON_API_TOKEN is configured"},
        ],
    }


@router.get("/admin/audit", tags=["system"])
def audit(limit: int = Query(100, ge=1, le=500)) -> list[dict[str, Any]]:
    return recent_audit(limit)


# ----------------------------------------------------------------- library
@router.get("/library/acts", tags=["library"])
def library_acts() -> list[dict[str, Any]]:
    return LawCorpus.get().acts_overview()


@router.get("/library/acts/{act_id}", tags=["library"])
def library_act(act_id: str) -> dict[str, Any]:
    detail = LawCorpus.get().act_detail(act_id)
    if detail is None:
        raise HTTPException(404, "Act not found")
    return detail


@router.get("/library/sections/{doc_id:path}", tags=["library"])
def library_section(doc_id: str) -> dict[str, Any]:
    corpus = LawCorpus.get()
    doc = corpus.doc(doc_id)
    if doc is None or doc.kind == "case":
        raise HTTPException(404, "Section not found")
    prev_id, next_id = corpus.neighbours(doc)
    return {
        **doc.full(),
        "equivalents": corpus.equivalents(doc),
        "cases": corpus.cases_for(doc.id),
        "prev": corpus.doc(prev_id).summary(0) if prev_id else None,
        "next": corpus.doc(next_id).summary(0) if next_id else None,
        "cross_references": [c for c in extract_entities(doc.text)["citations"] if c["doc_id"] and c["doc_id"] != doc.id][:12],
    }


@router.get("/library/search", tags=["library"])
def library_search(
    q: str = Query(..., min_length=1, max_length=500),
    acts: str | None = Query(None, description="Comma-separated act ids"),
    kinds: str | None = Query(None, description="statute,procedure,case"),
    include_repealed: bool = False,
    limit: int = Query(20, ge=1, le=50),
) -> dict[str, Any]:
    hits = Retriever.get().search(
        q, limit=limit,
        acts=[a for a in (acts or "").split(",") if a] or None,
        kinds=[k for k in (kinds or "").split(",") if k] or None,
        include_repealed=include_repealed or bool(acts and any(a in acts for a in ("ipc_1860", "crpc_1973", "iea_1872"))),
    )
    return {"query": q, "semantic": Retriever.get().semantic_ready, "results": [h.to_dict(320) for h in hits]}


@router.get("/library/guides", tags=["library"])
def library_guides() -> list[dict[str, Any]]:
    corpus = LawCorpus.get()
    return [d.summary(400) | {"chapter": d.chapter, "tags": d.tags} for d in corpus.by_act.get("procedures_kb", [])]


@router.get("/library/guides/{guide_id}", tags=["library"])
def library_guide(guide_id: str) -> dict[str, Any]:
    doc = LawCorpus.get().doc(f"procedures_kb:{guide_id}")
    if doc is None:
        raise HTTPException(404, "Guide not found")
    return doc.full() | {"cross_references": [c for c in extract_entities(doc.text)["citations"] if c["doc_id"]]}


# --------------------------------------------------------------- converter
@router.get("/mappings/convert", tags=["converter"])
def convert(act: str = Query(..., description="IPC, CrPC, IEA, BNS, BNSS or BSA"), section: str = Query(..., max_length=20)) -> dict[str, Any]:
    code = next((k for k in MAPPING_ACTS if k.lower() == act.lower()), None)
    if code is None:
        raise HTTPException(400, "act must be one of IPC, CrPC, IEA, BNS, BNSS, BSA")
    return LawCorpus.get().convert(code, section.strip().upper())


@router.post("/mappings/extract", tags=["converter"])
def convert_text(body: ConvertTextRequest, request: Request) -> dict[str, Any]:
    text = _clean(request, body.text)
    return {"citations": convert_citations(text), **_privacy(request)}


@router.get("/mappings/table", tags=["converter"])
def mapping_table(old_act: str = Query("IPC")) -> list[dict[str, Any]]:
    corpus = LawCorpus.get()
    rows = [m for m in corpus.mappings if m["old_act"].lower() == old_act.lower()]
    out = []
    for row in rows:
        old_doc = corpus.doc(row["old_id"])
        new_doc = corpus.doc(row["new_id"]) if row["new_id"] else None
        out.append({**row, "old_title": old_doc.title if old_doc else None, "new_title": new_doc.title if new_doc else None})
    return out


# ------------------------------------------------------------------- cases
@router.get("/precedents", tags=["research"])
def precedents(q: str | None = None, area: str | None = None) -> list[dict[str, Any]]:
    corpus = LawCorpus.get()
    docs = corpus.by_act.get("cases", [])
    if q:
        ids = {h.doc.id for h in Retriever.get().search(q, limit=40, kinds=["case"])}
        docs = [d for d in docs if d.id in ids]
    if area:
        docs = [d for d in docs if area in (d.extra.get("area") or [])]
    return [d.summary(260) | {"area": d.extra.get("area"), "tags": d.tags} for d in sorted(docs, key=lambda d: -(d.extra.get("year") or 0))]


@router.get("/precedents/{case_id}", tags=["research"])
def precedent(case_id: str) -> dict[str, Any]:
    detail = LawCorpus.get().case_detail(case_id)
    if detail is None:
        raise HTTPException(404, "Case not found")
    return detail


# ------------------------------------------------------------- AI modules
@router.post("/assistant/analyze", tags=["assistant"])
def analyze(body: AnalyzeRequest, request: Request) -> dict[str, Any]:
    result = analysis_service.analyze_issue(_clean(request, body.description), body.persona, body.language, body.state)
    return {**result, **_privacy(request)}


@router.post("/research/search", tags=["research"])
def research_search(body: ResearchRequest, request: Request) -> dict[str, Any]:
    return analysis_service.research_search(_clean(request, body.query), body.include_repealed)


@router.post("/research/memo", tags=["research"])
def research_memo(body: ResearchRequest, request: Request) -> dict[str, Any]:
    result = analysis_service.research_memo(_clean(request, body.query), _clean(request, body.facts), language=body.language)
    return {**result, **_privacy(request)}


@router.get("/drafting/templates", tags=["copilot"])
def drafting_templates() -> list[dict[str, Any]]:
    return analysis_service.templates()


@router.post("/drafting/generate", tags=["copilot"])
def drafting_generate(body: DraftRequest, request: Request) -> StreamingResponse:
    fields = {k: _clean(request, v) for k, v in body.fields.items()}
    stream = analysis_service.draft_stream(body.template_id, fields, body.language, _clean(request, body.instructions))
    return StreamingResponse(stream, media_type="text/event-stream", headers=SSE_HEADERS)


@router.post("/copilot/hearing-prep", tags=["copilot"])
def copilot_hearing_prep(body: HearingPrepRequest, request: Request) -> dict[str, Any]:
    result = analysis_service.hearing_prep(_clean(request, body.case_summary), body.side, body.court, body.stage,
                                           _clean(request, body.relief), body.language)
    return {**result, **_privacy(request)}


@router.post("/judge/brief", tags=["judge"])
def judge_brief(body: JudgeRequest, request: Request) -> dict[str, Any]:
    docs = [{"name": d.name, "text": _clean(request, d.text)} for d in body.documents]
    result = judge_service.judge_brief(docs, _clean(request, body.focus), body.language)
    return {**result, **_privacy(request)}


@router.post("/simulation/run", tags=["simulation"])
def simulation(body: SimulationRequest, request: Request) -> StreamingResponse:
    stream = CourtroomSimulation().stream(_clean(request, body.facts), _clean(request, body.petitioner_brief),
                                          _clean(request, body.respondent_brief), body.court, body.rounds)
    return StreamingResponse(stream, media_type="text/event-stream", headers=SSE_HEADERS)


# --------------------------------------------------------------- documents
@router.post("/documents/extract", tags=["documents"])
async def documents_extract(file: UploadFile = File(...)) -> dict[str, Any]:
    data = await file.read()
    try:
        result = extract_document(file.filename or "document", file.content_type or "", data)
    except DocumentError as error:
        raise HTTPException(422, str(error)) from error
    return {**result, "privacy_notice": redaction_notice(result["redactions"])}


@router.post("/documents/entities", tags=["documents"])
def documents_entities(body: ConvertTextRequest, request: Request) -> dict[str, Any]:
    return {**extract_entities(_clean(request, body.text)), **_privacy(request)}


# --------------------------------------------------------------- readiness
@router.get("/readiness/case-types", tags=["readiness"])
def readiness_case_types() -> dict[str, Any]:
    return {"case_types": readiness_service.case_types(), "procedural_checks": readiness_service.procedural_checks()}


@router.post("/readiness/assess", tags=["readiness"])
def readiness_assess(body: ReadinessRequest) -> dict[str, Any]:
    try:
        return readiness_service.assess(**body.model_dump())
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.post("/readiness/review", tags=["readiness"])
def readiness_review(body: ReviewRequest, request: Request) -> dict[str, Any]:
    docs = [{"name": d.name, "text": _clean(request, d.text)} for d in body.documents]
    try:
        result = readiness_service.ai_review(body.case_type, docs, body.language)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    return {**result, **_privacy(request)}


# ------------------------------------------------------------------- court
@router.get("/court/cases", tags=["court"])
def court_cases() -> list[dict[str, Any]]:
    return court_service.list_cases()


@router.post("/court/cases", tags=["court"], status_code=201)
def court_create(body: CaseRecord, request: Request) -> dict[str, Any]:
    data = body.model_dump()
    data["notes"] = _clean(request, data.get("notes") or "") or None
    try:
        return court_service.create_case(data)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error


@router.get("/court/cases/{case_id}", tags=["court"])
def court_case(case_id: int) -> dict[str, Any]:
    case = court_service.get_case(case_id)
    if case is None:
        raise HTTPException(404, "Case not found")
    return {**case, "assessment": court_service.case_assessment(case_id)}


@router.patch("/court/cases/{case_id}", tags=["court"])
def court_update(case_id: int, body: CaseUpdate, request: Request) -> dict[str, Any]:
    data = body.model_dump(exclude_none=True)
    if "notes" in data:
        data["notes"] = _clean(request, data["notes"])
    try:
        case = court_service.update_case(case_id, data)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    if case is None:
        raise HTTPException(404, "Case not found")
    return case


@router.delete("/court/cases/{case_id}", tags=["court"], status_code=204)
def court_delete(case_id: int) -> None:
    if not court_service.delete_case(case_id):
        raise HTTPException(404, "Case not found")


@router.post("/court/samples", tags=["court"])
def court_seed() -> dict[str, int]:
    return {"inserted": court_service.seed_samples()}


@router.delete("/court/samples", tags=["court"])
def court_clear_samples() -> dict[str, int]:
    return {"deleted": court_service.clear_samples()}


@router.get("/court/dashboard", tags=["court"])
def court_dashboard() -> dict[str, Any]:
    return court_service.dashboard()
