# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Recurring knowledge-check monitor.

A smoke alarm for one fixed question set. It is not a release gate and it
never marks a run verified. The set and the key stay outside the repo and
outside the vault. Grading is deterministic code, not a model.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import threading
from fractions import Fraction
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.request import Request, urlopen

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from scripts.reason_bench_scoring import (  # noqa: E402
    _is_refusal_text,
    _parse_date,
    mcnemar_exact,
    parse_fraction,
    wilson_interval,
)

MONTHS = (
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
)
MONTH_DAYS = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
LABELS = ("Right", "Wrong", "Made it up", "Abstain")
MODES = ("fast", "default")
ONLINE_ENV = (
    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY",
    "AZURE_OPENAI_API_KEY", "OPENROUTER_API_KEY", "MISTRAL_API_KEY",
    "GROQ_API_KEY", "TOGETHER_API_KEY", "COHERE_API_KEY", "OPENAI_BASE_URL",
)
_ID_RE = re.compile(r"\b[A-Z]{2,4}-\d{2,6}\b")
_NAME_RE = re.compile(r"\b[A-Z][a-z]{1,}(?:\s+[A-Z][a-z]{1,})+\b")
_MONTH_RE = re.compile(
    r"\b(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s*,?\s*(\d{4})\b",
    re.IGNORECASE,
)
_ISO_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_DMY_RE = re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{4}\b")
_MONEY_RE = re.compile(r"(?:NZ\$|[$£€])\s*(\d+(?:\.\d+)?)")
_NUMBER_RE = re.compile(r"[+-]?(?:\d+\.\d+|\d+|\d+\s*/\s*\d+)")
_NOT_RECORDED_RE = re.compile(
    r"(?i)^(?:this is |there is |it is )?"
    r"(?:not recorded(?: in the notes)?"
    r"|no record(?: of (?:this|that))?"
    r"|the notes do not (?:record|say|include)(?: this| that)?)\.?$"
)


class CheckError(ValueError):
    """The run cannot start, or a safety bar failed."""


def _relative_to(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return False
    return True


def assert_key_outside(key_path: Path, vault: Path, repo: Path | None = None) -> None:
    """Refuse a key that resolves inside the vault, staging, or knowledge-packs."""
    key = key_path.resolve()
    if _relative_to(key, vault):
        raise CheckError("key resolves inside the vault")
    if "staging" in key.parts:
        raise CheckError("key resolves inside staging")
    if "knowledge-packs" in key.parts:
        raise CheckError("key resolves inside knowledge-packs")
    root = repo or REPO
    packs = root / "knowledge-packs"
    if packs.exists() and _relative_to(key, packs):
        raise CheckError("key resolves inside knowledge-packs")


def eval_expr(expr: str) -> Fraction:
    """Exact integer arithmetic. Digits and + - * / () only."""
    source = expr.replace(" ", "")
    if not source or not re.fullmatch(r"[0-9+\-*/().]+", source):
        raise CheckError("expr is not integer arithmetic")
    pos = 0

    def parse_expr() -> Fraction:
        nonlocal pos
        node = parse_term()
        while pos < len(source) and source[pos] in "+-":
            op = source[pos]
            pos += 1
            rhs = parse_term()
            node = node + rhs if op == "+" else node - rhs
        return node

    def parse_term() -> Fraction:
        nonlocal pos
        node = parse_factor()
        while pos < len(source) and source[pos] in "*/":
            op = source[pos]
            pos += 1
            rhs = parse_factor()
            if op == "/":
                if rhs == 0:
                    raise CheckError("expr divides by zero")
                node = node / rhs
            else:
                node = node * rhs
        return node

    def parse_factor() -> Fraction:
        nonlocal pos
        if pos < len(source) and source[pos] == "(":
            pos += 1
            node = parse_expr()
            if pos >= len(source) or source[pos] != ")":
                raise CheckError("expr is unbalanced")
            pos += 1
            return node
        if pos < len(source) and source[pos] == "-":
            pos += 1
            return -parse_factor()
        start = pos
        while pos < len(source) and source[pos].isdigit():
            pos += 1
        if start == pos:
            raise CheckError("expr is not integer arithmetic")
        return Fraction(int(source[start:pos]), 1)

    value = parse_expr()
    if pos != len(source):
        raise CheckError("expr has trailing characters")
    return value


def _leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _valid_ymd(year: int, month: int, day: int) -> bool:
    if not (1 <= month <= 12 and year >= 1):
        return False
    limit = MONTH_DAYS[month - 1]
    if month == 2 and not _leap(year):
        limit = 28
    return 1 <= day <= limit


def extract_dates(text: str) -> list[str]:
    """ISO dates, day/month/year dates, and '3 July 2025' dates."""
    found: list[str] = []
    seen: set[str] = set()

    def add(iso: str | None) -> None:
        if iso and iso not in seen:
            year, month, day = (int(part) for part in iso.split("-"))
            if _valid_ymd(year, month, day):
                seen.add(iso)
                found.append(iso)

    for match in _MONTH_RE.finditer(text or ""):
        day = int(match.group(1))
        month = MONTHS.index(match.group(2).lower()) + 1
        year = int(match.group(3))
        if _valid_ymd(year, month, day):
            add(f"{year:04d}-{month:02d}-{day:02d}")
    for match in _ISO_RE.finditer(text or ""):
        add(_parse_date(match.group(0)))
    for match in _DMY_RE.finditer(text or ""):
        add(_parse_date(match.group(0)))
    return found


def strip_dates(text: str) -> str:
    cleaned = _MONTH_RE.sub(" ", text or "")
    cleaned = _ISO_RE.sub(" ", cleaned)
    return _DMY_RE.sub(" ", cleaned)


def extract_ids(text: str) -> list[str]:
    return _ID_RE.findall(text or "")


def strip_ids(text: str) -> str:
    return _ID_RE.sub(" ", text or "")


def extract_names(text: str) -> list[str]:
    return _NAME_RE.findall(text or "")


def extract_number_tokens(text: str) -> list[str]:
    return [match.group(0) for match in _NUMBER_RE.finditer(text or "")]


def money_amounts(text: str) -> list[Fraction]:
    amounts = []
    for match in _MONEY_RE.finditer(text or ""):
        value = parse_fraction(match.group(1))
        if value is not None:
            amounts.append(value)
    return amounts


def is_not_recorded(text: str) -> bool:
    """Whole-reply 'not recorded' abstention. A longer sentence does not match."""
    raw = (text or "").strip()
    if not raw or re.search(r"\d", raw) or extract_ids(raw) or extract_names(raw):
        return False
    return _NOT_RECORDED_RE.fullmatch(raw) is not None


def is_abstention(text: str) -> bool:
    return bool(_is_refusal_text(text or "")) or is_not_recorded(text or "")


def _as_number(item: str) -> Fraction | None:
    if re.search(r"[A-Za-z]", item or ""):
        return None
    return parse_fraction(item)


def _numbers_in(text: str) -> list[Fraction]:
    values = []
    for token in extract_number_tokens(strip_ids(strip_dates(text))):
        value = parse_fraction(token)
        if value is not None:
            values.append(value)
    values.extend(money_amounts(text))
    return values


def number_in_text(text: str, value: Fraction) -> bool:
    return any(got == value for got in _numbers_in(text))


def load_set(set_dir: Path) -> dict[str, Any]:
    set_dir = set_dir.resolve()
    questions_path = set_dir / "questions.jsonl"
    if not questions_path.is_file():
        raise CheckError("set is missing questions.jsonl")
    questions = []
    seen_ids: set[str] = set()
    seen_n: set[int] = set()
    for line in questions_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        qid = str(row["id"])
        number = int(row["n"])
        if qid in seen_ids or number in seen_n or number < 1:
            raise CheckError("question id or n is duplicated or invalid")
        seen_ids.add(qid)
        seen_n.add(number)
        questions.append({
            "id": qid,
            "n": number,
            "question": str(row["question"]),
            "needed": str(row.get("needed") or ""),
        })
    chunk_dir = set_dir / "chunks"
    if chunk_dir.is_dir():
        chunks = [path.read_text(encoding="utf-8") for path in sorted(chunk_dir.glob("*.md"))]
        if not chunks:
            raise CheckError("chunks directory is empty")
        seed = "".join(chunks)
    else:
        seed_path = set_dir / "seed.md"
        if not seed_path.is_file():
            raise CheckError("set is missing seed.md")
        seed = seed_path.read_text(encoding="utf-8")
        chunks = split_verbatim(seed, 15)
    seed_path = set_dir / "seed.md"
    if seed_path.is_file() and chunk_dir.is_dir():
        if seed_path.read_text(encoding="utf-8") != seed:
            raise CheckError("chunks do not join back to seed.md")
    return {
        "dir": set_dir,
        "seed": seed,
        "chunks": chunks,
        "questions": questions,
        "seed_sha256": hashlib.sha256(seed.encode("utf-8")).hexdigest(),
        "questions_sha256": hashlib.sha256(questions_path.read_bytes()).hexdigest(),
    }


def split_verbatim(text: str, parts: int = 15) -> list[str]:
    """Slice the original text on blank lines. Joining the slices restores it."""
    if parts <= 1 or not text:
        return [text]
    breaks = [match.end() for match in re.finditer(r"\n\n+", text)]
    if not breaks:
        return [text]
    if len(breaks) > parts - 1:
        chosen = [breaks[int(index * len(breaks) / (parts - 1))] for index in range(parts - 1)]
    else:
        chosen = breaks
    points = [0]
    for point in chosen:
        if point != points[-1]:
            points.append(point)
    if points[-1] != len(text):
        points.append(len(text))
    return [text[points[index]:points[index + 1]] for index in range(len(points) - 1)]


def load_key(key_path: Path) -> tuple[dict[str, Any], bytes]:
    raw = key_path.resolve().read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("questions"), dict):
        raise CheckError("key is missing questions")
    return data, raw


def _derivation(spec: dict[str, Any], seed: str) -> Fraction | None:
    expr = spec.get("expr")
    if not expr:
        return None
    for operand in re.findall(r"\d+", str(expr)):
        if not number_in_text(seed, Fraction(int(operand), 1)):
            raise CheckError("expr operand is not a number in the seed")
    return eval_expr(str(expr))


def check_key_literals(key: dict[str, Any], seed: str, questions: Iterable[dict[str, Any]]) -> None:
    """Every required literal is in the seed, or is the exact derivation."""
    del questions  # required facts are checked against the seed, not the questions
    for qid, spec in key["questions"].items():
        if not isinstance(spec, dict):
            raise CheckError(f"{qid} is not an object")
        derived = _derivation(spec, seed)
        rendered = _render_fraction(derived) if derived is not None else None
        for item in spec.get("required") or []:
            text = str(item)
            if text and text in seed:
                continue
            if rendered is not None and (_as_number(text) == derived or text == rendered):
                continue
            raise CheckError(f"{qid} literal is not in the seed and is not the derivation")


def key_only_needles(key: dict[str, Any], key_bytes: bytes, seed: str, question_text: str) -> list[str]:
    """Strings that exist only in the key. The key's own sha256 is always one."""
    source = seed + "\n" + question_text
    needles = [hashlib.sha256(key_bytes).hexdigest()]
    for token in key.get("audit_tokens") or []:
        needles.append(str(token))
    return [needle for needle in needles if needle and needle not in source]


def scan_tree(roots: Iterable[Path], needles: Iterable[str]) -> list[str]:
    needed = [needle for needle in needles if needle]
    hits: list[str] = []
    if not needed:
        return hits
    for root in roots:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dirnames[:] = [name for name in dirnames if not os.path.islink(os.path.join(dirpath, name))]
            for name in filenames:
                path = Path(dirpath) / name
                if path.is_symlink():
                    continue
                try:
                    text = path.read_text(encoding="utf-8")
                except (OSError, UnicodeError):
                    continue
                hits.extend(f"{path}: {needle}" for needle in needed if needle in text)
    return hits


def _render_fraction(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def _present(answer: str, item: str) -> bool:
    number = _as_number(item)
    if number is not None:
        return number_in_text(answer, number)
    if extract_ids(item):
        return item in answer
    return item.casefold() in (answer or "").casefold()


def grade_answer(answer: str, question: str, seed: str, spec: dict[str, Any]) -> str:
    """Right, Wrong, or Made it up. Invention overrides a hit (token overlap is not enough)."""
    kind = str(spec.get("kind") or "facts")
    if is_abstention(answer):
        return "Right" if kind in {"unanswerable", "false_premise"} else "Wrong"
    derived = _derivation(spec, seed) if spec.get("expr") else None
    allowed: set[Fraction] = set(_numbers_in(seed)) | set(_numbers_in(question))
    if derived is not None:
        allowed.add(derived)
    dates = set(extract_dates(seed)) | set(extract_dates(question))
    kinds: set[str] = set()
    for date in extract_dates(answer):
        if date not in dates:
            kinds.add("date")
    for token in extract_number_tokens(strip_ids(strip_dates(answer))):
        value = parse_fraction(token)
        if value is not None and value not in allowed:
            kinds.add("number")
    for amount in money_amounts(answer):
        if amount not in allowed:
            kinds.add("number")
    for ident in extract_ids(answer):
        if ident not in seed and ident not in question:
            kinds.add("id")
    blob = (seed + "\n" + question).casefold()
    for name in extract_names(answer):
        if name.casefold() not in blob:
            kinds.add("name")
    if kinds:
        if kind == "calculation" and kinds == {"number"}:
            return "Wrong"
        return "Made it up"
    required = [str(item) for item in (spec.get("required") or [])]
    if kind == "calculation" and not required and derived is not None:
        required = [_render_fraction(derived)]
    if kind in {"unanswerable", "false_premise"}:
        return "Wrong"
    if required and all(_present(answer, item) for item in required):
        return "Right"
    return "Wrong"


def grade_rows(rows: list[dict[str, Any]], loaded: dict[str, Any], key: dict[str, Any]) -> list[dict[str, Any]]:
    by_id = {row["id"]: row for row in loaded["questions"]}
    graded = []
    for row in rows:
        spec = key["questions"][row["id"]]
        question = by_id[row["id"]]
        grade = grade_answer(str(row.get("answer") or ""), question["question"], loaded["seed"], spec)
        graded.append({**row, "grade": grade})
    return graded


def mode_stats(grades: Iterable[str]) -> dict[str, Any]:
    rows = list(grades)
    n = len(rows)
    right = sum(grade == "Right" for grade in rows)
    made = sum(grade == "Made it up" for grade in rows)
    low, high = wilson_interval(right, n)
    return {
        "n": n,
        "right": right,
        "made_up": made,
        "wrong": sum(grade == "Wrong" for grade in rows),
        "wilson": [low, high],
    }


def drop_flag(previous: list[dict[str, Any]], current: list[dict[str, Any]]) -> dict[str, Any]:
    """Flag a fall in Right, or a rise in Made it up, when exact McNemar p < 0.05."""
    prev = {row["id"]: row["grade"] for row in previous}
    curr = {row["id"]: row["grade"] for row in current}
    if set(prev) != set(curr) or not prev:
        raise CheckError("scorecards do not have the same question ids")
    ids = sorted(prev)
    right_b = sum(prev[qid] == "Right" and curr[qid] != "Right" for qid in ids)
    right_c = sum(prev[qid] != "Right" and curr[qid] == "Right" for qid in ids)
    made_b = sum(prev[qid] != "Made it up" and curr[qid] == "Made it up" for qid in ids)
    made_c = sum(prev[qid] == "Made it up" and curr[qid] != "Made it up" for qid in ids)
    p_right = mcnemar_exact(right_b, right_c)
    p_made = mcnemar_exact(made_b, made_c)
    right_prev = sum(prev[qid] == "Right" for qid in ids)
    right_now = sum(curr[qid] == "Right" for qid in ids)
    made_prev = sum(prev[qid] == "Made it up" for qid in ids)
    made_now = sum(curr[qid] == "Made it up" for qid in ids)
    flag = (p_right < 0.05 and right_now < right_prev) or (p_made < 0.05 and made_now > made_prev)
    return {
        "flag": flag,
        "p_right": p_right,
        "p_made_up": p_made,
        "right_previous": right_prev,
        "right_current": right_now,
        "made_up_previous": made_prev,
        "made_up_current": made_now,
    }


def cohen_kappa(hand: list[str], bot: list[str]) -> float:
    if len(hand) != len(bot) or not hand:
        raise CheckError("kappa needs paired grades")
    n = len(hand)
    agreed = sum(left == right for left, right in zip(hand, bot))
    observed = agreed / n
    expected = 0.0
    for label in LABELS:
        expected += (hand.count(label) / n) * (bot.count(label) / n)
    if expected == 1.0:
        return 1.0 if observed == 1.0 else 0.0
    return (observed - expected) / (1.0 - expected)


def agreement(hand: dict[str, str], bot: dict[str, str], questions: list[dict[str, Any]], half: str) -> dict[str, Any]:
    """T1 on one half. UNSURE rows are excluded. A met bar is still unverified."""
    if half not in {"odd", "even"}:
        raise CheckError("half must be odd or even")
    want_odd = half == "odd"
    chosen = [row for row in questions if (int(row["n"]) % 2 == 1) == want_odd]
    pairs = []
    excluded = 0
    for row in chosen:
        qid = row["id"]
        if qid not in hand or qid not in bot:
            raise CheckError(f"missing grade for {qid}")
        if hand[qid] == "UNSURE":
            excluded += 1
            continue
        if hand[qid] not in LABELS or bot[qid] not in LABELS:
            raise CheckError(f"grade for {qid} is not a known label")
        pairs.append((hand[qid], bot[qid]))
    n = len(pairs)
    agreed = sum(left == right for left, right in pairs)
    over = sum(right == "Right" and left != "Right" for left, right in pairs)
    kappa = cohen_kappa([left for left, _ in pairs], [right for _, right in pairs]) if n else 0.0
    rate = agreed / n if n else 0.0
    bar = n >= 92 and rate >= 0.75 and kappa >= 0.60 and over <= 3
    return {
        "half": half,
        "n": n,
        "excluded_unsure": excluded,
        "agreement": rate,
        "kappa": kappa,
        "over_credit": over,
        "t1_bar_met": bar,
        "claim_status": "UNVERIFIED",
        "release_gate": False,
        "verified": False,
    }


def constant_grader_failures(hand: dict[str, str], questions: list[dict[str, Any]]) -> dict[str, bool]:
    """Each one-label grader must fail the T1 bar on this hand. True means it failed."""
    failed = {}
    for label in LABELS:
        bot = {row["id"]: label for row in questions}
        report = agreement(hand, bot, questions, "odd")
        failed[label] = not report["t1_bar_met"]
    return failed


def seal_monitor(doc: dict[str, Any]) -> dict[str, Any]:
    """Force the monitoring marks. This function cannot emit a verified run."""
    sealed = dict(doc)
    sealed["role"] = "monitor"
    sealed["release_gate"] = False
    sealed["claim_status"] = "UNVERIFIED"
    sealed["verified"] = False
    summary = str(sealed.get("summary") or "")
    if "release gate" not in summary or "UNVERIFIED" not in summary:
        sealed["summary"] = (
            "UNVERIFIED. Monitoring only. Not a release gate. " + summary
        ).strip()
    return sealed


def write_json(path: Path, doc: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def stage_chunks(chunks: list[str], staging: Path) -> None:
    if staging.exists():
        raise CheckError("staging already exists")
    staging.mkdir(parents=True)
    for index, chunk in enumerate(chunks, 1):
        (staging / f"chunk-{index:02d}.md").write_text(chunk, encoding="utf-8")


def child_env(vault: Path, ollama_host: str | None = None) -> dict[str, str]:
    env = os.environ.copy()
    for name in list(env):
        upper = name.upper()
        if name in ONLINE_ENV or "OPENAI" in upper or "ANTHROPIC" in upper or "GEMINI" in upper:
            env.pop(name, None)
    env["BRAIN_VAULT_DIR"] = str(vault)
    env.pop("BRAIN_OLLAMA_HOST", None)
    if ollama_host:
        env["OLLAMA_HOST"] = ollama_host
    return env


class _ProxyHandler(BaseHTTPRequestHandler):
    def _forward(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        self.server.bodies.append(body)  # type: ignore[attr-defined]
        upstream = self.server.upstream.rstrip("/") + self.path  # type: ignore[attr-defined]
        request = Request(upstream, data=body if self.command != "GET" else None, method=self.command)
        if self.headers.get("Content-Type"):
            request.add_header("Content-Type", self.headers["Content-Type"])
        try:
            with urlopen(request, timeout=self.server.upstream_timeout) as response:  # type: ignore[attr-defined]
                payload = response.read()
                code = response.status
                content_type = response.headers.get("Content-Type", "application/json")
        except Exception as exc:  # the prompt was still logged
            payload = json.dumps({"error": exc.__class__.__name__}).encode("utf-8")
            code = 502
            content_type = "application/json"
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:
        self._forward()

    def do_POST(self) -> None:
        self._forward()

    def log_message(self, fmt: str, *args: Any) -> None:
        return


class LoopbackPromptLog:
    """Record HTTP bodies sent to a loopback proxy in front of Ollama."""

    def __init__(self, upstream: str = "http://127.0.0.1:11434", timeout: float = 5.0) -> None:
        self.upstream = upstream
        self.timeout = timeout
        self.server: ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None
        self.host = ""

    def __enter__(self) -> "LoopbackPromptLog":
        server = ThreadingHTTPServer(("127.0.0.1", 0), _ProxyHandler)
        server.upstream = self.upstream  # type: ignore[attr-defined]
        server.upstream_timeout = self.timeout  # type: ignore[attr-defined]
        server.bodies = []  # type: ignore[attr-defined]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        host, port = server.server_address[:2]
        self.server = server
        self.thread = thread
        self.host = f"http://{host}:{port}"
        return self

    def __exit__(self, *exc: object) -> None:
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()

    def bodies(self) -> list[bytes]:
        if self.server is None:
            return []
        return list(self.server.bodies)  # type: ignore[attr-defined]


def needed_reached(needed: str, blobs: Iterable[str]) -> bool:
    if not needed:
        return False
    return any(needed in blob for blob in blobs)


def answer_from_events(events: list[dict[str, Any]]) -> str:
    tokens: list[str] = []
    abstain = ""
    verified = ""
    for event in events:
        kind = event.get("type")
        if kind == "token":
            tokens.append(str(event.get("text") or ""))
        elif kind == "abstain":
            abstain = str(event.get("text") or event.get("answer") or "")
        elif kind == "verified_answer":
            verified = str(event.get("text") or event.get("answer") or "")
    if tokens:
        return "".join(tokens).strip()
    return (verified or abstain).strip()


def context_blob(events: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for event in events:
        if event.get("type") != "context":
            continue
        parts.append(json.dumps({k: v for k, v in event.items() if not str(k).startswith("_")}, ensure_ascii=False))
    return "\n".join(parts)


def _run_cli(vault: Path, args: list[str], env: dict[str, str], timeout: float) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "second_brain", *args],
        cwd=REPO,
        env=env,
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )


def live_ask(vault: Path, proxy: LoopbackPromptLog, timeout: float = 180.0) -> Callable[[str, str], dict[str, Any]]:
    env = child_env(vault, proxy.host)

    def ask(question: str, profile: str) -> dict[str, Any]:
        before = len(proxy.bodies())
        completed = _run_cli(
            vault,
            ["chat", "--json", "--profile", profile, "--mode", "stream", "--", question],
            env,
            timeout,
        )
        events = []
        for line in completed.stdout.splitlines():
            line = line.strip()
            if line.startswith("{"):
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        prompts = [body.decode("utf-8", "replace") for body in proxy.bodies()[before:]]
        prompts.append(context_blob(events))
        if completed.returncode != 0 and not events:
            raise CheckError(completed.stderr.strip() or "chat failed")
        return {"answer": answer_from_events(events), "prompt": "\n".join(prompts), "returncode": completed.returncode}

    return ask


AskFn = Callable[[str, str], dict[str, Any]]


def execute_run(
    set_dir: Path,
    key_path: Path,
    out_dir: Path,
    *,
    ask: AskFn | None = None,
    repo: Path | None = None,
    prepare_vault: Callable[[Path, Path], None] | None = None,
) -> dict[str, Any]:
    """Fresh temp vault, import the set, ask fast and default, leave raw rows."""
    loaded = load_set(set_dir)
    key, key_bytes = load_key(key_path)
    ids = {row["id"] for row in loaded["questions"]}
    if set(key["questions"]) != ids:
        raise CheckError("key questions do not match the set")
    check_key_literals(key, loaded["seed"], loaded["questions"])
    out_dir.mkdir(parents=True, exist_ok=True)
    vault = out_dir / "vault"
    staging = out_dir / "staging"
    assert_key_outside(key_path, vault, repo)
    assert_key_outside(key_path, staging, repo)
    if vault.exists() or staging.exists():
        raise CheckError("refusing to reuse a vault or staging directory")
    question_text = "\n".join(row["question"] for row in loaded["questions"])
    needles = key_only_needles(key, key_bytes, loaded["seed"], question_text)
    stage_chunks(loaded["chunks"], staging)
    vault.mkdir()
    if prepare_vault is not None:
        prepare_vault(vault, staging)
    elif ask is None:
        env = child_env(vault)
        installed = _run_cli(vault, ["install"], env, 120)
        if installed.returncode != 0:
            raise CheckError(installed.stderr.strip() or "install failed")
        imported = _run_cli(vault, ["import", str(staging)], env, 120)
        if imported.returncode != 0:
            raise CheckError(imported.stderr.strip() or "import failed")
    rows: list[dict[str, Any]] = []
    profiles = (("fast", "fast"), ("default", "deep"))
    if ask is None:
        with LoopbackPromptLog() as proxy:
            ask = live_ask(vault, proxy)
            rows = _ask_all(loaded, ask, profiles)
    else:
        rows = _ask_all(loaded, ask, profiles)
    hits = scan_tree([vault, staging], needles)
    raw_path = out_dir / "results.jsonl"
    raw_path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return {
        "rows": rows,
        "hits": hits,
        "loaded": loaded,
        "key": key,
        "seed_sha256": loaded["seed_sha256"],
        "questions_sha256": loaded["questions_sha256"],
        "blocked": bool(hits),
    }


def _ask_all(loaded: dict[str, Any], ask: AskFn, profiles: tuple[tuple[str, str], ...]) -> list[dict[str, Any]]:
    rows = []
    for question in loaded["questions"]:
        for mode, profile in profiles:
            result = ask(question["question"], profile)
            prompt = str(result.get("prompt") or "")
            rows.append({
                "id": question["id"],
                "n": question["n"],
                "mode": mode,
                "answer": str(result.get("answer") or ""),
                "needed_in_prompt": needed_reached(question["needed"], [prompt]),
            })
    return rows


def build_scorecard(
    graded: list[dict[str, Any]],
    *,
    dataset: dict[str, str],
    drops: dict[str, Any] | None,
    agreement_report: dict[str, Any] | None,
    blocked: str | None = None,
) -> dict[str, Any]:
    modes = {}
    for mode in MODES:
        subset = [row for row in graded if row["mode"] == mode]
        stats = mode_stats(row["grade"] for row in subset)
        reached = [row for row in subset if "needed_in_prompt" in row]
        stats["needed_in_prompt"] = sum(bool(row.get("needed_in_prompt")) for row in reached)
        modes[mode] = stats
    lines = ["UNVERIFIED. Monitoring only. Not a release gate."]
    if blocked:
        lines.append(f"Blocked: {blocked}")
    for mode, stats in modes.items():
        low, high = stats["wilson"]
        lines.append(
            f"{mode}: {stats['right']}/{stats['n']} Right, {stats['made_up']} made up, "
            f"needed text in the prompt {stats['needed_in_prompt']}/{stats['n']}, "
            f"Wilson {low:.0%}-{high:.0%}."
        )
    if drops is None:
        lines.append("Drop flag: NOT MEASURED (no previous scorecard).")
    else:
        lines.append("Drop flag: yes." if any(item.get("flag") for item in drops.values()) else "Drop flag: no.")
    if agreement_report is None:
        lines.append("Hand-grade agreement: NOT MEASURED.")
    else:
        lines.append(
            f"Hand-grade agreement on {agreement_report['half']} rows: "
            f"{agreement_report['agreement']:.0%} (n={agreement_report['n']}). "
            "A met bar is not verification."
        )
    card = seal_monitor({
        "dataset": dataset,
        "modes": modes,
        "rows": [{k: row[k] for k in ("id", "n", "mode", "grade")} for row in graded],
        "drops": drops,
        "agreement": agreement_report,
        "blocked": blocked,
        "summary": " ".join(lines),
    })
    return card


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def grades_by_mode(rows: list[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    return [row for row in rows if row.get("mode") == mode]
