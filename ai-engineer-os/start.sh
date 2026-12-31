#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
if [ ! -d ".venv" ]; then
  echo "==> Creating virtual environment (.venv)..."
  python3 -m venv .venv
fi
source .venv/bin/activate
echo "==> Installing free open-source dependencies..."
pip install -q -r requirements.txt
echo "==> Starting AI Engineer OS at http://127.0.0.1:8080 (API docs: /docs)"
exec uvicorn api.server:app --host 127.0.0.1 --port 8080
