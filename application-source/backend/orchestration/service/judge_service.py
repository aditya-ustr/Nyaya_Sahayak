"""AI Judge Assistant (FR-5) and Judgment Support Engine (FR-6).

Pipeline: deterministic entity extraction over every document -> retrieval of
the cited provisions (plus their old/new equivalents) and related precedents ->
one structured LLM pass producing a neutral bench brief. The recommendation is
advisory; the UI always shows that the judge decides.
"""

from __future__ import annotations

from typing import Any

from agentic.agent_persona_langchain import JudgeAssistantAgent
from agentic.schemas import JudgeBrief
from knowledge.citations import extract_entities
from knowledge.corpus import LawCorpus
from knowledge.retriever import Hit, Retriever
from orchestration.service.common import merge_hits, resolve_refs, run_structured, sources_payload

MAX_DOC_CHARS = 14000
MAX_TOTAL_CHARS = 48000


def judge_brief(documents: list[dict[str, str]], focus: str = "", language: str = "auto") -> dict[str, Any]:
    corpus = LawCorpus.get()
    retriever = Retriever.get()
    per_doc_entities = []
    cited: list[Hit] = []
    combined = []
    budget = MAX_TOTAL_CHARS
    for doc in documents:
        name = doc.get("name") or "Document"
        text = (doc.get("text") or "")[:MAX_DOC_CHARS]
        entities = extract_entities(text)
        per_doc_entities.append({"name": name, **entities})
        for citation in entities["citations"]:
            found = corpus.doc(citation["doc_id"]) if citation["doc_id"] else None
            if found:
                cited.append(Hit(found, 1.0, "citation"))
                eq = corpus.equivalents(found)
                for row in eq["replaced_by"]:
                    target = corpus.doc((row.get("target") or {}).get("id", ""))
                    if target:
                        cited.append(Hit(target, 0.95, "mapped"))
        snippet = text[:budget]
        budget -= len(snippet)
        combined.append(f"=== DOCUMENT: {name} ===\n{snippet}")
        if budget <= 0:
            break

    summary_query = (focus + " " + " ".join(d.get("text", "")[:1500] for d in documents))[:3000]
    related_statutes = retriever.search(summary_query, limit=5, kinds=["statute"], include_repealed=True)
    precedents = retriever.search(summary_query, limit=6, kinds=["case"])
    hits = merge_hits(cited, related_statutes, precedents, limit=18)
    block = retriever.context_block(hits, text_chars=800)

    entity_lines = []
    for item in per_doc_entities:
        dates = ", ".join(f"{d['date']} ({d['raw']})" for d in item["dates"][:25])
        cites = ", ".join(f"{c['act_short']} {c['section']}" for c in item["citations"])
        amounts = ", ".join(a["raw"] for a in item["amounts"][:15])
        entity_lines.append(f"- {item['name']}: dates [{dates}]; sections [{cites}]; amounts [{amounts}]; "
                            f"FIR {item['fir_numbers']}; cases {item['case_numbers']}")
    content = (
        (f"Focus requested by the judge: {focus}\n\n" if focus else "")
        + "PRE-EXTRACTED ENTITIES (deterministic, from the documents):\n" + "\n".join(entity_lines)
        + "\n\nCASE DOCUMENTS:\n" + "\n\n".join(combined)
    )
    data, metrics = run_structured(JudgeAssistantAgent(), JudgeBrief, content,
                                   {"persona": "judge", "language": language, "sources_block": block},
                                   max_tokens=9000)
    data["applicable_law"] = resolve_refs(data.get("applicable_law"), hits)
    data["precedents"] = resolve_refs(data.get("precedents"), hits)
    recommendation = data.get("recommendation") or {}
    recommendation["confidence"] = max(0, min(100, int(recommendation.get("confidence") or 0)))
    data["timeline"] = sorted(data.get("timeline") or [], key=lambda e: (e.get("date") or "9999"))
    return {"brief": data, "entities": per_doc_entities, "sources": sources_payload(hits), **metrics}
