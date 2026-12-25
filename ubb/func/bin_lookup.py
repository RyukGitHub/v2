from ubb.func import http

_HEADERS = {
    "Content-Type": "application/x-www-form-urlencoded",
    "Origin": "https://bins.sy",
    "Referer": "https://bins.sy/",
}


def _format_response(digits: str, payload: dict) -> dict:
    if not payload.get("ok"):
        raise ValueError(payload.get("error") or "BIN lookup rejected")
    result = payload.get("result") or payload
    level = (result.get("level") or result.get("brand") or "").strip() or "—"
    bank = result.get("bankname") or result.get("bank") or "—"
    return {
        "bin": digits,
        "brand": result.get("vendor") or result.get("scheme"),
        "type": result.get("type"),
        "level": level,
        "bank": bank,
        "country": result.get("country"),
        "code": result.get("country_code"),
    }


async def lookup(digits: str) -> dict:
    response = await http.post(
        "https://bins.sy/api.php",
        pdata={"bin": digits[:8]},
        headers=_HEADERS,
    )
    return _format_response(digits[:8], response.json())