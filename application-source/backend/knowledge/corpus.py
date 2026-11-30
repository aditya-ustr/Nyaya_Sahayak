"""In-memory Indian-law corpus: statutes, procedural guidance, landmark cases
and the official old -> new criminal-law mapping tables."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from threading import RLock
from typing import Any, Iterable

from knowledge.acts import ACT_TO_MAPPING, ACTS, MAPPING_ACTS, PROCEDURE_ACT_ID, act_info

DATA_DIR = Path(__file__).resolve().parent / "data"


@dataclass
class Doc:
    """One retrievable unit: a section/article, a guidance note or a case."""

    id: str
    kind: str  # statute | procedure | case
    act_id: str
    act_short: str
    act_name: str
    section: str
    title: str
    text: str
    chapter: str | None = None
    status: str = "in_force"
    effective_date: str | None = None
    punishment_summary: str | None = None
    source_url: str | None = None
    tags: list[str] = field(default_factory=list)
    order: int = 0
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def label(self) -> str:
        if self.kind == "case":
            return f"{self.title} {self.extra.get('citation', '')}".strip()
        if self.kind == "procedure":
            return f"Guide: {self.title}"
        unit = "Article" if self.act_id == "constitution_1950" else "Section"
        return f"{unit} {self.section}, {self.act_short}"

    def summary(self, text_chars: int = 320) -> dict[str, Any]:
        text = self.text if len(self.text) <= text_chars else self.text[:text_chars].rsplit(" ", 1)[0] + " …"
        return {
            "id": self.id,
            "kind": self.kind,
            "act_id": self.act_id,
            "act_short": self.act_short,
            "act_name": self.act_name,
            "section": self.section,
            "title": self.title,
            "label": self.label,
            "status": self.status,
            "chapter": self.chapter,
            "snippet": text,
            "punishment_summary": self.punishment_summary,
            "source_url": self.source_url,
            **({"citation": self.extra.get("citation"), "year": self.extra.get("year"),
                "court": self.extra.get("court")} if self.kind == "case" else {}),
        }

    def full(self) -> dict[str, Any]:
        data = asdict(self)
        data["label"] = self.label
        return data


_SECTION_KEY = re.compile(r"(\d+)([A-Z]*)(?:-?(\d+))?", re.I)


def section_sort_key(section: str) -> tuple:
    match = _SECTION_KEY.match(section or "")
    if not match:
        return (10**6, section)
    return (int(match.group(1)), match.group(2).upper(), int(match.group(3) or 0))


def _norm_section(section: str) -> str:
    return re.sub(r"\s+", "", str(section)).upper()


class LawCorpus:
    """Loads the data files once and exposes lookup helpers."""

    _instance: "LawCorpus | None" = None
    _lock = RLock()

    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self.data_dir = data_dir
        self.docs: dict[str, Doc] = {}
        self.by_act: dict[str, list[Doc]] = defaultdict(list)
        self.mappings: list[dict[str, Any]] = []
        self._old_to_new: dict[tuple[str, str], list[dict]] = defaultdict(list)
        self._new_to_old: dict[tuple[str, str], list[dict]] = defaultdict(list)
        self._section_index: dict[tuple[str, str], str] = {}
        self._cases_by_provision: dict[str, list[str]] = defaultdict(list)
        self.readiness_rules: dict[str, Any] = {}
        self._load()

    @classmethod
    def get(cls) -> "LawCorpus":
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    # ------------------------------------------------------------------ load
    def _read_jsonl(self, path: Path) -> Iterable[dict]:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    yield json.loads(line)

    def _load(self) -> None:
        order = 0
        for path in sorted((self.data_dir / "statutes").glob("*.jsonl")):
            for row in self._read_jsonl(path):
                act = act_info(row["act_id"])
                if act is None:
                    continue
                section = str(row["section"]).strip()
                doc = Doc(
                    id=f"{act.act_id}:{section}",
                    kind="statute",
                    act_id=act.act_id,
                    act_short=act.short,
                    act_name=act.name,
                    section=section,
                    title=(row.get("title") or "").strip() or f"{act.unit} {section}",
                    text=(row.get("text") or "").strip(),
                    chapter=row.get("chapter"),
                    status=act.status,
                    effective_date=row.get("effective_date"),
                    punishment_summary=row.get("punishment_summary"),
                    source_url=row.get("source_url"),
                    tags=list(row.get("tags") or []),
                )
                if doc.id in self.docs:
                    continue
                self.docs[doc.id] = doc
                self.by_act[act.act_id].append(doc)
                self._section_index[(act.act_id, _norm_section(section))] = doc.id
        for act_id, docs in self.by_act.items():
            docs.sort(key=lambda d: section_sort_key(d.section))
            for doc in docs:
                order += 1
                doc.order = order

        procedures = self.data_dir / "procedures_kb.jsonl"
        if procedures.exists():
            for row in self._read_jsonl(procedures):
                doc = Doc(
                    id=f"{PROCEDURE_ACT_ID}:{row['section']}",
                    kind="procedure",
                    act_id=PROCEDURE_ACT_ID,
                    act_short="Guide",
                    act_name="Procedural guidance",
                    section=row["section"],
                    title=row.get("title") or row["section"],
                    text=row.get("text") or "",
                    chapter=row.get("chapter"),
                    source_url=row.get("source_url"),
                    tags=list(row.get("tags") or []),
                )
                self.docs[doc.id] = doc
                self.by_act[PROCEDURE_ACT_ID].append(doc)

        cases_file = self.data_dir / "landmark_cases.json"
        if cases_file.exists():
            for case in json.loads(cases_file.read_text(encoding="utf-8"))["cases"]:
                text = f"{case['summary']} Holding: {case['holding']}"
                doc = Doc(
                    id=f"case:{case['id']}",
                    kind="case",
                    act_id="cases",
                    act_short="Case law",
                    act_name="Landmark judgments",
                    section=case["id"],
                    title=case["name"],
                    text=text,
                    status=case.get("status", "good_law"),
                    tags=list(case.get("tags") or []) + list(case.get("area") or []),
                    extra={k: case.get(k) for k in ("citation", "year", "court", "area", "summary", "holding", "provisions", "relations")},
                )
                self.docs[doc.id] = doc
                self.by_act["cases"].append(doc)
                for provision in case.get("provisions", []):
                    self._cases_by_provision[provision].append(doc.id)

        mapping_file = self.data_dir / "law_mappings.jsonl"
        if mapping_file.exists():
            for row in self._read_jsonl(mapping_file):
                old_id = MAPPING_ACTS.get(row["old_act"])
                new_id = MAPPING_ACTS.get(row["new_act"])
                if not old_id or not new_id:
                    continue
                entry = {
                    "old_act": row["old_act"],
                    "old_section": str(row["old_section"]),
                    "old_id": f"{old_id}:{row['old_section']}",
                    "new_act": row["new_act"],
                    "new_section": row.get("new_section"),
                    "new_id": f"{new_id}:{row['new_section']}" if row.get("new_section") else None,
                    "note": row.get("note"),
                    "corrected": bool(row.get("corrected")),
                }
                self.mappings.append(entry)
                self._old_to_new[(old_id, _norm_section(row["old_section"]))].append(entry)
                if entry["new_section"]:
                    self._new_to_old[(new_id, _norm_section(entry["new_section"]))].append(entry)

        rules_file = self.data_dir / "readiness_rules.json"
        if rules_file.exists():
            self.readiness_rules = json.loads(rules_file.read_text(encoding="utf-8"))

    # --------------------------------------------------------------- lookups
    def doc(self, doc_id: str) -> Doc | None:
        return self.docs.get(doc_id)

    def find_section(self, act_id: str, section: str) -> Doc | None:
        doc_id = self._section_index.get((act_id, _norm_section(section)))
        if doc_id:
            return self.docs[doc_id]
        # "302(1)" or "13-B" style references -> fall back to the base section.
        base = re.match(r"(\d+[A-Z]*)", _norm_section(section).replace("-", ""))
        if base and base.group(1) != _norm_section(section):
            doc_id = self._section_index.get((act_id, base.group(1)))
            return self.docs.get(doc_id) if doc_id else None
        return None

    def statutes(self) -> list[Doc]:
        return [d for d in self.docs.values() if d.kind == "statute"]

    def acts_overview(self) -> list[dict[str, Any]]:
        out = []
        for act_id, info in ACTS.items():
            docs = self.by_act.get(act_id, [])
            if not docs:
                continue
            chapters = len({d.chapter for d in docs if d.chapter})
            out.append({
                "act_id": act_id,
                "short": info.short,
                "name": info.name,
                "category": info.category,
                "unit": info.unit,
                "status": info.status,
                "replaced_by": info.replaced_by,
                "description": info.description,
                "sections": len(docs),
                "chapters": chapters,
                "source_url": next((d.source_url for d in docs if d.source_url), None),
            })
        return out

    def act_detail(self, act_id: str) -> dict[str, Any] | None:
        info = ACTS.get(act_id)
        docs = self.by_act.get(act_id)
        if not info or not docs:
            return None
        chapters: list[dict[str, Any]] = []
        current: dict[str, Any] | None = None
        for doc in docs:
            name = doc.chapter or "Sections"
            if current is None or current["name"] != name:
                current = {"name": name, "sections": []}
                chapters.append(current)
            current["sections"].append({"id": doc.id, "section": doc.section, "title": doc.title})
        overview = next(a for a in self.acts_overview() if a["act_id"] == act_id)
        return {**overview, "chapter_list": chapters}

    def neighbours(self, doc: Doc) -> tuple[str | None, str | None]:
        docs = self.by_act.get(doc.act_id, [])
        try:
            index = docs.index(doc)
        except ValueError:
            return None, None
        prev_id = docs[index - 1].id if index > 0 else None
        next_id = docs[index + 1].id if index + 1 < len(docs) else None
        return prev_id, next_id

    # -------------------------------------------------------------- mappings
    def old_to_new(self, act_id: str, section: str) -> list[dict]:
        rows = self._old_to_new.get((act_id, _norm_section(section)))
        if rows is None:
            base = re.match(r"(\d+[A-Z]*)", _norm_section(section))
            rows = self._old_to_new.get((act_id, base.group(1))) if base else None
        return list(rows or [])

    def new_to_old(self, act_id: str, section: str) -> list[dict]:
        rows = self._new_to_old.get((act_id, _norm_section(section)))
        if rows is None:
            base = re.match(r"(\d+[A-Z]*)", _norm_section(section))
            rows = self._new_to_old.get((act_id, base.group(1))) if base else None
        return list(rows or [])

    def equivalents(self, doc: Doc) -> dict[str, list[dict]]:
        """Old provisions a new section replaced, or new provisions an old one maps to."""
        if doc.act_id in ("ipc_1860", "crpc_1973", "iea_1872"):
            return {"replaced_by": self._enrich(self.old_to_new(doc.act_id, doc.section), "new_id"), "replaces": []}
        if doc.act_id in ("bns_2023", "bnss_2023", "bsa_2023"):
            return {"replaces": self._enrich(self.new_to_old(doc.act_id, doc.section), "old_id"), "replaced_by": []}
        return {"replaces": [], "replaced_by": []}

    def _enrich(self, rows: list[dict], key: str) -> list[dict]:
        out = []
        seen = set()
        for row in rows:
            target = row.get(key)
            if target in seen:
                continue
            seen.add(target)
            target_doc = self.docs.get(target) if target else None
            out.append({**row, "target": target_doc.summary(240) if target_doc else None})
        return out

    def convert(self, act_code: str, section: str) -> dict[str, Any]:
        """Convert between old and new criminal codes in either direction."""
        act_id = MAPPING_ACTS.get(act_code) or act_code
        code = ACT_TO_MAPPING.get(act_id, act_code)
        source = self.find_section(act_id, section)
        if code in ("IPC", "CrPC", "IEA"):
            rows = self.old_to_new(act_id, section)
            direction = "old_to_new"
            key = "new_id"
        else:
            rows = self.new_to_old(act_id, section)
            direction = "new_to_old"
            key = "old_id"
        results = []
        for row in rows:
            target = self.docs.get(row[key]) if row.get(key) else None
            results.append({
                "old": f"{row['old_act']} {row['old_section']}",
                "new": f"{row['new_act']} {row['new_section']}" if row.get("new_section") else None,
                "note": row.get("note"),
                "corrected": row.get("corrected", False),
                "target": target.full() if target else None,
            })
        return {
            "direction": direction,
            "query": f"{code} {section}",
            "source": source.full() if source else None,
            "results": results,
        }

    # ----------------------------------------------------------------- cases
    def cases_for(self, doc_id: str) -> list[dict]:
        return [self.docs[c].summary(200) for c in self._cases_by_provision.get(doc_id, [])]

    def case_detail(self, case_id: str) -> dict[str, Any] | None:
        doc = self.docs.get(case_id if case_id.startswith("case:") else f"case:{case_id}")
        if not doc:
            return None
        data = doc.full()
        relations = []
        for rel in doc.extra.get("relations") or []:
            target = self.docs.get(f"case:{rel['case']}") if rel.get("case") else None
            relations.append({**rel, "target": target.summary(160) if target else None})
        # Reverse edges: cases elsewhere that point at this one.
        reverse = {"overrules": "overruled_by", "overruled_by": "overrules", "follows": "followed_by"}
        for other in self.by_act.get("cases", []):
            for rel in other.extra.get("relations") or []:
                if rel.get("case") == doc.section and rel["type"] in reverse:
                    inverse = reverse[rel["type"]]
                    if not any(r.get("case") == other.section and r["type"] == inverse for r in relations):
                        relations.append({"type": inverse, "case": other.section, "target": other.summary(160)})
        data["relations"] = relations
        data["provisions"] = [
            self.docs[p].summary(160) if p in self.docs else {"id": p, "label": p, "missing": True}
            for p in doc.extra.get("provisions") or []
        ]
        return data

    def stats(self) -> dict[str, int]:
        kinds: dict[str, int] = defaultdict(int)
        for doc in self.docs.values():
            kinds[doc.kind] += 1
        return {
            "acts": len([a for a in ACTS if self.by_act.get(a)]),
            "sections": kinds["statute"],
            "procedures": kinds["procedure"],
            "cases": kinds["case"],
            "mappings": len(self.mappings),
        }
