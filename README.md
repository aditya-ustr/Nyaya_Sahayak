# Nyay Sahayak

Chatbot for questions about Indian law. It currently answers from the LLM's own
knowledge (no retrieval data yet) and gives general legal information, not legal advice.

Request flow: `POST /flows/chat` (`backend/app.py`) -> `FlowController.run_legal_chat`
-> `LegalChatGraphFlow` -> `AgentOrchestrator` + `LegalChatAgent`
(prompt in `backend/agentic/agent_persona_langchain.py`) -> `gpt-6-luna`.

```
application-source/
  backend/    FastAPI + LangGraph API
  frontend/   React + Vite chat UI
```

## Prerequisites

- Python 3.12+
- Node.js 18+ and npm
- An OpenAI API key

## Configuration

Environment variables (backend):

| Variable | Required | Purpose |
| --- | --- | --- |
| `OPENAI_API_KEY` | yes | API key for the model |
| `LLM_GATEWAY_BASE_URL` / `OPENAI_BASE_URL` | no | Custom gateway / base URL |
| `LLM_API_VERSION` | no | API version (default `v1`) |
| `LOG_LEVEL` | no | Logging level (default `INFO`) |

For local runs on Linux/Git Bash you can keep the key in `.env/env.sh` (git-ignored):

```bash
mkdir -p .env
echo 'export OPENAI_API_KEY="your-key"' > .env/env.sh
```

## Run on Linux / macOS / Git Bash

Quick start, from the repository root (two terminals):

```bash
./application-source/start_backend.sh     # creates .venv, installs deps, loads .env/env.sh, serves :8000
./application-source/start_frontend.sh    # installs node_modules if missing, serves :5173
```

Set `PORT=9000` to change the backend port (the Vite proxy targets 8000). Or run the steps manually.
Backend (terminal 1):

```bash
cd application-source/backend
python -m venv .venv
source .venv/bin/activate            # Git Bash on Windows: source .venv/Scripts/activate
pip install -r requirements.txt
source ../../.env/env.sh             # or: export OPENAI_API_KEY="your-key"
uvicorn app:app --reload --port 8000
```

Frontend (terminal 2):

```bash
cd application-source/frontend
npm install
npm run dev                          # http://localhost:5173, proxies /api -> localhost:8000
```

## Run on Windows (PowerShell)

Backend:

```powershell
cd application-source\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:OPENAI_API_KEY = "your-key"
uvicorn app:app --reload --port 8000
```

Frontend:

```powershell
cd application-source\frontend
npm install
npm run dev
```

## Tests

```bash
cd application-source/backend
python -m unittest orchestration.tests.test_flow_service orchestration.tests.test_api_controller orchestration.tests.test_func_model_langchain
```
