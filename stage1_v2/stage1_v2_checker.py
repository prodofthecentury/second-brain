"""Stage 1 v2 strictly independent deterministic certificate verifier (clean-room)."""
from datetime import date
from fractions import Fraction
from hashlib import sha256
from math import gcd, isqrt
from types import MappingProxyType

SCHEMA_VER, PROVENANCE = "stage1_v2.cert.v1", "deterministic_stage1_v2"
MAX_INPUT_CHARS, MAX_INPUT_BYTES, MAX_TOKENS = 512, 1536, 128
MAX_AST_DEPTH, MAX_AST_NODES, MAX_LET_BINDINGS, MAX_STEPS = 16, 64, 8, 64
MAX_LITERAL_DIGITS, MAX_INT_BITS, MAX_EXPONENT_ABS = 32, 1024, 64
MAX_TERM_DEC_PLACES, MAX_DATE_DELTA_DAYS, MAX_ANSWER_CHARS = 24, 3_652_058, 384
MAX_CERT_JSON_BYTES, MAX_JSON_DEPTH, MAX_CERT_NODES = 65_536, 40, 4096
MAX_DIM_EXP, MAX_UNIT_TERMS, MAX_ROUND_PLACES = 6, 6, 12
CERT_KEYS = frozenset(("schema_version", "provenance", "verifier_required", "question",
    "question_sha256", "query_kind", "ir", "steps", "result", "format_spec", "answer"))
STEP_KEYS = frozenset(("id", "ir_path", "op", "inputs", "params", "out"))
BAD_ASCII = frozenset("@#$&!~`\\|{}[]<>\":")
NON_ASCII = MappingProxyType({"\u00d7": "*", "\u00b7": "*", "\u2219": "*", "\u00f7": "/", "\u2212": "M", "\u00b0": "D", "\u2019": "'", "\u2018": "'"})
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
FOLDABLE = frozenset(("km", "kg", "lb", "oz", "ft", "mi", "min", "cm", "dm", "ks"))
UNDERSCORE_UNITS = frozenset(("us_gal", "imp_gal", "short_ton", "long_ton", "delta_K", "delta_C", "delta_F"))
STANDALONE_UNITS = frozenset(("kph", "kmh", "mph"))
WORD_UNITS = MappingProxyType(dict(
    meter="m", meters="m", metre="m", metres="m", kilometer="km", kilometers="km", kilometre="km", kilometres="km",
    centimeter="cm", centimeters="cm", centimetre="cm", centimetres="cm", millimeter="mm", millimeters="mm", millimetre="mm", millimetres="mm",
    inch="in", inches="in", foot="ft", feet="ft", yard="yd", yards="yd", mile="mi", miles="mi",
    gram="g", grams="g", kilogram="kg", kilograms="kg", milligram="mg", milligrams="mg", pound="lb", pounds="lb", ounce="oz", ounces="oz",
    second="s", seconds="s", minute="min", minutes="min", hour="h", hours="h", day="day", days="day", week="week", weeks="week",
    liter="L", liters="L", litre="L", litres="L", milliliter="mL", milliliters="mL", millilitre="mL", millilitres="mL",
    bit="b", bits="b", byte="B", bytes="B", celsius="C", fahrenheit="F", kelvin="K"))
KEYWORDS = frozenset((
    "let", "what", "is", "what's", "how", "much", "calculate", "compute", "evaluate", "convert", "long", "many",
    "are", "to", "into", "in", "days", "there", "between", "and", "excluding", "weekends", "date", "the", "day",
    "week", "weeks", "after", "before", "of", "weekday", "percent", "as", "a", "decimal", "fraction", "binary",
    "round", "rounded", "down", "up", "whole", "degree", "degrees", "integer", "number", "place", "places",
    "half", "even", "banker's", "rounding", "off", "more", "than", "less", "increased", "decreased", "by", "plus",
    "minus", "mod", "times", "divided", "squared", "cubed", "per", "abs", "min", "max", "floor", "ceil", "sqrt", "d", "l", "t", "c", "f"))
AFFINE = MappingProxyType({
    ("C", "C"): (Fraction(1), Fraction(0)), ("F", "F"): (Fraction(1), Fraction(0)), ("K", "K"): (Fraction(1), Fraction(0)),
    ("C", "F"): (Fraction(9, 5), Fraction(32)), ("F", "C"): (Fraction(5, 9), Fraction(-160, 9)),
    ("C", "K"): (Fraction(1), Fraction(5463, 20)), ("K", "C"): (Fraction(1), Fraction(-5463, 20)),
    ("F", "K"): (Fraction(5, 9), Fraction(45967, 180)), ("K", "F"): (Fraction(9, 5), Fraction(-45967, 100))})

class _Bad(Exception):
    pass

def _req(cond):
    if not cond:
        raise _Bad

def _mk_units():
    u = {k: (c, d, Fraction(n, dn)) for k, c, d, n, dn in (
        ("m", "m", (1, 0, 0, 0, 0), 1, 1), ("g", "g", (0, 1, 0, 0, 0), 1, 1000), ("s", "s", (0, 0, 1, 0, 0), 1, 1),
        ("b", "b", (0, 0, 0, 0, 1), 1, 1), ("B", "B", (0, 0, 0, 0, 1), 8, 1), ("in", "in", (1, 0, 0, 0, 0), 254, 10000),
        ("ft", "ft", (1, 0, 0, 0, 0), 3048, 10000), ("yd", "yd", (1, 0, 0, 0, 0), 9144, 10000), ("mi", "mi", (1, 0, 0, 0, 0), 1609344, 1000),
        ("nmi", "nmi", (1, 0, 0, 0, 0), 1852, 1), ("lb", "lb", (0, 1, 0, 0, 0), 45359237, 10**8), ("oz", "oz", (0, 1, 0, 0, 0), 45359237, 16 * 10**8),
        ("ozt", "ozt", (0, 1, 0, 0, 0), 311034768, 10**10), ("short_ton", "short_ton", (0, 1, 0, 0, 0), 90718474, 10**5),
        ("long_ton", "long_ton", (0, 1, 0, 0, 0), 10160469088, 10**7), ("tonne", "tonne", (0, 1, 0, 0, 0), 1000, 1),
        ("sec", "s", (0, 0, 1, 0, 0), 1, 1), ("min", "min", (0, 0, 1, 0, 0), 60, 1), ("h", "h", (0, 0, 1, 0, 0), 3600, 1),
        ("hr", "h", (0, 0, 1, 0, 0), 3600, 1), ("day", "day", (0, 0, 1, 0, 0), 86400, 1), ("week", "week", (0, 0, 1, 0, 0), 604800, 1),
        ("L", "L", (3, 0, 0, 0, 0), 1, 1000), ("mL", "mL", (3, 0, 0, 0, 0), 1, 10**6), ("us_gal", "us_gal", (3, 0, 0, 0, 0), 3785411784, 10**12),
        ("imp_gal", "imp_gal", (3, 0, 0, 0, 0), 454609, 10**8), ("ha", "ha", (2, 0, 0, 0, 0), 10000, 1), ("acre", "acre", (2, 0, 0, 0, 0), 40468564224, 10**7),
        ("mph", "mi/h", (1, 0, -1, 0, 0), 1609344, 3600000), ("kph", "km/h", (1, 0, -1, 0, 0), 1000, 3600), ("kmh", "km/h", (1, 0, -1, 0, 0), 1000, 3600),
        ("Hz", "Hz", (0, 0, -1, 0, 0), 1, 1), ("N", "N", (1, 1, -2, 0, 0), 1, 1), ("J", "J", (2, 1, -2, 0, 0), 1, 1),
        ("W", "W", (2, 1, -3, 0, 0), 1, 1), ("Pa", "Pa", (-1, 1, -2, 0, 0), 1, 1),
        ("delta_K", "delta_K", (0, 0, 0, 1, 0), 1, 1), ("delta_C", "delta_C", (0, 0, 0, 1, 0), 1, 1), ("delta_F", "delta_F", (0, 0, 0, 1, 0), 5, 9))}
    for p, e in (("da", 1), ("h", 2), ("k", 3), ("M", 6), ("G", 9), ("T", 12), ("P", 15), ("E", 18), ("Z", 21), ("Y", 24), ("d", -1), ("c", -2), ("m", -3), ("u", -6), ("n", -9), ("p", -12)):
        fac = Fraction(10**e) if e >= 0 else Fraction(1, 10 ** (-e))
        for b, d, bs in (("m", (1, 0, 0, 0, 0), Fraction(1)), ("g", (0, 1, 0, 0, 0), Fraction(1, 1000)), ("s", (0, 0, 1, 0, 0), Fraction(1))):
            u[p + b] = (p + b, d, fac * bs)
    for p, e in (("k", 3), ("M", 6), ("G", 9), ("T", 12), ("P", 15), ("E", 18), ("Z", 21), ("Y", 24)):
        u[p + "b"], u[p + "B"] = (p + "b", (0, 0, 0, 0, 1), Fraction(10**e)), (p + "B", (0, 0, 0, 0, 1), Fraction(8 * 10**e))
    for p, e in (("Ki", 10), ("Mi", 20), ("Gi", 30), ("Ti", 40), ("Pi", 50), ("Ei", 60)):
        u[p + "b"], u[p + "B"] = (p + "b", (0, 0, 0, 0, 1), Fraction(1 << e)), (p + "B", (0, 0, 0, 0, 1), Fraction(8 << e))
    return MappingProxyType(u)

UNITS = _mk_units()
GLUE_UNITS = frozenset(k for k in UNITS if "_" not in k and k not in ("in", "day", "week")) | frozenset(("C", "F", "K"))
TEMP_MAP = MappingProxyType({"C": "C", "F": "F", "K": "K", "celsius": "C", "fahrenheit": "F", "kelvin": "K"})

def _res_unit(raw):
    if raw in UNITS:
        return UNITS[raw]
    lo = raw.lower()
    if lo in FOLDABLE and (raw == raw.upper() or raw == raw[0].upper() + raw[1:].lower()):
        return UNITS[lo]
    return UNITS[WORD_UNITS[lo]] if lo in WORD_UNITS and WORD_UNITS[lo] in UNITS else None

def _coherent_si(dim):
    syms = ("m", "kg", "s", "delta_K", "bit")
    nu, de = [f"{s}^{e}" if e > 1 else s for s, e in zip(syms, dim) if e > 0], [f"{s}^{-e}" if -e > 1 else s for s, e in zip(syms, dim) if e < 0]
    ns, ds = "*".join(nu), "*".join(de)
    return (f"{ns}/({ds})" if len(de) > 1 else f"{ns}/{ds}") if ns and ds else ((f"1/({ds})" if len(de) > 1 else f"1/{ds}") if ds else ns)

def _bits_ok(fr):
    return abs(fr.numerator).bit_length() <= MAX_INT_BITS and fr.denominator.bit_length() <= MAX_INT_BITS

def _pow_ok(fr, k):
    ak, a, b = abs(k), abs(fr.numerator), fr.denominator
    _req(not ((a > 1 and ak * (a.bit_length() - 1) > MAX_INT_BITS) or (b > 1 and ak * (b.bit_length() - 1) > MAX_INT_BITS)))
    out = fr ** k
    _req(_bits_ok(out))
    return out

def _is_int_str(s):
    if type(s) is not str or not s or len(s) > 320:
        return False
    i = 1 if s[0] == "-" else 0
    return s == "0" or (i < len(s) and "1" <= s[i] <= "9" and all("0" <= c <= "9" for c in s[i + 1:]))

def _parse_rat(ns, ds):
    _req(_is_int_str(ns) and _is_int_str(ds) and ds[0] != "-" and ds != "0")
    n, d = int(ns), int(ds)
    _req(gcd(abs(n), d) == 1 and abs(n).bit_length() <= MAX_INT_BITS and d.bit_length() <= MAX_INT_BITS)
    return Fraction(n, d)

def _eq(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return len(a) == len(b) and a.keys() == b.keys() and all(_eq(a[k], b[k]) for k in a)
    return len(a) == len(b) and all(_eq(x, y) for x, y in zip(a, b)) if type(a) is list else a == b

def _str_bytes(s):
    _req(len(s) <= MAX_CERT_JSON_BYTES)
    b = 2
    for ch in s:
        cp = ord(ch)
        b += 1 if 0x20 <= cp <= 0x7E and ch not in '"\\' else (2 if ch in '"\\' else (12 if cp > 0xFFFF else 6))
        _req(b <= MAX_CERT_JSON_BYTES)
    return b

def _stage1_ok(q, cert, ans):
    _req(type(q) is str and 0 < len(q) <= MAX_INPUT_CHARS and not all(c == " " for c in q))
    _req(type(ans) is str and 1 <= len(ans) <= MAX_ANSWER_CHARS and all(0x20 <= ord(c) <= 0x7E for c in ans))
    for ch in q:
        cp = ord(ch)
        _req(not (0xD800 <= cp <= 0xDFFF or cp < 0x20 or 0x7F <= cp <= 0x9F or (0x20 <= cp <= 0x7E and ch in BAD_ASCII) or (cp > 0x7E and ch not in NON_ASCII)))
    qb = q.encode("utf-8")
    _req(len(qb) <= MAX_INPUT_BYTES and type(cert) is dict and cert.keys() == CERT_KEYS)
    nodes, est, active, stack = 1, 0, set(), [(cert, 0, False)]
    while stack:
        val, dep, closing = stack.pop()
        if closing:
            active.discard(id(val))
            continue
        _req(dep <= MAX_JSON_DEPTH and nodes <= MAX_CERT_NODES and est <= MAX_CERT_JSON_BYTES)
        tv = type(val)
        if tv is dict or tv is list:
            iv, n = id(val), len(val)
            nodes += n
            _req(iv not in active and nodes <= MAX_CERT_NODES)
            est += 2 + ((4 * n - 2 if tv is dict else 2 * n - 2) if n > 0 else 0)
            _req(est <= MAX_CERT_JSON_BYTES)
            active.add(iv)
            stack.append((val, dep, True))
            for k, v in (val.items() if tv is dict else enumerate(val)):
                if tv is dict:
                    _req(type(k) is str)
                    est += _str_bytes(k)
                    _req(est <= MAX_CERT_JSON_BYTES)
                stack.append((v, dep + 1, False))
        elif tv is str:
            est += _str_bytes(val)
        elif tv is int:
            _req(abs(val) <= 10**9)
            est += len(str(val))
        elif tv is bool or val is None:
            est += 5 if val is False else 4
        else:
            raise _Bad
        _req(est <= MAX_CERT_JSON_BYTES)
    _req(cert["schema_version"] == SCHEMA_VER and cert["provenance"] == PROVENANCE and cert["verifier_required"] is True
         and cert["question"] == q and cert["question_sha256"] == sha256(qb).hexdigest() and cert["answer"] == ans)

def _dot_eof(q, i):
    return q[i] == "." and all(c == " " for c in q[i + 1:])

def _lex(q):
    toks, n, i = [], len(q), 0
    kmap = {"+": "PLUS", "-": "MINUS", "M": "MINUS_MATH", "*": "STAR", "/": "SLASH", "^": "POW_OP",
            "(": "LPAREN", ")": "RPAREN", ",": "COMMA", ";": "SEMI", "=": "EQ", "?": "QMARK", "D": "DEGREE"}
    while i < n:
        if q[i] == " ":
            i += 1
            continue
        _req(len(toks) < MAX_TOKENS)
        sb, ch = (i == 0 or q[i - 1] == " "), q[i]
        if ch.isdigit() or (ch == "." and i + 1 < n and q[i + 1].isdigit() and (i == 0 or not (q[i - 1].isalnum() or q[i - 1] in "_."))):
            st = i
            if ch != "." and i + 10 <= n and q[i + 4] == "-" and q[i + 7] == "-" and q[i:i+4].isdigit() and q[i+5:i+7].isdigit() and q[i+8:i+10].isdigit():
                nx = i + 10
                if (i == 0 or (q[i - 1] not in ".-/\u2212_" and not q[i - 1].isalpha())) and (nx == n or _dot_eof(q, nx) or (q[nx] not in ".-/\u2212_" and not q[nx].isalnum())):
                    toks.append(("DATE_ISO", q[st:nx], q[st:nx], st, nx, sb, nx == n or q[nx] == " "))
                    i = nx
                    continue
            dot = (ch == ".")
            i += 1 if dot else 0
            _req(dot or not (ch == "0" and i + 1 < n and q[i + 1].isdigit()))
            while i < n and q[i].isdigit():
                i += 1
            if not dot and i < n and q[i] == "," and i + 1 < n and q[i + 1].isdigit():
                _req(q[st] != "0" and i - st <= 3)
                while i < n and q[i] == ",":
                    _req(i + 4 <= n and q[i + 1:i + 4].isdigit() and not (i + 4 < n and q[i + 4].isdigit()))
                    i += 4
            if not dot and i < n and q[i] == "." and not _dot_eof(q, i):
                _req(i + 1 < n and q[i + 1].isdigit())
                dot, i = True, i + 1
                while i < n and q[i].isdigit():
                    i += 1
            _req(not (i < n and q[i] == "." and not _dot_eof(q, i)))
            kind, raw = ("DEC_LIT" if dot else "INT_LIT"), q[st:i]
            _req(len(raw.replace(",", "").replace(".", "")) <= MAX_LITERAL_DIGITS)
            if i < n and q[i] in "eE" and i + 1 < n and (q[i + 1].isdigit() or (q[i + 1] in "+-" and i + 2 < n and q[i + 2].isdigit())):
                j = i + 1 + (1 if q[i + 1] in "+-" else 0)
                _req(not (q[j] == "0" and j + 1 < n and q[j + 1].isdigit()) and "," not in raw)
                while j < n and q[j].isdigit():
                    j += 1
                _req(not (j < n and (q[j].isalnum() or q[j] == "_" or (q[j] == "." and not _dot_eof(q, j)))) and abs(int(q[i + 1:j])) <= MAX_EXPONENT_ABS)
                kind, i = "SCI_LIT", j
            _req(not (i < n and q[i] in "-\u2212" and i + 1 < n and (q[i + 1].isdigit() or q[i + 1] == ".")))
            if i < n and q[i] == "/" and i + 1 < n and q[i + 1].isdigit():
                k = i + 1
                while k < n and q[k].isdigit():
                    k += 1
                _req(not (k < n and q[k] == "/" and k + 1 < n and q[k + 1].isdigit()))
            if i < n and q[i] == "%":
                _req(kind != "SCI_LIT" and not (i + 1 < n and (q[i + 1].isalnum() or q[i + 1] in "_(")))
                i += 1
                toks.append(("PERCENT_LIT", q[st:i], q[st:i], st, i, sb, i == n or q[i] == " "))
                continue
            if i < n and (q[i].isalpha() or q[i] == "_"):
                u0 = i
                while i < n and (q[i].isalpha() or q[i] == "_"):
                    i += 1
                uw = q[u0:i]
                _req(not (i < n and (q[i].isdigit() or q[i] == "_")) and (uw in GLUE_UNITS or (uw.lower() in FOLDABLE and (uw == uw.upper() or uw == uw[0].upper() + uw[1:].lower()))))
                toks.append((kind, q[st:u0], q[st:u0], st, u0, sb, False))
                _req(len(toks) < MAX_TOKENS)
                toks.append(("WORD", uw, uw.lower(), u0, i, False, i == n or q[i] == " "))
                continue
            toks.append((kind, q[st:i], q[st:i], st, i, sb, i == n or q[i] == " "))
        elif ch == "." and _dot_eof(q, i):
            toks.append(("DOT_END", ".", ".", i, i + 1, sb, True))
            i += 1
        elif ch.isalpha():
            st = i
            while i < n and (q[i].isalnum() or q[i] in "_'\u2019\u2018"):
                i += 1
            raw = q[st:i]
            norm = raw.replace("\u2019", "'").replace("\u2018", "'").lower()
            _req(("'" not in norm or norm in ("what's", "banker's")) and ("_" not in raw or raw in UNDERSCORE_UNITS or (raw[0].islower() and all(c.islower() or c.isdigit() or c == "_" for c in raw))))
            toks.append(("WORD", raw, norm, st, i, sb, i == n or q[i] == " "))
        else:
            m = NON_ASCII.get(ch, ch)
            if m == "%":
                sa = (i + 1 == n or q[i + 1] == " ")
                _req(sb and sa)
                toks.append(("MOD_SYM", ch, "%", i, i + 1, sb, sa))
                i += 1
            elif ch == "*" and i + 1 < n and q[i + 1] == "*":
                toks.append(("POW_OP", "**", "**", i, i + 2, sb, i + 2 == n or q[i + 2] == " "))
                i += 2
            else:
                _req(m in kmap)
                toks.append((kmap[m], ch, m, i, i + 1, sb, i + 1 == n or q[i + 1] == " "))
                i += 1
    return toks

def _num_frac(kind, raw):
    s = raw.replace(",", "")
    if kind == "INT_LIT":
        return Fraction(int(s), 1)
    if kind == "DEC_LIT":
        a, b = s.split(".")
        return Fraction(int((a or "0") + b), 10 ** len(b))
    if kind == "PERCENT_LIT":
        b = s[:-1]
        return (_num_frac("DEC_LIT", b) if "." in b else Fraction(int(b), 1)) / 100
    m_s, e_s = s.lower().split("e")
    e = int(e_s)
    return (_num_frac("DEC_LIT", m_s) if "." in m_s else Fraction(int(m_s), 1)) * (Fraction(10**e) if e >= 0 else Fraction(1, 10 ** (-e)))

def _strip_p(toks, lo, hi):
    pc = 0
    while lo + 1 < hi and toks[lo][0] == "LPAREN" and toks[hi - 1][0] == "RPAREN":
        d = 0
        for k in range(lo, hi - 1):
            d += 1 if toks[k][0] == "LPAREN" else (-1 if toks[k][0] == "RPAREN" else 0)
            if d == 0:
                return lo, hi, pc
        lo, hi, pc = lo + 1, hi - 1, pc + 1
    return lo, hi, pc

def _unit_slice(toks, lo, hi, allow_t, allow_lo):
    _req(lo < hi)
    if allow_t:
        i = lo + 1 if toks[lo][0] == "DEGREE" else lo
        if i + 1 == hi and toks[i][0] == "WORD":
            tk = toks[i]
            sc = TEMP_MAP.get(tk[1]) or (TEMP_MAP.get(tk[2]) if len(tk[2]) > 1 else None)
            if sc is None and allow_lo and tk[1] in ("c", "f") and (tk[5] or i > lo):
                sc = tk[1].upper()
            if sc is not None:
                return sc, [0, 0, 0, 1, 0], None
        _req(i == lo)
    def _prod(a, b, in_c):
        ts, k = [], a
        while k < b:
            tk = toks[k]
            _req(tk[0] == "WORD" and not (k + 1 < len(toks) and toks[k + 1][0] == "LPAREN") and not (in_c and tk[1] in STANDALONE_UNITS))
            u = _res_unit(tk[1])
            _req(u is not None)
            k, exp = k + 1, 1
            if k < b and toks[k][0] == "POW_OP" and toks[k][1] == "^":
                _req(tk[1] not in STANDALONE_UNITS)
                k += 1
                neg = (k < b and toks[k][0] == "MINUS" and toks[k][1] == "-")
                k += 1 if neg else 0
                _req(k < b and toks[k][0] == "INT_LIT" and "," not in toks[k][1] and 1 <= int(toks[k][1]) <= MAX_DIM_EXP)
                exp, k = (-int(toks[k][1]) if neg else int(toks[k][1])), k + 1
            nd, ns = tuple(x * exp for x in u[1]), _pow_ok(u[2], exp)
            _req(all(abs(x) <= MAX_DIM_EXP for x in nd))
            ts.append((u[0], exp, nd, ns))
            if k < b:
                _req(toks[k][0] == "STAR" and toks[k][1] == "*" and not (len(ts) == 1 and toks[a][1] in STANDALONE_UNITS))
                in_c, k = True, k + 1
        _req(0 < len(ts) <= MAX_UNIT_TERMS)
        return ts
    di = next((k for k in range(lo, hi) if (toks[k][0] == "SLASH" and toks[k][1] == "/") or (toks[k][0] == "WORD" and toks[k][2] == "per")), -1)
    if di != -1:
        _req(not (di == lo + 1 and toks[lo][1] in STANDALONE_UNITS))
        num, dl, dh = _prod(lo, di, False), di + 1, hi
        if dl + 1 < dh and toks[dl][0] == "LPAREN" and toks[dh - 1][0] == "RPAREN":
            den = _prod(dl + 1, dh - 1, True)
        else:
            den = _prod(dl, dh, True)
            _req(len(den) == 1)
    else:
        num, den = _prod(lo, hi, False), []
    _req(len(num) + len(den) <= MAX_UNIT_TERMS)
    dim, sc = [0, 0, 0, 0, 0], Fraction(1)
    for _, _, d, s in num:
        dim, sc = [x + y for x, y in zip(dim, d)], sc * s
        _req(_bits_ok(sc))
    for _, _, d, s in den:
        dim, sc = [x - y for x, y in zip(dim, d)], sc / s
        _req(_bits_ok(sc))
    _req(dim != [0, 0, 0, 0, 0] and all(abs(x) <= MAX_DIM_EXP for x in dim))
    ns = "*".join(f"{s}^{e}" if e != 1 else s for s, e, *_ in num)
    ds = "*".join(f"{s}^{e}" if e != 1 else s for s, e, *_ in den)
    return (f"{ns}/({ds})" if len(den) > 1 else (f"{ns}/{ds}" if den else ns)), dim, sc

def _match_outmod(toks, i, end):
    if i == end:
        return None
    ws = [toks[k][2] if toks[k][0] == "WORD" else toks[k][0] for k in range(i, end)]
    if ws in (["as", "a", "decimal"], ["in", "decimal"]) and (ws[0] != "in" or toks[i][5]):
        return ("dec", None, None)
    if ws in (["as", "a", "fraction"], ["in", "fraction"]) and (ws[0] != "in" or toks[i][5]):
        return ("frac", None, None)
    if ws == ["in", "binary"] and toks[i][5]:
        return ("bin", None, None)
    if ws[0] == "and" and len(ws) > 1 and ws[1] in ("round", "rounded"):
        ws, i = ws[1:], i + 1
    if ws in (["rounded", "down"], ["rounded", "up"]):
        return ("rnd", "FLOOR" if ws[1] == "down" else "CEIL", 0)
    if len(ws) == 4 and ws[0] in ("round", "rounded") and ws[1] == "to" and ws[2] == "whole" and ws[3] in ("degree", "degrees", "integer", "number"):
        return ("rnd", "HALF_UP", 0)
    _req(len(ws) >= 4 and ws[0] in ("round", "rounded") and ws[1] == "to" and toks[i + 2][0] == "INT_LIT" and "," not in toks[i + 2][1])
    pl = int(toks[i + 2][1])
    _req(pl <= MAX_ROUND_PLACES)
    rem = ws[5:] if ws[3:5] in (["decimal", "place"], ["decimal", "places"]) else (ws[4:] if ws[3:4] == ["places"] else None)
    _req(rem in ([], ["half", "even"], ["banker's", "rounding"]))
    return ("rnd", "HALF_EVEN" if rem else "HALF_UP", pl)

def _span_idx(toks, sp):
    _req(type(sp) is list and len(sp) == 2 and type(sp[0]) is int and type(sp[1]) is int)
    lo = next((k for k, t in enumerate(toks) if t[3] == sp[0]), -1)
    hi = next((k + 1 for k, t in enumerate(toks) if t[4] == sp[1]), -1)
    _req(0 <= lo < hi <= len(toks))
    return lo, hi

def _verify_derivation(ir, qk, toks, uinfo, word_ops):
    end = len(toks)
    _req(end > 0 and type(ir) is dict and "node" in ir)
    w = lambda idx: toks[idx][2] if idx < end and toks[idx][0] == "WORD" else ""
    in_let, allow_lop, bare, lop_cnt, fkind, lead = False, False, False, [0], "bare", 0
    if w(0) == "let":
        in_let, fkind = True, "let"
    elif [w(0), w(1), w(2)] == ["what", "percent", "of"]:
        fkind, lead = "wpct", 3
    elif w(0) == "days" or [w(0), w(1), w(2)] == ["how", "many", "days"]:
        lead = 3 if w(0) == "how" else 1
        lead += (2 if w(lead + 1) == "there" else 1) if w(lead) == "are" else 0
        _req(w(lead) == "between")
        fkind, lead = "ddiff", lead + 1
    elif [w(0), w(1), w(2), w(3), w(4), w(5)] == ["what", "day", "of", "the", "week", "is"]:
        fkind, lead = "wday", 6
    elif [w(0), w(1), w(2)] == ["what", "day", "is"]:
        fkind, lead = "wday", 3
    elif [w(0), w(1)] == ["weekday", "of"]:
        fkind, lead = "wday", 2
    elif [w(0), w(1), w(2)] in (["what", "date", "is"], ["what's", "the", "date"]):
        fkind, lead = "doff", 3
    elif w(0) == "convert":
        fkind, lead = "conv", 1
    elif [w(0), w(1), w(2)] == ["how", "long", "is"]:
        fkind, lead = "hlong", 3
    elif [w(0), w(1)] == ["how", "many"]:
        fkind, lead = "hmany", 2
    elif [w(0), w(1), w(2)] == ["how", "much", "is"]:
        allow_lop, fkind, lead = True, "calc", 3
    elif [w(0), w(1)] == ["what", "is"]:
        allow_lop, fkind, lead = True, "calc", 2
    elif w(0) in ("what's", "calculate", "compute", "evaluate"):
        allow_lop, fkind, lead = True, "calc", 1
    else:
        bare = True
    nk0 = ir["node"]
    if bare and (nk0 == "date_offset" or (nk0 == "percent_op" and ir.get("op") == "what_pct")):
        bare = False
    if toks[end - 1][0] == "QMARK" or (not bare and toks[end - 1][0] == "DOT_END"):
        end -= 1
    _req(end > lead and ((fkind == "let" and nk0 == "let_seq") or (fkind == "wpct" and nk0 == "percent_op" and ir.get("op") == "what_pct")
         or (fkind == "ddiff" and nk0 == "date_diff") or (fkind == "wday" and nk0 == "weekday") or (fkind == "doff" and nk0 == "date_offset")
         or (fkind in ("conv", "hlong", "hmany") and nk0 == "convert")
         or (fkind == "calc" and nk0 not in ("let_seq", "date_diff", "weekday", "date_offset") and not (nk0 == "percent_op" and ir.get("op") == "what_pct"))
         or (fkind == "bare" and nk0 not in ("let_seq", "date_diff", "weekday"))))
    def _pbal_f(a, b):
        d = 0
        for k in range(a, b):
            d += 1 if toks[k][0] == "LPAREN" else (-1 if toks[k][0] == "RPAREN" else 0)
            _req(d >= 0)
        return d
    def _pbal_b(a, b):
        d = 0
        for k in range(b - 1, a - 1, -1):
            d += 1 if toks[k][0] == "RPAREN" else (-1 if toks[k][0] == "LPAREN" else 0)
            _req(d >= 0)
        return d
    sp0 = _span_idx(toks, ir.get("span"))
    k0 = _pbal_f(lead, sp0[1])
    ir_end = sp0[1] + k0
    _req(ir_end <= end and all(toks[sp0[1] + j][0] == "RPAREN" for j in range(k0)))
    ms = ir_end
    if nk0 == "date_diff" and ir.get("mode") == "weekdays":
        _req(k0 == 0 and ms + 2 <= end and [w(ms), w(ms + 1)] == ["excluding", "weekends"])
        ms += 2
    mod = _match_outmod(toks, ms, end)
    _req(qk == {"let_seq": "let_program", "convert": "unit_convert", "date_offset": "date_offset", "date_diff": "date_diff", "weekday": "weekday", "percent_op": "percent"}.get(nk0, "arithmetic"))
    cnt, defs = [0], set()
    def _chk_u(un, alo, ahi, at, alo_t):
        _req(type(un) is dict and un.keys() == {"node", "canonical", "dim", "span"} and un["node"] == "unit_lit" and _span_idx(toks, un["span"]) == (alo, ahi))
        c, d, sc = _unit_slice(toks, alo, ahi, at, alo_t)
        _req(c == un["canonical"] and d == un["dim"])
        uinfo[(un["span"][0], un["span"][1], c)] = (tuple(d), sc)
    def _exp_l(lo, limit, sp):
        k = _pbal_f(lo, sp[1])
        _req(sp[1] + k <= limit and all(toks[sp[1] + j][0] == "RPAREN" for j in range(k)))
        return sp[1] + k
    def _exp_r(limit, hi, sp):
        k = _pbal_b(sp[0], hi)
        _req(sp[0] - k >= limit and all(toks[sp[0] - 1 - j][0] == "LPAREN" for j in range(k)))
        return sp[0] - k
    def _chk(nd, lo, hi, dep, mp, pth="$", cmp_ok=False, lo_t=False, conv_fk=None, top_ok=True):
        cnt[0] += 1
        _req(dep <= MAX_AST_DEPTH and cnt[0] <= MAX_AST_NODES and type(nd) is dict and lo < hi)
        il, ih, pc = _strip_p(toks, lo, hi)
        nsp = _span_idx(toks, nd.get("span"))
        _req(il <= nsp[0] < nsp[1] <= ih and all(toks[j][0] == "LPAREN" for j in range(il, nsp[0])) and all(toks[j][0] == "RPAREN" for j in range(nsp[1], ih)))
        ep, nk = (0 if pc > 0 else mp), nd.get("node")
        if nk in ("rat_lit", "date_lit", "var_ref", "quantity", "func", "date_offset", "date_diff", "weekday"):
            _req(nsp == (il, ih))
        if nk == "rat_lit":
            _req(nd.keys() == {"node", "num", "den", "raw_format", "span"})
            fr = _parse_rat(nd["num"], nd["den"])
            if ih - il == 1:
                tk = toks[il]
                _req({"INT_LIT": "int", "DEC_LIT": "dec", "SCI_LIT": "sci", "PERCENT_LIT": "pct"}.get(tk[0]) == nd["raw_format"] and _num_frac(tk[0], tk[1]) == fr and (tk[0] != "PERCENT_LIT" or mp == -1))
            else:
                _req(mp == -3 and ih - il == 3 and toks[il][0] == "INT_LIT" and toks[il + 1][0] == "SLASH" and toks[il + 1][1] == "/" and not toks[il + 1][5] and not toks[il + 1][6] and toks[il + 2][0] == "INT_LIT")
                b = int(toks[il + 2][1].replace(",", ""))
                _req(nd["raw_format"] == "frac" and b != 0 and Fraction(int(toks[il][1].replace(",", "")), b) == fr)
        elif nk == "date_lit":
            _req(mp == -2 and nd.keys() == {"node", "iso", "span"} and ih - il == 1 and toks[il][0] == "DATE_ISO" and toks[il][1] == nd["iso"])
        elif nk == "var_ref":
            _req(nd.keys() == {"node", "name", "span"} and ih - il == 1 and toks[il][0] == "WORD" and toks[il][1] == nd["name"] and nd["name"] in defs)
        elif nk == "unary":
            _req(nd.keys() == {"node", "op", "arg", "span"} and ep <= 3 and ((nd["op"] == "pos" and toks[il][0] == "PLUS") or (nd["op"] == "neg" and toks[il][0] in ("MINUS", "MINUS_MATH"))))
            _chk(nd["arg"], il + 1, ih, dep + 1, 4, f"{pth}.arg", False, False, None, False)
            _req(nd["span"] == [toks[il][3], nd["arg"]["span"][1]])
        elif nk == "quantity":
            _req(nd.keys() == {"node", "expr", "unit", "is_temp_abs", "span"} and type(nd["is_temp_abs"]) is bool and type(nd["expr"]) is dict and nd["expr"].get("node") == "rat_lit")
            esp, usp = _span_idx(toks, nd["expr"].get("span")), _span_idx(toks, nd["unit"].get("span"))
            _req(esp[0] == il and usp[0] == esp[1] and usp[1] == ih)
            _chk_u(nd["unit"], usp[0], usp[1], nd["is_temp_abs"], lo_t and nd["is_temp_abs"])
            if nd["is_temp_abs"] and toks[il][0] in ("PLUS", "MINUS", "MINUS_MATH") and il + 1 < esp[1] and toks[il][4] == toks[il + 1][3]:
                fr, sn, sl, sh = _parse_rat(nd["expr"]["num"], nd["expr"]["den"]), (-1 if toks[il][0] != "PLUS" else 1), il + 1, esp[1]
                cnt[0] += 1
                _req(cnt[0] <= MAX_AST_NODES and dep + 1 <= MAX_AST_DEPTH)
                if sh - sl == 1:
                    _req({"INT_LIT": "int", "DEC_LIT": "dec", "SCI_LIT": "sci"}.get(toks[sl][0]) == nd["expr"]["raw_format"] and sn * _num_frac(toks[sl][0], toks[sl][1]) == fr)
                else:
                    _req(sh - sl == 3 and toks[sl][0] == "INT_LIT" and toks[sl + 1][0] == "SLASH" and toks[sl + 1][1] == "/" and not toks[sl + 1][5] and not toks[sl + 1][6] and toks[sl + 2][0] == "INT_LIT")
                    b = int(toks[sl + 2][1].replace(",", ""))
                    _req(b != 0 and nd["expr"]["raw_format"] == "frac" and sn * Fraction(int(toks[sl][1].replace(",", "")), b) == fr)
            else:
                _req(not (not nd["is_temp_abs"] and toks[usp[0]][0] == "WORD" and toks[usp[0]][1] == "in" and toks[usp[0]][5] and usp[0] + 1 < len(toks) and w(usp[0] + 1) in ("binary", "decimal", "fraction") and (usp[0] + 2 == len(toks) or toks[usp[0] + 2][0] in ("QMARK", "DOT_END"))))
                _chk(nd["expr"], esp[0], esp[1], dep + 1, -3, f"{pth}.expr", False, False, None, False)
        elif nk == "binary":
            _req(nd.keys() == {"node", "op", "left", "right", "span"} and nd["op"] in ("add", "sub", "mul", "div", "mod", "pow"))
            op = nd["op"]
            if op == "pow" and ih - 1 > il and toks[ih - 1][0] == "WORD" and toks[ih - 1][2] in ("squared", "cubed"):
                _req(ep <= 4 and nd["right"].get("node") == "rat_lit" and _span_idx(toks, nd["right"].get("span")) == (ih - 1, ih) and nd["right"]["num"] == ("2" if toks[ih - 1][2] == "squared" else "3") and nd["right"]["den"] == "1" and nd["right"]["raw_format"] == "int")
                cnt[0] += 1
                _req(cnt[0] <= MAX_AST_NODES and dep + 1 <= MAX_AST_DEPTH)
                word_ops.add(pth)
                _chk(nd["left"], il, ih - 1, dep + 1, 5, f"{pth}.left", False, False, None, False)
                _req(nd["span"] == [nd["left"]["span"][0], nd["right"]["span"][1]])
                return
            lsp, rsp = _span_idx(toks, nd["left"].get("span")), _span_idx(toks, nd["right"].get("span"))
            _req(lsp[0] >= il and rsp[1] <= ih and lsp[1] <= rsp[0] and nd["span"] == [nd["left"]["span"][0], nd["right"]["span"][1]])
            l_hi, r_lo = _exp_l(il, rsp[0], lsp), _exp_r(lsp[1], ih, rsp)
            _req(l_hi <= r_lo)
            if op == "add" and cmp_ok and pc == 0 and (l_hi == r_lo or (l_hi + 1 == r_lo and toks[l_hi][0] == "WORD" and toks[l_hi][2] == "and")):
                _chk(nd["left"], il, l_hi, dep + 1, 1, f"{pth}.left", True, False, None, False)
                _chk(nd["right"], r_lo, ih, dep + 1, 5, f"{pth}.right", False, False, None, False)
                _req(nd["right"].get("node") == "quantity" and not nd["right"]["is_temp_abs"] and nd["left"].get("node") in ("quantity", "binary"))
                if l_hi == r_lo:
                    lu = nd["left"]["right"]["unit"] if nd["left"]["node"] == "binary" else nd["left"]["unit"]
                    ru = nd["right"]["unit"]
                    ua, ub = uinfo[(lu["span"][0], lu["span"][1], lu["canonical"])], uinfo[(ru["span"][0], ru["span"][1], ru["canonical"])]
                    _req(ua[0] == ub[0] and ua[1] > ub[1])
                return
            ops = toks[l_hi:r_lo]
            _req(len(ops) >= 1)
            if op in ("add", "sub"):
                _req(ep <= 1 and len(ops) == 1)
                ot = ops[0]
                if ot[0] == "WORD":
                    _req((op == "add" and ot[2] == "plus") or (op == "sub" and ot[2] == "minus"))
                    word_ops.add(pth)
                elif op == "add":
                    _req(ot[0] == "PLUS")
                else:
                    _req(ot[0] in ("MINUS", "MINUS_MATH") and ot[5])
                    if not ot[6]:
                        _req(allow_lop and lop_cnt[0] == 0)
                        lop_cnt[0] += 1
                        _, _, lpc = _strip_p(toks, il, l_hi)
                        _req(not (lpc > 0 and nd["left"].get("node") == "rat_lit" and nd["left"].get("raw_format") == "int" and nd["right"].get("node") == "rat_lit" and nd["right"].get("raw_format") == "int" and 1 <= len(nd["left"]["num"]) <= 4 and 3 <= len(nd["right"]["num"]) <= 5))
                _chk(nd["left"], il, l_hi, dep + 1, 1, f"{pth}.left", False, False, None, False)
                _chk(nd["right"], r_lo, ih, dep + 1, 2, f"{pth}.right", False, False, None, False)
            elif op in ("mul", "div", "mod"):
                _req(ep <= 2)
                if op == "mul":
                    _req(len(ops) == 1 and (ops[0][0] == "STAR" or (ops[0][0] == "WORD" and ops[0][2] == "times") or (not in_let and ops[0][0] == "WORD" and ops[0][1] in ("x", "X") and ops[0][5] and ops[0][6])))
                    if ops[0][0] == "WORD" and ops[0][2] == "times":
                        word_ops.add(pth)
                elif op == "div":
                    _req((len(ops) == 1 and ops[0][0] == "SLASH") or (len(ops) == 2 and ops[0][0] == "WORD" and ops[0][2] == "divided" and ops[1][0] == "WORD" and ops[1][2] == "by"))
                    if len(ops) == 2:
                        word_ops.add(pth)
                    _, _, rpc = _strip_p(toks, r_lo, ih)
                    _req(not (rpc == 0 and nd["left"].get("node") != "quantity" and (nd["right"].get("node") == "quantity" or (nd["right"].get("node") == "unary" and nd["right"].get("arg", {}).get("node") == "quantity"))))
                else:
                    _req(len(ops) == 1 and (ops[0][0] == "MOD_SYM" or (ops[0][0] == "WORD" and ops[0][2] == "mod")))
                _chk(nd["left"], il, l_hi, dep + 1, 2, f"{pth}.left", False, False, None, False)
                _chk(nd["right"], r_lo, ih, dep + 1, 3, f"{pth}.right", False, False, None, False)
            else:
                _req(ep <= 4 and len(ops) == 1 and ops[0][0] == "POW_OP")
                _, _, lpc = _strip_p(toks, il, l_hi)
                _req(not (lpc == 0 and nd["left"].get("node") == "quantity"))
                _chk(nd["left"], il, l_hi, dep + 1, 5, f"{pth}.left", False, False, None, False)
                _chk(nd["right"], r_lo, ih, dep + 1, 3, f"{pth}.right", False, False, None, False)
        elif nk == "func":
            _req(nd.keys() == {"node", "name", "args", "span"} and nd["name"] in ("abs", "min", "max", "floor", "ceil", "sqrt") and type(nd["args"]) is list)
            _req((2 <= len(nd["args"]) <= 16) if nd["name"] in ("min", "max") else len(nd["args"]) == 1)
            _req(il + 3 <= ih and toks[il][0] == "WORD" and toks[il][2] == nd["name"] and toks[il + 1][0] == "LPAREN" and toks[ih - 1][0] == "RPAREN")
            cur = il + 2
            for j, a in enumerate(nd["args"]):
                asp = _span_idx(toks, a.get("span"))
                a_hi = _exp_l(cur, ih - 1, asp)
                _chk(a, cur, a_hi, dep + 1, 0, f"{pth}.args[{j}]", False, False, None, False)
                cur = a_hi
                if j + 1 < len(nd["args"]):
                    _req(cur < ih - 1 and toks[cur][0] == "COMMA")
                    cur += 1
            _req(cur == ih - 1)
        elif nk == "convert":
            _req(top_ok and nd.keys() == {"node", "value", "target_unit", "is_temp_abs", "span"} and type(nd["is_temp_abs"]) is bool)
            vsp, tsp = _span_idx(toks, nd["value"].get("span")), _span_idx(toks, nd["target_unit"].get("span"))
            _req(nd["span"] == [min(nd["value"]["span"][0], nd["target_unit"]["span"][0]), max(nd["value"]["span"][1], nd["target_unit"]["span"][1])])
            if conv_fk == "hmany":
                v_lo = _exp_r(tsp[1], ih, vsp)
                _req(tsp[0] == il)
                mid = [toks[k][2] for k in range(tsp[1], v_lo) if toks[k][0] == "WORD"]
                _req(len(mid) == v_lo - tsp[1] and mid in (["are", "in"], ["in"], ["is"]) and (mid != ["in"] or toks[tsp[1]][5]))
                _chk_u(nd["target_unit"], tsp[0], tsp[1], nd["is_temp_abs"], nd["is_temp_abs"])
                _chk(nd["value"], v_lo, ih, dep + 1, 0, f"{pth}.value", True, nd["is_temp_abs"], None, False)
            else:
                v_hi = _exp_l(il, tsp[0], vsp)
                mid = toks[v_hi:tsp[0]]
                if conv_fk == "hlong":
                    _req((len(mid) == 1 and mid[0][0] == "WORD" and mid[0][2] == "in" and mid[0][5]) or (len(mid) == 2 and mid[0][0] == "COMMA" and mid[1][0] == "WORD" and mid[1][2] == "in" and mid[1][5]))
                else:
                    _req(len(mid) == 1 and mid[0][0] == "WORD" and (mid[0][2] in ("to", "into") or (mid[0][2] == "in" and mid[0][5])))
                _req(tsp[1] == ih)
                _chk(nd["value"], il, v_hi, dep + 1, 0, f"{pth}.value", True, nd["is_temp_abs"], None, False)
                _chk_u(nd["target_unit"], tsp[0], tsp[1], nd["is_temp_abs"], nd["is_temp_abs"])
        elif nk == "percent_op":
            _req((top_ok or pc > 0) and ep == 0 and nd.keys() == {"node", "op", "left", "right", "span"} and nd["op"] in ("of", "inc", "dec", "what_pct"))
            lsp, rsp = _span_idx(toks, nd["left"].get("span")), _span_idx(toks, nd["right"].get("span"))
            _req(nd["span"] == [min(nd["left"]["span"][0], nd["right"]["span"][0]), max(nd["left"]["span"][1], nd["right"]["span"][1])])
            atom = lambda n, a, b: _strip_p(toks, a, b)[2] > 0 or n.get("node") in ("rat_lit", "quantity", "var_ref")
            if nd["op"] == "what_pct":
                _req(top_ok and pc == 0)
                if fkind == "wpct":
                    r_hi, l_lo = _exp_l(il, lsp[0], rsp), _exp_r(rsp[1], ih, lsp)
                    _req(r_hi + 1 == l_lo and toks[r_hi][0] == "WORD" and toks[r_hi][2] == "is" and atom(nd["right"], il, r_hi) and atom(nd["left"], l_lo, ih))
                    _chk(nd["right"], il, r_hi, dep + 1, 0, f"{pth}.right", False, False, None, False)
                    _chk(nd["left"], l_lo, ih, dep + 1, 0, f"{pth}.left", False, False, None, False)
                else:
                    l_hi, r_lo = _exp_l(il, rsp[0], lsp), _exp_r(lsp[1], ih, rsp)
                    mid = [toks[k][2] for k in range(l_hi, r_lo) if toks[k][0] == "WORD"]
                    _req(fkind == "bare" and len(mid) == r_lo - l_hi and mid == ["is", "what", "percent", "of"] and atom(nd["left"], il, l_hi) and atom(nd["right"], r_lo, ih))
                    _chk(nd["left"], il, l_hi, dep + 1, 0, f"{pth}.left", False, False, None, False)
                    _chk(nd["right"], r_lo, ih, dep + 1, 0, f"{pth}.right", False, False, None, False)
            elif rsp[0] == il:
                l_lo = _exp_r(rsp[1], ih, lsp)
                mid = [toks[k][2] for k in range(rsp[1], l_lo) if toks[k][0] == "WORD"]
                _req(len(mid) == l_lo - rsp[1] and ((nd["op"] == "of" and mid == ["of"]) or (nd["op"] == "dec" and mid in (["off"], ["less", "than"])) or (nd["op"] == "inc" and mid == ["more", "than"])) and atom(nd["left"], l_lo, ih))
                _chk(nd["right"], il, rsp[1], dep + 1, -1, f"{pth}.right", False, False, None, False)
                _chk(nd["left"], l_lo, ih, dep + 1, 0, f"{pth}.left", False, False, None, False)
            else:
                l_hi = _exp_l(il, rsp[0], lsp)
                mid = [toks[k][2] for k in range(l_hi, rsp[0]) if toks[k][0] == "WORD"]
                _req(rsp[1] == ih and len(mid) == rsp[0] - l_hi and ((nd["op"] == "inc" and mid == ["increased", "by"]) or (nd["op"] == "dec" and mid == ["decreased", "by"])) and atom(nd["left"], il, l_hi))
                _chk(nd["left"], il, l_hi, dep + 1, 0, f"{pth}.left", False, False, None, False)
                _chk(nd["right"], rsp[0], ih, dep + 1, -1, f"{pth}.right", False, False, None, False)
        elif nk == "date_offset":
            _req(top_ok and nd.keys() == {"node", "base_date", "delta", "unit", "sign", "span"} and ih - il == 4)
            uw, dw = (toks[il + 1][2] if toks[il + 1][0] == "WORD" else ""), (toks[il + 2][2] if toks[il + 2][0] == "WORD" else "")
            _req(((nd["unit"] == "days" and uw in ("day", "days")) or (nd["unit"] == "weeks" and uw in ("week", "weeks"))) and ((nd["sign"] == 1 and dw == "after") or (nd["sign"] == -1 and dw == "before")))
            _chk(nd["delta"], il, il + 1, dep + 1, 5, f"{pth}.delta", False, False, None, False)
            _chk(nd["base_date"], il + 3, ih, dep + 1, -2, f"{pth}.base_date", False, False, None, False)
        elif nk == "date_diff":
            _req(top_ok and nd.keys() == {"node", "left_date", "right_date", "mode", "span"} and nd["mode"] in ("abs", "weekdays") and ih - il == 3 and toks[il + 1][0] == "WORD" and toks[il + 1][2] == "and")
            _chk(nd["left_date"], il, il + 1, dep + 1, -2, f"{pth}.left_date", False, False, None, False)
            _chk(nd["right_date"], il + 2, ih, dep + 1, -2, f"{pth}.right_date", False, False, None, False)
        elif nk == "weekday":
            _req(top_ok and nd.keys() == {"node", "date", "span"})
            _chk(nd["date"], il, ih, dep + 1, -2, f"{pth}.date", False, False, None, False)
        elif nk == "let_seq":
            _req(top_ok and nd.keys() == {"node", "bindings", "body", "span"} and type(nd["bindings"]) is list and 1 <= len(nd["bindings"]) <= MAX_LET_BINDINGS)
            cur = il
            for j, b in enumerate(nd["bindings"]):
                cnt[0] += 1
                _req(cnt[0] <= MAX_AST_NODES and type(b) is dict and b.keys() == {"name", "expr", "span"})
                bsp = _span_idx(toks, b["span"])
                esp = _span_idx(toks, b["expr"].get("span"))
                _req(bsp[0] == cur and cur + 3 <= esp[0] and bsp[1] == esp[1] and toks[cur][0] == "WORD" and toks[cur][2] == "let" and toks[cur + 1][0] == "WORD" and toks[cur + 2][0] == "EQ")
                vn = toks[cur + 1][1]
                _req(vn == b["name"] and vn not in defs and vn.lower() not in KEYWORDS and vn not in UNITS and vn[0].islower() and all(c.islower() or c.isdigit() or c == "_" for c in vn))
                e_hi = _exp_l(cur + 3, ih, esp)
                _chk(b["expr"], cur + 3, e_hi, dep + 1, 0, f"{pth}.bindings[{j}].expr", False, False, None, False)
                defs.add(vn)
                _req(e_hi < ih and toks[e_hi][0] == "SEMI")
                cur = e_hi + 1
            _chk(nd["body"], cur, ih, dep + 1, 0, f"{pth}.body", False, False, "conv", True)
            _req(nd["span"] == [nd["bindings"][0]["span"][0], nd["body"]["span"][1]])
        else:
            raise _Bad
    _chk(ir, lead, ir_end, 1, 0, "$", False, False, fkind, True)
    if mod is None:
        uw = ir
        while uw["node"] == "unary":
            uw = uw["arg"]
        _req(uw["node"] not in ("rat_lit", "date_lit", "quantity"))
        if uw["node"] == "binary" and uw["op"] == "div":
            lu, ru = uw["left"], uw["right"]
            while lu["node"] == "unary":
                lu = lu["arg"]
            while ru["node"] == "unary":
                ru = ru["arg"]
            if lu["node"] == "rat_lit" and ru["node"] == "rat_lit" and lu["raw_format"] == "int" and ru["raw_format"] == "int":
                a, b = int(lu["num"]), int(ru["num"])
                _req(b != 0 and not (abs(b) > 1 and gcd(abs(a), abs(b)) == 1))
    return mod

def _postorder(node, p="$", out=None):
    out = [] if out is None else out
    nk = node["node"]
    for k in ("arg", "left", "right", "expr", "value", "base_date", "delta", "left_date", "right_date", "date"):
        if k in node:
            _postorder(node[k], f"{p}.{k}", out)
    if nk == "func":
        for i, a in enumerate(node["args"]):
            _postorder(a, f"{p}.args[{i}]", out)
    elif nk == "let_seq":
        for j, b in enumerate(node["bindings"]):
            _postorder(b["expr"], f"{p}.bindings[{j}].expr", out)
            out.append((f"{p}.bindings[{j}]", b))
        _postorder(node["body"], f"{p}.body", out)
    out.append((p, node))
    return out

def _has_dec_pct(nd):
    return (nd["raw_format"] in ("dec", "pct") if nd["node"] == "rat_lit"
            else any(_has_dec_pct(nd[k]) for k in ("arg", "left", "right", "expr", "value", "body") if k in nd)
            or any(_has_dec_pct(a) for a in nd.get("args", ())) or any(_has_dec_pct(b["expr"]) for b in nd.get("bindings", ())))

def _fmt_rat(fr, fs):
    if fs["style"] == "binary":
        _req(fr.denominator == 1)
        return ("-" if fr.numerator < 0 else "") + format(abs(fr.numerator), "b")
    if fs["rounding_mode"] is not None:
        m, pl, neg = fs["rounding_mode"], fs["rounding_places"], fr < 0
        q, r = divmod(abs(fr.numerator) * (10 ** pl), fr.denominator)
        if r and ((m == "HALF_UP" and 2 * r >= fr.denominator) or (m == "HALF_EVEN" and (2 * r > fr.denominator or (2 * r == fr.denominator and (q & 1)))) or (m == "FLOOR" and neg) or (m == "CEIL" and not neg)):
            q += 1
        if q == 0:
            return "0" if pl == 0 else "0." + "0" * pl
        s = str(q)
        return ("-" if neg else "") + (s if pl == 0 else s.zfill(pl + 1)[:-pl] + "." + s.zfill(pl + 1)[-pl:])
    if fr.denominator == 1:
        return str(fr.numerator)
    if fs["prefer_decimal"] or fs["force_decimal"]:
        d, c2, c5 = fr.denominator, 0, 0
        while d % 2 == 0:
            d, c2 = d // 2, c2 + 1
        while d % 5 == 0:
            d, c5 = d // 5, c5 + 1
        k = max(c2, c5)
        if d == 1 and k <= MAX_TERM_DEC_PLACES:
            s = str(abs(fr.numerator) * (2 ** (k - c2)) * (5 ** (k - c5))).zfill(k + 1)
            f = s[-k:].rstrip("0")
            return ("-" if fr < 0 else "") + s[:-k] + ("." + f if f else "")
        _req(not fs["force_decimal"])
    return f"{fr.numerator}/{fr.denominator}"

def _replay(ir, steps, uinfo, word_ops):
    order = _postorder(ir)
    _req(type(steps) is list and 1 <= len(steps) <= MAX_STEPS and len(steps) == len(order))
    p2i, vals, scs, used, in_c = {}, {}, {}, {}, set()
    def _mc(nd, p):
        in_c.add(p)
        for k in ("arg", "left", "right", "value"):
            if k in nd:
                _mc(nd[k], f"{p}.{k}")
    for p, nd in order:
        if nd.get("node") == "convert":
            _mc(nd["value"], f"{p}.value")
    for idx, (p, nd) in enumerate(order):
        st = steps[idx]
        _req(type(st) is dict and st.keys() == STEP_KEYS and st["id"] == f"s{idx}" and st["ir_path"] == p)
        op, ins, par, out, sid = st["op"], st["inputs"], st["params"], st["out"], f"s{idx}"
        _req(type(ins) is list and type(par) is dict and type(out) is dict)
        p2i[p] = sid
        if "node" not in nd:
            _req(op == "bind_var" and ins == [p2i[f"{p}.expr"]] and par == {"name": nd["name"]})
            ev, used[sid], scs[sid] = vals[ins[0]], 0, scs.get(ins[0])
        elif nd["node"] == "rat_lit":
            fr = _parse_rat(nd["num"], nd["den"])
            _req(op == "lit_rat" and ins == [] and par == {})
            ev = {"type": "rat", "num": str(fr.numerator), "den": str(fr.denominator)}
        elif nd["node"] == "date_lit":
            _req(op == "lit_date" and ins == [] and par == {} and date(int(nd["iso"][:4]), int(nd["iso"][5:7]), int(nd["iso"][8:10])).isoformat() == nd["iso"])
            ev = {"type": "date", "iso": nd["iso"]}
        elif nd["node"] == "var_ref":
            _req(op == "ref_var" and len(ins) == 1 and ins[0] in used and par == {"name": nd["name"]} and steps[int(ins[0][1:])]["params"]["name"] == nd["name"])
            used[ins[0]] += 1
            ev, scs[sid] = vals[ins[0]], scs.get(ins[0])
        elif nd["node"] == "unary":
            _req(op == ("unary_neg" if nd["op"] == "neg" else "unary_pos") and ins == [p2i[f"{p}.arg"]] and par == {} and vals[ins[0]]["type"] in ("rat", "qty"))
            a = vals[ins[0]]
            fr = _parse_rat(a["num"], a["den"])
            fr = -fr if nd["op"] == "neg" else fr
            ev, scs[sid] = dict(a, num=str(fr.numerator), den=str(fr.denominator)), scs.get(ins[0])
        elif nd["node"] == "quantity":
            u, a = nd["unit"], vals[p2i[f"{p}.expr"]]
            _req(a["type"] == "rat" and ins == [p2i[f"{p}.expr"]] and par == {"unit": u["canonical"], "dim": u["dim"]})
            fr = _parse_rat(a["num"], a["den"])
            if nd["is_temp_abs"]:
                _req(op == "make_temp_abs" and u["canonical"] in ("C", "F", "K") and fr * AFFINE[(u["canonical"], "K")][0] + AFFINE[(u["canonical"], "K")][1] >= 0)
                ev = {"type": "temp_abs", "num": str(fr.numerator), "den": str(fr.denominator), "scale": u["canonical"]}
            else:
                _req(op == "make_qty" and u["dim"] != [0, 0, 0, 0, 0])
                ev, scs[sid] = {"type": "qty", "num": str(fr.numerator), "den": str(fr.denominator), "unit": u["canonical"], "dim": u["dim"]}, uinfo[(u["span"][0], u["span"][1], u["canonical"])][1]
        elif nd["node"] == "convert":
            a, u = vals[p2i[f"{p}.value"]], nd["target_unit"]
            _req(ins == [p2i[f"{p}.value"]])
            if nd["is_temp_abs"]:
                _req(op == "unit_convert_affine" and a["type"] == "temp_abs" and u["canonical"] in ("C", "F", "K"))
                sf, of = AFFINE[(a["scale"], u["canonical"])]
                _req(par == {"src_scale": a["scale"], "dst_scale": u["canonical"], "scale_num": str(sf.numerator), "scale_den": str(sf.denominator), "offset_num": str(of.numerator), "offset_den": str(of.denominator)})
                fr = _parse_rat(a["num"], a["den"])
                ov = fr * sf + of
                _req(fr * AFFINE[(a["scale"], "K")][0] + AFFINE[(a["scale"], "K")][1] >= 0 and _bits_ok(ov) and ov * AFFINE[(u["canonical"], "K")][0] + AFFINE[(u["canonical"], "K")][1] >= 0)
                ev = {"type": "temp_abs", "num": str(ov.numerator), "den": str(ov.denominator), "scale": u["canonical"]}
            else:
                _req(op == "unit_convert_linear" and a["type"] == "qty" and a["dim"] == u["dim"])
                ds = uinfo[(u["span"][0], u["span"][1], u["canonical"])][1]
                fac, ov = scs[ins[0]] / ds, _parse_rat(a["num"], a["den"]) * (scs[ins[0]] / ds)
                _req(_bits_ok(fac) and _bits_ok(ov) and par == {"src_unit": a["unit"], "dst_unit": u["canonical"], "dim": u["dim"], "factor_num": str(fac.numerator), "factor_den": str(fac.denominator)})
                ev, scs[sid] = {"type": "qty", "num": str(ov.numerator), "den": str(ov.denominator), "unit": u["canonical"], "dim": u["dim"]}, ds
        elif nd["node"] == "binary":
            _req(op == nd["op"] and ins == [p2i[f"{p}.left"], p2i[f"{p}.right"]] and par == {})
            la, ra = vals[ins[0]], vals[ins[1]]
            _req(p not in word_ops or (la["type"] == "rat" and ra["type"] == "rat"))
            lv, rv = _parse_rat(la["num"], la["den"]), _parse_rat(ra["num"], ra["den"])
            if op in ("add", "sub"):
                s = 1 if op == "add" else -1
                if la["type"] == "rat" and ra["type"] == "rat":
                    ov = lv + s * rv
                    _req(_bits_ok(ov))
                    ev = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
                elif la["type"] == "qty" and ra["type"] == "qty" and la["dim"] == ra["dim"] and (la["unit"] == ra["unit"] or p in in_c):
                    ov = (lv + s * rv) if la["unit"] == ra["unit"] else (lv * scs[ins[0]] + s * rv * scs[ins[1]])
                    _req(_bits_ok(ov))
                    u_o, sc_o = (la["unit"], scs[ins[0]]) if la["unit"] == ra["unit"] else (_coherent_si(la["dim"]), Fraction(1))
                    ev, scs[sid] = {"type": "qty", "num": str(ov.numerator), "den": str(ov.denominator), "unit": u_o, "dim": la["dim"]}, sc_o
                elif op == "sub" and la["type"] == "temp_abs" and ra["type"] == "temp_abs" and (la["scale"] == ra["scale"] or p in in_c):
                    ov = (lv - rv) if la["scale"] == ra["scale"] else ((lv * AFFINE[(la["scale"], "K")][0] + AFFINE[(la["scale"], "K")][1]) - (rv * AFFINE[(ra["scale"], "K")][0] + AFFINE[(ra["scale"], "K")][1]))
                    _req(_bits_ok(ov))
                    du = "delta_" + (la["scale"] if la["scale"] == ra["scale"] else "K")
                    ev, scs[sid] = {"type": "qty", "num": str(ov.numerator), "den": str(ov.denominator), "unit": du, "dim": [0, 0, 0, 1, 0]}, UNITS[du][2]
                else:
                    _req((la["type"] == "temp_abs" and ra["type"] == "qty" and ra["unit"] == "delta_" + la["scale"]) or (op == "add" and la["type"] == "qty" and ra["type"] == "temp_abs" and la["unit"] == "delta_" + ra["scale"]))
                    ts_k, ov = (la["scale"] if la["type"] == "temp_abs" else ra["scale"]), lv + s * rv
                    _req(_bits_ok(ov) and ov * AFFINE[(ts_k, "K")][0] + AFFINE[(ts_k, "K")][1] >= 0)
                    ev = {"type": "temp_abs", "num": str(ov.numerator), "den": str(ov.denominator), "scale": ts_k}
            elif op in ("mul", "div"):
                _req(op == "mul" or rv != 0)
                if la["type"] == "rat" and ra["type"] == "rat":
                    ov = lv * rv if op == "mul" else lv / rv
                    _req(_bits_ok(ov))
                    ev = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
                elif la["type"] == "qty" and ra["type"] == "rat":
                    ov = lv * rv if op == "mul" else lv / rv
                    _req(_bits_ok(ov))
                    ev, scs[sid] = dict(la, num=str(ov.numerator), den=str(ov.denominator)), scs[ins[0]]
                elif la["type"] == "rat" and ra["type"] == "qty":
                    ov, dm = (lv * rv if op == "mul" else lv / (rv * scs[ins[1]])), (ra["dim"] if op == "mul" else [-x for x in ra["dim"]])
                    _req(_bits_ok(ov))
                    ev, scs[sid] = {"type": "qty", "num": str(ov.numerator), "den": str(ov.denominator), "unit": ra["unit"] if op == "mul" else _coherent_si(dm), "dim": dm}, (scs[ins[1]] if op == "mul" else Fraction(1))
                else:
                    _req(la["type"] == "qty" and ra["type"] == "qty")
                    dm = [x + y if op == "mul" else x - y for x, y in zip(la["dim"], ra["dim"])]
                    _req(all(abs(x) <= MAX_DIM_EXP for x in dm))
                    if dm == [0, 0, 0, 0, 0]:
                        ov = (lv * scs[ins[0]]) * (rv * scs[ins[1]]) if op == "mul" else (lv * scs[ins[0]]) / (rv * scs[ins[1]])
                        _req(_bits_ok(ov))
                        ev = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
                    elif op == "div" and all(not (x and y) for x, y in zip(la["dim"], ra["dim"])) and not any(c in la["unit"] for c in "*/^") and not any(c in ra["unit"] for c in "*/^"):
                        ov, nsc = lv / rv, scs[ins[0]] / scs[ins[1]]
                        _req(_bits_ok(ov) and _bits_ok(nsc))
                        ev, scs[sid] = {"type": "qty", "num": str(ov.numerator), "den": str(ov.denominator), "unit": f"{la['unit']}/{ra['unit']}", "dim": dm}, nsc
                    else:
                        ov = (lv * scs[ins[0]]) * (rv * scs[ins[1]]) if op == "mul" else (lv * scs[ins[0]]) / (rv * scs[ins[1]])
                        _req(_bits_ok(ov))
                        ev, scs[sid] = {"type": "qty", "num": str(ov.numerator), "den": str(ov.denominator), "unit": _coherent_si(dm), "dim": dm}, Fraction(1)
            elif op == "mod":
                _req(la["type"] == "rat" and ra["type"] == "rat" and lv.denominator == 1 and rv.denominator == 1 and lv >= 0 and rv > 0)
                ev = {"type": "rat", "num": str(lv.numerator % rv.numerator), "den": "1"}
            else:
                _req(ra["type"] == "rat" and rv.denominator == 1 and abs(rv.numerator) <= MAX_EXPONENT_ABS)
                k = rv.numerator
                if la["type"] == "rat":
                    _req(not (lv == 0 and k <= 0))
                    ov = _pow_ok(lv, k)
                    ev = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
                else:
                    _req(la["type"] == "qty" and abs(k) <= MAX_DIM_EXP and all(abs(x * k) <= MAX_DIM_EXP for x in la["dim"]))
                    if k == 0:
                        _req(lv != 0)
                        ev = {"type": "rat", "num": "1", "den": "1"}
                    elif k == 1:
                        ev, scs[sid] = dict(la), scs[ins[0]]
                    else:
                        vsi = lv * scs[ins[0]]
                        _req(not (lv == 0 and k < 0) and _bits_ok(vsi))
                        ov, dm = _pow_ok(vsi, k), [x * k for x in la["dim"]]
                        ev, scs[sid] = {"type": "qty", "num": str(ov.numerator), "den": str(ov.denominator), "unit": _coherent_si(dm), "dim": dm}, Fraction(1)
        elif nd["node"] == "func":
            fn = nd["name"]
            _req(op == f"func_{fn}" and ins == [p2i[f"{p}.args[{j}]"] for j in range(len(nd["args"]))] and par == {} and all(vals[s]["type"] == "rat" for s in ins))
            av = [_parse_rat(vals[s]["num"], vals[s]["den"]) for s in ins]
            if fn == "sqrt":
                _req(av[0] >= 0 and isqrt(av[0].numerator) ** 2 == av[0].numerator and isqrt(av[0].denominator) ** 2 == av[0].denominator)
                ov = Fraction(isqrt(av[0].numerator), isqrt(av[0].denominator))
            else:
                ov = {"abs": lambda x: abs(x[0]), "min": min, "max": max, "floor": lambda x: Fraction(x[0].numerator // x[0].denominator), "ceil": lambda x: Fraction(-((-x[0].numerator) // x[0].denominator))}[fn](av)
            ev = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
        elif nd["node"] == "percent_op":
            po = nd["op"]
            _req(op == f"pct_{'what' if po == 'what_pct' else po}" and ins == [p2i[f"{p}.left"], p2i[f"{p}.right"]] and par == {})
            la, ra = vals[ins[0]], vals[ins[1]]
            lv, rv = _parse_rat(la["num"], la["den"]), _parse_rat(ra["num"], ra["den"])
            if po == "what_pct":
                _req(rv != 0 and ((la["type"] == "rat" and ra["type"] == "rat") or (la["type"] == "qty" and ra["type"] == "qty" and la["dim"] == ra["dim"])))
                ov = ((lv / rv) if la["type"] == "rat" else ((lv * scs[ins[0]]) / (rv * scs[ins[1]]))) * 100
                _req(_bits_ok(ov))
                ev = {"type": "rat", "num": str(ov.numerator), "den": str(ov.denominator)}
            else:
                _req(la["type"] in ("rat", "qty") and ra["type"] == "rat")
                ov = lv * (rv if po == "of" else (1 + rv if po == "inc" else 1 - rv))
                _req(_bits_ok(ov))
                ev, scs[sid] = dict(la, num=str(ov.numerator), den=str(ov.denominator)), scs.get(ins[0])
        elif nd["node"] == "date_offset":
            _req(op == "date_offset" and ins == [p2i[f"{p}.base_date"], p2i[f"{p}.delta"]] and par == {"unit": nd["unit"], "sign": nd["sign"]})
            dn = _parse_rat(vals[ins[1]]["num"], vals[ins[1]]["den"])
            dt = dn.numerator * (7 if nd["unit"] == "weeks" else 1)
            oo = date.fromisoformat(vals[ins[0]]["iso"]).toordinal() + nd["sign"] * dt
            _req(dn.denominator == 1 and dt <= MAX_DATE_DELTA_DAYS and 1 <= oo <= 3_652_059)
            ev = {"type": "date", "iso": date.fromordinal(oo).isoformat()}
        elif nd["node"] == "date_diff":
            _req(op == "date_diff" and ins == [p2i[f"{p}.left_date"], p2i[f"{p}.right_date"]] and par == {"mode": nd["mode"]})
            o1, o2 = date.fromisoformat(vals[ins[0]]["iso"]).toordinal(), date.fromisoformat(vals[ins[1]]["iso"]).toordinal()
            lo_o, hi_o = (o1, o2) if o1 <= o2 else (o2, o1)
            fw, rem = divmod(hi_o - lo_o, 7)
            ev = {"type": "days", "count": str(hi_o - lo_o if nd["mode"] == "abs" else fw * 5 + sum(1 for k in range(rem) if ((lo_o - 1) % 7 + k) % 7 < 5))}
        elif nd["node"] == "weekday":
            _req(op == "weekday" and ins == [p2i[f"{p}.date"]] and par == {})
            ev = {"type": "weekday", "name": WEEKDAYS[(date.fromisoformat(vals[ins[0]]["iso"]).toordinal() - 1) % 7]}
        else:
            bs = [p2i[f"{p}.bindings[{j}]"] for j in range(len(nd["bindings"]))]
            _req(nd["node"] == "let_seq" and op == "seq_return" and ins == [p2i[f"{p}.body"]] and par == {"binding_steps": bs} and all(used[x] >= 1 for x in bs))
            ev, scs[sid] = vals[ins[0]], scs.get(ins[0])
        _req(_eq(out, ev))
        vals[sid] = ev
    return vals[f"s{len(steps) - 1}"]

def verify_certificate(question: str, certificate: dict, answer: str) -> bool:
    try:
        _stage1_ok(question, certificate, answer)
        toks, uinfo, word_ops = _lex(question), {}, set()
        mod = _verify_derivation(certificate["ir"], certificate["query_kind"], toks, uinfo, word_ops)
        res = _replay(certificate["ir"], certificate["steps"], uinfo, word_ops)
        _req(_eq(certificate["result"], res))
        ir = certificate["ir"]
        rb = ir["body"] if ir["node"] == "let_seq" else ir
        hdp = _has_dec_pct(ir)
        st_d = "bare_number" if rb["node"] in ("convert", "date_diff") or (rb["node"] == "percent_op" and rb["op"] == "what_pct") else ("quantity" if res["type"] in ("qty", "temp_abs") else ("date_iso" if res["type"] == "date" else ("weekday" if res["type"] == "weekday" else "bare_number")))
        pd = True if (rb["node"] == "convert" or (rb["node"] == "percent_op" and rb["op"] == "what_pct")) else (False if rb["node"] == "date_diff" or res["type"] in ("date", "weekday") else hdp)
        fs = {"style": st_d, "prefer_decimal": pd, "force_decimal": False, "unit_display": (res["unit"] if res["type"] == "qty" else res["scale"]) if st_d == "quantity" else None, "rounding_mode": None, "rounding_places": None}
        if mod is not None:
            _req(res["type"] not in ("date", "weekday"))
            if mod[0] == "dec":
                fs["prefer_decimal"], fs["force_decimal"] = True, True
            elif mod[0] == "frac":
                fs["prefer_decimal"], fs["force_decimal"] = False, False
            elif mod[0] == "bin":
                _req(res["type"] == "rat")
                fs["style"], fs["prefer_decimal"], fs["force_decimal"], fs["unit_display"] = "binary", False, False, None
            else:
                fs["rounding_mode"], fs["rounding_places"] = mod[1], mod[2]
        _req(_eq(certificate["format_spec"], fs))
        if fs["style"] == "date_iso":
            exp = res["iso"]
        elif fs["style"] == "weekday":
            exp = res["name"]
        elif res["type"] == "days":
            exp = res["count"]
        else:
            ns = _fmt_rat(_parse_rat(res["num"], res["den"]), fs)
            exp = f"{ns} {fs['unit_display']}" if fs["style"] == "quantity" else ns
        return 1 <= len(exp) <= MAX_ANSWER_CHARS and exp == answer and exp == certificate["answer"]
    except Exception:
        return False
