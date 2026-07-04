#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
E2E_DB="$ROOT_DIR/runtime/e2e/fabric_assistant_e2e.db"

mkdir -p "$ROOT_DIR/runtime/e2e"
rm -f "$E2E_DB"

cd "$ROOT_DIR/backend"

export APP_ENV=e2e
export DATABASE_URL=sqlite:///runtime/e2e/fabric_assistant_e2e.db
export LLM_PROVIDER=fake
export LLM_MODEL=fake-model

.venv/bin/alembic upgrade head
.venv/bin/python -m app.scripts.seed_demo_data
