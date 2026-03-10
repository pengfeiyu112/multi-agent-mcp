#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 mcp_server.py
