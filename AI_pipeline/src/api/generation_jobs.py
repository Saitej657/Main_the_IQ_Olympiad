"""Disk-backed generation job store so status survives uvicorn --reload."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from src.config import BASE_DIR

JOBS_DIR = BASE_DIR / ".generation_jobs"
_io_lock = threading.Lock()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def ensure_jobs_dir() -> Path:
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    return JOBS_DIR


def _job_path(job_id: str) -> Path:
    safe = "".join(ch for ch in job_id if ch.isalnum() or ch in "-_")
    return ensure_jobs_dir() / f"{safe}.json"


def _serialize(job: Dict[str, Any]) -> Dict[str, Any]:
    """Drop non-JSON fields (request object) before writing."""
    out: Dict[str, Any] = {}
    for key, value in job.items():
        if key == "request":
            req = value
            if req is None:
                out["request"] = None
            elif hasattr(req, "model_dump"):
                out["request"] = req.model_dump()
            elif isinstance(req, dict):
                out["request"] = req
            else:
                out["request"] = None
            continue
        if isinstance(value, datetime):
            out[key] = value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        else:
            out[key] = value
    out["owner_pid"] = job.get("owner_pid", os.getpid())
    return out


def save_job(job: Dict[str, Any]) -> None:
    path = _job_path(str(job["job_id"]))
    payload = _serialize(job)
    tmp = path.with_suffix(".tmp")
    with _io_lock:
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(path)


def load_job(job_id: str) -> Optional[Dict[str, Any]]:
    path = _job_path(job_id)
    if not path.exists():
        return None
    with _io_lock:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
    return raw


def mark_stale_running_jobs(current_pid: Optional[int] = None) -> None:
    """If the API process restarted, running jobs can no longer finish."""
    pid = current_pid or os.getpid()
    ensure_jobs_dir()
    with _io_lock:
        for path in JOBS_DIR.glob("*.json"):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if raw.get("status") not in {"queued", "running"}:
                continue
            if raw.get("owner_pid") == pid:
                continue
            raw["status"] = "failed"
            raw["message"] = (
                "Paper generation was interrupted because the AI engine restarted. "
                "Click Generate question paper again."
            )
            raw["error"] = raw["message"]
            raw["updated_at"] = _now_iso()
            path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
