#!/usr/bin/env bash
set -euo pipefail

PORT=${PORT:-8010}
PATH_PREFIX=${PATH_PREFIX:-/mcp/}
URL="http://127.0.0.1:${PORT}${PATH_PREFIX}"

VENV_PY="./.venv/bin/python"
FASTMCP="./.venv/bin/fastmcp"

if [[ ! -x "$FASTMCP" ]]; then
  echo "[ERR] fastmcp not found at $FASTMCP. Did you create venv + install requirements?"
  exit 1
fi

echo "[1/4] Start server on ${URL} (VECTOR_DB=${VECTOR_DB:-enhanced})"
VECTOR_DB=${VECTOR_DB:-enhanced} $FASTMCP run mcp_server.py -t http -p "$PORT" --path "$PATH_PREFIX" --log-level INFO --no-banner &
SERVER_PID=$!

cleanup() {
  echo "[cleanup] stop server pid=$SERVER_PID"
  kill "$SERVER_PID" >/dev/null 2>&1 || true
}
trap cleanup EXIT

# wait for server ready (best-effort)
sleep 2

echo "[2/4] List tools"
$FASTMCP list "$URL" -t http >/dev/null

echo "[3/4] Parse sample document"
$FASTMCP call "$URL" parse_document --input-json '{"file_path":"test_documents/sample_text.txt"}' -t http --json >/dev/null

echo "[4/4] Ask question"
$FASTMCP call "$URL" ask_document --input-json '{"question":"这个文档主要讲什么？","file_path":"test_documents/sample_text.txt"}' -t http --json >/dev/null

echo "OK: smoke test passed"
