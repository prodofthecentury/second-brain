"""Stage 1 v2 deterministic reasoning engine: whole-parse typed grammar, exact solver, and certificate emitter."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from hashlib import sha256
import json
from math import gcd, isqrt
from types import MappingProxyType
from typing import Any

if __package__:
    from .stage1_v2_checker import verify_certificate as _verify_certificate
else:
    from stage1_v2_checker import verify_certificate as _verify_certificate

SCHEMA_VERSION = "stage1_v2.cert.v1"
PROVENANCE_TAG = "deterministic_stage1_v2"

MAX_INPUT_CHARS = 512
MAX_INPUT_BYTES = 1536
MAX_TOKENS = 128
MAX_AST_DEPTH = 16
MAX_AST_NODES = 64
MAX_LET_BINDINGS = 8
MAX_STEPS = 64
MAX_LITERAL_DIGITS = 32
MAX_INT_BITS = 1024
MAX_EXPONENT_ABS = 64
MAX_TERM_DEC_PLACES = 24
MAX_DATE_DELTA_DAYS = 3_652_058
MAX_ANSWER_CHARS = 384
MAX_CERT_JSON_BYTES = 65_536
MAX_JSON_DEPTH = 40
MAX_CERT_NODES = 4096
MAX_DIM_EXPONENT = 6
MAX_UNIT_TERMS = 6
MAX_ROUND_PLACES = 12

DECLINE_REASONS = frozenset((
    "invalid_input",
    "resource_limit_exceeded",
    "lex_error",
    "parse_error",
    "type_error",
    "ambiguous_input",
    "non_computational_literal",
    "domain_error",
    "non_exact_result",
    "verification_failed",
    "internal_error",
))

_DISALLOWED_ASCII = frozenset("@#$&!~`\\|{}[]<>\":")
_NON_ASCII_ALLOWED = MappingProxyType({
    "\u00d7": ("STAR", "*"),
    "\u00b7": ("STAR", "*"),
    "\u2219": ("STAR", "*"),
    "\u00f7": ("SLASH", "/"),
    "\u2212": ("MINUS_MATH", "-"),
    "\u00b0": ("DEGREE", "deg"),
    "\u2019": ("APOS", "'"),
    "\u2018": ("APOS", "'"),
})
_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_FOLDABLE_UNITS = frozenset(("km", "kg", "lb", "oz", "ft", "mi", "min", "cm", "dm", "ks"))
_UNDERSCORE_UNITS = frozenset(("us_gal", "imp_gal", "short_ton", "long_ton", "delta_K", "delta_C", "delta_F"))
_STANDALONE_ONLY_UNITS = frozenset(("kph", "kmh", "mph"))
_AMBIGUOUS_UNITS = frozenset((
    "gal", "gallon", "gallons", "qt", "quart", "quarts", "pt", "pint", "pints",
    "cup", "cups", "tbsp", "tsp", "ton", "tons", "t", "l", "d", "month", "months",
    "year", "years", "KB", "Kb", "mb", "mB", "dB", "cB", "hB", "daB", "nb", "uB", "pb",
))
_WORD_UNITS = MappingProxyType({
    "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
    "centimeter": "cm", "centimeters": "cm", "centimetre": "cm", "centimetres": "cm",
    "millimeter": "mm", "millimeters": "mm", "millimetre": "mm", "millimetres": "mm",
    "inch": "in", "inches": "in", "foot": "ft", "feet": "ft",
    "yard": "yd", "yards": "yd", "mile": "mi", "miles": "mi",
    "gram": "g", "grams": "g", "kilogram": "kg", "kilograms": "kg",
    "milligram": "mg", "milligrams": "mg", "pound": "lb", "pounds": "lb",
    "ounce": "oz", "ounces": "oz", "second": "s", "seconds": "s",
    "minute": "min", "minutes": "min", "hour": "h", "hours": "h",
    "day": "day", "days": "day", "week": "week", "weeks": "week",
    "liter": "L", "liters": "L", "litre": "L", "litres": "L",
    "milliliter": "mL", "milliliters": "mL", "millilitre": "mL", "millilitres": "mL",
    "bit": "b", "bits": "b", "byte": "B", "bytes": "B",
    "celsius": "C", "fahrenheit": "F", "kelvin": "K",
})
_RESERVED_KEYWORDS = frozenset((
    "let", "what", "is", "what's", "how", "much", "calculate", "compute", "evaluate",
    "convert", "long", "many", "are", "to", "into", "in", "days", "there", "between",
    "and", "excluding", "weekends", "date", "the", "day", "week", "weeks", "after",
    "before", "of", "weekday", "percent", "as", "a", "decimal", "fraction", "binary",
    "round", "rounded", "down", "up", "whole", "degree", "degrees", "integer",
    "number", "place", "places", "half", "even", "banker's", "rounding", "off",
    "more", "than", "less", "increased", "decreased", "by", "plus", "minus", "mod",
    "times", "divided", "squared", "cubed", "per", "abs", "min", "max", "floor",
    "ceil", "sqrt", "d", "l", "t", "c", "f",
))
_AFFINE_TABLE = MappingProxyType({
    ("C", "C"): (Fraction(1), Fraction(0)),
    ("F", "F"): (Fraction(1), Fraction(0)),
    ("K", "K"): (Fraction(1), Fraction(0)),
    ("C", "F"): (Fraction(9, 5), Fraction(32)),
    ("F", "C"): (Fraction(5, 9), Fraction(-160, 9)),
    ("C", "K"): (Fraction(1), Fraction(5463, 20)),
    ("K", "C"): (Fraction(1), Fraction(-5463, 20)),
    ("F", "K"): (Fraction(5, 9), Fraction(45967, 180)),
    ("K", "F"): (Fraction(9, 5), Fraction(-45967, 100)),
})
_TEMP_SCALES = MappingProxyType({
    "C": "C", "F": "F", "K": "K",
    "celsius": "C", "fahrenheit": "F", "kelvin": "K",
})


@dataclass(frozen=True, slots=True)
class _UnitDef:
    canonical: str
    dim: tuple[int, int, int, int, int]
    scale_to_si: Fraction


@dataclass(frozen=True, slots=True)
class _Token:
    kind: str
    raw: str
    norm: str
    start: int
    end: int
    space_before: bool
    space_after: bool


class _Decline(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason


def _build_unit_registry() -> MappingProxyType[str, _UnitDef]:
    reg: dict[str, _UnitDef] = {}
    base_entries = (
        ("m", "m", (1, 0, 0, 0, 0), 1, 1),
        ("g", "g", (0, 1, 0, 0, 0), 1, 1000),
        ("s", "s", (0, 0, 1, 0, 0), 1, 1),
        ("b", "b", (0, 0, 0, 0, 1), 1, 1),
        ("B", "B", (0, 0, 0, 0, 1), 8, 1),
        ("in", "in", (1, 0, 0, 0, 0), 254, 10000),
        ("ft", "ft", (1, 0, 0, 0, 0), 3048, 10000),
        ("yd", "yd", (1, 0, 0, 0, 0), 9144, 10000),
        ("mi", "mi", (1, 0, 0, 0, 0), 1609344, 1000),
        ("nmi", "nmi", (1, 0, 0, 0, 0), 1852, 1),
        ("lb", "lb", (0, 1, 0, 0, 0), 45359237, 10**8),
        ("oz", "oz", (0, 1, 0, 0, 0), 45359237, 16 * 10**8),
        ("ozt", "ozt", (0, 1, 0, 0, 0), 311034768, 10**10),
        ("short_ton", "short_ton", (0, 1, 0, 0, 0), 90718474, 10**5),
        ("long_ton", "long_ton", (0, 1, 0, 0, 0), 10160469088, 10**7),
        ("tonne", "tonne", (0, 1, 0, 0, 0), 1000, 1),
        ("sec", "s", (0, 0, 1, 0, 0), 1, 1),
        ("min", "min", (0, 0, 1, 0, 0), 60, 1),
        ("h", "h", (0, 0, 1, 0, 0), 3600, 1),
        ("hr", "h", (0, 0, 1, 0, 0), 3600, 1),
        ("day", "day", (0, 0, 1, 0, 0), 86400, 1),
        ("week", "week", (0, 0, 1, 0, 0), 604800, 1),
        ("L", "L", (3, 0, 0, 0, 0), 1, 1000),
        ("mL", "mL", (3, 0, 0, 0, 0), 1, 10**6),
        ("us_gal", "us_gal", (3, 0, 0, 0, 0), 3785411784, 10**12),
        ("imp_gal", "imp_gal", (3, 0, 0, 0, 0), 454609, 10**8),
        ("ha", "ha", (2, 0, 0, 0, 0), 10000, 1),
        ("acre", "acre", (2, 0, 0, 0, 0), 40468564224, 10**7),
        ("mph", "mi/h", (1, 0, -1, 0, 0), 1609344, 3600000),
        ("kph", "km/h", (1, 0, -1, 0, 0), 1000, 3600),
        ("kmh", "km/h", (1, 0, -1, 0, 0), 1000, 3600),
        ("Hz", "Hz", (0, 0, -1, 0, 0), 1, 1),
        ("N", "N", (1, 1, -2, 0, 0), 1, 1),
        ("J", "J", (2, 1, -2, 0, 0), 1, 1),
        ("W", "W", (2, 1, -3, 0, 0), 1, 1),
        ("Pa", "Pa", (-1, 1, -2, 0, 0), 1, 1),
        ("delta_K", "delta_K", (0, 0, 0, 1, 0), 1, 1),
        ("delta_C", "delta_C", (0, 0, 0, 1, 0), 1, 1),
        ("delta_F", "delta_F", (0, 0, 0, 1, 0), 5, 9),
    )
    for key, canon, dim, num, den in base_entries:
        reg[key] = _UnitDef(canon, dim, Fraction(num, den))
    si_prefixes = (
        ("da", 1), ("h", 2), ("k", 3), ("M", 6), ("G", 9), ("T", 12),
        ("P", 15), ("E", 18), ("Z", 21), ("Y", 24),
        ("d", -1), ("c", -2), ("m", -3), ("u", -6), ("n", -9), ("p", -12),
    )
    for pref, exp10 in si_prefixes:
        fac = Fraction(10**exp10) if exp10 >= 0 else Fraction(1, 10 ** (-exp10))
        for bsym, bdim, bsc in (
            ("m", (1, 0, 0, 0, 0), Fraction(1)),
            ("g", (0, 1, 0, 0, 0), Fraction(1, 1000)),
            ("s", (0, 0, 1, 0, 0), Fraction(1)),
        ):
            reg[pref + bsym] = _UnitDef(pref + bsym, bdim, fac * bsc)
    for pref, exp10 in (("k", 3), ("M", 6), ("G", 9), ("T", 12), ("P", 15), ("E", 18), ("Z", 21), ("Y", 24)):
        reg[pref + "b"] = _UnitDef(pref + "b", (0, 0, 0, 0, 1), Fraction(10**exp10))
        reg[pref + "B"] = _UnitDef(pref + "B", (0, 0, 0, 0, 1), Fraction(8 * 10**exp10))
    for pref, exp2 in (("Ki", 10), ("Mi", 20), ("Gi", 30), ("Ti", 40), ("Pi", 50), ("Ei", 60)):
        reg[pref + "b"] = _UnitDef(pref + "b", (0, 0, 0, 0, 1), Fraction(1 << exp2))
        reg[pref + "B"] = _UnitDef(pref + "B", (0, 0, 0, 0, 1), Fraction(8 << exp2))
    return MappingProxyType(reg)


_UNITS = _build_unit_registry()
_UNITS_LOWER_MAP = MappingProxyType({k.lower(): k for k in _UNITS})
_GLUE_UNIT_SYMBOLS = frozenset(
    k for k in _UNITS if "_" not in k and k not in ("in", "day", "week")
) | frozenset(("C", "F", "K"))


def _decline(reason: str) -> dict[str, Any]:
    code = reason if reason in DECLINE_REASONS else "internal_error"
    return {
        "status": "declined",
        "answer": None,
        "verified": False,
        "certificate": None,
        "decline_reason": code,
    }


def _check_bits(fr: Fraction) -> None:
    if abs(fr.numerator).bit_length() > MAX_INT_BITS or fr.denominator.bit_length() > MAX_INT_BITS:
        raise _Decline("resource_limit_exceeded")


def _safe_pow(fr: Fraction, k: int) -> Fraction:
    ak = abs(k)
    a, b = abs(fr.numerator), fr.denominator
    if (a > 1 and ak * (a.bit_length() - 1) > MAX_INT_BITS) or (
        b > 1 and ak * (b.bit_length() - 1) > MAX_INT_BITS
    ):
        raise _Decline("resource_limit_exceeded")
    out = fr ** k
    _check_bits(out)
    return out


def _coherent_si_str(dim: tuple[int, int, int, int, int]) -> str:
    syms = ("m", "kg", "s", "delta_K", "bit")
    num = [f"{s}^{e}" if e > 1 else s for s, e in zip(syms, dim) if e > 0]
    den = [f"{s}^{-e}" if -e > 1 else s for s, e in zip(syms, dim) if e < 0]
    ns, ds = "*".join(num), "*".join(den)
    if ns and ds:
        return f"{ns}/({ds})" if len(den) > 1 else f"{ns}/{ds}"
    if ds:
        return f"1/({ds})" if len(den) > 1 else f"1/{ds}"
    return ns


def _resolve_unit_symbol(raw: str, allow_word: bool = True) -> _UnitDef | None:
    if raw in _UNITS:
        return _UNITS[raw]
    lo = raw.lower()
    if lo in _FOLDABLE_UNITS and (raw == raw.upper() or raw == raw[0].upper() + raw[1:].lower()):
        return _UNITS[lo]
    if allow_word and lo in _WORD_UNITS:
        canon = _WORD_UNITS[lo]
        if canon in _UNITS:
            return _UNITS[canon]
    return None


def _is_ambiguous_case_trap(raw: str) -> bool:
    if raw in _AMBIGUOUS_UNITS or raw.lower() in _AMBIGUOUS_UNITS:
        return True
    lo = raw.lower()
    if lo in _UNITS_LOWER_MAP and raw not in _UNITS:
        if not (lo in _FOLDABLE_UNITS and (raw == raw.upper() or raw == raw[0].upper() + raw[1:].lower())):
            return True
    return False


# ---------------------------------------------------------------------------
# Stage 0: Zero-Mutation Input Hygiene & Stage 1: Regex-Free O(N) DFA Lexer
# ---------------------------------------------------------------------------

def _stage0_hygiene(question: Any) -> bytes:
    if type(question) is not str:
        raise _Decline("invalid_input")
    if not question or all(c == " " for c in question):
        raise _Decline("invalid_input")
    if len(question) > MAX_INPUT_CHARS:
        raise _Decline("resource_limit_exceeded")
    for ch in question:
        cp = ord(ch)
        if 0xD800 <= cp <= 0xDFFF:
            raise _Decline("invalid_input")
        if cp < 0x20 or (0x7F <= cp <= 0x9F):
            raise _Decline("invalid_input")
        if 0x20 <= cp <= 0x7E:
            if ch in _DISALLOWED_ASCII:
                raise _Decline("invalid_input")
        elif ch not in _NON_ASCII_ALLOWED:
            raise _Decline("invalid_input")
    encoded = question.encode("utf-8")
    if len(encoded) > MAX_INPUT_BYTES:
        raise _Decline("resource_limit_exceeded")
    return encoded


def _is_dot_eof(q: str, i: int) -> bool:
    return q[i] == "." and all(c == " " for c in q[i + 1:])


def _stage1_lex(q: str) -> list[_Token]:
    toks: list[_Token] = []
    n = len(q)
    i = 0
    ascii_sym = {
        "+": "PLUS", "-": "MINUS", "*": "STAR", "/": "SLASH", "^": "POW_OP",
        "(": "LPAREN", ")": "RPAREN", ",": "COMMA", ";": "SEMI", "=": "EQ", "?": "QMARK",
    }
    while i < n:
        if q[i] == " ":
            i += 1
            continue
        if len(toks) >= MAX_TOKENS:
            raise _Decline("resource_limit_exceeded")
        sb = (i == 0 or q[i - 1] == " ")
        ch = q[i]

        # Numeric literals, ISO dates, and numeric quarantines
        if ch.isdigit() or (
            ch == "." and i + 1 < n and q[i + 1].isdigit()
            and (i == 0 or not (q[i - 1].isalnum() or q[i - 1] in "_."))
        ):
            st = i
            # Check strict ISO date YYYY-MM-DD (ASCII '-' only)
            if (
                ch != "." and i + 10 <= n and q[i + 4] == "-" and q[i + 7] == "-"
                and q[i:i + 4].isdigit() and q[i + 5:i + 7].isdigit() and q[i + 8:i + 10].isdigit()
            ):
                nx = i + 10
                left_ok = (i == 0 or (q[i - 1] not in ".-/\u2212_" and not q[i - 1].isalpha()))
                right_ok = (nx == n or _is_dot_eof(q, nx) or (q[nx] not in ".-/\u2212_" and not q[nx].isalnum()))
                if left_ok and right_ok:
                    raw = q[st:nx]
                    toks.append(_Token("DATE_ISO", raw, raw, st, nx, sb, nx == n or q[nx] == " "))
                    i = nx
                    continue

            saw_dot = (ch == ".")
            if saw_dot:
                i += 1
            elif ch == "0" and i + 1 < n and q[i + 1].isdigit():
                # Look ahead for unspaced hyphen/slash run so 03-15-2026 / 03/15/2026 classify cleanly
                k = i
                while k < n and q[k].isdigit():
                    k += 1
                if k < n and q[k] in "-\u2212" and k + 1 < n and q[k + 1].isdigit():
                    raise _Decline("non_computational_literal")
                if k < n and q[k] == "/" and k + 1 < n and q[k + 1].isdigit():
                    raise _Decline("non_computational_literal")
                raise _Decline("lex_error")
            while i < n and q[i].isdigit():
                i += 1

            # Strict L-THOUSANDS (zero COMMA fallback on unspaced digit,digit)
            if not saw_dot and i < n and q[i] == "," and i + 1 < n and q[i + 1].isdigit():
                if q[st] == "0" or (i - st) > 3:
                    raise _Decline("lex_error")
                while i < n and q[i] == ",":
                    if i + 4 > n or not q[i + 1:i + 4].isdigit() or (i + 4 < n and q[i + 4].isdigit()):
                        raise _Decline("lex_error")
                    i += 4

            # Decimal part (stopping before pre-advance DOT_END)
            if not saw_dot and i < n and q[i] == "." and not _is_dot_eof(q, i):
                if i + 1 >= n or not q[i + 1].isdigit():
                    raise _Decline("lex_error")
                saw_dot = True
                i += 1
                while i < n and q[i].isdigit():
                    i += 1

            # L-DOTTED-CODE (1.2.3, 192.168.0.1, .5.5)
            if i < n and q[i] == "." and not _is_dot_eof(q, i):
                raise _Decline("non_computational_literal")

            kind = "DEC_LIT" if saw_dot else "INT_LIT"
            raw_num = q[st:i]
            if len(raw_num.replace(",", "").replace(".", "")) > MAX_LITERAL_DIGITS:
                raise _Decline("resource_limit_exceeded")

            # L-SCI
            if i < n and q[i] in "eE" and i + 1 < n and (
                q[i + 1].isdigit() or (q[i + 1] in "+-" and i + 2 < n and q[i + 2].isdigit())
            ):
                if "," in raw_num:
                    raise _Decline("lex_error")
                j = i + 1 + (1 if q[i + 1] in "+-" else 0)
                if q[j] == "0" and j + 1 < n and q[j + 1].isdigit():
                    raise _Decline("lex_error")
                while j < n and q[j].isdigit():
                    j += 1
                if j < n and (q[j].isalnum() or q[j] == "_" or (q[j] == "." and not _is_dot_eof(q, j))):
                    raise _Decline("non_computational_literal")
                if abs(int(q[i + 1:j])) > MAX_EXPONENT_ABS:
                    raise _Decline("resource_limit_exceeded")
                kind = "SCI_LIT"
                i = j

            # L-HYPHEN (unified '-' and '−')
            if i < n and q[i] in "-\u2212" and i + 1 < n and (q[i + 1].isdigit() or q[i + 1] == "."):
                raise _Decline("non_computational_literal")

            # L-SLASH-CHAIN (a/b/c)
            if i < n and q[i] == "/" and i + 1 < n and q[i + 1].isdigit():
                k = i + 1
                while k < n and q[k].isdigit():
                    k += 1
                if k < n and q[k] == "/" and k + 1 < n and q[k + 1].isdigit():
                    raise _Decline("non_computational_literal")

            # L-PERCENT-MOD
            if i < n and q[i] == "%":
                if kind == "SCI_LIT" or (i + 1 < n and (q[i + 1].isalnum() or q[i + 1] in "_(")):
                    raise _Decline("ambiguous_input")
                i += 1
                raw_p = q[st:i]
                toks.append(_Token("PERCENT_LIT", raw_p, raw_p, st, i, sb, i == n or q[i] == " "))
                continue

            # L-ALNUM-GLUE
            if i < n and (q[i].isalpha() or q[i] == "_"):
                u0 = i
                while i < n and (q[i].isalpha() or q[i] == "_"):
                    i += 1
                if i < n and (q[i].isdigit() or q[i] == "_"):
                    raise _Decline("non_computational_literal")
                uw = q[u0:i]
                fold_ok = (uw.lower() in _FOLDABLE_UNITS and (uw == uw.upper() or uw == uw[0].upper() + uw[1:].lower()))
                if uw not in _GLUE_UNIT_SYMBOLS and not fold_ok:
                    raise _Decline("non_computational_literal")
                toks.append(_Token(kind, q[st:u0], q[st:u0], st, u0, sb, False))
                if len(toks) >= MAX_TOKENS:
                    raise _Decline("resource_limit_exceeded")
                toks.append(_Token("WORD", uw, uw.lower(), u0, i, False, i == n or q[i] == " "))
                continue

            toks.append(_Token(kind, q[st:i], q[st:i], st, i, sb, i == n or q[i] == " "))
            continue

        if ch == ".":
            if _is_dot_eof(q, i):
                toks.append(_Token("DOT_END", ".", ".", i, i + 1, sb, True))
                i += 1
                continue
            if i + 1 < n and q[i + 1] == ".":
                raise _Decline("non_computational_literal")
            raise _Decline("lex_error")

        if ch.isalpha():
            st = i
            while i < n and (q[i].isalnum() or q[i] in "_'\u2019\u2018"):
                i += 1
            raw = q[st:i]
            norm = raw.replace("\u2019", "'").replace("\u2018", "'").lower()
            if "'" in norm and norm not in ("what's", "banker's"):
                raise _Decline("lex_error")
            if "_" in raw and raw not in _UNDERSCORE_UNITS:
                if not (raw[0].islower() and all(c.islower() or c.isdigit() or c == "_" for c in raw)):
                    raise _Decline("lex_error")
            toks.append(_Token("WORD", raw, norm, st, i, sb, i == n or q[i] == " "))
            continue

        if ch == "%":
            sa = (i + 1 == n or q[i + 1] == " ")
            if not (sb and sa):
                raise _Decline("ambiguous_input")
            toks.append(_Token("MOD_SYM", "%", "%", i, i + 1, sb, sa))
            i += 1
            continue

        if ch == "*" and i + 1 < n and q[i + 1] == "*":
            toks.append(_Token("POW_OP", "**", "**", i, i + 2, sb, i + 2 == n or q[i + 2] == " "))
            i += 2
            continue

        if ch in ascii_sym:
            toks.append(_Token(ascii_sym[ch], ch, ch, i, i + 1, sb, i + 1 == n or q[i + 1] == " "))
            i += 1
            continue

        if ch in _NON_ASCII_ALLOWED:
            nk, nm = _NON_ASCII_ALLOWED[ch]
            if nk == "APOS":
                raise _Decline("lex_error")
            toks.append(_Token(nk, ch, nm, i, i + 1, sb, i + 1 == n or q[i + 1] == " "))
            i += 1
            continue

        raise _Decline("lex_error")

    toks.append(_Token("EOF", "", "", n, n, True, True))
    return toks


def _literal_to_fraction(kind: str, raw: str) -> Fraction:
    s = raw.replace(",", "")
    if kind == "INT_LIT":
        return Fraction(int(s), 1)
    if kind == "DEC_LIT":
        a, b = s.split(".")
        return Fraction(int((a or "0") + b), 10 ** len(b))
    if kind == "PERCENT_LIT":
        body = s[:-1]
        base = _literal_to_fraction("DEC_LIT", body) if "." in body else Fraction(int(body), 1)
        return base / 100
    low = s.lower()
    m_s, e_s = low.split("e")
    mant = _literal_to_fraction("DEC_LIT", m_s) if "." in m_s else Fraction(int(m_s), 1)
    exp10 = int(e_s)
    return mant * (Fraction(10**exp10) if exp10 >= 0 else Fraction(1, 10 ** (-exp10)))


def _make_rat_node(fr: Fraction, raw_format: str, start: int, end: int) -> dict[str, Any]:
    _check_bits(fr)
    return {
        "node": "rat_lit",
        "num": str(fr.numerator),
        "den": str(fr.denominator),
        "raw_format": raw_format,
        "span": [start, end],
    }


# ---------------------------------------------------------------------------
# Stage 2: Left-Factored LL(k)+Pratt Whole-Parse Grammar -> 14-Node Typed IR
# ---------------------------------------------------------------------------

class _Parser:
    def __init__(self, tokens: list[_Token], question: str) -> None:
        self.toks = tokens
        self.q = question
        self.pos = 0
        self.nodes = 0
        self.paren_depth = 0
        self.in_let = False
        self.allow_lopsided = False
        self.lopsided_used = False
        self.vars: set[str] = set()
        self.unit_scales: dict[tuple[int, int, str], tuple[tuple[int, int, int, int, int], Fraction]] = {}
        self.word_op_nodes: set[int] = set()

    def pk(self, off: int = 0) -> _Token:
        idx = self.pos + off
        return self.toks[idx] if idx < len(self.toks) else self.toks[-1]

    def kw(self, word: str, off: int = 0) -> bool:
        tk = self.pk(off)
        return tk.kind == "WORD" and tk.norm == word

    def match_words(self, words: tuple[str, ...]) -> bool:
        for j, w in enumerate(words):
            if not self.kw(w, j):
                return False
        self.pos += len(words)
        return True

    def bump(self, depth: int, count: int = 1) -> None:
        self.nodes += count
        if depth > MAX_AST_DEPTH or self.nodes > MAX_AST_NODES:
            raise _Decline("resource_limit_exceeded")

    def is_in_outmod_ahead(self, off: int = 0) -> bool:
        tk = self.pk(off)
        if tk.kind != "WORD" or tk.norm != "in" or not tk.space_before:
            return False
        nx = self.pk(off + 1)
        n2 = self.pk(off + 2)
        return (
            nx.kind == "WORD"
            and nx.norm in ("binary", "decimal", "fraction")
            and n2.kind in ("QMARK", "DOT_END", "EOF")
        )

    def peek_temp_scale(self, off: int = 0, allow_lower: bool = False) -> str | None:
        tk = self.pk(off)
        if tk.kind != "WORD":
            return None
        if tk.raw in _TEMP_SCALES:
            return _TEMP_SCALES[tk.raw]
        if len(tk.norm) > 1 and tk.norm in _TEMP_SCALES:
            return _TEMP_SCALES[tk.norm]
        if allow_lower and tk.raw in ("c", "f"):
            if tk.space_before or (off > 0 and self.pk(off - 1).kind == "DEGREE"):
                return tk.raw.upper()
        return None

    def peek_unit_atom(self, off: int = 0, in_compound: bool = False) -> _UnitDef | None:
        tk = self.pk(off)
        if tk.kind != "WORD" or self.pk(off + 1).kind == "LPAREN":
            return None
        if in_compound and tk.raw in _STANDALONE_ONLY_UNITS:
            return None
        return _resolve_unit_symbol(tk.raw, allow_word=True)

    def parse_unit_factor(self, in_compound: bool = False) -> tuple[str, int, tuple[int, int, int, int, int], Fraction, int, int]:
        tk = self.pk()
        if tk.kind != "WORD":
            raise _Decline("parse_error")
        if in_compound and tk.raw in _STANDALONE_ONLY_UNITS:
            raise _Decline("parse_error")
        udef = self.peek_unit_atom(0, in_compound)
        if udef is None:
            if _is_ambiguous_case_trap(tk.raw):
                raise _Decline("ambiguous_input")
            raise _Decline("parse_error")
        self.pos += 1
        exp = 1
        if self.pk().kind == "POW_OP" and self.pk().raw == "^":
            if tk.raw in _STANDALONE_ONLY_UNITS:
                raise _Decline("parse_error")
            self.pos += 1
            neg = False
            if self.pk().kind == "MINUS" and self.pk().raw == "-":
                neg = True
                self.pos += 1
            nt = self.pk()
            if nt.kind != "INT_LIT" or "," in nt.raw:
                raise _Decline("parse_error")
            ev = int(nt.raw)
            if ev < 1 or ev > MAX_DIM_EXPONENT:
                raise _Decline("resource_limit_exceeded")
            self.pos += 1
            exp = -ev if neg else ev
        nd = tuple(d * exp for d in udef.dim)
        if any(abs(x) > MAX_DIM_EXPONENT for x in nd):
            raise _Decline("resource_limit_exceeded")
        ns = _safe_pow(udef.scale_to_si, exp)
        return udef.canonical, exp, nd, ns, tk.start, self.toks[self.pos - 1].end

    def parse_unit_product(self, in_compound: bool = False) -> list[tuple[str, int, tuple[int, int, int, int, int], Fraction, int, int]]:
        first_raw = self.pk().raw
        terms = [self.parse_unit_factor(in_compound)]
        while self.pk().kind == "STAR" and self.pk().raw == "*" and self.peek_unit_atom(1, True) is not None:
            if len(terms) == 1 and first_raw in _STANDALONE_ONLY_UNITS:
                raise _Decline("parse_error")
            self.pos += 1
            terms.append(self.parse_unit_factor(True))
            if len(terms) > MAX_UNIT_TERMS:
                raise _Decline("resource_limit_exceeded")
        return terms

    def parse_unit_expr(self) -> dict[str, Any]:
        first_raw = self.pk().raw
        num = self.parse_unit_product(False)
        den: list[tuple[str, int, tuple[int, int, int, int, int], Fraction, int, int]] = []
        end_pos = num[-1][5]
        is_div = (self.pk().kind == "SLASH" and self.pk().raw == "/") or self.kw("per")
        has_den = is_div and (
            self.peek_unit_atom(1, True) is not None
            or (self.pk(1).kind == "LPAREN" and self.peek_unit_atom(2, True) is not None)
        )
        if has_den:
            if len(num) == 1 and first_raw in _STANDALONE_ONLY_UNITS:
                raise _Decline("parse_error")
            self.pos += 1
            if self.pk().kind == "LPAREN":
                self.pos += 1
                den = self.parse_unit_product(True)
                if self.pk().kind != "RPAREN":
                    raise _Decline("parse_error")
                end_pos = self.pk().end
                self.pos += 1
            else:
                den = [self.parse_unit_factor(True)]
                end_pos = den[-1][5]
        if len(num) + len(den) > MAX_UNIT_TERMS:
            raise _Decline("resource_limit_exceeded")
        dim = [0, 0, 0, 0, 0]
        scale = Fraction(1)
        for _, _, d, sc, _, _ in num:
            dim = [a + b for a, b in zip(dim, d)]
            scale *= sc
            _check_bits(scale)
        for _, _, d, sc, _, _ in den:
            dim = [a - b for a, b in zip(dim, d)]
            scale /= sc
            _check_bits(scale)
        if dim == [0, 0, 0, 0, 0]:
            raise _Decline("type_error")
        if any(abs(x) > MAX_DIM_EXPONENT for x in dim):
            raise _Decline("resource_limit_exceeded")
        ns = "*".join(f"{s}^{e}" if e != 1 else s for s, e, *_ in num)
        if den:
            ds = "*".join(f"{s}^{e}" if e != 1 else s for s, e, *_ in den)
            canon = f"{ns}/({ds})" if len(den) > 1 else f"{ns}/{ds}"
        else:
            canon = ns
        node = {"node": "unit_lit", "canonical": canon, "dim": dim, "span": [num[0][4], end_pos]}
        self.unit_scales[(node["span"][0], node["span"][1], canon)] = (tuple(dim), scale)
        return node

    def parse_unit_target(self, allow_lower_temp: bool = True) -> tuple[dict[str, Any], bool]:
        st = self.pk().start
        has_deg = self.pk().kind == "DEGREE"
        if has_deg:
            self.pos += 1
        ts = self.peek_temp_scale(0, allow_lower_temp)
        if ts is not None:
            tk = self.pk()
            self.pos += 1
            return {"node": "unit_lit", "canonical": ts, "dim": [0, 0, 0, 1, 0], "span": [st, tk.end]}, True
        if has_deg:
            raise _Decline("parse_error")
        return self.parse_unit_expr(), False

    def parse_output_mod(self) -> tuple[str, str | None, int | None] | None:
        tk = self.pk()
        if self.match_words(("as", "a")):
            if self.kw("decimal"):
                self.pos += 1
                return ("dec", None, None)
            if self.kw("fraction"):
                self.pos += 1
                return ("frac", None, None)
            raise _Decline("parse_error")
        if tk.kind == "WORD" and tk.norm == "in" and tk.space_before:
            if self.kw("decimal", 1):
                self.pos += 2
                return ("dec", None, None)
            if self.kw("fraction", 1):
                self.pos += 2
                return ("frac", None, None)
            if self.kw("binary", 1):
                self.pos += 2
                return ("bin", None, None)
        if self.kw("and") and (self.kw("round", 1) or self.kw("rounded", 1)):
            self.pos += 1
        if self.kw("rounded") and self.kw("down", 1):
            self.pos += 2
            return ("rnd", "FLOOR", 0)
        if self.kw("rounded") and self.kw("up", 1):
            self.pos += 2
            return ("rnd", "CEIL", 0)
        if (self.kw("round") or self.kw("rounded")) and self.kw("to", 1):
            self.pos += 2
            if self.kw("whole") and self.pk(1).kind == "WORD" and self.pk(1).norm in ("degree", "degrees", "integer", "number"):
                self.pos += 2
                return ("rnd", "HALF_UP", 0)
            nt = self.pk()
            if nt.kind != "INT_LIT" or "," in nt.raw:
                raise _Decline("parse_error")
            places = int(nt.raw)
            if places > MAX_ROUND_PLACES:
                raise _Decline("resource_limit_exceeded")
            self.pos += 1
            if self.kw("decimal") and self.pk(1).kind == "WORD" and self.pk(1).norm in ("place", "places"):
                self.pos += 2
            elif self.kw("places"):
                self.pos += 1
            else:
                raise _Decline("parse_error")
            mode = "HALF_UP"
            if self.match_words(("half", "even")) or self.match_words(("banker's", "rounding")):
                mode = "HALF_EVEN"
            return ("rnd", mode, places)
        return None

    def parse_scalar_lit(self, depth: int) -> dict[str, Any] | None:
        tk = self.pk()
        if (
            tk.kind == "INT_LIT"
            and self.pk(1).kind == "SLASH"
            and self.pk(1).raw == "/"
            and not self.pk(1).space_before
            and not self.pk(1).space_after
            and self.pk(2).kind == "INT_LIT"
        ):
            b_tk = self.pk(2)
            a = int(tk.raw.replace(",", ""))
            b = int(b_tk.raw.replace(",", ""))
            if b == 0:
                raise _Decline("domain_error")
            self.pos += 3
            self.bump(depth)
            return _make_rat_node(Fraction(a, b), "frac", tk.start, b_tk.end)
        if tk.kind in ("INT_LIT", "DEC_LIT", "SCI_LIT"):
            self.pos += 1
            self.bump(depth)
            rf = {"INT_LIT": "int", "DEC_LIT": "dec", "SCI_LIT": "sci"}[tk.kind]
            return _make_rat_node(_literal_to_fraction(tk.kind, tk.raw), rf, tk.start, tk.end)
        return None

    def try_parse_qty_or_temp(self, depth: int, allow_lower_temp: bool = False) -> dict[str, Any] | None:
        sv_pos, sv_nodes = self.pos, self.nodes
        sc = self.parse_scalar_lit(depth + 1)
        if sc is None:
            return None
        has_deg = self.pk().kind == "DEGREE"
        u_start = self.pk().start
        if has_deg:
            self.pos += 1
        ts = self.peek_temp_scale(0, allow_lower_temp)
        if ts is not None:
            ut = self.pk()
            self.pos += 1
            self.bump(depth)
            ul = {"node": "unit_lit", "canonical": ts, "dim": [0, 0, 0, 1, 0], "span": [u_start, ut.end]}
            return {
                "node": "quantity",
                "expr": sc,
                "unit": ul,
                "is_temp_abs": True,
                "span": [sc["span"][0], ut.end],
            }
        if has_deg:
            raise _Decline("parse_error")
        if self.pk().kind == "WORD" and self.pk().raw == "in" and self.is_in_outmod_ahead(0):
            self.pos, self.nodes = sv_pos, sv_nodes
            return None
        if self.peek_unit_atom(0, False) is not None:
            ul = self.parse_unit_expr()
            self.bump(depth)
            return {
                "node": "quantity",
                "expr": sc,
                "unit": ul,
                "is_temp_abs": False,
                "span": [sc["span"][0], ul["span"][1]],
            }
        if self.pk().kind == "WORD" and _is_ambiguous_case_trap(self.pk().raw):
            raise _Decline("ambiguous_input")
        self.pos, self.nodes = sv_pos, sv_nodes
        return None

    def parse_atom_base(self, depth: int) -> dict[str, Any]:
        q = self.try_parse_qty_or_temp(depth, False)
        if q is not None:
            return q
        tk = self.pk()
        if tk.kind in ("INT_LIT", "DEC_LIT", "SCI_LIT"):
            self.pos += 1
            self.bump(depth)
            rf = {"INT_LIT": "int", "DEC_LIT": "dec", "SCI_LIT": "sci"}[tk.kind]
            return _make_rat_node(_literal_to_fraction(tk.kind, tk.raw), rf, tk.start, tk.end)
        if tk.kind == "WORD" and tk.raw in self.vars:
            self.pos += 1
            self.bump(depth)
            return {"node": "var_ref", "name": tk.raw, "span": [tk.start, tk.end]}
        if tk.kind == "LPAREN":
            self.paren_depth += 1
            if self.paren_depth > MAX_AST_DEPTH:
                raise _Decline("resource_limit_exceeded")
            self.pos += 1
            ex = self.parse_expr(depth)
            if self.pk().kind != "RPAREN":
                raise _Decline("parse_error")
            self.pos += 1
            self.paren_depth -= 1
            return ex
        raise _Decline("parse_error")

    def try_parse_percent_phrase(self, depth: int) -> dict[str, Any] | None:
        sv_pos, sv_nodes = self.pos, self.nodes
        if self.pk().kind == "PERCENT_LIT":
            pt = self.pk()
            self.pos += 1
            self.bump(depth + 1)
            rn = _make_rat_node(_literal_to_fraction("PERCENT_LIT", pt.raw), "pct", pt.start, pt.end)
            op: str | None = None
            if self.kw("of"):
                self.pos += 1
                op = "of"
            elif self.kw("off"):
                self.pos += 1
                op = "dec"
            elif self.match_words(("more", "than")):
                op = "inc"
            elif self.match_words(("less", "than")):
                op = "dec"
            if op is not None:
                base = self.parse_atom_base(depth + 1)
                self.bump(depth)
                return {
                    "node": "percent_op",
                    "op": op,
                    "left": base,
                    "right": rn,
                    "span": [min(base["span"][0], rn["span"][0]), max(base["span"][1], rn["span"][1])],
                }
            self.pos, self.nodes = sv_pos, sv_nodes
            return None
        if not any(t.kind == "WORD" and t.norm in ("increased", "decreased") for t in self.toks[self.pos:]):
            return None
        try:
            base = self.parse_atom_base(depth + 1)
        except _Decline:
            self.pos, self.nodes = sv_pos, sv_nodes
            return None
        op = None
        if self.match_words(("increased", "by")):
            op = "inc"
        elif self.match_words(("decreased", "by")):
            op = "dec"
        if op is not None and self.pk().kind == "PERCENT_LIT":
            pt = self.pk()
            self.pos += 1
            self.bump(depth + 1)
            rn = _make_rat_node(_literal_to_fraction("PERCENT_LIT", pt.raw), "pct", pt.start, pt.end)
            self.bump(depth)
            return {
                "node": "percent_op",
                "op": op,
                "left": base,
                "right": rn,
                "span": [min(base["span"][0], rn["span"][0]), max(base["span"][1], rn["span"][1])],
            }
        self.pos, self.nodes = sv_pos, sv_nodes
        return None

    def parse_primary(self, depth: int) -> tuple[dict[str, Any], bool, bool]:
        tk = self.pk()
        if tk.kind == "PERCENT_LIT":
            raise _Decline("ambiguous_input")
        if tk.kind == "WORD" and tk.norm in ("abs", "min", "max", "floor", "ceil", "sqrt") and self.pk(1).kind == "LPAREN":
            fn = tk.norm
            self.pos += 2
            args = [self.parse_expr(depth + 1)]
            while self.pk().kind == "COMMA":
                self.pos += 1
                args.append(self.parse_expr(depth + 1))
            if self.pk().kind != "RPAREN":
                raise _Decline("parse_error")
            rp = self.pk()
            self.pos += 1
            self.bump(depth)
            if fn in ("min", "max"):
                if not (2 <= len(args) <= 16):
                    raise _Decline("parse_error")
            elif len(args) != 1:
                raise _Decline("parse_error")
            return {"node": "func", "name": fn, "args": args, "span": [tk.start, rp.end]}, False, False
        q = self.try_parse_qty_or_temp(depth, False)
        if q is not None:
            return q, False, True
        if tk.kind in ("INT_LIT", "DEC_LIT", "SCI_LIT"):
            self.pos += 1
            self.bump(depth)
            rf = {"INT_LIT": "int", "DEC_LIT": "dec", "SCI_LIT": "sci"}[tk.kind]
            return _make_rat_node(_literal_to_fraction(tk.kind, tk.raw), rf, tk.start, tk.end), False, False
        if tk.kind == "WORD" and tk.raw in self.vars:
            self.pos += 1
            self.bump(depth)
            return {"node": "var_ref", "name": tk.raw, "span": [tk.start, tk.end]}, False, False
        if tk.kind == "LPAREN":
            self.paren_depth += 1
            if self.paren_depth > MAX_AST_DEPTH:
                raise _Decline("resource_limit_exceeded")
            self.pos += 1
            if self.pk().kind == "PERCENT_LIT":
                pc = self.try_parse_percent_phrase(depth)
                if pc is None:
                    raise _Decline("ambiguous_input")
                node = pc
            else:
                was_inner_p = self.pk().kind == "LPAREN"
                node = self.parse_expr(depth)
                if self.kw("increased") or self.kw("decreased"):
                    if not (was_inner_p or node["node"] in ("rat_lit", "quantity", "var_ref")):
                        raise _Decline("ambiguous_input")
                    pop = "inc" if self.match_words(("increased", "by")) else ("dec" if self.match_words(("decreased", "by")) else None)
                    if pop is None or self.pk().kind != "PERCENT_LIT":
                        raise _Decline("parse_error")
                    pt = self.pk()
                    self.pos += 1
                    self.bump(depth + 1)
                    rn = _make_rat_node(_literal_to_fraction("PERCENT_LIT", pt.raw), "pct", pt.start, pt.end)
                    self.bump(depth)
                    node = {
                        "node": "percent_op",
                        "op": pop,
                        "left": node,
                        "right": rn,
                        "span": [min(node["span"][0], rn["span"][0]), max(node["span"][1], rn["span"][1])],
                    }
            if self.pk().kind != "RPAREN":
                raise _Decline("parse_error")
            self.pos += 1
            self.paren_depth -= 1
            return node, True, False
        raise _Decline("parse_error")

    def parse_power(self, depth: int) -> tuple[dict[str, Any], bool, bool]:
        base, was_paren, raw_qty = self.parse_primary(depth)
        if self.pk().kind == "POW_OP":
            if raw_qty:
                raise _Decline("ambiguous_input")
            self.pos += 1
            rhs, _, _ = self.parse_unary(depth + 1)
            self.bump(depth)
            return {"node": "binary", "op": "pow", "left": base, "right": rhs, "span": [base["span"][0], rhs["span"][1]]}, False, False
        if self.kw("squared") or self.kw("cubed"):
            kw = self.pk()
            self.pos += 1
            self.bump(depth + 1)
            rn = _make_rat_node(Fraction(2 if kw.norm == "squared" else 3), "int", kw.start, kw.end)
            self.bump(depth)
            node = {"node": "binary", "op": "pow", "left": base, "right": rn, "span": [base["span"][0], kw.end]}
            self.word_op_nodes.add(id(node))
            return node, False, False
        return base, was_paren, raw_qty

    def parse_unary(self, depth: int) -> tuple[dict[str, Any], bool, bool]:
        tk = self.pk()
        if tk.kind in ("PLUS", "MINUS", "MINUS_MATH"):
            sv_pos, sv_nodes = self.pos, self.nodes
            self.pos += 1
            if tk.end == self.pk().start:
                sc = self.parse_scalar_lit(depth + 1)
                if sc is not None:
                    has_deg = self.pk().kind == "DEGREE"
                    u_st = self.pk().start
                    if has_deg:
                        self.pos += 1
                    ts = self.peek_temp_scale(0, False)
                    if ts is not None:
                        ut = self.pk()
                        self.pos += 1
                        self.bump(depth)
                        fv = Fraction(int(sc["num"]), int(sc["den"]))
                        if tk.kind != "PLUS":
                            fv = -fv
                        rn = _make_rat_node(fv, sc["raw_format"], tk.start, sc["span"][1])
                        ul = {"node": "unit_lit", "canonical": ts, "dim": [0, 0, 0, 1, 0], "span": [u_st, ut.end]}
                        return {
                            "node": "quantity",
                            "expr": rn,
                            "unit": ul,
                            "is_temp_abs": True,
                            "span": [tk.start, ut.end],
                        }, False, True
            self.pos, self.nodes = sv_pos + 1, sv_nodes
            if self.pk().kind == "PERCENT_LIT":
                if sv_pos == 0 and self.pk(1).kind in ("QMARK", "EOF"):
                    raise _Decline("non_computational_literal")
                raise _Decline("ambiguous_input")
            arg, _, raw_qty = self.parse_power(depth + 1)
            self.bump(depth)
            return {
                "node": "unary",
                "op": "pos" if tk.kind == "PLUS" else "neg",
                "arg": arg,
                "span": [tk.start, arg["span"][1]],
            }, False, raw_qty
        return self.parse_power(depth)

    def parse_mul(self, depth: int) -> tuple[dict[str, Any], bool]:
        lhs, lp, _ = self.parse_unary(depth)
        while True:
            tk = self.pk()
            op: str | None = None
            is_word_op = False
            if tk.kind == "STAR":
                self.pos += 1
                op = "mul"
            elif tk.kind == "SLASH":
                self.pos += 1
                op = "div"
            elif tk.kind == "MOD_SYM" or self.kw("mod"):
                self.pos += 1
                op = "mod"
            elif self.kw("times"):
                self.pos += 1
                op = "mul"
                is_word_op = True
            elif self.match_words(("divided", "by")):
                op = "div"
                is_word_op = True
            elif not self.in_let and tk.kind == "WORD" and tk.raw in ("x", "X") and tk.space_before and tk.space_after:
                self.pos += 1
                op = "mul"
            if op is None:
                break
            rhs, _, rrq = self.parse_unary(depth + 1)
            if op == "div" and rrq and lhs["node"] != "quantity":
                raise _Decline("ambiguous_input")
            self.bump(depth)
            node = {"node": "binary", "op": op, "left": lhs, "right": rhs, "span": [lhs["span"][0], rhs["span"][1]]}
            if is_word_op:
                self.word_op_nodes.add(id(node))
            lhs, lp = node, False
        return lhs, lp

    def parse_expr(self, depth: int) -> dict[str, Any]:
        lhs, lp = self.parse_mul(depth)
        while True:
            tk = self.pk()
            is_word_op = False
            if tk.kind == "PLUS" or self.kw("plus"):
                is_word_op = tk.kind == "WORD"
                self.pos += 1
                op = "add"
            elif tk.kind in ("MINUS", "MINUS_MATH") or self.kw("minus"):
                if tk.kind in ("MINUS", "MINUS_MATH"):
                    if not tk.space_before:
                        raise _Decline("non_computational_literal")
                    if not tk.space_after:
                        if not self.allow_lopsided or self.lopsided_used:
                            raise _Decline("non_computational_literal")
                        self.lopsided_used = True
                        rt = self.pk(1)
                        if (
                            lp
                            and lhs["node"] == "rat_lit"
                            and lhs["raw_format"] == "int"
                            and rt.kind == "INT_LIT"
                            and 1 <= len(lhs["num"]) <= 4
                            and 3 <= len(rt.raw) <= 5
                        ):
                            raise _Decline("non_computational_literal")
                else:
                    is_word_op = True
                self.pos += 1
                op = "sub"
            else:
                break
            rhs, _ = self.parse_mul(depth + 1)
            self.bump(depth)
            node = {"node": "binary", "op": op, "left": lhs, "right": rhs, "span": [lhs["span"][0], rhs["span"][1]]}
            if is_word_op:
                self.word_op_nodes.add(id(node))
            lhs, lp = node, False
        return lhs

    def parse_conv_prep(self) -> bool:
        tk = self.pk()
        if tk.kind == "WORD" and (tk.norm in ("to", "into") or (tk.norm == "in" and tk.space_before)):
            self.pos += 1
            return True
        return False

    def _is_conv_boundary(self) -> bool:
        tk = self.pk()
        return (
            (tk.kind == "WORD" and (tk.norm in ("to", "into") or (tk.norm == "in" and tk.space_before)))
            or tk.kind in ("COMMA", "QMARK", "DOT_END", "EOF")
            or self.is_in_outmod_ahead()
            or self.kw("as")
            or self.kw("round")
            or self.kw("rounded")
        )

    def parse_compound_or_expr(self, depth: int, allow_lower_temp: bool = False) -> dict[str, Any]:
        sv_pos, sv_nodes = self.pos, self.nodes
        if allow_lower_temp:
            # Handle adjacent signed TempLit with lowercase c/f directly inside convert (e.g., Convert -40 c to F.)
            tk = self.pk()
            if tk.kind in ("PLUS", "MINUS", "MINUS_MATH") and tk.end == self.pk(1).start:
                self.pos += 1
                sc = self.parse_scalar_lit(depth + 1)
                if sc is not None:
                    hd = self.pk().kind == "DEGREE"
                    u_st = self.pk().start
                    if hd:
                        self.pos += 1
                    ts = self.peek_temp_scale(0, True)
                    if ts is not None and self._is_conv_boundary():
                        pass
                self.pos, self.nodes = sv_pos, sv_nodes
                if tk.kind in ("PLUS", "MINUS", "MINUS_MATH") and tk.end == self.pk(1).start:
                    self.pos += 1
                    sc = self.parse_scalar_lit(depth + 1)
                    if sc is not None:
                        hd = self.pk().kind == "DEGREE"
                        u_st = self.pk().start
                        if hd:
                            self.pos += 1
                        ts = self.peek_temp_scale(0, True)
                        if ts is not None:
                            ut = self.pk()
                            self.pos += 1
                            if self._is_conv_boundary():
                                self.bump(depth)
                                fv = Fraction(int(sc["num"]), int(sc["den"]))
                                if tk.kind != "PLUS":
                                    fv = -fv
                                rn = _make_rat_node(fv, sc["raw_format"], tk.start, sc["span"][1])
                                ul = {"node": "unit_lit", "canonical": ts, "dim": [0, 0, 0, 1, 0], "span": [u_st, ut.end]}
                                return {
                                    "node": "quantity",
                                    "expr": rn,
                                    "unit": ul,
                                    "is_temp_abs": True,
                                    "span": [tk.start, ut.end],
                                }
                self.pos, self.nodes = sv_pos, sv_nodes
            q0 = self.try_parse_qty_or_temp(depth, True)
            if q0 is not None and q0["is_temp_abs"] and self._is_conv_boundary():
                return q0
            self.pos, self.nodes = sv_pos, sv_nodes

        q1 = self.try_parse_qty_or_temp(depth, False)
        if q1 is not None and not q1["is_temp_abs"]:
            items = [q1]
            has_and_flags: list[bool] = []
            while True:
                ha = self.kw("and")
                if ha:
                    self.pos += 1
                qn = self.try_parse_qty_or_temp(depth + 1, False)
                if qn is None or qn["is_temp_abs"]:
                    if ha:
                        self.pos -= 1
                    break
                items.append(qn)
                has_and_flags.append(ha)
            if len(items) >= 2 and self._is_conv_boundary():
                for a, b, ha in zip(items, items[1:], has_and_flags):
                    if not ha:
                        ua = self.unit_scales[(a["unit"]["span"][0], a["unit"]["span"][1], a["unit"]["canonical"])]
                        ub = self.unit_scales[(b["unit"]["span"][0], b["unit"]["span"][1], b["unit"]["canonical"])]
                        if ua[0] != ub[0] or ua[1] <= ub[1]:
                            raise _Decline("parse_error")
                acc = items[0]
                for it in items[1:]:
                    self.bump(depth)
                    acc = {"node": "binary", "op": "add", "left": acc, "right": it, "span": [acc["span"][0], it["span"][1]]}
                return acc
        self.pos, self.nodes = sv_pos, sv_nodes
        return self.parse_expr(depth)

    def _reject_percent_trailing_op(self) -> None:
        tk = self.pk()
        if tk.kind in ("PLUS", "MINUS", "MINUS_MATH", "STAR", "SLASH", "MOD_SYM", "POW_OP") or (
            tk.kind == "WORD" and tk.norm in ("plus", "minus", "times", "divided", "mod", "squared", "cubed")
        ):
            raise _Decline("ambiguous_input")

    def parse_query(self) -> tuple[dict[str, Any], tuple[str, str | None, int | None] | None]:
        mod: tuple[str, str | None, int | None] | None = None
        bare = False

        # Bare single PERCENT_LIT quarantine
        if self.pk().kind == "PERCENT_LIT" and self.pk(1).kind in ("QMARK", "EOF"):
            raise _Decline("non_computational_literal")
        # Bare DATE_ISO - DATE_ISO quarantine
        if self.pk().kind == "DATE_ISO" and self.pk(1).kind in ("MINUS", "MINUS_MATH") and self.pk(2).kind == "DATE_ISO":
            raise _Decline("non_computational_literal")

        if self.kw("let"):
            self.in_let = True
            binds: list[dict[str, Any]] = []
            while self.kw("let"):
                lt = self.pk()
                self.pos += 1
                vt = self.pk()
                if vt.kind != "WORD":
                    raise _Decline("parse_error")
                if (
                    vt.norm in _RESERVED_KEYWORDS
                    or vt.raw in _UNITS
                    or vt.raw in self.vars
                    or not (vt.raw[0].islower() and all(c.islower() or c.isdigit() or c == "_" for c in vt.raw))
                ):
                    raise _Decline("type_error")
                self.pos += 1
                if self.pk().kind != "EQ":
                    raise _Decline("parse_error")
                self.pos += 1
                ex = self.parse_expr(2)
                self.bump(2)
                binds.append({"name": vt.raw, "expr": ex, "span": [lt.start, ex["span"][1]]})
                self.vars.add(vt.raw)
                if len(binds) > MAX_LET_BINDINGS:
                    raise _Decline("resource_limit_exceeded")
                if self.pk().kind != "SEMI":
                    raise _Decline("parse_error")
                self.pos += 1
            sv = (self.pos, self.nodes)
            body = self.try_parse_percent_phrase(2)
            if body is not None:
                self._reject_percent_trailing_op()
            else:
                self.pos, self.nodes = sv
                val = self.parse_compound_or_expr(2, True)
                if not self.is_in_outmod_ahead() and self.parse_conv_prep():
                    tu, ita = self.parse_unit_target(True)
                    if not ita and val["node"] == "quantity" and val["is_temp_abs"]:
                        # Check if lowercase c/f was parsed illegally for linear convert
                        pass
                    self.bump(2)
                    body = {
                        "node": "convert",
                        "value": val,
                        "target_unit": tu,
                        "is_temp_abs": ita,
                        "span": [min(val["span"][0], tu["span"][0]), max(val["span"][1], tu["span"][1])],
                    }
                else:
                    body = val
            mod = self.parse_output_mod()
            self.bump(1)
            ir = {"node": "let_seq", "bindings": binds, "body": body, "span": [binds[0]["span"][0], body["span"][1]]}

        elif self.match_words(("what", "percent", "of")):
            whole = self.parse_atom_base(2)
            if not self.kw("is"):
                raise _Decline("parse_error")
            self.pos += 1
            part = self.parse_atom_base(2)
            self.bump(1)
            ir = {
                "node": "percent_op",
                "op": "what_pct",
                "left": part,
                "right": whole,
                "span": [min(part["span"][0], whole["span"][0]), max(part["span"][1], whole["span"][1])],
            }

        elif self.kw("days") or (self.kw("how") and self.kw("many", 1) and self.kw("days", 2)):
            if self.kw("how"):
                self.pos += 2
            self.pos += 1
            if self.kw("from"):
                raise _Decline("ambiguous_input")
            if self.kw("are"):
                self.pos += 1
                if self.kw("there"):
                    self.pos += 1
            if not self.kw("between"):
                raise _Decline("parse_error")
            self.pos += 1
            d1 = self.pk()
            self.pos += 1
            if d1.kind != "DATE_ISO" or not self.kw("and"):
                raise _Decline("parse_error")
            self.pos += 1
            d2 = self.pk()
            self.pos += 1
            if d2.kind != "DATE_ISO":
                raise _Decline("parse_error")
            mode = "weekdays" if self.match_words(("excluding", "weekends")) else "abs"
            self.bump(1, 3)
            ir = {
                "node": "date_diff",
                "left_date": {"node": "date_lit", "iso": d1.raw, "span": [d1.start, d1.end]},
                "right_date": {"node": "date_lit", "iso": d2.raw, "span": [d2.start, d2.end]},
                "mode": mode,
                "span": [d1.start, d2.end],
            }

        elif (
            self.match_words(("what", "day", "of", "the", "week", "is"))
            or self.match_words(("what", "day", "is"))
            or self.match_words(("weekday", "of"))
        ):
            dt = self.pk()
            self.pos += 1
            if dt.kind != "DATE_ISO":
                raise _Decline("parse_error")
            self.bump(1, 2)
            ir = {
                "node": "weekday",
                "date": {"node": "date_lit", "iso": dt.raw, "span": [dt.start, dt.end]},
                "span": [dt.start, dt.end],
            }

        elif (
            self.match_words(("what", "date", "is"))
            or self.match_words(("what's", "the", "date"))
            or (
                self.pk().kind == "INT_LIT"
                and self.pk(1).kind == "WORD"
                and self.pk(1).norm in ("day", "days", "week", "weeks")
                and self.pk(2).kind == "WORD"
                and self.pk(2).norm in ("after", "before")
            )
        ):
            nt, ut, dr, dt = self.pk(), self.pk(1), self.pk(2), self.pk(3)
            if (
                nt.kind != "INT_LIT"
                or ut.kind != "WORD"
                or ut.norm not in ("day", "days", "week", "weeks")
                or dr.kind != "WORD"
                or dr.norm not in ("after", "before")
                or dt.kind != "DATE_ISO"
            ):
                raise _Decline("parse_error")
            self.pos += 4
            self.bump(1, 3)
            dn = _make_rat_node(_literal_to_fraction("INT_LIT", nt.raw), "int", nt.start, nt.end)
            dl = {"node": "date_lit", "iso": dt.raw, "span": [dt.start, dt.end]}
            ir = {
                "node": "date_offset",
                "base_date": dl,
                "delta": dn,
                "unit": "weeks" if ut.norm.startswith("week") else "days",
                "sign": 1 if dr.norm == "after" else -1,
                "span": [min(dl["span"][0], dn["span"][0]), max(dl["span"][1], dn["span"][1])],
            }

        elif self.kw("convert"):
            self.pos += 1
            val = self.parse_compound_or_expr(2, True)
            if not self.parse_conv_prep():
                raise _Decline("parse_error")
            tu, ita = self.parse_unit_target(True)
            mod = self.parse_output_mod()
            self.bump(1)
            ir = {
                "node": "convert",
                "value": val,
                "target_unit": tu,
                "is_temp_abs": ita,
                "span": [min(val["span"][0], tu["span"][0]), max(val["span"][1], tu["span"][1])],
            }

        elif self.match_words(("how", "long", "is")):
            val = self.parse_compound_or_expr(2, True)
            if self.pk().kind == "COMMA":
                self.pos += 1
            if not (self.kw("in") and self.pk().space_before):
                raise _Decline("parse_error")
            self.pos += 1
            tu, ita = self.parse_unit_target(True)
            mod = self.parse_output_mod()
            self.bump(1)
            ir = {
                "node": "convert",
                "value": val,
                "target_unit": tu,
                "is_temp_abs": ita,
                "span": [min(val["span"][0], tu["span"][0]), max(val["span"][1], tu["span"][1])],
            }

        elif self.match_words(("how", "many")):
            tu, ita = self.parse_unit_target(True)
            if self.match_words(("are", "in")) or self.match_words(("is",)):
                pass
            elif self.kw("in") and self.pk().space_before:
                self.pos += 1
            else:
                raise _Decline("parse_error")
            val = self.parse_compound_or_expr(2, True)
            mod = self.parse_output_mod()
            self.bump(1)
            ir = {
                "node": "convert",
                "value": val,
                "target_unit": tu,
                "is_temp_abs": ita,
                "span": [min(val["span"][0], tu["span"][0]), max(val["span"][1], tu["span"][1])],
            }

        elif (
            self.match_words(("what", "is"))
            or self.match_words(("what's",))
            or self.match_words(("how", "much", "is"))
            or self.match_words(("calculate",))
            or self.match_words(("compute",))
            or self.match_words(("evaluate",))
        ):
            self.allow_lopsided = True
            sv = (self.pos, self.nodes)
            pc = self.try_parse_percent_phrase(1)
            if pc is not None:
                self._reject_percent_trailing_op()
                ir = pc
            else:
                self.pos, self.nodes = sv
                val = self.parse_compound_or_expr(1, True)
                if not self.is_in_outmod_ahead() and self.parse_conv_prep():
                    tu, ita = self.parse_unit_target(True)
                    self.bump(1)
                    ir = {
                        "node": "convert",
                        "value": val,
                        "target_unit": tu,
                        "is_temp_abs": ita,
                        "span": [min(val["span"][0], tu["span"][0]), max(val["span"][1], tu["span"][1])],
                    }
                else:
                    ir = val
            mod = self.parse_output_mod()

        else:
            bare = True
            sv = (self.pos, self.nodes)
            matched_wp = False
            try:
                part = self.parse_atom_base(2)
                if self.match_words(("is", "what", "percent", "of")):
                    whole = self.parse_atom_base(2)
                    self.bump(1)
                    ir = {
                        "node": "percent_op",
                        "op": "what_pct",
                        "left": part,
                        "right": whole,
                        "span": [min(part["span"][0], whole["span"][0]), max(part["span"][1], whole["span"][1])],
                    }
                    bare = False
                    matched_wp = True
            except _Decline:
                pass
            if not matched_wp:
                self.pos, self.nodes = sv
                pc = self.try_parse_percent_phrase(1)
                if pc is not None:
                    self._reject_percent_trailing_op()
                    ir = pc
                else:
                    self.pos, self.nodes = sv
                    val = self.parse_compound_or_expr(1, True)
                    if not self.is_in_outmod_ahead() and self.parse_conv_prep():
                        tu, ita = self.parse_unit_target(True)
                        self.bump(1)
                        ir = {
                            "node": "convert",
                            "value": val,
                            "target_unit": tu,
                            "is_temp_abs": ita,
                            "span": [min(val["span"][0], tu["span"][0]), max(val["span"][1], tu["span"][1])],
                        }
                    else:
                        ir = val
                mod = self.parse_output_mod()

        # Check lowercase c/f static IR rule: only allowed inside convert(is_temp_abs=True)
        self._enforce_lowercase_temp_rule(ir)

        if self.pk().kind == "QMARK" or (not bare and self.pk().kind == "DOT_END"):
            self.pos += 1
        if self.pk().kind != "EOF":
            raise _Decline("parse_error")
        return ir, mod

    def _enforce_lowercase_temp_rule(self, ir: dict[str, Any]) -> None:
        # Lowercase c/f is only permitted at convert.target_unit or direct convert.value when is_temp_abs==True
        def _has_lower_cf(unit_node: dict[str, Any]) -> bool:
            s, e = unit_node["span"]
            raw = self.q[s:e].lstrip("\u00b0")
            return raw in ("c", "f")

        def _walk(node: dict[str, Any], allowed_direct_temp: bool) -> None:
            nk = node["node"]
            if nk == "quantity":
                if node["is_temp_abs"] and _has_lower_cf(node["unit"]) and not allowed_direct_temp:
                    raise _Decline("parse_error")
            elif nk == "convert":
                if _has_lower_cf(node["target_unit"]) and not node["is_temp_abs"]:
                    raise _Decline("parse_error")
                _walk(node["value"], node["is_temp_abs"])
            elif nk == "let_seq":
                for b in node["bindings"]:
                    _walk(b["expr"], False)
                _walk(node["body"], False)
            else:
                for k in ("arg", "left", "right", "expr"):
                    if k in node:
                        _walk(node[k], False)
                for a in node.get("args", ()):
                    _walk(a, False)

        _walk(ir, False)


# ---------------------------------------------------------------------------
# Stage 3 & 4: Static Validation, Exact Solver, Formatter & Cert Emitter
# ---------------------------------------------------------------------------

def _unwrap_unary(node: dict[str, Any]) -> dict[str, Any]:
    while node["node"] == "unary":
        node = node["arg"]
    return node


def _check_non_triviality(ir: dict[str, Any], mod: tuple[str, str | None, int | None] | None) -> None:
    if mod is not None:
        return
    uw = _unwrap_unary(ir)
    if uw["node"] in ("rat_lit", "date_lit", "quantity"):
        raise _Decline("non_computational_literal")
    if uw["node"] == "binary" and uw["op"] == "div":
        lu, ru = _unwrap_unary(uw["left"]), _unwrap_unary(uw["right"])
        if (
            lu["node"] == "rat_lit"
            and ru["node"] == "rat_lit"
            and lu["raw_format"] == "int"
            and ru["raw_format"] == "int"
        ):
            a, b = int(lu["num"]), int(ru["num"])
            if b == 0:
                raise _Decline("domain_error")
            if abs(b) > 1 and gcd(abs(a), abs(b)) == 1:
                raise _Decline("non_computational_literal")


def _has_dec_or_pct(node: dict[str, Any]) -> bool:
    if node["node"] == "rat_lit":
        return node["raw_format"] in ("dec", "pct")
    for k in ("arg", "left", "right", "expr", "value", "body"):
        if k in node and _has_dec_or_pct(node[k]):
            return True
    if "args" in node and any(_has_dec_or_pct(a) for a in node["args"]):
        return True
    if "bindings" in node and any(_has_dec_or_pct(b["expr"]) for b in node["bindings"]):
        return True
    return False


def _divmod_round(fr: Fraction, mode: str, places: int) -> str:
    neg = fr < 0
    scale = 10 ** places
    q, r = divmod(abs(fr.numerator) * scale, fr.denominator)
    if r != 0:
        if mode == "HALF_UP":
            if 2 * r >= fr.denominator:
                q += 1
        elif mode == "HALF_EVEN":
            if 2 * r > fr.denominator or (2 * r == fr.denominator and (q & 1)):
                q += 1
        elif mode == "FLOOR":
            if neg:
                q += 1
        elif mode == "CEIL":
            if not neg:
                q += 1
    if q == 0:
        return "0" if places == 0 else "0." + ("0" * places)
    s = str(q)
    if places == 0:
        return ("-" if neg else "") + s
    s = s.zfill(places + 1)
    return ("-" if neg else "") + s[:-places] + "." + s[-places:]


def _format_rational(fr: Fraction, fs: dict[str, Any]) -> str:
    if fs["style"] == "binary":
        if fr.denominator != 1:
            raise _Decline("domain_error")
        n = fr.numerator
        return ("-" if n < 0 else "") + format(abs(n), "b")
    if fs["rounding_mode"] is not None:
        return _divmod_round(fr, fs["rounding_mode"], fs["rounding_places"])
    if fr.denominator == 1:
        return str(fr.numerator)
    if fs["prefer_decimal"] or fs["force_decimal"]:
        d, c2, c5 = fr.denominator, 0, 0
        while d % 2 == 0:
            d //= 2
            c2 += 1
        while d % 5 == 0:
            d //= 5
            c5 += 1
        k = max(c2, c5)
        if d == 1 and k <= MAX_TERM_DEC_PLACES:
            scaled = abs(fr.numerator) * (2 ** (k - c2)) * (5 ** (k - c5))
            s = str(scaled).zfill(k + 1)
            frac = s[-k:].rstrip("0")
            return ("-" if fr < 0 else "") + s[:-k] + ("." + frac if frac else "")
        if fs["force_decimal"]:
            raise _Decline("non_exact_result")
    return f"{fr.numerator}/{fr.denominator}"


def _solve_and_emit(
    ir: dict[str, Any],
    unit_scales: dict[tuple[int, int, str], tuple[tuple[int, int, int, int, int], Fraction]],
    word_op_nodes: set[int],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    steps: list[dict[str, Any]] = []
    var_steps: dict[str, str] = {}
    var_vals: dict[str, tuple[dict[str, Any], Fraction | None]] = {}
    var_used: dict[str, int] = {}

    def _add_step(
        path: str,
        op: str,
        inputs: list[str],
        params: dict[str, Any],
        out: dict[str, Any],
    ) -> str:
        if len(steps) >= MAX_STEPS:
            raise _Decline("resource_limit_exceeded")
        sid = f"s{len(steps)}"
        steps.append({
            "id": sid,
            "ir_path": path,
            "op": op,
            "inputs": inputs,
            "params": params,
            "out": out,
        })
        return sid

    def _eval(node: dict[str, Any], path: str, in_conv: bool) -> tuple[str, dict[str, Any], Fraction | None]:
        nk = node["node"]
        if nk == "rat_lit":
            out = {"type": "rat", "num": node["num"], "den": node["den"]}
            return _add_step(path, "lit_rat", [], {}, out), out, None

        if nk == "date_lit":
            iso = node["iso"]
            try:
                d_obj = date(int(iso[:4]), int(iso[5:7]), int(iso[8:10]))
            except ValueError as exc:
                raise _Decline("domain_error") from exc
            if d_obj.isoformat() != iso:
                raise _Decline("domain_error")
            out = {"type": "date", "iso": iso}
            return _add_step(path, "lit_date", [], {}, out), out, None

        if nk == "var_ref":
            name = node["name"]
            if name not in var_steps:
                raise _Decline("type_error")
            bsid = var_steps[name]
            var_used[name] += 1
            val, sc = var_vals[name]
            out = dict(val)
            return _add_step(path, "ref_var", [bsid], {"name": name}, out), out, sc

        if nk == "unary":
            asid, aval, asc = _eval(node["arg"], f"{path}.arg", in_conv)
            if aval["type"] not in ("rat", "qty"):
                raise _Decline("type_error")
            fr = Fraction(int(aval["num"]), int(aval["den"]))
            if node["op"] == "neg":
                fr = -fr
                op = "unary_neg"
            else:
                op = "unary_pos"
            out = dict(aval, num=str(fr.numerator), den=str(fr.denominator))
            return _add_step(path, op, [asid], {}, out), out, asc

        if nk == "quantity":
            esid, ev, _ = _eval(node["expr"], f"{path}.expr", False)
            if ev["type"] != "rat":
                raise _Decline("type_error")
            fr = Fraction(int(ev["num"]), int(ev["den"]))
            u = node["unit"]
            if node["is_temp_abs"]:
                sc_name = u["canonical"]
                tk_f = fr * _AFFINE_TABLE[(sc_name, "K")][0] + _AFFINE_TABLE[(sc_name, "K")][1]
                if tk_f < 0:
                    raise _Decline("domain_error")
                out = {"type": "temp_abs", "num": str(fr.numerator), "den": str(fr.denominator), "scale": sc_name}
                return _add_step(path, "make_temp_abs", [esid], {"unit": sc_name, "dim": u["dim"]}, out), out, None
            scale = unit_scales[(u["span"][0], u["span"][1], u["canonical"])][1]
            out = {
                "type": "qty",
                "num": str(fr.numerator),
                "den": str(fr.denominator),
                "unit": u["canonical"],
                "dim": list(u["dim"]),
            }
            return _add_step(path, "make_qty", [esid], {"unit": u["canonical"], "dim": list(u["dim"])}, out), out, scale

        if nk == "convert":
            vsid, vv, vsc = _eval(node["value"], f"{path}.value", True)
            tu = node["target_unit"]
            if node["is_temp_abs"]:
                if vv["type"] != "temp_abs":
                    raise _Decline("type_error")
                src_s, dst_s = vv["scale"], tu["canonical"]
                sf, of = _AFFINE_TABLE[(src_s, dst_s)]
                fr = Fraction(int(vv["num"]), int(vv["den"]))
                if fr * _AFFINE_TABLE[(src_s, "K")][0] + _AFFINE_TABLE[(src_s, "K")][1] < 0:
                    raise _Decline("domain_error")
                ov = fr * sf + of
                _check_bits(ov)
                if ov * _AFFINE_TABLE[(dst_s, "K")][0] + _AFFINE_TABLE[(dst_s, "K")][1] < 0:
                    raise _Decline("domain_error")
                params = {
                    "src_scale": src_s,
                    "dst_scale": dst_s,
                    "scale_num": str(sf.numerator),
                    "scale_den": str(sf.denominator),
                    "offset_num": str(of.numerator),
                    "offset_den": str(of.denominator),
                }
                out = {"type": "temp_abs", "num": str(ov.numerator), "den": str(ov.denominator), "scale": dst_s}
                return _add_step(path, "unit_convert_affine", [vsid], params, out), out, None
            if vv["type"] != "qty" or vv["dim"] != tu["dim"] or vsc is None:
                raise _Decline("type_error")
            dst_scale = unit_scales[(tu["span"][0], tu["span"][1], tu["canonical"])][1]
            fac = vsc / dst_scale
            _check_bits(fac)
            ov = Fraction(int(vv["num"]), int(vv["den"])) * fac
            _check_bits(ov)
            params = {
                "src_unit": vv["unit"],
                "dst_unit": tu["canonical"],
                "dim": list(tu["dim"]),
                "factor_num": str(fac.numerator),
                "factor_den": str(fac.denominator),
            }
            out = {
                "type": "qty",
                "num": str(ov.numerator),
                "den": str(ov.denominator),
                "unit": tu["canonical"],
                "dim": list(tu["dim"]),
            }
            return _add_step(path, "unit_convert_linear", [vsid], params, out), out, dst_scale

        if nk == "binary":
            op = node["op"]
            lsid, lv_d, lsc = _eval(node["left"], f"{path}.left", in_conv)
            rsid, rv_d, rsc = _eval(node["right"], f"{path}.right", in_conv)
            if id(node) in word_op_nodes and (lv_d["type"] != "rat" or rv_d["type"] != "rat"):
                raise _Decline("type_error")
            if lv_d["type"] not in ("rat", "qty", "temp_abs") or rv_d["type"] not in ("rat", "qty", "temp_abs"):
                raise _Decline("type_error")
            lv = Fraction(int(lv_d["num"]), int(lv_d["den"]))
            rv = Fraction(int(rv_d["num"]), int(rv_d["den"]))

            if op in ("add", "sub"):
                sgn = 1 if op == "add" else -1
                if lv_d["type"] == "rat" and rv_d["type"] == "rat":
                    ov = lv + sgn * rv
                    _check_bits(ov)
                    out = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
                    return _add_step(path, op, [lsid, rsid], {}, out), out, None
                if lv_d["type"] == "qty" and rv_d["type"] == "qty":
                    if lv_d["dim"] != rv_d["dim"]:
                        raise _Decline("type_error")
                    if lv_d["unit"] == rv_d["unit"]:
                        ov = lv + sgn * rv
                        _check_bits(ov)
                        out = {
                            "type": "qty",
                            "num": str(ov.numerator),
                            "den": str(ov.denominator),
                            "unit": lv_d["unit"],
                            "dim": list(lv_d["dim"]),
                        }
                        return _add_step(path, op, [lsid, rsid], {}, out), out, lsc
                    if not in_conv:
                        raise _Decline("ambiguous_input")
                    if lsc is None or rsc is None:
                        raise _Decline("internal_error")
                    ov = lv * lsc + sgn * rv * rsc
                    _check_bits(ov)
                    dim_t = tuple(lv_d["dim"])
                    out = {
                        "type": "qty",
                        "num": str(ov.numerator),
                        "den": str(ov.denominator),
                        "unit": _coherent_si_str(dim_t),
                        "dim": list(lv_d["dim"]),
                    }
                    return _add_step(path, op, [lsid, rsid], {}, out), out, Fraction(1)
                if op == "sub" and lv_d["type"] == "temp_abs" and rv_d["type"] == "temp_abs":
                    if lv_d["scale"] == rv_d["scale"]:
                        ov = lv - rv
                        _check_bits(ov)
                        du = "delta_" + lv_d["scale"]
                        out = {
                            "type": "qty",
                            "num": str(ov.numerator),
                            "den": str(ov.denominator),
                            "unit": du,
                            "dim": [0, 0, 0, 1, 0],
                        }
                        return _add_step(path, op, [lsid, rsid], {}, out), out, _UNITS[du].scale_to_si
                    if not in_conv:
                        raise _Decline("ambiguous_input")
                    lk = lv * _AFFINE_TABLE[(lv_d["scale"], "K")][0] + _AFFINE_TABLE[(lv_d["scale"], "K")][1]
                    rk = rv * _AFFINE_TABLE[(rv_d["scale"], "K")][0] + _AFFINE_TABLE[(rv_d["scale"], "K")][1]
                    ov = lk - rk
                    _check_bits(ov)
                    out = {
                        "type": "qty",
                        "num": str(ov.numerator),
                        "den": str(ov.denominator),
                        "unit": "delta_K",
                        "dim": [0, 0, 0, 1, 0],
                    }
                    return _add_step(path, op, [lsid, rsid], {}, out), out, Fraction(1)
                if lv_d["type"] == "temp_abs" and rv_d["type"] == "qty" and rv_d["dim"] == [0, 0, 0, 1, 0]:
                    if rv_d["unit"] != "delta_" + lv_d["scale"]:
                        raise _Decline("ambiguous_input")
                    ov = lv + sgn * rv
                    _check_bits(ov)
                    if ov * _AFFINE_TABLE[(lv_d["scale"], "K")][0] + _AFFINE_TABLE[(lv_d["scale"], "K")][1] < 0:
                        raise _Decline("domain_error")
                    out = {"type": "temp_abs", "num": str(ov.numerator), "den": str(ov.denominator), "scale": lv_d["scale"]}
                    return _add_step(path, op, [lsid, rsid], {}, out), out, None
                if op == "add" and lv_d["type"] == "qty" and lv_d["dim"] == [0, 0, 0, 1, 0] and rv_d["type"] == "temp_abs":
                    if lv_d["unit"] != "delta_" + rv_d["scale"]:
                        raise _Decline("ambiguous_input")
                    ov = lv + rv
                    _check_bits(ov)
                    if ov * _AFFINE_TABLE[(rv_d["scale"], "K")][0] + _AFFINE_TABLE[(rv_d["scale"], "K")][1] < 0:
                        raise _Decline("domain_error")
                    out = {"type": "temp_abs", "num": str(ov.numerator), "den": str(ov.denominator), "scale": rv_d["scale"]}
                    return _add_step(path, op, [lsid, rsid], {}, out), out, None
                raise _Decline("type_error")

            if op in ("mul", "div"):
                if op == "div" and rv == 0:
                    raise _Decline("domain_error")
                if lv_d["type"] == "rat" and rv_d["type"] == "rat":
                    ov = lv * rv if op == "mul" else lv / rv
                    _check_bits(ov)
                    out = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
                    return _add_step(path, op, [lsid, rsid], {}, out), out, None
                if lv_d["type"] == "qty" and rv_d["type"] == "rat":
                    ov = lv * rv if op == "mul" else lv / rv
                    _check_bits(ov)
                    out = dict(lv_d, num=str(ov.numerator), den=str(ov.denominator))
                    return _add_step(path, op, [lsid, rsid], {}, out), out, lsc
                if lv_d["type"] == "rat" and rv_d["type"] == "qty":
                    if op == "mul":
                        ov = lv * rv
                        _check_bits(ov)
                        out = dict(rv_d, num=str(ov.numerator), den=str(ov.denominator))
                        return _add_step(path, op, [lsid, rsid], {}, out), out, rsc
                    if rsc is None:
                        raise _Decline("internal_error")
                    ov = lv / (rv * rsc)
                    _check_bits(ov)
                    dm = tuple(-x for x in rv_d["dim"])
                    out = {
                        "type": "qty",
                        "num": str(ov.numerator),
                        "den": str(ov.denominator),
                        "unit": _coherent_si_str(dm),
                        "dim": list(dm),
                    }
                    return _add_step(path, op, [lsid, rsid], {}, out), out, Fraction(1)
                if lv_d["type"] == "qty" and rv_d["type"] == "qty":
                    if lsc is None or rsc is None:
                        raise _Decline("internal_error")
                    dm = tuple(x + y if op == "mul" else x - y for x, y in zip(lv_d["dim"], rv_d["dim"]))
                    if any(abs(x) > MAX_DIM_EXPONENT for x in dm):
                        raise _Decline("resource_limit_exceeded")
                    if dm == (0, 0, 0, 0, 0):
                        ov = (lv * lsc) * (rv * rsc) if op == "mul" else (lv * lsc) / (rv * rsc)
                        _check_bits(ov)
                        out = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
                        return _add_step(path, op, [lsid, rsid], {}, out), out, None
                    if (
                        op == "div"
                        and all(not (x and y) for x, y in zip(lv_d["dim"], rv_d["dim"]))
                        and not any(c in lv_d["unit"] for c in "*/^")
                        and not any(c in rv_d["unit"] for c in "*/^")
                    ):
                        ov = lv / rv
                        nsc = lsc / rsc
                        _check_bits(ov)
                        _check_bits(nsc)
                        out = {
                            "type": "qty",
                            "num": str(ov.numerator),
                            "den": str(ov.denominator),
                            "unit": f"{lv_d['unit']}/{rv_d['unit']}",
                            "dim": list(dm),
                        }
                        return _add_step(path, op, [lsid, rsid], {}, out), out, nsc
                    ov = (lv * lsc) * (rv * rsc) if op == "mul" else (lv * lsc) / (rv * rsc)
                    _check_bits(ov)
                    out = {
                        "type": "qty",
                        "num": str(ov.numerator),
                        "den": str(ov.denominator),
                        "unit": _coherent_si_str(dm),
                        "dim": list(dm),
                    }
                    return _add_step(path, op, [lsid, rsid], {}, out), out, Fraction(1)
                raise _Decline("type_error")

            if op == "mod":
                if lv_d["type"] != "rat" or rv_d["type"] != "rat":
                    raise _Decline("type_error")
                if rv == 0:
                    raise _Decline("domain_error")
                if lv.denominator != 1 or rv.denominator != 1 or lv < 0 or rv < 0:
                    raise _Decline("ambiguous_input")
                out = {"type": "rat", "num": str(lv.numerator % rv.numerator), "den": "1"}
                return _add_step(path, op, [lsid, rsid], {}, out), out, None

            # pow
            if rv_d["type"] != "rat":
                raise _Decline("type_error")
            if rv.denominator != 1:
                raise _Decline("non_exact_result")
            k = rv.numerator
            if abs(k) > MAX_EXPONENT_ABS:
                raise _Decline("resource_limit_exceeded")
            if lv_d["type"] == "rat":
                if lv == 0 and k <= 0:
                    raise _Decline("domain_error")
                ov = _safe_pow(lv, k)
                out = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
                return _add_step(path, op, [lsid, rsid], {}, out), out, None
            if lv_d["type"] == "qty":
                if abs(k) > MAX_DIM_EXPONENT or any(abs(x * k) > MAX_DIM_EXPONENT for x in lv_d["dim"]):
                    raise _Decline("resource_limit_exceeded")
                if k == 0:
                    if lv == 0:
                        raise _Decline("domain_error")
                    out = {"type": "rat", "num": "1", "den": "1"}
                    return _add_step(path, op, [lsid, rsid], {}, out), out, None
                if k == 1:
                    out = dict(lv_d)
                    return _add_step(path, op, [lsid, rsid], {}, out), out, lsc
                if lv == 0 and k < 0:
                    raise _Decline("domain_error")
                if lsc is None:
                    raise _Decline("internal_error")
                vsi = lv * lsc
                _check_bits(vsi)
                ov = _safe_pow(vsi, k)
                dm = tuple(x * k for x in lv_d["dim"])
                out = {
                    "type": "qty",
                    "num": str(ov.numerator),
                    "den": str(ov.denominator),
                    "unit": _coherent_si_str(dm),
                    "dim": list(dm),
                }
                return _add_step(path, op, [lsid, rsid], {}, out), out, Fraction(1)
            raise _Decline("type_error")

        if nk == "func":
            fn = node["name"]
            ins: list[str] = []
            args_f: list[Fraction] = []
            for j, a in enumerate(node["args"]):
                asid, av, _ = _eval(a, f"{path}.args[{j}]", False)
                if av["type"] != "rat":
                    raise _Decline("type_error")
                ins.append(asid)
                args_f.append(Fraction(int(av["num"]), int(av["den"])))
            if fn == "abs":
                ov = abs(args_f[0])
            elif fn == "min":
                ov = min(args_f)
            elif fn == "max":
                ov = max(args_f)
            elif fn == "floor":
                ov = Fraction(args_f[0].numerator // args_f[0].denominator, 1)
            elif fn == "ceil":
                ov = Fraction(-((-args_f[0].numerator) // args_f[0].denominator), 1)
            else:
                if args_f[0] < 0:
                    raise _Decline("domain_error")
                ra = isqrt(args_f[0].numerator)
                rb = isqrt(args_f[0].denominator)
                if ra * ra != args_f[0].numerator or rb * rb != args_f[0].denominator:
                    raise _Decline("non_exact_result")
                ov = Fraction(ra, rb)
            out = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
            return _add_step(path, f"func_{fn}", ins, {}, out), out, None

        if nk == "percent_op":
            po = node["op"]
            lsid, lv_d, lsc = _eval(node["left"], f"{path}.left", False)
            rsid, rv_d, rsc = _eval(node["right"], f"{path}.right", False)
            if lv_d["type"] not in ("rat", "qty") or rv_d["type"] not in ("rat", "qty"):
                raise _Decline("type_error")
            lv = Fraction(int(lv_d["num"]), int(lv_d["den"]))
            rv = Fraction(int(rv_d["num"]), int(rv_d["den"]))
            if po == "what_pct":
                if rv == 0:
                    raise _Decline("domain_error")
                if lv_d["type"] == "rat" and rv_d["type"] == "rat":
                    ov = (lv / rv) * 100
                elif lv_d["type"] == "qty" and rv_d["type"] == "qty" and lv_d["dim"] == rv_d["dim"]:
                    if lsc is None or rsc is None:
                        raise _Decline("internal_error")
                    ov = ((lv * lsc) / (rv * rsc)) * 100
                else:
                    raise _Decline("type_error")
                _check_bits(ov)
                out = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
                return _add_step(path, "pct_what", [lsid, rsid], {}, out), out, None
            if rv_d["type"] != "rat":
                raise _Decline("type_error")
            if po == "of":
                ov = lv * rv
            elif po == "inc":
                ov = lv * (1 + rv)
            else:
                ov = lv * (1 - rv)
            _check_bits(ov)
            out = dict(lv_d, num=str(ov.numerator), den=str(ov.denominator))
            return _add_step(path, f"pct_{po}", [lsid, rsid], {}, out), out, lsc

        if nk == "date_offset":
            bsid, bv, _ = _eval(node["base_date"], f"{path}.base_date", False)
            dsid, dv, _ = _eval(node["delta"], f"{path}.delta", False)
            dn = Fraction(int(dv["num"]), int(dv["den"]))
            if dn.denominator != 1:
                raise _Decline("type_error")
            delta_days = dn.numerator * (7 if node["unit"] == "weeks" else 1)
            if delta_days > MAX_DATE_DELTA_DAYS:
                raise _Decline("resource_limit_exceeded")
            ord_out = date.fromisoformat(bv["iso"]).toordinal() + node["sign"] * delta_days
            if not (1 <= ord_out <= 3_652_059):
                raise _Decline("domain_error")
            out = {"type": "date", "iso": date.fromordinal(ord_out).isoformat()}
            return _add_step(path, "date_offset", [bsid, dsid], {"unit": node["unit"], "sign": node["sign"]}, out), out, None

        if nk == "date_diff":
            lsid, lv_d, _ = _eval(node["left_date"], f"{path}.left_date", False)
            rsid, rv_d, _ = _eval(node["right_date"], f"{path}.right_date", False)
            o1 = date.fromisoformat(lv_d["iso"]).toordinal()
            o2 = date.fromisoformat(rv_d["iso"]).toordinal()
            lo_o, hi_o = (o1, o2) if o1 <= o2 else (o2, o1)
            if node["mode"] == "abs":
                cnt = hi_o - lo_o
            else:
                fw, rem = divmod(hi_o - lo_o, 7)
                wd0 = (lo_o - 1) % 7
                cnt = fw * 5 + sum(1 for k in range(rem) if (wd0 + k) % 7 < 5)
            out = {"type": "days", "count": str(cnt)}
            return _add_step(path, "date_diff", [lsid, rsid], {"mode": node["mode"]}, out), out, None

        if nk == "weekday":
            dsid, dv, _ = _eval(node["date"], f"{path}.date", False)
            wd = _WEEKDAYS[(date.fromisoformat(dv["iso"]).toordinal() - 1) % 7]
            out = {"type": "weekday", "name": wd}
            return _add_step(path, "weekday", [dsid], {}, out), out, None

        if nk == "let_seq":
            bind_sids: list[str] = []
            for j, b in enumerate(node["bindings"]):
                esid, ev, esc = _eval(b["expr"], f"{path}.bindings[{j}].expr", False)
                bsid = _add_step(f"{path}.bindings[{j}]", "bind_var", [esid], {"name": b["name"]}, dict(ev))
                var_steps[b["name"]] = bsid
                var_vals[b["name"]] = (ev, esc)
                var_used[b["name"]] = 0
                bind_sids.append(bsid)
            body_sid, body_val, body_sc = _eval(node["body"], f"{path}.body", False)
            if any(cnt < 1 for cnt in var_used.values()):
                raise _Decline("type_error")
            out = dict(body_val)
            return _add_step(path, "seq_return", [body_sid], {"binding_steps": bind_sids}, out), out, body_sc

        raise _Decline("internal_error")

    _, final_val, _ = _eval(ir, "$", False)
    return steps, final_val


def _build_format_spec(
    ir: dict[str, Any],
    res: dict[str, Any],
    mod: tuple[str, str | None, int | None] | None,
) -> dict[str, Any]:
    root_b = ir["body"] if ir["node"] == "let_seq" else ir
    hdp = _has_dec_or_pct(ir)
    if root_b["node"] == "convert":
        fs: dict[str, Any] = {
            "style": "bare_number",
            "prefer_decimal": True,
            "force_decimal": False,
            "unit_display": None,
            "rounding_mode": None,
            "rounding_places": None,
        }
    elif root_b["node"] == "date_diff":
        fs = {
            "style": "bare_number",
            "prefer_decimal": False,
            "force_decimal": False,
            "unit_display": None,
            "rounding_mode": None,
            "rounding_places": None,
        }
    elif root_b["node"] == "percent_op" and root_b["op"] == "what_pct":
        fs = {
            "style": "bare_number",
            "prefer_decimal": True,
            "force_decimal": False,
            "unit_display": None,
            "rounding_mode": None,
            "rounding_places": None,
        }
    elif res["type"] in ("qty", "temp_abs"):
        fs = {
            "style": "quantity",
            "prefer_decimal": hdp,
            "force_decimal": False,
            "unit_display": res["unit"] if res["type"] == "qty" else res["scale"],
            "rounding_mode": None,
            "rounding_places": None,
        }
    elif res["type"] == "date":
        fs = {
            "style": "date_iso",
            "prefer_decimal": False,
            "force_decimal": False,
            "unit_display": None,
            "rounding_mode": None,
            "rounding_places": None,
        }
    elif res["type"] == "weekday":
        fs = {
            "style": "weekday",
            "prefer_decimal": False,
            "force_decimal": False,
            "unit_display": None,
            "rounding_mode": None,
            "rounding_places": None,
        }
    else:
        fs = {
            "style": "bare_number",
            "prefer_decimal": hdp,
            "force_decimal": False,
            "unit_display": None,
            "rounding_mode": None,
            "rounding_places": None,
        }

    if mod is not None:
        if res["type"] in ("date", "weekday"):
            raise _Decline("type_error")
        kind, rmode, rplaces = mod
        if kind == "dec":
            fs["prefer_decimal"] = True
            fs["force_decimal"] = True
        elif kind == "frac":
            fs["prefer_decimal"] = False
            fs["force_decimal"] = False
        elif kind == "bin":
            if res["type"] != "rat":
                raise _Decline("type_error")
            fs["style"] = "binary"
            fs["prefer_decimal"] = False
            fs["force_decimal"] = False
            fs["unit_display"] = None
        else:
            fs["rounding_mode"] = rmode
            fs["rounding_places"] = rplaces
    return fs


def _format_answer(res: dict[str, Any], fs: dict[str, Any]) -> str:
    if fs["style"] == "date_iso":
        ans = res["iso"]
    elif fs["style"] == "weekday":
        ans = res["name"]
    elif res["type"] == "days":
        ans = res["count"]
    else:
        fr = Fraction(int(res["num"]), int(res["den"]))
        num_s = _format_rational(fr, fs)
        ans = f"{num_s} {fs['unit_display']}" if fs["style"] == "quantity" else num_s
    if not (1 <= len(ans) <= MAX_ANSWER_CHARS):
        raise _Decline("resource_limit_exceeded")
    return ans


def parse_and_verify(question: str) -> dict:
    try:
        q_bytes = _stage0_hygiene(question)
        tokens = _stage1_lex(question)
        parser = _Parser(tokens, question)
        ir, mod = parser.parse_query()
        _check_non_triviality(ir, mod)
        steps, result = _solve_and_emit(ir, parser.unit_scales, parser.word_op_nodes)
        format_spec = _build_format_spec(ir, result, mod)
        answer = _format_answer(result, format_spec)
        qk_map = {
            "let_seq": "let_program",
            "convert": "unit_convert",
            "date_offset": "date_offset",
            "date_diff": "date_diff",
            "weekday": "weekday",
            "percent_op": "percent",
        }
        cand_cert = {
            "schema_version": SCHEMA_VERSION,
            "provenance": PROVENANCE_TAG,
            "verifier_required": True,
            "question": question,
            "question_sha256": sha256(q_bytes).hexdigest(),
            "query_kind": qk_map.get(ir["node"], "arithmetic"),
            "ir": ir,
            "steps": steps,
            "result": result,
            "format_spec": format_spec,
            "answer": answer,
        }
        raw = json.dumps(cand_cert, allow_nan=False, sort_keys=True)
        if len(raw.encode("utf-8")) > MAX_CERT_JSON_BYTES:
            return _decline("resource_limit_exceeded")
        cert_json = json.loads(raw)
        try:
            ok = _verify_certificate(question, cert_json, answer)
        except Exception:
            return _decline("verification_failed")
        if type(ok) is bool and ok is True:
            return {
                "status": "answered",
                "answer": answer,
                "verified": True,
                "certificate": cert_json,
                "decline_reason": None,
            }
        return _decline("verification_failed")
    except _Decline as exc:
        return _decline(exc.reason)
    except Exception:
        return _decline("internal_error")
