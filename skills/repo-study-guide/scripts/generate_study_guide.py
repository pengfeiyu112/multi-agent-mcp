#!/usr/bin/env python3
"""Generate a single-file beginner-friendly study guide for a GitHub repo.

This script is intentionally conservative: it produces a first-pass markdown
that you can refine. It focuses on the common "agent framework" skeleton:
- server entrypoints
- request context + user
- agent loop/tool loop
- tool registry
- one representative tool

Usage:
  python scripts/generate_study_guide.py \
    --repo https://github.com/vanna-ai/vanna \
    --out LEARN_VANNA.generated.md

Notes:
- Requires: git
- Produces: Mermaid diagrams + directory tree + placeholders if files missing
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def run(cmd: list[str], cwd: Path | None = None) -> str:
    p = subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.stdout


def read_text(path: Path, max_chars: int = 5000) -> str:
    if not path.exists():
        return ""
    s = path.read_text(encoding="utf-8", errors="replace")
    if len(s) > max_chars:
        s = s[:max_chars] + "\n... (truncated)"
    return s


def excerpt_with_lines(path: Path, start: int, end: int) -> str:
    if not path.exists():
        return ""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    start_i = max(1, start)
    end_i = min(len(lines), end)
    out = []
    for i in range(start_i, end_i + 1):
        out.append(f"{i:>4}  {lines[i-1]}")
    return "\n".join(out)


def guess_repo_name(url: str) -> str:
    m = re.search(r"/([^/]+?)(?:\.git)?$", url.rstrip("/"))
    return m.group(1) if m else "repo"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="GitHub repo URL")
    ap.add_argument("--out", required=True, help="Output markdown path")
    args = ap.parse_args()

    repo_url = args.repo
    out_path = Path(args.out)

    with tempfile.TemporaryDirectory(prefix="repo-study-") as td:
        td_path = Path(td)
        repo_dir = td_path / "repo"
        run(["git", "clone", "--depth=1", repo_url, str(repo_dir)])

        name = guess_repo_name(repo_url)

        # Common file candidates (best-effort)
        readme = read_text(repo_dir / "README.md", 4000)
        pyproject = read_text(repo_dir / "pyproject.toml", 4000)
        pkgjson = read_text(repo_dir / "package.json", 4000)

        # Heuristic paths for Python agent frameworks
        routes = repo_dir / "src" / name / "servers" / "fastapi" / "routes.py"
        chat_handler = repo_dir / "src" / name / "servers" / "base" / "chat_handler.py"
        agent = repo_dir / "src" / name / "core" / "agent" / "agent.py"
        registry = repo_dir / "src" / name / "core" / "registry.py"

        # Representative tool: try common ones
        tool = repo_dir / "src" / name / "tools" / "run_sql.py"

        # Build a small directory tree (2 levels)
        tree_lines = []
        src_root = repo_dir / "src"
        if src_root.exists():
            for p in sorted((repo_dir / "src").rglob("*")):
                rel = p.relative_to(repo_dir)
                if len(rel.parts) > 3:
                    continue
                if p.is_dir():
                    continue
                tree_lines.append(str(rel))
        tree_preview = "\n".join(tree_lines[:120]) + ("\n..." if len(tree_lines) > 120 else "")

        md = []
        md.append(f"# {name} — 0→1 Study Guide (generated)\n")
        md.append("## Quick gist\n")
        md.append("(Fill in after reading README.)\n")

        md.append("## Tech stack primer\n")
        md.append("- Language/framework: (infer from pyproject/package.json)\n")
        md.append("- Streaming: SSE/WebSocket (if present)\n")
        md.append("- Validation: Pydantic (Python)\n")

        md.append("## Directory tree (compact)\n")
        md.append("```text\n" + (tree_preview or "(no src tree found)") + "\n```\n")

        md.append("## Diagrams\n")
        md.append("```mermaid\nflowchart LR\n  U[User] --> R[Routes] --> CH[ChatHandler] --> A[Agent] --> LLM[(LLM)]\n  A --> TR[ToolRegistry] --> Tool[Tool]\n  A --> UI[UiComponent stream]\n```\n")

        md.append("## Main flow excerpts\n")

        if routes.exists():
            md.append("### FastAPI routes (excerpt)\n")
            md.append(f"_File: {routes.relative_to(repo_dir)}_\n")
            md.append("```python\n" + excerpt_with_lines(routes, 35, 90) + "\n```\n")
        else:
            md.append("### FastAPI routes\n_Not found (path heuristic failed)._\n")

        if chat_handler.exists():
            md.append("### ChatHandler (excerpt)\n")
            md.append(f"_File: {chat_handler.relative_to(repo_dir)}_\n")
            md.append("```python\n" + excerpt_with_lines(chat_handler, 1, 120) + "\n```\n")

        if agent.exists():
            md.append("### Agent init + user resolution (excerpt)\n")
            md.append(f"_File: {agent.relative_to(repo_dir)}_\n")
            md.append("```python\n" + excerpt_with_lines(agent, 70, 140) + "\n```\n")

        if registry.exists():
            md.append("### ToolRegistry.execute (excerpt)\n")
            md.append(f"_File: {registry.relative_to(repo_dir)}_\n")
            md.append("```python\n" + excerpt_with_lines(registry, 1, 220) + "\n```\n")

        if tool.exists():
            md.append("### Representative tool (excerpt)\n")
            md.append(f"_File: {tool.relative_to(repo_dir)}_\n")
            md.append("```python\n" + excerpt_with_lines(tool, 1, 220) + "\n```\n")

        md.append("## README (truncated)\n")
        if readme:
            md.append("```markdown\n" + readme + "\n```\n")

        md.append("## Build metadata (pyproject/package.json truncated)\n")
        if pyproject:
            md.append("```toml\n" + pyproject + "\n```\n")
        if pkgjson:
            md.append("```json\n" + pkgjson + "\n```\n")

        out_path.write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    main()
