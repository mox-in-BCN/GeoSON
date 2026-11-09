#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/uvicorn || ! -d node_modules ]]; then
  echo 'Install dependencies first; see README.md.' >&2
  exit 1
fi
npm run build
exec .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port "${PORT:-8001}"
