import os
from urllib.parse import quote, urlparse, urlunparse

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


def sticky_proxy_url(session: str | None = None) -> str | None:
    """PROXY_URL with provider-specific sticky session (e.g. IPRoyal _session- id)."""
    proxy = _proxy_url()
    if not proxy:
        return None
    return _inject_session(proxy, session)


def proxy_enabled() -> bool:
    return _proxy_url() is not None


def stripe_proxy_all() -> bool:
    return os.getenv("STRIPE_PROXY_ALL", "").strip().lower() in {"1", "true", "yes"}


def stripe_token_via_proxy() -> bool:
    """Route Stripe fingerprint/token via PROXY_URL when the proxy allows *.stripe.com."""
    return os.getenv("STRIPE_TOKEN_VIA_PROXY", "").strip().lower() in {"1", "true", "yes"}


def proxy_tls_verify() -> bool:
    """Return False when the proxy MITM requires curl -k (Decodo Site Unblocker)."""
    if os.getenv("PROXY_TLS_INSECURE", "").strip().lower() in {"1", "true", "yes"}:
        return False
    proxy = _proxy_url()
    if proxy:
        host = (urlparse(proxy).hostname or "").lower()
        if host == "unblock.decodo.com":
            return False
    return True


def checkout_stripe_via_proxy() -> bool:
    """Opt-in: route Stripe API through PROXY_URL (only if the proxy allows *.stripe.com)."""
    if not _proxy_url():
        return False
    return os.getenv("STRIPE_CHECKOUT_VIA_PROXY", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }


def _is_stripe_host(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in _STRIPE_HOSTS)


def _session_mode() -> str:
    """Sticky-session syntax for the proxy provider (PROXY_SESSION_MODE)."""
    return os.getenv("PROXY_SESSION_MODE", "iproyal").strip().lower()


def _inject_session(proxy: str, session: str | None) -> str:
    """Pin a proxy request to a sticky session so it reuses one exit IP.

    Each provider encodes the sticky session differently; a fresh id yields a
    fresh residential IP, which is how callers rotate the exit IP per attempt.
    Returns the proxy unchanged when there is no session, the URL carries no
    credentials, or the mode is off.
    """
    if not session:
        return proxy
    mode = _session_mode()
    if mode in {"off", "none", ""}:
        return proxy
    parsed = urlparse(proxy)
    if not parsed.username or not parsed.hostname:
        return proxy

    user = parsed.username
    password = parsed.password or ""
    if mode == "iproyal":
        password = f"{password}_session-{session}"
    elif mode == "brightdata":
        user = f"{user}-session-{session}"
    elif mode == "oxylabs":
        user = f"{user}-sessid-{session}"
    elif mode == "soax":
        user = f"{user}-sessionid-{session}"
    elif mode == "trueproxies":
        # Cannot combine -rotate with -session (TrueProxies refuses). Strip rotate suffix.
        if user.endswith("-rotate"):
            user = user[: -len("-rotate")]
        elif "-rotate-" in user:
            user = user.replace("-rotate-", "-", 1)
        lifetime = os.getenv("TRUEPROXIES_SESSION_LIFETIME", "600").strip() or "600"
        user = f"{user}-session-{session[:32]}-lifetime-{lifetime}"
    elif mode == "rimeproxies":
        # USERNAME-country-{cc}-session-{id}-time-{seconds} — see rimeproxies.com/docs/username-parameters
        # Real sticky sessions need the Residential product (geo.gw.rimeproxies.com:8080);
        # Budget (budget.gw…) is rotating-only, so NoneCap may solve from a different IP.
        base = user.split("-country-", 1)[0].split("-session-", 1)[0]
        country = os.getenv("RIMEPROXIES_COUNTRY", "us").strip().lower() or "us"
        hold_raw = os.getenv("RIMEPROXIES_SESSION_TIME", "600").strip() or "600"
        hold = hold_raw if hold_raw.isdigit() and 1 <= int(hold_raw) <= 7200 else "600"
        sid = "".join(ch for ch in session if ch.isalnum())[:32]
        if not sid:
            sid = session.replace("-", "")[:32]
        user = f"{base}-country-{country}-session-{sid}-time-{hold}"
    elif mode == "decodo":
        # Site Unblocker: username-geo-{country}-session_id-{id} (see help.decodo.com Site Unblocker)
        base = user
        for marker in ("-geo-", "-session_id-"):
            if marker in base:
                base = base.split(marker, 1)[0]
        geo = os.getenv("DECODO_GEO", "United States").strip() or "United States"
        sid = "".join(ch for ch in session if ch.isalnum())[:32]
        if not sid:
            sid = session.replace("-", "")[:32]
        user = f"{base}-geo-{geo}-session_id-{sid}"
    else:
        # Unknown provider: fall back to the IPRoyal password suffix.
        password = f"{password}_session-{session}"

    user_q = quote(user, safe="-_.")
    pass_q = quote(password, safe="")
    netloc = f"{user_q}:{pass_q}@{parsed.hostname}"
    if parsed.port:
        netloc += f":{parsed.port}"
    return urlunparse(
        (parsed.scheme, netloc, parsed.path, parsed.params, parsed.query, parsed.fragment)
    )


def _proxy_for(url: str, session: str | None = None) -> str | None:
    proxy = _proxy_url()
    if not proxy:
        return None
    if _is_stripe_host(url) and not (
        stripe_proxy_all() or stripe_token_via_proxy() or checkout_stripe_via_proxy()
    ):
        return None
    return _inject_session(proxy, session)


def _client(url: str, session: str | None = None) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=_TIMEOUT,
        follow_redirects=True,
        proxy=_proxy_for(url, session),
        verify=proxy_tls_verify(),
    )


async def get(
    url: str,
    *,
    session: str | None = None,
    headers: dict | None = None,
):
    async with _client(url, session) as client:
        return await client.get(url, headers=headers)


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
