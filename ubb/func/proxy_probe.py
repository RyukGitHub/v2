"""Pre-purchase proxy checks (exit IP + Stripe CONNECT)."""

from __future__ import annotations

import asyncio
import os
import uuid
from dataclasses import dataclass

import httpx

from ubb.func import http

_TIMEOUT = httpx.Timeout(25.0, connect=12.0)
_STRIPE_FP = "https://m.stripe.com/6"
_STRIPE_API = "https://api.stripe.com/v1/charges"
_IP_PROBE = "https://ipv4.icanhazip.com"


@dataclass(frozen=True)
class ProbeLine:
    label: str
    ok: bool
    detail: str


async def _get(url: str, *, proxy: str | None) -> tuple[int, str]:
    async with httpx.AsyncClient(
        timeout=_TIMEOUT,
        follow_redirects=True,
        proxy=proxy,
        verify=http.proxy_tls_verify(),
    ) as client:
        res = await client.get(url)
        return res.status_code, (res.text or "")[:300]


async def _post_stripe_fp(*, proxy: str | None) -> tuple[int, str]:
    headers = {
        "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
        "content-type": "application/x-www-form-urlencoded",
    }
    async with httpx.AsyncClient(
        timeout=_TIMEOUT,
        follow_redirects=True,
        proxy=proxy,
        verify=http.proxy_tls_verify(),
    ) as client:
        res = await client.post(_STRIPE_FP, data={}, headers=headers)
        return res.status_code, (res.text or "")[:300]


def _stripe_api_ok(status: int, body: str) -> bool:
    if status in {401, 400, 402, 404}:
        return True
    if status == 200:
        return True
    lowered = body.lower()
    if status == 403 and "proxy" in lowered:
        return False
    if status >= 500:
        return False
    return status < 400


def _mode_label() -> str:
    return os.getenv("PROXY_SESSION_MODE", "iproyal").strip() or "iproyal"


async def run_proxy_probe(session_id: str | None = None) -> list[ProbeLine]:
    session_id = session_id or uuid.uuid4().hex[:10]
    lines: list[ProbeLine] = []

    base = os.getenv("STRIPE_PROXY_URL", "").strip() or os.getenv("PROXY_URL", "").strip()
    if not base:
        return [ProbeLine("PROXY_URL", False, "Not set on this service")]

    host_hint = httpx.URL(base).host or "proxy"
    lines.append(ProbeLine("PROXY_URL", True, f"{host_hint} · mode `{_mode_label()}`"))

    sticky = http.sticky_proxy_url(session_id)
    try:
        code, body = await _get(_IP_PROBE, proxy=sticky)
        ip = body.strip().splitlines()[0] if body.strip() else "?"
        lines.append(
            ProbeLine(
                "Exit IP (proxy)",
                code == 200 and bool(ip),
                f"HTTP {code} · `{ip}` · session `{session_id}`",
            )
        )
    except Exception as exc:
        lines.append(ProbeLine("Exit IP (proxy)", False, str(exc)[:200]))

    try:
        code, body = await _post_stripe_fp(proxy=None)
        ok = code == 200 and "guid" in body
        lines.append(
            ProbeLine(
                "Stripe fingerprint (direct)",
                ok,
                f"HTTP {code}" + (" · OK" if ok else f" · {body[:120]}"),
            )
        )
    except Exception as exc:
        lines.append(ProbeLine("Stripe fingerprint (direct)", False, str(exc)[:200]))

    try:
        code, body = await _post_stripe_fp(proxy=sticky)
        ok = code == 200 and "guid" in body
        lines.append(
            ProbeLine(
                "Stripe fingerprint (via proxy)",
                ok,
                f"HTTP {code}" + (" · OK" if ok else f" · {body[:120]}"),
            )
        )
    except Exception as exc:
        text = str(exc).lower()
        hint = " (IPRoyal-class block)" if "403" in text or "forbidden" in text else ""
        lines.append(ProbeLine("Stripe fingerprint (via proxy)", False, f"{exc!s}"[:180] + hint))

    try:
        code, body = await _get(_STRIPE_API, proxy=sticky)
        ok = _stripe_api_ok(code, body)
        lines.append(
            ProbeLine(
                "api.stripe.com (via proxy)",
                ok,
                f"HTTP {code}" + (" · tunnel OK" if ok else f" · {body[:120]}"),
            )
        )
    except Exception as exc:
        lines.append(ProbeLine("api.stripe.com (via proxy)", False, str(exc)[:200]))

    via = http.checkout_stripe_via_proxy() or http.stripe_proxy_all() or http.stripe_token_via_proxy()
    if via:
        lines.append(ProbeLine("Env routing", True, "Stripe forced through proxy in bot"))
    else:
        lines.append(
            ProbeLine(
                "Env routing",
                True,
                "Stripe direct from server (NoneCap still uses proxy)",
            )
        )

    checkout_ready = any(r.label == "Stripe fingerprint (via proxy)" and r.ok for r in lines) and any(
        r.label == "api.stripe.com (via proxy)" and r.ok for r in lines
    )
    lines.append(
        ProbeLine(
            "Checkout + NoneCap same-IP",
            checkout_ready,
            "Enable `STRIPE_CHECKOUT_VIA_PROXY=1` only if both proxy Stripe rows passed",
        )
    )

    return lines


def format_probe_report(lines: list[ProbeLine]) -> str:
    out = ["**Proxy probe** (run on any trial before you pay)\n"]
    for row in lines:
        mark = "✅" if row.ok else "❌"
        out.append(f"{mark} **{row.label}** — {row.detail}")
    out.append(
        "\n**How to read it:** IPRoyal usually passes exit IP but fails "
        "*Stripe via proxy*. For Flowstage + NoneCap you need both Stripe-via-proxy rows ✅."
    )
    return "\n".join(out)


async def _main() -> None:
    report = format_probe_report(await run_proxy_probe())
    print(report.replace("**", "").replace("`", ""))


if __name__ == "__main__":
    asyncio.run(_main())