"""Canonical formatting: decimal preference from decimal or percent literals, exact decimal or fraction text."""


def has_decimal(node):
    if type(node) is dict:
        if node.get("node") == "rat_lit" and node.get("raw_format") in ("dec", "pct"):
            return True
        return any(has_decimal(value) for value in node.values())
    if type(node) is list:
        return any(has_decimal(value) for value in node)
    return False


def format_rational(value, prefer_decimal):
    if value.denominator == 1:
        return str(value.numerator)
    if prefer_decimal:
        rest, twos, fives = value.denominator, 0, 0
        while rest % 2 == 0:
            rest, twos = rest // 2, twos + 1
        while rest % 5 == 0:
            rest, fives = rest // 5, fives + 1
        places = max(twos, fives)
        if rest == 1 and places <= 24:
            digits = str(abs(value.numerator) * 2 ** (places - twos) * 5 ** (places - fives)).zfill(places + 1)
            frac = digits[-places:].rstrip("0")
            return ("-" if value < 0 else "") + digits[:-places] + ("." + frac if frac else "")
    return str(value.numerator) + "/" + str(value.denominator)
