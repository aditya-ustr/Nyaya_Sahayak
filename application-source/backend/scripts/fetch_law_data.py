"""Download and normalise the Indian-law corpus used by Nyay Sahayak.

Sources (all statutory text is Government of India material, public domain in
India under Section 52(1)(q) of the Copyright Act, 1957):

* NyayaLabs98/nyaya-statute-db (Hugging Face) - BNS, BNSS, BSA, the
  Constitution, 24 other central acts, the official IPC/CrPC/IEA -> BNS/BNSS/BSA
  mapping tables and a procedural-guidance knowledge base. Collected from
  India Code (indiacode.gov.in) and legislative.gov.in.
* civictech-India/Indian-Law-Penal-Code-Json (GitHub) - the repealed IPC,
  CrPC and Indian Evidence Act (kept so old citations can be shown next to
  their new equivalents), the Code of Civil Procedure and the Indian Divorce Act.

Run from application-source/backend:

    python -m scripts.fetch_law_data

The normalised files are written to knowledge/data/ and are committed to the
repository, so this script only needs to be re-run to refresh the corpus.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "knowledge" / "data"
STATUTE_DIR = DATA_DIR / "statutes"

HF_BASE = "https://huggingface.co/datasets/NyayaLabs98/nyaya-statute-db/resolve/main"
HF_API = "https://huggingface.co/api/datasets/NyayaLabs98/nyaya-statute-db"
CIVIC_BASE = "https://raw.githubusercontent.com/civictech-India/Indian-Law-Penal-Code-Json/main"

# civictech file -> (act_id, act_name, effective_date, status)
CIVIC_ACTS = {
    "ipc.json": ("ipc_1860", "Indian Penal Code, 1860", "1862-01-01", "repealed"),
    "crpc.json": ("crpc_1973", "Code of Criminal Procedure, 1973", "1974-04-01", "repealed"),
    "iea.json": ("iea_1872", "Indian Evidence Act, 1872", "1872-09-01", "repealed"),
    "cpc.json": ("cpc_1908", "Code of Civil Procedure, 1908", "1909-01-01", "in_force"),
    "ida.json": ("ida_1869", "Indian Divorce Act, 1869", "1869-04-01", "in_force"),
}

# A few chapter headings in the source were damaged by PDF extraction.
CHAPTER_FIXES = {
    "CHAPTER IV — C Di R C": "CHAPTER IV — Consumer Disputes Redressal Commission",
    "CHAPTER III — Cenral Consumer Protection Authority": "CHAPTER III — Central Consumer Protection Authority",
    "CHAPTER VI — Rca": "CHAPTER VI — Regulation of Certifying Authorities",
    "CHAPTER IV — Procedure For Obtainingorders Of Reliefs": "CHAPTER IV — Procedure For Obtaining Orders Of Reliefs",
    "CHAPTER VII — Os": "CHAPTER VII — Of Offences Against The State",
    "CHAPTER XXXI — A": "CHAPTER XXXI — Appeals",
    "CHAPTER XXXVI — Dp": "CHAPTER XXXVI — Disposal Of Property",
    "CHAPTER VII — O": "CHAPTER VII — Of The Burden Of Proof",
    "CHAPTER II — C": "CHAPTER II — Constitution Of Internal Complaints Committee",
    "CHAPTER V — Pi C,": "CHAPTER V — Powers And Functions Of The Information Commissions",
    "CHAPTER III — R": "CHAPTER III — Registration Of Marriages Celebrated In Other Forms",
    "CHAPTER III — P": "CHAPTER III — Payment Of Wages",
    "CHAPTER VII — Inspectory-Cum-Facilitator": "CHAPTER VII — Inspector-Cum-Facilitator",
    "CHAPTER IX — O F   N O T I Ng   A N D   P R O T E S T": "CHAPTER IX — Of Noting And Protest",
    "CHAPTER X — Of R E A S O N A B L E   T I M E": "CHAPTER X — Of Reasonable Time",
    "CHAPTER XII — O F   C O M P E N S A T I O N": "CHAPTER XII — Of Compensation",
    "CHAPTER XIII — S P E C I A L   R U L E S  O F  E V I D E N C E": "CHAPTER XIII — Special Rules Of Evidence",
    "CHAPTER XIV — O F   Crossed C H E Q U E S": "CHAPTER XIV — Of Crossed Cheques",
    "CHAPTER XV — O F   B I L L S   I N   S E T S": "CHAPTER XV — Of Bills In Sets",
    "CHAPTER XVI — O F   I N T E R N A T I O N A L   La W": "CHAPTER XVI — Of International Law",
    "PART VI — The States ***": "PART VI — The States",
    "CHAPTER II — Of Notes, Billsand Cheques": "CHAPTER II — Of Notes, Bills And Cheques",
}


# Corrections to the upstream old->new mapping table. A number of rows in the
# source are shifted by one (the old section was paired with the neighbouring
# new section); they were found by comparing section headings and checked
# against the BNSS/BNS text. ``None`` means the old provision has no
# equivalent in the new code.
MAPPING_CORRECTIONS: dict[tuple[str, str], tuple[list[str], str | None]] = {
    ("IPC", "124A"): (["152"], "Sedition is not retained as such; BNS 152 penalises acts endangering the sovereignty, unity and integrity of India."),
    ("IPC", "377"): ([], "No equivalent in BNS. Consensual acts were decriminalised in Navtej Singh Johar (2018); BNS does not reproduce Section 377."),
    ("IPC", "497"): ([], "No equivalent in BNS. Adultery was struck down in Joseph Shine v. Union of India (2018)."),
    ("IPC", "228A"): (["72"], None),
    ("CrPC", "24"): (["18"], None),
    ("CrPC", "42"): (["39"], None),
    ("CrPC", "51"): (["49"], None),
    ("CrPC", "95"): (["98"], None),
    ("CrPC", "105L"): (["124"], None),
    ("CrPC", "112"): (["131"], None),
    ("CrPC", "129"): (["148"], None),
    ("CrPC", "141"): (["160"], None),
    ("CrPC", "146"): (["165"], None),
    ("CrPC", "147"): (["166"], None),
    ("CrPC", "156"): (["175"], None),
    ("CrPC", "171"): (["191"], None),
    ("CrPC", "179"): (["199"], None),
    ("CrPC", "204"): (["227"], None),
    ("CrPC", "207"): (["230"], None),
    ("CrPC", "254"): (["277"], None),
    ("CrPC", "265A"): (["289"], None),
    ("CrPC", "265L"): (["300"], None),
    ("CrPC", "298"): (["334"], None),
    ("CrPC", "299"): (["335"], None),
    ("CrPC", "326"): (["365"], None),
    ("CrPC", "375"): (["416"], None),
    ("CrPC", "383"): (["424"], None),
    ("CrPC", "430"): (["470"], None),
    ("CrPC", "431"): (["471"], None),
    ("CrPC", "439"): (["483"], None),
    ("CrPC", "440"): (["484"], None),
}
OLD_CHAPTER_FIXES = {
    "Attempts Of Commit Offences": "Attempts To Commit Offences",
    "Contempt'S Of The Lawful Authority Of Public Servants": "Contempts Of The Lawful Authority Of Public Servants",
    "Offences Against Property Of Theft": "Offences Against Property: Theft",
}
NEW_ACT = {"IPC": "BNS", "CrPC": "BNSS", "IEA": "BSA"}


def correct_mappings(rows: list[dict]) -> list[dict]:
    out: list[dict] = []
    applied: set[tuple[str, str]] = set()
    for row in rows:
        key = (row["old_act"], row["old_section"])
        if key not in MAPPING_CORRECTIONS:
            out.append(row)
            continue
        if key in applied:
            continue
        applied.add(key)
        sections, note = MAPPING_CORRECTIONS[key]
        if not sections:
            out.append({**row, "new_section": None, "note": note, "corrected": True})
        for section in sections:
            out.append({**row, "new_section": section, "note": note, "corrected": True})
    return out


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "nyay-sahayak-data-fetch"})
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except OSError as error:  # URLError, SSL and socket errors
            last_error = error
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Could not download {url}: {last_error}")


def _clean(text: object) -> str:
    if text is None:
        return ""
    return " ".join(str(text).replace("\xa0", " ").split())


def fetch_nyaya() -> None:
    listing = json.loads(_get(HF_API))
    files = [s["rfilename"] for s in listing["siblings"] if s["rfilename"].endswith(".jsonl")]
    for name in files:
        rows = [json.loads(line) for line in _get(f"{HF_BASE}/{name}").decode("utf-8").splitlines() if line.strip()]
        if name == "law_mappings.jsonl":
            rows = correct_mappings(rows)
        target = DATA_DIR / name if name in ("law_mappings.jsonl", "procedures_kb.jsonl") else STATUTE_DIR / name
        with target.open("w", encoding="utf-8") as handle:
            for row in rows:
                if row.get("chapter"):
                    row["chapter"] = CHAPTER_FIXES.get(row["chapter"], row["chapter"])
                    row["chapter"] = " ".join(row["chapter"].split())
                if name == "ni_act_1881.jsonl" and re.match(r"1(3[89]|4\d)", str(row.get("section", ""))):
                    # Sections 138-148 sit in Chapter XVII, not XVI, in the Act.
                    row["chapter"] = "CHAPTER XVII — Of Penalties In Case Of Dishonour Of Certain Cheques For Insufficiency Of Funds In The Accounts"
                if name not in ("law_mappings.jsonl",):
                    row.setdefault("status", "in_force")
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"  {name}: {len(rows)} rows")


def fetch_civictech() -> None:
    for name, (act_id, act_name, effective, status) in CIVIC_ACTS.items():
        rows = json.loads(_get(f"{CIVIC_BASE}/{name}"))
        out = []
        for row in rows:
            section = row.get("Section", row.get("section"))
            title = row.get("section_title", row.get("title"))
            text = row.get("section_desc", row.get("description"))
            if section is None or not _clean(text):
                continue
            chapter = row.get("chapter_title") or (f"Chapter {row['chapter']}" if row.get("chapter") else None)
            if isinstance(chapter, str):
                # The IPC source dropped the word "of" from chapter titles,
                # leaving a double space ("Criminal Breach  Trust").
                chapter = chapter.replace("'S ", "s ").replace("  ", " of ")
                chapter = " ".join(chapter.split())
            out.append(
                {
                    "act_id": act_id,
                    "act_name": act_name,
                    "section": str(section).strip().rstrip("."),
                    "title": _clean(title).rstrip("."),
                    "text": _clean(text),
                    "chapter": OLD_CHAPTER_FIXES.get(chapter.title(), chapter.title()) if isinstance(chapter, str) else chapter,
                    "subsection": None,
                    "effective_date": effective,
                    "replaces": None,
                    "punishment_summary": None,
                    "tags": [],
                    "status": status,
                    "source_url": f"https://github.com/civictech-India/Indian-Law-Penal-Code-Json/blob/main/{name}",
                }
            )
        # De-duplicate repeated section numbers (keep first).
        seen: set[str] = set()
        unique = [r for r in out if not (r["section"] in seen or seen.add(r["section"]))]
        with (STATUTE_DIR / f"{act_id}.jsonl").open("w", encoding="utf-8") as handle:
            for row in unique:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"  {name} -> {act_id}.jsonl: {len(unique)} rows")


def main() -> int:
    STATUTE_DIR.mkdir(parents=True, exist_ok=True)
    print("Fetching nyaya-statute-db (Hugging Face)...")
    fetch_nyaya()
    print("Fetching civictech-India bare acts (GitHub)...")
    fetch_civictech()
    print(f"Done. Data written to {DATA_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
