"""Fail-closed Supabase bearer verification for authenticated Sentinel scan triggers."""
import os
from uuid import UUID

import httpx
from fastapi import Header, HTTPException


async def require_user_id(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Authentication required.")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(401, "Authentication required.")
    url = (os.getenv("SUPABASE_URL") or os.getenv("VITE_SUPABASE_URL") or "").strip()
    key = (os.getenv("SUPABASE_ANON_KEY") or os.getenv("VITE_SUPABASE_ANON_KEY") or "").strip()
    if not url or not key:
        raise HTTPException(503, "Authentication service is unavailable.")
    try:
        async with httpx.AsyncClient(timeout=5, follow_redirects=False) as client:
            response = await client.get(
                url.rstrip("/") + "/auth/v1/user",
                headers={"Authorization": "Bearer " + token, "apikey": key},
            )
    except httpx.HTTPError:
        raise HTTPException(503, "Authentication service is temporarily unavailable.") from None
    if response.status_code in (401, 403):
        raise HTTPException(401, "Your session has expired. Please sign in again.")
    if response.status_code != 200:
        raise HTTPException(503, "Authentication service is temporarily unavailable.")
    try:
        user = response.json()
        return str(UUID(user["id"]))
    except (ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(503, "Authentication service returned an invalid identity.") from None
