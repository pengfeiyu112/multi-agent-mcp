#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
QUESTION=${1:-"请解析并总结 test_documents/sample_text.txt"}
python3 -m agent_app.multi_agent_system "$QUESTION" --print-trace
