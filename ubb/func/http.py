import os

import httpx

_TIMEOUT = httpx.Timeout(20.0, connect=10.0)


def _proxy() -> str | None:
    """Optional outbound proxy for Stripe/charge calls.

    Set PROXY_URL (or STRIPE_PROXY_URL) to a full proxy URL, for example
    http://user:pass@host:port or socks5://user:pass@host:port.
    """
    proxy = os.getenv("STRIPE_PROXY_URL", "").strip() or os.getenv("PROXY_URL", "").strip()
    return proxy or None


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=_TIMEOUT,
        follow_redirects=True,
        proxy=_proxy(),
    )


async def get(url: str):
    async with _client() as client:
        return await client.get(url)


async def post(url: str, pdata, headers: dict | None = None, cookies: dict | None = None):
    async with _client() as client:
        return await client.post(url, data=pdata, headers=headers, cookies=cookies)
