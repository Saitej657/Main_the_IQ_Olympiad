"""Shared-secret gate for NestJS admin calls into the AI engine."""

from __future__ import annotations

from typing import Optional

from fastapi import Header, HTTPException, status

from src.config import AI_ENGINE_SECRET


def require_engine_secret(
    x_ai_engine_secret: Optional[str] = Header(default=None, alias="X-AI-Engine-Secret"),
) -> None:
    """
    Require X-AI-Engine-Secret when AI_ENGINE_SECRET is configured.
    If the env secret is empty, allow (local/dev convenience).
    """
    expected = AI_ENGINE_SECRET
    if not expected:
        return
    if not x_ai_engine_secret or x_ai_engine_secret != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-AI-Engine-Secret",
        )
