"""Logging and artifact helpers for agent workflows."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from typing import Any


DEFAULT_LOG_DIR = os.getenv("AGENT_LOG_DIR", "./artifacts/logs")
DEFAULT_RUN_DIR = os.getenv("AGENT_RUN_DIR", "./artifacts/runs")


def _ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def get_logger(name: str, log_dir: str | None = None) -> logging.Logger:
    log_dir = _ensure_dir(log_dir or DEFAULT_LOG_DIR)
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    file_handler = logging.FileHandler(os.path.join(log_dir, f"{name}.log"), encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logger.propagate = False
    return logger


def save_run_artifact(payload: dict[str, Any], artifact_dir: str | None = None) -> str:
    artifact_dir = _ensure_dir(artifact_dir or DEFAULT_RUN_DIR)
    question = str(payload.get("user_question") or "run").strip().replace("/", "_")
    safe_question = "_".join(question.split())[:48] or "run"
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(artifact_dir, f"{ts}-{safe_question}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path


def build_run_payload(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "user_id": state.get("user_id"),
        "user_question": state.get("user_question"),
        "iterations": state.get("iterations"),
        "max_iterations": state.get("max_iterations"),
        "plan": state.get("plan"),
        "tool_trace": state.get("tool_trace") or [],
        "answer_draft": state.get("answer_draft"),
        "citations": state.get("citations") or [],
        "verifier_feedback": state.get("verifier_feedback"),
        "needs_revision": state.get("needs_revision"),
    }
