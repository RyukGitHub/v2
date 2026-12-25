import random
import re
from datetime import datetime

_CARD_TYPES = [
    ("Visa", re.compile(r"^4"), [16]),
    ("Mastercard", re.compile(r"^(5[1-5]|2[2-7])"), [16]),
    ("American Express", re.compile(r"^3[47]"), [15]),
    ("Discover", re.compile(r"^6(?:011|5|22[1-9]|2[3-9]\d|2[1-9]\d{2})"), [16]),
    ("JCB", re.compile(r"^35[2-8]\d"), [16]),
    ("Diners Club", re.compile(r"^3(?:0[0-5]|[68])"), [14]),
    ("Maestro", re.compile(r"^(5018|5020|5038|6304|6759|6761|6763)"), [12, 13, 14, 15, 16, 17, 18, 19]),
    ("UnionPay", re.compile(r"^62"), [16, 17, 18, 19]),
]


def detect_card_type(number: str) -> str:
    digits = re.sub(r"\D", "", number)
    for name, pattern, _ in _CARD_TYPES:
        if pattern.search(digits):
            return name
    return "Unknown"


def is_valid_pattern(pattern: str) -> bool:
    if not re.fullmatch(r"[\dx]+", pattern, flags=re.IGNORECASE):
        return False
    if len(pattern) < 4:
        return False
    fixed = re.sub(r"x", "0", pattern, flags=re.IGNORECASE)
    card_type = detect_card_type(fixed)
    if card_type == "Unknown":
        return False
    lengths = next(lengths for name, _, lengths in _CARD_TYPES if name == card_type)
    return len(pattern) <= max(lengths)


def _luhn_check_digit(partial: str) -> int:
    arr = [int(ch) for ch in partial][::-1]
    total = 0
    for index, num in enumerate(arr):
        if index % 2 == 0:
            num *= 2
            if num > 9:
                num -= 9
        total += num
    return (10 - (total % 10)) % 10


def _random_cvv(card_type: str) -> str:
    if card_type == "American Express":
        return str(random.randint(1000, 9999))
    return str(random.randint(100, 999))


def _random_future_expiry(max_years_ahead: int = 5) -> tuple[str, str]:
    """Return (MM, YYYY) that is always in the current month or later.

    Picks a random point between this month and ~max_years_ahead out, so a
    generated card never carries an already-expired date.
    """
    now = datetime.utcnow()
    months_ahead = random.randint(1, max_years_ahead * 12)
    total = (now.year * 12 + (now.month - 1)) + months_ahead
    year, month = divmod(total, 12)
    return f"{month + 1:02d}", str(year)


def generate_valid_cards(
    pattern: str,
    *,
    month: str | None = None,
    year: str | None = None,
    cvv: str | None = None,
    quantity: int = 1,
    auto_generate_month: bool = False,
    auto_generate_year: bool = False,
    auto_generate_cvv: bool = False,
) -> list[str]:
    cards: list[str] = []
    card_type = detect_card_type(re.sub(r"x", "0", pattern, flags=re.IGNORECASE))
    type_info = next(((name, pat, lengths) for name, pat, lengths in _CARD_TYPES if name == card_type), None)
    if not type_info:
        return cards

    target_length = type_info[2][0]

    for _ in range(quantity):
        skeleton = pattern
        if len(skeleton) < target_length - 1:
            skeleton = skeleton.ljust(target_length - 1, "x")

        while re.search(r"x", skeleton, flags=re.IGNORECASE):
            skeleton = re.sub(r"x", str(random.randint(0, 9)), skeleton, count=1, flags=re.IGNORECASE)

        pan = f"{skeleton}{_luhn_check_digit(skeleton)}"

        future_mm, future_yy = _random_future_expiry()
        mm = future_mm if auto_generate_month else month
        yy = future_yy if auto_generate_year else year
        cvc = _random_cvv(card_type) if auto_generate_cvv else cvv

        line = pan
        if mm or yy or cvc:
            line += f"|{mm or ''}|{yy or ''}{f'|{cvc}' if cvc else ''}"
        cards.append(line)

    return cards