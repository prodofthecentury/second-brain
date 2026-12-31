# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Agent skill practice.

A matching skill runs only through the closed action catalog. Its procedure is
returned together with the note bodies ``vault_recall`` opened. Practicing from
agent memory does not return those steps. A run that opens no note body does
not count as success.

Caps: depth 3, steps 24, time 600 seconds.
"""

from __future__ import annotations

import datetime
import json
import math
import os
from pathlib import Path
import re
import uuid

from atom_mutator import review_lock
from executable_skills import (
    ALLOWED_ACTION_TYPES,
    ExecutableSkillValidationError,
    GENESIS_EXECUTION_HASH,
    _canonical_json,
    _clamp_timeout_seconds,
    _normalize_skill_id,
    _resolve_vault_dirs,
    _sha256_text,
    _validate_and_normalize_step_actions,
    _validate_input_schema,
    _validate_runtime_inputs,
    execute_closed_action_plan,
)
from lexical_store import LexicalIndexUnavailable
from memory_format import split_frontmatter
from memory_review import parse_frontmatter_values
from notes_store import NoteError, NotePaths, get_note, search_notes

DEPTH_CAP = 3
STEP_CAP = 24
TIME_CAP_SECONDS = 600
_SELECTABLE_STATUSES = frozenset({"agent_trial", "agent_active"})
_ACTOR_RE = re.compile(r"^agent_runtime:[a-z][a-z0-9_-]{0,40}$")
_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")
_STOP_WORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "when",
        "that",
        "this",
        "from",
        "into",
        "your",
        "have",
        "will",
        "please",
    }
)
_FENCE_RE = re.compile(r"```json\s*\n(.*?)\n```", re.DOTALL)
_NUMBERED_RE = re.compile(r"^(\d+)\.\s+(.*)$")


class SkillRuntimeError(ValueError):
    """Raised when agent skill practice violates its contract."""


class SkillRuntimeCapError(SkillRuntimeError):
    """Raised when depth, step, or time caps refuse a practice call."""


def _agent_root(brain_dir: str) -> str:
    root = os.path.abspath(brain_dir)
    owner = os.path.abspath(os.path.join(root, "6-skills"))
    agent = os.path.abspath(os.path.join(root, "7-agent"))
    if os.path.normcase(agent) == os.path.normcase(owner):
        raise SkillRuntimeError("Agent skill store collided with the owner skill store.")
    return agent


def _refuse_owner_store(path: str, brain_dir: str) -> None:
    owner = os.path.abspath(os.path.join(brain_dir, "6-skills"))
    target = os.path.abspath(path)
    try:
        common = os.path.commonpath([owner, target])
    except ValueError:
        return
    if os.path.normcase(common) == os.path.normcase(owner):
        raise SkillRuntimeError("Agent runtime cannot read or write the owner skill store.")


def _skills_dir(brain_dir: str) -> str:
    path = os.path.join(_agent_root(brain_dir), "skills")
    _refuse_owner_store(path, brain_dir)
    return path


def _memory_dir(brain_dir: str) -> str:
    return os.path.join(_agent_root(brain_dir), "memory")


def _ledger_path(brain_dir: str) -> str:
    return os.path.join(_agent_root(brain_dir), "skill-successes.json")


def _execution_log_path(brain_dir: str) -> str:
    return os.path.join(_agent_root(brain_dir), "executions.jsonl")


def _lock_path(brain_dir: str) -> str:
    return os.path.join(os.path.abspath(brain_dir), ".sidecar", "writer.lock")


def _terms(text: str) -> set[str]:
    return {
        token.casefold()
        for token in _TOKEN_RE.findall(str(text or ""))
        if len(token) > 2 and token.casefold() not in _STOP_WORDS
    }


def _overlaps(left: str, right: str) -> bool:
    trigger_terms = _terms(left)
    goal_terms = _terms(right)
    if not trigger_terms or not goal_terms:
        return False
    needed = 1 if len(trigger_terms) == 1 else 2
    return len(trigger_terms & goal_terms) >= needed


def _require_actor(actor: str) -> str:
    cleaned = str(actor or "").strip()
    if not _ACTOR_RE.fullmatch(cleaned):
        raise SkillRuntimeError("Agent skill practice requires an agent_runtime actor.")
    return cleaned


def _enforce_call_caps(*, depth: object, max_steps: object, max_seconds: object) -> tuple[int, int, float]:
    if isinstance(depth, bool) or not isinstance(depth, int):
        raise SkillRuntimeError("depth must be an integer.")
    if depth < 1:
        raise SkillRuntimeError("depth must be at least 1.")
    if depth > DEPTH_CAP:
        raise SkillRuntimeCapError(f"depth exceeds cap {DEPTH_CAP}.")

    if isinstance(max_steps, bool) or not isinstance(max_steps, int):
        raise SkillRuntimeError("max_steps must be an integer.")
    if max_steps < 1:
        raise SkillRuntimeError("max_steps must be at least 1.")
    if max_steps > STEP_CAP:
        raise SkillRuntimeCapError(f"max_steps exceeds cap {STEP_CAP}.")

    if isinstance(max_seconds, bool) or not isinstance(max_seconds, (int, float)):
        raise SkillRuntimeError("max_seconds must be a number.")
    seconds = float(max_seconds)
    if not math.isfinite(seconds) or seconds <= 0:
        raise SkillRuntimeError("max_seconds must be a positive finite number.")
    if seconds > TIME_CAP_SECONDS:
        raise SkillRuntimeCapError(f"max_seconds exceeds cap {TIME_CAP_SECONDS}.")
    return depth, max_steps, seconds


def _procedure_lines(section: str) -> list[str]:
    lines: list[str] = []
    for raw in section.splitlines():
        if raw.strip().startswith("```"):
            break
        match = _NUMBERED_RE.match(raw.strip())
        if match:
            lines.append(match.group(2).strip())
    return lines


def _projects_agree(skill_project: str, requested: str) -> bool:
    if not requested:
        return True
    if not skill_project:
        return False
    return skill_project.strip() == requested.strip()


def install_agent_skill(
    *,
    skill_id: str,
    title: str,
    trigger: str,
    procedure: list[str],
    step_actions: list[dict[str, object]],
    brain_dir: str,
    project: str = "",
    timeout_seconds: float = 30,
    actor: str = "agent_runtime:practice",
    input_schema: dict[str, dict[str, object]] | None = None,
) -> dict[str, object]:
    """Validate and store one agent skill under ``brain/7-agent/skills``."""
    clean_actor = _require_actor(actor)
    norm_id = _normalize_skill_id(skill_id)
    clean_trigger = " ".join(str(trigger or "").split())
    clean_title = " ".join(str(title or "").split())
    if not clean_trigger or not clean_title:
        raise SkillRuntimeError("Agent skill requires a title and a trigger.")
    if not isinstance(procedure, list) or not procedure or not all(isinstance(item, str) and item.strip() for item in procedure):
        raise SkillRuntimeError("procedure must be a non-empty list of strings.")
    if len(procedure) > STEP_CAP:
        raise SkillRuntimeCapError(f"skill step count exceeds the step cap {STEP_CAP}.")
    schema = _validate_input_schema(input_schema)
    normalized = _validate_and_normalize_step_actions(step_actions, tuple(item.strip() for item in procedure), schema)
    if len(normalized) > STEP_CAP:
        raise SkillRuntimeCapError(f"skill step count exceeds the step cap {STEP_CAP}.")
    unknown = sorted({str(step["action_type"]) for step in normalized} - ALLOWED_ACTION_TYPES)
    if unknown:
        raise SkillRuntimeError("Agent skill uses an action outside the closed catalog.")
    timeout = _clamp_timeout_seconds(timeout_seconds)
    skills_dir = _skills_dir(brain_dir)
    os.makedirs(skills_dir, exist_ok=True)
    _refuse_owner_store(skills_dir, brain_dir)
    filename = f"{norm_id}.md"
    target = os.path.join(skills_dir, filename)
    _refuse_owner_store(target, brain_dir)
    if os.path.lexists(target):
        raise SkillRuntimeError(f"Agent skill {norm_id} already exists.")

    steps_json = json.dumps(normalized, indent=2, sort_keys=True, ensure_ascii=False)
    schema_json = json.dumps(schema, sort_keys=True, ensure_ascii=False)
    numbered = "\n".join(f"{idx}. {line.strip()}" for idx, line in enumerate(procedure, start=1))
    document = "\n".join(
        [
            "---",
            f"skill_id: {json.dumps(norm_id)}",
            "type: agent_skill",
            "skill_status: agent_trial",
            f"title: {json.dumps(clean_title, ensure_ascii=False)}",
            f"trigger: {json.dumps(clean_trigger, ensure_ascii=False)}",
            f"project: {json.dumps(project.strip(), ensure_ascii=False)}",
            f"authored_by: {json.dumps(clean_actor)}",
            f"timeout_seconds: {json.dumps(timeout)}",
            f"input_schema_json: {json.dumps(schema_json)}",
            "---",
            "",
            f"# {clean_title}",
            "",
            "## Backing Playbook & Governance",
            "- Agent skill. Owner promotion is not available to this actor.",
            "",
            "## Input Schema",
            "```json",
            json.dumps(schema, indent=2, sort_keys=True),
            "```",
            "",
            "## Ordered Sandboxed Steps",
            numbered,
            "",
            "```json",
            steps_json,
            "```",
            "",
            "## Expected Outputs & Verification",
            "- Opened note bodies from vault_recall.",
            "",
            "## Failure Modes & Rollback",
            "- Roll the workspace back when an assert or sandbox step fails.",
            "",
        ]
    )
    Path(target).write_text(document, encoding="utf-8")
    if os.name != "nt":
        os.chmod(target, 0o600)
    return {
        "skill_id": norm_id,
        "filename": filename,
        "sha256": _sha256_text(document),
        "status": "agent_trial",
    }


def _load_agent_skill(path: str, brain_dir: str) -> dict[str, object] | None:
    _refuse_owner_store(path, brain_dir)
    if not os.path.isfile(path) or os.path.islink(path):
        return None
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    parsed = split_frontmatter(text)
    if parsed is None:
        return None
    meta = parse_frontmatter_values(parsed[0])
    if str(meta.get("type") or "") != "agent_skill":
        return None
    body = "\n".join(parsed[1])
    steps_section = ""
    marker = "## Ordered Sandboxed Steps"
    start = body.find(marker)
    if start >= 0:
        rest = body[start + len(marker) :]
        nxt = rest.find("\n## ")
        steps_section = rest if nxt < 0 else rest[:nxt]
    procedure = _procedure_lines(steps_section)
    fence = _FENCE_RE.search(steps_section)
    if fence is None:
        return None
    try:
        raw_steps = json.loads(fence.group(1))
        schema_raw = json.loads(str(meta.get("input_schema_json") or "{}"))
        schema = _validate_input_schema(schema_raw if isinstance(schema_raw, dict) else {})
        normalized = _validate_and_normalize_step_actions(raw_steps, tuple(procedure), schema)
        timeout = _clamp_timeout_seconds(meta.get("timeout_seconds", 30))
    except (ExecutableSkillValidationError, json.JSONDecodeError, TypeError, ValueError):
        return None
    skill_id = str(meta.get("skill_id") or Path(path).stem)
    if skill_id != Path(path).stem:
        return None
    return {
        "skill_id": skill_id,
        "path": path,
        "title": str(meta.get("title") or skill_id),
        "trigger": str(meta.get("trigger") or ""),
        "project": str(meta.get("project") or ""),
        "status": str(meta.get("skill_status") or ""),
        "procedure": procedure,
        "steps": normalized,
        "input_schema": schema,
        "timeout_seconds": timeout,
    }


def _iter_skills(brain_dir: str) -> list[dict[str, object]]:
    skills_dir = _skills_dir(brain_dir)
    if not os.path.isdir(skills_dir):
        return []
    found: list[dict[str, object]] = []
    for name in sorted(os.listdir(skills_dir)):
        if not name.endswith(".md") or name.startswith("."):
            continue
        loaded = _load_agent_skill(os.path.join(skills_dir, name), brain_dir)
        if loaded is not None:
            found.append(loaded)
    return found


def _select_skill(
    goal: str,
    *,
    brain_dir: str,
    skill_id: str | None,
    project: str,
) -> dict[str, object] | None:
    if skill_id:
        norm = _normalize_skill_id(skill_id)
        path = os.path.join(_skills_dir(brain_dir), f"{norm}.md")
        _refuse_owner_store(path, brain_dir)
        loaded = _load_agent_skill(path, brain_dir) if os.path.isfile(path) else None
        if loaded is None:
            raise SkillRuntimeError("Agent skill was not found in the agent store.")
        if str(loaded["status"]) not in _SELECTABLE_STATUSES:
            return None
        if not _projects_agree(str(loaded["project"]), project):
            return None
        if not _overlaps(str(loaded["trigger"]), goal):
            return None
        return loaded

    best: dict[str, object] | None = None
    best_score = 0
    for loaded in _iter_skills(brain_dir):
        if str(loaded["status"]) not in _SELECTABLE_STATUSES:
            continue
        if not _projects_agree(str(loaded["project"]), project):
            continue
        if not _overlaps(str(loaded["trigger"]), goal):
            continue
        score = len(_terms(str(loaded["trigger"])) & _terms(goal))
        if best is None or score > best_score or (score == best_score and str(loaded["skill_id"]) < str(best["skill_id"])):
            best = loaded
            best_score = score
    return best


def _memory_matches(goal: str, *, brain_dir: str, project: str) -> list[dict[str, str]]:
    memory_dir = _memory_dir(brain_dir)
    if not os.path.isdir(memory_dir):
        return []
    matches: list[dict[str, str]] = []
    for name in sorted(os.listdir(memory_dir)):
        if not name.endswith(".md") or name.startswith("."):
            continue
        path = os.path.join(memory_dir, name)
        _refuse_owner_store(path, brain_dir)
        if not os.path.isfile(path) or os.path.islink(path):
            continue
        try:
            text = Path(path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        parsed = split_frontmatter(text)
        meta = parse_frontmatter_values(parsed[0]) if parsed else {}
        memory_type_tag = str(meta.get("type") or "agent_memory")
        if memory_type_tag != "agent_memory":
            continue
        memory_project = str(meta.get("project") or "")
        if project and memory_project and memory_project != project:
            continue
        if not _overlaps(text, goal):
            continue
        matches.append(
            {
                "filename": name,
                "memory_type": str(meta.get("memory_type") or "procedural"),
            }
        )
    return matches


def _withheld_result(*, source: str, status: str, depth: int, extra: dict[str, object] | None = None) -> dict[str, object]:
    result: dict[str, object] = {
        "source": source,
        "matched": False,
        "status": status,
        "success": False,
        "counted": False,
        "procedure": [],
        "note_bodies": [],
        "steps_withheld": True,
        "workspace_files": {},
        "step_results": [],
        "depth": depth,
    }
    if extra:
        result.update(extra)
    return result


def _open_notes(query: str, n_results: int, *, brain_dir: str, project: str) -> tuple[dict[str, object], list[dict[str, str]]]:
    paths = NotePaths.for_brain(brain_dir)
    try:
        hits = search_notes(query, limit=n_results, project=project or None, paths=paths)
    except (LexicalIndexUnavailable, NoteError, OSError):
        hits = []
    opened: list[dict[str, str]] = []
    results: list[dict[str, str]] = []
    for hit in hits:
        note = get_note(hit.filename, paths=paths)
        body = note.body or ""
        opened.append({"filename": note.filename, "body": body, "sha256": note.sha256})
        results.append(
            {
                "filename": note.filename,
                "sha256": note.sha256,
                "body": body,
                "origin": note.origin,
            }
        )
    payload = {"query": query, "count": len(opened), "results": results}
    return payload, opened


def _decode_workspace(files: dict[str, bytes]) -> dict[str, str]:
    return {name: data.decode("utf-8", errors="replace") for name, data in sorted(files.items())}


def _read_ledger(brain_dir: str) -> dict[str, object]:
    path = _ledger_path(brain_dir)
    if not os.path.isfile(path):
        return {"schema_version": 1, "skills": {}}
    try:
        loaded = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"schema_version": 1, "skills": {}}
    if not isinstance(loaded, dict) or not isinstance(loaded.get("skills"), dict):
        return {"schema_version": 1, "skills": {}}
    return loaded


def _write_ledger(brain_dir: str, ledger: dict[str, object]) -> None:
    path = _ledger_path(brain_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Path(path).write_text(json.dumps(ledger, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _set_skill_status(path: str, status: str) -> None:
    text = Path(path).read_text(encoding="utf-8")
    updated, count = re.subn(r"(?m)^skill_status:\s*\S+", f"skill_status: {status}", text, count=1)
    if count != 1:
        raise SkillRuntimeError("Agent skill is missing skill_status.")
    Path(path).write_text(updated, encoding="utf-8")


def _append_execution(brain_dir: str, payload: dict[str, object]) -> None:
    log_path = Path(_execution_log_path(brain_dir))
    os.makedirs(log_path.parent, exist_ok=True)
    prev = GENESIS_EXECUTION_HASH
    if log_path.is_file():
        last = ""
        for line in log_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                last = line
        if last:
            prev = str(json.loads(last).get("execution_sha256") or GENESIS_EXECUTION_HASH)
    record: dict[str, object] = {
        "schema_version": 1,
        "prev_execution_sha256": prev,
        **payload,
    }
    record["execution_sha256"] = _sha256_text(_canonical_json(record))
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(_canonical_json(record) + "\n")


def skill_success_count(skill_id: str, *, brain_dir: str) -> int:
    """Return how many practice runs of this skill counted as success."""
    norm = _normalize_skill_id(skill_id)
    skills = _read_ledger(brain_dir).get("skills", {})
    entry = skills.get(norm) if isinstance(skills, dict) else None
    if not isinstance(entry, dict):
        return 0
    counted = entry.get("counted", 0)
    return counted if isinstance(counted, int) and not isinstance(counted, bool) else 0


def read_agent_skill_status(skill_id: str, *, brain_dir: str) -> str:
    norm = _normalize_skill_id(skill_id)
    path = os.path.join(_skills_dir(brain_dir), f"{norm}.md")
    loaded = _load_agent_skill(path, brain_dir)
    if loaded is None:
        raise SkillRuntimeError("Agent skill was not found in the agent store.")
    return str(loaded["status"])


def _record_run(
    *,
    brain_dir: str,
    skill: dict[str, object],
    counted: bool,
    failed: bool,
    payload: dict[str, object],
) -> str:
    with review_lock(_lock_path(brain_dir)):
        ledger = _read_ledger(brain_dir)
        skills = ledger.setdefault("skills", {})
        if not isinstance(skills, dict):
            skills = {}
            ledger["skills"] = skills
        entry = skills.get(str(skill["skill_id"]))
        if not isinstance(entry, dict):
            entry = {"counted": 0, "streak": 0}
            skills[str(skill["skill_id"])] = entry
        status = str(skill["status"])
        if counted:
            entry["counted"] = int(entry.get("counted") or 0) + 1
            entry["streak"] = int(entry.get("streak") or 0) + 1
            status = "agent_active" if int(entry["streak"]) >= 3 else "agent_trial"
            _set_skill_status(str(skill["path"]), status)
        elif failed:
            entry["streak"] = 0
            status = "agent_suspended"
            _set_skill_status(str(skill["path"]), status)
        entry["status"] = status
        _write_ledger(brain_dir, ledger)
        _append_execution(brain_dir, payload)
        return status


def practice(
    goal: str,
    *,
    brain_dir: str,
    skill_id: str | None = None,
    depth: int = 1,
    max_steps: int = 8,
    max_seconds: float = 120,
    project: str = "",
    actor: str = "agent_runtime:practice",
    inputs: dict[str, object] | None = None,
    run_id: str | None = None,
) -> dict[str, object]:
    """Practice one goal.

    A skill whose trigger overlaps the goal runs the closed actions. The
    procedure and the opened note bodies are returned only when that run
    opened at least one non-empty note. Memory practice returns no steps.
    """
    clean_actor = _require_actor(actor)
    depth, max_steps, max_seconds = _enforce_call_caps(depth=depth, max_steps=max_steps, max_seconds=max_seconds)
    clean_goal = " ".join(str(goal or "").split())
    if not clean_goal:
        raise SkillRuntimeError("practice requires a goal.")
    _refuse_owner_store(_skills_dir(brain_dir), brain_dir)

    skill = _select_skill(clean_goal, brain_dir=brain_dir, skill_id=skill_id, project=project)
    if skill is None:
        memories = _memory_matches(clean_goal, brain_dir=brain_dir, project=project)
        if memories:
            return _withheld_result(
                source="memory",
                status="practiced_from_memory",
                depth=depth,
                extra={
                    "memory_matched": True,
                    "memory_ids": [item["filename"] for item in memories],
                    "memory_types": [item["memory_type"] for item in memories],
                },
            )
        return _withheld_result(source="none", status="no_match", depth=depth, extra={"memory_matched": False})

    steps = skill["steps"]
    if not isinstance(steps, list):
        raise SkillRuntimeError("Agent skill steps are unreadable.")
    if len(steps) > STEP_CAP or len(steps) > max_steps:
        raise SkillRuntimeCapError(f"skill step count exceeds the step cap {min(STEP_CAP, max_steps)}.")

    schema = skill["input_schema"] if isinstance(skill["input_schema"], dict) else {}
    validated = _validate_runtime_inputs(inputs, schema)
    skill_timeout = float(skill["timeout_seconds"])
    budget = min(skill_timeout, max_seconds)
    recall_project = project.strip() or str(skill["project"]).strip()
    dirs = _resolve_vault_dirs(brain_dir=brain_dir)
    security_dir = os.path.join(os.path.abspath(brain_dir), ".sidecar", "agent-security")
    projects = (recall_project,) if recall_project.startswith("project:") else ()

    def recall_opener(query: str, n_results: int) -> tuple[dict[str, object], list[dict[str, str]]]:
        return _open_notes(query, n_results, brain_dir=brain_dir, project=recall_project)

    outcome = execute_closed_action_plan(
        step_actions=steps,
        validated_inputs=validated,
        input_schema=schema,
        timeout_seconds=budget,
        max_output_bytes=65536,
        skill_id=str(skill["skill_id"]),
        dirs=dirs,
        security_dir=security_dir,
        skill_projects=projects,
        keep_sandbox_copy_dir=None,
        recall_opener=recall_opener,
    )
    sandbox_status = str(outcome["status"])
    opened_raw = outcome.get("opened_notes")
    opened: list[dict[str, str]] = []
    if isinstance(opened_raw, list):
        for item in opened_raw:
            if not isinstance(item, dict):
                continue
            body = str(item.get("body") or "")
            if not body.strip():
                continue
            opened.append(
                {
                    "filename": str(item.get("filename") or ""),
                    "body": body,
                    "sha256": str(item.get("sha256") or ""),
                }
            )
    failed = sandbox_status != "completed" or bool(outcome.get("rollback_executed")) or bool(outcome.get("killed_by_switch"))
    counted = sandbox_status == "completed" and not failed and bool(opened)
    public_status = "empty" if sandbox_status == "completed" and not counted else sandbox_status
    procedure = list(skill["procedure"]) if counted and isinstance(skill["procedure"], list) else []
    step_results = outcome.get("step_results") if isinstance(outcome.get("step_results"), list) else []
    workspace = outcome.get("workspace_files") if isinstance(outcome.get("workspace_files"), dict) else {}
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    final_status = _record_run(
        brain_dir=brain_dir,
        skill=skill,
        counted=counted,
        failed=failed,
        payload={
            "execution_id": run_id or f"run-{uuid.uuid4().hex[:12]}",
            "timestamp": now,
            "actor": clean_actor,
            "skill_id": skill["skill_id"],
            "status": public_status,
            "counted": counted,
            "depth": depth,
            "actions": [str(step.get("action_type")) for step in step_results if isinstance(step, dict)],
            "opened_filenames": [item["filename"] for item in opened] if counted else [],
        },
    )
    return {
        "source": "skill",
        "matched": True,
        "skill_id": skill["skill_id"],
        "status": public_status,
        "skill_status": final_status,
        "success": counted,
        "counted": counted,
        "procedure": procedure,
        "note_bodies": opened if counted else [],
        "steps_withheld": not counted,
        "workspace_files": _decode_workspace(workspace),
        "step_results": step_results,
        "depth": depth,
    }


def execute_agent_skill(
    skill_id: str,
    inputs: dict[str, object] | None = None,
    *,
    agent_id: str,
    run_id: str,
    goal: str,
    brain_dir: str,
    depth: int = 1,
    max_steps: int = 8,
    max_seconds: float = 120,
    project: str = "",
) -> dict[str, object]:
    """Run one agent skill for a goal. Owner ``6-skills/`` files are refused."""
    raw_actor = str(agent_id or "").strip()
    actor = raw_actor if raw_actor.startswith("agent_runtime:") else f"agent_runtime:{raw_actor}"
    return practice(
        goal,
        brain_dir=brain_dir,
        skill_id=skill_id,
        depth=depth,
        max_steps=max_steps,
        max_seconds=max_seconds,
        project=project,
        actor=actor,
        inputs=inputs,
        run_id=run_id,
    )
