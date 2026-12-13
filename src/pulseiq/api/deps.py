"""FastAPI dependencies: optional API-key protection."""
from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, status

from .. import config


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if config.API_KEY is None:
        return  # local development: auth disabled
    if x_api_key is None or not secrets.compare_digest(x_api_key, config.API_KEY):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key")
