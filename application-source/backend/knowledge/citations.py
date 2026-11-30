"""Deterministic extraction of legal citations and case entities.

Runs before any LLM sees a document (architecture pillar 1: "extract
entities deterministically before LLM exposure"), so section numbers, dates
and amounts in the output can be traced back to the source text.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

from knowledge.acts import ACTS, alias_index

_ALIASES = alias_index()
# Longest alias first so "indian penal code" wins over "ipc"-like fragments.
_ALIAS_PATTERN = "|".join(sorted((re.escape(a) for a in _ALIASES if len(a) >= 2), key=len, reverse=True))

_SECTION_NO = r"\d{1,4}(?:\s?[A-Z]{1,2}\b)?(?:\s?\(\d+[a-z]?\))*(?:\s?\([a-z]{1,3}\))?"
_SECTION_LIST = rf"{_SECTION_NO}(?:\s*(?:,|/|&|and|r/w|read with|or)\s*{_SECTION_NO})*"

# "Section 302 IPC", "Sections 323, 504 and 506 of the IPC", "u/s 420 IPC", "S. 138 NI Act", "302/34 IPC"
_SECTION_FIRST = re.compile(
    rf"(?:\b(?:sections?|secs?\.?|ss?\.|u/s\.?|under\s+section)\s*)?(?P<nums>{_SECTION_LIST})\s*(?:,\s*)?"
    rf"(?:of\s+(?:the\s+)?)?(?P<act>{_ALIAS_PATTERN})\b",
    re.IGNORECASE,
)
# "IPC 302", "BNS section 103", "IPC s.420"
_ACT_FIRST = re.compile(
    rf"\b(?P<act>{_ALIAS_PATTERN})\s*(?:,\s*)?(?:sections?|sec\.?|s\.)?\s*(?P<nums>{_SECTION_LIST})",
    re.IGNORECASE,
)
_ARTICLE = re.compile(
    r"\b(?:articles?|arts?\.)\s*(?P<nums>\d{1,3}[A-Z]{0,2}(?:\s*\(\d+\))?(?:\s*(?:,|and|&|/)\s*\d{1,3}[A-Z]{0,2}(?:\s*\(\d+\))?)*)",
    re.IGNORECASE,
)

_MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec|january|february|march|april|june|july|august|september|october|november|december"
_DATE_PATTERNS = [
    (re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b"), "dmy"),
    (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), "ymd"),
    (re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({_MONTHS})\.?,?\s+(\d{{4}})\b", re.I), "d_mon_y"),
    (re.compile(rf"\b({_MONTHS})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I), "mon_d_y"),
]
_AMOUNT = re.compile(
    r"(?:₹|rs\.?|inr|rupees)\s*(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr\.?|thousand|k)?"
    r"|(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|crores?)\s*(?:rupees)?",
    re.IGNORECASE,
)
_FIR = re.compile(r"\b(?:FIR|F\.I\.R\.?|crime)\s*(?:no\.?|number|#)?\s*[:\-]?\s*(\d{1,6}\s*/\s*\d{2,4})", re.I)
_CASE_NO = re.compile(
    r"\b((?:W\.?P\.?|Writ Petition|Crl\.?\s?A\.?|Criminal Appeal|C\.?A\.?|Civil Appeal|S\.?L\.?P\.?|C\.?C\.?|O\.?S\.?|"
    r"M\.?A\.?C\.?T\.?|MACP|CS|CRL\.?M\.?C\.?|Bail Appl(?:ication)?\.?|B\.?A\.?|Complaint Case|RFA|FAO|CMA|Suit)"
    r"\s*(?:\([A-Za-z]+\)\s*)?(?:No\.?)?\s*\d{1,6}\s*(?:/|of)\s*\d{2,4})",
    re.I,
)
_POLICE_STATION = re.compile(r"\b(?:P\.?S\.?|police station)\s*[:\-]?\s*([A-Z][A-Za-z]+(?:\s[A-Z][A-Za-z]+){0,2})")
_COURT = re.compile(
    r"\b((?:Hon'?ble\s+)?(?:Supreme Court of India|High Court of [A-Z][a-z]+(?:\s(?:and|&)\s[A-Z][a-z]+)?|[A-Z][a-z]+ High Court|"
    r"(?:Additional\s+|Principal\s+)?(?:District|Sessions|Family|Civil|Consumer|Metropolitan Magistrate'?s?|Judicial Magistrate'?s?)"
    r"\s+(?:and Sessions\s+)?(?:Court|Commission|Judge)(?:,\s*[A-Z][a-z]+)?|"
    r"(?:District|State|National) Consumer Disputes Redressal Commission|Motor Accident Claims Tribunal))"
)


def _split_numbers(nums: str) -> list[str]:
    parts = re.split(r"\s*(?:,|/|&|\band\b|\bor\b|r/w|read with)\s*", nums, flags=re.I)
    out = []
    for part in parts:
        part = part.strip()
        match = re.match(r"(\d{1,4})\s?([A-Z]{1,2})?\b", part, re.I)
        if match:
            number = match.group(1) + (match.group(2) or "").upper()
            sub = re.findall(r"\((\d+[a-z]?)\)", part)
            out.append(number + (f"({sub[0]})" if sub else ""))
    return out


def extract_citations(text: str) -> list[dict[str, Any]]:
    """Find statutory citations; returns unique {act_id, section, raw, doc_id}."""
    from knowledge.corpus import LawCorpus

    corpus = LawCorpus.get()
    found: dict[tuple[str, str], dict[str, Any]] = {}
    spans: list[tuple[int, int]] = []

    def add(act_id: str, section: str, raw: str, start: int) -> None:
        base = re.match(r"\d+[A-Z]*", section)
        key = (act_id, base.group(0) if base else section)
        if key in found:
            return
        doc = corpus.find_section(act_id, section)
        info = ACTS.get(act_id)
        found[key] = {
            "act_id": act_id,
            "act_short": info.short if info else act_id,
            "section": section,
            "raw": raw.strip(),
            "doc_id": doc.id if doc else None,
            "title": doc.title if doc else None,
            "status": info.status if info else None,
            "position": start,
        }

    for pattern in (_SECTION_FIRST, _ACT_FIRST):
        for match in pattern.finditer(text or ""):
            if any(s <= match.start() < e for s, e in spans):
                continue
            act_id = _ALIASES.get(match.group("act").lower().strip())
            if not act_id or act_id == "constitution_1950":
                continue
            nums = match.group("nums")
            # Avoid treating years ("2023") or bare numbers far from section words as sections.
            numbers = [n for n in _split_numbers(nums) if not re.fullmatch(r"(19|20)\d\d", n)]
            if not numbers:
                continue
            spans.append((match.start(), match.end()))
            for number in numbers:
                add(act_id, number, match.group(0), match.start())

    for match in _ARTICLE.finditer(text or ""):
        for number in _split_numbers(match.group("nums")):
            add("constitution_1950", number, match.group(0), match.start())

    return sorted(found.values(), key=lambda c: c["position"])


def _parse_date(groups: tuple[str, ...], kind: str) -> date | None:
    try:
        if kind == "dmy":
            d, m, y = (int(g) for g in groups)
            return date(y, m, d)
        if kind == "ymd":
            y, m, d = (int(g) for g in groups)
            return date(y, m, d)
        if kind == "d_mon_y":
            d, mon, y = groups
            return datetime.strptime(f"{int(d)} {mon[:3]} {y}", "%d %b %Y").date()
        if kind == "mon_d_y":
            mon, d, y = groups
            return datetime.strptime(f"{int(d)} {mon[:3]} {y}", "%d %b %Y").date()
    except ValueError:
        return None
    return None


def _amount_value(number: str, unit: str | None) -> float | None:
    try:
        value = float(number.replace(",", ""))
    except ValueError:
        return None
    unit = (unit or "").lower().rstrip(".")
    if unit.startswith(("lakh", "lac")):
        value *= 100_000
    elif unit.startswith(("crore", "cr")):
        value *= 10_000_000
    elif unit in ("thousand", "k"):
        value *= 1_000
    return value


def _context(text: str, start: int, end: int, width: int = 70) -> str:
    left = max(0, start - width)
    right = min(len(text), end + width)
    snippet = " ".join(text[left:right].split())
    return ("…" if left else "") + snippet + ("…" if right < len(text) else "")


def extract_entities(text: str) -> dict[str, Any]:
    text = text or ""
    dates = []
    seen_dates = set()
    for pattern, kind in _DATE_PATTERNS:
        for match in pattern.finditer(text):
            parsed = _parse_date(match.groups(), kind)
            if not parsed or not (1900 <= parsed.year <= 2100):
                continue
            key = (parsed, match.start())
            if parsed in {d for d, _ in seen_dates if abs(_ - match.start()) < 3}:
                continue
            seen_dates.add(key)
            dates.append({"date": parsed.isoformat(), "raw": match.group(0), "context": _context(text, match.start(), match.end())})
    dates.sort(key=lambda d: d["date"])

    amounts = []
    for match in _AMOUNT.finditer(text):
        number = match.group(1) or match.group(3)
        unit = match.group(2) or match.group(4)
        value = _amount_value(number, unit) if number else None
        if value:
            amounts.append({"value": value, "raw": match.group(0).strip(), "context": _context(text, match.start(), match.end())})

    def uniq(values):
        out = []
        for v in values:
            v = " ".join(v.split())
            if v not in out:
                out.append(v)
        return out

    return {
        "citations": extract_citations(text),
        "dates": dates,
        "amounts": amounts,
        "fir_numbers": uniq(m.group(1) for m in _FIR.finditer(text)),
        "case_numbers": uniq(m.group(1) for m in _CASE_NO.finditer(text)),
        "police_stations": uniq(m.group(1) for m in _POLICE_STATION.finditer(text)),
        "courts": uniq(m.group(1) for m in _COURT.finditer(text)),
    }


def convert_citations(text: str) -> list[dict[str, Any]]:
    """Extract citations and attach old -> new (or new -> old) equivalents."""
    from knowledge.acts import ACT_TO_MAPPING
    from knowledge.corpus import LawCorpus

    corpus = LawCorpus.get()
    out = []
    for citation in extract_citations(text):
        code = ACT_TO_MAPPING.get(citation["act_id"])
        conversion = corpus.convert(code, citation["section"]) if code else None
        out.append({
            **citation,
            "equivalents": [
                {"label": r["new"] if conversion["direction"] == "old_to_new" else r["old"],
                 "doc_id": (r["target"] or {}).get("id"), "title": (r["target"] or {}).get("title"), "note": r["note"]}
                for r in (conversion or {}).get("results", [])
            ] if conversion else [],
            "direction": conversion["direction"] if conversion else None,
        })
    return out
