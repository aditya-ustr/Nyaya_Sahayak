"""Case Readiness & Adjournment Prevention (FR-2).

Deterministic and explainable: a rules engine scores the filing against the
checklist for its case type, checks statutory time limits from the dates
given, and estimates adjournment risk with a transparent logistic formula
whose factor contributions are returned to the UI. An optional AI review
reads uploaded documents and reports which checklist items they evidence.
"""

from __future__ import annotations

import math
from datetime import date
from typing import Any

from agentic.agent_persona_langchain import DocumentReviewAgent
from agentic.schemas import DocumentReview
from knowledge.corpus import LawCorpus
from orchestration.service.common import run_structured


def case_types() -> list[dict[str, Any]]:
    corpus = LawCorpus.get()
    rules = corpus.readiness_rules
    out = []
    for case_type in rules.get("case_types", []):
        out.append({**case_type, "law_refs": [corpus.doc(p).summary(140) for p in case_type["law"] if corpus.doc(p)]})
    return out


def procedural_checks() -> list[dict[str, Any]]:
    return LawCorpus.get().readiness_rules.get("procedural_checks", [])


def _rule(case_type_id: str) -> dict[str, Any] | None:
    return next((c for c in LawCorpus.get().readiness_rules.get("case_types", []) if c["id"] == case_type_id), None)


def _parse(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def _date_checks(rule: dict[str, Any], dates: dict[str, str]) -> list[dict[str, Any]]:
    results = []
    for check in rule.get("date_checks", []):
        start, end = _parse(dates.get(check["from"])), _parse(dates.get(check["to"]))
        if check["to"] == "filing_date" and end is None and start is not None:
            end = date.today()
        if start is None or end is None:
            results.append({**check, "status": "unknown", "days": None,
                            "message": "Enter the dates to check this time limit."})
            continue
        days = (end - start).days
        ok = True
        message = f"{days} days."
        if "max_days" in check and days > check["max_days"]:
            ok = False
            message = f"{days} days — exceeds the {check['max_days']}-day limit. Consider a condonation-of-delay application where the law allows it."
        if "min_days" in check and days < check["min_days"]:
            ok = False
            message = f"{days} days — must be at least {check['min_days']} days."
        if days < 0:
            ok, message = False, "The dates are in the wrong order."
        results.append({**check, "status": "pass" if ok else "fail", "days": days, "message": message})
    return results


def _sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def assess(
    case_type: str,
    documents_present: list[str],
    not_applicable: list[str] | None = None,
    procedural_done: list[str] | None = None,
    dates: dict[str, str] | None = None,
    prior_adjournments: int = 0,
    next_hearing: str | None = None,
    filing_date: str | None = None,
) -> dict[str, Any]:
    rule = _rule(case_type)
    if rule is None:
        raise ValueError(f"Unknown case type: {case_type}")
    present = set(documents_present or [])
    skipped = set(not_applicable or [])
    done = set(procedural_done or [])
    dates = dict(dates or {})

    applicable = [d for d in rule["documents"] if d["id"] not in skipped and not (d.get("conditional") and d["id"] not in present)]
    total_weight = sum(d["weight"] for d in applicable) or 1
    got_weight = sum(d["weight"] for d in applicable if d["id"] in present)
    doc_score = 100 * got_weight / total_weight

    checks = procedural_checks()
    proc_total = sum(c["weight"] for c in checks) or 1
    proc_score = 100 * sum(c["weight"] for c in checks if c["id"] in done) / proc_total

    missing = [d for d in applicable if d["id"] not in present]
    missing_critical = [d for d in missing if d.get("critical")]
    date_results = _date_checks(rule, dates)
    failed_dates = [r for r in date_results if r["status"] == "fail"]
    failed_critical_dates = [r for r in failed_dates if r.get("critical")]

    score = 0.72 * doc_score + 0.28 * proc_score
    score -= 4 * len(missing_critical) + 15 * len(failed_critical_dates) + 5 * (len(failed_dates) - len(failed_critical_dates))
    score = max(0.0, min(100.0, score))
    if score >= 85 and not missing_critical and not failed_critical_dates:
        grade = "Ready"
    elif score >= 65:
        grade = "Nearly ready"
    elif score >= 40:
        grade = "Needs work"
    else:
        grade = "Not ready"

    # ---- adjournment risk: transparent logistic model (hand-calibrated) ----
    factors: list[dict[str, Any]] = []

    def factor(label: str, weight: float) -> None:
        if weight:
            factors.append({"label": label, "weight": round(weight, 2)})

    factor(f"{len(missing_critical)} critical document(s) missing", 0.95 * len(missing_critical))
    factor(f"{len(missing) - len(missing_critical)} other document(s) missing", 0.22 * (len(missing) - len(missing_critical)))
    for check in checks:
        if check["id"] not in done:
            factor(f"Not done: {check['label']}", check["risk"] * 4.5)
    factor(f"{len(failed_dates)} time-limit problem(s)", 0.7 * len(failed_dates))
    if prior_adjournments:
        factor(f"{prior_adjournments} earlier adjournment(s)", 0.32 * min(prior_adjournments, 8))
    filed = _parse(filing_date) or _parse(dates.get("filing_date"))
    if filed and (date.today() - filed).days > 3 * 365:
        factor("Case pending more than 3 years", 0.35)
    hearing = _parse(next_hearing)
    days_to_hearing = (hearing - date.today()).days if hearing else None
    if days_to_hearing is not None and 0 <= days_to_hearing <= 7 and score < 70:
        factor("Hearing within 7 days with an incomplete file", 0.5)
    logit = -2.3 + sum(f["weight"] for f in factors)
    risk = _sigmoid(logit)
    level = "high" if risk >= 0.6 else "medium" if risk >= 0.3 else "low"
    factors.sort(key=lambda f: f["weight"], reverse=True)

    actions = [f"Obtain / file: {d['label']}" for d in missing_critical]
    actions += [f"Fix time limit: {r['label']} ({r['message']})" for r in failed_dates]
    actions += [f"{c['label']}" for c in checks if c["id"] not in done and c["risk"] >= 0.1]
    actions += [f"Add: {d['label']}" for d in missing if not d.get("critical")]

    return {
        "case_type": {"id": rule["id"], "label": rule["label"], "forum": rule["forum"]},
        "score": round(score, 1),
        "grade": grade,
        "document_score": round(doc_score, 1),
        "procedural_score": round(proc_score, 1),
        "missing_critical": missing_critical,
        "missing_other": [d for d in missing if not d.get("critical")],
        "present": [d for d in applicable if d["id"] in present],
        "date_checks": date_results,
        "adjournment_risk": {"probability": round(risk, 3), "level": level, "factors": factors[:8],
                             "model": "Explainable heuristic (logistic over checklist gaps, procedural readiness, history). Not trained on court data."},
        "actions": actions[:10],
        "days_to_hearing": days_to_hearing,
    }


def ai_review(case_type: str, documents: list[dict[str, str]], language: str = "auto") -> dict[str, Any]:
    rule = _rule(case_type)
    if rule is None:
        raise ValueError(f"Unknown case type: {case_type}")
    checklist = "\n".join(f"- {d['id']}: {d['label']}{' (critical)' if d.get('critical') else ''}" for d in rule["documents"])
    docs = "\n\n".join(f"=== {d.get('name', 'Document')} ===\n{(d.get('text') or '')[:12000]}" for d in documents)
    content = (f"Case type: {rule['label']}\nForum: {rule['forum']}\n\nFiling checklist (use these ids):\n{checklist}\n\n"
               f"Uploaded document text:\n{docs}")
    data, metrics = run_structured(DocumentReviewAgent(), DocumentReview, content,
                                   {"persona": "admin", "language": language, "sources_block": ""}, max_tokens=4000)
    valid = {d["id"] for d in rule["documents"]}
    data["detected_documents"] = [d for d in data.get("detected_documents", []) if d.get("checklist_id") in valid]
    return {"review": data, **metrics}
