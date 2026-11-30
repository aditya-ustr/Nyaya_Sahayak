"""Legal-issue analyser (FR-1), research engine (FR-3) and advocate co-pilot (FR-4)."""

from __future__ import annotations

from typing import Any, Iterator

from agentic.agent_persona_langchain import (
    CaseAnalyzerAgent,
    DraftingAgent,
    HearingPrepAgent,
    ResearchMemoAgent,
)
from agentic.schemas import CaseAnalysis, HearingPrep, ResearchMemo
from knowledge.corpus import LawCorpus
from knowledge.retriever import Retriever
from orchestration.connector.indian_kanoon import IndianKanoon
from orchestration.service.common import (
    LLMUnavailable,
    merge_hits,
    resolve_id_list,
    resolve_refs,
    retrieve,
    run_structured,
    sources_payload,
    sse,
    stream_text,
)
from orchestration.service.drafting_templates import TEMPLATES, template_by_id

HELPLINES = [
    {"number": "112", "label": "Emergency (police, fire, ambulance)"},
    {"number": "15100", "label": "NALSA free legal aid"},
    {"number": "1930", "label": "Cyber fraud (and cybercrime.gov.in)"},
    {"number": "181", "label": "Women helpline"},
    {"number": "1098", "label": "Childline"},
    {"number": "1915", "label": "National Consumer Helpline"},
    {"number": "14567", "label": "Elder line (senior citizens)"},
]


def analyze_issue(description: str, persona: str = "citizen", language: str = "auto",
                  state: str | None = None) -> dict[str, Any]:
    corpus = LawCorpus.get()
    statute_hits, _ = retrieve(description, limit=8, kinds=["statute"])
    guide_hits, _ = retrieve(description, limit=3, kinds=["procedure"])
    constitution_hits, _ = retrieve(description, limit=2, kinds=["statute"], acts=["constitution_1950"])
    hits = merge_hits(statute_hits, guide_hits, constitution_hits, limit=13)
    block = Retriever.get().context_block(hits, text_chars=1100)
    case_types = corpus.readiness_rules.get("case_types", [])
    allowed = ", ".join(f"{c['id']} ({c['label']})" for c in case_types)
    content = (
        f"Situation described by the user:\n\"\"\"\n{description.strip()}\n\"\"\"\n"
        + (f"State / UT: {state}\n" if state else "")
        + f"\nAllowed readiness_case_type values: {allowed}, none."
    )
    data, metrics = run_structured(
        CaseAnalyzerAgent(), CaseAnalysis, content,
        {"persona": persona, "language": language, "sources_block": block},
    )
    data["applicable_laws"] = resolve_refs(data.get("applicable_laws"), hits)
    data["constitutional_provisions"] = resolve_refs(data.get("constitutional_provisions"), hits)
    if data.get("readiness_case_type") not in {c["id"] for c in case_types}:
        data["readiness_case_type"] = "none"
    data["confidence"] = max(0, min(100, int(data.get("confidence") or 0)))
    return {"analysis": data, "sources": sources_payload(hits), "helplines": HELPLINES, **metrics}


# ----------------------------------------------------------------- research
def research_search(query: str, include_repealed: bool = False, limit: int = 10) -> dict[str, Any]:
    retriever = Retriever.get()
    statutes = retriever.search(query, limit=limit, kinds=["statute"], include_repealed=include_repealed)
    cases = retriever.search(query, limit=8, kinds=["case"])
    guides = retriever.search(query, limit=3, kinds=["procedure"])
    corpus = LawCorpus.get()
    case_items = []
    for hit in cases:
        detail = corpus.case_detail(hit.doc.id) or {}
        case_items.append({**hit.to_dict(400), "relations": detail.get("relations", []),
                           "provisions": detail.get("provisions", [])})
    kanoon = IndianKanoon()
    external = kanoon.search(query) if kanoon.configured else None
    return {
        "statutes": [h.to_dict(360) for h in statutes],
        "cases": case_items,
        "guides": [h.to_dict(240) for h in guides],
        "external": external,
        "external_configured": kanoon.configured,
        "semantic": retriever.semantic_ready,
    }


def research_memo(query: str, facts: str = "", persona: str = "advocate", language: str = "auto") -> dict[str, Any]:
    text = f"{query}\n{facts}".strip()
    statutes, _ = retrieve(text, limit=7, kinds=["statute"])
    cases, _ = retrieve(text, limit=7, kinds=["case"])
    corpus = LawCorpus.get()
    # Pull in cases linked through the precedent graph (overruled / followed).
    linked = []
    for hit in cases[:5]:
        for rel in (corpus.case_detail(hit.doc.id) or {}).get("relations", []):
            target = rel.get("target")
            if target:
                doc = corpus.doc(target["id"])
                if doc:
                    linked.append(type(hit)(doc, 0.3, "graph"))
    hits = merge_hits(statutes, cases, linked, limit=16)
    block = Retriever.get().context_block(hits, text_chars=900)
    content = f"Research question:\n{query}\n" + (f"\nFacts:\n\"\"\"\n{facts}\n\"\"\"" if facts else "")
    data, metrics = run_structured(ResearchMemoAgent(), ResearchMemo, content,
                                   {"persona": persona, "language": language, "sources_block": block}, max_tokens=7000)
    for key in ("statutory_framework", "supporting_precedents", "contradicting_precedents"):
        data[key] = resolve_refs(data.get(key), hits)
    return {"memo": data, "sources": sources_payload(hits), **metrics}


# ------------------------------------------------------------- co-pilot
def hearing_prep(case_summary: str, side: str, court: str = "", stage: str = "", relief: str = "",
                 language: str = "auto") -> dict[str, Any]:
    text = f"{case_summary}\n{relief}"
    statutes, _ = retrieve(text, limit=8, kinds=["statute"])
    cases, _ = retrieve(text, limit=6, kinds=["case"])
    hits = merge_hits(statutes, cases, limit=14)
    block = Retriever.get().context_block(hits, text_chars=900)
    content = (
        f"We act for the {side}.\nCourt: {court or 'not stated'}\nStage: {stage or 'not stated'}\n"
        f"Relief sought / defended: {relief or 'not stated'}\n\nCase summary:\n\"\"\"\n{case_summary}\n\"\"\""
    )
    data, metrics = run_structured(HearingPrepAgent(), HearingPrep, content,
                                   {"persona": "advocate", "language": language, "sources_block": block}, max_tokens=7000)
    data["authorities"] = resolve_refs(data.get("authorities"), hits)
    for argument in data.get("arguments", []):
        argument["support_sources"] = resolve_id_list(argument.get("support"), hits)
    return {"prep": data, "sources": sources_payload(hits), **metrics}


def draft_stream(template_id: str, fields: dict[str, str], language: str = "auto",
                 instructions: str = "") -> Iterator[str]:
    template = template_by_id(template_id)
    if template is None:
        yield sse("error", {"message": "Unknown template."})
        return
    facts = "\n".join(f"- {f['label']}: {fields.get(f['id'], '').strip() or '[not provided]'}" for f in template["fields"])
    query = f"{template['label']} {template.get('search', '')} " + " ".join(v for v in fields.values() if v)[:600]
    hits, block = retrieve(query, limit=6, kinds=["statute", "procedure"])
    yield sse("sources", sources_payload(hits))
    content = (
        f"Document to draft: {template['label']}\nPurpose: {template['description']}\n"
        f"Drafting guidance: {template.get('guidance', '')}\n\nFacts provided:\n{facts}\n"
        + (f"\nAdditional instructions: {instructions}" if instructions else "")
    )
    try:
        for delta in stream_text(DraftingAgent(), content, {"persona": "advocate", "language": language,
                                                             "sources_block": block}, max_tokens=5000):
            yield sse("delta", {"text": delta})
    except LLMUnavailable as error:
        yield sse("error", {"message": str(error)})
        return
    yield sse("done", {})


def templates() -> list[dict[str, Any]]:
    return TEMPLATES
