#!/usr/bin/env bash
# Start the Nyay Sahayak frontend (Vite) on http://localhost:5173.
# Works on Linux, macOS and Git Bash. Run from anywhere.
set -euo pipefail

FRONTEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/frontend"
cd "$FRONTEND_DIR"

if [ ! -d node_modules ]; then
  npm install
fi

exec npm run dev
