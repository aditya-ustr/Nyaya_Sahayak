# Nyay Sahayak (न्याय सहायक)

AI-assisted access to Indian law for **citizens, advocates, judges, law students and
court administrators**. Every AI answer is grounded in the official text of 33 Acts
and the Constitution (including the BNS, BNSS and BSA in force since 1 July 2024)
plus a curated set of landmark judgments, and links each claim to its source section.

General legal information, not legal advice.

## Video overview

[![Nyay Sahayak: Indian law, explained and cited (89 s video)](brag-output/brag.jpg)](brag-output/README.md)

An 89-second narrated tour: the new criminal laws, a cited answer to a real question, how
answers stay grounded, the IPC → BNS converter, and the tools for courts. The video source
(scenes, narration script, build script) lives in [`brag-output/`](brag-output/README.md); the
rendered MP4 is not stored in git, so render it locally with the steps there.

## Modules

| UI section | What it does | Requirement |
| --- | --- | --- |
| **Ask Nyay Sahayak** | Streaming chat with clickable `[n]` citations, saved conversations, voice input and read-aloud, answers in any Indian language | FR-1 |
| **Analyse my issue** | Describe a problem → case type, applicable laws, constitutional provisions, rights, step-by-step filing plan, documents, forum, time limits, helplines | FR-1 |
| **Law library** | Browse/search 5,250+ sections and articles, 70 how-to guides; old↔new equivalents and judgments on each section | FR-3 |
| **IPC → BNS converter** | IPC/CrPC/IEA ↔ BNS/BNSS/BSA for one section, every citation in a pasted FIR, or the full table | FR-3 |
| **Research engine** | Statutes + precedents with the precedent graph (overruled / followed); research memo with supporting **and contradicting** authority; optional live Indian Kanoon search | FR-3 |
| **Drafting** | Legal notice, cheque-bounce notice, police / SP complaint, consumer complaint, RTI, bail, anticipatory bail, maintenance, affidavit, POSH complaint | FR-4 |
| **Hearing prep** | Case theory, arguments with authorities, counter-arguments, bench questions, evidence checklist, oral-submission outline | FR-4 |
| **Judge assistant** | Upload the case file → summary, issues, timeline, evidence map, contradictions, law, reasoning path, advisory outcome with confidence | FR-5, FR-6 |
| **Courtroom simulation** | LangGraph multi-agent hearing: Advocate A and B (isolated private briefs) and a Judge, then an independent evaluator | FR-7 |
| **Case readiness** | Checklist rules engine for 12 case types: readiness score, missing-document alerts, limitation checks, explainable adjournment risk, AI scrutiny of uploaded filings (PDF/DOCX/OCR) | FR-2 |
| **Court dashboard** | Case registry, backlog by stage/age/type, 30-day adjournment forecast, commonest filing gaps | FR-8 |

Role selection (citizen / advocate / judge / student / admin) tailors navigation and
tone; it is not authentication.

## Data sources

| Source | Used for |
| --- | --- |
| [India Code](https://www.indiacode.gov.in/) via [NyayaLabs98/nyaya-statute-db](https://huggingface.co/datasets/NyayaLabs98/nyaya-statute-db) | BNS, BNSS, BSA, Constitution and 24 other central Acts; official IPC/CrPC/IEA → new-code mapping tables (1,256 rows); 70 procedural guides |
| [civictech-India/Indian-Law-Penal-Code-Json](https://github.com/civictech-India/Indian-Law-Penal-Code-Json) | Repealed IPC, CrPC and Evidence Act (to show old citations next to new ones), CPC, Indian Divorce Act |
| `knowledge/data/landmark_cases.json` (curated) | 71 Supreme Court / Privy Council judgments with holdings, provisions and overruled / followed relations |
| `knowledge/data/readiness_rules.json` (curated) | Filing checklists, limitation rules and procedural checks for 12 case types |
| [Indian Kanoon API](https://api.indiankanoon.org/) (optional, paid) | Live judgment search when `INDIAN_KANOON_API_TOKEN` is set |

Statutory text is Government of India material, in the public domain in India
(Copyright Act 1957, s.52(1)(q)). `scripts/fetch_law_data.py` re-downloads and
normalises the corpus; it also fixes 31 misaligned rows in the upstream mapping
table (e.g. IPC 124A → BNS 152, CrPC 439 → BNSS 483, IPC 377 / 497 → no
equivalent) and damaged chapter headings. The data is committed, so the fetch is
only needed to refresh it.

## How it works

```
React (Vite) ──/api──▶ FastAPI ─┬─ PII redaction (Aadhaar, PAN, passport, DL, card, SSN, patient IDs)
                                ├─ deterministic extraction (citations, dates, amounts, FIR/case nos.)
                                ├─ hybrid retrieval: exact citation + old/new mapping, BM25, embeddings (RRF)
                                ├─ LangGraph flows → AgentOrchestrator → persona prompts → gpt-6-luna
                                │    structured outputs (Pydantic) cite sources by id; unknown ids are dropped
                                ├─ readiness rules engine + explainable risk model
                                └─ SQLite: case registry + audit log (application-source/outputs/)
```

Request flow for chat: `POST /flows/chat/stream` (`backend/app.py`) →
`FlowController.stream_legal_chat` → `LegalChatGraphFlow` (retrieve → answer) →
`AgentOrchestrator` + `LegalChatAgent` (`backend/agentic/agent_persona_langchain.py`).
API docs: http://localhost:8000/docs.

```
application-source/
  backend/
    api/            HTTP routes and request schemas
    agentic/        model client, orchestrator, persona prompts, output schemas
    knowledge/      corpus loader, BM25, vector index, citations, retriever, data/
    orchestration/  controller, services (chat, analysis, judge, simulation, readiness, court),
                    security/privacy, storage (SQLite), connectors (Indian Kanoon), tests
    scripts/        fetch_law_data.py, build_vector_index.py
  frontend/         React + Vite UI (src/pages, src/components)
```

## Prerequisites

- Python 3.12+, Node.js 18+ and npm
- An OpenAI API key (AI features). Without it, the library, search, converter,
  readiness checks and dashboard still work.

## Configuration

| Variable | Required | Purpose |
| --- | --- | --- |
| `OPENAI_API_KEY` | for AI features | API key for the chat and embedding models |
| `LLM_MODEL` | no | Chat model (default `gpt-6-luna`) |
| `EMBEDDING_MODEL` | no | Embedding model (default `text-embedding-3-small`) |
| `LLM_REASONING_EFFORT` | no | `none`, `low` (default), `medium`, `high`, or `default` |
| `LLM_TIMEOUT_SECONDS` | no | Model request timeout (default 180) |
| `LLM_GATEWAY_BASE_URL` / `OPENAI_BASE_URL` | no | Custom gateway / base URL (Azure endpoints supported) |
| `INDIAN_KANOON_API_TOKEN` | no | Enables live judgment search |
| `NYAY_DB_PATH` | no | SQLite path (default `application-source/outputs/nyay_sahayak.db`) |
| `LOG_LEVEL` | no | Logging level (default `INFO`) |

For local runs on Linux/Git Bash keep the key in `.env/env.sh` (git-ignored):

```bash
mkdir -p .env
echo 'export OPENAI_API_KEY="your-key"' > .env/env.sh
```

## Run (Linux / macOS / Git Bash)

From the repository root, in two terminals:

```bash
./application-source/start_backend.sh     # venv, deps, .env/env.sh, one-time index build, serves :8000
./application-source/start_frontend.sh    # npm install if needed, serves http://localhost:5173
```

## Run (Windows PowerShell)

Backend:

```powershell
cd application-source\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:OPENAI_API_KEY = "your-key"
python -m scripts.build_vector_index      # one time, ~1-2 minutes; optional (keyword search works without it)
uvicorn app:app --reload --port 8000
```

Frontend:

```powershell
cd application-source\frontend
npm install
npm run dev
```

Single-process deployment: run `npm run build` in `frontend/`; the backend then
serves the built UI at http://localhost:8000 (API under `/api`).

## Tests

```bash
cd application-source/backend
python -m unittest orchestration.tests.test_flow_service orchestration.tests.test_api_controller \
  orchestration.tests.test_func_model_langchain orchestration.tests.test_knowledge orchestration.tests.test_services
```

Covers the corpus and mapping corrections, citation/entity extraction, PII
redaction, retrieval quality, readiness scoring, the case registry, the HTTP API,
SSE streaming, and grounding (references to unknown sources are dropped) with the
model mocked.

## Limitations

- Coverage is 33 Acts plus the Constitution, not all Indian law; state laws (e.g.
  rent control) are absent. Statutes change: verify against India Code.
- Judgment summaries are editorial. Without an Indian Kanoon token, case law is
  limited to the curated landmark set.
- The adjournment-risk model is a transparent heuristic, not trained on court data.
- Sample cases on the dashboard are synthetic and labelled as such.
