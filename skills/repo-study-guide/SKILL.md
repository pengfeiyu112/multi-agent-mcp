---
name: repo-study-guide
description: >
  Generate a single beginner-friendly 0→1 study guide for any GitHub repository (especially Python/agent frameworks).
  Use when the user is new to a project, wants a systematic way to learn a codebase, wants a "from 0 to 1" walkthrough,
  wants diagrams (flowchart/sequence/dir tree), and prefers not to clone or browse many files manually.
  Output: one markdown file that includes (1) detailed main-flow explanation with key code excerpts and
  (2) a concise navigation map for non-core modules + a tech stack primer for interview Q&A.
---

# Repo Study Guide Workflow

## Output contract (must)
Produce **one** markdown file (e.g. `LEARN_<REPO>.md`) with:

1) **Core tech stack primer** (beginner + interview-friendly)
   - Language/frameworks/protocols/data validation
   - Why these choices (SSE vs WebSocket, Pydantic, plugin architecture)

2) **Main flow = code excerpts + detailed explanation**
   - Use small, focused excerpts (not full files)
   - Explain line-by-line only for the critical sections

3) **Non-core modules = brief explanation + navigation map (no deep excerpts)**
   - Make sure nothing important is omitted

4) **Diagrams** (Mermaid)
   - Flowchart for request → agent → tools → UI
   - Module layering diagram
   - Tool-loop sequence diagram
   - A compact directory tree (text)

Keep the guide readable: headings, bullet points, and "what you should remember" boxes.

## Inputs to ask for (only if missing)
- Repo URL (GitHub) or local path
- Preferred focus: learning-only vs planning-to-contribute
- Any constraints: "do not clone" / "OK to clone"

## Collection strategy (choose one)

### A) No-clone mode (default)
If the user prefers not to clone:
- Fetch only necessary files via `web_fetch` or `browser`.
- Priority files to fetch (language-specific; for Vanna-like agent frameworks):
  - `README.md`, `pyproject.toml`/`package.json`
  - Request entrypoints (server routes)
  - Agent core loop
  - Tool registry/executor
  - One representative tool implementation

### B) Clone mode (if allowed or needed)
If the user allows cloning or the repo is complex:
- `git clone --depth=1 <url>` into workspace
- Extract snippets with line numbers (use `nl -ba ... | sed -n 'a,bp'`)

## Writing procedure
1) Build a 1-page mental model first (main components + data flow)
2) Add diagrams (Mermaid)
3) Paste the **minimum** code excerpts needed to make the main flow obvious
4) Summarize non-core modules as a checklist + pointers
5) End with: "3 exercises" (minimal tasks to validate understanding)

## Bundled script
If you need a deterministic starter output, use `scripts/generate_study_guide.py`.
- It clones a repo and generates a first-pass `LEARN_<repo>.md`.
- Then refine wording manually.

See: `references/sections.md` for the canonical section layout.
