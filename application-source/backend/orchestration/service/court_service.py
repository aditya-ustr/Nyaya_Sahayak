"""Court administration: case registry and backlog analytics (FR-8).

Each case is re-scored by the readiness engine whenever it changes, so the
dashboard's adjournment forecast is the sum of explainable per-case risks.
Sample cases are synthetic and flagged ``is_sample`` so the UI labels them.
"""

from __future__ import annotations

import random
from collections import Counter
from datetime import date, timedelta
from typing import Any

from knowledge.corpus import LawCorpus
from orchestration.service.readiness_service import assess, procedural_checks
from orchestration.storage.database import connect, encode_case, now_iso, row_to_case

STAGES = ["Filing", "Scrutiny", "Notice / Service", "Pleadings", "Evidence", "Arguments", "Judgment reserved", "Disposed"]
EDITABLE = ("title", "case_number", "case_type", "court", "stage", "filing_date", "next_hearing", "prior_adjournments",
            "documents_present", "not_applicable", "procedural_done", "dates", "notes")


def _score(data: dict[str, Any]) -> dict[str, Any]:
    result = assess(
        data["case_type"], data.get("documents_present") or [], data.get("not_applicable") or [],
        data.get("procedural_done") or [], data.get("dates") or {}, int(data.get("prior_adjournments") or 0),
        data.get("next_hearing"), data.get("filing_date"),
    )
    return {"readiness_score": result["score"], "adjournment_risk": result["adjournment_risk"]["probability"]}


def list_cases() -> list[dict[str, Any]]:
    with connect() as db:
        rows = db.execute("SELECT * FROM cases ORDER BY COALESCE(next_hearing, '9999'), id").fetchall()
    return [row_to_case(r) for r in rows]


def get_case(case_id: int) -> dict[str, Any] | None:
    with connect() as db:
        row = db.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    return row_to_case(row) if row else None


def create_case(data: dict[str, Any], is_sample: bool = False) -> dict[str, Any]:
    clean = {k: data.get(k) for k in EDITABLE if k in data}
    clean.setdefault("stage", "Filing")
    clean.update(_score({**clean}))
    clean = encode_case(clean)
    stamp = now_iso()
    columns = list(clean) + ["is_sample", "created_at", "updated_at"]
    values = list(clean.values()) + [int(is_sample), stamp, stamp]
    with connect() as db:
        cursor = db.execute(
            f"INSERT INTO cases ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})", values)
        case_id = cursor.lastrowid
    return get_case(case_id)  # type: ignore[arg-type]


def update_case(case_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
    current = get_case(case_id)
    if current is None:
        return None
    merged = {**current, **{k: v for k, v in data.items() if k in EDITABLE}}
    merged.update(_score(merged))
    fields = {k: merged[k] for k in EDITABLE + ("readiness_score", "adjournment_risk")}
    fields = encode_case(fields)
    with connect() as db:
        db.execute(
            f"UPDATE cases SET {', '.join(f'{k} = ?' for k in fields)}, updated_at = ? WHERE id = ?",
            [*fields.values(), now_iso(), case_id],
        )
    return get_case(case_id)


def delete_case(case_id: int) -> bool:
    with connect() as db:
        return db.execute("DELETE FROM cases WHERE id = ?", (case_id,)).rowcount > 0


def clear_samples() -> int:
    with connect() as db:
        return db.execute("DELETE FROM cases WHERE is_sample = 1").rowcount


def case_assessment(case_id: int) -> dict[str, Any] | None:
    case = get_case(case_id)
    if case is None:
        return None
    return assess(case["case_type"], case["documents_present"], case["not_applicable"], case["procedural_done"],
                  case["dates"], case["prior_adjournments"], case["next_hearing"], case["filing_date"])


def seed_samples(count: int = 40, seed: int = 7) -> int:
    """Insert clearly-labelled synthetic cases so the dashboard has data."""
    with connect() as db:
        if db.execute("SELECT COUNT(*) FROM cases WHERE is_sample = 1").fetchone()[0]:
            return 0
    rng = random.Random(seed)
    rules = LawCorpus.get().readiness_rules["case_types"]
    checks = [c["id"] for c in procedural_checks()]
    courts = ["District Court, Court Room 3", "Family Court, Bench 2", "JMFC Court No. 5", "Sessions Court, Court Room 1",
              "District Consumer Commission", "Motor Accident Claims Tribunal", "Civil Judge (Senior Division)"]
    names = ["Arora", "Bose", "Chandra", "Desai", "Fernandes", "Gill", "Iyer", "Joshi", "Khan", "Lal", "Menon",
             "Nair", "Pillai", "Rao", "Sen", "Thomas", "Verma", "Yadav"]
    today = date.today()
    inserted = 0
    for i in range(count):
        rule = rng.choice(rules)
        docs = [d["id"] for d in rule["documents"] if not d.get("conditional") and rng.random() < (0.55 if i % 4 == 0 else 0.85)]
        filed = today - timedelta(days=rng.randint(20, 2400))
        hearing = today + timedelta(days=rng.randint(-3, 45))
        stage = rng.choice(STAGES[:-1])
        a, b = rng.sample(names, 2)
        create_case({
            "title": f"Sample: {a} v. {b}",
            "case_number": f"SAMPLE/{rng.randint(100, 9999)}/{filed.year}",
            "case_type": rule["id"],
            "court": rng.choice(courts),
            "stage": stage,
            "filing_date": filed.isoformat(),
            "next_hearing": hearing.isoformat() if hearing >= today else None,
            "prior_adjournments": rng.choice([0, 0, 1, 1, 2, 3, 4, 6]),
            "documents_present": docs,
            "procedural_done": [c for c in checks if rng.random() < 0.7],
            "dates": {},
            "notes": "Synthetic sample case for demonstration.",
        }, is_sample=True)
        inserted += 1
    return inserted


def dashboard() -> dict[str, Any]:
    cases = list_cases()
    today = date.today()
    labels = {c["id"]: c["label"] for c in LawCorpus.get().readiness_rules["case_types"]}
    pending = [c for c in cases if c["stage"] != "Disposed"]

    def age_days(case):
        try:
            return (today - date.fromisoformat(case["filing_date"])).days
        except (TypeError, ValueError):
            return None

    buckets = Counter()
    for case in pending:
        days = age_days(case)
        if days is None:
            buckets["Unknown"] += 1
        elif days < 365:
            buckets["< 1 year"] += 1
        elif days < 3 * 365:
            buckets["1–3 years"] += 1
        elif days < 5 * 365:
            buckets["3–5 years"] += 1
        else:
            buckets["5+ years"] += 1

    upcoming = []
    for case in pending:
        if not case.get("next_hearing"):
            continue
        try:
            days = (date.fromisoformat(case["next_hearing"]) - today).days
        except ValueError:
            continue
        if 0 <= days <= 30:
            upcoming.append({**case, "days_to_hearing": days})
    upcoming.sort(key=lambda c: (-(c["adjournment_risk"] or 0), c["days_to_hearing"]))
    expected_adjournments = sum(c["adjournment_risk"] or 0 for c in upcoming)

    missing_counter: Counter[str] = Counter()
    rules = {r["id"]: r for r in LawCorpus.get().readiness_rules["case_types"]}
    for case in pending:
        rule = rules.get(case["case_type"])
        if not rule:
            continue
        for doc in rule["documents"]:
            if doc.get("critical") and doc["id"] not in case["documents_present"] and doc["id"] not in case["not_applicable"]:
                missing_counter[doc["label"]] += 1

    high = [c for c in upcoming if (c["adjournment_risk"] or 0) >= 0.6]
    readiness_values = [c["readiness_score"] for c in pending if c["readiness_score"] is not None]
    recommendations = []
    if high:
        recommendations.append(f"{len(high)} hearing(s) in the next 30 days have a high adjournment risk — send deficiency notices now.")
    if missing_counter:
        label, count = missing_counter.most_common(1)[0]
        recommendations.append(f"Most common critical gap: '{label}' missing in {count} pending case(s).")
    old = buckets["3–5 years"] + buckets["5+ years"]
    if old:
        recommendations.append(f"{old} case(s) older than 3 years — consider priority listing or Lok Adalat referral where compoundable.")
    stuck = Counter(c["stage"] for c in pending).most_common(1)
    if stuck:
        recommendations.append(f"Largest queue is at '{stuck[0][0]}' ({stuck[0][1]} cases).")

    return {
        "totals": {
            "cases": len(cases),
            "pending": len(pending),
            "disposed": len(cases) - len(pending),
            "hearings_next_30": len(upcoming),
            "high_risk_next_30": len(high),
            "expected_adjournments_next_30": round(expected_adjournments, 1),
            "avg_readiness": round(sum(readiness_values) / len(readiness_values), 1) if readiness_values else None,
            "sample_cases": sum(1 for c in cases if c["is_sample"]),
        },
        "by_stage": [{"label": s, "count": sum(1 for c in cases if c["stage"] == s)} for s in STAGES],
        "by_type": [{"id": k, "label": labels.get(k, k), "count": v} for k, v in Counter(c["case_type"] for c in pending).most_common()],
        "by_age": [{"label": k, "count": buckets[k]} for k in ("< 1 year", "1–3 years", "3–5 years", "5+ years", "Unknown") if buckets[k]],
        "risk_distribution": [
            {"label": "Low (<30%)", "count": sum(1 for c in pending if (c["adjournment_risk"] or 0) < 0.3)},
            {"label": "Medium (30–60%)", "count": sum(1 for c in pending if 0.3 <= (c["adjournment_risk"] or 0) < 0.6)},
            {"label": "High (≥60%)", "count": sum(1 for c in pending if (c["adjournment_risk"] or 0) >= 0.6)},
        ],
        "upcoming_high_risk": upcoming[:12],
        "top_missing_documents": [{"label": k, "count": v} for k, v in missing_counter.most_common(6)],
        "recommendations": recommendations,
    }
