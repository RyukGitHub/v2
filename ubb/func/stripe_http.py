"""Shared helpers for Stripe HTTP responses in checkout."""

from __future__ import annotations

import httpx


def raise_for_stripe_response(res: httpx.Response, step: str) -> None:
    if res.status_code < 400:
        return
    text = (res.text or "")[:400].lower()
    if res.status_code == 403 and ("proxy" in text or "forbidden" in text or not text.strip()):
        raise ValueError(
            f"{step}: HTTP 403 — your proxy likely blocks *.stripe.com (common on IPRoyal). "
            "Unset STRIPE_CHECKOUT_VIA_PROXY / STRIPE_PROXY_ALL / STRIPE_TOKEN_VIA_PROXY "
            "and redeploy; NoneCap may still use PROXY_URL for captcha only."
        )
    raise ValueError(f"{step}: HTTP {res.status_code} {res.text[:200]}")