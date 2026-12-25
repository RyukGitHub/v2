import re
from datetime import datetime

CARD_RE = re.compile(
    r"((?:(?:4|5|6)\d{15})|(?:3\d{14}))\|\d{1,2}\|\d{2,4}\|\d{3,4}"
)


def _expiry_ok(month: str, year: str, now: datetime | None = None) -> bool:
    now = now or datetime.utcnow()
    mm = int(month)
    yy = int(year) if len(year) == 4 else int(f"20{year}")
    if mm < 1 or mm > 12:
        return False
    if yy < now.year:
        return False
    if yy == now.year and mm < now.month:
        return False
    return True


def normalize_line(text: str) -> str | None:
    digits = re.findall(r"\d+", text or "")
    if len(digits) < 4:
        return None
    ccn, mm, yy, cvv = digits[0], digits[1], digits[2], digits[3]
    if mm.startswith("2") or len(mm) >= 3:
        mm, yy, cvv = yy, cvv, mm
    if len(mm) == 1:
        mm = f"0{mm}"
    if len(yy) == 2:
        yy = f"20{yy}"
    if not _expiry_ok(mm, yy):
        return None
    candidate = f"{ccn}|{mm}|{yy}|{cvv}\n"
    if CARD_RE.match(candidate.strip()):
        return candidate
    return None