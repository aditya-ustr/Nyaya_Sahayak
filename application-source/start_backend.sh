#!/usr/bin/env bash
# Start the Nyay Sahayak backend (FastAPI) on http://localhost:${PORT:-8000}.
# Works on Linux, macOS and Git Bash. Run from anywhere.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/application-source/backend"
ENV_FILE="$ROOT_DIR/.env/env.sh"
PORT="${PORT:-8000}"

cd "$BACKEND_DIR"

# Create the virtual environment on first run.
if [ ! -d .venv ]; then
  PY="$(command -v python3 || command -v python)"
  "$PY" -m venv .venv
fi

# Activate it (Scripts/ on Git Bash, bin/ on Linux/macOS).
if [ -f .venv/Scripts/activate ]; then
  # shellcheck disable=SC1091
  source .venv/Scripts/activate
else
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

pip install -q -r requirements.txt

# Load OPENAI_API_KEY etc. from .env/env.sh if present.
if [ -f "$ENV_FILE" ]; then
  # shellcheck disable=SC1090
  source "$ENV_FILE"
fi
if [ -z "${OPENAI_API_KEY:-}" ]; then
  echo "Warning: OPENAI_API_KEY is not set (create $ENV_FILE or export it)." >&2
  echo "         Library, search, converter and readiness still work; AI answers will not." >&2
elif [ ! -f knowledge/index/meta.json ]; then
  # One-time (~1-2 min): embed the corpus for semantic search. BM25 works without it.
  echo "Building the semantic-search index (one time)..."
  python -m scripts.build_vector_index || echo "Index build failed; continuing with keyword search." >&2
fi

exec python -m uvicorn app:app --reload --port "$PORT"
