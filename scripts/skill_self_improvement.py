# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""How the brain improves its own skills.

Three productive successes (a success that recalled something) can mark a skill
reusable. An empty recall does not count, so the skill stays ``agent_trial``.
A generic how-to can become reusable and still never auto-runs. An agent note
needs an operational rule or two concrete details. Owner-signed atoms are not
rewritten by this path.
"""

from __future__ import annotations

if __name__ == "__main__" and not __package__:
    import runpy as _sb_runpy
    import sys as _sb_sys
    from pathlib import Path as _sb_Path

    _sb_repo = _sb_Path(__file__).resolve().parents[1]
    _sb_here = _sb_Path(__file__).resolve().parent
    if _sb_Path(_sb_sys.path[0]).resolve() == _sb_here:
        _sb_sys.path[0] = str(_sb_repo)
    elif str(_sb_repo) not in _sb_sys.path:
        _sb_sys.path.insert(0, str(_sb_repo))
    _sb_runpy.run_module("scripts." + _sb_Path(__file__).stem, run_name="__main__")
    raise SystemExit(0)


import hashlib
import json
import os
from pathlib import Path
import re

from scripts.config import _is_reparse_or_link, safe_file_in_dir
from scripts.memory_format import split_frontmatter
from scripts.memory_review import parse_frontmatter_values

PRODUCTIVE_SUCCESSES_FOR_REUSE = 3
_SKILL_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")
_OWNER_ATTESTATIONS = frozenset(
    {"owner_ed25519_grant", "owner_bearer_token", "dashboard_password_session"}
)
_HOWTO = re.compile(
    r"(?i)\b(?:how[\s-]?to|howto|guide to|tips for|best practices?|step-by-step(?:\s+guide)?)\b"
)
_CONDITION = re.compile(r"(?i)\b(?:when|if|after|before|unless|once|while)\b")
_ACTION = re.compile(
    r"(?i)\b(?:run|write|set|call|open|stop|start|copy|move|create|invoke|execute|use|sync|restart|apply)\b"
)
_PATH = re.compile(r"(?:[A-Za-z0-9_.-]+[/\\])+[A-Za-z0-9_.-]+")
_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_CODE = re.compile(r"\b[A-Z][A-Z0-9]{0,7}-\d{1,6}\b")
_FLAG = re.compile(r"--[A-Za-z0-9][A-Za-z0-9-]{1,}")
_TICK = re.compile(r"`[^`]{2,80}`")
_QTY = re.compile(
    r"\b\d+(?:\.\d+)?\s?(?:°\s?[CF]|ms|sec|secs|seconds|minutes|minute|mins|hours|hour|kg|mm|cm|%)\b",
    re.IGNORECASE,
)
_FILENAME = re.compile(r"\b[\w.-]+\.(?:ps1|py|sh|md|json|txt|js|ts)\b", re.IGNORECASE)
_DETAIL_PATTERNS = (_PATH, _IP, _CODE, _FLAG, _TICK, _QTY, _FILENAME)


class SkillImprovementError(ValueError):
    """The skill-improvement path refused a write or a status change."""


def concrete_details(text: str) -> tuple[str, ...]:
    """Return distinct concrete tokens: paths, addresses, codes, flags, quantities."""
    raw = str(text or "")
    spans: list[tuple[int, int, str]] = []
    for pattern in _DETAIL_PATTERNS:
        for match in pattern.finditer(raw):
            token = match.group(0)
            if pattern is _IP and not _valid_ip(token):
                continue
            spans.append((match.start(), match.end(), token))
    spans.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    kept: list[tuple[int, int, str]] = []
    for start, end, token in spans:
        if any(not (end <= prev_start or start >= prev_end) for prev_start, prev_end, _prev in kept):
            continue
        kept.append((start, end, token))
    return tuple(token for _start, _end, token in kept)


def has_operational_rule(text: str) -> bool:
    """A condition and an action, close together, with at least one concrete detail."""
    raw = str(text or "")
    if not concrete_details(raw):
        return False
    for cue, other in ((_CONDITION, _ACTION), (_ACTION, _CONDITION)):
        for match in cue.finditer(raw):
            window = raw[match.start() : match.start() + 180]
            if other.search(window) and concrete_details(window):
                return True
    return False


def is_generic_howto(text: str) -> bool:
    """Instructional how-to wording that does not state an operational rule."""
    raw = str(text or "")
    if not _HOWTO.search(raw):
        return False
    return not has_operational_rule(raw)


def note_is_admissible(text: str) -> bool:
    """Agent notes need an operational rule or two concrete details."""
    body = str(text or "").strip()
    if not body:
        return False
    return has_operational_rule(body) or len(concrete_details(body)) >= 2


_ATTEMPT_LOG_RE = re.compile(
    r"^Worked on .+\. Skill [a-z0-9][a-z0-9_-]* finished (?:ok|failed|stopped)\.$",
    re.DOTALL,
)


def evaluate_skill_standing(skill_text: str, outcomes: list | tuple | None) -> dict[str, object]:
    """Pure standing: reusable after three productive successes; auto-run is stricter."""
    productive = 0
    for outcome in outcomes or ():
        if not isinstance(outcome, dict):
            raise SkillImprovementError("Each skill outcome must be an object.")
        if _is_success(outcome) and _productive_recall(outcome):
            productive += 1
    status = "reusable" if productive >= PRODUCTIVE_SUCCESSES_FOR_REUSE else "agent_trial"
    generic = is_generic_howto(skill_text)
    operational = has_operational_rule(skill_text)
    auto_run = bool(status == "reusable" and operational and not generic)
    return {
        "status": status,
        "skill_status": status,
        "auto_run": auto_run,
        "productive_successes": productive,
        "generic_howto": generic,
        "operational_rule": operational,
    }


def commit_agent_skill(
    directory: str,
    skill_id: str,
    skill_text: str,
    outcomes: list | tuple | None,
) -> dict[str, object]:
    """Write the agent skill standing. Refuses owner-signed files and path escape."""
    root = _prepare_dir(directory)
    clean_id = _require_skill_id(skill_id)
    standing = evaluate_skill_standing(skill_text, outcomes)
    _refuse_symlink(root, f"{clean_id}.md")
    _refuse_symlink(root, f"{clean_id}.outcomes.jsonl")
    skill_path = _resolve(root, f"{clean_id}.md", {".md"})
    if os.path.isfile(skill_path):
        existing = Path(skill_path).read_text(encoding="utf-8")
        _refuse_owner_or_foreign(existing, action="skill update")
    log_path = _resolve(root, f"{clean_id}.outcomes.jsonl", {".jsonl"})
    payload = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
        for row in (outcomes or ())
        if isinstance(row, dict)
    ).encode("utf-8")
    _atomic_write(log_path, payload)
    body = str(skill_text or "").strip()
    document = _render(
        {
            "type": "agent_skill",
            "skill_id": clean_id,
            "skill_status": standing["status"],
            "auto_run": "true" if standing["auto_run"] else "false",
            "productive_successes": standing["productive_successes"],
            "origin": "agent_runtime",
        },
        body,
    )
    _atomic_write(skill_path, document.encode("utf-8"))
    standing = dict(standing)
    standing["filename"] = os.path.basename(skill_path)
    standing["sha256"] = _sha256(document.encode("utf-8"))
    return standing


def append_skill_outcome(
    directory: str,
    skill_id: str,
    skill_text: str,
    outcome: dict,
) -> dict[str, object]:
    """Append one outcome and recompute standing from the whole log."""
    if not isinstance(outcome, dict):
        raise SkillImprovementError("Each skill outcome must be an object.")
    root = _prepare_dir(directory)
    clean_id = _require_skill_id(skill_id)
    _refuse_symlink(root, f"{clean_id}.outcomes.jsonl")
    log_path = _resolve(root, f"{clean_id}.outcomes.jsonl", {".jsonl"})
    prior = _read_outcomes(log_path) if os.path.isfile(log_path) else []
    return commit_agent_skill(root, clean_id, skill_text, [*prior, outcome])


def write_agent_note(directory: str, note_id: str, text: str) -> dict[str, object]:
    """Save an agent note, or raise without creating a file when the text is too thin."""
    if not note_is_admissible(text):
        raise SkillImprovementError(
            "Agent notes need an operational rule or two concrete details."
        )
    root = _prepare_dir(directory)
    clean_id = _require_skill_id(note_id)
    return agent_may_rewrite(root, f"{clean_id}.md", text)


def agent_may_rewrite(directory: str, filename: str, new_text: str) -> dict[str, object]:
    """Rewrite an agent markdown file. Owner-signed bytes are left unchanged."""
    root = _prepare_dir(directory)
    name = str(filename or "").strip()
    if not name or not name.endswith(".md") or not _SKILL_ID_RE.fullmatch(name[:-3]):
        raise SkillImprovementError(f"Refusing agent rewrite of {filename!r}.")
    _refuse_symlink(root, name)
    path = _resolve(root, name, {".md"})
    existing_fm: dict | None = None
    if os.path.isfile(path):
        existing = Path(path).read_text(encoding="utf-8")
        _refuse_owner_or_foreign(existing, action="rewrite")
        parsed = split_frontmatter(existing)
        existing_fm = parse_frontmatter_values(parsed[0]) if parsed else {}
    if not note_is_admissible(new_text):
        raise SkillImprovementError(
            "Agent notes need an operational rule or two concrete details."
        )
    fm = dict(existing_fm or {})
    fm.setdefault("type", "agent_note")
    fm.setdefault("origin", "agent_runtime")
    fm.setdefault("claim_state", "candidate")
    fm.setdefault("review_status", "pending")
    if str(fm.get("claim_state") or "").strip().lower() == "human_reviewed":
        raise SkillImprovementError("Owner-signed atoms stay human-only.")
    document = _render(fm, str(new_text or "").strip())
    _atomic_write(path, document.encode("utf-8"))
    return {
        "status": "saved",
        "filename": os.path.basename(path),
        "sha256": _sha256(document.encode("utf-8")),
    }


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _valid_ip(token: str) -> bool:
    parts = token.split(".")
    if len(parts) != 4:
        return False
    try:
        return all(0 <= int(part) <= 255 for part in parts)
    except ValueError:
        return False


def _is_success(outcome: dict) -> bool:
    raw = outcome.get("success")
    if raw is True or raw == 1:
        return True
    if isinstance(raw, str):
        return raw.strip().lower() in {"true", "yes", "1"}
    return False


def _blank_query(outcome: dict) -> bool:
    if "query" not in outcome:
        return False
    return not str(outcome.get("query") or "").strip()


def _memory_write_blocked(outcome: dict) -> bool:
    raw = outcome.get("memory_error", outcome.get("memory_write"))
    return "already exists" in str(raw or "").lower()


def _recalled_texts(outcome: dict) -> list[str]:
    raw: object = None
    for key in ("recalled", "recalled_ids", "hits"):
        if key not in outcome:
            continue
        value = outcome.get(key)
        if isinstance(value, int) or isinstance(value, bool):
            continue
        raw = value
        break
    if raw is None:
        return []
    if isinstance(raw, str):
        text = raw.strip()
        return [text] if text else []
    if isinstance(raw, (list, tuple, set)):
        return [str(item).strip() for item in raw if str(item).strip()]
    return []


def _only_attempt_logs(outcome: dict) -> bool:
    texts = _recalled_texts(outcome)
    return bool(texts) and all(_ATTEMPT_LOG_RE.match(item) for item in texts)


def _empty_exists_assert(outcome: dict) -> bool:
    action = str(outcome.get("action") or outcome.get("action_type") or "")
    if action != "workspace_assert" or str(outcome.get("op") or "") != "exists":
        return False
    return _recall_count(outcome) == 0


def _productive_recall(outcome: dict) -> bool:
    """A hit counts only when a real query recalled something other than an attempt log.

    A blank query, an existence check of an empty recall record, and a memory write
    that then reports the claim already exists do not move the success counter.
    """
    if _blank_query(outcome) or _memory_write_blocked(outcome) or _empty_exists_assert(outcome):
        return False
    if _only_attempt_logs(outcome):
        return False
    return _recall_count(outcome) > 0


def _recall_count(outcome: dict) -> int:
    if "recalled" in outcome:
        return _item_count(outcome.get("recalled"))
    if "recalled_ids" in outcome:
        return _item_count(outcome.get("recalled_ids"))
    if "hits" in outcome:
        hits = outcome.get("hits")
        if isinstance(hits, bool):
            return 0
        if isinstance(hits, int):
            return max(0, hits)
        return _item_count(hits)
    return 0


def _item_count(raw: object) -> int:
    if raw is None:
        return 0
    if isinstance(raw, str):
        return 1 if raw.strip() else 0
    if isinstance(raw, (list, tuple, set)):
        return sum(1 for item in raw if str(item).strip())
    return 0


def _owner_signed_fm(fm: dict) -> bool:
    claim = str(fm.get("claim_state") or "").strip().lower()
    if claim == "human_reviewed":
        return True
    if str(fm.get("owner_signed") or "").strip().lower() in {"true", "yes", "1"}:
        return True
    method = str(fm.get("attestation_method") or fm.get("approval_method") or "").strip().lower()
    if method in _OWNER_ATTESTATIONS:
        return True
    signed_by = str(fm.get("signed_by") or "").strip()
    if signed_by and not signed_by.lower().startswith("agent"):
        return True
    review = str(fm.get("review_status") or "").strip().lower()
    origin = str(fm.get("origin") or "").strip().lower()
    if review == "accepted" and not origin.startswith("agent"):
        return True
    return False


def _owner_signed_text(text: str) -> bool:
    parsed = split_frontmatter(text)
    if parsed is None:
        lowered = text.lower()
        return "claim_state: human_reviewed" in lowered or "owner_signed: true" in lowered
    return _owner_signed_fm(parse_frontmatter_values(parsed[0]))


def _is_agent_document(fm: dict) -> bool:
    origin = str(fm.get("origin") or "").strip().lower()
    kind = str(fm.get("type") or "").strip().lower()
    return origin.startswith("agent") or kind in {"agent_note", "agent_skill"}


def _refuse_owner_or_foreign(text: str, *, action: str) -> None:
    if _owner_signed_text(text):
        raise SkillImprovementError("Owner-signed atoms stay human-only.")
    parsed = split_frontmatter(text)
    if parsed is None:
        raise SkillImprovementError(f"Refusing to {action} a file the agent does not own.")
    fm = parse_frontmatter_values(parsed[0])
    if not _is_agent_document(fm):
        raise SkillImprovementError(f"Refusing to {action} a file the agent does not own.")


def _require_skill_id(raw: str) -> str:
    cleaned = str(raw or "").strip()
    if cleaned.lower().endswith(".md"):
        cleaned = cleaned[:-3]
    if not _SKILL_ID_RE.fullmatch(cleaned):
        raise SkillImprovementError(
            f"Invalid skill id {raw!r}: use a lowercase id with no path separators."
        )
    return cleaned


def _prepare_dir(directory: str) -> str:
    root = str(directory or "").strip()
    if not root:
        raise SkillImprovementError("A skill directory is required.")
    if os.path.lexists(root) and _is_reparse_or_link(root):
        raise SkillImprovementError("Refusing a symlinked skill directory.")
    os.makedirs(root, exist_ok=True)
    if _is_reparse_or_link(root):
        raise SkillImprovementError("Refusing a symlinked skill directory.")
    return root


def _refuse_symlink(directory: str, filename: str) -> None:
    literal = os.path.join(directory, filename)
    if os.path.lexists(literal) and _is_reparse_or_link(literal):
        raise SkillImprovementError(f"Refusing to write through a symlink: {filename}.")


def _resolve(directory: str, filename: str, allowed: set[str]) -> str:
    path = safe_file_in_dir(directory, filename, allowed_exts=allowed, must_exist=False)
    if not path:
        raise SkillImprovementError(f"Refusing path {filename!r}.")
    if os.path.lexists(path) and _is_reparse_or_link(path):
        raise SkillImprovementError(f"Refusing to write through a symlink: {filename}.")
    return path


def _render(frontmatter: dict, body: str) -> str:
    lines = [f"{key}: {value}" for key, value in frontmatter.items()]
    text = body.strip()
    return "---\n" + "\n".join(lines) + "\n---\n\n" + (text + "\n" if text else "")


def _atomic_write(path: str, data: bytes) -> None:
    if os.path.lexists(path) and _is_reparse_or_link(path):
        raise SkillImprovementError(f"Refusing to write through a symlink: {path}.")
    parent = os.path.dirname(path)
    tmp = os.path.join(parent, f".{os.path.basename(path)}.{os.getpid()}.tmp")
    if os.path.lexists(tmp) and _is_reparse_or_link(tmp):
        raise SkillImprovementError("Refusing to write through a symlink.")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        if os.write(fd, data) != len(data):
            raise SkillImprovementError("Incomplete skill write.")
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)


def _read_outcomes(path: str) -> list[dict]:
    if os.path.lexists(path) and _is_reparse_or_link(path):
        raise SkillImprovementError("Refusing to read a symlinked outcome log.")
    rows: list[dict] = []
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise SkillImprovementError(f"Outcome log is unreadable: {exc}") from exc
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SkillImprovementError("Outcome log has a row that is not JSON.") from exc
        if not isinstance(row, dict):
            raise SkillImprovementError("Outcome log row must be an object.")
        rows.append(row)
    return rows
