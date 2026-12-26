"""Stage 1 reasoning engine.

Deep is the default. Exact questions go to a tool. Open questions can use a
model, then a check. Chat may hand an ordinary question to the existing
grounded answer path after the engine has classified it. That hand-off is
recorded on the result. It is not a second hidden answer.
"""

from __future__ import annotations

import ast
import json
import operator
import os
import re
import threading
import time
import unicodedata
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = REPO_ROOT / "config" / "reasoning.json"
BENCHMARK_PATH = REPO_ROOT / "docs" / "reasoning-benchmarks.json"
ABSTAIN = "I can't verify an answer for this. No checked result is available."

_PROFILES = {
    "deep": {"max_steps": 6, "max_model_calls": 8, "max_retries": 1, "timeout_s": 180},
    "fast": {"max_steps": 2, "max_model_calls": 1, "max_retries": 0, "timeout_s": 25},
}
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_LENGTH_TO_M = {
    "mm": 0.001,
    "cm": 0.01,
    "m": 1.0,
    "km": 1000.0,
    "in": 0.0254,
    "ft": 0.3048,
    "mi": 1609.344,
}
_MASS_TO_G = {"mg": 0.001, "g": 1.0, "kg": 1000.0, "oz": 28.349523125, "lb": 453.59237}
_TIME_TO_S = {"s": 1.0, "sec": 1.0, "min": 60.0, "h": 3600.0, "hour": 3600.0, "hours": 3600.0}
_BYTES = {"b": 1.0, "kb": 1000.0, "mb": 1000.0 ** 2, "gb": 1000.0 ** 3, "kib": 1024.0, "mib": 1024.0 ** 2, "gib": 1024.0 ** 3}
_UNIT_ALIASES = {
    "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
    "gram": "g", "grams": "g", "kilogram": "kg", "kilograms": "kg",
    "pound": "lb", "pounds": "lb", "ounce": "oz", "ounces": "oz",
    "second": "s", "seconds": "s", "minute": "min", "minutes": "min",
    "celsius": "c", "fahrenheit": "f",
}


def load_config() -> dict[str, Any]:
    try:
        loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        loaded = {}
    profiles = dict(_PROFILES)
    for name, budget in (loaded.get("profiles") or {}).items():
        if name in profiles and isinstance(budget, dict):
            profiles[name] = {**profiles[name], **{k: budget[k] for k in profiles[name] if k in budget}}
    default = str(loaded.get("default_profile") or "deep").strip().lower()
    if default not in profiles:
        default = "deep"
    return {
        "default_profile": default,
        "profiles": profiles,
        "latency_note": str(loaded.get("latency_note") or ""),
    }


def resolve_profile(profile: str | None) -> str:
    """Explicit argument wins, then BRAIN_REASON_PROFILE, then config. The file default is deep."""
    if profile is not None and str(profile).strip():
        cleaned = str(profile).strip().lower()
        if cleaned not in {"deep", "fast"}:
            raise ValueError("profile must be 'deep' or 'fast'.")
        return cleaned
    env = (os.environ.get("BRAIN_REASON_PROFILE") or "").strip().lower()
    if env in {"deep", "fast"}:
        return env
    return load_config()["default_profile"]


def budget_for(profile: str | None) -> dict[str, float]:
    name = resolve_profile(profile)
    return {"name": name, **load_config()["profiles"][name]}


def server_instructions() -> str:
    note = load_config()["latency_note"]
    return (
        "Use this brain's tools and memory for the owner's notes. "
        "Do not route your own reasoning through the local reason tool before every plan or build. "
        "Deep reasoning is the default for this brain's own chat and for callers that use the reason tool. "
        "Omit profile to use deep. Pass profile fast only when the caller explicitly wants the smaller budget. "
        "The reason tool checks arithmetic, dates, and units. "
        "A result is verified only when an independent check says so; otherwise say it was not verified. "
        + note
    )


def _format_fraction(numer: int, denom: int) -> str:
    if denom < 0:
        numer, denom = -numer, -denom
    if denom == 0:
        raise ValueError("non-finite result")
    if denom == 1:
        return str(numer)
    return f"{numer}/{denom}"


def _fraction_to_decimal(numer: int, denom: int) -> str | None:
    """Exact decimal text when the fraction terminates. Otherwise None."""
    if denom < 0:
        numer, denom = -numer, -denom
    a, b = abs(numer), abs(denom)
    while b:
        a, b = b, a % b
    numer //= a or 1
    denom //= a or 1
    factor = abs(denom)
    while factor % 2 == 0:
        factor //= 2
    while factor % 5 == 0:
        factor //= 5
    if factor != 1:
        return None
    sign = "-" if numer < 0 else ""
    numer = abs(numer)
    whole, rem = divmod(numer, denom)
    if rem == 0:
        return sign + str(whole)
    digits: list[str] = []
    while rem and len(digits) < 24:
        rem *= 10
        digits.append(str(rem // denom))
        rem %= denom
    if rem:
        return None
    return sign + str(whole) + "." + "".join(digits)


def _format_number(value: Any, *, prefer_decimal: bool = False) -> str:
    """One format for SymPy values and for the restricted evaluator.

    Exact ratios stay as fractions. A decimal input with a terminating result
    is shown as a decimal, so 0.1 + 0.2 is 0.3 and 7/6 stays 7/6.
    """
    def _ratio(numer: int, denom: int) -> str:
        if prefer_decimal:
            text = _fraction_to_decimal(numer, denom)
            if text is not None:
                return text
        return _format_fraction(numer, denom)

    if isinstance(value, bool):
        raise ValueError("not a number")
    if isinstance(value, Fraction):
        return _ratio(value.numerator, value.denominator)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value != value or value in {float("inf"), float("-inf")}:
            raise ValueError("non-finite result")
        if value.is_integer():
            return str(int(value))
        return format(value, ".12g")
    as_numer_denom = getattr(value, "as_numer_denom", None)
    if getattr(value, "is_rational", None) is True and callable(as_numer_denom):
        numer, denom = as_numer_denom()
        return _ratio(int(numer), int(denom))
    if type(value).__name__ == "Float":
        number = float(value)
        if number != number or number in {float("inf"), float("-inf")}:
            raise ValueError("non-finite result")
        if number.is_integer():
            return str(int(number))
        return format(number, ".12g")
    is_integer = getattr(value, "is_integer", None)
    if isinstance(is_integer, bool) or callable(is_integer):
        integer = is_integer() if callable(is_integer) else is_integer
        if integer:
            return str(int(value))
        number = float(value)
        if number != number or number in {float("inf"), float("-inf")}:
            raise ValueError("non-finite result")
        if number.is_integer():
            return str(int(number))
        return format(number, ".12g")
    raise ValueError("not a number")


def _as_fraction(value: Any) -> Fraction | None:
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return Fraction(value)
    return None


def _eval_node(node: ast.AST) -> Fraction | float | int:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        if isinstance(node.value, int):
            return Fraction(node.value)
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval_node(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow):
            exponent = _as_fraction(right)
            if exponent is None or exponent.denominator != 1 or abs(exponent.numerator) > _MAX_EXPONENT:
                raise ValueError("exponent is too large")
            try:
                powered = left ** exponent.numerator
            except OverflowError as exc:
                raise ValueError("result is too large") from exc
            if isinstance(powered, int) and abs(powered) > _MAX_ABS_RESULT:
                raise ValueError("result is too large")
            return powered
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ZeroDivisionError("division by zero")
            left_exact = _as_fraction(left)
            right_exact = _as_fraction(right)
            if left_exact is not None and right_exact is not None:
                return left_exact / right_exact
        return _OPS[type(node.op)](left, right)
    raise ValueError("expression is not allowed")


def _ast_eval(expr: str) -> Fraction | float | int:
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError("expression is not plain arithmetic") from exc
    return _eval_node(tree.body)


def _sympy_value(expr: str) -> Any:
    import sympy

    value = sympy.sympify(expr, evaluate=True)
    if not getattr(value, "is_number", False):
        raise ValueError("not a number")
    return value


_DECIMAL_SUFFIX = re.compile(r"\s+as\s+a\s+decimal$", re.IGNORECASE)
_FOLDABLE_UNITS = frozenset({"km", "kg", "lb", "oz", "ft", "mi", "min", "cm", "dm", "ks"})
_COMPUTE_PREFIXES = (
    "what date is",
    "how much is",
    "how many",
    "what is",
    "what's",
    "calculate",
    "compute",
    "evaluate",
    "convert",
    "solve",
)
_DATE_AFTER_RE = re.compile(r"^(\d{1,6})\s+days?\s+after\s+(\d{4}-\d{2}-\d{2})$", re.IGNORECASE)
_DATE_BETWEEN_RE = re.compile(
    r"^days?\s+between\s+(\d{4}-\d{2}-\d{2})\s+and\s+(\d{4}-\d{2}-\d{2})$",
    re.IGNORECASE,
)
_UNIT_RE = re.compile(
    r"^(\d{1,18}(?:\.\d{1,12})?)\s*([A-Za-z°]+)\s+(?:to|in|into)\s+([A-Za-z°]+)$",
    re.IGNORECASE,
)
_MAX_EXPONENT = 20
_MAX_ABS_RESULT = 10**18


def _normalize_operators(text: str) -> str:
    cleaned = text.replace("×", "*").replace("·", "*").replace("∙", "*")
    cleaned = re.sub(r"(?<=\d)\s*[xX]\s*(?=\d)", "*", cleaned)
    cleaned = cleaned.replace("^", "**")
    return cleaned


def _balanced(expr: str) -> bool:
    depth = 0
    for char in expr:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def _decimals_to_ratios(expr: str) -> str:
    """Turn 2.5 into 25/10 so both evaluators see an exact ratio, not a rounded float."""
    def _replace(match: re.Match[str]) -> str:
        whole, frac = match.group(0).split(".", 1)
        digits = f"{whole or '0'}{frac}"
        return f"({int(digits)}/{10 ** len(frac)})"

    return re.sub(r"\d*\.\d+(?![eE])", _replace, expr)


def _prepare_expression(expr: str) -> str:
    cleaned = re.sub(r"\s+", "", _normalize_operators(expr))
    if re.fullmatch(r"\d+(?:\.\d+)?%", cleaned):
        cleaned = f"({cleaned[:-1]})/100"
    if len(cleaned) > 80 or not re.fullmatch(r"[0-9+\-*/%.()**]+", cleaned) or not _balanced(cleaned):
        raise ValueError("expression is not plain arithmetic")
    if re.search(r"(?<![\d.])0\d", cleaned):
        raise ValueError("expression is not plain arithmetic")
    if not re.search(r"[+\-*/%]|(\*\*)", cleaned):
        raise ValueError("expression has no operator")
    for power in re.finditer(r"\*\*(\d+)", cleaned):
        if int(power.group(1)) > _MAX_EXPONENT:
            raise ValueError("exponent is too large")
    cleaned = _decimals_to_ratios(cleaned)
    try:
        ast.parse(cleaned, mode="eval")
    except SyntaxError as exc:
        raise ValueError("expression is not plain arithmetic") from exc
    return cleaned


def _ordinary_number_text(expr: str) -> bool:
    """Dates, phones, and bare ranges stay non-arithmetic even after a compute prefix."""
    return _date_phone_or_range(expr)


def _is_whole_expression(text: str) -> bool:
    try:
        _prepare_expression(text)
    except ValueError:
        return False
    return True


def exact_arithmetic(expr: str, *, force_decimal: bool = False) -> tuple[str, str, bool]:
    """Return (text, answer_source, verified). Verified only when SymPy and the AST agree.

    A rounded float is never verified. Decimal literals are exact ratios first.
    force_decimal prints a terminating result as a decimal and refuses one that does not end.
    """
    had_decimal = force_decimal or bool(re.search(r"\.\d", expr))
    cleaned = _prepare_expression(expr)
    try:
        restricted_value = _ast_eval(cleaned)
        restricted = _format_number(restricted_value, prefer_decimal=had_decimal)
    except SyntaxError as exc:
        raise ValueError("expression is not plain arithmetic") from exc
    if force_decimal and "/" in restricted:
        raise ValueError("not a terminating decimal")
    rounded = isinstance(restricted_value, float) and not float(restricted_value).is_integer()
    try:
        symbolic = _format_number(_sympy_value(cleaned), prefer_decimal=had_decimal)
    except ImportError:
        return restricted, "tool:calculator", False
    except (ValueError, ZeroDivisionError, OverflowError, SyntaxError):
        raise
    except Exception as exc:
        raise ValueError(str(exc)) from exc
    if symbolic != restricted:
        raise ValueError("calculator mismatch")
    if force_decimal and "/" in symbolic:
        raise ValueError("not a terminating decimal")
    if rounded:
        return restricted, "tool:calculator", False
    return symbolic, "tool:sympy", True


def _question_text(question: Any) -> str:
    """Coerce a caller value to text. Bad types become an empty question, not an exception."""
    try:
        if question is None:
            return ""
        if isinstance(question, (bytes, bytearray)):
            return question.decode("utf-8", "replace")
        return str(question)
    except Exception:
        return ""


def _normalize_question(question: str) -> str:
    text = question.replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u2212", "-")
    text = re.sub(r"\s+", " ", text).strip()
    return text.rstrip("?.!").strip()


def _strip_compute_prefix(text: str) -> tuple[str, bool]:
    """Remove one leading compute phrase. A phrase later in the sentence is not a route."""
    for prefix in _COMPUTE_PREFIXES:
        if text.casefold().startswith(prefix) and (len(text) == len(prefix) or text[len(prefix)].isspace()):
            return text[len(prefix):].strip(), True
    return text, False


def _strip_thousands(text: str) -> str:
    return re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)


def _glued_dimension(text: str) -> bool:
    """2x4 and 1920x1080 are names. Spaced '2 x 3' is multiplication."""
    compact = re.sub(r"\s+", "", text)
    return bool(re.fullmatch(r"\d+[xX]\d+", compact)) and not re.search(r"\d\s+[xX]\s+\d", text)


def _hyphen_literal(text: str) -> bool:
    """Any tight hyphen between numbers is a literal, not subtraction.

    Digit count and decimals do not matter: 10-4, 1-800 and 10.5-12 all decline.
    A space on either side of the hyphen keeps it as subtraction, including 40 -15.
    Parentheses do not split a phone such as (555)-1234.
    """
    if "-" not in text:
        return False
    core = re.sub(r"[()]", "", text)
    return re.search(r"(?<!\s)\d(?:\.\d+)?-(?!\s)\d", core) is not None


def _date_phone_or_range(text: str) -> bool:
    """ISO dates, d/m/y dates, phones, and tight multi-part hyphen ids are not calculations.

    A leading 'what is' or 'calculate' does not turn them into arithmetic.
    Spaced subtraction such as 40 - 15 still is arithmetic.
    """
    compact = re.sub(r"\s+", "", text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", compact) and " " not in text:
        return True
    if re.fullmatch(r"\d{1,4}/\d{1,4}/\d{2,4}", compact):
        return True
    return _hyphen_literal(text)


def _irreducible_ratio(expr: str) -> bool:
    """True when the whole expression is one a/b that is already in lowest terms."""
    match = re.fullmatch(r"([+-]?\d+)/([+-]?\d+)", re.sub(r"\s+", "", expr))
    if not match:
        return False
    numer, denom = int(match.group(1)), int(match.group(2))
    if denom == 0:
        return False
    value = Fraction(numer, denom)
    return value.numerator == numer and value.denominator == denom


def _lopsided_minus(text: str) -> bool:
    """'2026 -11' and '(10) -4' have a space only before the minus. '40 - 15' does not.

    Brackets are ignored, so they cannot hide the space.
    """
    seen = re.sub(r"[()]", "", text)
    return re.search(r"\d\s+-\d", seen) is not None


def _ordinary_literal(text: str) -> bool:
    """A bare phone, date, range, percent, or dimension is not a calculation."""
    compact = re.sub(r"\s+", "", text)
    if _date_phone_or_range(text):
        return True
    if _irreducible_ratio(compact):
        return True
    if re.fullmatch(r"\d+/\d+/\d+", compact):
        return True
    if re.fullmatch(r"\d+(?:\.\d+)?%", compact):
        return True
    if _glued_dimension(text):
        return True
    if re.fullmatch(r"\d+\.\d+-\d+\.\d+", compact):
        return True
    return False


def _expression_text(text: str, *, prefixed: bool) -> str | None:
    """The whole remainder is one expression, or it is not a tool question."""
    if not text or _glued_dimension(text) or _date_phone_or_range(text):
        return None
    if _ordinary_literal(text) and not prefixed:
        return None
    if re.search(r"\d\s+\d", text):
        return None
    if not re.fullmatch(r"[0-9+\-*/%.()\s*^×xX·∙,eE]+", text):
        return None
    candidate = re.sub(r"\s+", "", _normalize_operators(_strip_thousands(text)))
    if not _is_whole_expression(candidate):
        return None
    return candidate


def _asks_for_decimal(question: str) -> bool:
    text = _normalize_question(_question_text(question))
    body, _prefixed = _strip_compute_prefix(text)
    return _DECIMAL_SUFFIX.search(body) is not None


def extract_expression(question: str) -> str | None:
    """Fire only when the whole question, minus one leading compute phrase, is the expression.

    A single a/b already in lowest terms is not a calculation. A space only before
    a minus is not a calculation unless a compute phrase introduces it.
    """
    text = _normalize_question(_question_text(question))
    if not text:
        return None
    body, prefixed = _strip_compute_prefix(text)
    decimal = _DECIMAL_SUFFIX.search(body) is not None
    if decimal:
        body = _DECIMAL_SUFFIX.sub("", body).strip()
    if not body:
        return None
    if not prefixed and _lopsided_minus(body):
        return None
    expr = _expression_text(body, prefixed=prefixed or decimal)
    if expr is None or (_irreducible_ratio(expr) and not decimal):
        return None
    return expr


def _date_pair(question: str) -> tuple[str, str] | None:
    """Two independent date calculations. The whole question must be the pattern."""
    text = _normalize_question(_question_text(question))
    body, _prefixed = _strip_compute_prefix(text)
    try:
        after = _DATE_AFTER_RE.fullmatch(body)
        if after:
            start = date.fromisoformat(after.group(2))
            days = int(after.group(1))
            by_delta = (start + timedelta(days=days)).isoformat()
            by_ordinal = date.fromordinal(start.toordinal() + days).isoformat()
            return by_delta, by_ordinal
        between = _DATE_BETWEEN_RE.fullmatch(body)
        if between:
            left = date.fromisoformat(between.group(1))
            right = date.fromisoformat(between.group(2))
            by_delta = str(abs((right - left).days))
            by_ordinal = str(abs(right.toordinal() - left.toordinal()))
            return by_delta, by_ordinal
    except (ValueError, OverflowError):
        return None
    return None


def _date_answer(question: str) -> str | None:
    pair = _date_pair(question)
    if pair is None or pair[0] != pair[1]:
        return None
    return pair[0]


_SI_PREFIXES = (
    ("da", 10),
    ("Y", 10**24),
    ("Z", 10**21),
    ("E", 10**18),
    ("P", 10**15),
    ("T", 10**12),
    ("G", 10**9),
    ("M", 10**6),
    ("k", 10**3),
    ("h", 100),
    ("d", Fraction(1, 10)),
    ("c", Fraction(1, 100)),
    ("m", Fraction(1, 1000)),
    ("u", Fraction(1, 10**6)),
    ("n", Fraction(1, 10**9)),
    ("p", Fraction(1, 10**12)),
)
_IEC_PREFIXES = (
    ("Ei", 1024**6),
    ("Pi", 1024**5),
    ("Ti", 1024**4),
    ("Gi", 1024**3),
    ("Mi", 1024**2),
    ("Ki", 1024),
)
_DATA_SI_PREFIXES = frozenset({"k", "M", "G", "T", "P", "E", "Z", "Y"})
_REJECT_UNIT = object()
_WORD_UNITS = {
    "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
    "gram": "g", "grams": "g", "kilogram": "kg", "kilograms": "kg",
    "pound": "lb", "pounds": "lb", "ounce": "oz", "ounces": "oz",
    "second": "s", "seconds": "s", "minute": "min", "minutes": "min",
    "celsius": "C", "fahrenheit": "F",
}


def _base_unit(symbol: str) -> tuple[str, Fraction] | None:
    if symbol == "m":
        return ("length", Fraction(1))
    if symbol == "g":
        return ("mass", Fraction(1))
    if symbol == "s":
        return ("time", Fraction(1))
    if symbol == "B":
        return ("data", Fraction(1))
    if symbol == "b":
        return ("data", Fraction(1, 8))
    return None


def _parse_unit_strict(token: str) -> tuple[str, Fraction | str] | object | None:
    """Case-sensitive parse. Data units take only the large SI prefixes and IEC prefixes."""
    if len(token) == 1 and token in {"C", "F"}:
        return ("temp", token)
    whole = {
        "in": ("length", Fraction(254, 10000)),
        "ft": ("length", Fraction(3048, 10000)),
        "mi": ("length", Fraction("1609.344")),
        "oz": ("mass", Fraction("28.349523125")),
        "lb": ("mass", Fraction("453.59237")),
        "min": ("time", Fraction(60)),
        "sec": ("time", Fraction(1)),
        "h": ("time", Fraction(3600)),
        "hour": ("time", Fraction(3600)),
        "hours": ("time", Fraction(3600)),
    }
    if token in whole:
        return whole[token]
    for name, scale in _IEC_PREFIXES:
        if token.startswith(name) and len(token) > len(name):
            base = _base_unit(token[len(name):])
            if base is None or base[0] != "data":
                return None
            return ("data", Fraction(scale) * base[1])
    for name, scale in _SI_PREFIXES:
        if token.startswith(name) and len(token) > len(name):
            base = _base_unit(token[len(name):])
            if base is None:
                continue
            if base[0] == "data" and name not in _DATA_SI_PREFIXES:
                return _REJECT_UNIT
            return (base[0], Fraction(scale) * base[1])
    return _base_unit(token)


def _parse_unit(raw: str) -> tuple[str, Fraction | str] | None:
    """M is mega, m is milli or metre, B is byte, b is bit.

    Only KM, KG, LB, OZ, FT, MI, MIN, CM, DM and KS fold, and only when the
    token is all capitals or capitalised. kM, cM and dM do not. Lower case
    parses as written.
    """
    token = raw.strip().replace("°", "")
    if len(token) > 2 and token.casefold() in _WORD_UNITS:
        token = _WORD_UNITS[token.casefold()]
    if len(token) == 1 and token.casefold() in {"c", "f"}:
        return ("temp", token.upper())
    parsed = _parse_unit_strict(token)
    if parsed is _REJECT_UNIT:
        return None
    if parsed is not None:
        return parsed
    folded = token.casefold()
    all_caps = token.isupper()
    capitalised = len(token) > 1 and token[0].isupper() and token[1:].islower()
    if not all_caps and not capitalised:
        return None
    if len(token) == 1 or folded not in _FOLDABLE_UNITS or folded == token:
        return None
    folded_parsed = _parse_unit_strict(folded)
    if folded_parsed is None or folded_parsed is _REJECT_UNIT or folded_parsed[0] == "data":
        return None
    return folded_parsed


def _unit_answer(question: str) -> str | None:
    text = _normalize_question(_question_text(question))
    body, _prefixed = _strip_compute_prefix(text)
    match = _UNIT_RE.fullmatch(body)
    if not match:
        return None
    try:
        amount = Fraction(match.group(1))
    except (ValueError, OverflowError, ZeroDivisionError):
        return None
    src = _parse_unit(match.group(2))
    dst = _parse_unit(match.group(3))
    if src is None or dst is None or src[0] != dst[0]:
        return None
    if src[0] == "temp":
        if src[1] == "C" and dst[1] == "F":
            value = amount * Fraction(9, 5) + 32
            back = (value - 32) * Fraction(5, 9)
        elif src[1] == "F" and dst[1] == "C":
            value = (amount - 32) * Fraction(5, 9)
            back = value * Fraction(9, 5) + 32
        elif src[1] == dst[1]:
            value = amount
            back = amount
        else:
            return None
        if back != amount:
            return None
        return _format_number(value, prefer_decimal=True)
    try:
        forward_value = amount * src[1] / dst[1]
        back = forward_value * dst[1] / src[1]
    except (ZeroDivisionError, OverflowError):
        return None
    if back != amount:
        return None
    return _format_number(forward_value, prefer_decimal=True)


def classify(question: str) -> str:
    if _date_answer(question) is not None:
        return "date"
    if _unit_answer(question) is not None:
        return "unit"
    if re.search(r"\b(write|implement)\b.{0,40}\bfunction\b|\bdef\s+[A-Za-z_]", question, re.I):
        return "code"
    if extract_expression(question):
        return "math"
    if re.search(r"\b(plan|design|architecture)\b", question, re.I):
        return "planning"
    return "other"


def try_exact_tool(question: str) -> dict[str, Any] | None:
    """Solve a whole-question tool, refuse a real divide-by-zero, or decline."""
    try:
        return _try_exact_tool(question)
    except Exception:
        return None


def _try_exact_tool(question: str) -> dict[str, Any] | None:
    text = _question_text(question)
    if _date_pair(text) is not None:
        pair = _date_pair(text)
        if pair is None or pair[0] != pair[1]:
            return None
        return _tool_result(text, "date", pair[0], "tool:date", f"date math -> {pair[0]}", verified=True)
    answer = _unit_answer(text)
    if answer is not None:
        return _tool_result(text, "unit", answer, "tool:unit", f"unit conversion -> {answer}", verified=True)
    expr = extract_expression(text)
    if not expr:
        return None
    try:
        value, source, verified = exact_arithmetic(expr, force_decimal=_asks_for_decimal(text))
    except ZeroDivisionError:
        return {"refused": True, "problem_type": "math"}
    except (SyntaxError, ValueError, OverflowError, ArithmeticError):
        return None
    return _tool_result(text, "math", value, source, f"{expr} = {value}", verified=verified)


def _tool_result(
    question: str,
    kind: str,
    answer: str,
    answer_source: str,
    detail: str,
    *,
    verified: bool,
) -> dict[str, Any]:
    step = {
        "tool": kind,
        "status": "verified" if verified else "unchecked",
        "input": question[:500],
        "output": answer,
        "answer_source": answer_source,
    }
    return {
        "answer": answer,
        "answer_source": answer_source,
        "abstained": False,
        "problem_type": kind,
        "steps": [step],
        "tool_calls": [step],
        "citations": [{"source": answer_source, "detail": detail}],
        "confidence": 1.0 if verified else 0.0,
        "backend": answer_source,
        "model_calls": 0,
        "verified": verified,
    }


def _strip_fence(text: str) -> str:
    match = re.search(r"```(?:python)?\s*(.*?)```", text, re.S | re.I)
    return (match.group(1) if match else text).strip()


def run_python_checks(code: str, tests: str, *, timeout_s: float = 5.0) -> dict[str, Any]:
    from scripts.symbolic_sandbox import SandboxSecurityError, run_sandboxed_python

    program = _strip_fence(code).rstrip() + "\n" + tests.strip() + "\n"
    try:
        return run_sandboxed_python(program, timeout_seconds=min(5.0, max(0.5, timeout_s)))
    except (SandboxSecurityError, ValueError) as exc:
        return {"ok": False, "error": str(exc), "result": None, "stdout": ""}


_NUMBER_TOKEN_RE = re.compile(
    r"(?<![\d.])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\d)"
)
_REFUSAL_RE = re.compile(
    r"\b(?:i don't know|i do not know|i dont know|i'm not sure|i am not sure|"
    r"cannot verify|can't verify|i can't|i cannot|no information|not enough information|"
    r"i have no|unsure)\b",
    re.IGNORECASE,
)


def _canon_number(token: str) -> str:
    """'1,250' and '1250' are the same token. '-5' is not '5'. '4' is not '14'."""
    body = str(token or "").replace(",", "").strip()
    sign = ""
    if body[:1] in "+-":
        sign = "-" if body[0] == "-" else ""
        body = body[1:]
    if "." in body:
        whole, frac = body.split(".", 1)
        frac = frac.rstrip("0")
        body = whole if not frac else f"{whole}.{frac}"
    return (sign + (body or "0")) if body else ""


def _numbers_in(text: str) -> list[str]:
    """Whole number tokens, including a sign and thousands separators."""
    return _NUMBER_TOKEN_RE.findall(str(text or ""))


def _is_refusal(text: str) -> bool:
    return bool(_REFUSAL_RE.search(str(text or "")))


def _memory_blob(item: dict[str, Any]) -> str:
    return "\n".join(str(item.get(key) or "") for key in ("claim", "evidence", "title"))


def unsupported_numbers(answer: str, sources: list[dict[str, Any]]) -> list[str]:
    """Numbers in the answer that are not the same whole token in retrieved memory.

    An empty source list does not reject the answer. Sharing a word is not support.
    """
    if not sources:
        return []
    known = {_canon_number(number) for item in sources for number in _numbers_in(_memory_blob(item))}
    known.discard("")
    return [number for number in _numbers_in(answer) if _canon_number(number) not in known]


def _default_model(prompt: str, *, timeout_s: float | None = None) -> str:
    from scripts.ollama_utils import chat_with_fallback

    call: dict[str, Any] = {
        "allow_model_fallback": False,
        "options": {"temperature": 0.1, "num_predict": 256},
    }
    if timeout_s is not None:
        call["timeout"] = max(0.05, float(timeout_s))
    response = chat_with_fallback(
        [{"role": "user", "content": prompt}],
        **call,
    )
    if isinstance(response, dict):
        return str((response.get("message") or {}).get("content") or "")
    return str(response or "")


def _budget_expired(state: dict[str, Any]) -> bool:
    """True once the profile budget, including the 180s deep budget, is spent."""
    limit = float(state["budget"]["timeout_s"])
    return (time.perf_counter() - state["started"]) > limit


def _call_model(model_fn: Callable[[str], str] | None, prompt: str, state: dict[str, Any]) -> str:
    """One model call on a worker thread, bounded by the time still left in the budget."""
    budget = state["budget"]
    if state["model_calls"] >= int(budget["max_model_calls"]):
        state["errors"].append("model call budget is spent")
        return ""
    if _budget_expired(state):
        state["errors"].append("reasoning timeout")
        return ""
    remaining = float(budget["timeout_s"]) - (time.perf_counter() - state["started"])
    if remaining <= 0:
        state["errors"].append("reasoning timeout")
        return ""
    fn = model_fn
    if fn is None:
        if not state.get("allow_default_model"):
            state["errors"].append("no model configured")
            return ""
        budget_left = remaining

        def fn(prompt: str, _left: float = budget_left) -> str:
            return _default_model(prompt, timeout_s=_left)

    state["model_calls"] += 1
    box: dict[str, str] = {}

    def _run() -> None:
        try:
            box["text"] = str(fn(prompt) or "")
        except Exception as exc:
            box["error"] = str(exc)

    worker = threading.Thread(target=_run, daemon=True, name="reason-model-call")
    worker.start()
    worker.join(remaining)
    if worker.is_alive():
        state["errors"].append("reasoning timeout")
        return ""
    if "error" in box:
        state["errors"].append(box["error"])
        return ""
    return box.get("text", "")


def _heuristic_plan(kind: str) -> dict[str, Any]:
    if kind == "code":
        steps = [{"tool": "python", "input": "write the function, then run the tests"}]
    elif kind == "planning":
        steps = [
            {"tool": "retrieve", "input": "related notes"},
            {"tool": "model", "input": "short plan from the notes"},
        ]
    else:
        steps = [
            {"tool": "retrieve", "input": "related memory"},
            {"tool": "model", "input": "answer only from the retrieved text"},
        ]
    return {"problem_type": kind, "steps": steps, "planner": "template"}


def _abstain(kind: str, steps: list[dict[str, Any]], sources: list[dict[str, Any]], plan: dict[str, Any] | None = None) -> dict[str, Any]:
    body = {
        "answer": ABSTAIN,
        "answer_source": "abstain",
        "abstained": True,
        "problem_type": kind,
        "steps": steps,
        "tool_calls": [],
        "citations": [_citation(item) for item in sources],
        "confidence": 0.0,
        "backend": None,
        "verified": False,
    }
    if plan is not None:
        body["plan"] = plan
    return body


def _model_answer(
    draft: str,
    *,
    kind: str,
    sources: list[dict[str, Any]],
    steps: list[dict[str, Any]],
    plan: dict[str, Any],
) -> dict[str, Any]:
    text = draft.strip()
    missing = unsupported_numbers(text, sources)
    refusal = _is_refusal(text)
    if not text or missing or refusal:
        return _abstain(kind, steps + [{"tool": "model", "status": "rejected"}], sources, plan)
    return {
        "answer": text,
        "answer_source": "model",
        "abstained": False,
        "problem_type": kind,
        "steps": steps + [{"tool": "model", "status": "unchecked"}],
        "tool_calls": [],
        "citations": [_citation(item) for item in sources],
        "confidence": 0.0,
        "backend": None,
        "verified": False,
        "plan": plan,
    }


def _fallback_result(exc: BaseException | None = None) -> dict[str, Any]:
    return {
        "answer": ABSTAIN,
        "answer_source": "abstain",
        "verified": False,
        "abstained": True,
        "problem_type": "other",
        "contract_version": 2,
        "steps": [],
        "tool_calls": [],
        "citations": [],
        "confidence": 0.0,
        "backend": None,
        "model_calls": 0,
        "elapsed_ms": 0.0,
        "errors": ["reasoning failed" if exc is None else f"reasoning failed: {type(exc).__name__}"],
        "internal_error": True,
        "engine": True,
        "profile": "deep",
    }


def _failure_note(exc: BaseException) -> str:
    return f"reasoning failed: {type(exc).__name__}"


def _safe_abstain(question: Any, profile: str | None, exc: BaseException) -> dict[str, Any]:
    """A caller always gets a result dict. This helper does not classify or raise."""
    try:
        try:
            budget = budget_for(profile)
        except Exception:
            budget = {"name": "deep", **_PROFILES["deep"]}
        started = time.perf_counter()
        state: dict[str, Any] = {
            "budget": budget,
            "model_calls": 0,
            "started": started,
            "errors": [_failure_note(exc)],
            "allow_default_model": False,
        }
        return _finish(_abstain("other", [], [], None), budget, state, started, internal_error=True)
    except Exception:
        return _fallback_result(exc)


def reason(
    question: str,
    *,
    profile: str | None = None,
    model_fn: Callable[[str], str] | None = None,
    retriever: Callable[[str], list[dict[str, Any]]] | None = None,
    tests: str | None = None,
    atoms_dir: str | None = None,
    index_path: str | None = None,
    chroma_path: str | None = None,
    delegate_fn: Callable[[], list[dict[str, Any]]] | None = None,
    use_default_model: bool = False,
) -> dict[str, Any]:
    """Run one question. Profile defaults to deep. A delegate is the existing chat path.

    Question text never raises. Unparseable input stays on the non-tool path.
    """
    try:
        return _reason(
            question,
            profile=profile,
            model_fn=model_fn,
            retriever=retriever,
            tests=tests,
            atoms_dir=atoms_dir,
            index_path=index_path,
            chroma_path=chroma_path,
            delegate_fn=delegate_fn,
            use_default_model=use_default_model,
        )
    except Exception as exc:
        return _safe_abstain(question, profile, exc)


def _reason(
    question: str,
    *,
    profile: str | None = None,
    model_fn: Callable[[str], str] | None = None,
    retriever: Callable[[str], list[dict[str, Any]]] | None = None,
    tests: str | None = None,
    atoms_dir: str | None = None,
    index_path: str | None = None,
    chroma_path: str | None = None,
    delegate_fn: Callable[[], list[dict[str, Any]]] | None = None,
    use_default_model: bool = False,
) -> dict[str, Any]:
    started = time.perf_counter()
    budget = budget_for(profile)
    state: dict[str, Any] = {
        "budget": budget,
        "model_calls": 0,
        "started": started,
        "errors": [],
        "allow_default_model": bool(use_default_model),
        "index_path": index_path,
        "chroma_path": chroma_path,
    }
    text = _question_text(question).strip()
    if not text:
        return _finish(_abstain("other", [], [], None), budget, state, started)
    if _budget_expired(state):
        state["errors"].append("reasoning timeout")
        return _finish(_abstain("other", [], [], None), budget, state, started)
    solved = None if tests else try_exact_tool(text)
    tool_refused = bool(solved and solved.get("refused"))
    if solved is not None and not tool_refused:
        return _finish(solved, budget, state, started)
    kind = "code" if tests else classify(text)
    if tests:
        return _finish(_solve_code(text, tests, model_fn if model_fn or use_default_model else model_fn, state), budget, state, started)
    if delegate_fn is not None and kind in {"other", "planning", "code"} and not tool_refused:
        events = list(delegate_fn())
        trace = {
            "answer": _answer_from_events(events),
            "answer_source": "model",
            "abstained": any(event.get("type") == "abstain" for event in events),
            "problem_type": kind,
            "steps": [{"tool": "grounded_chat", "status": "delegated", "input": text[:500]}],
            "tool_calls": [],
            "citations": _citations_from_events(events),
            "confidence": 0.0,
            "backend": None,
            "verified": False,
            "events": events,
            "delegated": True,
        }
        return _finish(trace, budget, state, started)
    sources = _retrieve(text, retriever, atoms_dir, state)
    can_model = bool(model_fn or use_default_model)
    if tool_refused and can_model:
        draft = _call_model(model_fn, f"Answer the question in one or two sentences.\nQuestion: {text[:1500]}", state)
        if draft.strip() and not _is_refusal(draft):
            return _finish(_model_answer(draft, kind=kind, sources=[], steps=[], plan={"problem_type": kind, "steps": [], "planner": "tool-refused"}), budget, state, started)
        return _finish(_abstain(kind, [], sources, None), budget, state, started)
    plan = _heuristic_plan(kind)
    executed: list[dict[str, Any]] = []
    for step in plan.get("steps") or []:
        if not isinstance(step, dict):
            continue
        executed.append({
            "tool": step.get("tool"),
            "status": "not_adopted",
            "input": str(step.get("input") or "")[:300],
            "output": None,
        })
    if _budget_expired(state):
        state["errors"].append("reasoning timeout")
        return _finish(_abstain(kind, executed, sources, plan), budget, state, started)
    if not can_model:
        return _finish(_abstain(kind, executed or list(plan.get("steps") or []), sources, plan), budget, state, started)
    source_block = "\n".join(f"[{item.get('atom_id', 'S')}] {item.get('claim', '')}" for item in sources) or "(no retrieved memory)"
    if sources:
        prompt = (
            "Answer in one or two sentences using only the memory below. "
            "Do not add a number that is not in the memory. If the memory is not enough, say you cannot verify it.\n"
            f"Memory:\n{source_block[:4000]}\nQuestion: {text[:1500]}"
        )
    else:
        prompt = f"Answer the question in one or two sentences.\nQuestion: {text[:1500]}"
    draft = _call_model(model_fn, prompt, state)
    missing = unsupported_numbers(draft, sources)
    retries = 0
    while missing and sources and retries < int(budget["max_retries"]) and state["model_calls"] < int(budget["max_model_calls"]):
        retries += 1
        draft = _call_model(
            model_fn,
            prompt + f"\nThe previous answer used numbers that are not in memory: {', '.join(missing)}. Fix it or say you cannot verify it.",
            state,
        )
        missing = unsupported_numbers(draft, sources)
    return _finish(
        _model_answer(draft, kind=plan.get("problem_type") or kind, sources=sources, steps=executed, plan=plan),
        budget,
        state,
        started,
    )


# Caller-supplied tests only show the code is supported. verified is reserved for a
# deterministic parse whose certificate was re-checked independently.
_CODE_SUPPORT_CONFIDENCE = 0.85


def _solve_code(question: str, tests: str, model_fn: Callable[[str], str] | None, state: dict[str, Any]) -> dict[str, Any]:
    prompt = (
        "Write only the Python function. No explanation. The tests will be appended and executed.\n"
        f"Task: {question[:1500]}\nTests:\n{tests[:1500]}"
    )
    code = _call_model(model_fn, prompt, state)
    ran = run_python_checks(code, tests)
    retries = 0
    while not ran.get("ok") and retries < int(state["budget"]["max_retries"]):
        retries += 1
        code = _call_model(
            model_fn,
            prompt + f"\nThe tests failed: {ran.get('error') or 'failed'}. Return a corrected function only.",
            state,
        )
        ran = run_python_checks(code, tests)
    if not ran.get("ok"):
        return {
            "answer": ABSTAIN,
            "abstained": True,
            "problem_type": "code",
            "steps": [{"tool": "python", "status": "failed", "output": str(ran.get("error") or "")[:500]}],
            "tool_calls": [{"tool": "python", "status": "failed"}],
            "citations": [{"source": "tool:python", "detail": "tests failed"}],
            "confidence": 0.0,
            "backend": "sandbox",
            "answer_source": "abstain",
            "verified": False,
        }
    return {
        "answer": _strip_fence(code),
        "abstained": False,
        "problem_type": "code",
        "steps": [{"tool": "python", "status": "supported", "output": "supplied tests passed"}],
        "tool_calls": [{"tool": "python", "status": "supported"}],
        "citations": [{"source": "tool:python", "detail": "supplied tests passed; not an independent certificate"}],
        "confidence": _CODE_SUPPORT_CONFIDENCE,
        "backend": "sandbox",
        "answer_source": "tool:code",
        "verified": False,
    }


def _retrieve(
    question: str,
    retriever: Callable[[str], list[dict[str, Any]]] | None,
    atoms_dir: str | None,
    state: dict[str, Any],
) -> list[dict[str, Any]]:
    try:
        if retriever is not None:
            rows = list(retriever(question) or [])
        elif atoms_dir:
            rows = retrieve_atoms(
                question,
                atoms_dir=atoms_dir,
                index_path=state.get("index_path"),
                chroma_path=state.get("chroma_path"),
            )
        else:
            rows = []
    except Exception as exc:
        state["errors"].append(str(exc))
        rows = []
    clean = []
    for row in rows[:5]:
        if isinstance(row, dict):
            clean.append(row)
    return clean


def vault_search_paths(atoms_dir: str) -> tuple[str, str]:
    """Index paths that belong to this vault, never the process-wide default vault."""
    brain = os.path.dirname(os.path.abspath(atoms_dir))
    return (
        os.path.join(brain, ".sidecar", "lexical.sqlite3"),
        os.path.join(brain, ".chroma"),
    )


def retrieve_atoms(
    question: str,
    *,
    atoms_dir: str,
    index_path: str | None = None,
    chroma_path: str | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    from scripts.config import CHROMA_PATH, LEXICAL_INDEX_PATH
    from scripts.recall import RecallOptions, search_memory

    derived_index, derived_chroma = vault_search_paths(atoms_dir)
    index_path = index_path or derived_index
    chroma_path = chroma_path or derived_chroma
    if os.path.abspath(index_path) == os.path.abspath(LEXICAL_INDEX_PATH) and os.path.abspath(index_path) != os.path.abspath(derived_index):
        index_path = derived_index
    if os.path.abspath(chroma_path) == os.path.abspath(CHROMA_PATH) and os.path.abspath(chroma_path) != os.path.abspath(derived_chroma):
        chroma_path = derived_chroma
    direct, neighbors = search_memory(
        question,
        RecallOptions(n_results=limit, include_statuses={"accepted"}, retrieval_mode="lexical"),
        atoms_dir=atoms_dir,
        index_path=index_path,
        chroma_path=chroma_path,
    )
    rows = []
    for result in list(direct) + list(neighbors):
        content = str(getattr(result, "content", "") or "")
        rows.append({
            "atom_id": str(getattr(result, "filename", "") or ""),
            "claim": content[:800],
            "evidence": content[:800],
        })
        if len(rows) >= limit:
            break
    return rows


_SENTENCE_END = frozenset(".!?。！？．…")
_CLAUSE_END = frozenset(";；")
_CLOSERS = frozenset("\"')]}»”’")
_COMBINING = frozenset({"Mn", "Mc", "Me"})


def _is_cf(ch: str) -> bool:
    return unicodedata.category(ch) == "Cf"


def _snap_left(text: str, index: int) -> int:
    while index > 0 and unicodedata.category(text[index]) in _COMBINING:
        index -= 1
    return index


def _snap_right(text: str, index: int) -> int:
    while index < len(text) and unicodedata.category(text[index]) in _COMBINING:
        index += 1
    return index


def _internal_dot(text: str, index: int) -> bool:
    return (
        text[index] == "."
        and index > 0
        and index + 1 < len(text)
        and text[index - 1].isdigit()
        and text[index + 1].isdigit()
    )


def _sentence_end_at(text: str, index: int) -> int | None:
    ch = text[index]
    if ch not in _SENTENCE_END or _internal_dot(text, index):
        return None
    end = index + 1
    if ch == ".":
        while end < len(text) and text[end] == ".":
            end += 1
    while end < len(text) and text[end] in _CLOSERS:
        end += 1
    if end >= len(text):
        return end
    nxt = text[end]
    if ch in "。！？．…" or nxt.isspace() or nxt in "\r\n" or _is_cf(nxt):
        return end
    return None


def _locate_quote(source: str, quote: str) -> tuple[int, int] | None:
    if not quote:
        return None
    start = source.find(quote)
    if start >= 0:
        return start, start + len(quote)
    trimmed = quote.strip()
    if trimmed and trimmed != quote:
        start = source.find(trimmed)
        if start >= 0:
            return start, start + len(trimmed)
    return None


def _trim_span_edges(source: str, start: int, end: int) -> tuple[int, int]:
    while start < end and source[start].isspace():
        start += 1
    while end > start and source[end - 1].isspace():
        end -= 1
    return _snap_left(source, start), _snap_right(source, end)


def narrow_citation_span(source: str, quote: str) -> str:
    """Bind a quote to its supporting sentence or clause. Result is a source slice."""
    text = str(source or "")
    needle = str(quote or "")
    located = _locate_quote(text, needle)
    if located is None:
        if not needle:
            return ""
        text = needle
        located = (0, len(needle))
    start, end = located
    left = start
    while left > 0:
        prev = left - 1
        if text[prev] in "\r\n":
            break
        stop = _sentence_end_at(text, prev)
        if stop is not None:
            break
        left = prev
    right = end
    closed_at = end - 1
    while closed_at >= start and (text[closed_at].isspace() or text[closed_at] in _CLOSERS):
        closed_at -= 1
    already_closed = closed_at >= start and (
        _sentence_end_at(text, closed_at) is not None or text[closed_at] in _CLAUSE_END
    )
    while right < len(text) and not already_closed:
        if text[right] in "\r\n":
            break
        stop = _sentence_end_at(text, right)
        if stop is not None:
            right = stop
            break
        right += 1
    clause_left = start
    while clause_left > left and text[clause_left - 1] not in _CLAUSE_END:
        clause_left -= 1
    clause_right = end
    while clause_right < right and text[clause_right] not in _CLAUSE_END:
        clause_right += 1
    if clause_right < right and text[clause_right] in _CLAUSE_END:
        clause_right += 1
    if clause_left > left or clause_right < right:
        left, right = clause_left, clause_right
    left, right = _trim_span_edges(text, left, right)
    return text[left:right]


def _citation_detail(item: dict[str, Any]) -> str:
    claim = str(item.get("claim") or "")
    evidence = str(item.get("evidence") or item.get("excerpt") or "")
    if evidence and claim and evidence != claim and evidence in claim:
        return narrow_citation_span(claim, evidence)[:300]
    blob = claim or evidence
    if evidence and not claim:
        return narrow_citation_span(evidence, evidence)[:300]
    return blob[:300]


def _citation(item: dict[str, Any]) -> dict[str, str]:
    return {"source": str(item.get("atom_id") or "memory"), "detail": _citation_detail(item)}


def _answer_from_events(events: list[dict[str, Any]]) -> str:
    parts = [str(event.get("text") or "") for event in events if event.get("type") in {"token", "verified_answer", "abstain"}]
    if not parts:
        for event in events:
            if event.get("type") == "verified_answer":
                return str(event.get("text") or event.get("answer") or "")
    return "".join(parts).strip()


def _citations_from_events(events: list[dict[str, Any]]) -> list[dict[str, str]]:
    citations = []
    for event in events:
        if event.get("type") != "context":
            continue
        for source in event.get("sources") or []:
            if isinstance(source, dict):
                citations.append({
                    "source": str(source.get("atom_id") or source.get("filename") or source.get("citation_id") or ""),
                    "detail": _citation_detail(source),
                })
    return citations


def _finish(
    body: dict[str, Any],
    budget: dict[str, Any],
    state: dict[str, Any],
    started: float,
    *,
    internal_error: bool = False,
) -> dict[str, Any]:
    elapsed = round((time.perf_counter() - started) * 1000.0, 2)
    if not body.get("answer_source"):
        body = {**body, "answer_source": "abstain" if body.get("abstained") else "model"}
    body = {**body, "verified": bool(body.get("verified")), "contract_version": 2}
    flag = bool(internal_error or body.get("internal_error"))
    return {
        **body,
        "internal_error": flag,
        "profile": budget["name"],
        "model_calls": state["model_calls"],
        "elapsed_ms": elapsed,
        "budgets": {
            "max_steps": budget["max_steps"],
            "max_model_calls": budget["max_model_calls"],
            "max_retries": budget["max_retries"],
            "timeout_s": budget["timeout_s"],
        },
        "latency_note": load_config()["latency_note"],
        "errors": list(state["errors"]),
        "engine": True,
    }


def tool_chat_events(result: dict[str, Any]) -> list[dict[str, Any]]:
    elapsed = float(result.get("elapsed_ms") or 0)
    return [
        {
            "type": "context",
            "sources": [],
            "verified": [],
            "preferences": [],
            "notes": [],
            "retrieval_ms": 0,
            "warning": None,
        },
        {
            "type": "reasoning",
            "profile": result.get("profile"),
            "problem_type": result.get("problem_type"),
            "steps": result.get("steps") or [],
            "engine": True,
        },
        {"type": "token", "text": str(result.get("answer") or "")},
        {
            "type": "grounding",
            "label": "tool",
            "fully_cited": bool(result.get("verified")),
            "invalid_citations": [],
            "uncited_sentences": [],
            "sandbox_verified": bool(result.get("verified")),
        },
        {
            "type": "done",
            "total_ms": elapsed,
            "elapsed_ms": elapsed,
            "answer_source": result.get("answer_source"),
            "verified": bool(result.get("verified")),
            "contract_version": result.get("contract_version", 2),
            "reasoning": {
                "engine": True,
                "profile": result.get("profile"),
                "problem_type": result.get("problem_type"),
                "steps": result.get("steps") or [],
                "tool_calls": result.get("tool_calls") or [],
                "citations": result.get("citations") or [],
                "confidence": result.get("confidence"),
                "model_calls": result.get("model_calls"),
                "latency_note": result.get("latency_note"),
                "answer_source": result.get("answer_source"),
                "verified": bool(result.get("verified")),
            },
        },
    ]


def delegation_trace(question: str, *, profile: str | None) -> dict[str, Any]:
    resolved = resolve_profile(profile)
    return {
        "engine": True,
        "profile": resolved,
        "problem_type": classify(question),
        "steps": [{"tool": "grounded_chat", "status": "delegated"}],
        "tool_calls": [],
        "model_calls": 0,
        "answer_source": "model",
        "verified": False,
        "latency_note": load_config()["latency_note"],
    }


def load_benchmark() -> dict[str, Any]:
    return json.loads(BENCHMARK_PATH.read_text(encoding="utf-8"))


def score_answer(expected: str, answer: str) -> bool:
    """Exact normalized match, or the final number token when the expected answer is numeric.

    An earlier number does not count. 'Not 4; it is 5.' does not score as 4.
    """
    def _norm(text: str) -> str:
        token = str(text or "").strip().casefold().replace(",", "")
        if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", token):
            return _canon_number(token)
        return re.sub(r"\s+", " ", token)

    expected_norm = _norm(expected)
    answer_text = str(answer or "")
    if _norm(answer_text) == expected_norm:
        return True
    if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", expected_norm):
        numbers = _numbers_in(answer_text)
        return bool(numbers) and _canon_number(numbers[-1]) == _canon_number(expected_norm)
    return False


def run_deterministic_benchmark() -> list[dict[str, Any]]:
    rows = []
    for item in load_benchmark()["items"]:
        if item.get("requires_model"):
            continue
        started = time.perf_counter()
        result = reason(item["question"], profile="deep", use_default_model=False)
        elapsed = round((time.perf_counter() - started) * 1000.0, 2)
        rows.append({
            "id": item["id"],
            "runner": "engine",
            "model": "none",
            "correct": (not result["abstained"]) and score_answer(item["answer"], result["answer"]),
            "abstained": result["abstained"],
            "answer": result["answer"],
            "elapsed_ms": elapsed,
            "model_calls": result["model_calls"],
        })
    return rows


def run_model_comparison(model_name: str, model_fn: Callable[[str], str], questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compare one plain model call with the engine. The caller supplies the model."""
    rows = []
    for item in questions:
        started = time.perf_counter()
        try:
            plain = model_fn(item["question"])
            plain_error = ""
        except Exception as exc:
            plain = ""
            plain_error = str(exc)
        plain_ms = round((time.perf_counter() - started) * 1000.0, 2)
        rows.append({
            "id": item["id"],
            "kind": item.get("kind", ""),
            "runner": "plain",
            "model": model_name,
            "correct": score_answer(item["answer"], plain),
            "answer": plain[:300],
            "elapsed_ms": plain_ms,
            "error": plain_error,
        })
        started = time.perf_counter()
        result = reason(item["question"], profile="deep", model_fn=model_fn, use_default_model=False)
        rows.append({
            "id": item["id"],
            "kind": item.get("kind", ""),
            "runner": "engine",
            "model": model_name,
            "correct": (not result["abstained"]) and score_answer(item["answer"], result["answer"]) if item.get("answer") else False,
            "abstained": result["abstained"],
            "answer": str(result["answer"])[:300],
            "answer_source": result.get("answer_source"),
            "verified": result.get("verified"),
            "elapsed_ms": round((time.perf_counter() - started) * 1000.0, 2),
            "model_calls": result["model_calls"],
        })
    return rows


def format_benchmark(rows: list[dict[str, Any]]) -> str:
    lines = ["id runner model correct abstained elapsed_ms model_calls answer"]
    for row in rows:
        lines.append(
            "BENCH {id} {runner} {model} correct={correct} abstained={abstained} elapsed_ms={elapsed_ms} model_calls={model_calls} answer={answer}".format(
                id=row.get("id"),
                runner=row.get("runner"),
                model=row.get("model"),
                correct=int(bool(row.get("correct"))),
                abstained=int(bool(row.get("abstained"))),
                elapsed_ms=row.get("elapsed_ms"),
                model_calls=row.get("model_calls", ""),
                answer=str(row.get("answer") or "").replace("\n", " ")[:180],
            )
        )
    return "\n".join(lines)
