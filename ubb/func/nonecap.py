"""NoneCap hCaptcha Enterprise solver (api.nonecap.com)."""

from __future__ import annotations

import asyncio
import os
from typing import Any

import httpx

from ubb.func import http

_NONECAP_BASE = "https://api.nonecap.com/v1"
_DEFAULT_WAIT = 90


def api_key() -> str | None:
    raw = os.getenv("NONECAP_API_KEY", "").strip()
    return raw or None


def solve_enabled() -> bool:
    if os.getenv("STRIPE_CHECKOUT_NONE_CAPTCHA", "").strip().lower() in {"0", "false", "no"}:
        return False
    return api_key() is not None


def _solve_wait_seconds() -> int:
    raw = os.getenv("NONECAP_SOLVE_WAIT", str(_DEFAULT_WAIT)).strip()
    if raw.isdigit():
        return max(1, min(90, int(raw)))
    return _DEFAULT_WAIT


async def report_feedback(solve_id: str, *, accepted: bool) -> None:
    """Report a token outcome to NoneCap (free; improves solve quality). Best-effort."""
    key = api_key()
    if not key or not solve_id:
        return
    outcome = "accepted" if accepted else "rejected"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=8.0)) as client:
            await client.post(
                f"{_NONECAP_BASE}/feedback",
                json={"feedback": [{"solve_id": solve_id, "outcome": outcome}]},
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                },
            )
    except Exception:
        pass


async def solve_hcaptcha_enterprise(
    *,
    sitekey: str,
    page_url: str,
    rqdata: str | None = None,
    proxy_session: str | None = None,
    user_agent: str | None = None,
) -> dict[str, Any]:
    """Return NoneCap solve dict with ``token`` and optional ``user_agent``."""
    key = api_key()
    if not key:
        raise ValueError("NONECAP_API_KEY is not set")

    wait = _solve_wait_seconds()
    payload: dict[str, Any] = {
        "type": "hcaptcha_enterprise",
        "sitekey": sitekey,
        "url": page_url,
    }
    if rqdata:
        payload["rqdata"] = rqdata
    proxy = http.sticky_proxy_url(proxy_session)
    if proxy:
        payload["proxy"] = proxy
    if user_agent:
        payload["user_agent"] = user_agent

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    timeout = httpx.Timeout(float(wait + 30), connect=15.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        res = await client.post(
            f"{_NONECAP_BASE}/solves",
            params={"wait": wait},
            json=payload,
            headers=headers,
        )
        body = res.json()
        if res.status_code == 202 and isinstance(body, dict) and body.get("id"):
            solve_id = body["id"]
            for _ in range(30):
                poll = await client.get(
                    f"{_NONECAP_BASE}/solves/{solve_id}",
                    headers=headers,
                )
                body = poll.json()
                if not isinstance(body, dict):
                    break
                status = body.get("status")
                if status in {"solved", "failed", "cancelled", "expired"}:
                    break
                await asyncio.sleep(2)
        if not isinstance(body, dict):
            raise ValueError(f"NoneCap unexpected response: {res.text[:300]}")
        if body.get("status") != "solved" or not body.get("token"):
            err = body.get("error") or body.get("message") or body.get("status")
            raise ValueError(f"NoneCap solve failed: {err}")
        return body