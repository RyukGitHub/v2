import os
from urllib.parse import urlparse

import httpx

_TIMEOUT = httpx.Timeout(20.0, connect=10.0)

# Most residential proxies (IPRoyal, etc.) block *.stripe.com to deter card fraud,
# returning "403 from proxy after CONNECT". Send Stripe API calls direct by default
# and route only the charge/gateway call through the proxy. Override with
# STRIPE_PROXY_ALL=1 if your proxy actually allows Stripe.
_STRIPE_HOSTS = ("stripe.com",)


def _proxy_url() -> str | None:
    proxy = os.getenv("STRIPE_PROXY_URL", "").strip() or os.getenv("PROXY_URL", "").strip()
    return proxy or None


def proxy_enabled() -> bool:
    return _proxy_url() is not None


def _is_stripe_host(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in _STRIPE_HOSTS)


def _proxy_for(url: str) -> str | None:
    proxy = _proxy_url()
    if not proxy:
        return None
    if _is_stripe_host(url) and os.getenv("STRIPE_PROXY_ALL", "").strip().lower() not in {"1", "true", "yes"}:
        return None
    return proxy


def _client(url: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=_TIMEOUT,
        follow_redirects=True,
        proxy=_proxy_for(url),
    )


async def get(url: str):
    async with _client(url) as client:
        return await client.get(url)


async def post(url: str, pdata, headers: dict | None = None, cookies: dict | None = None):
    async with _client(url) as client:
        return await client.post(url, data=pdata, headers=headers, cookies=cookies)
