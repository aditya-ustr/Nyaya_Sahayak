"""Redact sensitive identifiers before text is stored or sent to a model.

Organisation policy forbids processing or displaying SSN, Aadhaar, PAN,
passport, driving-licence and credit-card numbers and patient records. Every
piece of user-supplied text passes through ``redact`` at the API boundary;
the caller is told which categories were removed so the UI can explain it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_CARD = re.compile(r"(?<![\d-])(?:\d[ -]?){12,18}\d(?![\d-])")
_AADHAAR = re.compile(r"(?<!\d)[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?!\d)")
_VID = re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")
_PAN = re.compile(r"\b[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z]\b", re.I)
_PASSPORT = re.compile(r"\b(?:passport(?:\s*(?:no\.?|number|#))?\s*[:\-]?\s*)[A-Z][0-9]{7}\b|\b[A-PR-WY][1-9]\d{6}\b(?=.{0,40}passport)", re.I)
_PASSPORT_KEYWORD = re.compile(r"(passport(?:\s*(?:no\.?|number|#))?\s*[:\-]?\s*)([A-Z][0-9]{7})\b", re.I)
_DL = re.compile(r"\b[A-Z]{2}[ -]?\d{2}[ -]?(?:19|20)\d{2}[ -]?\d{7}\b")
_DL_KEYWORD = re.compile(r"((?:driving\s*licen[cs]e|\bDL)\s*(?:no\.?|number|#)?\s*[:\-]?\s*)([A-Z0-9][A-Z0-9 -]{7,18}[0-9])", re.I)
_SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_PATIENT = re.compile(r"((?:UHID|MRN|patient\s*(?:id|no\.?|number)|IP\s*No\.?|OPD\s*No\.?|medical\s*record\s*(?:no\.?|number))\s*[:\-#]?\s*)([A-Z0-9/-]{4,20})", re.I)
_AADHAAR_KEYWORD = re.compile(r"((?:aadhaa?r|aadhar|UIDAI)\s*(?:card)?\s*(?:no\.?|number|#)?\s*[:\-]?\s*)([\dX* -]{8,16}\d)", re.I)


def _luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


@dataclass
class RedactionResult:
    text: str
    found: dict[str, int] = field(default_factory=dict)

    @property
    def redacted(self) -> bool:
        return bool(self.found)


def redact(text: str | None) -> RedactionResult:
    if not text:
        return RedactionResult(text or "")
    found: dict[str, int] = {}

    def bump(kind: str) -> None:
        found[kind] = found.get(kind, 0) + 1

    def sub(pattern: re.Pattern, kind: str, value_group: int | None = None, check=None):
        nonlocal text

        def repl(match: re.Match) -> str:
            value = match.group(value_group) if value_group else match.group(0)
            if check and not check(value):
                return match.group(0)
            bump(kind)
            tag = f"[{kind} redacted]"
            return (match.group(1) + tag) if value_group else tag

        text = pattern.sub(repl, text)

    sub(_AADHAAR_KEYWORD, "Aadhaar number", 2)
    sub(_PASSPORT_KEYWORD, "passport number", 2)
    sub(_DL_KEYWORD, "driving licence number", 2, check=lambda v: sum(c.isdigit() for c in v) >= 8)
    sub(_PATIENT, "patient record number", 2, check=lambda v: any(c.isdigit() for c in v))
    sub(_CARD, "card number", check=lambda v: 13 <= len(re.sub(r"\D", "", v)) <= 19 and _luhn_ok(re.sub(r"\D", "", v)))
    sub(_VID, "Aadhaar VID")
    sub(_AADHAAR, "Aadhaar number")
    sub(_PAN, "PAN")
    sub(_DL, "driving licence number")
    sub(_SSN, "SSN")
    return RedactionResult(text, found)


def redact_messages(messages: list[dict]) -> tuple[list[dict], dict[str, int]]:
    total: dict[str, int] = {}
    out = []
    for message in messages:
        result = redact(message.get("content", ""))
        for k, v in result.found.items():
            total[k] = total.get(k, 0) + v
        out.append({**message, "content": result.text})
    return out, total


def redaction_notice(found: dict[str, int]) -> str | None:
    if not found:
        return None
    kinds = ", ".join(sorted(found))
    return (f"For your privacy we removed {kinds} from your text before processing. "
            "You never need to share ID or card numbers to get legal information.")
