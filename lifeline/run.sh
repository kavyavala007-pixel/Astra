#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

.venv/bin/pip install -q -r requirements.txt
echo "Starting LIFELINE: Crisis Command at http://127.0.0.1:8000"
exec .venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
