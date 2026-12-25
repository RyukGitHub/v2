import os
from urllib.parse import urlparse, urlunparse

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


def stripe_proxy_all() -> bool:
    return os.getenv("STRIPE_PROXY_ALL", "").strip().lower() in {"1", "true", "yes"}


def stripe_token_via_proxy() -> bool:
    """Route Stripe fingerprint/token via PROXY_URL when the proxy allows *.stripe.com."""
    return os.getenv("STRIPE_TOKEN_VIA_PROXY", "").strip().lower() in {"1", "true", "yes"}


def _is_stripe_host(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in _STRIPE_HOSTS)


def _inject_session(proxy: str, session: str | None) -> str:
    """Pin a proxy request to a sticky session so it reuses one exit IP.

    IPRoyal-style gateways accept a `_session-<id>` suffix on the password;
    a fresh id yields a fresh residential IP, which is how callers rotate the
    exit IP per attempt. Returns the proxy unchanged when there is no session
    or the URL carries no credentials.
    """
    if not session:
        return proxy
    parsed = urlparse(proxy)
    if not parsed.username or not parsed.hostname:
        return proxy
    password = f"{parsed.password or ''}_session-{session}"
    host = parsed.hostname
    netloc = f"{parsed.username}:{password}@{host}"
    if parsed.port:
        netloc += f":{parsed.port}"
    return urlunparse(
        (parsed.scheme, netloc, parsed.path, parsed.params, parsed.query, parsed.fragment)
    )


def _proxy_for(url: str, session: str | None = None) -> str | None:
    proxy = _proxy_url()
    if not proxy:
        return None
    if _is_stripe_host(url) and not stripe_proxy_all() and not stripe_token_via_proxy():
        return None
    return _inject_session(proxy, session)


def _client(url: str, session: str | None = None) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=_TIMEOUT,
        follow_redirects=True,
        proxy=_proxy_for(url, session),
    )


async def get(url: str, *, session: str | None = None):
    async with _client(url, session) as client:
        return await client.get(url)


async def post(
    url: str,
    pdata,
    headers: dict | None = None,
    cookies: dict | None = None,
    *,
    session: str | None = None,
):
    async with _client(url, session) as client:
        return await client.post(url, data=pdata, headers=headers, cookies=cookies)
