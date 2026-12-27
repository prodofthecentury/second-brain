"""Exact rational values: canonical integer strings, literal slices, strict comparison."""
from fractions import Fraction
from math import gcd

from .envelope import Reject, require

MAX_TEXT = 320


def canonical_int(text, allow_negative):
    if type(text) is not str or not 0 < len(text) <= MAX_TEXT:
        return False
    digits = text[1:] if allow_negative and text[0] == "-" else text
    if digits == "0":
        return text == "0"
    return digits[:1] in tuple("123456789") and all(c in "0123456789" for c in digits)


def parse_rational(numerator, denominator):
    require(canonical_int(numerator, True) and canonical_int(denominator, False) and denominator != "0")
    top, bottom = int(numerator), int(denominator)
    require(gcd(abs(top), bottom) == 1 and max(abs(top).bit_length(), bottom.bit_length()) <= 1024)
    return Fraction(top, bottom)


def rat_out(value):
    return {"type": "rat", "num": str(value.numerator), "den": str(value.denominator)}


def bits_ok(value):
    return max(abs(value.numerator).bit_length(), value.denominator.bit_length()) <= 1024


def same(left, right):
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        return left.keys() == right.keys() and all(same(left[k], right[k]) for k in left)
    if type(left) is list:
        return len(left) == len(right) and all(same(a, b) for a, b in zip(left, right))
    return left == right


def _digits(text):
    return text != "" and all(c in "0123456789" for c in text)


def _integer_text(text):
    if "," in text:
        groups = text.split(",")
        good = 1 <= len(groups[0]) <= 3 and groups[0][0] != "0" and _digits(groups[0])
        if good and all(len(g) == 3 and _digits(g) for g in groups[1:]):
            return "".join(groups)
        return None
    if _digits(text) and (len(text) == 1 or text[0] != "0"):
        return text
    return None


def _frac_value(text):
    if text.count("/") != 1:
        return None
    top, bottom = text.split("/")
    a, b = _integer_text(top), _integer_text(bottom)
    if a is None or b is None or int(b) == 0:
        return None
    return Fraction(int(a), int(b))


def literal_value(text, raw_format):
    """Value of the exact question slice for raw_format int, dec, sci, pct or frac; None if malformed."""
    if type(text) is not str or type(raw_format) is not str or len(text) > MAX_TEXT:
        return None
    if raw_format == "frac":
        sign = -1 if text[:1] == "-" else 1
        value = _frac_value(text[1:] if sign == -1 else text)
        return None if value is None or (sign == -1 and value == 0) else sign * value
    if raw_format == "pct":
        if not text.endswith("%"):
            return None
        inner = literal_value(text[:-1], "dec" if "." in text else "int")
        return None if inner is None else inner / 100
    if raw_format == "int":
        digits = _integer_text(text)
        return Fraction(int(digits)) if digits is not None and len(digits) <= 32 else None
    if raw_format == "dec":
        if text.count(".") != 1:
            return None
        whole, frac = text.split(".")
        digits = "" if whole == "" else _integer_text(whole)
        if digits is None or not _digits(frac) or len(digits + frac) > 32:
            return None
        return Fraction(int(digits + frac), 10 ** len(frac))
    if raw_format == "sci" and "," not in text and text.lower().count("e") == 1:
        mantissa, exponent = text.lower().split("e")
        base = literal_value(mantissa, "dec" if "." in mantissa else "int")
        negative = exponent[:1] == "-"
        exponent = exponent[1:] if exponent[:1] in ("+", "-") else exponent
        if base is None or not _digits(exponent) or (len(exponent) > 1 and exponent[0] == "0") or int(exponent) > 64:
            return None
        return base * (Fraction(1, 10 ** int(exponent)) if negative else Fraction(10 ** int(exponent)))
    return None


def literal_matches(text, raw_format, out):
    """True only if the slice parses and equals the certificate rational by strict type-equal comparison."""
    try:
        value = literal_value(text, raw_format)
        require(value is not None and type(out) is dict and bits_ok(value))
        return same(out, rat_out(value))
    except Exception:
        return False
