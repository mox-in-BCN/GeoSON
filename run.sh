#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/uvicorn || ! -d node_modules ]]; then
  echo 'Install dependencies first; see README.md.' >&2
  exit 1
fi
if [[ -z "${ROUTING_URL:-}" && ( "${GEOSON_ENABLE_MOCK:-}" != 1 || -n "${GEOSON_OSM_FILES:-}" ) ]]; then
  if ! .venv/bin/python -c "import osmium, shapely" 2>/dev/null; then
    .venv/bin/python -m pip install -r requirements.lock
  fi
fi
npm run build
exec .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port "${PORT:-8001}"
