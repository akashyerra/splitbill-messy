import re

_MONEY_PATTERN = re.compile(r"^(?:0|[1-9]\d*)\.\d{2}$")


def parse_rupees(value):
    if not isinstance(value, str) or not _MONEY_PATTERN.fullmatch(value):
        raise ValueError("amount")
    rupees, cents = value.split(".", 1)
    amount = int(rupees) * 100 + int(cents)
    if amount <= 0:
        raise ValueError("amount")
    return amount


def to_float(value):
    cents = parse_rupees(value)
    return cents / 100


def round_rupees(value):
    cents = parse_rupees(value)
    return cents / 100


def as_money(value):
    if isinstance(value, str):
        cents = parse_rupees(value)
        return f"{cents // 100}.{cents % 100:02d}"
    if isinstance(value, (int, float)):
        cents = int(round(float(value) * 100))
        if cents >= 0:
            return f"{cents // 100}.{cents % 100:02d}"
        return f"-{(-cents) // 100}.{(-cents) % 100:02d}"
    raise ValueError("amount")
