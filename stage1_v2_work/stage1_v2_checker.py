"""Independent first-principles certificate verifier for Stage 1 v2.

Pure Python 3.11+ standard library only.
Zero imports from stage1_v2_parser.py (strictly independent verification).
Windows multiprocessing spawn-safe (top-level picklable entrypoint).
"""

from __future__ import annotations

import datetime
import math
import re
import unicodedata
from decimal import Decimal
from fractions import Fraction
from typing import Any

# ---------------------------------------------------------------------------
# Hard resource & security limits
# ---------------------------------------------------------------------------

MAX_QUESTION_LEN = 2000
MAX_INPUTS = 64
MAX_STEPS = 64
MAX_TOKENS = 128
MAX_AST_DEPTH = 24
MAX_ABS_EXPONENT = 1000
MAX_RESULT_DIGITS = 2000
MAX_DATE_OFFSET_DAYS = 100000

VALID_DOMAINS = frozenset(
    {
        "arithmetic",
        "percentage_ratio",
        "rate_work",
        "unit_conversion",
        "date_calendar",
        "linear_equation",
    }
)

CERT_TOP_KEYS = frozenset(
    {"cert_version", "domain", "kind", "inputs", "params", "steps", "result"}
)
INPUT_KEYS = frozenset({"id", "kind", "raw", "span", "value"})
STEP_KEYS = frozenset({"id", "op", "args", "result"})
RESULT_KEYS = frozenset({"value", "unit", "currency", "format"})

# ---------------------------------------------------------------------------
# Independent Unicode normalization & hostility detection
# ---------------------------------------------------------------------------

_HOSTILE_FORMAT_CHARS = frozenset(
    "\u200c\u200d\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2060\u2066\u2067\u2068\u2069\u00ad"
)

_SPACE_EQUIV = {
    "\u00a0": " ",
    "\u202f": " ",
    "\u2009": " ",
    "\u2007": " ",
    "\u2002": " ",
    "\u2003": " ",
    "\t": " ",
    "\n": " ",
    "\r": " ",
}

_CHAR_MAP = {
    "\u2212": "-",  # Unicode minus
    "\u2013": "-",  # en-dash
    "\u00d7": "*",  # multiplication sign
    "\u00f7": "/",  # division sign
    "\u22c5": "\u00b7",  # dot operator -> middle dot
    "\u2219": "\u00b7",  # bullet operator -> middle dot
    "\u00ba": "\u00b0",  # masculine ordinal -> degree
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
}

_ZWSP_INSIDE_TOKEN_RE = re.compile(r"[0-9A-Za-z._]\u200b[0-9A-Za-z._]")


def _normalize_question_strict(raw: str) -> str | None:
    """Independently normalize question; return None on hostile Unicode or limit breach."""
    if not isinstance(raw, str):
        return None
    if not raw or len(raw) > MAX_QUESTION_LEN:
        return None

    # Allow leading BOM only; reject mid-string BOM.
    s = raw[1:] if raw.startswith("\ufeff") else raw
    if "\ufeff" in s:
        return None

    # Reject zero-width space embedded inside a token/number.
    if "\u200b" in s:
        if _ZWSP_INSIDE_TOKEN_RE.search(s):
            return None
        s = s.replace("\u200b", " ")

    # NFC normalize then check for hostile categories / combining marks.
    s = unicodedata.normalize("NFC", s)
    out_chars: list[str] = []
    for ch in s:
        if ch in _HOSTILE_FORMAT_CHARS:
            return None
        cat = unicodedata.category(ch)
        if cat in ("Mn", "Mc", "Me"):
            return None
        if cat == "Cc" and ch not in ("\t", "\n", "\r"):
            return None
        if ch in _SPACE_EQUIV:
            out_chars.append(" ")
        elif ch in _CHAR_MAP:
            out_chars.append(_CHAR_MAP[ch])
        else:
            out_chars.append(ch)

    collapsed = re.sub(r" +", " ", "".join(out_chars)).strip()
    if not collapsed or len(collapsed) > MAX_QUESTION_LEN:
        return None
    return collapsed


# ---------------------------------------------------------------------------
# Exact rational & formatting helpers (independent)
# ---------------------------------------------------------------------------

_FRAC_STR_RE = re.compile(r"^-?\d+(?:/[1-9]\d*)?$")
_NUM_LITERAL_RE = re.compile(r"^-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")
_SCAN_NUM_RE = re.compile(r"(?<![0-9A-Za-z_.])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?![0-9.])")

_NUMBER_WORDS: dict[str, Fraction] = {
    "one": Fraction(1),
    "two": Fraction(2),
    "three": Fraction(3),
    "four": Fraction(4),
    "five": Fraction(5),
    "six": Fraction(6),
    "seven": Fraction(7),
    "eight": Fraction(8),
    "nine": Fraction(9),
    "ten": Fraction(10),
    "twice": Fraction(2),
    "double": Fraction(2),
    "triple": Fraction(3),
    "half": Fraction(1, 2),
}


def _is_true_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _check_json_primitives(obj: Any, depth: int = 0) -> bool:
    """Reject floats, NaN/Inf, tuples/sets, and excessively nested objects."""
    if depth > 20:
        return False
    if obj is None or isinstance(obj, (str, bool)):
        return True
    if isinstance(obj, int):
        return True
    if isinstance(obj, float):
        return False
    if isinstance(obj, list):
        if len(obj) > 256:
            return False
        return all(_check_json_primitives(item, depth + 1) for item in obj)
    if isinstance(obj, dict):
        if len(obj) > 128:
            return False
        return all(
            isinstance(k, str) and _check_json_primitives(v, depth + 1)
            for k, v in obj.items()
        )
    return False


def _frac_digits_ok(f: Fraction) -> bool:
    n_digits = len(str(abs(f.numerator)))
    d_digits = len(str(abs(f.denominator)))
    return n_digits <= MAX_RESULT_DIGITS and d_digits <= MAX_RESULT_DIGITS


def _parse_exact_frac_str(s: Any) -> Fraction | None:
    if not isinstance(s, str) or len(s) > MAX_RESULT_DIGITS * 2 + 4:
        return None
    if not _FRAC_STR_RE.match(s):
        return None
    if "/" in s:
        p_str, q_str = s.split("/", 1)
        if len(p_str) > MAX_RESULT_DIGITS + 1 or len(q_str) > MAX_RESULT_DIGITS:
            return None
        p = int(p_str)
        q = int(q_str)
        if q <= 0:
            return None
        # Require canonical reduced form in certificates
        if math.gcd(abs(p), q) != 1 or q == 1:
            return None
        return Fraction(p, q)
    if len(s) > MAX_RESULT_DIGITS + 1:
        return None
    return Fraction(int(s), 1)


def _parse_number_raw(raw: str) -> Fraction | None:
    if not isinstance(raw, str) or not raw or len(raw) > 256:
        return None
    low = raw.lower()
    if low in _NUMBER_WORDS:
        return _NUMBER_WORDS[low]
    if not _NUM_LITERAL_RE.match(raw):
        return None
    cleaned = raw.replace(",", "")
    if len(cleaned) > MAX_RESULT_DIGITS:
        return None
    try:
        dec = Decimal(cleaned)
    except Exception:
        return None
    if not dec.is_finite():
        return None
    f = Fraction(dec)
    return f if _frac_digits_ok(f) else None


def _frac_to_cert_str(f: Fraction) -> str:
    if f.denominator == 1:
        return str(f.numerator)
    return f"{f.numerator}/{f.denominator}"


def _format_canonical_number(f: Fraction) -> str:
    """Format exact Fraction as integer, clean terminating Decimal (<=10 dp), or p/q."""
    if f.denominator == 1:
        return str(f.numerator)
    q = f.denominator
    twos = 0
    while q % 2 == 0:
        q //= 2
        twos += 1
    fives = 0
    while q % 5 == 0:
        q //= 5
        fives += 1
    if q == 1:
        places = max(twos, fives)
        if places <= 10:
            sign = "-" if f.numerator < 0 else ""
            scale = (10**places) // f.denominator
            scaled = abs(f.numerator) * scale
            int_part = scaled // (10**places)
            frac_part = str(scaled % (10**places)).rjust(places, "0").rstrip("0")
            if not frac_part:
                return f"{sign}{int_part}"
            return f"{sign}{int_part}.{frac_part}"
    return f"{f.numerator}/{f.denominator}"


def _format_currency_or_number(f: Fraction, currency: str | None) -> str:
    num_s = _format_canonical_number(f)
    if currency == "$":
        if num_s.startswith("-"):
            return f"-${num_s[1:]}"
        return f"${num_s}"
    return num_s


def _safe_pow(base: Fraction, exp: Fraction) -> Fraction | None:
    if exp.denominator != 1:
        return None
    e = exp.numerator
    if abs(e) > MAX_ABS_EXPONENT:
        return None
    if e == 0:
        return Fraction(1, 1)
    if base == 0:
        if e < 0:
            return None
        return Fraction(0, 1)
    abs_e = abs(e)
    n_abs = abs(base.numerator)
    d_abs = abs(base.denominator)
    # Pre-check digit explosion BEFORE computing power
    if n_abs > 1 and abs_e * math.log10(n_abs) > MAX_RESULT_DIGITS:
        return None
    if d_abs > 1 and abs_e * math.log10(d_abs) > MAX_RESULT_DIGITS:
        return None
    res = base**e
    if not _frac_digits_ok(res):
        return None
    return res


# ---------------------------------------------------------------------------
# Independent exact SI unit conversion tables
# ---------------------------------------------------------------------------

_INCH_M = Fraction(254, 10000)  # exact 0.0254 m
_FOOT_M = _INCH_M * 12  # exact 0.3048 m
_YARD_M = _FOOT_M * 3  # exact 0.9144 m
_MILE_M = _FOOT_M * 5280  # exact 1609.344 m

_LB_KG = Fraction(45359237, 100000000)  # exact 0.45359237 kg
_OZ_KG = _LB_KG / 16
_G0 = Fraction(980665, 100000)  # exact standard gravity 9.80665 m/s^2

_LBF_N = _LB_KG * _G0  # exact pound-force in N
_FTLB_NM = _LBF_N * _FOOT_M  # exact ft*lb in N*m
_PSI_PA = _LBF_N / (_INCH_M * _INCH_M)  # exact psi in Pa

_US_GAL_L = Fraction(231, 1) * (_INCH_M**3) * 1000  # exact 3.785411784 L
_IMP_GAL_L = Fraction(454609, 100000)  # exact 4.54609 L

# Canonical unit -> (dimension, factor_to_base_unit)
_UNIT_SPEC: dict[str, tuple[str, Fraction]] = {
    # Length -> m
    "mm": ("length", Fraction(1, 1000)),
    "cm": ("length", Fraction(1, 100)),
    "m": ("length", Fraction(1, 1)),
    "km": ("length", Fraction(1000, 1)),
    "in": ("length", _INCH_M),
    "ft": ("length", _FOOT_M),
    "yd": ("length", _YARD_M),
    "mi": ("length", _MILE_M),
    # Mass -> kg
    "g": ("mass", Fraction(1, 1000)),
    "kg": ("mass", Fraction(1, 1)),
    "oz": ("mass", _OZ_KG),
    "lb": ("mass", _LB_KG),
    # Torque -> N·m
    "N\u00b7m": ("torque", Fraction(1, 1)),
    "ft\u00b7lb": ("torque", _FTLB_NM),
    # Pressure -> Pa
    "kPa": ("pressure", Fraction(1000, 1)),
    "bar": ("pressure", Fraction(100000, 1)),
    "psi": ("pressure", _PSI_PA),
    # Electrical power -> W
    "W": ("power", Fraction(1, 1)),
    "kW": ("power", Fraction(1000, 1)),
    # Electrical energy -> Wh
    "Wh": ("energy", Fraction(1, 1)),
    "kWh": ("energy", Fraction(1000, 1)),
    # Voltage -> V
    "mV": ("voltage", Fraction(1, 1000)),
    "V": ("voltage", Fraction(1, 1)),
    "kV": ("voltage", Fraction(1000, 1)),
    # Current -> A
    "mA": ("current", Fraction(1, 1000)),
    "A": ("current", Fraction(1, 1)),
    # Electric charge -> Ah
    "mAh": ("charge", Fraction(1, 1000)),
    "Ah": ("charge", Fraction(1, 1)),
    # Volume -> L
    "mL": ("volume", Fraction(1, 1000)),
    "L": ("volume", Fraction(1, 1)),
    "gal": ("volume", _US_GAL_L),
    "imp gal": ("volume", _IMP_GAL_L),
}

_TEMP_UNITS = frozenset({"\u00b0C", "\u00b0F", "K"})

_NON_NEGATIVE_DIMENSIONS = frozenset(
    {"length", "mass", "volume", "energy", "power", "pressure", "charge", "torque"}
)

# Lowercase alias -> canonical unit symbol
_UNIT_ALIASES: dict[str, str] = {
    # Length
    "mm": "mm",
    "millimeter": "mm",
    "millimeters": "mm",
    "millimetre": "mm",
    "millimetres": "mm",
    "cm": "cm",
    "centimeter": "cm",
    "centimeters": "cm",
    "centimetre": "cm",
    "centimetres": "cm",
    "m": "m",
    "meter": "m",
    "meters": "m",
    "metre": "m",
    "metres": "m",
    "km": "km",
    "kilometer": "km",
    "kilometers": "km",
    "kilometre": "km",
    "kilometres": "km",
    "in": "in",
    "inch": "in",
    "inches": "in",
    "ft": "ft",
    "foot": "ft",
    "feet": "ft",
    "yd": "yd",
    "yard": "yd",
    "yards": "yd",
    "mi": "mi",
    "mile": "mi",
    "miles": "mi",
    # Mass
    "g": "g",
    "gram": "g",
    "grams": "g",
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "oz": "oz",
    "ounce": "oz",
    "ounces": "oz",
    "lb": "lb",
    "lbs": "lb",
    "pound": "lb",
    "pounds": "lb",
    # Torque
    "n\u00b7m": "N\u00b7m",
    "nm": "N\u00b7m",
    "n-m": "N\u00b7m",
    "n*m": "N\u00b7m",
    "n m": "N\u00b7m",
    "newton-meter": "N\u00b7m",
    "newton-meters": "N\u00b7m",
    "newton-metre": "N\u00b7m",
    "newton-metres": "N\u00b7m",
    "ft\u00b7lb": "ft\u00b7lb",
    "ft-lb": "ft\u00b7lb",
    "ft*lb": "ft\u00b7lb",
    "ft lb": "ft\u00b7lb",
    "ftlb": "ft\u00b7lb",
    "ft-lbs": "ft\u00b7lb",
    "ft\u00b7lbs": "ft\u00b7lb",
    "lb-ft": "ft\u00b7lb",
    "lb\u00b7ft": "ft\u00b7lb",
    "lb*ft": "ft\u00b7lb",
    "lb ft": "ft\u00b7lb",
    "foot-pound": "ft\u00b7lb",
    "foot-pounds": "ft\u00b7lb",
    # Pressure
    "bar": "bar",
    "bars": "bar",
    "psi": "psi",
    "kpa": "kPa",
    # Temperature
    "\u00b0c": "\u00b0C",
    "c": "\u00b0C",
    "degc": "\u00b0C",
    "deg c": "\u00b0C",
    "celsius": "\u00b0C",
    "degrees c": "\u00b0C",
    "degrees celsius": "\u00b0C",
    "\u00b0f": "\u00b0F",
    "f": "\u00b0F",
    "degf": "\u00b0F",
    "deg f": "\u00b0F",
    "fahrenheit": "\u00b0F",
    "degrees f": "\u00b0F",
    "degrees fahrenheit": "\u00b0F",
    "k": "K",
    "kelvin": "K",
    # Electrical
    "mv": "mV",
    "v": "V",
    "volt": "V",
    "volts": "V",
    "kv": "kV",
    "ma": "mA",
    "a": "A",
    "amp": "A",
    "amps": "A",
    "ampere": "A",
    "amperes": "A",
    "w": "W",
    "watt": "W",
    "watts": "W",
    "kw": "kW",
    "kilowatt": "kW",
    "kilowatts": "kW",
    "mah": "mAh",
    "ah": "Ah",
    "amp-hour": "Ah",
    "amp-hours": "Ah",
    "wh": "Wh",
    "watt-hour": "Wh",
    "watt-hours": "Wh",
    "kwh": "kWh",
    "kilowatt-hour": "kWh",
    "kilowatt-hours": "kWh",
    # Volume
    "l": "L",
    "liter": "L",
    "liters": "L",
    "litre": "L",
    "litres": "L",
    "ml": "mL",
    "milliliter": "mL",
    "milliliters": "mL",
    "millilitre": "mL",
    "millilitres": "mL",
    "gal": "gal",
    "gallon": "gal",
    "gallons": "gal",
    "us gal": "gal",
    "us gallon": "gal",
    "us gallons": "gal",
    "imp gal": "imp gal",
    "imperial gallon": "imp gal",
    "imperial gallons": "imp gal",
}


def _resolve_unit_alias(raw: str) -> str | None:
    if not isinstance(raw, str):
        return None
    key = re.sub(r" +", " ", raw.strip()).lower()
    return _UNIT_ALIASES.get(key)


# ---------------------------------------------------------------------------
# Independent date parsing & calendar arithmetic
# ---------------------------------------------------------------------------

_MONTH_NAMES: dict[str, int] = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}

_ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_NAMED_MDY_RE = re.compile(r"^([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})$")
_NAMED_DMY_RE = re.compile(r"^(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})$")
_WEEKDAY_NAMES = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


def _parse_date_raw(raw: str) -> datetime.date | None:
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    m = _ISO_DATE_RE.match(s)
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = _NAMED_MDY_RE.match(s)
    if m:
        mon = _MONTH_NAMES.get(m.group(1).lower())
        if mon is None:
            return None
        try:
            return datetime.date(int(m.group(3)), mon, int(m.group(2)))
        except ValueError:
            return None
    m = _NAMED_DMY_RE.match(s)
    if m:
        mon = _MONTH_NAMES.get(m.group(2).lower())
        if mon is None:
            return None
        try:
            return datetime.date(int(m.group(3)), mon, int(m.group(1)))
        except ValueError:
            return None
    return None


def _count_business_days_between(d1: datetime.date, d2: datetime.date) -> int:
    """Count Mon-Fri transitions between d1 and d2 (consistent with add_business_days)."""
    if d1 == d2:
        return 0
    lo, hi = (d1, d2) if d1 < d2 else (d2, d1)
    total_days = (hi - lo).days
    full_weeks, rem = divmod(total_days, 7)
    count = full_weeks * 5
    cur = lo + datetime.timedelta(days=full_weeks * 7)
    for _ in range(rem):
        cur += datetime.timedelta(days=1)
        if cur.weekday() < 5:
            count += 1
    return count


def _add_business_days(base: datetime.date, n: int, direction: int) -> datetime.date:
    """Move forward (direction=+1) or backward (direction=-1) by n business days."""
    cur = base
    remaining = n
    if remaining >= 5:
        full_weeks = remaining // 5
        # Only fast-forward if starting on a weekday; otherwise step to nearest weekday first
        if direction > 0:
            while cur.weekday() >= 5 and remaining > 0:
                cur += datetime.timedelta(days=1)
                if cur.weekday() < 5:
                    remaining -= 1
        else:
            while cur.weekday() >= 5 and remaining > 0:
                cur -= datetime.timedelta(days=1)
                if cur.weekday() < 5:
                    remaining -= 1
        full_weeks = remaining // 5
        cur += datetime.timedelta(days=direction * full_weeks * 7)
        remaining -= full_weeks * 5
    while remaining > 0:
        cur += datetime.timedelta(days=direction)
        if cur.weekday() < 5:
            remaining -= 1
    return cur


# ---------------------------------------------------------------------------
# Independent recursive-descent expression parser (arithmetic)
# ---------------------------------------------------------------------------

_EXPR_TOKEN_RE = re.compile(
    r"\s*(?:(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)|(\*\*)|([+\-*/^()]))"
)


def _tokenize_arith_expr(expr: str) -> list[tuple[str, str]] | None:
    tokens: list[tuple[str, str]] = []
    pos = 0
    n = len(expr)
    while pos < n:
        if expr[pos] == " ":
            pos += 1
            continue
        m = _EXPR_TOKEN_RE.match(expr, pos)
        if not m or m.end() == pos:
            return None
        pos = m.end()
        if m.group(1) is not None:
            tokens.append(("NUM", m.group(1)))
        elif m.group(2) is not None:
            tokens.append(("OP", "**"))
        else:
            ch = m.group(3)
            if ch in ("(", ")"):
                tokens.append((ch, ch))
            elif ch == "^":
                tokens.append(("OP", "**"))
            else:
                tokens.append(("OP", ch))
        if len(tokens) > MAX_TOKENS:
            return None
    return tokens if tokens else None


class _ArithEval:
    """Independent exact Fraction recursive-descent arithmetic evaluator."""

    def __init__(self, tokens: list[tuple[str, str]]) -> None:
        self.tokens = tokens
        self.pos = 0

    def _peek(self) -> tuple[str, str] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _consume(self) -> tuple[str, str]:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def evaluate(self) -> Fraction | None:
        val = self._parse_add(0)
        if val is None or self.pos != len(self.tokens):
            return None
        return val if _frac_digits_ok(val) else None

    def _parse_add(self, depth: int) -> Fraction | None:
        if depth > MAX_AST_DEPTH:
            return None
        left = self._parse_mul(depth + 1)
        if left is None:
            return None
        while True:
            tok = self._peek()
            if tok and tok[0] == "OP" and tok[1] in ("+", "-"):
                op = self._consume()[1]
                right = self._parse_mul(depth + 1)
                if right is None:
                    return None
                left = left + right if op == "+" else left - right
                if not _frac_digits_ok(left):
                    return None
            else:
                break
        return left

    def _parse_mul(self, depth: int) -> Fraction | None:
        if depth > MAX_AST_DEPTH:
            return None
        left = self._parse_unary(depth + 1)
        if left is None:
            return None
        while True:
            tok = self._peek()
            if tok and tok[0] == "OP" and tok[1] in ("*", "/"):
                op = self._consume()[1]
                right = self._parse_unary(depth + 1)
                if right is None:
                    return None
                if op == "/":
                    if right == 0:
                        return None
                    left = left / right
                else:
                    left = left * right
                if not _frac_digits_ok(left):
                    return None
            else:
                break
        return left

    def _parse_unary(self, depth: int) -> Fraction | None:
        if depth > MAX_AST_DEPTH:
            return None
        tok = self._peek()
        if tok and tok[0] == "OP" and tok[1] in ("+", "-"):
            op = self._consume()[1]
            val = self._parse_unary(depth + 1)
            if val is None:
                return None
            return -val if op == "-" else val
        return self._parse_pow(depth + 1)

    def _parse_pow(self, depth: int) -> Fraction | None:
        if depth > MAX_AST_DEPTH:
            return None
        base = self._parse_primary(depth + 1)
        if base is None:
            return None
        tok = self._peek()
        if tok and tok[0] == "OP" and tok[1] == "**":
            self._consume()
            exp = self._parse_unary(depth + 1)
            if exp is None:
                return None
            return _safe_pow(base, exp)
        return base

    def _parse_primary(self, depth: int) -> Fraction | None:
        if depth > MAX_AST_DEPTH:
            return None
        tok = self._peek()
        if tok is None:
            return None
        if tok[0] == "NUM":
            self._consume()
            return _parse_number_raw(tok[1])
        if tok[0] == "(":
            self._consume()
            val = self._parse_add(depth + 1)
            if val is None:
                return None
            end = self._peek()
            if end is None or end[0] != ")":
                return None
            self._consume()
            return val
        return None


# ---------------------------------------------------------------------------
# Independent linear expression & equation parser (for linear_equation domain)
# ---------------------------------------------------------------------------

_LIN_TOK_RE = re.compile(
    r"\s*(?:(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)|([A-Za-z])|([+\-*/()]))"
)


def _tokenize_linear_side(expr: str) -> list[tuple[str, str]] | None:
    tokens: list[tuple[str, str]] = []
    pos = 0
    n = len(expr)
    while pos < n:
        if expr[pos] == " ":
            pos += 1
            continue
        m = _LIN_TOK_RE.match(expr, pos)
        if not m or m.end() == pos:
            return None
        pos = m.end()
        if m.group(1) is not None:
            tokens.append(("NUM", m.group(1)))
        elif m.group(2) is not None:
            # Reject multi-letter identifiers
            if pos < n and expr[pos].isalpha():
                return None
            tokens.append(("VAR", m.group(2).lower()))
        else:
            ch = m.group(3)
            if ch in ("(", ")"):
                tokens.append((ch, ch))
            else:
                tokens.append(("OP", ch))
        if len(tokens) > MAX_TOKENS:
            return None
    return tokens if tokens else None


class _LinForm:
    """Exact linear form: const + sum(coeff[v] * v)."""

    def __init__(self, const: Fraction = Fraction(0), coeffs: dict[str, Fraction] | None = None) -> None:
        self.const = const
        self.coeffs: dict[str, Fraction] = {}
        if coeffs:
            for k, v in coeffs.items():
                if v != 0:
                    self.coeffs[k] = v

    def is_constant(self) -> bool:
        return len(self.coeffs) == 0

    def add(self, other: _LinForm) -> _LinForm | None:
        c = self.const + other.const
        if not _frac_digits_ok(c):
            return None
        out = dict(self.coeffs)
        for k, v in other.coeffs.items():
            nv = out.get(k, Fraction(0)) + v
            if not _frac_digits_ok(nv):
                return None
            if nv == 0:
                out.pop(k, None)
            else:
                out[k] = nv
        return _LinForm(c, out)

    def neg(self) -> _LinForm:
        return _LinForm(-self.const, {k: -v for k, v in self.coeffs.items()})

    def sub(self, other: _LinForm) -> _LinForm | None:
        return self.add(other.neg())

    def scale(self, factor: Fraction) -> _LinForm | None:
        c = self.const * factor
        if not _frac_digits_ok(c):
            return None
        out: dict[str, Fraction] = {}
        for k, v in self.coeffs.items():
            nv = v * factor
            if not _frac_digits_ok(nv):
                return None
            if nv != 0:
                out[k] = nv
        return _LinForm(c, out)


class _LinearParser:
    """Independent recursive-descent linear expression parser (rejects non-linear terms)."""

    def __init__(self, tokens: list[tuple[str, str]]) -> None:
        self.tokens = tokens
        self.pos = 0

    def _peek(self) -> tuple[str, str] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _consume(self) -> tuple[str, str]:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse(self) -> _LinForm | None:
        form = self._parse_add(0)
        if form is None or self.pos != len(self.tokens):
            return None
        return form

    def _parse_add(self, depth: int) -> _LinForm | None:
        if depth > MAX_AST_DEPTH:
            return None
        left = self._parse_mul(depth + 1)
        if left is None:
            return None
        while True:
            tok = self._peek()
            if tok and tok[0] == "OP" and tok[1] in ("+", "-"):
                op = self._consume()[1]
                right = self._parse_mul(depth + 1)
                if right is None:
                    return None
                left = left.add(right) if op == "+" else left.sub(right)
                if left is None:
                    return None
            else:
                break
        return left

    def _parse_mul(self, depth: int) -> _LinForm | None:
        if depth > MAX_AST_DEPTH:
            return None
        left = self._parse_unary(depth + 1)
        if left is None:
            return None
        while True:
            tok = self._peek()
            if tok is None:
                break
            if tok[0] == "OP" and tok[1] in ("*", "/"):
                op = self._consume()[1]
                right = self._parse_unary(depth + 1)
                if right is None:
                    return None
                if op == "*":
                    if left.is_constant():
                        left = right.scale(left.const)
                    elif right.is_constant():
                        left = left.scale(right.const)
                    else:
                        return None  # Non-linear (e.g., x*y or x*x)
                else:
                    if not right.is_constant() or right.const == 0:
                        return None  # Non-linear or div-by-zero
                    left = left.scale(Fraction(1, 1) / right.const)
                if left is None:
                    return None
            elif tok[0] in ("VAR", "("):
                # Implicit multiplication: 3x, 2(x - 3), (2/3)x
                right = self._parse_primary(depth + 1)
                if right is None:
                    return None
                if left.is_constant():
                    left = right.scale(left.const)
                elif right.is_constant():
                    left = left.scale(right.const)
                else:
                    return None
                if left is None:
                    return None
            else:
                break
        return left

    def _parse_unary(self, depth: int) -> _LinForm | None:
        if depth > MAX_AST_DEPTH:
            return None
        tok = self._peek()
        if tok and tok[0] == "OP" and tok[1] in ("+", "-"):
            op = self._consume()[1]
            val = self._parse_unary(depth + 1)
            if val is None:
                return None
            return val.neg() if op == "-" else val
        return self._parse_primary(depth + 1)

    def _parse_primary(self, depth: int) -> _LinForm | None:
        if depth > MAX_AST_DEPTH:
            return None
        tok = self._peek()
        if tok is None:
            return None
        if tok[0] == "NUM":
            self._consume()
            v = _parse_number_raw(tok[1])
            return _LinForm(const=v) if v is not None else None
        if tok[0] == "VAR":
            self._consume()
            return _LinForm(const=Fraction(0), coeffs={tok[1]: Fraction(1)})
        if tok[0] == "(":
            self._consume()
            form = self._parse_add(depth + 1)
            if form is None:
                return None
            end = self._peek()
            if end is None or end[0] != ")":
                return None
            self._consume()
            return form
        return None


def _parse_linear_equation_str(eq_str: str) -> tuple[dict[str, Fraction], Fraction] | None:
    """Parse 'LHS = RHS' into (coeffs_dict, rhs_const) representing sum(c*v) = rhs_const."""
    if eq_str.count("=") != 1:
        return None
    lhs_s, rhs_s = eq_str.split("=", 1)
    lhs_toks = _tokenize_linear_side(lhs_s)
    rhs_toks = _tokenize_linear_side(rhs_s)
    if not lhs_toks or not rhs_toks:
        return None
    lhs = _LinearParser(lhs_toks).parse()
    rhs = _LinearParser(rhs_toks).parse()
    if lhs is None or rhs is None:
        return None
    diff = lhs.sub(rhs)
    if diff is None or not diff.coeffs:
        return None
    return diff.coeffs, -diff.const


# ---------------------------------------------------------------------------
# Input grounding & completeness verification
# ---------------------------------------------------------------------------


def _verify_inputs_grounding(
    norm_q: str, inputs: Any
) -> tuple[dict[str, dict[str, Any]], list[tuple[int, int]]] | None:
    """Verify every input literal grounds cleanly in norm_q with non-overlapping spans,
    and verify every numeric literal in norm_q (outside date spans) is covered."""
    if not isinstance(inputs, list) or not (1 <= len(inputs) <= MAX_INPUTS):
        return None

    by_id: dict[str, dict[str, Any]] = {}
    spans: list[tuple[int, int, str]] = []
    date_spans: list[tuple[int, int]] = []
    num_spans: list[tuple[int, int]] = []

    q_len = len(norm_q)
    for item in inputs:
        if not isinstance(item, dict) or set(item.keys()) != INPUT_KEYS:
            return None
        inp_id = item["id"]
        kind = item["kind"]
        raw = item["raw"]
        span = item["span"]
        val = item["value"]

        if not isinstance(inp_id, str) or not inp_id or inp_id in by_id:
            return None
        if kind not in ("number", "date", "unit", "currency", "variable"):
            return None
        if not isinstance(raw, str) or not raw:
            return None
        if not isinstance(span, list) or len(span) != 2:
            return None
        s, e = span[0], span[1]
        if not (_is_true_int(s) and _is_true_int(e)):
            return None
        if not (0 <= s < e <= q_len):
            return None
        if norm_q[s:e] != raw:
            return None
        if not isinstance(val, str) or not val:
            return None

        before_ch = norm_q[s - 1] if s > 0 else ""
        after_ch = norm_q[e] if e < q_len else ""

        parsed_val: Any = None
        if kind == "number":
            if raw.isalpha():
                if before_ch.isalpha() or after_ch.isalpha():
                    return None
            else:
                if before_ch.isdigit() or before_ch == ".":
                    return None
                if after_ch.isdigit():
                    return None
                if after_ch == "." and e + 1 < q_len and norm_q[e + 1].isdigit():
                    return None
                if before_ch == "," and s >= 2 and norm_q[s - 2].isdigit():
                    return None
                if after_ch == "," and e + 1 < q_len and norm_q[e + 1].isdigit():
                    return None
            parsed_num = _parse_number_raw(raw)
            claimed_num = _parse_exact_frac_str(val)
            if parsed_num is None or claimed_num is None or parsed_num != claimed_num:
                return None
            parsed_val = parsed_num
            num_spans.append((s, e))

        elif kind == "date":
            if before_ch.isalnum() or after_ch.isalnum():
                return None
            parsed_date = _parse_date_raw(raw)
            if parsed_date is None or parsed_date.isoformat() != val:
                return None
            parsed_val = parsed_date
            date_spans.append((s, e))

        elif kind == "unit":
            if before_ch.isalpha() or after_ch.isalpha():
                return None
            resolved = _resolve_unit_alias(raw)
            if resolved is None or resolved != val:
                return None
            parsed_val = resolved

        elif kind == "currency":
            if raw not in ("$", "USD") or val != "$":
                return None
            if raw == "USD" and (before_ch.isalpha() or after_ch.isalpha()):
                return None
            parsed_val = "$"

        elif kind == "variable":
            if len(raw) != 1 or not raw.isalpha():
                return None
            if before_ch.isalpha() or after_ch.isalpha():
                return None
            if val != raw.lower():
                return None
            parsed_val = val

        spans.append((s, e, kind))
        by_id[inp_id] = {
            "id": inp_id,
            "kind": kind,
            "raw": raw,
            "span": (s, e),
            "value": val,
            "parsed": parsed_val,
        }

    # Verify all spans are pairwise non-overlapping
    sorted_spans = sorted(spans, key=lambda t: (t[0], t[1]))
    for i in range(len(sorted_spans) - 1):
        if sorted_spans[i][1] > sorted_spans[i + 1][0]:
            return None

    # Whole-question numeric literal completeness: every number token in norm_q
    # outside grounded date spans must be covered by a grounded number input span.
    for m in _SCAN_NUM_RE.finditer(norm_q):
        ms, me = m.start(), m.end()
        if any(ds <= ms and me <= de for ds, de in date_spans):
            continue
        covered = any(ns <= ms and me <= ne for ns, ne in num_spans)
        if not covered:
            return None

    return by_id, [(s, e) for s, e, _ in sorted_spans]


# ---------------------------------------------------------------------------
# Step trace verification helpers
# ---------------------------------------------------------------------------

_ALLOWED_STRUCTURAL_CONSTS: dict[str, dict[str, Fraction]] = {
    "arithmetic": {"const:1": Fraction(1)},
    "percentage_ratio": {"const:100": Fraction(100), "const:1": Fraction(1)},
    "rate_work": {
        "const:1": Fraction(1),
        "const:60": Fraction(60),
        "const:3600": Fraction(3600),
        "const:1000": Fraction(1000),
    },
    "unit_conversion": {
        "const:9/5": Fraction(9, 5),
        "const:5/9": Fraction(5, 9),
        "const:32": Fraction(32),
        "const:27315/100": Fraction(27315, 100),
    },
    "date_calendar": {"const:7": Fraction(7)},
    "linear_equation": {"const:0": Fraction(0), "const:1": Fraction(1)},
}


def _verify_numeric_steps(
    domain: str,
    steps: Any,
    inputs_by_id: dict[str, dict[str, Any]],
    extra_consts: dict[str, Fraction] | None = None,
) -> dict[str, Fraction] | None:
    """Recompute every numeric step independently from grounded inputs & prior steps."""
    if not isinstance(steps, list) or not (1 <= len(steps) <= MAX_STEPS):
        return None

    env: dict[str, Fraction] = {}
    for inp_id, info in inputs_by_id.items():
        if info["kind"] == "number":
            env[inp_id] = info["parsed"]

    allowed_consts = dict(_ALLOWED_STRUCTURAL_CONSTS.get(domain, {}))
    if extra_consts:
        allowed_consts.update(extra_consts)

    step_vals: dict[str, Fraction] = {}
    for idx, step in enumerate(steps):
        if not isinstance(step, dict) or set(step.keys()) != STEP_KEYS:
            return None
        sid = step["id"]
        op = step["op"]
        args = step["args"]
        res_str = step["result"]

        if sid != f"s{idx}" or sid in env or sid in step_vals:
            return None
        if not isinstance(op, str) or not isinstance(args, list):
            return None
        if not all(isinstance(a, str) for a in args):
            return None

        resolved_args: list[Fraction] = []
        for a in args:
            if a in env:
                resolved_args.append(env[a])
            elif a in step_vals:
                resolved_args.append(step_vals[a])
            elif a in allowed_consts:
                resolved_args.append(allowed_consts[a])
            else:
                return None

        claimed = _parse_exact_frac_str(res_str)
        if claimed is None:
            return None

        computed: Fraction | None = None
        if op == "identity":
            if len(resolved_args) != 1:
                return None
            computed = resolved_args[0]
        elif op == "neg":
            if len(resolved_args) != 1:
                return None
            computed = -resolved_args[0]
        elif op == "add":
            if len(resolved_args) < 2:
                return None
            acc = Fraction(0)
            for v in resolved_args:
                acc += v
            computed = acc
        elif op == "sub":
            if len(resolved_args) != 2:
                return None
            computed = resolved_args[0] - resolved_args[1]
        elif op == "mul":
            if len(resolved_args) < 2:
                return None
            acc = Fraction(1)
            for v in resolved_args:
                acc *= v
                if not _frac_digits_ok(acc):
                    return None
            computed = acc
        elif op == "div":
            if len(resolved_args) != 2 or resolved_args[1] == 0:
                return None
            computed = resolved_args[0] / resolved_args[1]
        elif op == "pow":
            if len(resolved_args) != 2:
                return None
            computed = _safe_pow(resolved_args[0], resolved_args[1])
        else:
            return None

        if computed is None or not _frac_digits_ok(computed) or computed != claimed:
            return None

        step_vals[sid] = computed

    return step_vals


# ---------------------------------------------------------------------------
# Domain verifiers (each strictly independent)
# ---------------------------------------------------------------------------


def _verify_arithmetic(
    norm_q: str,
    kind: str,
    inputs_by_id: dict[str, dict[str, Any]],
    params: dict[str, Any],
    steps: list[dict[str, Any]],
    result: dict[str, Any],
    answer: str,
) -> bool:
    q_low = norm_q.lower()
    if kind == "expression":
        if set(params.keys()) != {"expr_span"}:
            return False
        es = params["expr_span"]
        if not isinstance(es, list) or len(es) != 2:
            return False
        s, e = es[0], es[1]
        if not (_is_true_int(s) and _is_true_int(e) and 0 <= s < e <= len(norm_q)):
            return False
        expr_str = norm_q[s:e]
        toks = _tokenize_arith_expr(expr_str)
        if not toks:
            return False
        # Verify all number inputs lie inside expr_span
        for info in inputs_by_id.values():
            if info["kind"] == "number":
                ns, ne = info["span"]
                if not (s <= ns and ne <= e):
                    return False
        expected_val = _ArithEval(toks).evaluate()
        if expected_val is None:
            return False
        step_vals = _verify_numeric_steps("arithmetic", steps, inputs_by_id)
        if step_vals is None:
            return False
        final_step = step_vals[f"s{len(steps) - 1}"]
        if final_step != expected_val:
            return False
        expected_ans = _format_canonical_number(expected_val)
        return (
            result["value"] == _frac_to_cert_str(expected_val)
            and result["unit"] is None
            and result["currency"] is None
            and result["format"] == "number"
            and answer == expected_ans
        )

    if kind == "word_total":
        if set(params.keys()) != {"pairs", "currency"}:
            return False
        pairs = params["pairs"]
        currency = params["currency"]
        if currency not in (None, "$"):
            return False
        if currency == "$" and "$" not in norm_q:
            return False
        if not isinstance(pairs, list) or not (1 <= len(pairs) <= 16):
            return False
        if not any(w in q_low for w in ("at ", "each", "cost", "total", "buy", "spend")):
            return False
        used_ids: set[str] = set()
        expected_total = Fraction(0)
        prev_pos = -1
        for pair in pairs:
            if not isinstance(pair, list) or len(pair) != 2:
                return False
            qid, pid = pair[0], pair[1]
            if qid not in inputs_by_id or pid not in inputs_by_id:
                return False
            if qid in used_ids or pid in used_ids or qid == pid:
                return False
            q_info, p_info = inputs_by_id[qid], inputs_by_id[pid]
            if q_info["kind"] != "number" or p_info["kind"] != "number":
                return False
            if not (prev_pos < q_info["span"][0] < p_info["span"][0]):
                return False
            prev_pos = p_info["span"][1]
            used_ids.add(qid)
            used_ids.add(pid)
            expected_total += q_info["parsed"] * p_info["parsed"]
        num_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "number"}
        if used_ids != num_ids:
            return False
        step_vals = _verify_numeric_steps("arithmetic", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected_total:
            return False
        expected_ans = _format_currency_or_number(expected_total, currency)
        return (
            result["value"] == _frac_to_cert_str(expected_total)
            and result["unit"] is None
            and result["currency"] == currency
            and result["format"] == ("currency" if currency else "number")
            and answer == expected_ans
        )

    if kind == "word_split":
        if set(params.keys()) != {"total_id", "divisor_id", "currency"}:
            return False
        tid, did, currency = params["total_id"], params["divisor_id"], params["currency"]
        if currency not in (None, "$"):
            return False
        if currency == "$" and "$" not in norm_q:
            return False
        if tid not in inputs_by_id or did not in inputs_by_id or tid == did:
            return False
        if not any(w in q_low for w in ("split", "divide", "share", "equally", "among", "between")):
            return False
        t_info, d_info = inputs_by_id[tid], inputs_by_id[did]
        if t_info["kind"] != "number" or d_info["kind"] != "number":
            return False
        if t_info["span"][0] >= d_info["span"][0]:
            return False
        if d_info["parsed"] <= 0:
            return False
        num_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "number"}
        if {tid, did} != num_ids:
            return False
        expected_val = t_info["parsed"] / d_info["parsed"]
        step_vals = _verify_numeric_steps("arithmetic", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected_val:
            return False
        expected_ans = _format_currency_or_number(expected_val, currency)
        return (
            result["value"] == _frac_to_cert_str(expected_val)
            and result["unit"] is None
            and result["currency"] == currency
            and result["format"] == ("currency" if currency else "number")
            and answer == expected_ans
        )

    if kind == "word_chain":
        if set(params.keys()) != {"start_id", "ops"}:
            return False
        start_id = params["start_id"]
        ops = params["ops"]
        if start_id not in inputs_by_id or inputs_by_id[start_id]["kind"] != "number":
            return False
        if not isinstance(ops, list) or not (1 <= len(ops) <= 16):
            return False
        op_cues = {
            "add": ("add", "plus", "increased by"),
            "sub": ("subtract", "minus", "take away", "decreased by"),
            "mul": ("multiply by", "multiplied by", "times"),
            "div": ("divide by", "divided by"),
        }
        cur = inputs_by_id[start_id]["parsed"]
        prev_end = inputs_by_id[start_id]["span"][1]
        used_ids = {start_id}
        for item in ops:
            if not isinstance(item, dict) or set(item.keys()) != {"op", "arg_id", "cue_span"}:
                return False
            op = item["op"]
            aid = item["arg_id"]
            cspan = item["cue_span"]
            if op not in op_cues or aid not in inputs_by_id or aid in used_ids:
                return False
            if inputs_by_id[aid]["kind"] != "number":
                return False
            if not isinstance(cspan, list) or len(cspan) != 2:
                return False
            cs, ce = cspan[0], cspan[1]
            if not (_is_true_int(cs) and _is_true_int(ce) and prev_end <= cs < ce <= inputs_by_id[aid]["span"][0]):
                return False
            cue_txt = norm_q[cs:ce].lower().strip()
            if cue_txt not in op_cues[op]:
                return False
            val = inputs_by_id[aid]["parsed"]
            if op == "add":
                cur = cur + val
            elif op == "sub":
                cur = cur - val
            elif op == "mul":
                cur = cur * val
            elif op == "div":
                if val == 0:
                    return False
                cur = cur / val
            if not _frac_digits_ok(cur):
                return False
            prev_end = inputs_by_id[aid]["span"][1]
            used_ids.add(aid)
        num_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "number"}
        if used_ids != num_ids:
            return False
        step_vals = _verify_numeric_steps("arithmetic", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != cur:
            return False
        expected_ans = _format_canonical_number(cur)
        return (
            result["value"] == _frac_to_cert_str(cur)
            and result["unit"] is None
            and result["currency"] is None
            and result["format"] == "number"
            and answer == expected_ans
        )

    if kind == "word_aggregate":
        if set(params.keys()) != {"agg", "arg_ids", "currency"}:
            return False
        agg = params["agg"]
        arg_ids = params["arg_ids"]
        currency = params["currency"]
        if currency not in (None, "$"):
            return False
        if currency == "$" and "$" not in norm_q:
            return False
        if agg not in ("sum", "product", "difference", "average"):
            return False
        if not isinstance(arg_ids, list) or len(arg_ids) < 2:
            return False
        if agg == "difference" and len(arg_ids) != 2:
            return False
        cue_map = {
            "sum": ("sum", "total"),
            "product": ("product",),
            "difference": ("difference",),
            "average": ("average", "mean"),
        }
        if not any(w in q_low for w in cue_map[agg]):
            return False
        vals: list[Fraction] = []
        prev_start = -1
        used: set[str] = set()
        for aid in arg_ids:
            if aid not in inputs_by_id or aid in used or inputs_by_id[aid]["kind"] != "number":
                return False
            st = inputs_by_id[aid]["span"][0]
            if st <= prev_start:
                return False
            prev_start = st
            used.add(aid)
            vals.append(inputs_by_id[aid]["parsed"])
        num_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "number"}
        if used != num_ids:
            return False
        if agg == "sum":
            expected_val = sum(vals, Fraction(0))
        elif agg == "product":
            expected_val = Fraction(1)
            for v in vals:
                expected_val *= v
        elif agg == "difference":
            expected_val = vals[0] - vals[1]
        else:
            expected_val = sum(vals, Fraction(0)) / Fraction(len(vals))
        extra = {"const:count": Fraction(len(vals))} if agg == "average" else None
        step_vals = _verify_numeric_steps("arithmetic", steps, inputs_by_id, extra_consts=extra)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected_val:
            return False
        expected_ans = _format_currency_or_number(expected_val, currency)
        return (
            result["value"] == _frac_to_cert_str(expected_val)
            and result["unit"] is None
            and result["currency"] == currency
            and result["format"] == ("currency" if currency else "number")
            and answer == expected_ans
        )

    return False


_INC_CUES = frozenset(
    {
        "increase",
        "increased",
        "increased by",
        "markup",
        "marked up",
        "marked up by",
        "mark up",
        "tax",
        "tip",
        "add",
        "plus",
        "raise",
        "raised",
        "raised by",
        "up",
        "up by",
        "more",
        "surcharge",
        "gain",
    }
)
_DEC_CUES = frozenset(
    {
        "decrease",
        "decreased",
        "decreased by",
        "off",
        "discount",
        "discounted",
        "discounted by",
        "markdown",
        "marked down",
        "marked down by",
        "reduce",
        "reduced",
        "reduced by",
        "minus",
        "down",
        "down by",
        "less",
        "drop",
        "dropped",
        "dropped by",
    }
)


def _has_percent_after(norm_q: str, end_pos: int) -> bool:
    tail = norm_q[end_pos : end_pos + 10].lstrip().lower()
    return tail.startswith("%") or tail.startswith("percent")


def _verify_percentage_ratio(
    norm_q: str,
    kind: str,
    inputs_by_id: dict[str, dict[str, Any]],
    params: dict[str, Any],
    steps: list[dict[str, Any]],
    result: dict[str, Any],
    answer: str,
) -> bool:
    q_low = norm_q.lower()
    num_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "number"}

    if kind == "percent_of":
        if set(params.keys()) != {"pct_id", "base_id", "currency"}:
            return False
        pid, bid, currency = params["pct_id"], params["base_id"], params["currency"]
        if currency not in (None, "$"):
            return False
        if currency == "$" and "$" not in norm_q:
            return False
        if {pid, bid} != num_ids or pid == bid:
            return False
        if not _has_percent_after(norm_q, inputs_by_id[pid]["span"][1]):
            return False
        if " of " not in f" {q_low} ":
            return False
        pct = inputs_by_id[pid]["parsed"]
        base = inputs_by_id[bid]["parsed"]
        expected = base * (pct / Fraction(100))
        step_vals = _verify_numeric_steps("percentage_ratio", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = _format_currency_or_number(expected, currency)
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] is None
            and result["currency"] == currency
            and result["format"] == ("currency" if currency else "number")
            and answer == expected_ans
        )

    if kind == "percent_adjust":
        if set(params.keys()) != {"base_id", "changes", "currency"}:
            return False
        bid = params["base_id"]
        changes = params["changes"]
        currency = params["currency"]
        if currency not in (None, "$"):
            return False
        if currency == "$" and "$" not in norm_q:
            return False
        if bid not in inputs_by_id or inputs_by_id[bid]["kind"] != "number":
            return False
        if not isinstance(changes, list) or not (1 <= len(changes) <= 8):
            return False
        cur = inputs_by_id[bid]["parsed"]
        used = {bid}
        prev_pct_pos = -1
        used_cue_spans: list[tuple[int, int]] = []
        for ch in changes:
            if not isinstance(ch, dict) or set(ch.keys()) != {"pct_id", "direction", "cue_span"}:
                return False
            pid = ch["pct_id"]
            direction = ch["direction"]
            cspan = ch["cue_span"]
            if pid not in inputs_by_id or pid in used or inputs_by_id[pid]["kind"] != "number":
                return False
            if direction not in ("increase", "decrease"):
                return False
            if not isinstance(cspan, list) or len(cspan) != 2:
                return False
            cs, ce = cspan[0], cspan[1]
            if not (_is_true_int(cs) and _is_true_int(ce) and 0 <= cs < ce <= len(norm_q)):
                return False
            if any(not (ce <= us or ue <= cs) for us, ue in used_cue_spans):
                return False
            used_cue_spans.append((cs, ce))
            cue = norm_q[cs:ce].lower().strip()
            if direction == "increase" and cue not in _INC_CUES:
                return False
            if direction == "decrease" and cue not in _DEC_CUES:
                return False
            p_span = inputs_by_id[pid]["span"]
            if not _has_percent_after(norm_q, p_span[1]):
                return False
            if p_span[0] <= prev_pct_pos:
                return False
            prev_pct_pos = p_span[1]
            pct = inputs_by_id[pid]["parsed"]
            if pct < 0:
                return False
            factor = Fraction(1) + pct / Fraction(100) if direction == "increase" else Fraction(1) - pct / Fraction(100)
            cur = cur * factor
            used.add(pid)
        if used != num_ids:
            return False
        step_vals = _verify_numeric_steps("percentage_ratio", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != cur:
            return False
        expected_ans = _format_currency_or_number(cur, currency)
        return (
            result["value"] == _frac_to_cert_str(cur)
            and result["unit"] is None
            and result["currency"] == currency
            and result["format"] == ("currency" if currency else "number")
            and answer == expected_ans
        )

    if kind == "percent_reverse":
        if set(params.keys()) != {"final_id", "pct_id", "direction", "cue_span", "currency"}:
            return False
        fid, pid = params["final_id"], params["pct_id"]
        direction = params["direction"]
        cspan = params["cue_span"]
        currency = params["currency"]
        if currency not in (None, "$"):
            return False
        if currency == "$" and "$" not in norm_q:
            return False
        if {fid, pid} != num_ids or fid == pid or direction not in ("increase", "decrease"):
            return False
        if not any(w in q_low for w in ("original", "before", "pre-tax", "pretax", "initial", "was the")):
            return False
        if not isinstance(cspan, list) or len(cspan) != 2:
            return False
        cs, ce = cspan[0], cspan[1]
        if not (_is_true_int(cs) and _is_true_int(ce) and 0 <= cs < ce <= len(norm_q)):
            return False
        cue = norm_q[cs:ce].lower().strip()
        if direction == "increase" and cue not in _INC_CUES:
            return False
        if direction == "decrease" and cue not in _DEC_CUES:
            return False
        if not _has_percent_after(norm_q, inputs_by_id[pid]["span"][1]):
            return False
        pct = inputs_by_id[pid]["parsed"]
        final_val = inputs_by_id[fid]["parsed"]
        factor = Fraction(1) + pct / Fraction(100) if direction == "increase" else Fraction(1) - pct / Fraction(100)
        if factor <= 0:
            return False
        expected = final_val / factor
        step_vals = _verify_numeric_steps("percentage_ratio", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = _format_currency_or_number(expected, currency)
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] is None
            and result["currency"] == currency
            and result["format"] == ("currency" if currency else "number")
            and answer == expected_ans
        )

    if kind == "percent_what":
        if set(params.keys()) != {"part_id", "whole_id"}:
            return False
        part_id, whole_id = params["part_id"], params["whole_id"]
        if {part_id, whole_id} != num_ids or part_id == whole_id:
            return False
        if "percent" not in q_low and "%" not in q_low:
            return False
        whole = inputs_by_id[whole_id]["parsed"]
        part = inputs_by_id[part_id]["parsed"]
        if whole == 0:
            return False
        # Verify "of <whole>" grounding
        w_start = inputs_by_id[whole_id]["span"][0]
        prefix = norm_q[:w_start].rstrip().lower()
        if not (prefix.endswith("of") or prefix.endswith("of $")):
            return False
        expected = (part / whole) * Fraction(100)
        step_vals = _verify_numeric_steps("percentage_ratio", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = f"{_format_canonical_number(expected)}%"
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] == "%"
            and result["currency"] is None
            and result["format"] == "percent"
            and answer == expected_ans
        )

    if kind == "percent_change":
        if set(params.keys()) != {"from_id", "to_id", "mode"}:
            return False
        fid, tid, mode = params["from_id"], params["to_id"], params["mode"]
        if {fid, tid} != num_ids or fid == tid or mode not in ("change", "increase", "decrease"):
            return False
        if mode == "increase" and "increase" not in q_low:
            return False
        if mode == "decrease" and "decrease" not in q_low:
            return False
        if mode == "change" and "change" not in q_low:
            return False
        f_span = inputs_by_id[fid]["span"]
        t_span = inputs_by_id[tid]["span"]
        if f_span[0] >= t_span[0]:
            return False
        if "from" not in norm_q[: f_span[0]].lower() or "to" not in norm_q[f_span[1] : t_span[0]].lower():
            return False
        f_val = inputs_by_id[fid]["parsed"]
        t_val = inputs_by_id[tid]["parsed"]
        if f_val <= 0:
            return False
        if mode == "decrease":
            if t_val > f_val:
                return False
            expected = ((f_val - t_val) / f_val) * Fraction(100)
        elif mode == "increase":
            if t_val < f_val:
                return False
            expected = ((t_val - f_val) / f_val) * Fraction(100)
        else:
            expected = ((t_val - f_val) / f_val) * Fraction(100)
        step_vals = _verify_numeric_steps("percentage_ratio", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = f"{_format_canonical_number(expected)}%"
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] == "%"
            and result["currency"] is None
            and result["format"] == "percent"
            and answer == expected_ans
        )

    if kind == "ratio_split":
        if set(params.keys()) != {"total_id", "part_ids", "currency"}:
            return False
        tid = params["total_id"]
        pids = params["part_ids"]
        currency = params["currency"]
        if currency not in (None, "$"):
            return False
        if currency == "$" and "$" not in norm_q:
            return False
        if "ratio" not in q_low or ":" not in norm_q:
            return False
        if tid not in inputs_by_id or not isinstance(pids, list) or not (2 <= len(pids) <= 8):
            return False
        used = {tid}
        parts: list[Fraction] = []
        for idx, pid in enumerate(pids):
            if pid not in inputs_by_id or pid in used or inputs_by_id[pid]["kind"] != "number":
                return False
            v = inputs_by_id[pid]["parsed"]
            if v <= 0:
                return False
            if idx > 0:
                prev_end = inputs_by_id[pids[idx - 1]]["span"][1]
                cur_start = inputs_by_id[pid]["span"][0]
                between = norm_q[prev_end:cur_start].strip()
                if between != ":":
                    return False
            parts.append(v)
            used.add(pid)
        if used != num_ids:
            return False
        total = inputs_by_id[tid]["parsed"]
        if total <= 0:
            return False
        denom = sum(parts, Fraction(0))
        shares = [total * p / denom for p in parts]
        step_vals = _verify_numeric_steps("percentage_ratio", steps, inputs_by_id)
        if step_vals is None:
            return False
        # Last len(parts) steps must be the exact shares in order
        if len(steps) < len(parts) + 1:
            return False
        for i, sh in enumerate(shares):
            sid = f"s{len(steps) - len(parts) + i}"
            if step_vals.get(sid) != sh:
                return False
        expected_ans = ", ".join(_format_currency_or_number(sh, currency) for sh in shares)
        expected_val_str = ", ".join(_frac_to_cert_str(sh) for sh in shares)
        return (
            result["value"] == expected_val_str
            and result["unit"] is None
            and result["currency"] == currency
            and result["format"] == "ratio_list"
            and answer == expected_ans
        )

    if kind == "proportion":
        if set(params.keys()) != {"a_id", "b_id", "c_id", "form", "currency"}:
            return False
        aid, bid, cid = params["a_id"], params["b_id"], params["c_id"]
        form = params["form"]
        currency = params["currency"]
        if currency not in (None, "$"):
            return False
        if currency == "$" and "$" not in norm_q:
            return False
        if form not in ("direct", "ratio_eq_right_num", "ratio_eq_right_den"):
            return False
        if {aid, bid, cid} != num_ids or len({aid, bid, cid}) != 3:
            return False
        a = inputs_by_id[aid]["parsed"]
        b = inputs_by_id[bid]["parsed"]
        c = inputs_by_id[cid]["parsed"]
        if form == "direct":
            if a <= 0:
                return False
            if not (inputs_by_id[aid]["span"][0] < inputs_by_id[bid]["span"][0] < inputs_by_id[cid]["span"][0]):
                return False
            expected = (b * c) / a
        elif form == "ratio_eq_right_num":
            # a : b = x : c  => x = a * c / b
            if b == 0 or ":" not in norm_q or "=" not in norm_q:
                return False
            if not (inputs_by_id[aid]["span"][0] < inputs_by_id[bid]["span"][0] < inputs_by_id[cid]["span"][0]):
                return False
            expected = (a * c) / b
        else:
            # a : b = c : x  => x = b * c / a
            if a == 0 or ":" not in norm_q or "=" not in norm_q:
                return False
            if not (inputs_by_id[aid]["span"][0] < inputs_by_id[bid]["span"][0] < inputs_by_id[cid]["span"][0]):
                return False
            expected = (b * c) / a
        step_vals = _verify_numeric_steps("percentage_ratio", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = _format_currency_or_number(expected, currency)
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] is None
            and result["currency"] == currency
            and result["format"] == ("currency" if currency else "number")
            and answer == expected_ans
        )

    return False


# ---------------------------------------------------------------------------
# Rate / work / EV electrical verifier
# ---------------------------------------------------------------------------

_SPEED_UNIT_TO_DIST_TIME: dict[str, tuple[str, str]] = {
    "km/h": ("km", "h"),
    "mph": ("mi", "h"),
    "m/s": ("m", "s"),
}

_TIME_UNIT_ALIASES: dict[str, str] = {
    "h": "h",
    "hr": "h",
    "hrs": "h",
    "hour": "h",
    "hours": "h",
    "min": "min",
    "mins": "min",
    "minute": "min",
    "minutes": "min",
    "s": "s",
    "sec": "s",
    "secs": "s",
    "second": "s",
    "seconds": "s",
    "day": "days",
    "days": "days",
}

_SPEED_UNIT_PATTERNS: dict[str, tuple[str, ...]] = {
    "km/h": ("km/h", "kmh", "kph", "km per hour", "kilometers per hour", "kilometres per hour"),
    "mph": ("mph", "mi/h", "miles per hour"),
    "m/s": ("m/s", "meters per second", "metres per second"),
}


def _check_adjacent_unit_text(norm_q: str, num_end: int, allowed_tokens: tuple[str, ...]) -> bool:
    tail = norm_q[num_end : num_end + 28].lstrip().lower()
    for tok in sorted(allowed_tokens, key=len, reverse=True):
        if tail.startswith(tok):
            after_idx = len(tok)
            if after_idx < len(tail) and tail[after_idx].isalpha():
                continue
            return True
    return False


def _time_to_base(val: Fraction, unit: str, base_unit: str) -> Fraction | None:
    to_sec = {
        "s": Fraction(1),
        "min": Fraction(60),
        "h": Fraction(3600),
        "days": Fraction(86400),
    }
    if unit not in to_sec or base_unit not in to_sec:
        return None
    return val * to_sec[unit] / to_sec[base_unit]


def _verify_rate_work(
    norm_q: str,
    kind: str,
    inputs_by_id: dict[str, dict[str, Any]],
    params: dict[str, Any],
    steps: list[dict[str, Any]],
    result: dict[str, Any],
    answer: str,
) -> bool:
    q_low = norm_q.lower()
    num_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "number"}

    if kind == "distance":
        if set(params.keys()) != {"speed_id", "speed_unit", "time_parts", "result_unit"}:
            return False
        sid = params["speed_id"]
        sunit = params["speed_unit"]
        tparts = params["time_parts"]
        runit = params["result_unit"]
        if sunit not in _SPEED_UNIT_TO_DIST_TIME or sid not in inputs_by_id:
            return False
        dist_u, time_u = _SPEED_UNIT_TO_DIST_TIME[sunit]
        if runit != dist_u:
            return False
        if not _check_adjacent_unit_text(norm_q, inputs_by_id[sid]["span"][1], _SPEED_UNIT_PATTERNS[sunit]):
            return False
        speed = inputs_by_id[sid]["parsed"]
        if speed <= 0:
            return False
        if not isinstance(tparts, list) or not (1 <= len(tparts) <= 3):
            return False
        used = {sid}
        total_time = Fraction(0)
        for tp in tparts:
            if not isinstance(tp, dict) or set(tp.keys()) != {"id", "unit"}:
                return False
            tid, tu = tp["id"], tp["unit"]
            if tid not in inputs_by_id or tid in used or tu not in ("h", "min", "s"):
                return False
            allowed_t = tuple(k for k, v in _TIME_UNIT_ALIASES.items() if v == tu)
            if not _check_adjacent_unit_text(norm_q, inputs_by_id[tid]["span"][1], allowed_t):
                return False
            tv = inputs_by_id[tid]["parsed"]
            if tv < 0:
                return False
            conv = _time_to_base(tv, tu, time_u)
            if conv is None:
                return False
            total_time += conv
            used.add(tid)
        if used != num_ids or total_time <= 0:
            return False
        expected = speed * total_time
        step_vals = _verify_numeric_steps("rate_work", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = f"{_format_canonical_number(expected)} {runit}"
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] == runit
            and result["currency"] is None
            and result["format"] == "quantity"
            and answer == expected_ans
        )

    if kind == "travel_time":
        if set(params.keys()) != {"dist_id", "dist_unit", "speed_id", "speed_unit", "result_unit"}:
            return False
        did, du = params["dist_id"], params["dist_unit"]
        sid, su = params["speed_id"], params["speed_unit"]
        ru = params["result_unit"]
        if su not in _SPEED_UNIT_TO_DIST_TIME or {did, sid} != num_ids or did == sid:
            return False
        speed_dist_u, speed_time_u = _SPEED_UNIT_TO_DIST_TIME[su]
        if du != speed_dist_u or ru != speed_time_u:
            return False
        dist_aliases = tuple(k for k, v in _UNIT_ALIASES.items() if v == du)
        if not _check_adjacent_unit_text(norm_q, inputs_by_id[did]["span"][1], dist_aliases):
            return False
        if not _check_adjacent_unit_text(norm_q, inputs_by_id[sid]["span"][1], _SPEED_UNIT_PATTERNS[su]):
            return False
        dist = inputs_by_id[did]["parsed"]
        speed = inputs_by_id[sid]["parsed"]
        if dist < 0 or speed <= 0:
            return False
        expected = dist / speed
        step_vals = _verify_numeric_steps("rate_work", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = f"{_format_canonical_number(expected)} {ru}"
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] == ru
            and result["currency"] is None
            and result["format"] == "quantity"
            and answer == expected_ans
        )

    if kind == "speed":
        if set(params.keys()) != {"dist_id", "dist_unit", "time_parts", "result_unit"}:
            return False
        did, du = params["dist_id"], params["dist_unit"]
        tparts = params["time_parts"]
        ru = params["result_unit"]
        if ru not in _SPEED_UNIT_TO_DIST_TIME or did not in inputs_by_id:
            return False
        expected_du, base_tu = _SPEED_UNIT_TO_DIST_TIME[ru]
        if du != expected_du:
            return False
        dist_aliases = tuple(k for k, v in _UNIT_ALIASES.items() if v == du)
        if not _check_adjacent_unit_text(norm_q, inputs_by_id[did]["span"][1], dist_aliases):
            return False
        dist = inputs_by_id[did]["parsed"]
        if dist < 0 or not isinstance(tparts, list) or not (1 <= len(tparts) <= 3):
            return False
        used = {did}
        total_time = Fraction(0)
        for tp in tparts:
            if not isinstance(tp, dict) or set(tp.keys()) != {"id", "unit"}:
                return False
            tid, tu = tp["id"], tp["unit"]
            if tid not in inputs_by_id or tid in used or tu not in ("h", "min", "s"):
                return False
            allowed_t = tuple(k for k, v in _TIME_UNIT_ALIASES.items() if v == tu)
            if not _check_adjacent_unit_text(norm_q, inputs_by_id[tid]["span"][1], allowed_t):
                return False
            tv = inputs_by_id[tid]["parsed"]
            if tv < 0:
                return False
            conv = _time_to_base(tv, tu, base_tu)
            if conv is None:
                return False
            total_time += conv
            used.add(tid)
        if used != num_ids or total_time <= 0:
            return False
        expected = dist / total_time
        step_vals = _verify_numeric_steps("rate_work", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = f"{_format_canonical_number(expected)} {ru}"
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] == ru
            and result["currency"] is None
            and result["format"] == "quantity"
            and answer == expected_ans
        )

    if kind == "combined_work":
        if set(params.keys()) != {"workers", "result_unit"}:
            return False
        workers = params["workers"]
        ru = params["result_unit"]
        if ru not in ("h", "min", "days"):
            return False
        if not isinstance(workers, list) or not (2 <= len(workers) <= 6):
            return False
        if not any(w in q_low for w in ("together", "combined", "both", "same time", "simultaneously")):
            return False
        has_drain_word = any(w in q_low for w in ("drain", "drains", "empty", "empties", "leak", "leaks"))
        used: set[str] = set()
        net_rate = Fraction(0)
        any_neg = False
        for w in workers:
            if not isinstance(w, dict) or set(w.keys()) != {"id", "unit", "sign"}:
                return False
            wid, wu, sign = w["id"], w["unit"], w["sign"]
            if wid not in inputs_by_id or wid in used or wu != ru:
                return False
            if sign not in (1, -1) or isinstance(sign, bool):
                return False
            if sign == -1:
                any_neg = True
            allowed_t = tuple(k for k, v in _TIME_UNIT_ALIASES.items() if v == wu)
            if not _check_adjacent_unit_text(norm_q, inputs_by_id[wid]["span"][1], allowed_t):
                return False
            tv = inputs_by_id[wid]["parsed"]
            if tv <= 0:
                return False
            net_rate += Fraction(sign, 1) / tv
            used.add(wid)
        if any_neg != has_drain_word:
            return False
        if used != num_ids or net_rate <= 0:
            return False
        expected = Fraction(1, 1) / net_rate
        step_vals = _verify_numeric_steps("rate_work", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = f"{_format_canonical_number(expected)} {ru}"
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] == ru
            and result["currency"] is None
            and result["format"] == "quantity"
            and answer == expected_ans
        )

    if kind == "electrical":
        if set(params.keys()) != {"subkind", "a_id", "a_unit", "b_id", "b_unit", "result_unit"}:
            return False
        sk = params["subkind"]
        aid, au = params["a_id"], params["a_unit"]
        bid, bu = params["b_id"], params["b_unit"]
        ru = params["result_unit"]
        if {aid, bid} != num_ids or aid == bid:
            return False
        a_val = inputs_by_id[aid]["parsed"]
        b_val = inputs_by_id[bid]["parsed"]
        if a_val <= 0 or b_val <= 0:
            return False

        # Verify units are adjacent to their grounded numbers
        for inp_id, u in ((aid, au), (bid, bu)):
            if u in ("h", "min", "s"):
                aliases = tuple(k for k, v in _TIME_UNIT_ALIASES.items() if v == u)
            else:
                aliases = tuple(k for k, v in _UNIT_ALIASES.items() if v == u)
            if not aliases or not _check_adjacent_unit_text(norm_q, inputs_by_id[inp_id]["span"][1], aliases):
                return False

        if sk == "power_from_va":
            if au != "V" or bu != "A" or ru not in ("W", "kW"):
                return False
            expected = a_val * b_val
            if ru == "kW":
                expected = expected / Fraction(1000)
        elif sk == "current_from_wv":
            if au not in ("W", "kW") or bu != "V" or ru != "A":
                return False
            watts = a_val * Fraction(1000) if au == "kW" else a_val
            expected = watts / b_val
        elif sk == "voltage_from_wa":
            if au not in ("W", "kW") or bu != "A" or ru != "V":
                return False
            watts = a_val * Fraction(1000) if au == "kW" else a_val
            expected = watts / b_val
        elif sk == "energy_from_vah":
            if au != "V" or bu != "Ah" or ru not in ("Wh", "kWh"):
                return False
            expected = a_val * b_val
            if ru == "kWh":
                expected = expected / Fraction(1000)
        elif sk == "energy_from_pt":
            if au not in ("W", "kW") or bu not in ("h", "min") or ru not in ("Wh", "kWh"):
                return False
            hours = b_val / Fraction(60) if bu == "min" else b_val
            wh = (a_val * Fraction(1000) if au == "kW" else a_val) * hours
            expected = wh / Fraction(1000) if ru == "kWh" else wh
        elif sk == "charge_time":
            if au not in ("Wh", "kWh") or bu not in ("W", "kW") or ru != "h":
                return False
            wh = a_val * Fraction(1000) if au == "kWh" else a_val
            w = b_val * Fraction(1000) if bu == "kW" else b_val
            expected = wh / w
        else:
            return False

        step_vals = _verify_numeric_steps("rate_work", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = f"{_format_canonical_number(expected)} {ru}"
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] == ru
            and result["currency"] is None
            and result["format"] == "quantity"
            and answer == expected_ans
        )

    return False


# ---------------------------------------------------------------------------
# Unit conversion verifier
# ---------------------------------------------------------------------------


def _verify_unit_conversion(
    norm_q: str,
    kind: str,
    inputs_by_id: dict[str, dict[str, Any]],
    params: dict[str, Any],
    steps: list[dict[str, Any]],
    result: dict[str, Any],
    answer: str,
) -> bool:
    num_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "number"}
    unit_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "unit"}

    if kind == "linear":
        if set(params.keys()) != {"value_id", "from_unit_id", "to_unit_id", "dimension", "factor"}:
            return False
        vid = params["value_id"]
        fuid = params["from_unit_id"]
        tuid = params["to_unit_id"]
        dim = params["dimension"]
        claimed_factor = _parse_exact_frac_str(params["factor"])
        if claimed_factor is None or claimed_factor <= 0:
            return False
        if {vid} != num_ids or {fuid, tuid} != unit_ids or fuid == tuid:
            return False

        val = inputs_by_id[vid]["parsed"]
        from_u = inputs_by_id[fuid]["parsed"]
        to_u = inputs_by_id[tuid]["parsed"]
        if from_u not in _UNIT_SPEC or to_u not in _UNIT_SPEC:
            return False
        dim_from, fac_from = _UNIT_SPEC[from_u]
        dim_to, fac_to = _UNIT_SPEC[to_u]
        if dim_from != dim_to or dim_from != dim:
            return False
        if dim in _NON_NEGATIVE_DIMENSIONS and val < 0:
            return False

        # Verify numeric value is immediately adjacent to from_unit (never to_unit)
        v_end = inputs_by_id[vid]["span"][1]
        fu_start = inputs_by_id[fuid]["span"][0]
        between = norm_q[v_end:fu_start]
        if fu_start < v_end or between.strip() != "":
            return False

        exact_factor = fac_from / fac_to
        if claimed_factor != exact_factor:
            return False

        expected = val * exact_factor
        step_vals = _verify_numeric_steps(
            "unit_conversion", steps, inputs_by_id, extra_consts={"const:factor": exact_factor}
        )
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = f"{_format_canonical_number(expected)} {to_u}"
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] == to_u
            and result["currency"] is None
            and result["format"] == "quantity"
            and answer == expected_ans
        )

    if kind == "temperature":
        if set(params.keys()) != {"value_id", "from_unit_id", "to_unit_id", "dimension"}:
            return False
        vid = params["value_id"]
        fuid = params["from_unit_id"]
        tuid = params["to_unit_id"]
        if params["dimension"] != "temperature":
            return False
        if {vid} != num_ids or {fuid, tuid} != unit_ids or fuid == tuid:
            return False

        val = inputs_by_id[vid]["parsed"]
        from_u = inputs_by_id[fuid]["parsed"]
        to_u = inputs_by_id[tuid]["parsed"]
        if from_u not in _TEMP_UNITS or to_u not in _TEMP_UNITS:
            return False

        # Verify numeric value is adjacent to from_unit
        v_end = inputs_by_id[vid]["span"][1]
        fu_start = inputs_by_id[fuid]["span"][0]
        if fu_start < v_end or norm_q[v_end:fu_start].strip() != "":
            return False

        # Enforce absolute zero
        if from_u == "K":
            kelvin = val
        elif from_u == "\u00b0C":
            kelvin = val + Fraction(27315, 100)
        else:
            kelvin = (val - Fraction(32)) * Fraction(5, 9) + Fraction(27315, 100)
        if kelvin < 0:
            return False

        if from_u == to_u:
            expected = val
        elif from_u == "\u00b0C" and to_u == "\u00b0F":
            expected = val * Fraction(9, 5) + Fraction(32)
        elif from_u == "\u00b0F" and to_u == "\u00b0C":
            expected = (val - Fraction(32)) * Fraction(5, 9)
        elif from_u == "\u00b0C" and to_u == "K":
            expected = val + Fraction(27315, 100)
        elif from_u == "K" and to_u == "\u00b0C":
            expected = val - Fraction(27315, 100)
        elif from_u == "\u00b0F" and to_u == "K":
            expected = (val - Fraction(32)) * Fraction(5, 9) + Fraction(27315, 100)
        elif from_u == "K" and to_u == "\u00b0F":
            expected = (val - Fraction(27315, 100)) * Fraction(9, 5) + Fraction(32)
        else:
            return False

        step_vals = _verify_numeric_steps("unit_conversion", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != expected:
            return False
        expected_ans = f"{_format_canonical_number(expected)} {to_u}"
        return (
            result["value"] == _frac_to_cert_str(expected)
            and result["unit"] == to_u
            and result["currency"] is None
            and result["format"] == "quantity"
            and answer == expected_ans
        )

    return False


# ---------------------------------------------------------------------------
# Date & calendar verifier
# ---------------------------------------------------------------------------

_AFTER_CUES = frozenset({"after", "from", "later", "add", "plus", "ahead of"})
_BEFORE_CUES = frozenset({"before", "ago", "earlier", "subtract", "minus", "prior to"})


def _verify_date_calendar(
    norm_q: str,
    kind: str,
    inputs_by_id: dict[str, dict[str, Any]],
    params: dict[str, Any],
    steps: list[dict[str, Any]],
    result: dict[str, Any],
    answer: str,
) -> bool:
    q_low = norm_q.lower()
    date_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "date"}
    num_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "number"}

    if not isinstance(steps, list) or not (1 <= len(steps) <= 8):
        return False

    if kind == "days_between":
        if set(params.keys()) != {"start_id", "end_id", "business"}:
            return False
        sid, eid, biz = params["start_id"], params["end_id"], params["business"]
        if not isinstance(biz, bool) or num_ids or {sid, eid} != date_ids or sid == eid:
            return False
        if not any(w in q_low for w in ("between", "from", "until", "till")):
            return False
        has_biz_word = any(w in q_low for w in ("business day", "working day", "workday", "weekday"))
        if biz != has_biz_word:
            return False
        d1: datetime.date = inputs_by_id[sid]["parsed"]
        d2: datetime.date = inputs_by_id[eid]["parsed"]
        expected = _count_business_days_between(d1, d2) if biz else abs((d2 - d1).days)
        # Verify single calendar step
        if len(steps) != 1:
            return False
        st = steps[0]
        expected_op = "business_days_between" if biz else "days_between"
        if (
            not isinstance(st, dict)
            or set(st.keys()) != STEP_KEYS
            or st["id"] != "s0"
            or st["op"] != expected_op
            or st["args"] != [sid, eid]
            or st["result"] != str(expected)
        ):
            return False
        unit_label = "business days" if biz else "days"
        expected_ans = f"{expected} {unit_label}"
        return (
            result["value"] == str(expected)
            and result["unit"] == unit_label
            and result["currency"] is None
            and result["format"] == "quantity"
            and answer == expected_ans
        )

    if kind == "date_offset":
        if set(params.keys()) != {"base_id", "amount_id", "unit", "direction", "cue_span"}:
            return False
        bid = params["base_id"]
        aid = params["amount_id"]
        unit = params["unit"]
        direction = params["direction"]
        cspan = params["cue_span"]
        if {bid} != date_ids or {aid} != num_ids:
            return False
        if unit not in ("days", "weeks", "business_days") or direction not in ("after", "before"):
            return False
        if not isinstance(cspan, list) or len(cspan) != 2:
            return False
        cs, ce = cspan[0], cspan[1]
        if not (_is_true_int(cs) and _is_true_int(ce) and 0 <= cs < ce <= len(norm_q)):
            return False
        cue = norm_q[cs:ce].lower().strip()
        if direction == "after" and cue not in _AFTER_CUES:
            return False
        if direction == "before" and cue not in _BEFORE_CUES:
            return False
        has_biz = any(w in q_low for w in ("business day", "working day", "workday"))
        has_week = "week" in q_low
        if unit == "business_days" and not has_biz:
            return False
        if unit == "weeks" and not has_week:
            return False
        if unit == "days" and (has_biz or has_week):
            return False

        amt_frac: Fraction = inputs_by_id[aid]["parsed"]
        if amt_frac.denominator != 1:
            return False
        amt = amt_frac.numerator
        if amt < 0 or amt > MAX_DATE_OFFSET_DAYS:
            return False
        base_d: datetime.date = inputs_by_id[bid]["parsed"]
        sign = 1 if direction == "after" else -1
        try:
            if unit == "days":
                expected_date = base_d + datetime.timedelta(days=sign * amt)
            elif unit == "weeks":
                if amt * 7 > MAX_DATE_OFFSET_DAYS:
                    return False
                expected_date = base_d + datetime.timedelta(days=sign * amt * 7)
            else:
                expected_date = _add_business_days(base_d, amt, sign)
        except OverflowError:
            return False

        expected_iso = expected_date.isoformat()
        if len(steps) != 1:
            return False
        st = steps[0]
        expected_op = f"date_{direction}_{unit}"
        if (
            not isinstance(st, dict)
            or set(st.keys()) != STEP_KEYS
            or st["id"] != "s0"
            or st["op"] != expected_op
            or st["args"] != [bid, aid]
            or st["result"] != expected_iso
        ):
            return False
        return (
            result["value"] == expected_iso
            and result["unit"] is None
            and result["currency"] is None
            and result["format"] == "iso_date"
            and answer == expected_iso
        )

    if kind == "day_of_week":
        if set(params.keys()) != {"date_id"}:
            return False
        did = params["date_id"]
        if {did} != date_ids or num_ids:
            return False
        if not any(w in q_low for w in ("day of the week", "day of week", "what day")):
            return False
        d: datetime.date = inputs_by_id[did]["parsed"]
        expected_day = _WEEKDAY_NAMES[d.weekday()]
        if len(steps) != 1:
            return False
        st = steps[0]
        if (
            not isinstance(st, dict)
            or set(st.keys()) != STEP_KEYS
            or st["id"] != "s0"
            or st["op"] != "weekday"
            or st["args"] != [did]
            or st["result"] != expected_day
        ):
            return False
        return (
            result["value"] == expected_day
            and result["unit"] is None
            and result["currency"] is None
            and result["format"] == "weekday"
            and answer == expected_day
        )

    return False


# ---------------------------------------------------------------------------
# Linear equation verifier (1-var & 2-var, symbolic & word problems)
# ---------------------------------------------------------------------------


def _verify_linear_equation(
    norm_q: str,
    kind: str,
    inputs_by_id: dict[str, dict[str, Any]],
    params: dict[str, Any],
    steps: list[dict[str, Any]],
    result: dict[str, Any],
    answer: str,
) -> bool:
    q_low = norm_q.lower()
    num_ids = {k for k, v in inputs_by_id.items() if v["kind"] == "number"}

    if kind == "linear_1var_symbolic":
        if set(params.keys()) != {"var", "eq_span", "a", "rhs"}:
            return False
        var = params["var"]
        eq_span = params["eq_span"]
        claimed_a = _parse_exact_frac_str(params["a"])
        claimed_rhs = _parse_exact_frac_str(params["rhs"])
        if not isinstance(var, str) or len(var) != 1 or not var.islower():
            return False
        if claimed_a is None or claimed_rhs is None or claimed_a == 0:
            return False
        if not isinstance(eq_span, list) or len(eq_span) != 2:
            return False
        s, e = eq_span[0], eq_span[1]
        if not (_is_true_int(s) and _is_true_int(e) and 0 <= s < e <= len(norm_q)):
            return False
        # All number inputs must lie inside eq_span
        for nid in num_ids:
            ns, ne = inputs_by_id[nid]["span"]
            if not (s <= ns and ne <= e):
                return False
        parsed_eq = _parse_linear_equation_str(norm_q[s:e])
        if parsed_eq is None:
            return False
        coeffs, rhs = parsed_eq
        if set(coeffs.keys()) != {var}:
            return False
        a = coeffs[var]
        if a == 0 or a != claimed_a or rhs != claimed_rhs:
            return False
        sol = rhs / a
        # Independent substitution check: a * sol == rhs
        if a * sol != rhs:
            return False
        step_vals = _verify_numeric_steps(
            "linear_equation",
            steps,
            inputs_by_id,
            extra_consts={"const:a": a, "const:rhs": rhs},
        )
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != sol:
            return False
        expected_ans = f"{var} = {_format_canonical_number(sol)}"
        return (
            result["value"] == _frac_to_cert_str(sol)
            and result["unit"] is None
            and result["currency"] is None
            and result["format"] == "linear_1var"
            and answer == expected_ans
        )

    if kind == "linear_1var_word":
        if set(params.keys()) != {"template", "arg_ids", "sign"}:
            return False
        tpl = params["template"]
        arg_ids = params["arg_ids"]
        sign = params["sign"]
        if not isinstance(arg_ids, list) or set(arg_ids) != num_ids or len(set(arg_ids)) != len(arg_ids):
            return False
        if tpl == "mult_add_eq":
            # m * x + sign * b = c
            if len(arg_ids) != 3 or sign not in (1, -1) or isinstance(sign, bool):
                return False
            m_val = inputs_by_id[arg_ids[0]]["parsed"]
            b_val = inputs_by_id[arg_ids[1]]["parsed"]
            c_val = inputs_by_id[arg_ids[2]]["parsed"]
            if m_val == 0:
                return False
            if sign == 1 and not any(w in q_low for w in ("plus", "increased by", "more than", "added to", "and")):
                return False
            if sign == -1 and not any(w in q_low for w in ("minus", "decreased by", "less than", "subtract")):
                return False
            rhs = c_val - sign * b_val
            sol = rhs / m_val
            if m_val * sol + sign * b_val != c_val:
                return False
        elif tpl == "both_sides_1var":
            # a1*x + s1*b1 = a2*x + s2*b2 where params["sign"] is [s1, s2]
            if len(arg_ids) != 4 or not isinstance(sign, list) or len(sign) != 2:
                return False
            s1, s2 = sign[0], sign[1]
            if s1 not in (1, -1) or s2 not in (1, -1) or isinstance(s1, bool) or isinstance(s2, bool):
                return False
            a1 = inputs_by_id[arg_ids[0]]["parsed"]
            b1 = inputs_by_id[arg_ids[1]]["parsed"]
            a2 = inputs_by_id[arg_ids[2]]["parsed"]
            b2 = inputs_by_id[arg_ids[3]]["parsed"]
            net_a = a1 - a2
            if net_a == 0:
                return False
            net_rhs = s2 * b2 - s1 * b1
            sol = net_rhs / net_a
            if a1 * sol + s1 * b1 != a2 * sol + s2 * b2:
                return False
        else:
            return False

        step_vals = _verify_numeric_steps("linear_equation", steps, inputs_by_id)
        if step_vals is None or step_vals[f"s{len(steps) - 1}"] != sol:
            return False
        expected_ans = _format_canonical_number(sol)
        return (
            result["value"] == _frac_to_cert_str(sol)
            and result["unit"] is None
            and result["currency"] is None
            and result["format"] == "number"
            and answer == expected_ans
        )

    if kind == "linear_2var_symbolic":
        if set(params.keys()) != {"vars", "eq_spans", "matrix"}:
            return False
        vlist = params["vars"]
        eq_spans = params["eq_spans"]
        matrix = params["matrix"]
        if (
            not isinstance(vlist, list)
            or len(vlist) != 2
            or not all(isinstance(v, str) and len(v) == 1 and v.islower() for v in vlist)
            or vlist[0] >= vlist[1]
        ):
            return False
        if not isinstance(eq_spans, list) or len(eq_spans) != 2:
            return False
        if not isinstance(matrix, list) or len(matrix) != 2:
            return False

        parsed_rows: list[tuple[Fraction, Fraction, Fraction]] = []
        v1, v2 = vlist[0], vlist[1]
        span_bounds: list[tuple[int, int]] = []
        for idx in range(2):
            sp = eq_spans[idx]
            row = matrix[idx]
            if not isinstance(sp, list) or len(sp) != 2 or not isinstance(row, list) or len(row) != 3:
                return False
            s, e = sp[0], sp[1]
            if not (_is_true_int(s) and _is_true_int(e) and 0 <= s < e <= len(norm_q)):
                return False
            span_bounds.append((s, e))
            peq = _parse_linear_equation_str(norm_q[s:e])
            if peq is None:
                return False
            coeffs, rhs = peq
            if not set(coeffs.keys()).issubset({v1, v2}):
                return False
            a = coeffs.get(v1, Fraction(0))
            b = coeffs.get(v2, Fraction(0))
            ca = _parse_exact_frac_str(row[0])
            cb = _parse_exact_frac_str(row[1])
            cc = _parse_exact_frac_str(row[2])
            if ca != a or cb != b or cc != rhs:
                return False
            parsed_rows.append((a, b, rhs))

        # Spans must be disjoint and cover all number inputs
        if span_bounds[0][1] > span_bounds[1][0]:
            return False
        for nid in num_ids:
            ns, ne = inputs_by_id[nid]["span"]
            if not any(s <= ns and ne <= e for s, e in span_bounds):
                return False

        (a1, b1, c1), (a2, b2, c2) = parsed_rows
        det = a1 * b2 - a2 * b1
        if det == 0:
            return False
        x_sol = (c1 * b2 - c2 * b1) / det
        y_sol = (a1 * c2 - a2 * c1) / det
        # Independent substitution back into BOTH equations
        if a1 * x_sol + b1 * y_sol != c1 or a2 * x_sol + b2 * y_sol != c2:
            return False

        extra = {
            "const:a1": a1,
            "const:b1": b1,
            "const:c1": c1,
            "const:a2": a2,
            "const:b2": b2,
            "const:c2": c2,
        }
        step_vals = _verify_numeric_steps("linear_equation", steps, inputs_by_id, extra_consts=extra)
        if step_vals is None or len(steps) < 2:
            return False
        if step_vals[f"s{len(steps) - 2}"] != x_sol or step_vals[f"s{len(steps) - 1}"] != y_sol:
            return False
        expected_ans = f"{v1} = {_format_canonical_number(x_sol)}, {v2} = {_format_canonical_number(y_sol)}"
        expected_val = f"{_frac_to_cert_str(x_sol)}, {_frac_to_cert_str(y_sol)}"
        return (
            result["value"] == expected_val
            and result["unit"] is None
            and result["currency"] is None
            and result["format"] == "linear_2var"
            and answer == expected_ans
        )

    if kind == "linear_2var_word":
        if set(params.keys()) != {"template", "arg_ids", "labels"}:
            return False
        tpl = params["template"]
        arg_ids = params["arg_ids"]
        labels = params["labels"]
        if not isinstance(arg_ids, list) or set(arg_ids) != num_ids or len(set(arg_ids)) != len(arg_ids):
            return False
        if not isinstance(labels, list) or len(labels) != 2 or not all(isinstance(x, str) and x for x in labels):
            return False
        if tpl == "sum_diff":
            if len(arg_ids) != 2 or labels != ["x", "y"] or "sum" not in q_low or "difference" not in q_low:
                return False
            if inputs_by_id[arg_ids[0]]["span"][0] >= inputs_by_id[arg_ids[1]]["span"][0]:
                return False
            s_val = inputs_by_id[arg_ids[0]]["parsed"]
            d_val = inputs_by_id[arg_ids[1]]["parsed"]
            x_sol = (s_val + d_val) / Fraction(2)
            y_sol = (s_val - d_val) / Fraction(2)
            if x_sol + y_sol != s_val or x_sol - y_sol != d_val:
                return False
            extra = {"const:2": Fraction(2)}
        elif tpl == "sum_more":
            if len(arg_ids) != 2 or labels != ["x", "y"] or "more than" not in q_low:
                return False
            if inputs_by_id[arg_ids[0]]["span"][0] >= inputs_by_id[arg_ids[1]]["span"][0]:
                return False
            s_val = inputs_by_id[arg_ids[0]]["parsed"]
            d_val = inputs_by_id[arg_ids[1]]["parsed"]
            x_sol = (s_val + d_val) / Fraction(2)
            y_sol = (s_val - d_val) / Fraction(2)
            if x_sol + y_sol != s_val or x_sol - y_sol != d_val:
                return False
            extra = {"const:2": Fraction(2)}
        elif tpl == "ticket_mix":
            # p1*x + p2*y = total_cost, x + y = total_count
            if len(arg_ids) != 4:
                return False
            pos_l0 = q_low.find(labels[0].lower())
            pos_l1 = q_low.find(labels[1].lower())
            if pos_l0 < 0 or pos_l1 < 0 or pos_l0 >= pos_l1 or labels[0].lower() == labels[1].lower():
                return False
            if not (
                inputs_by_id[arg_ids[0]]["span"][0]
                < inputs_by_id[arg_ids[1]]["span"][0]
                < inputs_by_id[arg_ids[2]]["span"][0]
                < inputs_by_id[arg_ids[3]]["span"][0]
            ):
                return False
            p1 = inputs_by_id[arg_ids[0]]["parsed"]
            p2 = inputs_by_id[arg_ids[1]]["parsed"]
            cnt = inputs_by_id[arg_ids[2]]["parsed"]
            cost = inputs_by_id[arg_ids[3]]["parsed"]
            det = p1 - p2
            if det == 0:
                return False
            x_sol = (cost - p2 * cnt) / det
            y_sol = cnt - x_sol
            if x_sol < 0 or y_sol < 0 or x_sol.denominator != 1 or y_sol.denominator != 1:
                return False
            if x_sol + y_sol != cnt or p1 * x_sol + p2 * y_sol != cost:
                return False
            extra = None
        else:
            return False

        step_vals = _verify_numeric_steps("linear_equation", steps, inputs_by_id, extra_consts=extra)
        if step_vals is None or len(steps) < 2:
            return False
        if step_vals[f"s{len(steps) - 2}"] != x_sol or step_vals[f"s{len(steps) - 1}"] != y_sol:
            return False
        expected_ans = f"{labels[0]} = {_format_canonical_number(x_sol)}, {labels[1]} = {_format_canonical_number(y_sol)}"
        expected_val = f"{_frac_to_cert_str(x_sol)}, {_frac_to_cert_str(y_sol)}"
        return (
            result["value"] == expected_val
            and result["unit"] is None
            and result["currency"] is None
            and result["format"] == "linear_2var"
            and answer == expected_ans
        )

    return False


# ---------------------------------------------------------------------------
# Public entrypoint (strict fail-closed)
# ---------------------------------------------------------------------------


def verify_certificate(question: str, certificate: dict, answer: str) -> bool:
    """Independently verify (question, certificate, answer) from first principles.

    Returns True ONLY if every structural, grounding, domain, mathematical, and
    canonical formatting invariant passes. Fails closed (returns False) on any
    error, mismatch, tampering, or ambiguity.
    """
    try:
        if not isinstance(question, str) or not isinstance(certificate, dict) or not isinstance(answer, str):
            return False
        if not answer or len(answer) > MAX_RESULT_DIGITS + 128:
            return False
        if not _check_json_primitives(certificate):
            return False

        norm_q = _normalize_question_strict(question)
        if norm_q is None:
            return False

        if set(certificate.keys()) != CERT_TOP_KEYS:
            return False
        if certificate["cert_version"] != "stage1_v2":
            return False

        domain = certificate["domain"]
        kind = certificate["kind"]
        params = certificate["params"]
        steps = certificate["steps"]
        result = certificate["result"]

        if domain not in VALID_DOMAINS:
            return False
        if not isinstance(kind, str) or not kind:
            return False
        if not isinstance(params, dict):
            return False
        if not isinstance(result, dict) or set(result.keys()) != RESULT_KEYS:
            return False
        if not isinstance(result["value"], str) or not result["value"]:
            return False
        if result["unit"] is not None and not isinstance(result["unit"], str):
            return False
        if result["currency"] is not None and not isinstance(result["currency"], str):
            return False
        if not isinstance(result["format"], str):
            return False

        grounded = _verify_inputs_grounding(norm_q, certificate["inputs"])
        if grounded is None:
            return False
        inputs_by_id, _ = grounded

        if domain == "arithmetic":
            return _verify_arithmetic(norm_q, kind, inputs_by_id, params, steps, result, answer)
        if domain == "percentage_ratio":
            return _verify_percentage_ratio(norm_q, kind, inputs_by_id, params, steps, result, answer)
        if domain == "rate_work":
            return _verify_rate_work(norm_q, kind, inputs_by_id, params, steps, result, answer)
        if domain == "unit_conversion":
            return _verify_unit_conversion(norm_q, kind, inputs_by_id, params, steps, result, answer)
        if domain == "date_calendar":
            return _verify_date_calendar(norm_q, kind, inputs_by_id, params, steps, result, answer)
        if domain == "linear_equation":
            return _verify_linear_equation(norm_q, kind, inputs_by_id, params, steps, result, answer)
        return False
    except Exception:
        return False
