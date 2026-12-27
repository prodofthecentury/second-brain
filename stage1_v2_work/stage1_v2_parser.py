"""Deterministic Stage 1 v2 parser, exact solver, and certificate generator.

Pure Python 3.11+ standard library only.
Windows multiprocessing spawn-safe (top-level picklable entrypoint).
Fail-closed: every candidate solution MUST pass stage1_v2_checker.verify_certificate().
"""

from __future__ import annotations

import datetime
import math
import re
import unicodedata
from decimal import Decimal
from fractions import Fraction
from typing import Any

from stage1_v2_checker import verify_certificate

# ---------------------------------------------------------------------------
# Limits & constants
# ---------------------------------------------------------------------------

MAX_QUESTION_LEN = 2000
MAX_TOKENS = 128
MAX_AST_DEPTH = 24
MAX_STEPS = 64
MAX_ABS_EXPONENT = 1000
MAX_RESULT_DIGITS = 2000
MAX_DATE_OFFSET_DAYS = 100000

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
    "\u2212": "-",
    "\u2013": "-",
    "\u00d7": "*",
    "\u00f7": "/",
    "\u22c5": "\u00b7",
    "\u2219": "\u00b7",
    "\u00ba": "\u00b0",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
}

_ZWSP_INSIDE_TOKEN_RE = re.compile(r"[0-9A-Za-z._]\u200b[0-9A-Za-z._]")

# Anti-hijack pre-filter patterns
_CODE_OR_NON_MATH_RE = re.compile(
    r"(?:```|https?://|://|=>|!=|==|<=|>=|&&|\|\||//|/\*|\*/|\{|\}|\[|\]"
    r"|[A-Za-z]:\\|/(?:usr|home|var|etc|opt|tmp)/"
    r"|\b(?:def|class|import|function|const|let|var|return|select|insert|update|delete|print|console|async|await|struct|enum|public|private|sudo|git|curl|pip|npm|uv|docker|pytest|unittest)\b"
    r"|--[a-z][a-z0-9-]*"
    r"|#\d+\b|@[A-Za-z_]\w*)",
    re.IGNORECASE,
)

_CONVERSATIONAL_OR_HEDGED_RE = re.compile(
    r"\b(?:"
    r"what do you think|do you think|do you agree|in your opinion|opinion|should i|would you|could you explain|can you explain"
    r"|why does|why is|why did|tell me about|explain why"
    r"|feel|felt|feels|feeling|probably|maybe|perhaps|possibly|roughly|approximately|approx|almost|nearly|around|at least|at most"
    r"|remember|remind|reminder|meeting|appointment|schedule|scheduled|todo|to-do|agenda|deadline"
    r"|yesterday|tomorrow|today|tonight|last week|next week|last month|next month|last year|next year"
    r"|i rode|i walked|i ran|i drove|i went|i saw|i bought|i spent|i ate|i slept|i worked|i paid|i got|i had|i have|i need|i want"
    r"|my flight|my car|my bike|my order|my meeting|my boss|my team|my doctor|my dentist|my gym"
    r"|called|emailed|texted|messaged|slack|jira|ticket #|pull request|commit|branch|merge|deploy|deployment"
    r"|server|port \d|error|exception|traceback|stack trace|status code|http \d|chapter \d|section \d|page \d|episode \d"
    r"|people think|most people|everyone|someone|nobody|awesome|great|terrible|happy|sad|tired|excited|love|hate"
    r")\b",
    re.IGNORECASE,
)

_AMBIGUOUS_SLASH_DATE_RE = re.compile(r"(?<!\d)\d{1,2}/\d{1,2}/\d{2,4}(?!\d)")
_PHONE_OR_ISO_BARE_RE = re.compile(
    r"^(?:\d{4}-\d{2}-\d{2}|\d{3}-\d{3}-\d{4}|\d{3}-\d{4}|\d{1,3}(?:\.\d{1,3}){3})$"
)
_LEADING_ZERO_INT_RE = re.compile(r"(?<![0-9.])0\d+(?![0-9.])")

# ---------------------------------------------------------------------------
# Response helpers
# ---------------------------------------------------------------------------


def _abstain(reason: str) -> dict[str, Any]:
    return {
        "handled": False,
        "domain": None,
        "answer": None,
        "certificate": None,
        "abstain_reason": reason,
    }


def _normalize_input(raw: Any) -> tuple[str | None, str | None]:
    """Return (norm_q, error_reason)."""
    if not isinstance(raw, str):
        return None, "invalid_input"
    if not raw or not raw.strip():
        return None, "invalid_input"
    if len(raw) > MAX_QUESTION_LEN:
        return None, "input_limit"
    # Reject multi-paragraph / multi-line notes (allow up to 3 lines for 2-var equations)
    non_empty_lines = [ln for ln in raw.splitlines() if ln.strip()]
    if len(non_empty_lines) > 3:
        return None, "non_math_context"

    s = raw[1:] if raw.startswith("\ufeff") else raw
    if "\ufeff" in s:
        return None, "unicode_hostile"
    if "\u200b" in s:
        if _ZWSP_INSIDE_TOKEN_RE.search(s):
            return None, "unicode_hostile"
        s = s.replace("\u200b", " ")

    s = unicodedata.normalize("NFC", s)
    out: list[str] = []
    for ch in s:
        if ch in _HOSTILE_FORMAT_CHARS:
            return None, "unicode_hostile"
        cat = unicodedata.category(ch)
        if cat in ("Mn", "Mc", "Me"):
            return None, "unicode_hostile"
        if cat == "Cc" and ch not in ("\t", "\n", "\r"):
            return None, "unicode_hostile"
        if ch in _SPACE_EQUIV:
            out.append(" ")
        elif ch in _CHAR_MAP:
            out.append(_CHAR_MAP[ch])
        else:
            out.append(ch)

    norm = re.sub(r" +", " ", "".join(out)).strip()
    if not norm:
        return None, "invalid_input"
    if len(norm) > MAX_QUESTION_LEN:
        return None, "input_limit"
    return norm, None


# ---------------------------------------------------------------------------
# Exact arithmetic & formatting helpers
# ---------------------------------------------------------------------------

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

_NUM_PAT = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_SIGNED_NUM_PAT = r"-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"


def _frac_digits_ok(f: Fraction) -> bool:
    return (
        len(str(abs(f.numerator))) <= MAX_RESULT_DIGITS
        and len(str(abs(f.denominator))) <= MAX_RESULT_DIGITS
    )


def _to_frac(raw: str) -> Fraction | None:
    low = raw.lower()
    if low in _NUMBER_WORDS:
        return _NUMBER_WORDS[low]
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


def _frac_cert_str(f: Fraction) -> str:
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def _format_num(f: Fraction) -> str:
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


def _format_currency(f: Fraction, currency: str | None) -> str:
    s = _format_num(f)
    if currency == "$":
        return f"-${s[1:]}" if s.startswith("-") else f"${s}"
    return s


def _safe_pow(base: Fraction, exp: Fraction) -> tuple[Fraction | None, str | None]:
    if exp.denominator != 1:
        return None, "out_of_scope"
    e = exp.numerator
    if abs(e) > MAX_ABS_EXPONENT:
        return None, "input_limit"
    if e == 0:
        return Fraction(1, 1), None
    if base == 0:
        if e < 0:
            return None, "out_of_scope"
        return Fraction(0, 1), None
    abs_e = abs(e)
    n_abs = abs(base.numerator)
    d_abs = abs(base.denominator)
    if n_abs > 1 and abs_e * math.log10(n_abs) > MAX_RESULT_DIGITS:
        return None, "input_limit"
    if d_abs > 1 and abs_e * math.log10(d_abs) > MAX_RESULT_DIGITS:
        return None, "input_limit"
    res = base**e
    if not _frac_digits_ok(res):
        return None, "input_limit"
    return res, None


class _CertBuilder:
    """Helper to assemble strictly-typed JSON-serializable certificates."""

    def __init__(self, norm_q: str, domain: str, kind: str) -> None:
        self.norm_q = norm_q
        self.domain = domain
        self.kind = kind
        self.inputs: list[dict[str, Any]] = []
        self.steps: list[dict[str, Any]] = []
        self._counters: dict[str, int] = {}

    def _next_id(self, prefix: str) -> str:
        idx = self._counters.get(prefix, 0)
        self._counters[prefix] = idx + 1
        return f"{prefix}{idx}"

    def add_number(self, start: int, end: int) -> tuple[str, Fraction] | None:
        raw = self.norm_q[start:end]
        val = _to_frac(raw)
        if val is None:
            return None
        inp_id = self._next_id("n")
        self.inputs.append(
            {
                "id": inp_id,
                "kind": "number",
                "raw": raw,
                "span": [start, end],
                "value": _frac_cert_str(val),
            }
        )
        return inp_id, val

    def add_date(self, start: int, end: int, d: datetime.date) -> str:
        inp_id = self._next_id("d")
        self.inputs.append(
            {
                "id": inp_id,
                "kind": "date",
                "raw": self.norm_q[start:end],
                "span": [start, end],
                "value": d.isoformat(),
            }
        )
        return inp_id

    def add_unit(self, start: int, end: int, canonical: str) -> str:
        inp_id = self._next_id("u")
        self.inputs.append(
            {
                "id": inp_id,
                "kind": "unit",
                "raw": self.norm_q[start:end],
                "span": [start, end],
                "value": canonical,
            }
        )
        return inp_id

    def add_step(self, op: str, args: list[str], res: Fraction | str) -> str | None:
        if len(self.steps) >= MAX_STEPS:
            return None
        sid = f"s{len(self.steps)}"
        if isinstance(res, Fraction):
            if not _frac_digits_ok(res):
                return None
            res_str = _frac_cert_str(res)
        else:
            res_str = res
        self.steps.append({"id": sid, "op": op, "args": args, "result": res_str})
        return sid

    def build(
        self,
        params: dict[str, Any],
        res_value: str,
        res_unit: str | None,
        res_currency: str | None,
        res_format: str,
    ) -> dict[str, Any]:
        return {
            "cert_version": "stage1_v2",
            "domain": self.domain,
            "kind": self.kind,
            "inputs": self.inputs,
            "params": params,
            "steps": self.steps,
            "result": {
                "value": res_value,
                "unit": res_unit,
                "currency": res_currency,
                "format": res_format,
            },
        }


# ---------------------------------------------------------------------------
# Domain 5: Date & Calendar Parser
# ---------------------------------------------------------------------------

_MONTHS: dict[str, int] = {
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

_MONTH_PAT = (
    r"(?:january|february|march|april|may|june|july|august|september|october|november|december"
    r"|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)"
)
_DATE_PAT = (
    rf"(?:\d{{4}}-\d{{2}}-\d{{2}}"
    rf"|{_MONTH_PAT}\s+\d{{1,2}},?\s+\d{{4}}"
    rf"|\d{{1,2}}\s+{_MONTH_PAT},?\s+\d{{4}})"
)

_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

_DATE_BETWEEN_RE = re.compile(
    rf"^(?:(?:how many|number of|count(?: the)?|calculate(?: the)?|find(?: the)?)\s+)?"
    rf"(?P<biz>business\s+|working\s+|work)?days\s+(?:are\s+(?:there\s+)?)?"
    rf"(?:between|from)\s+(?P<d1>{_DATE_PAT})\s+(?:and|to|until|till)\s+(?P<d2>{_DATE_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_DATE_OFFSET_1_RE = re.compile(
    rf"^(?:(?:what\s+date\s+(?:is|was|will\s+be)|what\s+is\s+the\s+date|date|find\s+the\s+date)\s+)?"
    rf"(?P<amt>\d+)\s+(?P<unit>(?:business\s+|working\s+)?days?|workdays?|weeks?)\s+"
    rf"(?P<dir>after|from|later\s+than|before|ago\s+from|earlier\s+than|prior\s+to|ahead\s+of)\s+"
    rf"(?P<base>{_DATE_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_DATE_OFFSET_2_RE = re.compile(
    rf"^(?P<dir>add|subtract)\s+(?P<amt>\d+)\s+(?P<unit>(?:business\s+|working\s+)?days?|workdays?|weeks?)\s+"
    rf"(?:to|from)\s+(?P<base>{_DATE_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_DATE_OFFSET_3_RE = re.compile(
    rf"^(?:what\s+date\s+is\s+)?(?P<base>{_DATE_PAT})\s*(?P<dir>plus|minus)\s+"
    rf"(?P<amt>\d+)\s+(?P<unit>(?:business\s+|working\s+)?days?|workdays?|weeks?)\s*[?.]?$",
    re.IGNORECASE,
)

_DAY_OF_WEEK_RE = re.compile(
    rf"^(?:what\s+day(?:\s+of\s+the\s+week|\s+of\s+week)?\s+(?:is|was|will\s+be|falls\s+on)|day\s+of\s+(?:the\s+)?week\s+(?:for|of))\s+"
    rf"(?P<d>{_DATE_PAT})\s*[?.]?$",
    re.IGNORECASE,
)


def _parse_date_token(raw: str) -> datetime.date | None:
    s = raw.strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", s)
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = re.match(r"^([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})$", s)
    if m:
        mon = _MONTHS.get(m.group(1).lower())
        if mon:
            try:
                return datetime.date(int(m.group(3)), mon, int(m.group(2)))
            except ValueError:
                return None
    m = re.match(r"^(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})$", s)
    if m:
        mon = _MONTHS.get(m.group(2).lower())
        if mon:
            try:
                return datetime.date(int(m.group(3)), mon, int(m.group(1)))
            except ValueError:
                return None
    return None


def _biz_days_between(d1: datetime.date, d2: datetime.date) -> int:
    if d1 == d2:
        return 0
    lo, hi = (d1, d2) if d1 < d2 else (d2, d1)
    total = (hi - lo).days
    weeks, rem = divmod(total, 7)
    cnt = weeks * 5
    cur = lo + datetime.timedelta(days=weeks * 7)
    for _ in range(rem):
        cur += datetime.timedelta(days=1)
        if cur.weekday() < 5:
            cnt += 1
    return cnt


def _offset_biz_days(base: datetime.date, n: int, sign: int) -> datetime.date:
    cur = base
    rem = n
    if rem >= 5:
        while cur.weekday() >= 5 and rem > 0:
            cur += datetime.timedelta(days=sign)
            if cur.weekday() < 5:
                rem -= 1
        weeks = rem // 5
        cur += datetime.timedelta(days=sign * weeks * 7)
        rem -= weeks * 5
    while rem > 0:
        cur += datetime.timedelta(days=sign)
        if cur.weekday() < 5:
            rem -= 1
    return cur


def _try_date_calendar(norm_q: str) -> tuple[dict[str, Any] | None, str | None, str | None]:
    # 1. Days / business days between
    m = _DATE_BETWEEN_RE.match(norm_q)
    if m:
        d1 = _parse_date_token(m.group("d1"))
        d2 = _parse_date_token(m.group("d2"))
        if d1 is None or d2 is None:
            return None, None, "out_of_scope"
        biz = bool(m.group("biz"))
        cb = _CertBuilder(norm_q, "date_calendar", "days_between")
        id1 = cb.add_date(*m.span("d1"), d1)
        id2 = cb.add_date(*m.span("d2"), d2)
        val = _biz_days_between(d1, d2) if biz else abs((d2 - d1).days)
        op = "business_days_between" if biz else "days_between"
        cb.add_step(op, [id1, id2], str(val))
        unit_label = "business days" if biz else "days"
        ans = f"{val} {unit_label}"
        cert = cb.build({"start_id": id1, "end_id": id2, "business": biz}, str(val), unit_label, None, "quantity")
        return cert, ans, None

    # 2. Date offset (add/subtract/after/before)
    for regex in (_DATE_OFFSET_1_RE, _DATE_OFFSET_2_RE, _DATE_OFFSET_3_RE):
        m = regex.match(norm_q)
        if m:
            base = _parse_date_token(m.group("base"))
            if base is None:
                return None, None, "out_of_scope"
            amt = int(m.group("amt"))
            if amt > MAX_DATE_OFFSET_DAYS:
                return None, None, "input_limit"
            unit_raw = m.group("unit").lower()
            if "business" in unit_raw or "working" in unit_raw or "workday" in unit_raw:
                unit = "business_days"
            elif "week" in unit_raw:
                unit = "weeks"
                if amt * 7 > MAX_DATE_OFFSET_DAYS:
                    return None, None, "input_limit"
            else:
                unit = "days"

            dir_raw = m.group("dir").lower()
            ds, de = m.span("dir")
            if dir_raw in ("after", "from", "add", "plus", "ahead of"):
                direction = "after"
                cue_span = [ds, de]
            elif dir_raw == "later than":
                direction = "after"
                cue_span = [ds, ds + 5]  # "later"
            elif dir_raw in ("before", "subtract", "minus", "prior to"):
                direction = "before"
                cue_span = [ds, de]
            elif dir_raw == "ago from":
                direction = "before"
                cue_span = [ds, ds + 3]  # "ago"
            elif dir_raw == "earlier than":
                direction = "before"
                cue_span = [ds, ds + 7]  # "earlier"
            else:
                return None, None, "ambiguous"

            sign = 1 if direction == "after" else -1
            try:
                if unit == "days":
                    res_d = base + datetime.timedelta(days=sign * amt)
                elif unit == "weeks":
                    res_d = base + datetime.timedelta(days=sign * amt * 7)
                else:
                    res_d = _offset_biz_days(base, amt, sign)
            except OverflowError:
                return None, None, "input_limit"

            cb = _CertBuilder(norm_q, "date_calendar", "date_offset")
            # Keep inputs in span order
            base_sp = m.span("base")
            amt_sp = m.span("amt")
            if base_sp[0] < amt_sp[0]:
                bid = cb.add_date(*base_sp, base)
                added = cb.add_number(*amt_sp)
                if added is None:
                    return None, None, "input_limit"
                aid, _ = added
            else:
                added = cb.add_number(*amt_sp)
                if added is None:
                    return None, None, "input_limit"
                aid, _ = added
                bid = cb.add_date(*base_sp, base)

            iso = res_d.isoformat()
            cb.add_step(f"date_{direction}_{unit}", [bid, aid], iso)
            cert = cb.build(
                {
                    "base_id": bid,
                    "amount_id": aid,
                    "unit": unit,
                    "direction": direction,
                    "cue_span": cue_span,
                },
                iso,
                None,
                None,
                "iso_date",
            )
            return cert, iso, None

    # 3. Day of week
    m = _DAY_OF_WEEK_RE.match(norm_q)
    if m:
        d = _parse_date_token(m.group("d"))
        if d is None:
            return None, None, "out_of_scope"
        cb = _CertBuilder(norm_q, "date_calendar", "day_of_week")
        did = cb.add_date(*m.span("d"), d)
        wd = _WEEKDAYS[d.weekday()]
        cb.add_step("weekday", [did], wd)
        cert = cb.build({"date_id": did}, wd, None, None, "weekday")
        return cert, wd, None

    return None, None, None


# ---------------------------------------------------------------------------
# Domain 4: Unit Conversion Parser
# ---------------------------------------------------------------------------

_INCH_M = Fraction(254, 10000)
_FOOT_M = _INCH_M * 12
_YARD_M = _FOOT_M * 3
_MILE_M = _FOOT_M * 5280
_LB_KG = Fraction(45359237, 100000000)
_OZ_KG = _LB_KG / 16
_G0 = Fraction(980665, 100000)
_LBF_N = _LB_KG * _G0
_FTLB_NM = _LBF_N * _FOOT_M
_PSI_PA = _LBF_N / (_INCH_M * _INCH_M)
_US_GAL_L = Fraction(231, 1) * (_INCH_M**3) * 1000
_IMP_GAL_L = Fraction(454609, 100000)

_UNIT_TABLE: dict[str, tuple[str, Fraction]] = {
    "mm": ("length", Fraction(1, 1000)),
    "cm": ("length", Fraction(1, 100)),
    "m": ("length", Fraction(1, 1)),
    "km": ("length", Fraction(1000, 1)),
    "in": ("length", _INCH_M),
    "ft": ("length", _FOOT_M),
    "yd": ("length", _YARD_M),
    "mi": ("length", _MILE_M),
    "g": ("mass", Fraction(1, 1000)),
    "kg": ("mass", Fraction(1, 1)),
    "oz": ("mass", _OZ_KG),
    "lb": ("mass", _LB_KG),
    "N\u00b7m": ("torque", Fraction(1, 1)),
    "ft\u00b7lb": ("torque", _FTLB_NM),
    "kPa": ("pressure", Fraction(1000, 1)),
    "bar": ("pressure", Fraction(100000, 1)),
    "psi": ("pressure", _PSI_PA),
    "W": ("power", Fraction(1, 1)),
    "kW": ("power", Fraction(1000, 1)),
    "Wh": ("energy", Fraction(1, 1)),
    "kWh": ("energy", Fraction(1000, 1)),
    "mV": ("voltage", Fraction(1, 1000)),
    "V": ("voltage", Fraction(1, 1)),
    "kV": ("voltage", Fraction(1000, 1)),
    "mA": ("current", Fraction(1, 1000)),
    "A": ("current", Fraction(1, 1)),
    "mAh": ("charge", Fraction(1, 1000)),
    "Ah": ("charge", Fraction(1, 1)),
    "mL": ("volume", Fraction(1, 1000)),
    "L": ("volume", Fraction(1, 1)),
    "gal": ("volume", _US_GAL_L),
    "imp gal": ("volume", _IMP_GAL_L),
}

_TEMP_SET = frozenset({"\u00b0C", "\u00b0F", "K"})
_NON_NEG_DIMS = frozenset(
    {"length", "mass", "volume", "energy", "power", "pressure", "charge", "torque"}
)

_UNIT_ALIAS_MAP: dict[str, str] = {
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
    "bar": "bar",
    "bars": "bar",
    "psi": "psi",
    "kpa": "kPa",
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

_UNIT_SORTED_ALTS = "|".join(
    re.escape(k) for k in sorted(_UNIT_ALIAS_MAP.keys(), key=len, reverse=True)
)

_CONV_DIRECT_RE = re.compile(
    rf"^(?:(?:convert|change|what\s+is|express)\s+)?"
    rf"(?P<val>{_SIGNED_NUM_PAT})\s*(?P<u1>{_UNIT_SORTED_ALTS})"
    rf"\s+(?:to|into|in|as)\s+(?P<u2>{_UNIT_SORTED_ALTS})\s*[?.]?$",
    re.IGNORECASE,
)

_CONV_HOW_MANY_RE = re.compile(
    rf"^how\s+many\s+(?P<u2>{_UNIT_SORTED_ALTS})\s+(?:are\s+(?:there\s+)?)?in\s+"
    rf"(?P<val>{_SIGNED_NUM_PAT})\s*(?P<u1>{_UNIT_SORTED_ALTS})\s*[?.]?$",
    re.IGNORECASE,
)

_CONV_EQ_RE = re.compile(
    rf"^(?P<val>{_SIGNED_NUM_PAT})\s*(?P<u1>{_UNIT_SORTED_ALTS})\s*=\s*\?\s*(?P<u2>{_UNIT_SORTED_ALTS})\s*$",
    re.IGNORECASE,
)


def _try_unit_conversion(norm_q: str) -> tuple[dict[str, Any] | None, str | None, str | None]:
    m = _CONV_DIRECT_RE.match(norm_q) or _CONV_HOW_MANY_RE.match(norm_q) or _CONV_EQ_RE.match(norm_q)
    if not m:
        return None, None, None

    u1_raw = m.group("u1")
    u2_raw = m.group("u2")
    from_u = _UNIT_ALIAS_MAP.get(re.sub(r" +", " ", u1_raw.strip()).lower())
    to_u = _UNIT_ALIAS_MAP.get(re.sub(r" +", " ", u2_raw.strip()).lower())
    if not from_u or not to_u:
        return None, None, "out_of_scope"

    # Guard against bare "5 a to b" false matches with single-letter "in" or "a"
    # Require that matched unit tokens respect word boundaries
    for gname in ("u1", "u2"):
        us, ue = m.span(gname)
        if us > 0 and norm_q[us - 1].isalpha():
            return None, None, None
        if ue < len(norm_q) and norm_q[ue].isalpha():
            return None, None, None

    val_sp = m.span("val")
    u1_sp = m.span("u1")
    u2_sp = m.span("u2")

    # Temperature conversion
    if from_u in _TEMP_SET or to_u in _TEMP_SET:
        if from_u not in _TEMP_SET or to_u not in _TEMP_SET:
            return None, None, "out_of_scope"
        cb = _CertBuilder(norm_q, "unit_conversion", "temperature")
        # Add inputs in span order
        ordered = sorted(
            [("val", val_sp), ("u1", u1_sp), ("u2", u2_sp)], key=lambda t: t[1][0]
        )
        ids: dict[str, str] = {}
        val_f: Fraction | None = None
        for tag, (s, e) in ordered:
            if tag == "val":
                added = cb.add_number(s, e)
                if added is None:
                    return None, None, "input_limit"
                ids["val"], val_f = added
            elif tag == "u1":
                ids["u1"] = cb.add_unit(s, e, from_u)
            else:
                ids["u2"] = cb.add_unit(s, e, to_u)
        assert val_f is not None

        # Absolute zero check
        if from_u == "K":
            kelvin = val_f
        elif from_u == "\u00b0C":
            kelvin = val_f + Fraction(27315, 100)
        else:
            kelvin = (val_f - Fraction(32)) * Fraction(5, 9) + Fraction(27315, 100)
        if kelvin < 0:
            return None, None, "out_of_scope"

        vid = ids["val"]
        if from_u == to_u:
            res = val_f
            cb.add_step("identity", [vid], res)
        elif from_u == "\u00b0C" and to_u == "\u00b0F":
            s0 = cb.add_step("mul", [vid, "const:9/5"], val_f * Fraction(9, 5))
            assert s0 is not None
            res = val_f * Fraction(9, 5) + Fraction(32)
            cb.add_step("add", [s0, "const:32"], res)
        elif from_u == "\u00b0F" and to_u == "\u00b0C":
            s0 = cb.add_step("sub", [vid, "const:32"], val_f - Fraction(32))
            assert s0 is not None
            res = (val_f - Fraction(32)) * Fraction(5, 9)
            cb.add_step("mul", [s0, "const:5/9"], res)
        elif from_u == "\u00b0C" and to_u == "K":
            res = val_f + Fraction(27315, 100)
            cb.add_step("add", [vid, "const:27315/100"], res)
        elif from_u == "K" and to_u == "\u00b0C":
            res = val_f - Fraction(27315, 100)
            cb.add_step("sub", [vid, "const:27315/100"], res)
        elif from_u == "\u00b0F" and to_u == "K":
            s0 = cb.add_step("sub", [vid, "const:32"], val_f - Fraction(32))
            assert s0 is not None
            s1 = cb.add_step("mul", [s0, "const:5/9"], (val_f - Fraction(32)) * Fraction(5, 9))
            assert s1 is not None
            res = (val_f - Fraction(32)) * Fraction(5, 9) + Fraction(27315, 100)
            cb.add_step("add", [s1, "const:27315/100"], res)
        else:  # K -> °F
            s0 = cb.add_step("sub", [vid, "const:27315/100"], val_f - Fraction(27315, 100))
            assert s0 is not None
            s1 = cb.add_step("mul", [s0, "const:9/5"], (val_f - Fraction(27315, 100)) * Fraction(9, 5))
            assert s1 is not None
            res = (val_f - Fraction(27315, 100)) * Fraction(9, 5) + Fraction(32)
            cb.add_step("add", [s1, "const:32"], res)

        ans = f"{_format_num(res)} {to_u}"
        cert = cb.build(
            {
                "value_id": ids["val"],
                "from_unit_id": ids["u1"],
                "to_unit_id": ids["u2"],
                "dimension": "temperature",
            },
            _frac_cert_str(res),
            to_u,
            None,
            "quantity",
        )
        return cert, ans, None

    # Linear unit conversion
    if from_u not in _UNIT_TABLE or to_u not in _UNIT_TABLE:
        return None, None, "out_of_scope"
    dim1, fac1 = _UNIT_TABLE[from_u]
    dim2, fac2 = _UNIT_TABLE[to_u]
    if dim1 != dim2:
        return None, None, "out_of_scope"

    cb = _CertBuilder(norm_q, "unit_conversion", "linear")
    ordered = sorted([("val", val_sp), ("u1", u1_sp), ("u2", u2_sp)], key=lambda t: t[1][0])
    ids = {}
    val_f = None
    for tag, (s, e) in ordered:
        if tag == "val":
            added = cb.add_number(s, e)
            if added is None:
                return None, None, "input_limit"
            ids["val"], val_f = added
        elif tag == "u1":
            ids["u1"] = cb.add_unit(s, e, from_u)
        else:
            ids["u2"] = cb.add_unit(s, e, to_u)
    assert val_f is not None

    if dim1 in _NON_NEG_DIMS and val_f < 0:
        return None, None, "out_of_scope"

    factor = fac1 / fac2
    res = val_f * factor
    if not _frac_digits_ok(res):
        return None, None, "input_limit"
    cb.add_step("mul", [ids["val"], "const:factor"], res)
    ans = f"{_format_num(res)} {to_u}"
    cert = cb.build(
        {
            "value_id": ids["val"],
            "from_unit_id": ids["u1"],
            "to_unit_id": ids["u2"],
            "dimension": dim1,
            "factor": _frac_cert_str(factor),
        },
        _frac_cert_str(res),
        to_u,
        None,
        "quantity",
    )
    return cert, ans, None


# ---------------------------------------------------------------------------
# Domain 3: Rate, Time, Distance, Work, and Electrical Parser
# ---------------------------------------------------------------------------

_SPD_U_PAT = r"(?:km/h|kmh|kph|km\s+per\s+hour|kilometers\s+per\s+hour|kilometres\s+per\s+hour|mph|mi/h|miles\s+per\s+hour|m/s|meters\s+per\s+second|metres\s+per\s+second)"
_DIST_U_PAT = r"(?:kilometers|kilometres|kilometer|kilometre|km|miles|mile|mi|meters|metres|meter|metre|m)"
_TIME_H_PAT = r"(?:hours|hour|hrs|hr|h)"
_TIME_M_PAT = r"(?:minutes|minute|mins|min)"
_TIME_S_PAT = r"(?:seconds|second|secs|sec|s)"
_TIME_D_PAT = r"(?:days|day)"
_TIME_ANY_PAT = rf"(?:{_TIME_H_PAT}|{_TIME_M_PAT}|{_TIME_S_PAT}|{_TIME_D_PAT})"

_COMPOUND_TIME_PAT = (
    rf"(?P<t1>{_NUM_PAT})\s*(?P<tu1>{_TIME_H_PAT}|{_TIME_M_PAT}|{_TIME_S_PAT})"
    rf"(?:\s*(?:and\s+)?(?P<t2>{_NUM_PAT})\s*(?P<tu2>{_TIME_M_PAT}|{_TIME_S_PAT}))?"
)

_DIST_Q_RE = re.compile(
    rf"^(?:(?:(?:if\s+(?:you\s+|a\s+\w+\s+)?)?(?:travel(?:ing|ling)?|driv(?:ing|e)|mov(?:ing|e)|running|cycling|going)\s+)?at\s+|at\s+)?"
    rf"(?P<spd>{_NUM_PAT})\s*(?P<su>{_SPD_U_PAT})\s+for\s+{_COMPOUND_TIME_PAT}"
    rf"(?:,?\s*(?:how\s+far(?:\s+(?:do\s+you|does\s+it|will\s+(?:you|it))\s+(?:travel|go|cover))?|what\s+(?:is\s+the\s+)?distance(?:\s+is\s+covered|\s+covered)?))?\s*[?.]?$",
    re.IGNORECASE,
)

_DIST_Q2_RE = re.compile(
    rf"^(?:how\s+far(?:\s+(?:do\s+you|does\s+a\s+\w+|does\s+it|will\s+(?:you|it))\s+(?:travel|go))?|what\s+distance\s+is\s+covered)\s+"
    rf"(?:(?:traveling|driving|moving)\s+)?at\s+(?P<spd>{_NUM_PAT})\s*(?P<su>{_SPD_U_PAT})\s+for\s+{_COMPOUND_TIME_PAT}\s*[?.]?$",
    re.IGNORECASE,
)

_TIME_Q_RE = re.compile(
    rf"^(?:how\s+long(?:\s+(?:does\s+it\s+take|will\s+it\s+take|to\s+take))?\s+(?:to\s+)?(?:travel|drive|go|cover|run|walk)?\s*|travel\s+time\s+(?:for|to\s+cover)\s+)"
    rf"(?P<dist>{_NUM_PAT})\s*(?P<du>{_DIST_U_PAT})\s+at\s+(?P<spd>{_NUM_PAT})\s*(?P<su>{_SPD_U_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_SPEED_Q_RE = re.compile(
    rf"^(?:what\s+is\s+the\s+(?:average\s+)?speed\s+(?:to\s+(?:travel|drive|cover|go)\s+|for\s+)?|(?:average\s+)?speed\s+(?:for|to\s+travel)\s+)"
    rf"(?P<dist>{_NUM_PAT})\s*(?P<du>{_DIST_U_PAT})\s+in\s+{_COMPOUND_TIME_PAT}\s*[?.]?$",
    re.IGNORECASE,
)

# Combined work: 2 or 3 workers/pumps/pipes
_WORKER_LABEL = r"(?:pump|pipe|worker|machine|printer|tap|hose|crew|person|painter|builder)\s+[A-Za-z0-9]+"
_WORK_2_RE = re.compile(
    rf"^(?:if\s+)?(?P<l1>{_WORKER_LABEL})\s+(?P<v1>takes|fills(?:\s+a\s+tank)?\s+in|finishes(?:\s+a\s+job)?\s+in|completes(?:\s+a\s+job)?\s+in|can\s+(?:fill|finish|complete)(?:\s+\w+\s+\w+)?\s+in)\s+"
    rf"(?P<t1>{_NUM_PAT})\s*(?P<u1>{_TIME_H_PAT}|{_TIME_M_PAT}|{_TIME_D_PAT})"
    rf"(?:,?\s+and|\s*,)\s+(?P<l2>{_WORKER_LABEL})\s+"
    rf"(?P<v2>takes|fills(?:\s+a\s+tank|\s+it)?\s+in|drains(?:\s+a\s+tank|\s+it)?\s+in|empties(?:\s+a\s+tank|\s+it)?\s+in|finishes(?:\s+a\s+job|\s+it)?\s+in|in|can\s+(?:fill|drain|empty|finish)(?:\s+it)?\s+in)\s+"
    rf"(?P<t2>{_NUM_PAT})\s*(?P<u2>{_TIME_H_PAT}|{_TIME_M_PAT}|{_TIME_D_PAT})"
    rf"(?:\s+together)?(?:[.,]\s*(?:how\s+long(?:\s+(?:do\s+they|does\s+it|will\s+(?:they|it)))?\s+(?:take|to\s+fill|to\s+finish|working)?(?:\s+together|\s+combined|\s+working\s+together)?))?\s*[?.]?$",
    re.IGNORECASE,
)

_WORK_3_RE = re.compile(
    rf"^(?:if\s+)?(?P<l1>{_WORKER_LABEL})\s+(?:takes|finishes(?:\s+a\s+job)?\s+in|fills(?:\s+a\s+tank)?\s+in)\s+"
    rf"(?P<t1>{_NUM_PAT})\s*(?P<u1>{_TIME_H_PAT}|{_TIME_M_PAT}|{_TIME_D_PAT}),\s+"
    rf"(?P<l2>{_WORKER_LABEL})\s+(?:takes|in)\s+(?P<t2>{_NUM_PAT})\s*(?P<u2>{_TIME_H_PAT}|{_TIME_M_PAT}|{_TIME_D_PAT}),?\s*(?:and\s+)?"
    rf"(?P<l3>{_WORKER_LABEL})\s+(?:takes|in)\s+(?P<t3>{_NUM_PAT})\s*(?P<u3>{_TIME_H_PAT}|{_TIME_M_PAT}|{_TIME_D_PAT})"
    rf"(?:[.,]\s*(?:how\s+long(?:\s+(?:do\s+they|will\s+they))?\s+(?:take\s+)?(?:working\s+)?together))?\s*[?.]?$",
    re.IGNORECASE,
)

# Electrical / EV formulas
_ELEC_POWER_RE = re.compile(
    rf"^(?:what\s+is\s+the\s+power(?:\s+in\s+(?P<ru>kW|W))?\s+(?:of|for)\s+|power\s+(?:of|for)\s+)"
    rf"(?P<v>{_NUM_PAT})\s*(?:V|volts?)\s*(?:at|and|\*)\s*(?P<a>{_NUM_PAT})\s*(?:A|amps?|amperes?)\s*[?.]?$",
    re.IGNORECASE,
)

_ELEC_CURRENT_RE = re.compile(
    rf"^(?:what\s+is\s+the\s+current(?:\s+in\s+A)?\s+(?:of|for)\s+|how\s+many\s+amps?\s+(?:is|for)\s+)"
    rf"(?P<p>{_NUM_PAT})\s*(?P<pu>kW|W|kilowatts?|watts?)\s+at\s+(?P<v>{_NUM_PAT})\s*(?:V|volts?)\s*[?.]?$",
    re.IGNORECASE,
)

_ELEC_VOLT_RE = re.compile(
    rf"^(?:what\s+is\s+the\s+voltage(?:\s+in\s+V)?\s+(?:of|for)\s+|how\s+many\s+volts?\s+(?:is|for)\s+)"
    rf"(?P<p>{_NUM_PAT})\s*(?P<pu>kW|W|kilowatts?|watts?)\s+at\s+(?P<a>{_NUM_PAT})\s*(?:A|amps?|amperes?)\s*[?.]?$",
    re.IGNORECASE,
)

_ELEC_VAH_RE = re.compile(
    rf"^(?:what\s+is\s+the\s+(?:energy|capacity)(?:\s+in\s+(?P<ru>kWh|Wh))?\s+(?:of|for)\s+(?:a\s+)?)?"
    rf"(?P<v>{_NUM_PAT})\s*(?:V|volts?)\s+(?P<ah>{_NUM_PAT})\s*(?:Ah|amp-hours?)\s*(?:battery(?:\s+pack)?)?(?:\s+in\s+(?P<ru2>kWh|Wh))?\s*[?.]?$",
    re.IGNORECASE,
)

_ELEC_CHARGE_RE = re.compile(
    rf"^(?:how\s+long(?:\s+(?:does\s+it\s+take|will\s+it\s+take))?\s+to\s+charge\s+(?:a\s+)?|charge\s+time\s+(?:for\s+)?(?:a\s+)?)"
    rf"(?P<e>{_NUM_PAT})\s*(?P<eu>kWh|Wh)\s*(?:battery(?:\s+pack)?)?\s+at\s+(?P<p>{_NUM_PAT})\s*(?P<pu>kW|W)\s*[?.]?$",
    re.IGNORECASE,
)

_ELEC_ENERGY_PT_RE = re.compile(
    rf"^(?:how\s+much\s+energy(?:\s+in\s+(?P<ru>kWh|Wh))?\s+(?:does|is\s+used\s+by)\s+(?:a\s+)?)?"
    rf"(?P<p>{_NUM_PAT})\s*(?P<pu>kW|W)\s+(?:load|heater|motor|charger|device)?\s*(?:running\s+)?for\s+"
    rf"(?P<t>{_NUM_PAT})\s*(?P<tu>{_TIME_H_PAT}|{_TIME_M_PAT})(?:\s+in\s+(?P<ru2>kWh|Wh))?\s*[?.]?$",
    re.IGNORECASE,
)


def _norm_speed_unit(raw: str) -> str | None:
    s = re.sub(r"\s+", " ", raw.strip().lower())
    if s in ("km/h", "kmh", "kph", "km per hour", "kilometers per hour", "kilometres per hour"):
        return "km/h"
    if s in ("mph", "mi/h", "miles per hour"):
        return "mph"
    if s in ("m/s", "meters per second", "metres per second"):
        return "m/s"
    return None


def _norm_dist_unit(raw: str) -> str | None:
    return _UNIT_ALIAS_MAP.get(raw.strip().lower())


def _norm_time_unit(raw: str) -> str | None:
    s = raw.strip().lower()
    if s in ("h", "hr", "hrs", "hour", "hours"):
        return "h"
    if s in ("min", "mins", "minute", "minutes"):
        return "min"
    if s in ("s", "sec", "secs", "second", "seconds"):
        return "s"
    if s in ("day", "days"):
        return "days"
    return None


def _build_time_steps(
    cb: _CertBuilder, parts: list[tuple[str, Fraction, str]], base_u: str
) -> tuple[str | None, Fraction | None]:
    part_step_ids: list[str] = []
    total = Fraction(0)
    for pid, val, u in parts:
        if u == base_u:
            part_step_ids.append(pid)
            total += val
        elif u == "min" and base_u == "h":
            v = val / Fraction(60)
            sid = cb.add_step("div", [pid, "const:60"], v)
            if sid is None:
                return None, None
            part_step_ids.append(sid)
            total += v
        elif u == "s" and base_u == "h":
            v = val / Fraction(3600)
            sid = cb.add_step("div", [pid, "const:3600"], v)
            if sid is None:
                return None, None
            part_step_ids.append(sid)
            total += v
        elif u == "h" and base_u == "s":
            v = val * Fraction(3600)
            sid = cb.add_step("mul", [pid, "const:3600"], v)
            if sid is None:
                return None, None
            part_step_ids.append(sid)
            total += v
        elif u == "min" and base_u == "s":
            v = val * Fraction(60)
            sid = cb.add_step("mul", [pid, "const:60"], v)
            if sid is None:
                return None, None
            part_step_ids.append(sid)
            total += v
        else:
            return None, None

    if len(part_step_ids) == 1:
        return part_step_ids[0], total
    sum_sid = cb.add_step("add", part_step_ids, total)
    return sum_sid, total


def _try_rate_work(norm_q: str) -> tuple[dict[str, Any] | None, str | None, str | None]:
    # 1. Distance = speed * time
    m = _DIST_Q_RE.match(norm_q) or _DIST_Q2_RE.match(norm_q)
    if m:
        sunit = _norm_speed_unit(m.group("su"))
        tu1 = _norm_time_unit(m.group("tu1"))
        if not sunit or not tu1:
            return None, None, "out_of_scope"
        dist_u, base_tu = {"km/h": ("km", "h"), "mph": ("mi", "h"), "m/s": ("m", "s")}[sunit]
        cb = _CertBuilder(norm_q, "rate_work", "distance")
        added_s = cb.add_number(*m.span("spd"))
        added_t1 = cb.add_number(*m.span("t1"))
        if not added_s or not added_t1:
            return None, None, "input_limit"
        sid, spd = added_s
        t1id, t1v = added_t1
        if spd <= 0 or t1v < 0:
            return None, None, "out_of_scope"
        tparts_info = [(t1id, t1v, tu1)]
        tparts_param = [{"id": t1id, "unit": tu1}]
        if m.group("t2"):
            tu2 = _norm_time_unit(m.group("tu2"))
            if not tu2:
                return None, None, "out_of_scope"
            added_t2 = cb.add_number(*m.span("t2"))
            if not added_t2:
                return None, None, "input_limit"
            t2id, t2v = added_t2
            if t2v < 0:
                return None, None, "out_of_scope"
            tparts_info.append((t2id, t2v, tu2))
            tparts_param.append({"id": t2id, "unit": tu2})
        t_ref, total_t = _build_time_steps(cb, tparts_info, base_tu)
        if t_ref is None or total_t is None or total_t <= 0:
            return None, None, "out_of_scope"
        dist = spd * total_t
        if cb.add_step("mul", [sid, t_ref], dist) is None:
            return None, None, "input_limit"
        ans = f"{_format_num(dist)} {dist_u}"
        cert = cb.build(
            {
                "speed_id": sid,
                "speed_unit": sunit,
                "time_parts": tparts_param,
                "result_unit": dist_u,
            },
            _frac_cert_str(dist),
            dist_u,
            None,
            "quantity",
        )
        return cert, ans, None

    # 2. Time = distance / speed
    m = _TIME_Q_RE.match(norm_q)
    if m:
        du = _norm_dist_unit(m.group("du"))
        su = _norm_speed_unit(m.group("su"))
        if not du or not su:
            return None, None, "out_of_scope"
        exp_du, base_tu = {"km/h": ("km", "h"), "mph": ("mi", "h"), "m/s": ("m", "s")}[su]
        if du != exp_du:
            return None, None, "out_of_scope"
        cb = _CertBuilder(norm_q, "rate_work", "travel_time")
        added_d = cb.add_number(*m.span("dist"))
        added_s = cb.add_number(*m.span("spd"))
        if not added_d or not added_s:
            return None, None, "input_limit"
        did, dv = added_d
        sid, sv = added_s
        if dv < 0 or sv <= 0:
            return None, None, "out_of_scope"
        res = dv / sv
        cb.add_step("div", [did, sid], res)
        ans = f"{_format_num(res)} {base_tu}"
        cert = cb.build(
            {
                "dist_id": did,
                "dist_unit": du,
                "speed_id": sid,
                "speed_unit": su,
                "result_unit": base_tu,
            },
            _frac_cert_str(res),
            base_tu,
            None,
            "quantity",
        )
        return cert, ans, None

    # 3. Speed = distance / time
    m = _SPEED_Q_RE.match(norm_q)
    if m:
        du = _norm_dist_unit(m.group("du"))
        tu1 = _norm_time_unit(m.group("tu1"))
        if du not in ("km", "mi", "m") or not tu1:
            return None, None, "out_of_scope"
        su, base_tu = {"km": ("km/h", "h"), "mi": ("mph", "h"), "m": ("m/s", "s")}[du]
        cb = _CertBuilder(norm_q, "rate_work", "speed")
        added_d = cb.add_number(*m.span("dist"))
        added_t1 = cb.add_number(*m.span("t1"))
        if not added_d or not added_t1:
            return None, None, "input_limit"
        did, dv = added_d
        t1id, t1v = added_t1
        if dv < 0 or t1v < 0:
            return None, None, "out_of_scope"
        tparts_info = [(t1id, t1v, tu1)]
        tparts_param = [{"id": t1id, "unit": tu1}]
        if m.group("t2"):
            tu2 = _norm_time_unit(m.group("tu2"))
            if not tu2:
                return None, None, "out_of_scope"
            added_t2 = cb.add_number(*m.span("t2"))
            if not added_t2:
                return None, None, "input_limit"
            t2id, t2v = added_t2
            if t2v < 0:
                return None, None, "out_of_scope"
            tparts_info.append((t2id, t2v, tu2))
            tparts_param.append({"id": t2id, "unit": tu2})
        t_ref, total_t = _build_time_steps(cb, tparts_info, base_tu)
        if t_ref is None or total_t is None or total_t <= 0:
            return None, None, "out_of_scope"
        spd = dv / total_t
        cb.add_step("div", [did, t_ref], spd)
        ans = f"{_format_num(spd)} {su}"
        cert = cb.build(
            {
                "dist_id": did,
                "dist_unit": du,
                "time_parts": tparts_param,
                "result_unit": su,
            },
            _frac_cert_str(spd),
            su,
            None,
            "quantity",
        )
        return cert, ans, None

    # 4. Combined work (2 or 3 workers)
    m3 = _WORK_3_RE.match(norm_q)
    m2 = None if m3 else _WORK_2_RE.match(norm_q)
    if m3 or m2:
        m_w = m3 or m2
        assert m_w is not None
        if not any(w in norm_q.lower() for w in ("together", "combined", "both", "same time", "simultaneously")):
            return None, None, "ambiguous"
        cb = _CertBuilder(norm_q, "rate_work", "combined_work")
        workers_param: list[dict[str, Any]] = []
        rate_sids: list[str] = []
        net_rate = Fraction(0)
        count = 3 if m3 else 2
        base_u: str | None = None
        for idx in range(1, count + 1):
            u = _norm_time_unit(m_w.group(f"u{idx}"))
            if u not in ("h", "min", "days"):
                return None, None, "out_of_scope"
            if base_u is None:
                base_u = u
            elif u != base_u:
                return None, None, "out_of_scope"
            added = cb.add_number(*m_w.span(f"t{idx}"))
            if not added:
                return None, None, "input_limit"
            wid, wv = added
            if wv <= 0:
                return None, None, "out_of_scope"
            sign = 1
            if not m3 and idx == 2:
                v2_txt = m_w.group("v2").lower()
                if any(dw in v2_txt for dw in ("drain", "empty", "empties")):
                    sign = -1
            rate_v = Fraction(1, 1) / wv
            r_sid = cb.add_step("div", ["const:1", wid], rate_v)
            if r_sid is None:
                return None, None, "input_limit"
            if sign == -1:
                r_sid = cb.add_step("neg", [r_sid], -rate_v)
                if r_sid is None:
                    return None, None, "input_limit"
                net_rate -= rate_v
            else:
                net_rate += rate_v
            rate_sids.append(r_sid)
            workers_param.append({"id": wid, "unit": u, "sign": sign})

        if net_rate <= 0 or base_u is None:
            return None, None, "out_of_scope"
        sum_sid = cb.add_step("add", rate_sids, net_rate)
        if sum_sid is None:
            return None, None, "input_limit"
        res = Fraction(1, 1) / net_rate
        cb.add_step("div", ["const:1", sum_sid], res)
        ans = f"{_format_num(res)} {base_u}"
        cert = cb.build(
            {"workers": workers_param, "result_unit": base_u},
            _frac_cert_str(res),
            base_u,
            None,
            "quantity",
        )
        return cert, ans, None

    # 5. Electrical / EV formulas
    m = _ELEC_POWER_RE.match(norm_q)
    if m:
        ru = "kW" if (m.group("ru") and m.group("ru").lower() == "kw") else "W"
        cb = _CertBuilder(norm_q, "rate_work", "electrical")
        av = cb.add_number(*m.span("v"))
        aa = cb.add_number(*m.span("a"))
        if not av or not aa or av[1] <= 0 or aa[1] <= 0:
            return None, None, "out_of_scope"
        watts = av[1] * aa[1]
        s0 = cb.add_step("mul", [av[0], aa[0]], watts)
        assert s0 is not None
        res = watts / Fraction(1000) if ru == "kW" else watts
        if ru == "kW":
            cb.add_step("div", [s0, "const:1000"], res)
        ans = f"{_format_num(res)} {ru}"
        cert = cb.build(
            {"subkind": "power_from_va", "a_id": av[0], "a_unit": "V", "b_id": aa[0], "b_unit": "A", "result_unit": ru},
            _frac_cert_str(res),
            ru,
            None,
            "quantity",
        )
        return cert, ans, None

    m = _ELEC_CURRENT_RE.match(norm_q)
    if m:
        pu = "kW" if m.group("pu").lower().startswith("k") else "W"
        cb = _CertBuilder(norm_q, "rate_work", "electrical")
        ap = cb.add_number(*m.span("p"))
        av = cb.add_number(*m.span("v"))
        if not ap or not av or ap[1] <= 0 or av[1] <= 0:
            return None, None, "out_of_scope"
        p_ref = ap[0]
        watts = ap[1]
        if pu == "kW":
            watts = ap[1] * Fraction(1000)
            s0 = cb.add_step("mul", [ap[0], "const:1000"], watts)
            assert s0 is not None
            p_ref = s0
        res = watts / av[1]
        cb.add_step("div", [p_ref, av[0]], res)
        ans = f"{_format_num(res)} A"
        cert = cb.build(
            {"subkind": "current_from_wv", "a_id": ap[0], "a_unit": pu, "b_id": av[0], "b_unit": "V", "result_unit": "A"},
            _frac_cert_str(res),
            "A",
            None,
            "quantity",
        )
        return cert, ans, None

    m = _ELEC_VOLT_RE.match(norm_q)
    if m:
        pu = "kW" if m.group("pu").lower().startswith("k") else "W"
        cb = _CertBuilder(norm_q, "rate_work", "electrical")
        ap = cb.add_number(*m.span("p"))
        aa = cb.add_number(*m.span("a"))
        if not ap or not aa or ap[1] <= 0 or aa[1] <= 0:
            return None, None, "out_of_scope"
        p_ref = ap[0]
        watts = ap[1]
        if pu == "kW":
            watts = ap[1] * Fraction(1000)
            s0 = cb.add_step("mul", [ap[0], "const:1000"], watts)
            assert s0 is not None
            p_ref = s0
        res = watts / aa[1]
        cb.add_step("div", [p_ref, aa[0]], res)
        ans = f"{_format_num(res)} V"
        cert = cb.build(
            {"subkind": "voltage_from_wa", "a_id": ap[0], "a_unit": pu, "b_id": aa[0], "b_unit": "A", "result_unit": "V"},
            _frac_cert_str(res),
            "V",
            None,
            "quantity",
        )
        return cert, ans, None

    m = _ELEC_VAH_RE.match(norm_q)
    if m:
        # Require explicit intent (either "what is..." or "in Wh/kWh") so bare "48V 20Ah battery" note does not fire!
        ru_tok = m.group("ru") or m.group("ru2")
        if not ru_tok and not norm_q.lower().startswith("what is"):
            return None, None, None
        ru = "kWh" if (ru_tok and ru_tok.lower() == "kwh") else "Wh"
        cb = _CertBuilder(norm_q, "rate_work", "electrical")
        av = cb.add_number(*m.span("v"))
        aah = cb.add_number(*m.span("ah"))
        if not av or not aah or av[1] <= 0 or aah[1] <= 0:
            return None, None, "out_of_scope"
        wh = av[1] * aah[1]
        s0 = cb.add_step("mul", [av[0], aah[0]], wh)
        assert s0 is not None
        res = wh / Fraction(1000) if ru == "kWh" else wh
        if ru == "kWh":
            cb.add_step("div", [s0, "const:1000"], res)
        ans = f"{_format_num(res)} {ru}"
        cert = cb.build(
            {"subkind": "energy_from_vah", "a_id": av[0], "a_unit": "V", "b_id": aah[0], "b_unit": "Ah", "result_unit": ru},
            _frac_cert_str(res),
            ru,
            None,
            "quantity",
        )
        return cert, ans, None

    m = _ELEC_CHARGE_RE.match(norm_q)
    if m:
        eu = "kWh" if m.group("eu").lower() == "kwh" else "Wh"
        pu = "kW" if m.group("pu").lower() == "kw" else "W"
        cb = _CertBuilder(norm_q, "rate_work", "electrical")
        ae = cb.add_number(*m.span("e"))
        ap = cb.add_number(*m.span("p"))
        if not ae or not ap or ae[1] <= 0 or ap[1] <= 0:
            return None, None, "out_of_scope"
        e_ref, e_wh = ae[0], ae[1]
        if eu == "kWh":
            e_wh = ae[1] * Fraction(1000)
            s_e = cb.add_step("mul", [ae[0], "const:1000"], e_wh)
            assert s_e is not None
            e_ref = s_e
        p_ref, p_w = ap[0], ap[1]
        if pu == "kW":
            p_w = ap[1] * Fraction(1000)
            s_p = cb.add_step("mul", [ap[0], "const:1000"], p_w)
            assert s_p is not None
            p_ref = s_p
        res = e_wh / p_w
        cb.add_step("div", [e_ref, p_ref], res)
        ans = f"{_format_num(res)} h"
        cert = cb.build(
            {"subkind": "charge_time", "a_id": ae[0], "a_unit": eu, "b_id": ap[0], "b_unit": pu, "result_unit": "h"},
            _frac_cert_str(res),
            "h",
            None,
            "quantity",
        )
        return cert, ans, None

    m = _ELEC_ENERGY_PT_RE.match(norm_q)
    if m:
        ru_tok = m.group("ru") or m.group("ru2")
        if not ru_tok and not norm_q.lower().startswith("how much energy"):
            return None, None, None
        pu = "kW" if m.group("pu").lower() == "kw" else "W"
        tu = _norm_time_unit(m.group("tu"))
        if tu not in ("h", "min"):
            return None, None, "out_of_scope"
        ru = "kWh" if (ru_tok and ru_tok.lower() == "kwh") or (not ru_tok and pu == "kW") else "Wh"
        cb = _CertBuilder(norm_q, "rate_work", "electrical")
        ap = cb.add_number(*m.span("p"))
        at = cb.add_number(*m.span("t"))
        if not ap or not at or ap[1] <= 0 or at[1] <= 0:
            return None, None, "out_of_scope"
        p_ref, p_w = ap[0], ap[1]
        if pu == "kW":
            p_w = ap[1] * Fraction(1000)
            s_p = cb.add_step("mul", [ap[0], "const:1000"], p_w)
            assert s_p is not None
            p_ref = s_p
        t_ref, t_h = at[0], at[1]
        if tu == "min":
            t_h = at[1] / Fraction(60)
            s_t = cb.add_step("div", [at[0], "const:60"], t_h)
            assert s_t is not None
            t_ref = s_t
        wh = p_w * t_h
        s_wh = cb.add_step("mul", [p_ref, t_ref], wh)
        assert s_wh is not None
        res = wh / Fraction(1000) if ru == "kWh" else wh
        if ru == "kWh":
            cb.add_step("div", [s_wh, "const:1000"], res)
        ans = f"{_format_num(res)} {ru}"
        cert = cb.build(
            {"subkind": "energy_from_pt", "a_id": ap[0], "a_unit": pu, "b_id": at[0], "b_unit": tu, "result_unit": ru},
            _frac_cert_str(res),
            ru,
            None,
            "quantity",
        )
        return cert, ans, None

    return None, None, None


# ---------------------------------------------------------------------------
# Domain 2: Percentage, Ratio, and Proportion Parser
# ---------------------------------------------------------------------------

_PCT_OF_RE = re.compile(
    rf"^(?:(?:what\s+is|calculate|compute|find)\s+)?(?P<pct>{_NUM_PAT})\s*(?:%|percent)\s+of\s+(?P<cur>\$)?(?P<base>{_NUM_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_PCT_OFF_RE = re.compile(
    rf"^(?:(?:what\s+is|calculate|find)\s+)?(?P<pct>{_NUM_PAT})\s*(?:%|percent)\s+(?P<cue>off|discount\s+off|less\s+than|more\s+than)\s+(?P<cur>\$)?(?P<base>{_NUM_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_PCT_ADD_TAX_RE = re.compile(
    rf"^(?:(?P<cue>add)\s+(?P<pct>{_NUM_PAT})\s*(?:%|percent)(?:\s+(?:tax|tip|markup|surcharge))?\s+to\s+(?P<cur>\$)?(?P<base>{_NUM_PAT}))\s*[?.]?$",
    re.IGNORECASE,
)

_PCT_BASE_VERB_RE = re.compile(
    rf"^(?:(?:what\s+is|calculate|find)\s+)?(?P<cue>increase|decrease|raise|reduce)\s+(?P<cur>\$)?(?P<base>{_NUM_PAT})\s+by\s+(?P<pct>{_NUM_PAT})\s*(?:%|percent)\s*[?.]?$",
    re.IGNORECASE,
)

_PCT_CHAIN_RE = re.compile(
    rf"^(?:(?:what\s+is|start\s+with|a\s+price\s+of|an?\s+item\s+(?:costing|priced\s+at)|an?)\s+)?"
    rf"(?P<cur>\$)?(?P<base>{_NUM_PAT})(?:\s+(?:jacket|item|shirt|product|price|tool|part)\s+is)?\s*,?\s*"
    rf"(?P<rest>(?:(?:increased\s+by|decreased\s+by|marked\s+up\s+by|marked\s+down\s+by|discounted\s+by|raised\s+by|reduced\s+by|up\s+by|down\s+by|plus|minus|increase\s+by|decrease\s+by)\s+{_NUM_PAT}\s*(?:%|percent)(?:\s*,?\s*(?:and\s+)?(?:then\s+)?)?)+)"
    rf"(?:[.,]?\s*(?:what\s+is\s+the\s+(?:final|new|sale|resulting)\s+(?:price|value|amount|total)))?\s*[?.]?$",
    re.IGNORECASE,
)

_PCT_CHAIN_ITEM_RE = re.compile(
    rf"(?P<cue>increased\s+by|decreased\s+by|marked\s+up\s+by|marked\s+down\s+by|discounted\s+by|raised\s+by|reduced\s+by|up\s+by|down\s+by|plus|minus|increase\s+by|decrease\s+by)\s+(?P<pct>{_NUM_PAT})\s*(?:%|percent)",
    re.IGNORECASE,
)

_PCT_REVERSE_RE = re.compile(
    rf"^(?:(?:after|following)\s+(?:a|an)\s+(?P<pct>{_NUM_PAT})\s*(?:%|percent)\s+(?P<cue>discount|markdown|decrease|reduction|tax|markup|increase|surcharge)\s*,?\s*(?:the\s+(?:final|sale|new)?\s*(?:price|cost|total|value)\s+is\s+)?(?P<cur>\$)?(?P<final>{_NUM_PAT})"
    rf"|(?:a\s+)?(?:price|total|cost|value)\s+after\s+(?:a|an)\s+(?P<pct2>{_NUM_PAT})\s*(?:%|percent)\s+(?P<cue2>discount|markdown|decrease|tax|markup|increase)\s+is\s+(?P<cur2>\$)?(?P<final2>{_NUM_PAT}))"
    rf"(?:[.,]\s*what\s+was\s+the\s+(?:original|pre-tax|pretax|initial)\s+(?:price|cost|total|value))?\s*[?.]?$",
    re.IGNORECASE,
)

_PCT_WHAT_RE = re.compile(
    rf"^what\s+(?:percent|percentage)\s+of\s+\$?(?P<whole>{_NUM_PAT})\s+is\s+\$?(?P<part>{_NUM_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_PCT_WHAT_ALT_RE = re.compile(
    rf"^\$?(?P<part>{_NUM_PAT})\s+is\s+what\s+(?:percent|percentage)\s+of\s+\$?(?P<whole>{_NUM_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_PCT_CHANGE_RE = re.compile(
    rf"^(?:what\s+is\s+the\s+)?(?:percent|percentage)\s+(?P<mode>increase|decrease|change)\s+from\s+\$?(?P<frm>{_NUM_PAT})\s+to\s+\$?(?P<to>{_NUM_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_RATIO_SPLIT_1_RE = re.compile(
    rf"^(?:divide|split|share)\s+(?P<cur>\$)?(?P<total>{_NUM_PAT})\s+(?:in(?:to)?\s+(?:the\s+)?)?ratio\s+(?P<ratio>{_NUM_PAT}(?:\s*:\s*{_NUM_PAT})+)\s*[?.]?$",
    re.IGNORECASE,
)

_RATIO_SPLIT_2_RE = re.compile(
    rf"^(?:ratio\s+(?P<ratio>{_NUM_PAT}(?:\s*:\s*{_NUM_PAT})+)\s*,?\s*(?:total|sum|of)\s+(?P<cur>\$)?(?P<total>{_NUM_PAT}))\s*[?.]?$",
    re.IGNORECASE,
)

_PROP_WORD_RE = re.compile(
    rf"^if\s+(?P<a>{_NUM_PAT})\s+[A-Za-z]+(?:\s+[A-Za-z]+)?\s+(?:cost|costs|weigh|weighs|hold|holds|require|requires|take|takes|use|uses)\s+(?P<cur>\$)?(?P<b>{_NUM_PAT}),?\s+"
    rf"how\s+(?:much|many)(?:\s+[A-Za-z]+)?\s+(?:do|does|will|would)\s+(?P<c>{_NUM_PAT})\s+[A-Za-z]+(?:\s+[A-Za-z]+)?\s+(?:cost|weigh|hold|require|take|use)\s*[?.]?$",
    re.IGNORECASE,
)

_PROP_SYM_RE = re.compile(
    rf"^(?:(?:solve\s+)?proportion\s+)?(?P<a>{_NUM_PAT})\s*:\s*(?P<b>{_NUM_PAT})\s*=\s*(?:(?P<x1>[A-Za-z])\s*:\s*(?P<c1>{_NUM_PAT})|(?P<c2>{_NUM_PAT})\s*:\s*(?P<x2>[A-Za-z]))\s*[?.]?$",
    re.IGNORECASE,
)


def _cue_direction(cue_low: str) -> str | None:
    if any(w in cue_low for w in ("increase", "markup", "marked up", "tax", "tip", "add", "plus", "raise", "up", "more", "surcharge")):
        return "increase"
    if any(w in cue_low for w in ("decrease", "off", "discount", "markdown", "marked down", "reduce", "minus", "down", "less", "drop", "reduction")):
        return "decrease"
    return None


def _try_percentage_ratio(norm_q: str) -> tuple[dict[str, Any] | None, str | None, str | None]:
    # 1. X% of Y
    m = _PCT_OF_RE.match(norm_q)
    if m:
        cur = "$" if m.group("cur") else None
        cb = _CertBuilder(norm_q, "percentage_ratio", "percent_of")
        ap = cb.add_number(*m.span("pct"))
        ab = cb.add_number(*m.span("base"))
        if not ap or not ab:
            return None, None, "input_limit"
        rate = ap[1] / Fraction(100)
        s0 = cb.add_step("div", [ap[0], "const:100"], rate)
        assert s0 is not None
        res = ab[1] * rate
        cb.add_step("mul", [ab[0], s0], res)
        ans = _format_currency(res, cur)
        cert = cb.build(
            {"pct_id": ap[0], "base_id": ab[0], "currency": cur},
            _frac_cert_str(res),
            None,
            cur,
            "currency" if cur else "number",
        )
        return cert, ans, None

    # 2. X% off / more than / less than Y
    m = _PCT_OFF_RE.match(norm_q)
    if m:
        cur = "$" if m.group("cur") else None
        cue_txt = m.group("cue").lower()
        cs, ce = m.span("cue")
        if cue_txt == "off":
            direction = "decrease"
            cue_span = [cs, ce]
        elif cue_txt == "discount off":
            direction = "decrease"
            cue_span = [cs, cs + 8]
        elif cue_txt == "less than":
            direction = "decrease"
            cue_span = [cs, cs + 4]
        else:  # more than
            direction = "increase"
            cue_span = [cs, cs + 4]
        cb = _CertBuilder(norm_q, "percentage_ratio", "percent_adjust")
        ap = cb.add_number(*m.span("pct"))
        ab = cb.add_number(*m.span("base"))
        if not ap or not ab:
            return None, None, "input_limit"
        rate = ap[1] / Fraction(100)
        s0 = cb.add_step("div", [ap[0], "const:100"], rate)
        assert s0 is not None
        fac = Fraction(1) + rate if direction == "increase" else Fraction(1) - rate
        s1 = cb.add_step("add" if direction == "increase" else "sub", ["const:1", s0], fac)
        assert s1 is not None
        res = ab[1] * fac
        cb.add_step("mul", [ab[0], s1], res)
        ans = _format_currency(res, cur)
        cert = cb.build(
            {
                "base_id": ab[0],
                "changes": [{"pct_id": ap[0], "direction": direction, "cue_span": cue_span}],
                "currency": cur,
            },
            _frac_cert_str(res),
            None,
            cur,
            "currency" if cur else "number",
        )
        return cert, ans, None

    # 3. Add X% tax to Y
    m = _PCT_ADD_TAX_RE.match(norm_q)
    if m:
        cur = "$" if m.group("cur") else None
        cb = _CertBuilder(norm_q, "percentage_ratio", "percent_adjust")
        ap = cb.add_number(*m.span("pct"))
        ab = cb.add_number(*m.span("base"))
        if not ap or not ab:
            return None, None, "input_limit"
        rate = ap[1] / Fraction(100)
        s0 = cb.add_step("div", [ap[0], "const:100"], rate)
        assert s0 is not None
        fac = Fraction(1) + rate
        s1 = cb.add_step("add", ["const:1", s0], fac)
        assert s1 is not None
        res = ab[1] * fac
        cb.add_step("mul", [ab[0], s1], res)
        ans = _format_currency(res, cur)
        cert = cb.build(
            {
                "base_id": ab[0],
                "changes": [{"pct_id": ap[0], "direction": "increase", "cue_span": list(m.span("cue"))}],
                "currency": cur,
            },
            _frac_cert_str(res),
            None,
            cur,
            "currency" if cur else "number",
        )
        return cert, ans, None

    # 4. Increase/decrease Y by X%
    m = _PCT_BASE_VERB_RE.match(norm_q)
    if m:
        cur = "$" if m.group("cur") else None
        direction = _cue_direction(m.group("cue").lower())
        if not direction:
            return None, None, "ambiguous"
        cb = _CertBuilder(norm_q, "percentage_ratio", "percent_adjust")
        ab = cb.add_number(*m.span("base"))
        ap = cb.add_number(*m.span("pct"))
        if not ab or not ap:
            return None, None, "input_limit"
        rate = ap[1] / Fraction(100)
        s0 = cb.add_step("div", [ap[0], "const:100"], rate)
        assert s0 is not None
        fac = Fraction(1) + rate if direction == "increase" else Fraction(1) - rate
        s1 = cb.add_step("add" if direction == "increase" else "sub", ["const:1", s0], fac)
        assert s1 is not None
        res = ab[1] * fac
        cb.add_step("mul", [ab[0], s1], res)
        ans = _format_currency(res, cur)
        cert = cb.build(
            {
                "base_id": ab[0],
                "changes": [{"pct_id": ap[0], "direction": direction, "cue_span": list(m.span("cue"))}],
                "currency": cur,
            },
            _frac_cert_str(res),
            None,
            cur,
            "currency" if cur else "number",
        )
        return cert, ans, None

    # 5. Single or chained percentage adjustment ("100 increased by 20% then decreased by 20%")
    m = _PCT_CHAIN_RE.match(norm_q)
    if m:
        cur = "$" if m.group("cur") else None
        cb = _CertBuilder(norm_q, "percentage_ratio", "percent_adjust")
        ab = cb.add_number(*m.span("base"))
        if not ab:
            return None, None, "input_limit"
        rest_offset = m.start("rest")
        rest_str = m.group("rest")
        items = list(_PCT_CHAIN_ITEM_RE.finditer(rest_str))
        if not items or len(items) > 8:
            return None, None, "out_of_scope"
        cur_ref = ab[0]
        cur_val = ab[1]
        changes_param: list[dict[str, Any]] = []
        for it in items:
            cue_raw = it.group("cue").lower()
            direction = _cue_direction(cue_raw)
            if not direction:
                return None, None, "ambiguous"
            cs = rest_offset + it.start("cue")
            ce = rest_offset + it.end("cue")
            # Normalize "increase by" -> "increase" and "decrease by" -> "decrease" to match checker cues
            if cue_raw == "increase by":
                ce = cs + 8
            elif cue_raw == "decrease by":
                ce = cs + 8
            ps = rest_offset + it.start("pct")
            pe = rest_offset + it.end("pct")
            ap = cb.add_number(ps, pe)
            if not ap:
                return None, None, "input_limit"
            rate = ap[1] / Fraction(100)
            s_r = cb.add_step("div", [ap[0], "const:100"], rate)
            assert s_r is not None
            fac = Fraction(1) + rate if direction == "increase" else Fraction(1) - rate
            s_f = cb.add_step("add" if direction == "increase" else "sub", ["const:1", s_r], fac)
            assert s_f is not None
            cur_val = cur_val * fac
            s_v = cb.add_step("mul", [cur_ref, s_f], cur_val)
            if s_v is None:
                return None, None, "input_limit"
            cur_ref = s_v
            changes_param.append({"pct_id": ap[0], "direction": direction, "cue_span": [cs, ce]})
        ans = _format_currency(cur_val, cur)
        cert = cb.build(
            {"base_id": ab[0], "changes": changes_param, "currency": cur},
            _frac_cert_str(cur_val),
            None,
            cur,
            "currency" if cur else "number",
        )
        return cert, ans, None

    # 6. Reverse percentage
    m = _PCT_REVERSE_RE.match(norm_q)
    if m:
        if m.group("pct"):
            pct_sp, cue_sp, fin_sp, cur = m.span("pct"), m.span("cue"), m.span("final"), ("$" if m.group("cur") else None)
            cue_raw = m.group("cue").lower()
        else:
            pct_sp, cue_sp, fin_sp, cur = m.span("pct2"), m.span("cue2"), m.span("final2"), ("$" if m.group("cur2") else None)
            cue_raw = m.group("cue2").lower()
        if cue_raw == "reduction":
            return None, None, "out_of_scope"
        direction = _cue_direction(cue_raw)
        if not direction:
            return None, None, "ambiguous"
        cb = _CertBuilder(norm_q, "percentage_ratio", "percent_reverse")
        ap = cb.add_number(*pct_sp)
        af = cb.add_number(*fin_sp)
        if not ap or not af:
            return None, None, "input_limit"
        rate = ap[1] / Fraction(100)
        fac = Fraction(1) + rate if direction == "increase" else Fraction(1) - rate
        if fac <= 0:
            return None, None, "out_of_scope"
        s0 = cb.add_step("div", [ap[0], "const:100"], rate)
        assert s0 is not None
        s1 = cb.add_step("add" if direction == "increase" else "sub", ["const:1", s0], fac)
        assert s1 is not None
        res = af[1] / fac
        cb.add_step("div", [af[0], s1], res)
        ans = _format_currency(res, cur)
        cert = cb.build(
            {
                "final_id": af[0],
                "pct_id": ap[0],
                "direction": direction,
                "cue_span": list(cue_sp),
                "currency": cur,
            },
            _frac_cert_str(res),
            None,
            cur,
            "currency" if cur else "number",
        )
        return cert, ans, None

    # 7. What percent of W is P?
    m = _PCT_WHAT_RE.match(norm_q) or _PCT_WHAT_ALT_RE.match(norm_q)
    if m:
        cb = _CertBuilder(norm_q, "percentage_ratio", "percent_what")
        w_sp, p_sp = m.span("whole"), m.span("part")
        if w_sp[0] < p_sp[0]:
            aw = cb.add_number(*w_sp)
            ap = cb.add_number(*p_sp)
        else:
            ap = cb.add_number(*p_sp)
            aw = cb.add_number(*w_sp)
        if not aw or not ap or aw[1] == 0:
            return None, None, "out_of_scope"
        ratio = ap[1] / aw[1]
        s0 = cb.add_step("div", [ap[0], aw[0]], ratio)
        assert s0 is not None
        res = ratio * Fraction(100)
        cb.add_step("mul", [s0, "const:100"], res)
        ans = f"{_format_num(res)}%"
        cert = cb.build({"part_id": ap[0], "whole_id": aw[0]}, _frac_cert_str(res), "%", None, "percent")
        return cert, ans, None

    # 8. Percentage change / increase / decrease from A to B
    m = _PCT_CHANGE_RE.match(norm_q)
    if m:
        mode = m.group("mode").lower()
        cb = _CertBuilder(norm_q, "percentage_ratio", "percent_change")
        af = cb.add_number(*m.span("frm"))
        at = cb.add_number(*m.span("to"))
        if not af or not at or af[1] <= 0:
            return None, None, "out_of_scope"
        if mode == "decrease":
            if at[1] > af[1]:
                return None, None, "ambiguous"
            diff = af[1] - at[1]
            s0 = cb.add_step("sub", [af[0], at[0]], diff)
        elif mode == "increase":
            if at[1] < af[1]:
                return None, None, "ambiguous"
            diff = at[1] - af[1]
            s0 = cb.add_step("sub", [at[0], af[0]], diff)
        else:
            diff = at[1] - af[1]
            s0 = cb.add_step("sub", [at[0], af[0]], diff)
        assert s0 is not None
        ratio = diff / af[1]
        s1 = cb.add_step("div", [s0, af[0]], ratio)
        assert s1 is not None
        res = ratio * Fraction(100)
        cb.add_step("mul", [s1, "const:100"], res)
        ans = f"{_format_num(res)}%"
        cert = cb.build({"from_id": af[0], "to_id": at[0], "mode": mode}, _frac_cert_str(res), "%", None, "percent")
        return cert, ans, None

    # 9. Ratio split
    m = _RATIO_SPLIT_1_RE.match(norm_q) or _RATIO_SPLIT_2_RE.match(norm_q)
    if m:
        cur = "$" if m.group("cur") else None
        cb = _CertBuilder(norm_q, "percentage_ratio", "ratio_split")
        tot_sp = m.span("total")
        rat_offset = m.start("ratio")
        rat_matches = list(re.finditer(_NUM_PAT, m.group("ratio")))
        if not (2 <= len(rat_matches) <= 8):
            return None, None, "out_of_scope"
        entries: list[tuple[str, int, int]] = [("total", tot_sp[0], tot_sp[1])]
        for idx, rm in enumerate(rat_matches):
            entries.append((f"p{idx}", rat_offset + rm.start(), rat_offset + rm.end()))
        entries.sort(key=lambda t: t[1])
        id_map: dict[str, tuple[str, Fraction]] = {}
        for tag, s, e in entries:
            added = cb.add_number(s, e)
            if not added:
                return None, None, "input_limit"
            id_map[tag] = added
        tid, tot_v = id_map["total"]
        if tot_v <= 0:
            return None, None, "out_of_scope"
        pids: list[str] = []
        pvals: list[Fraction] = []
        for idx in range(len(rat_matches)):
            pid, pv = id_map[f"p{idx}"]
            if pv <= 0:
                return None, None, "out_of_scope"
            pids.append(pid)
            pvals.append(pv)
        denom = sum(pvals, Fraction(0))
        s_den = cb.add_step("add", pids, denom)
        assert s_den is not None
        unit_share = tot_v / denom
        s_unit = cb.add_step("div", [tid, s_den], unit_share)
        assert s_unit is not None
        shares: list[Fraction] = []
        for pid, pv in zip(pids, pvals):
            sh = unit_share * pv
            cb.add_step("mul", [s_unit, pid], sh)
            shares.append(sh)
        ans = ", ".join(_format_currency(sh, cur) for sh in shares)
        val_str = ", ".join(_frac_cert_str(sh) for sh in shares)
        cert = cb.build(
            {"total_id": tid, "part_ids": pids, "currency": cur},
            val_str,
            None,
            cur,
            "ratio_list",
        )
        return cert, ans, None

    # 10. Proportions (word & symbolic)
    m = _PROP_WORD_RE.match(norm_q)
    if m:
        cur = "$" if m.group("cur") else None
        cb = _CertBuilder(norm_q, "percentage_ratio", "proportion")
        aa = cb.add_number(*m.span("a"))
        ab = cb.add_number(*m.span("b"))
        ac = cb.add_number(*m.span("c"))
        if not aa or not ab or not ac or aa[1] <= 0:
            return None, None, "out_of_scope"
        prod = ab[1] * ac[1]
        s0 = cb.add_step("mul", [ab[0], ac[0]], prod)
        assert s0 is not None
        res = prod / aa[1]
        cb.add_step("div", [s0, aa[0]], res)
        ans = _format_currency(res, cur)
        cert = cb.build(
            {"a_id": aa[0], "b_id": ab[0], "c_id": ac[0], "form": "direct", "currency": cur},
            _frac_cert_str(res),
            None,
            cur,
            "currency" if cur else "number",
        )
        return cert, ans, None

    m = _PROP_SYM_RE.match(norm_q)
    if m:
        cb = _CertBuilder(norm_q, "percentage_ratio", "proportion")
        aa = cb.add_number(*m.span("a"))
        ab = cb.add_number(*m.span("b"))
        if m.group("c1"):
            ac = cb.add_number(*m.span("c1"))
            if not aa or not ab or not ac or ab[1] == 0:
                return None, None, "out_of_scope"
            prod = aa[1] * ac[1]
            s0 = cb.add_step("mul", [aa[0], ac[0]], prod)
            assert s0 is not None
            res = prod / ab[1]
            cb.add_step("div", [s0, ab[0]], res)
            form = "ratio_eq_right_num"
        else:
            ac = cb.add_number(*m.span("c2"))
            if not aa or not ab or not ac or aa[1] == 0:
                return None, None, "out_of_scope"
            prod = ab[1] * ac[1]
            s0 = cb.add_step("mul", [ab[0], ac[0]], prod)
            assert s0 is not None
            res = prod / aa[1]
            cb.add_step("div", [s0, aa[0]], res)
            form = "ratio_eq_right_den"
        ans = _format_num(res)
        cert = cb.build(
            {"a_id": aa[0], "b_id": ab[0], "c_id": ac[0], "form": form, "currency": None},
            _frac_cert_str(res),
            None,
            None,
            "number",
        )
        return cert, ans, None

    return None, None, None


# ---------------------------------------------------------------------------
# Domain 6: Linear Equations (1-var & 2-var, symbolic & word problems)
# ---------------------------------------------------------------------------

_LIN_TOK_RE = re.compile(
    r"\s*(?:(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)|([A-Za-z])|([+\-*/()]))"
)


class _LinExpr:
    def __init__(self, const: Fraction = Fraction(0), coeffs: dict[str, Fraction] | None = None) -> None:
        self.const = const
        self.coeffs: dict[str, Fraction] = {k: v for k, v in (coeffs or {}).items() if v != 0}

    def is_const(self) -> bool:
        return not self.coeffs

    def add(self, other: _LinExpr) -> _LinExpr | None:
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
        return _LinExpr(c, out)

    def neg(self) -> _LinExpr:
        return _LinExpr(-self.const, {k: -v for k, v in self.coeffs.items()})

    def scale(self, f: Fraction) -> _LinExpr | None:
        c = self.const * f
        if not _frac_digits_ok(c):
            return None
        out: dict[str, Fraction] = {}
        for k, v in self.coeffs.items():
            nv = v * f
            if not _frac_digits_ok(nv):
                return None
            if nv != 0:
                out[k] = nv
        return _LinExpr(c, out)


class _LinSideParser:
    def __init__(self, toks: list[tuple[str, str]]) -> None:
        self.toks = toks
        self.pos = 0

    def _peek(self) -> tuple[str, str] | None:
        return self.toks[self.pos] if self.pos < len(self.toks) else None

    def _next(self) -> tuple[str, str]:
        t = self.toks[self.pos]
        self.pos += 1
        return t

    def parse(self) -> _LinExpr | None:
        r = self._add(0)
        return r if (r is not None and self.pos == len(self.toks)) else None

    def _add(self, d: int) -> _LinExpr | None:
        if d > MAX_AST_DEPTH:
            return None
        left = self._mul(d + 1)
        if left is None:
            return None
        while True:
            t = self._peek()
            if t and t[0] == "OP" and t[1] in ("+", "-"):
                op = self._next()[1]
                right = self._mul(d + 1)
                if right is None:
                    return None
                left = left.add(right if op == "+" else right.neg())
                if left is None:
                    return None
            else:
                break
        return left

    def _mul(self, d: int) -> _LinExpr | None:
        if d > MAX_AST_DEPTH:
            return None
        left = self._unary(d + 1)
        if left is None:
            return None
        while True:
            t = self._peek()
            if t is None:
                break
            if t[0] == "OP" and t[1] in ("*", "/"):
                op = self._next()[1]
                right = self._unary(d + 1)
                if right is None:
                    return None
                if op == "*":
                    if left.is_const():
                        left = right.scale(left.const)
                    elif right.is_const():
                        left = left.scale(right.const)
                    else:
                        return None
                else:
                    if not right.is_const() or right.const == 0:
                        return None
                    left = left.scale(Fraction(1, 1) / right.const)
                if left is None:
                    return None
            elif t[0] in ("VAR", "("):
                right = self._primary(d + 1)
                if right is None:
                    return None
                if left.is_const():
                    left = right.scale(left.const)
                elif right.is_const():
                    left = left.scale(right.const)
                else:
                    return None
                if left is None:
                    return None
            else:
                break
        return left

    def _unary(self, d: int) -> _LinExpr | None:
        if d > MAX_AST_DEPTH:
            return None
        t = self._peek()
        if t and t[0] == "OP" and t[1] in ("+", "-"):
            op = self._next()[1]
            v = self._unary(d + 1)
            if v is None:
                return None
            return v.neg() if op == "-" else v
        return self._primary(d + 1)

    def _primary(self, d: int) -> _LinExpr | None:
        if d > MAX_AST_DEPTH:
            return None
        t = self._peek()
        if t is None:
            return None
        if t[0] == "NUM":
            self._next()
            f = _to_frac(t[1])
            return _LinExpr(const=f) if f is not None else None
        if t[0] == "VAR":
            self._next()
            return _LinExpr(const=Fraction(0), coeffs={t[1]: Fraction(1)})
        if t[0] == "(":
            self._next()
            r = self._add(d + 1)
            if r is None:
                return None
            end = self._peek()
            if end is None or end[0] != ")":
                return None
            self._next()
            return r
        return None


def _tokenize_lin(s: str) -> list[tuple[str, str]] | None:
    toks: list[tuple[str, str]] = []
    pos = 0
    n = len(s)
    while pos < n:
        if s[pos] == " ":
            pos += 1
            continue
        m = _LIN_TOK_RE.match(s, pos)
        if not m or m.end() == pos:
            return None
        pos = m.end()
        if m.group(1) is not None:
            toks.append(("NUM", m.group(1)))
        elif m.group(2) is not None:
            if pos < n and s[pos].isalpha():
                return None
            toks.append(("VAR", m.group(2).lower()))
        else:
            ch = m.group(3)
            toks.append((ch, ch) if ch in ("(", ")") else ("OP", ch))
        if len(toks) > MAX_TOKENS:
            return None
    return toks if toks else None


def _parse_lin_eq(eq_s: str) -> tuple[dict[str, Fraction], Fraction] | None:
    if eq_s.count("=") != 1:
        return None
    lhs_s, rhs_s = eq_s.split("=", 1)
    lt = _tokenize_lin(lhs_s)
    rt = _tokenize_lin(rhs_s)
    if not lt or not rt:
        return None
    le = _LinSideParser(lt).parse()
    re_ = _LinSideParser(rt).parse()
    if le is None or re_ is None:
        return None
    diff = le.add(re_.neg())
    if diff is None or not diff.coeffs:
        return None
    return diff.coeffs, -diff.const


_LIN_FRAME_PREFIX_RE = re.compile(
    r"^(?:(?:solve(?:\s+for\s+[A-Za-z](?:\s*(?:and|,)\s*[A-Za-z])?)?|find\s+[A-Za-z](?:\s*(?:and|,)\s*[A-Za-z])?)\s*[:,-]?\s+)?",
    re.IGNORECASE,
)

_EQ_BODY_PAT = r"[0-9A-Za-z+\-*/().\s]+=[0-9A-Za-z+\-*/().\s]+"
_LIN_2VAR_SYM_RE = re.compile(
    rf"^(?:(?:solve(?:\s+(?:the\s+)?system(?:\s+of\s+equations)?)?(?:\s+for\s+[A-Za-z]\s*(?:and|,)\s*[A-Za-z])?|find\s+[A-Za-z]\s*(?:and|,)\s*[A-Za-z])\s*[:,-]?\s+)?"
    rf"(?P<eq1>{_EQ_BODY_PAT}?)\s*(?:(?:\band\b)|;|,)\s*(?P<eq2>{_EQ_BODY_PAT}?)\s*[?.]?$",
    re.IGNORECASE,
)

_LIN_1VAR_SYM_RE = re.compile(
    rf"^(?:(?:solve(?:\s+for\s+[A-Za-z])?|find\s+[A-Za-z](?:\s+if|\s+in|\s+when)?)\s*[:,-]?\s+)?"
    rf"(?P<eq>{_EQ_BODY_PAT})\s*[?.]?$",
    re.IGNORECASE,
)

_NUM_OR_WORD_PAT = rf"(?:{_NUM_PAT}|one|two|three|four|five|six|seven|eight|nine|ten|twice|double|triple|half)"

_LIN_WORD_1VAR_A_RE = re.compile(
    rf"^(?P<m>{_NUM_OR_WORD_PAT})\s+(?:times\s+)?a\s+number\s+(?P<op>plus|increased\s+by|minus|decreased\s+by)\s+(?P<b>{_NUM_PAT})\s+(?:equals|is\s+equal\s+to|is)\s+(?P<c>{_SIGNED_NUM_PAT})(?:[.,]\s*(?:what\s+is\s+the\s+number|find\s+the\s+number))?\s*[?.]?$",
    re.IGNORECASE,
)

_LIN_WORD_1VAR_B_RE = re.compile(
    rf"^(?:a\s+number|(?P<a1>{_NUM_OR_WORD_PAT})\s+(?:times\s+)?a\s+number)\s+(?P<op1>plus|increased\s+by|minus|decreased\s+by)\s+(?P<b1>{_NUM_PAT})\s+"
    rf"(?:equals|is\s+equal\s+to|is)\s+(?P<a2>{_NUM_OR_WORD_PAT})\s+(?:times\s+)?(?:the\s+number|that\s+number|it)\s+(?P<op2>plus|increased\s+by|minus|decreased\s+by)\s+(?P<b2>{_NUM_PAT})"
    rf"(?:[.,]\s*(?:what\s+is\s+the\s+number|find\s+the\s+number))?\s*[?.]?$",
    re.IGNORECASE,
)

_LIN_WORD_SUM_DIFF_RE = re.compile(
    rf"^(?:the\s+)?sum\s+of\s+two\s+numbers\s+is\s+(?P<s>{_SIGNED_NUM_PAT})\s+and\s+their\s+difference\s+is\s+(?P<d>{_SIGNED_NUM_PAT})"
    rf"(?:[.,]\s*(?:what\s+are\s+the\s+two\s+numbers|find\s+the\s+(?:two\s+)?numbers))?\s*[?.]?$",
    re.IGNORECASE,
)

_LIN_WORD_SUM_MORE_RE = re.compile(
    rf"^two\s+numbers\s+(?:add\s+up\s+to|sum\s+to)\s+(?P<s>{_SIGNED_NUM_PAT})\s+and\s+one\s+is\s+(?P<d>{_NUM_PAT})\s+more\s+than\s+the\s+other"
    rf"(?:[.,]\s*(?:what\s+are\s+the\s+two\s+numbers|find\s+the\s+(?:two\s+)?numbers))?\s*[?.]?$",
    re.IGNORECASE,
)

_LIN_WORD_TICKET_RE = re.compile(
    rf"^(?P<l1>[A-Za-z]+)\s+(?:tickets?|items?|passes?|seats?)\s+cost\s+\$(?P<p1>{_NUM_PAT})\s+and\s+"
    rf"(?P<l2>[A-Za-z]+)\s+(?:tickets?|items?|passes?|seats?)\s+cost\s+\$(?P<p2>{_NUM_PAT})\.\s*"
    rf"(?:if\s+)?(?P<cnt>{_NUM_PAT})\s+(?:tickets?|items?|passes?|seats?)\s+(?:were\s+)?sold\s+for\s+\$(?P<cost>{_NUM_PAT})(?:\s+total)?,?\s*"
    rf"(?:how\s+many\s+[A-Za-z]+\s+and\s+[A-Za-z]+\s+(?:tickets?|items?|passes?|seats?)\s+were\s+sold|find\s+the\s+number\s+of\s+each)\s*[?.]?$",
    re.IGNORECASE,
)


def _add_numbers_in_span(cb: _CertBuilder, norm_q: str, start: int, end: int) -> bool:
    for nm in re.finditer(r"(?<![0-9A-Za-z_.])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?![0-9.])", norm_q[start:end]):
        if cb.add_number(start + nm.start(), start + nm.end()) is None:
            return False
    return True


def _try_linear_equation(norm_q: str) -> tuple[dict[str, Any] | None, str | None, str | None]:
    # 1. Symbolic 2-variable system
    if norm_q.count("=") == 2:
        m = _LIN_2VAR_SYM_RE.match(norm_q)
        if m:
            eq1_s = m.group("eq1").strip()
            eq2_s = m.group("eq2").strip()
            s1 = norm_q.find(eq1_s, m.start("eq1"))
            e1 = s1 + len(eq1_s)
            s2 = norm_q.find(eq2_s, max(e1, m.start("eq2")))
            e2 = s2 + len(eq2_s)
            p1 = _parse_lin_eq(eq1_s)
            p2 = _parse_lin_eq(eq2_s)
            if p1 is None or p2 is None:
                return None, None, "out_of_scope"
            c1_map, rhs1 = p1
            c2_map, rhs2 = p2
            all_vars = sorted(set(c1_map.keys()) | set(c2_map.keys()))
            if len(all_vars) != 2:
                return None, None, "out_of_scope"
            v1, v2 = all_vars
            a1, b1 = c1_map.get(v1, Fraction(0)), c1_map.get(v2, Fraction(0))
            a2, b2 = c2_map.get(v1, Fraction(0)), c2_map.get(v2, Fraction(0))
            det = a1 * b2 - a2 * b1
            if det == 0:
                return None, None, "out_of_scope"
            x_sol = (rhs1 * b2 - rhs2 * b1) / det
            y_sol = (a1 * rhs2 - a2 * rhs1) / det
            cb = _CertBuilder(norm_q, "linear_equation", "linear_2var_symbolic")
            if not _add_numbers_in_span(cb, norm_q, s1, e1) or not _add_numbers_in_span(cb, norm_q, s2, e2):
                return None, None, "input_limit"
            # Ensure at least one grounded input (even if equations are x + y = 20, numbers exist; if none, abstain)
            if not cb.inputs:
                return None, None, "out_of_scope"
            t1 = cb.add_step("mul", ["const:a1", "const:b2"], a1 * b2)
            t2 = cb.add_step("mul", ["const:a2", "const:b1"], a2 * b1)
            assert t1 and t2
            s_det = cb.add_step("sub", [t1, t2], det)
            nx1 = cb.add_step("mul", ["const:c1", "const:b2"], rhs1 * b2)
            nx2 = cb.add_step("mul", ["const:c2", "const:b1"], rhs2 * b1)
            assert s_det and nx1 and nx2
            s_nx = cb.add_step("sub", [nx1, nx2], rhs1 * b2 - rhs2 * b1)
            ny1 = cb.add_step("mul", ["const:a1", "const:c2"], a1 * rhs2)
            ny2 = cb.add_step("mul", ["const:a2", "const:c1"], a2 * rhs1)
            assert s_nx and ny1 and ny2
            s_ny = cb.add_step("sub", [ny1, ny2], a1 * rhs2 - a2 * rhs1)
            assert s_ny
            cb.add_step("div", [s_nx, s_det], x_sol)
            cb.add_step("div", [s_ny, s_det], y_sol)
            ans = f"{v1} = {_format_num(x_sol)}, {v2} = {_format_num(y_sol)}"
            val_str = f"{_frac_cert_str(x_sol)}, {_frac_cert_str(y_sol)}"
            cert = cb.build(
                {
                    "vars": [v1, v2],
                    "eq_spans": [[s1, e1], [s2, e2]],
                    "matrix": [
                        [_frac_cert_str(a1), _frac_cert_str(b1), _frac_cert_str(rhs1)],
                        [_frac_cert_str(a2), _frac_cert_str(b2), _frac_cert_str(rhs2)],
                    ],
                },
                val_str,
                None,
                None,
                "linear_2var",
            )
            return cert, ans, None

    # 2. Symbolic 1-variable equation
    if norm_q.count("=") == 1:
        m = _LIN_1VAR_SYM_RE.match(norm_q)
        if m:
            eq_s = m.group("eq").strip()
            s = norm_q.find(eq_s, m.start("eq"))
            e = s + len(eq_s)
            # Reject trivial assignments like "x = 5" or "a = 10" (code/notes, not equations to solve)
            if re.match(r"^[A-Za-z]\s*=\s*-?\d+(?:\.\d+)?$", eq_s) or re.match(r"^-?\d+(?:\.\d+)?\s*=\s*[A-Za-z]$", eq_s):
                return None, None, None
            # Reject pure numeric equalities like "2 + 2 = 4"
            if not re.search(r"[A-Za-z]", eq_s):
                return None, None, None
            # Reject if question contains exponent ^ on a variable (non-linear)
            if "^" in eq_s or "**" in eq_s:
                return None, None, "out_of_scope"
            parsed = _parse_lin_eq(eq_s)
            if parsed is None:
                return None, None, "out_of_scope"
            coeffs, rhs = parsed
            if len(coeffs) != 1:
                return None, None, "out_of_scope"
            var, a = next(iter(coeffs.items()))
            if a == 0:
                return None, None, "out_of_scope"
            sol = rhs / a
            cb = _CertBuilder(norm_q, "linear_equation", "linear_1var_symbolic")
            if not _add_numbers_in_span(cb, norm_q, s, e):
                return None, None, "input_limit"
            if not cb.inputs:
                return None, None, "out_of_scope"
            cb.add_step("div", ["const:rhs", "const:a"], sol)
            ans = f"{var} = {_format_num(sol)}"
            cert = cb.build(
                {"var": var, "eq_span": [s, e], "a": _frac_cert_str(a), "rhs": _frac_cert_str(rhs)},
                _frac_cert_str(sol),
                None,
                None,
                "linear_1var",
            )
            return cert, ans, None

    # 3. Word 1-var linear: "Three times a number plus 7 equals 28. What is the number?"
    m = _LIN_WORD_1VAR_A_RE.match(norm_q)
    if m:
        op_low = m.group("op").lower()
        sign = 1 if op_low in ("plus", "increased by") else -1
        cb = _CertBuilder(norm_q, "linear_equation", "linear_1var_word")
        am = cb.add_number(*m.span("m"))
        ab = cb.add_number(*m.span("b"))
        ac = cb.add_number(*m.span("c"))
        if not am or not ab or not ac or am[1] == 0:
            return None, None, "out_of_scope"
        rhs = ac[1] - ab[1] if sign == 1 else ac[1] + ab[1]
        s0 = cb.add_step("sub" if sign == 1 else "add", [ac[0], ab[0]], rhs)
        assert s0 is not None
        sol = rhs / am[1]
        cb.add_step("div", [s0, am[0]], sol)
        ans = _format_num(sol)
        cert = cb.build(
            {"template": "mult_add_eq", "arg_ids": [am[0], ab[0], ac[0]], "sign": sign},
            _frac_cert_str(sol),
            None,
            None,
            "number",
        )
        return cert, ans, None

    # 4. Word 1-var both sides: "Three times a number minus 12 equals twice the number plus 5."
    m = _LIN_WORD_1VAR_B_RE.match(norm_q)
    if m and m.group("a1"):
        s1 = 1 if m.group("op1").lower() in ("plus", "increased by") else -1
        s2 = 1 if m.group("op2").lower() in ("plus", "increased by") else -1
        cb = _CertBuilder(norm_q, "linear_equation", "linear_1var_word")
        aa1 = cb.add_number(*m.span("a1"))
        ab1 = cb.add_number(*m.span("b1"))
        aa2 = cb.add_number(*m.span("a2"))
        ab2 = cb.add_number(*m.span("b2"))
        if not aa1 or not ab1 or not aa2 or not ab2:
            return None, None, "out_of_scope"
        net_a = aa1[1] - aa2[1]
        if net_a == 0:
            return None, None, "out_of_scope"
        sa = cb.add_step("sub", [aa1[0], aa2[0]], net_a)
        assert sa is not None
        rhs_t1 = ab2[1] if s2 == 1 else -ab2[1]
        r1_ref = ab2[0] if s2 == 1 else cb.add_step("neg", [ab2[0]], -ab2[1])
        rhs_t2 = -ab1[1] if s1 == 1 else ab1[1]
        r2_ref = cb.add_step("neg", [ab1[0]], -ab1[1]) if s1 == 1 else ab1[0]
        assert r1_ref and r2_ref
        net_rhs = rhs_t1 + rhs_t2
        sr = cb.add_step("add", [r1_ref, r2_ref], net_rhs)
        assert sr is not None
        sol = net_rhs / net_a
        cb.add_step("div", [sr, sa], sol)
        ans = _format_num(sol)
        cert = cb.build(
            {"template": "both_sides_1var", "arg_ids": [aa1[0], ab1[0], aa2[0], ab2[0]], "sign": [s1, s2]},
            _frac_cert_str(sol),
            None,
            None,
            "number",
        )
        return cert, ans, None

    # 5. Word 2-var: sum & difference OR sum & more than
    m_sd = _LIN_WORD_SUM_DIFF_RE.match(norm_q)
    m_sm = None if m_sd else _LIN_WORD_SUM_MORE_RE.match(norm_q)
    if m_sd or m_sm:
        mw = m_sd or m_sm
        assert mw is not None
        tpl = "sum_diff" if m_sd else "sum_more"
        cb = _CertBuilder(norm_q, "linear_equation", "linear_2var_word")
        as_ = cb.add_number(*mw.span("s"))
        ad_ = cb.add_number(*mw.span("d"))
        if not as_ or not ad_:
            return None, None, "input_limit"
        s_add = cb.add_step("add", [as_[0], ad_[0]], as_[1] + ad_[1])
        s_sub = cb.add_step("sub", [as_[0], ad_[0]], as_[1] - ad_[1])
        assert s_add and s_sub
        x_sol = (as_[1] + ad_[1]) / Fraction(2)
        y_sol = (as_[1] - ad_[1]) / Fraction(2)
        cb.add_step("div", [s_add, "const:2"], x_sol)
        cb.add_step("div", [s_sub, "const:2"], y_sol)
        ans = f"x = {_format_num(x_sol)}, y = {_format_num(y_sol)}"
        val_str = f"{_frac_cert_str(x_sol)}, {_frac_cert_str(y_sol)}"
        cert = cb.build(
            {"template": tpl, "arg_ids": [as_[0], ad_[0]], "labels": ["x", "y"]},
            val_str,
            None,
            None,
            "linear_2var",
        )
        return cert, ans, None

    # 6. Word 2-var: ticket/item mix
    m = _LIN_WORD_TICKET_RE.match(norm_q)
    if m:
        l1 = m.group("l1").lower()
        l2 = m.group("l2").lower()
        if l1 == l2:
            return None, None, "ambiguous"
        cb = _CertBuilder(norm_q, "linear_equation", "linear_2var_word")
        ap1 = cb.add_number(*m.span("p1"))
        ap2 = cb.add_number(*m.span("p2"))
        acnt = cb.add_number(*m.span("cnt"))
        acost = cb.add_number(*m.span("cost"))
        if not ap1 or not ap2 or not acnt or not acost:
            return None, None, "input_limit"
        det = ap1[1] - ap2[1]
        if det == 0:
            return None, None, "out_of_scope"
        s_det = cb.add_step("sub", [ap1[0], ap2[0]], det)
        p2_cnt = ap2[1] * acnt[1]
        s_p2c = cb.add_step("mul", [ap2[0], acnt[0]], p2_cnt)
        assert s_det and s_p2c
        num_x = acost[1] - p2_cnt
        s_nx = cb.add_step("sub", [acost[0], s_p2c], num_x)
        assert s_nx
        x_sol = num_x / det
        y_sol = acnt[1] - x_sol
        if x_sol < 0 or y_sol < 0 or x_sol.denominator != 1 or y_sol.denominator != 1:
            return None, None, "out_of_scope"
        s_x = cb.add_step("div", [s_nx, s_det], x_sol)
        assert s_x
        cb.add_step("sub", [acnt[0], s_x], y_sol)
        ans = f"{l1} = {_format_num(x_sol)}, {l2} = {_format_num(y_sol)}"
        val_str = f"{_frac_cert_str(x_sol)}, {_frac_cert_str(y_sol)}"
        cert = cb.build(
            {"template": "ticket_mix", "arg_ids": [ap1[0], ap2[0], acnt[0], acost[0]], "labels": [l1, l2]},
            val_str,
            None,
            None,
            "linear_2var",
        )
        return cert, ans, None

    return None, None, None


# ---------------------------------------------------------------------------
# Domain 1: Arithmetic (word problems + exact expressions)
# ---------------------------------------------------------------------------

_WORD_TOTAL_RE = re.compile(
    rf"^(?:(?:if\s+(?:i|you|we)\s+buy|buying|total\s+cost\s+of|what\s+is\s+the\s+total\s+cost\s+of)\s+)?"
    rf"(?P<body1>(?:{_NUM_PAT}\s+[A-Za-z]+(?:\s+[A-Za-z]+)?\s+at\s+\$?{_NUM_PAT}(?:\s+each)?)(?:\s*(?:,|and)\s*{_NUM_PAT}\s+[A-Za-z]+(?:\s+[A-Za-z]+)?\s+at\s+\$?{_NUM_PAT}(?:\s+each)?)*)"
    rf"(?:,?\s*what\s+is\s+the\s+total(?:\s+cost|\s+price)?)?\s*[?.]?$",
    re.IGNORECASE,
)

_WORD_TOTAL_PAIR_RE = re.compile(
    rf"(?P<q>{_NUM_PAT})\s+[A-Za-z]+(?:\s+[A-Za-z]+)?\s+at\s+(?P<cur>\$)?(?P<p>{_NUM_PAT})(?:\s+each)?",
    re.IGNORECASE,
)

_WORD_SPLIT_RE = re.compile(
    rf"^(?:(?:if\s+you\s+)?(?:split|divide|share)\s+(?P<cur>\$)?(?P<tot>{_NUM_PAT})\s+(?:equally\s+)?(?:among|between|by|into)\s+(?P<div>{_NUM_PAT})(?:\s+(?:people|friends|parts|shares|groups|equal\s+parts))?(?:,?\s*how\s+much\s+does\s+each(?:\s+person)?\s+get)?)\s*[?.]?$",
    re.IGNORECASE,
)

_WORD_CHAIN_RE = re.compile(
    rf"^(?:start\s+with|take)\s+(?P<start>{_SIGNED_NUM_PAT})\s*,?\s*"
    rf"(?P<ops>(?:(?:,\s*)?(?:and\s+)?(?:then\s+)?(?:add|plus|subtract|minus|take\s+away|multiply\s+by|multiplied\s+by|times|divide\s+by|divided\s+by)\s+{_NUM_PAT})+)"
    rf"(?:[.,]?\s*(?:what\s+(?:do\s+you\s+get|is\s+the\s+result)))?\s*[?.]?$",
    re.IGNORECASE,
)

_WORD_CHAIN_STEP_RE = re.compile(
    rf"(?P<cue>add|plus|subtract|minus|take\s+away|multiply\s+by|multiplied\s+by|times|divide\s+by|divided\s+by)\s+(?P<arg>{_NUM_PAT})",
    re.IGNORECASE,
)

_WORD_AGG_RE = re.compile(
    rf"^(?:(?:what\s+is|find|calculate|compute)\s+(?:the\s+)?)?(?P<agg>sum|total|product|difference|average|mean)\s+(?:of|between)\s+"
    rf"(?P<list>\$?{_SIGNED_NUM_PAT}(?:\s*,\s*\$?{_SIGNED_NUM_PAT})*(?:\s*,?\s+and\s+\$?{_SIGNED_NUM_PAT}))\s*[?.]?$",
    re.IGNORECASE,
)

_ARITH_FRAME_RE = re.compile(
    r"^(?:(?:what\s+is|calculate|compute|evaluate|simplify|find)\s+)?(?P<expr>[0-9+\-*/^().,\s]+?)\s*[?.]?$",
    re.IGNORECASE,
)

_ARITH_TOK_RE = re.compile(
    r"\s*(?:(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)|(\*\*)|([+\-*/^()]))"
)


class _ArithTraceEval:
    """Recursive-descent exact Fraction evaluator that emits certificate steps."""

    def __init__(self, cb: _CertBuilder, tokens: list[tuple[str, str, int, int]]) -> None:
        self.cb = cb
        self.tokens = tokens
        self.pos = 0
        self.err: str | None = None

    def _peek(self) -> tuple[str, str, int, int] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _next(self) -> tuple[str, str, int, int]:
        t = self.tokens[self.pos]
        self.pos += 1
        return t

    def run(self) -> tuple[str, Fraction] | None:
        res = self._add(0)
        if res is None or self.pos != len(self.tokens):
            return None
        return res

    def _add(self, d: int) -> tuple[str, Fraction] | None:
        if d > MAX_AST_DEPTH:
            self.err = "input_limit"
            return None
        left = self._mul(d + 1)
        if left is None:
            return None
        while True:
            t = self._peek()
            if t and t[0] == "OP" and t[1] in ("+", "-"):
                op = self._next()[1]
                right = self._mul(d + 1)
                if right is None:
                    return None
                val = left[1] + right[1] if op == "+" else left[1] - right[1]
                sid = self.cb.add_step("add" if op == "+" else "sub", [left[0], right[0]], val)
                if sid is None:
                    self.err = "input_limit"
                    return None
                left = (sid, val)
            else:
                break
        return left

    def _mul(self, d: int) -> tuple[str, Fraction] | None:
        if d > MAX_AST_DEPTH:
            self.err = "input_limit"
            return None
        left = self._unary(d + 1)
        if left is None:
            return None
        while True:
            t = self._peek()
            if t and t[0] == "OP" and t[1] in ("*", "/"):
                op = self._next()[1]
                right = self._unary(d + 1)
                if right is None:
                    return None
                if op == "/":
                    if right[1] == 0:
                        self.err = "out_of_scope"
                        return None
                    val = left[1] / right[1]
                    sid = self.cb.add_step("div", [left[0], right[0]], val)
                else:
                    val = left[1] * right[1]
                    sid = self.cb.add_step("mul", [left[0], right[0]], val)
                if sid is None:
                    self.err = "input_limit"
                    return None
                left = (sid, val)
            else:
                break
        return left

    def _unary(self, d: int) -> tuple[str, Fraction] | None:
        if d > MAX_AST_DEPTH:
            self.err = "input_limit"
            return None
        t = self._peek()
        if t and t[0] == "OP" and t[1] in ("+", "-"):
            op = self._next()[1]
            inner = self._unary(d + 1)
            if inner is None:
                return None
            if op == "-":
                val = -inner[1]
                sid = self.cb.add_step("neg", [inner[0]], val)
                if sid is None:
                    self.err = "input_limit"
                    return None
                return sid, val
            return inner
        return self._pow(d + 1)

    def _pow(self, d: int) -> tuple[str, Fraction] | None:
        if d > MAX_AST_DEPTH:
            self.err = "input_limit"
            return None
        base = self._primary(d + 1)
        if base is None:
            return None
        t = self._peek()
        if t and t[0] == "OP" and t[1] == "**":
            self._next()
            exp = self._unary(d + 1)
            if exp is None:
                return None
            val, err = _safe_pow(base[1], exp[1])
            if val is None:
                self.err = err or "input_limit"
                return None
            sid = self.cb.add_step("pow", [base[0], exp[0]], val)
            if sid is None:
                self.err = "input_limit"
                return None
            return sid, val
        return base

    def _primary(self, d: int) -> tuple[str, Fraction] | None:
        if d > MAX_AST_DEPTH:
            self.err = "input_limit"
            return None
        t = self._peek()
        if t is None:
            return None
        if t[0] == "NUM":
            self._next()
            added = self.cb.add_number(t[2], t[3])
            if added is None:
                self.err = "input_limit"
                return None
            return added
        if t[0] == "(":
            self._next()
            inner = self._add(d + 1)
            if inner is None:
                return None
            end = self._peek()
            if end is None or end[0] != ")":
                return None
            self._next()
            return inner
        return None


def _try_arithmetic(norm_q: str) -> tuple[dict[str, Any] | None, str | None, str | None]:
    # 1. Word total (buy N items at $P each and ...)
    m = _WORD_TOTAL_RE.match(norm_q)
    if m:
        body_offset = m.start("body1")
        body = m.group("body1")
        matches = list(_WORD_TOTAL_PAIR_RE.finditer(body))
        if matches and len(matches) <= 16:
            # Require explicit question framing or >=2 pairs or "each"/"buy"
            q_low = norm_q.lower()
            if len(matches) >= 2 or any(w in q_low for w in ("each", "buy", "total cost", "what is")):
                has_cur = any(pm.group("cur") for pm in matches)
                cur = "$" if has_cur else None
                cb = _CertBuilder(norm_q, "arithmetic", "word_total")
                pairs_param: list[list[str]] = []
                prod_sids: list[str] = []
                total = Fraction(0)
                for pm in matches:
                    aq = cb.add_number(body_offset + pm.start("q"), body_offset + pm.end("q"))
                    ap = cb.add_number(body_offset + pm.start("p"), body_offset + pm.end("p"))
                    if not aq or not ap:
                        return None, None, "input_limit"
                    sub_tot = aq[1] * ap[1]
                    s_p = cb.add_step("mul", [aq[0], ap[0]], sub_tot)
                    if s_p is None:
                        return None, None, "input_limit"
                    pairs_param.append([aq[0], ap[0]])
                    prod_sids.append(s_p)
                    total += sub_tot
                if len(prod_sids) > 1:
                    if cb.add_step("add", prod_sids, total) is None:
                        return None, None, "input_limit"
                ans = _format_currency(total, cur)
                cert = cb.build(
                    {"pairs": pairs_param, "currency": cur},
                    _frac_cert_str(total),
                    None,
                    cur,
                    "currency" if cur else "number",
                )
                return cert, ans, None

    # 2. Word split
    m = _WORD_SPLIT_RE.match(norm_q)
    if m:
        cur = "$" if m.group("cur") else None
        cb = _CertBuilder(norm_q, "arithmetic", "word_split")
        at = cb.add_number(*m.span("tot"))
        ad = cb.add_number(*m.span("div"))
        if not at or not ad or ad[1] <= 0:
            return None, None, "out_of_scope"
        res = at[1] / ad[1]
        cb.add_step("div", [at[0], ad[0]], res)
        ans = _format_currency(res, cur)
        cert = cb.build(
            {"total_id": at[0], "divisor_id": ad[0], "currency": cur},
            _frac_cert_str(res),
            None,
            cur,
            "currency" if cur else "number",
        )
        return cert, ans, None

    # 3. Word chain ("Start with 50, multiply by 3, subtract 18, and divide by 6")
    m = _WORD_CHAIN_RE.match(norm_q)
    if m:
        cb = _CertBuilder(norm_q, "arithmetic", "word_chain")
        as_ = cb.add_number(*m.span("start"))
        if not as_:
            return None, None, "input_limit"
        ops_offset = m.start("ops")
        op_matches = list(_WORD_CHAIN_STEP_RE.finditer(m.group("ops")))
        if not op_matches or len(op_matches) > 16:
            return None, None, "out_of_scope"
        cur_ref, cur_val = as_
        ops_param: list[dict[str, Any]] = []
        for om in op_matches:
            cue = om.group("cue").lower()
            if cue in ("add", "plus"):
                op = "add"
            elif cue in ("subtract", "minus", "take away"):
                op = "sub"
            elif cue in ("multiply by", "multiplied by", "times"):
                op = "mul"
            else:
                op = "div"
            aa = cb.add_number(ops_offset + om.start("arg"), ops_offset + om.end("arg"))
            if not aa:
                return None, None, "input_limit"
            if op == "div" and aa[1] == 0:
                return None, None, "out_of_scope"
            if op == "add":
                cur_val = cur_val + aa[1]
            elif op == "sub":
                cur_val = cur_val - aa[1]
            elif op == "mul":
                cur_val = cur_val * aa[1]
            else:
                cur_val = cur_val / aa[1]
            sid = cb.add_step(op, [cur_ref, aa[0]], cur_val)
            if sid is None:
                return None, None, "input_limit"
            cur_ref = sid
            ops_param.append(
                {
                    "op": op,
                    "arg_id": aa[0],
                    "cue_span": [ops_offset + om.start("cue"), ops_offset + om.end("cue")],
                }
            )
        ans = _format_num(cur_val)
        cert = cb.build(
            {"start_id": as_[0], "ops": ops_param},
            _frac_cert_str(cur_val),
            None,
            None,
            "number",
        )
        return cert, ans, None

    # 4. Word aggregate (sum, product, difference, average/mean)
    m = _WORD_AGG_RE.match(norm_q)
    if m:
        agg_raw = m.group("agg").lower()
        agg = {"sum": "sum", "total": "sum", "product": "product", "difference": "difference", "average": "average", "mean": "average"}[agg_raw]
        lst_offset = m.start("list")
        lst_str = m.group("list")
        has_cur = "$" in lst_str
        cur = "$" if has_cur else None
        num_matches = list(re.finditer(_SIGNED_NUM_PAT, lst_str))
        if len(num_matches) < 2 or (agg == "difference" and len(num_matches) != 2):
            return None, None, "out_of_scope"
        cb = _CertBuilder(norm_q, "arithmetic", "word_aggregate")
        arg_ids: list[str] = []
        vals: list[Fraction] = []
        for nm in num_matches:
            added = cb.add_number(lst_offset + nm.start(), lst_offset + nm.end())
            if not added:
                return None, None, "input_limit"
            arg_ids.append(added[0])
            vals.append(added[1])
        if agg == "sum":
            res = sum(vals, Fraction(0))
            cb.add_step("add", arg_ids, res)
        elif agg == "product":
            res = Fraction(1)
            for v in vals:
                res *= v
            cb.add_step("mul", arg_ids, res)
        elif agg == "difference":
            res = vals[0] - vals[1]
            cb.add_step("sub", arg_ids, res)
        else:
            s_tot = sum(vals, Fraction(0))
            sid0 = cb.add_step("add", arg_ids, s_tot)
            assert sid0 is not None
            res = s_tot / Fraction(len(vals))
            cb.add_step("div", [sid0, "const:count"], res)
        ans = _format_currency(res, cur)
        cert = cb.build(
            {"agg": agg, "arg_ids": arg_ids, "currency": cur},
            _frac_cert_str(res),
            None,
            cur,
            "currency" if cur else "number",
        )
        return cert, ans, None

    # 5. Exact arithmetic expression
    m = _ARITH_FRAME_RE.match(norm_q)
    if m:
        expr_s = m.group("expr").strip()
        if not expr_s:
            return None, None, None
        # Must contain at least one binary operator (prevents hijacking bare numbers like "2026" or "-5")
        if not re.search(r"[+*/^]|(?<=\d)\s*-\s*(?:\d|\()", expr_s):
            return None, None, None
        # Reject ISO dates, phone numbers, IP addresses, or leading-zero integer codes (e.g. 01-02)
        if _PHONE_OR_ISO_BARE_RE.match(expr_s.replace(" ", "")):
            return None, None, None
        if _LEADING_ZERO_INT_RE.search(expr_s):
            return None, None, None
        # Reject date-like YYYY-MM-DD anywhere inside bare expression
        if re.search(r"\b\d{4}-\d{2}-\d{2}\b", expr_s):
            return None, None, None

        expr_start = norm_q.find(expr_s, m.start("expr"))
        expr_end = expr_start + len(expr_s)

        # Tokenize with exact spans inside norm_q
        tokens: list[tuple[str, str, int, int]] = []
        pos = 0
        n = len(expr_s)
        while pos < n:
            if expr_s[pos] == " ":
                pos += 1
                continue
            tm = _ARITH_TOK_RE.match(expr_s, pos)
            if not tm or tm.end() == pos:
                return None, None, None
            tok_start = expr_start + (tm.start(1) if tm.group(1) is not None else tm.start(2) if tm.group(2) is not None else tm.start(3))
            tok_end = expr_start + tm.end()
            pos = tm.end()
            if tm.group(1) is not None:
                tokens.append(("NUM", tm.group(1), tok_start, tok_end))
            elif tm.group(2) is not None:
                tokens.append(("OP", "**", tok_start, tok_end))
            else:
                ch = tm.group(3)
                if ch in ("(", ")"):
                    tokens.append((ch, ch, tok_start, tok_end))
                elif ch == "^":
                    tokens.append(("OP", "**", tok_start, tok_end))
                else:
                    tokens.append(("OP", ch, tok_start, tok_end))
            if len(tokens) > MAX_TOKENS:
                return None, None, "input_limit"

        if not tokens:
            return None, None, None
        cb = _CertBuilder(norm_q, "arithmetic", "expression")
        evaluator = _ArithTraceEval(cb, tokens)
        evaluated = evaluator.run()
        if evaluated is None:
            return None, None, evaluator.err or "out_of_scope"
        final_ref, final_val = evaluated
        if not cb.steps:
            cb.add_step("identity", [final_ref], final_val)
        ans = _format_num(final_val)
        cert = cb.build({"expr_span": [expr_start, expr_end]}, _frac_cert_str(final_val), None, None, "number")
        return cert, ans, None

    return None, None, None


# ---------------------------------------------------------------------------
# Public entrypoint (strict fail-closed)
# ---------------------------------------------------------------------------


def parse_and_verify(question: str) -> dict[str, Any]:
    """Parse, solve, certify, and independently verify a deterministic reasoning query.

    Returns a plain JSON-serializable dict with exact keys:
        handled, domain, answer, certificate, abstain_reason
    """
    norm_q, norm_err = _normalize_input(question)
    if norm_q is None:
        return _abstain(norm_err or "invalid_input")

    # Layer 1: Anti-hijack & ambiguity pre-filters
    if _AMBIGUOUS_SLASH_DATE_RE.search(norm_q):
        return _abstain("ambiguous")
    if _CODE_OR_NON_MATH_RE.search(norm_q):
        return _abstain("non_math_context")
    if _CONVERSATIONAL_OR_HEDGED_RE.search(norm_q):
        return _abstain("non_math_context")

    # Layer 2: Anchored full-prompt domain parsers (strict priority order)
    dispatchers = (
        _try_date_calendar,
        _try_unit_conversion,
        _try_rate_work,
        _try_percentage_ratio,
        _try_linear_equation,
        _try_arithmetic,
    )

    candidate_cert: dict[str, Any] | None = None
    candidate_ans: str | None = None
    first_err: str | None = None

    for fn in dispatchers:
        cert, ans, err = fn(norm_q)
        if cert is not None and ans is not None:
            candidate_cert = cert
            candidate_ans = ans
            break
        if err is not None and first_err is None:
            first_err = err

    if candidate_cert is None or candidate_ans is None:
        return _abstain(first_err or "out_of_scope")

    # Layer 3: Mandatory independent fail-closed verification
    try:
        verified = verify_certificate(question, candidate_cert, candidate_ans) is True
    except Exception:
        verified = False

    if not verified:
        return _abstain("checker_rejected")

    return {
        "handled": True,
        "domain": candidate_cert["domain"],
        "answer": candidate_ans,
        "certificate": candidate_cert,
        "abstain_reason": None,
    }
