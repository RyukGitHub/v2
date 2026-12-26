import re

VALID_PREFIX = ("37", "34", "4", "51", "52", "53", "54", "55", "64", "65", "6011")
MAX_CARDS = 10

_CHECKOUT_SESSION_RE = re.compile(r"(cs_(?:live|test)_[A-Za-z0-9]+)", re.IGNORECASE)
_CHECKOUT_URL_RE = re.compile(r"https?://\S*checkout\.stripe\.com\S*", re.IGNORECASE)


def extract_checkout_session_id(raw: str) -> str | None:
    """First Stripe Checkout Session id (cs_live_… / cs_test_…) in text or URL."""
    if not raw:
        return None
    match = _CHECKOUT_SESSION_RE.search(raw)
    return match.group(1) if match else None


def prepare_st_input(raw: str) -> tuple[str | None, str]:
    """Split Hosted Checkout link from card lines so URL digits are not parsed as PAN."""
    cs_id = extract_checkout_session_id(raw)
    cleaned = _CHECKOUT_URL_RE.sub("", raw)
    cleaned = _CHECKOUT_SESSION_RE.sub("", cleaned)
    return cs_id, cleaned


def extract_cards(raw: str) -> list[tuple[str, str, str, str]]:
    """Parse one card per non-empty line (up to MAX_CARDS).

    Each line needs at least four number groups: PAN|MM|YY|CVV.
    """
    cards: list[tuple[str, str, str, str]] = []
    for line in raw.splitlines():
        parts = re.findall(r"\d+", line)
        if len(parts) >= 4:
            cards.append((parts[0], parts[1], parts[2], parts[3]))
        if len(cards) >= MAX_CARDS:
            break
    return cards


def format_result(card: tuple[str, str, str, str], result: dict, elapsed: float) -> str:
    ccn, mm, yy, cvv = card
    ok = result["outcome"] in {"ccn", "live", "valid"}
    icon = "✅" if ok else "❌"
    amount = result.get("amount", 1)
    cvc_check = result.get("cvc_check") or "—"
    proxy_ip = result.get("proxy_ip")
    client_ip = result.get("client_ip") or "—"
    ip_line = (
        f"**Proxy IP** `{proxy_ip}`\n"
        if proxy_ip
        else f"**IP (direct)** `{client_ip}`\n"
    )
    return (
        f"{icon} **Stripe ${amount}**\n"
        f"**Card** `{ccn}|{mm}|{yy}|{cvv}`\n"
        f"**Outcome** `{result['outcome']}`\n"
        f"**Message** `{result['message']}`\n"
        f"**Brand** {result.get('brand')}\n"
        f"**Country** {result.get('country')}\n"
        f"**CVC check** `{cvc_check}`\n"
        + ip_line
        + f"**Elapsed** {elapsed}s"
    )
