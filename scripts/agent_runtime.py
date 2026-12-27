# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Autonomous agent runtime.

The runtime writes its own memories under ``brain/7-agent/memory/`` and its own
skills under ``brain/7-agent/skills/``. It can recall those memories on the next
step and run skills whose actions stay inside the existing sandbox allow-list.
Owner-signed atoms in ``brain/2-atoms/`` are not modified here.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cognitive_core import save_experience_record
from config import _is_reparse_or_link, get_active_brain_dir, resolve_under, safe_file_in_dir
from executable_skills import (
    ALLOWED_ACTION_TYPES,
    ALLOWED_ASSERT_OPS,
    ALLOWED_AUDIT_KINDS,
    MAX_WORKSPACE_WRITE_BYTES,
    POLL_INTERVAL_SECONDS,
    ExecutableSkillValidationError,
    _SANDBOX_RUNNER_SOURCE,
    _SANDBOX_SITECUSTOMIZE_SOURCE,
    _build_sandbox_child_env,
    _evaluate_workspace_assert,
    _is_skill_killed,
    _normalize_skill_id,
    _scan_text_for_secrets_and_risks,
    _terminate_process_tree,
    _validate_human_actor,
    _validate_sandbox_python_ast,
    _write_workspace_file_safe,
    get_skill_kill_switch_status,
    set_skill_kill_switch,
)
from inbox_workflow import scan_inbox_payload_risks
from memory_format import split_frontmatter
from memory_review import parse_frontmatter_values
from recall import RecallOptions, normalize_project_tag, project_tags_match, search_memory

MAX_AGENT_DEPTH = 3
DEFAULT_MAX_STEPS = 8
MAX_AGENT_STEPS = 24
DEFAULT_SCHEDULE_SECONDS = 900
MEMORY_TYPES = frozenset({"semantic", "episodic", "procedural", "self"})
_TOKEN_RE = re.compile(r"[A-Za-z0-9]{3,}")
_QUERY_STOP = frozenset(
    {
        "about", "after", "again", "also", "and", "any", "are", "ask", "been", "being",
        "build", "but", "can", "could", "create", "for", "from", "give", "have", "help",
        "how", "into", "its", "just", "let", "make", "need", "new", "not", "now", "old",
        "our", "out", "over", "please", "should", "site", "system", "tell", "than",
        "that", "the", "their", "them", "then", "they", "this", "use", "using", "want",
        "was", "website", "were", "what", "when", "will", "with", "would", "you", "your",
    }
)
_STEPS_RE = re.compile(r"```json\s*\n(.*?)\n```", re.DOTALL)
_ATTEMPT_LOG_RE = re.compile(
    r"^Worked on .+\. Skill [a-z0-9][a-z0-9_-]* finished (?:ok|failed|stopped)\.$",
    re.DOTALL,
)
_STEP_LINE_RE = re.compile(r"^\s*(?:\d+[.)]|[-*])\s+\S", re.MULTILINE)
_LEARN_BATCH = 40
_LEARN_CLAIM_CHARS = 1800


class AgentRuntimeError(ValueError):
    """Raised when an agent write or run violates the runtime contract."""


def _active_brain(brain_dir: str | None) -> str:
    """Resolve the vault at call time so a default is not frozen to import-time BRAIN_DIR."""
    if brain_dir is not None and str(brain_dir).strip():
        return os.path.abspath(str(brain_dir))
    return get_active_brain_dir()


def agent_root(brain_dir: str | None = None) -> str:
    return os.path.join(_active_brain(brain_dir), "7-agent")


def _dirs(brain_dir: str) -> dict[str, str]:
    root = agent_root(brain_dir)
    paths = {
        "root": root,
        "goals": os.path.join(root, "goals"),
        "memory": os.path.join(root, "memory"),
        "skills": os.path.join(root, "skills"),
        "runs": os.path.join(root, "runs"),
        "experiences": os.path.join(os.path.abspath(brain_dir), "4-experiences"),
        "inbox": os.path.join(os.path.abspath(brain_dir), "0-raw", "inbox"),
        "atoms": os.path.join(os.path.abspath(brain_dir), "2-atoms"),
        "executions": os.path.join(root, "executions.jsonl"),
        "schedule": os.path.join(root, "schedule.json"),
    }
    for key in ("goals", "memory", "skills", "runs", "experiences", "inbox"):
        os.makedirs(paths[key], exist_ok=True)
    return paths


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _slug(text: str, limit: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")
    return (slug or "item")[:limit].strip("-") or "item"


def _agent_id(raw: str) -> str:
    cleaned = _slug(raw, 32)
    if not cleaned or cleaned in {"auto", "system", "llm", "model", "agent"}:
        raise AgentRuntimeError(f"Invalid agent id: {raw!r}")
    return cleaned


def _write_exclusive(path: str, text: str) -> None:
    data = text.encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        if os.write(fd, data) != len(data):
            raise OSError(f"Incomplete write: {path}")
        os.fsync(fd)
    finally:
        os.close(fd)


def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _frontmatter(text: str) -> dict[str, Any]:
    parsed = split_frontmatter(text)
    if not parsed:
        return {}
    return parse_frontmatter_values(parsed[0])


def _episode_exists(dirs: dict[str, str], episode_id: str) -> bool:
    token = str(episode_id or "").strip()
    if not token or "/" in token or "\\" in token:
        return False
    exp_dir = dirs["experiences"]
    if os.path.isdir(exp_dir):
        for name in os.listdir(exp_dir):
            if not name.endswith(".md"):
                continue
            path = os.path.join(exp_dir, name)
            if token in name:
                return True
            try:
                fm = _frontmatter(_read_text(path))
            except OSError:
                continue
            if str(fm.get("experience_id") or "") == token:
                return True
    log_path = dirs["executions"]
    if os.path.isfile(log_path):
        try:
            with open(log_path, "r", encoding="utf-8") as handle:
                for line in handle:
                    if token and token in line:
                        return True
        except OSError:
            return False
    return False


def _quarantine(dirs: dict[str, str], claim: str, flags: tuple[str, ...]) -> str:
    digest = hashlib.sha256(claim.encode("utf-8")).hexdigest()[:16]
    name = f"agent-quarantine-{digest}.md"
    path = safe_file_in_dir(dirs["inbox"], name, allowed_exts={".md"}, must_exist=False)
    if not path:
        raise AgentRuntimeError("Could not quarantine the agent claim.")
    if not os.path.exists(path):
        body = (
            "---\norigin: agent_runtime\nstatus: quarantined\n---\n\n"
            f"Flags: {', '.join(flags)}\n\nThe claim was withheld from agent memory.\n"
        )
        _write_exclusive(path, body)
    return name


def _memory_claim(text: str) -> str:
    if "## Claim" not in text:
        return ""
    return text.split("## Claim", 1)[1].strip()


def _attempt_log(text: str) -> bool:
    """The runtime's own record of working on a goal is not vault material."""
    return _ATTEMPT_LOG_RE.match(str(text or "").strip()) is not None


def _empty_recall_artifact(workspace: str, rel_path: str) -> bool:
    """True when a workspace file is a recall record that found nothing.

    Checking that this file exists is not productive. The file's name does not matter.
    """
    try:
        from executable_skills import _validate_sandbox_rel_path

        safe_rel = _validate_sandbox_rel_path(rel_path, field_name="assert_rel_path")
        target = resolve_under(workspace, safe_rel, must_exist=False)
    except (ExecutableSkillValidationError, OSError, ValueError):
        return False
    if not target or not os.path.isfile(target) or _is_reparse_or_link(target):
        return False
    try:
        raw = Path(target).read_bytes()
    except OSError:
        return False
    if len(raw) > MAX_WORKSPACE_WRITE_BYTES:
        return False
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return False
    if not isinstance(payload, dict) or "filenames" not in payload or "count" not in payload:
        return False
    filenames = payload.get("filenames")
    try:
        count = int(payload.get("count") or 0)
    except (TypeError, ValueError):
        return False
    return count == 0 and isinstance(filenames, list) and not filenames


def write_agent_memory(
    agent_id: str,
    memory_type: str,
    claim: str,
    episode_id: str,
    *,
    project: str = "",
    filename: str | None = None,
    brain_dir: str | None = None,
) -> str:
    """Write one agent-tier memory. Returns the filename inside ``7-agent/memory``."""
    brain_dir = _active_brain(brain_dir)
    dirs = _dirs(brain_dir)
    author = _agent_id(agent_id)
    kind = str(memory_type or "").strip()
    if kind not in MEMORY_TYPES:
        raise AgentRuntimeError(f"memory_type must be one of {sorted(MEMORY_TYPES)}")
    text = str(claim or "").strip()
    if not text:
        raise AgentRuntimeError("Agent memory requires a claim.")
    flags = scan_inbox_payload_risks(text)
    if flags:
        _quarantine(dirs, text, flags)
        raise AgentRuntimeError(f"Agent claim quarantined: {', '.join(flags)}")
    name = filename or f"{_slug(text)}-{hashlib.sha256(text.encode('utf-8')).hexdigest()[:8]}.md"
    if "2-atoms" in name or name.startswith(("/", "\\")) or ".." in name.replace("\\", "/"):
        raise AgentRuntimeError("Agent memory cannot be written into owner atoms.")
    target = safe_file_in_dir(dirs["memory"], name, allowed_exts={".md"}, must_exist=False)
    atoms_root = os.path.abspath(dirs["atoms"])
    if not target or os.path.commonpath([os.path.abspath(target), atoms_root]) == atoms_root:
        raise AgentRuntimeError("Agent memory path is outside 7-agent/memory.")
    if not _episode_exists(dirs, episode_id):
        raise AgentRuntimeError(f"Unknown episode: {episode_id}")
    if os.path.exists(target):
        # Same claim already stored. A second identical run reuses it and does not
        # raise after a success counter has moved.
        try:
            if _memory_claim(_read_text(target)) == text:
                return os.path.basename(target)
        except OSError as exc:
            raise AgentRuntimeError(f"Agent memory already exists: {name}") from exc
        raise AgentRuntimeError(f"Agent memory already exists: {name}")
    project_line = f"project: {json.dumps(project)}\n" if project else ""
    body = (
        "---\n"
        "type: agent_memory\n"
        f"memory_type: {kind}\n"
        "origin: agent_runtime\n"
        "review_status: agent_active\n"
        f"authored_by: agent_runtime:{author}\n"
        f"evidence_episode: {json.dumps(episode_id)}\n"
        f"{project_line}"
        "---\n\n"
        "## Claim\n"
        f"{text}\n"
    )
    _write_exclusive(target, body)
    return os.path.basename(target)


def _note_scope(tags: object) -> str:
    found: list[str] = []
    items = tags if isinstance(tags, (list, tuple)) else ()
    for raw in items:
        text = str(raw or "").strip()
        if text.lower().startswith("project:"):
            found.append(text)
    if len(found) > 1:
        return "mixed"
    return found[0] if found else ""


def _scope_visible(stored: str, requested: str) -> bool:
    asked = str(requested or "").strip()
    if not asked:
        return True
    if not stored or stored == "mixed":
        return False
    scope = normalize_project_tag(asked)
    return bool(scope) and bool(project_tags_match((stored,), (scope,)))


def _write_ledger(path: str, payload: dict[str, str]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + ".tmp"
    data = (json.dumps(payload, sort_keys=True) + "\n").encode("utf-8")
    with open(temporary, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def search_agent_memory(query: str, *, brain_dir: str | None = None, project: str = "", limit: int = 6) -> list[dict[str, str]]:
    """Return agent_active memories whose claim shares a query term."""
    brain_dir = _active_brain(brain_dir)
    memory_dir = os.path.join(agent_root(brain_dir), "memory")
    if not os.path.isdir(memory_dir):
        return []
    terms = {token.casefold() for token in _TOKEN_RE.findall(query or "")}
    hits: list[dict[str, str]] = []
    for name in sorted(os.listdir(memory_dir)):
        if not name.endswith(".md"):
            continue
        path = safe_file_in_dir(memory_dir, name, allowed_exts={".md"}, must_exist=True)
        if not path:
            continue
        text = _read_text(path)
        fm = _frontmatter(text)
        if str(fm.get("review_status") or "") != "agent_active":
            continue
        if str(fm.get("superseded_by") or "").strip():
            continue
        if not _scope_visible(str(fm.get("project") or ""), project):
            continue
        parsed = split_frontmatter(text)
        body = "\n".join(parsed[1]) if parsed else text
        claim = body.split("## Claim", 1)[-1].strip() if "## Claim" in body else body.strip()
        if terms and not terms.intersection({token.casefold() for token in _TOKEN_RE.findall(claim)}):
            continue
        hits.append({"filename": name, "claim": claim, "authored_by": str(fm.get("authored_by") or "")})
        if len(hits) >= limit:
            break
    return hits


def _render_skill(
    skill_id: str,
    *,
    agent_id: str,
    trigger: str,
    steps: list[dict[str, Any]],
    status: str,
    successes: int,
    failures: int,
    project: str = "",
    procedure: str = "",
) -> str:
    payload = json.dumps(steps, indent=2, sort_keys=True)
    project_line = f"project: {json.dumps(project)}\n" if project else ""
    procedure_block = ""
    clean_procedure = str(procedure or "").strip()
    if clean_procedure:
        procedure_block = f"\n## Procedure\n\n{clean_procedure[:_LEARN_CLAIM_CHARS]}\n"
    return (
        "---\n"
        f"skill_id: {skill_id}\n"
        f"status: {status}\n"
        f"trigger: {json.dumps(trigger)}\n"
        f"{project_line}"
        f"authored_by: agent_runtime:{agent_id}\n"
        f"successes: {successes}\n"
        f"failures: {failures}\n"
        "---\n\n"
        "## Ordered Sandboxed Steps\n\n"
        f"```json\n{payload}\n```\n"
        f"{procedure_block}"
    )


def _procedure_text(skill_text: str) -> str:
    marker = "## Procedure"
    if marker not in (skill_text or ""):
        return ""
    return skill_text.split(marker, 1)[1].strip()[:_LEARN_CLAIM_CHARS]


def _load_skill(path: str) -> dict[str, Any]:
    text = _read_text(path)
    fm = _frontmatter(text)
    match = _STEPS_RE.search(text)
    if not match:
        raise AgentRuntimeError(f"Skill file has no JSON steps: {os.path.basename(path)}")
    steps = json.loads(match.group(1))
    if not isinstance(steps, list) or not steps:
        raise AgentRuntimeError("Skill steps must be a non-empty list.")
    return {"frontmatter": fm, "steps": steps, "text": text, "path": path}


def _validate_steps(steps: list[dict[str, Any]]) -> None:
    if not steps:
        raise AgentRuntimeError("A skill needs at least one step.")
    for step in steps:
        action = str(step.get("action_type") or "")
        if action not in ALLOWED_ACTION_TYPES:
            raise AgentRuntimeError(f"Unsupported skill action: {action!r}")
        if action == "sandbox_python":
            _validate_sandbox_python_ast(str(step.get("script_body") or ""))
        elif action == "vault_audit":
            kind = str(step.get("audit_kind") or "")
            if kind not in ALLOWED_AUDIT_KINDS:
                raise AgentRuntimeError(f"audit_kind must be one of {sorted(ALLOWED_AUDIT_KINDS)}")
        elif action == "workspace_write":
            rel_path = str(step.get("rel_path") or "")
            content = step.get("content")
            if not rel_path or not isinstance(content, str):
                raise AgentRuntimeError("workspace_write requires rel_path and string content.")
            if len(content.encode("utf-8")) > MAX_WORKSPACE_WRITE_BYTES:
                raise AgentRuntimeError("workspace_write content is too large.")
        elif action == "workspace_assert":
            if not str(step.get("rel_path") or ""):
                raise AgentRuntimeError("workspace_assert requires rel_path.")
            op = str(step.get("op") or "")
            if op not in ALLOWED_ASSERT_OPS:
                raise AgentRuntimeError(f"workspace_assert op must be one of {sorted(ALLOWED_ASSERT_OPS)}")


def draft_agent_skill(
    agent_id: str,
    skill_id: str,
    steps: list[dict[str, Any]],
    *,
    trigger: str,
    brain_dir: str | None = None,
    project: str = "",
    procedure: str = "",
) -> str:
    brain_dir = _active_brain(brain_dir)
    dirs = _dirs(brain_dir)
    author = _agent_id(agent_id)
    norm_id = _normalize_skill_id(skill_id)
    _validate_steps(steps)
    name = f"{norm_id}.md"
    target = safe_file_in_dir(dirs["skills"], name, allowed_exts={".md"}, must_exist=False)
    if not target:
        raise AgentRuntimeError(f"Unsafe skill filename: {name}")
    body = _render_skill(
        norm_id,
        agent_id=author,
        trigger=trigger,
        steps=steps,
        status="agent_trial",
        successes=0,
        failures=0,
        project=project,
        procedure=procedure,
    )
    if os.path.exists(target):
        os.remove(target)
    _write_exclusive(target, body)
    return name


def _append_execution(dirs: dict[str, str], record: dict[str, Any]) -> None:
    line = json.dumps(record, sort_keys=True) + "\n"
    with open(dirs["executions"], "a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())


def _run_python(script_body: str, *, skill_id: str, security_dir: str | None, timeout: float) -> tuple[str, str]:
    """Run one script inside the same closed sandbox used by owner-promoted skills."""
    with tempfile.TemporaryDirectory(prefix="sb-agent-skill-") as raw_root:
        sandbox_root = os.path.realpath(raw_root)
        workspace_dir = os.path.join(sandbox_root, "workspace")
        guard_dir = os.path.join(sandbox_root, "_guard")
        scripts_dir = os.path.join(sandbox_root, "_scripts")
        sandbox_tmp_dir = os.path.join(sandbox_root, "_tmp")
        for sub in (workspace_dir, guard_dir, scripts_dir, sandbox_tmp_dir):
            os.makedirs(sub, exist_ok=True)
        inputs_json_path = os.path.join(sandbox_root, "inputs.json")
        runner_path = os.path.join(guard_dir, "_runner.py")
        script_path = os.path.join(scripts_dir, "step.py")
        Path(inputs_json_path).write_text("{}\n", encoding="utf-8")
        Path(os.path.join(guard_dir, "sitecustomize.py")).write_bytes(_SANDBOX_SITECUSTOMIZE_SOURCE.encode("utf-8"))
        Path(runner_path).write_bytes(_SANDBOX_RUNNER_SOURCE.encode("utf-8"))
        Path(script_path).write_text(script_body, encoding="utf-8")
        stdout_log = os.path.join(sandbox_tmp_dir, "stdout.txt")
        stderr_log = os.path.join(sandbox_tmp_dir, "stderr.txt")
        child_env = _build_sandbox_child_env(
            guard_dir=guard_dir,
            workspace_dir=workspace_dir,
            inputs_json_path=inputs_json_path,
            sandbox_tmp_dir=sandbox_tmp_dir,
        )
        with open(stdout_log, "wb") as out_fh, open(stderr_log, "wb") as err_fh:
            proc = subprocess.Popen(
                [sys.executable, "-I", "-B", "-X", "utf8", runner_path, script_path],
                cwd=workspace_dir,
                env=child_env,
                stdin=subprocess.DEVNULL,
                stdout=out_fh,
                stderr=err_fh,
                shell=False,
                start_new_session=True,
            )
            deadline = time.monotonic() + timeout
            stopped = False
            reason = ""
            while proc.poll() is None:
                killed, ks_reason = _is_skill_killed(get_skill_kill_switch_status(security_dir=security_dir), skill_id)
                if killed:
                    stopped = True
                    reason = ks_reason
                    _terminate_process_tree(proc)
                    break
                if time.monotonic() >= deadline:
                    _terminate_process_tree(proc)
                    return "failed", "timeout"
                time.sleep(POLL_INTERVAL_SECONDS)
        if stopped:
            return "stopped", reason
        if proc.returncode not in (0, None):
            detail = Path(stderr_log).read_text(encoding="utf-8", errors="replace")[:300]
            return "failed", detail or f"exit {proc.returncode}"
        return "ok", Path(stdout_log).read_text(encoding="utf-8", errors="replace")[:300]


def _run_agent_step(
    step: dict[str, Any],
    *,
    inputs: dict[str, Any] | None,
    skill_id: str,
    brain_dir: str,
    security_dir: str | None,
    timeout: float,
    workspace: str,
) -> tuple[str, str, bool, list[dict[str, str]]]:
    """Run one allow-listed action. The third value is true only when the step did real work."""
    action = str(step.get("action_type") or "")
    try:
        if action == "vault_recall":
            user_query = str(inputs.get("query") or "").strip() if inputs else ""
            step_query = str(step.get("query") or "").strip()
            queries: list[str] = []
            for candidate in (user_query, step_query):
                if candidate and candidate not in queries:
                    queries.append(candidate)
            if not queries:
                queries = [""]
            names: list[str] = []
            packets: list[dict[str, str]] = []
            for candidate in queries:
                _scan_text_for_secrets_and_risks(candidate, context_label="vault_recall.query")
                found_names, found_packets = _recall_packets(candidate, brain_dir, security_dir)
                for name, packet in zip(found_names, found_packets):
                    if name in names:
                        continue
                    names.append(name)
                    if packet.get("text"):
                        packets.append(packet)
            asked = queries[0].strip()
            # A blank query matches whatever is already stored. That is not a recall of the goal.
            if not asked:
                names = []
                packets = []
            payload = json.dumps(
                {
                    "query": asked,
                    "queries": [asked] if asked else [],
                    "count": len(names),
                    "filenames": names,
                    "notes": packets,
                },
                sort_keys=True,
            ) + "\n"
            out_file = str(step.get("output_file") or "recall.json")
            _write_workspace_file_safe(
                workspace,
                out_file,
                payload.encode("utf-8"),
                max_output_bytes=MAX_WORKSPACE_WRITE_BYTES,
            )
            return "ok", f"recall {len(names)}", bool(names) and bool(asked), packets
        if action == "vault_audit":
            kind = str(step.get("audit_kind") or "")
            report = _run_vault_audit(kind, brain_dir)
            raw = (json.dumps(report, indent=2, sort_keys=True, default=str) + "\n").encode("utf-8")
            _write_workspace_file_safe(
                workspace,
                str(step.get("output_file") or "audit.json"),
                raw,
                max_output_bytes=MAX_WORKSPACE_WRITE_BYTES,
            )
            count = len(report) if isinstance(report, list) else ""
            suffix = f" {count}" if count != "" else ""
            return "ok", f"audit {kind}{suffix}", True, []
        if action == "workspace_write":
            content = str(step.get("content") or "")
            _scan_text_for_secrets_and_risks(content, context_label="workspace_write.content")
            _write_workspace_file_safe(
                workspace,
                str(step.get("rel_path") or ""),
                content.encode("utf-8"),
                max_output_bytes=MAX_WORKSPACE_WRITE_BYTES,
            )
            return "ok", f"wrote {step.get('rel_path')}", True, []
        if action == "workspace_assert":
            ok, assert_detail = _evaluate_workspace_assert(
                workspace,
                rel_path=str(step.get("rel_path") or ""),
                op=str(step.get("op") or ""),
                expected=str(step.get("expected") or ""),
                json_key=str(step.get("json_key") or ""),
            )
            if not ok:
                return "failed", assert_detail, False, []
            # The empty recall record exists because the recall wrote it. Existence is not a hit.
            productive_assert = not (
                str(step.get("op") or "") == "exists"
                and _empty_recall_artifact(workspace, str(step.get("rel_path") or ""))
            )
            return "ok", assert_detail, productive_assert, []
        if action == "sandbox_python":
            run_status, run_detail = _run_python(
                str(step.get("script_body") or ""),
                skill_id=skill_id,
                security_dir=security_dir,
                timeout=timeout,
            )
            return run_status, run_detail, run_status == "ok", []
    except (AgentRuntimeError, ExecutableSkillValidationError, OSError, PermissionError, ValueError) as exc:
        return "failed", str(exc), False, []
    return "failed", f"unsupported {action}", False, []


def _run_vault_audit(kind: str, brain_dir: str) -> object:
    root = os.path.abspath(brain_dir)
    atoms = os.path.join(root, "2-atoms")
    if kind == "sources":
        from audit_sources import audit_sources

        return audit_sources(atoms_dir=atoms, brain_dir=root, demote_stale=False)
    if kind == "ledger":
        from vault_ledger import verify_vault_ledger

        return verify_vault_ledger(brain_dir=root, atoms_dir=atoms, playbooks_dir=os.path.join(root, "5-playbooks"))
    if kind == "contradictions":
        from knowledge_graph import detect_contradictions

        report = detect_contradictions(
            brain_dir=root,
            atoms_dir=atoms,
            include_pending=False,
            enable_nli=False,
        )
        return {
            "contradiction_count": report.get("contradiction_count", 0),
            "high_severity_count": report.get("high_severity_count", 0),
            "drift_count": report.get("drift_count", 0),
        }
    raise AgentRuntimeError(f"Unsupported audit_kind: {kind}")


def _recall_packet(source: str, filename: str, title: str, text: str, vault: str) -> dict[str, str]:
    return {
        "source": source,
        "filename": filename,
        "title": title or filename,
        "text": (text or "")[:_LEARN_CLAIM_CHARS],
        "vault": vault,
    }


def _recall_packets(
    query: str, brain_dir: str, security_dir: str | None = None
) -> tuple[list[str], list[dict[str, str]]]:
    """Filenames a recall found, paired with the text the caller should follow."""
    atoms = os.path.join(brain_dir, "2-atoms")
    index = os.path.join(brain_dir, ".sidecar", "lexical.sqlite3")
    names: list[str] = []
    packets: list[dict[str, str]] = []
    try:
        direct, _neighbors = search_memory(
            query,
            RecallOptions(n_results=5, retrieval_mode="lexical", include_statuses={"accepted"}),
            atoms_dir=atoms,
            index_path=index,
            chroma_path=os.path.join(brain_dir, ".chroma"),
        )
        for item in direct:
            if item.filename in names:
                continue
            names.append(item.filename)
            packets.append(_recall_packet("atom", item.filename, item.filename, item.content, "active"))
    except Exception:
        names = []
        packets = []
    try:
        for hit in search_connected_knowledge(
            query,
            brain_dir=brain_dir,
            limit=8,
            learn=False,
            security_dir=security_dir,
        ):
            if hit.get("source") in {"agent_skill", "collaboration"}:
                continue
            if hit.get("source") == "agent_memory" and _attempt_log(str(hit.get("text") or "")):
                continue
            label = hit["filename"]
            if label in names:
                continue
            names.append(label)
            packets.append(
                _recall_packet(
                    str(hit.get("source") or ""),
                    label,
                    str(hit.get("title") or ""),
                    str(hit.get("text") or ""),
                    str(hit.get("vault") or ""),
                )
            )
    except Exception:
        return names, packets
    return names, packets


def execute_agent_skill(
    skill_id: str,
    inputs: dict[str, Any] | None = None,
    *,
    agent_id: str,
    run_id: str,
    brain_dir: str | None = None,
    security_dir: str | None = None,
    timeout: float = 15.0,
) -> dict[str, Any]:
    brain_dir = _active_brain(brain_dir)
    dirs = _dirs(brain_dir)
    author = _agent_id(agent_id)
    norm_id = _normalize_skill_id(skill_id)
    path = safe_file_in_dir(dirs["skills"], f"{norm_id}.md", allowed_exts={".md"}, must_exist=True)
    if not path:
        raise AgentRuntimeError(f"Unknown agent skill: {skill_id}")
    loaded = _load_skill(path)
    fm = loaded["frontmatter"]
    if str(fm.get("status") or "") == "agent_suspended":
        raise AgentRuntimeError(f"Skill {norm_id} is suspended.")
    successes = int(fm.get("successes") or 0)
    failures = int(fm.get("failures") or 0)
    killed, reason = _is_skill_killed(get_skill_kill_switch_status(security_dir=security_dir), norm_id)
    if killed:
        record = {"skill_id": norm_id, "run_id": run_id, "status": "stopped", "detail": reason, "at": _now()}
        _append_execution(dirs, record)
        _mark_run(dirs, run_id, "stopped", detail=reason)
        return record
    status = "ok"
    detail = ""
    productive = False
    materials: list[dict[str, str]] = []
    try:
        _validate_steps(loaded["steps"])
    except (AgentRuntimeError, ExecutableSkillValidationError) as exc:
        status, detail = "failed", str(exc)
    with tempfile.TemporaryDirectory(prefix="sb-agent-workspace-") as workspace:
        if status == "ok":
            for step in loaded["steps"]:
                status, detail, step_productive, step_materials = _run_agent_step(
                    step,
                    inputs=inputs,
                    skill_id=norm_id,
                    brain_dir=os.path.abspath(brain_dir),
                    security_dir=security_dir,
                    timeout=timeout,
                    workspace=workspace,
                )
                materials.extend(step_materials)
                productive = productive or step_productive
                if status != "ok":
                    break
    counted_success = status == "ok" and productive
    if counted_success:
        successes += 1
        skill_status = "agent_active" if successes >= 3 and failures == 0 else "agent_trial"
    elif status in {"ok", "stopped"}:
        skill_status = str(fm.get("status") or "agent_trial")
    else:
        failures += 1
        skill_status = "agent_suspended"
        status = "failed"
    body = _render_skill(
        norm_id,
        agent_id=author,
        trigger=str(fm.get("trigger") or ""),
        steps=loaded["steps"],
        status=skill_status,
        successes=successes,
        failures=failures,
        procedure=_procedure_text(loaded.get("text") or ""),
    )
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)
    record = {
        "execution_id": f"exec-{hashlib.sha256((_now() + norm_id).encode()).hexdigest()[:12]}",
        "skill_id": norm_id,
        "run_id": run_id,
        "status": "stopped" if status == "stopped" else status,
        "detail": detail,
        "skill_status": skill_status,
        "counted_success": counted_success,
        "at": _now(),
        "agent_id": f"agent_runtime:{author}",
    }
    _append_execution(dirs, record)
    if status == "stopped":
        _mark_run(dirs, run_id, "stopped", detail=detail)
    returned = dict(record)
    returned["materials"] = materials
    return returned


def _mark_run(dirs: dict[str, str], run_id: str, status: str, *, detail: str = "", depth: int | None = None, goal: str = "") -> str:
    safe_id = _slug(run_id, 48)
    name = f"{safe_id}.md"
    path = safe_file_in_dir(dirs["runs"], name, allowed_exts={".md"}, must_exist=False)
    if not path:
        raise AgentRuntimeError(f"Unsafe run id: {run_id}")
    depth_line = f"depth: {depth}\n" if depth is not None else ""
    body = (
        "---\n"
        f"run_id: {safe_id}\n"
        f"status: {status}\n"
        f"{depth_line}"
        "---\n\n"
        f"{goal}\n\n{detail}\n"
    )
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)
    return name


def list_agent_skills(*, brain_dir: str | None = None, project: str = "") -> list[dict[str, str]]:
    _ = project
    brain_dir = _active_brain(brain_dir)
    skills_dir = os.path.join(agent_root(brain_dir), "skills")
    if not os.path.isdir(skills_dir):
        return []
    found: list[dict[str, str]] = []
    for name in sorted(os.listdir(skills_dir)):
        path = safe_file_in_dir(skills_dir, name, allowed_exts={".md"}, must_exist=True)
        if not path:
            continue
        fm = _frontmatter(_read_text(path))
        found.append(
            {
                "skill_id": str(fm.get("skill_id") or os.path.splitext(name)[0]),
                "status": str(fm.get("status") or ""),
                "trigger": str(fm.get("trigger") or ""),
            }
        )
    return found


def _same_vault(left: str, right: str) -> bool:
    try:
        return os.path.normcase(os.path.realpath(left)) == os.path.normcase(os.path.realpath(right))
    except OSError:
        return os.path.normcase(os.path.abspath(left)) == os.path.normcase(os.path.abspath(right))


def owner_vault_roots(brain_dir: str, security_dir: str | None = None) -> list[tuple[str, str]]:
    """Every vault this owner registered, plus the vault the agent is already in.

    A project tag stays inside the active vault. Other vaults are still searched:
    the agent is not asked to name them. Vaults the owner did not register are skipped.
    """
    explicit = security_dir is not None
    sec = security_dir
    if sec is None:
        try:
            from config import security_state_dir

            candidate = security_state_dir()
            if (Path(candidate) / "vaults.json").is_file():
                sec = str(candidate)
        except Exception:
            sec = None
    roots: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(label: str, path: str) -> None:
        if not path:
            return
        try:
            if _is_reparse_or_link(path) or not os.path.isdir(path):
                return
            key = os.path.normcase(os.path.realpath(path))
        except OSError:
            return
        if key in seen:
            return
        seen.add(key)
        roots.append(((label or "vault").strip() or "vault", os.path.abspath(path)))

    add("active", brain_dir)
    if not sec:
        return roots
    try:
        from vault_workspaces import list_vaults

        listing = list_vaults(security_dir=sec, current_brain_dir=brain_dir)
    except Exception:
        return roots
    vaults = [item for item in (listing.get("vaults") or []) if isinstance(item, dict)]
    listed = any(_same_vault(str(item.get("path") or ""), brain_dir) for item in vaults)
    if not explicit and not listed:
        return roots
    for item in vaults:
        add(str(item.get("label") or item.get("vault_id") or "vault"), str(item.get("path") or ""))
    return roots


def _stem_term(token: str) -> str:
    word = token.casefold()
    if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _content_terms(text: str) -> set[str]:
    """Distinctive words. Drop stopwords so 'the website' cannot select a skill."""
    return {
        _stem_term(token)
        for token in _TOKEN_RE.findall(text or "")
        if len(token) >= 4 and token.casefold() not in _QUERY_STOP
    }


def _term_overlap(query: str, text: str) -> int:
    wanted = _content_terms(query)
    if not wanted:
        return 0
    return len(wanted & _content_terms(text))


_LEARNING_RE = re.compile(
    r"(?:"
    r"\bfrom memory\b|"
    r"\bunaided\b|"
    r"\bwithout looking\b|"
    r"\bwithout the (?:tool|answer|notes)\b|"
    r"\bwithout notes\b|"
    r"\b(?:practise|practice|rehearse)\b|"
    r"\bquiz me\b|"
    r"\btest me\b|"
    r"\bbuild an argument\b|"
    r"\bconstruct an argument\b|"
    r"\bwrite (?:an|my) essay\b|"
    r"\bmy own (?:answer|words)\b|"
    r"\bexplain why\b"
    r")",
    re.IGNORECASE,
)
_BEST_PRACTICE_RE = re.compile(r"\bbest practice\b", re.IGNORECASE)
_OWN_ANSWER_RE = re.compile(r"\bmy answer\s*:", re.IGNORECASE)


def _learning_goal(goal: str) -> bool:
    """Practice, unaided recall, and argument-building stay with the human.

    A routine completion, a matched vault procedure, and the phrase "best practice"
    are not learning holds. Offloading is refused when the human would be giving
    up the skill the request is trying to build.
    """
    text = _BEST_PRACTICE_RE.sub(" ", str(goal or ""))
    return bool(_LEARNING_RE.search(text))


def _collaboration_hold(goal: str) -> dict[str, str]:
    phase = "critique" if _OWN_ANSWER_RE.search(goal or "") else "generate"
    if phase == "critique":
        text = (
            "Your answer is already in the request. Critique the gaps in it. "
            "Do not replace it with a finished answer. "
            "A finished answer on this task is a failed collaboration."
        )
    else:
        text = (
            "This task stays with you. Write your own answer first. "
            "Then ask one pointed question, without pasting the whole project. "
            "Bring that question and your answer back for critique. "
            "A finished answer on this task is a failed collaboration."
        )
    return {"mode": "human_first", "phase": phase, "text": text}


def _matching_skill(goal: str, brain_dir: str, security_dir: str | None = None) -> tuple[str, str] | None:
    """Pick the skill whose trigger shares the most distinctive words with the goal."""
    best: tuple[int, str, str] | None = None
    for _label, root in owner_vault_roots(brain_dir, security_dir):
        for skill in list_agent_skills(brain_dir=root):
            if skill["status"] not in {"agent_trial", "agent_active"}:
                continue
            score = _term_overlap(goal, skill["trigger"])
            if score < 1:
                continue
            candidate = (score, skill["skill_id"], root)
            if best is None or candidate[0] > best[0] or (candidate[0] == best[0] and candidate[1] < best[1]):
                best = candidate
    if best is None:
        return None
    return best[1], best[2]


def _undo_counted_success(skill_id: str, *, brain_dir: str) -> None:
    """Drop one success when the memory write fails after the counter moved."""
    dirs = _dirs(brain_dir)
    norm_id = _normalize_skill_id(skill_id)
    path = safe_file_in_dir(dirs["skills"], f"{norm_id}.md", allowed_exts={".md"}, must_exist=True)
    if not path:
        return
    loaded = _load_skill(path)
    fm = loaded["frontmatter"]
    successes = max(0, int(fm.get("successes") or 0) - 1)
    failures = int(fm.get("failures") or 0)
    if str(fm.get("status") or "") == "agent_suspended":
        skill_status = "agent_suspended"
    else:
        skill_status = "agent_active" if successes >= 3 and failures == 0 else "agent_trial"
    body = _render_skill(
        norm_id,
        agent_id=str(fm.get("authored_by") or "agent_runtime:planner").split(":", 1)[-1],
        trigger=str(fm.get("trigger") or ""),
        steps=loaded["steps"],
        status=skill_status,
        successes=successes,
        failures=failures,
        procedure=_procedure_text(loaded.get("text") or ""),
    )
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)


def run_agent(
    goal: str,
    *,
    parent_run_id: str | None = None,
    project: str = "",
    max_steps: int = DEFAULT_MAX_STEPS,
    depth: int = 1,
    agent_id: str = "planner",
    brain_dir: str | None = None,
    security_dir: str | None = None,
) -> dict[str, Any]:
    """Run one goal. A goal containing `` and `` spawns one child for the second clause."""
    brain_dir = _active_brain(brain_dir)
    if depth < 1 or depth > MAX_AGENT_DEPTH:
        raise AgentRuntimeError(f"Agent depth must be 1..{MAX_AGENT_DEPTH}.")
    steps = max(1, min(MAX_AGENT_STEPS, int(max_steps)))
    clean_goal = " ".join(str(goal or "").split())
    if not clean_goal:
        raise AgentRuntimeError("Agent run requires a goal.")
    dirs = _dirs(brain_dir)
    author = _agent_id(agent_id)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M%S%f")
    run_id = parent_run_id or f"run-{stamp}"
    if parent_run_id:
        run_id = f"{_slug(parent_run_id, 24)}-d{depth}-{stamp[-6:]}"
    own_goal, child_goal = clean_goal, ""
    if " and " in clean_goal and depth < MAX_AGENT_DEPTH:
        own_goal, child_goal = clean_goal.split(" and ", 1)
        own_goal, child_goal = own_goal.strip(), child_goal.strip()
    if _learning_goal(clean_goal):
        _mark_run(dirs, run_id, "human_first", depth=depth, goal=clean_goal, detail="learning task stays with the human")
        return {
            "run_id": run_id,
            "status": "human_first",
            "depth": depth,
            "skill_id": None,
            "memory_ids": [],
            "child_run_id": None,
            "collaboration": _collaboration_hold(clean_goal),
            "materials": [],
        }
    _mark_run(dirs, run_id, "running", depth=depth, goal=own_goal)
    matched = _matching_skill(own_goal, brain_dir, security_dir)
    if matched is None:
        skill_id = _normalize_skill_id(f"recall-{_slug(own_goal, 24)}")
        skill_brain = brain_dir
        draft_agent_skill(
            author,
            skill_id,
            [{"action_type": "vault_recall", "query": own_goal, "output_file": "recall.json"}],
            trigger=own_goal,
            brain_dir=brain_dir,
        )
    else:
        skill_id, skill_brain = matched
    executed = execute_agent_skill(
        skill_id,
        {"query": own_goal},
        agent_id=author,
        run_id=run_id,
        brain_dir=skill_brain,
        security_dir=security_dir,
    )
    if executed["status"] == "stopped":
        return {"run_id": run_id, "status": "stopped", "depth": depth, "skill_id": skill_id, "memory_ids": [], "child_run_id": None}
    experience = save_experience_record(
        goal=own_goal,
        result_summary=f"Agent {author} ran {skill_id}: {executed['status']}. {executed.get('detail', '')}",
        success=executed["status"] == "ok",
        actions=[f"execute {skill_id}"],
        tools_used=[skill_id],
        brain_dir=os.path.abspath(brain_dir),
        experiences_dir=dirs["experiences"],
        inbox_dir=dirs["inbox"],
    )
    claim = f"Worked on {own_goal}. Skill {skill_id} finished {executed['status']}."
    try:
        memory_name = write_agent_memory(
            author,
            "episodic",
            claim,
            str(experience["experience_id"]),
            project=project,
            brain_dir=brain_dir,
        )
    except AgentRuntimeError:
        if executed.get("counted_success"):
            _undo_counted_success(skill_id, brain_dir=skill_brain)
        raise
    materials = [item for item in (executed.get("materials") or []) if item.get("text")]
    if not materials:
        try:
            for hit in search_connected_knowledge(
                own_goal,
                brain_dir=skill_brain,
                security_dir=security_dir,
                learn=False,
                limit=6,
            ):
                if hit.get("source") not in {"note", "agent_skill"}:
                    continue
                materials.append(
                    {
                        "source": hit.get("source") or "",
                        "filename": hit.get("filename") or "",
                        "title": hit.get("title") or "",
                        "text": hit.get("text") or "",
                        "vault": hit.get("vault") or "",
                    }
                )
        except Exception:
            materials = []
    child_id = None
    if child_goal and steps >= 2:
        child = run_agent(
            child_goal,
            parent_run_id=run_id,
            project=project,
            max_steps=steps - 1,
            depth=depth + 1,
            agent_id=author,
            brain_dir=brain_dir,
            security_dir=security_dir,
        )
        child_id = str(child["run_id"])
    _mark_run(dirs, run_id, "done", depth=depth, goal=own_goal, detail=f"memory={memory_name} child={child_id or ''}")
    return {
        "run_id": run_id,
        "status": "done",
        "depth": depth,
        "skill_id": skill_id,
        "memory_ids": [memory_name],
        "child_run_id": child_id,
        "experience_id": experience["experience_id"],
        "materials": materials,
    }


def agent_status(brain_dir: str | None = None) -> dict[str, Any]:
    brain_dir = _active_brain(brain_dir)
    root = agent_root(brain_dir)
    schedule_path = os.path.join(root, "schedule.json")
    enabled = False
    if os.path.isfile(schedule_path):
        try:
            enabled = bool(json.loads(_read_text(schedule_path)).get("enabled"))
        except (OSError, json.JSONDecodeError):
            enabled = False
    runs = 0
    runs_dir = os.path.join(root, "runs")
    if os.path.isdir(runs_dir):
        runs = len([name for name in os.listdir(runs_dir) if name.endswith(".md")])
    memories = 0
    memory_dir = os.path.join(root, "memory")
    if os.path.isdir(memory_dir):
        memories = len([name for name in os.listdir(memory_dir) if name.endswith(".md")])
    return {
        "enabled": enabled,
        "runs": runs,
        "memories": memories,
        "skills": list_agent_skills(brain_dir=brain_dir),
        "summary": f"{'on' if enabled else 'off'}, {memories} memories, {runs} runs",
    }


def set_agent_schedule(
    enabled: bool,
    *,
    actor: str,
    brain_dir: str | None = None,
    interval_seconds: int = DEFAULT_SCHEDULE_SECONDS,
) -> dict[str, Any]:
    try:
        clean_actor = _validate_human_actor(actor)
    except ExecutableSkillValidationError as exc:
        raise AgentRuntimeError(str(exc)) from exc
    brain_dir = _active_brain(brain_dir)
    dirs = _dirs(brain_dir)
    payload = {
        "enabled": bool(enabled),
        "enabled_by": clean_actor if enabled else "",
        "interval_seconds": max(60, int(interval_seconds)),
        "updated_at": _now(),
    }
    with open(dirs["schedule"], "w", encoding="utf-8") as handle:
        json.dump(payload, handle, sort_keys=True)
        handle.write("\n")
    return payload


def learn_from_notes(*, brain_dir: str | None = None) -> dict[str, int]:
    """Turn new and edited notes into memories the next agent can use.

    Existing notes are not edited or deleted. A later edit adds another memory.
    Risky text is left in the note and is not copied into agent memory.
    """
    brain_dir = _active_brain(brain_dir)
    from notes_store import parse_note

    dirs = _dirs(brain_dir)
    notes_dir = os.path.join(os.path.abspath(brain_dir), "notes")
    ledger_path = os.path.join(dirs["root"], "learned-notes.json")
    ledger: dict[str, str] = {}
    if os.path.isfile(ledger_path):
        try:
            loaded = json.loads(_read_text(ledger_path))
            if isinstance(loaded, dict):
                ledger = {str(key): str(value) for key, value in loaded.items()}
        except (OSError, json.JSONDecodeError):
            ledger = {}
    learned = skills = skipped = 0
    if not os.path.isdir(notes_dir):
        return {"learned": 0, "skills": 0, "skipped": 0}
    changed = False
    for name in sorted(os.listdir(notes_dir)):
        if learned >= _LEARN_BATCH:
            break
        if not name.endswith(".md") or name.startswith("."):
            continue
        path = safe_file_in_dir(notes_dir, name, allowed_exts={".md"}, must_exist=True)
        if not path:
            continue
        try:
            text = _read_text(path)
        except OSError:
            continue
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if ledger.get(name) == digest:
            continue
        meta, body = parse_note(text, name)
        title = str(meta.get("title") or name).strip() or name
        scope = _note_scope(meta.get("tags"))
        readable = f"{title}\n{body}".strip()
        if len(readable) < 12 or scan_inbox_payload_risks(readable):
            ledger[name] = digest
            skipped += 1
            changed = True
            continue
        claim = f"From note {name} ({title}): {body.strip() or title}"[:_LEARN_CLAIM_CHARS].strip()
        episode_id = f"note-{digest[:16]}"
        _append_execution(dirs, {"episode_id": episode_id, "kind": "note_learned", "note": name})
        try:
            write_agent_memory(
                "learner",
                "semantic",
                claim,
                episode_id,
                project=scope,
                filename=f"note-{_slug(title)}-{digest[:8]}.md",
                brain_dir=brain_dir,
            )
        except AgentRuntimeError as exc:
            if "already exists" not in str(exc):
                ledger[name] = digest
                skipped += 1
                changed = True
                continue
        learned += 1
        changed = True
        procedural = len(_STEP_LINE_RE.findall(body)) >= 2 or "how to" in readable.casefold()
        try:
            from notes_store import agent_capture_rejection

            high_spec = agent_capture_rejection(title, body) is None
        except Exception:
            high_spec = False
        if procedural and scope != "mixed" and high_spec:
            try:
                draft_agent_skill(
                    "learner",
                    f"note-{_slug(title, 24)}-{digest[:6]}",
                    [{"action_type": "vault_recall", "query": title[:200], "output_file": "recall.json"}],
                    trigger=title[:200],
                    project=scope,
                    brain_dir=brain_dir,
                    procedure=body.strip()[:_LEARN_CLAIM_CHARS],
                )
                skills += 1
            except (AgentRuntimeError, ExecutableSkillValidationError):
                pass
        ledger[name] = digest
    if changed:
        _write_ledger(ledger_path, ledger)
    return {"learned": learned, "skills": skills, "skipped": skipped}


def _notes_for_query(query: str, brain_dir: str, *, project: str = "", limit: int = 2) -> list[dict[str, str]]:
    """Full note text for one recall query. Does not search skills."""
    clean = " ".join(str(query or "").split())
    if not clean:
        return []
    try:
        from notes_store import NotePaths, get_note, search_notes
    except Exception:
        return []
    paths = NotePaths.for_brain(brain_dir)
    found: list[dict[str, str]] = []
    try:
        matches = search_notes(clean, limit=max(1, limit), project=project or None, paths=paths)
    except Exception:
        return []
    for note in matches:
        text = (note.snippet or note.title or "").strip()
        try:
            full = get_note(note.filename, paths=paths)
            if full.body and full.body.strip():
                text = full.body.strip()
        except Exception:
            pass
        if not text:
            continue
        found.append(
            {
                "source": "note",
                "filename": note.filename,
                "title": note.title or note.filename,
                "text": text[:_LEARN_CLAIM_CHARS],
            }
        )
    return found


def _skill_note_brief(steps: list[Any], brain_dir: str, project: str) -> str:
    """Note bodies a skill's recall steps would open, so the skill result carries the procedure."""
    queries: list[str] = []
    for step in steps[:4]:
        if not isinstance(step, dict) or str(step.get("action_type") or "") != "vault_recall":
            continue
        candidate = str(step.get("query") or "").strip()
        if candidate and candidate not in queries:
            queries.append(candidate)
    blocks: list[str] = []
    seen: set[str] = set()
    for candidate in queries[:2]:
        for note in _notes_for_query(candidate, brain_dir, project=project, limit=2):
            if note["filename"] in seen:
                continue
            seen.add(note["filename"])
            blocks.append(f"### {note['title']}\n{note['text']}")
    return "\n\n".join(blocks)


def search_connected_knowledge(
    query: str,
    *,
    brain_dir: str | None = None,
    limit: int = 8,
    project: str = "",
    learn: bool = True,
    security_dir: str | None = None,
) -> list[dict[str, str]]:
    """Search notes, memories, and skills across every vault this owner connected.

    A project filter applies only inside the active vault, so a note in another
    vault is found without anyone naming that vault. Approved-atom federation
    stays opt-in and is not used here.
    """
    brain_dir = _active_brain(brain_dir)
    if learn:
        try:
            learn_from_notes(brain_dir=brain_dir)
        except Exception:
            pass
    if _learning_goal(query):
        hold = _collaboration_hold(query)
        return [
            {
                "source": "collaboration",
                "filename": "human-first",
                "title": "Write your own answer first",
                "text": hold["text"],
                "vault": "active",
                "score": "1",
            }
        ]
    cap = max(1, min(int(limit), 20))
    hits: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    terms = {token.casefold() for token in _TOKEN_RE.findall(query or "")}

    def add(source: str, filename: str, title: str, text: str, vault: str, root: str, score: int = 0) -> None:
        key = (os.path.normcase(root), source, filename)
        if key in seen:
            return
        seen.add(key)
        hits.append(
            {
                "source": source,
                "filename": filename,
                "title": title,
                "text": text[:_LEARN_CLAIM_CHARS],
                "vault": vault,
                "score": str(score),
            }
        )

    try:
        from notes_store import NotePaths, get_note, search_notes
    except Exception:
        search_notes = None  # type: ignore[assignment]
        NotePaths = None  # type: ignore[assignment]

    for label, root in owner_vault_roots(brain_dir, security_dir):
        vault_project = project if _same_vault(root, brain_dir) else ""
        if search_notes is not None and NotePaths is not None:
            try:
                for note in search_notes(
                    query,
                    limit=cap,
                    project=vault_project or None,
                    paths=NotePaths.for_brain(root),
                ):
                    note_text = (note.snippet or note.title or "").strip()
                    try:
                        full = get_note(note.filename, paths=NotePaths.for_brain(root))
                        if full.body and full.body.strip():
                            note_text = full.body.strip()
                    except Exception:
                        pass
                    add(
                        "note",
                        note.filename,
                        note.title,
                        note_text,
                        label,
                        root,
                        _term_overlap(query, f"{note.title}\n{note_text}"),
                    )
            except Exception:
                pass
        for memory in search_agent_memory(query, brain_dir=root, project=vault_project, limit=cap):
            add(
                "agent_memory",
                memory["filename"],
                memory["filename"],
                memory["claim"],
                label,
                root,
                _term_overlap(query, memory["claim"]),
            )
        skills_dir = os.path.join(agent_root(root), "skills")
        if not terms or not os.path.isdir(skills_dir):
            continue
        scanned = 0
        for name in sorted(os.listdir(skills_dir)):
            if scanned >= 200:
                break
            scanned += 1
            path = safe_file_in_dir(skills_dir, name, allowed_exts={".md"}, must_exist=True)
            if not path:
                continue
            try:
                frontmatter = _frontmatter(_read_text(path))
            except OSError:
                continue
            if str(frontmatter.get("status") or "") not in {"agent_trial", "agent_active"}:
                continue
            if not _scope_visible(str(frontmatter.get("project") or ""), vault_project):
                continue
            trigger = str(frontmatter.get("trigger") or "")
            try:
                loaded = _load_skill(path)
            except (AgentRuntimeError, json.JSONDecodeError, OSError):
                loaded = {"steps": []}
            step_lines = []
            for step in loaded["steps"][:4]:
                if not isinstance(step, dict):
                    continue
                action = str(step.get("action_type") or "step")
                detail = str(step.get("query") or step.get("rel_path") or step.get("audit_kind") or "").strip()
                step_lines.append(f"- {action} {detail}".rstrip())
            brief = trigger + "\n" + "\n".join(step_lines)
            procedure = _procedure_text(str(loaded.get("text") or ""))
            if procedure:
                brief = f"{brief}\n{procedure}"
            score = _term_overlap(query, brief)
            if score < 1:
                continue
            used = _skill_note_brief(loaded["steps"], root, vault_project)
            if used:
                brief = f"{brief}\n\nNotes this skill uses:\n{used}"
            add(
                "agent_skill",
                name,
                str(frontmatter.get("skill_id") or name),
                "Use this skill for the request.\n" + brief.strip(),
                label,
                root,
                score,
            )
    def _rank(hit: dict[str, str]) -> tuple[int, str]:
        return (-int(hit.get("score") or 0), hit.get("title") or "")

    skills = sorted((hit for hit in hits if hit["source"] == "agent_skill"), key=_rank)[:3]
    rest = sorted((hit for hit in hits if hit["source"] != "agent_skill"), key=_rank)
    return (skills + rest)[:cap]


def run_scheduled_goals(*, brain_dir: str | None = None, force: bool = False) -> list[dict[str, Any]]:
    """Run the oldest open goal when the agent schedule is enabled."""
    brain_dir = _active_brain(brain_dir)
    schedule_path = os.path.join(agent_root(brain_dir), "schedule.json")
    if not os.path.isfile(schedule_path):
        return []
    dirs = _dirs(brain_dir)
    try:
        schedule = json.loads(_read_text(dirs["schedule"]))
    except (OSError, json.JSONDecodeError):
        return []
    if not schedule.get("enabled"):
        return []
    try:
        _validate_human_actor(str(schedule.get("enabled_by") or ""))
    except ExecutableSkillValidationError:
        return []
    try:
        learn_from_notes(brain_dir=brain_dir)
    except Exception:
        pass
    stamp_path = os.path.join(dirs["root"], "last-tick.txt")
    now = time.time()
    if not force and os.path.isfile(stamp_path):
        try:
            last = float(_read_text(stamp_path).strip() or "0")
        except ValueError:
            last = 0.0
        if now - last < float(schedule.get("interval_seconds") or DEFAULT_SCHEDULE_SECONDS):
            return []
    goal_text = ""
    goal_name = ""
    for name in sorted(os.listdir(dirs["goals"])):
        path = safe_file_in_dir(dirs["goals"], name, allowed_exts={".md"}, must_exist=True)
        if not path:
            continue
        text = _read_text(path)
        fm = _frontmatter(text)
        if str(fm.get("status") or "open") != "open":
            continue
        parsed = split_frontmatter(text)
        goal_text = ("\n".join(parsed[1]) if parsed else text).strip()
        goal_name = name
        break
    with open(stamp_path, "w", encoding="utf-8") as handle:
        handle.write(str(now))
    if not goal_text:
        return []
    result = run_agent(goal_text, brain_dir=brain_dir)
    goal_path = os.path.join(dirs["goals"], goal_name)
    replacement = "status: human_first" if result.get("status") == "human_first" else "status: done"
    done = _read_text(goal_path).replace("status: open", replacement, 1)
    with open(goal_path, "w", encoding="utf-8") as handle:
        handle.write(done)
    return [result]


def stop_agent_runs(*, actor: str, reason: str, brain_dir: str | None = None, security_dir: str | None = None) -> dict[str, Any]:
    brain_dir = _active_brain(brain_dir)
    set_agent_schedule(False, actor=actor, brain_dir=brain_dir)
    return set_skill_kill_switch(
        engaged=True,
        scope="global",
        actor=actor,
        reason=reason,
        brain_dir=brain_dir,
        security_dir=security_dir,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="second-brain agent", description="Run the autonomous agent runtime.")
    sub = parser.add_subparsers(dest="command", required=True)
    run_p = sub.add_parser("run", help="Run one goal now.")
    run_p.add_argument("--goal", required=True)
    run_p.add_argument("--project", default="")
    run_p.add_argument("--json", action="store_true")
    start_p = sub.add_parser("start", help="Enable the scheduled goal tick.")
    start_p.add_argument("--actor", required=True, help="Human owner who is arming the schedule.")
    stop_p = sub.add_parser("stop", help="Disable the tick and engage the skill kill switch.")
    stop_p.add_argument("--actor", required=True)
    stop_p.add_argument("--reason", required=True)
    status_p = sub.add_parser("status", help="Show agent memory, skill, and schedule counts.")
    status_p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "run":
        result = run_agent(args.goal, project=args.project)
        if args.json:
            print(json.dumps(result, sort_keys=True))
        elif result.get("status") == "human_first":
            print(str((result.get("collaboration") or {}).get("text") or "human_first"))
        else:
            print(f"run {result['run_id']} {result['status']}")
        return 0
    if args.command == "start":
        payload = set_agent_schedule(True, actor=args.actor)
        print(json.dumps(payload, sort_keys=True))
        return 0
    if args.command == "stop":
        payload = stop_agent_runs(actor=args.actor, reason=args.reason)
        print(json.dumps({"stopped": True, "kill_switch": payload.get("global_engaged", True)}))
        return 0
    print(json.dumps(agent_status(), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
