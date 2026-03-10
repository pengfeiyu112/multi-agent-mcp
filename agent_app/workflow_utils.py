"""Utility helpers for the LangGraph multi-agent workflow.

These helpers are intentionally dependency-light so they can be unit-tested
without needing MCP/LangGraph/LLM services.
"""

from __future__ import annotations

import re
from typing import Any

SUPPORTED_EXTENSIONS = ("txt", "md", "pdf", "docx", "pptx", "xlsx", "csv", "json")
_FILE_RE = re.compile(r"([~\w\-./\\]+\.(?:" + "|".join(SUPPORTED_EXTENSIONS) + r"))", re.IGNORECASE)


def extract_file_path(user_question: str) -> str | None:
    """Extract a likely local file path from a free-form user question."""
    match = _FILE_RE.search(user_question or "")
    if not match:
        return None
    return match.group(1).replace("\\", "/")


def derive_citations_from_tool_trace(
    user_question: str,
    tool_trace: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """Best-effort citation derivation from user input + tool trace.

    We prefer explicit evidence fields from tool args/output. If those are absent,
    we still keep a file-level citation so the verifier can distinguish between
    grounded and ungrounded answers.
    """
    citations: list[dict[str, Any]] = []
    seen: set[tuple[Any, Any, Any]] = set()

    def add_citation(
        file_path: Any = None,
        chunk_index: Any = None,
        chunk_id: Any = None,
        note: str | None = None,
    ) -> None:
        normalized_file_path = file_path or None
        normalized_chunk_index = chunk_index if isinstance(chunk_index, int) else None
        normalized_chunk_id = chunk_id or None
        key = (normalized_file_path, normalized_chunk_index, normalized_chunk_id)
        if key in seen:
            return
        seen.add(key)
        citations.append(
            {
                "file_path": normalized_file_path,
                "chunk_index": normalized_chunk_index,
                "chunk_id": normalized_chunk_id,
                "note": note,
            }
        )

    inferred = extract_file_path(user_question)
    if inferred:
        add_citation(file_path=inferred, note="derived_from_user_question")

    for trace in tool_trace or []:
        tool_name = trace.get("tool")
        args = trace.get("args") or {}
        output = str(trace.get("output") or "")

        file_path = args.get("file_path") if isinstance(args.get("file_path"), str) else None
        chunk_id = args.get("chunk_id") if isinstance(args.get("chunk_id"), str) else None
        chunk_index = args.get("chunk_index") if isinstance(args.get("chunk_index"), int) else None
        if file_path or chunk_id or chunk_index is not None:
            add_citation(
                file_path=file_path,
                chunk_id=chunk_id,
                chunk_index=chunk_index,
                note=f"tool:{tool_name}",
            )

        for line in output.splitlines():
            line = line.strip()
            if not line:
                continue
            if "[路径] 完整路径:" in line:
                extracted = line.split(":", 1)[-1].strip()
                if extracted:
                    add_citation(file_path=extracted, note=f"tool_output:{tool_name}")
            elif "chunk_id=" in line:
                extracted = line.split("chunk_id=", 1)[-1].strip()
                if extracted:
                    add_citation(chunk_id=extracted, note=f"tool_output:{tool_name}")

    return citations


def citations_have_grounding(citations: list[dict[str, Any]] | None) -> bool:
    if not citations:
        return False
    for citation in citations:
        if not isinstance(citation, dict):
            continue
        if citation.get("file_path") or citation.get("chunk_id") or citation.get("chunk_index") is not None:
            return True
    return False


def merge_citations(
    primary: list[dict[str, Any]] | None,
    secondary: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen: set[tuple[Any, Any, Any]] = set()
    for collection in (primary or [], secondary or []):
        for citation in collection:
            key = (citation.get("file_path"), citation.get("chunk_index"), citation.get("chunk_id"))
            if key in seen:
                continue
            seen.add(key)
            merged.append(citation)
    return merged
