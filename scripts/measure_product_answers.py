# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Fixed measurement of three answer outcomes.

Run:

    uv run --locked python scripts/measure_product_answers.py

The command takes no arguments. It observes the product twice and prints one
JSON object. The verdict is CONCLUSIVE when the two runs are identical and
INCONCLUSIVE when they differ. It does not pick a side, average the runs, or
replace a finer number with a coarser one.

The accepted Tier-2 answer budget in this report is 35 seconds. 45 seconds is
recorded only as an unaccepted proposal. The 90-case dataset is read and
reported; this command does not write it and does not relabel it.

Stdout is the canonical JSON document and nothing else. Exit 0 when the two
runs agree, 2 when they differ, and 1 when a probe cannot be completed.
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path


FIXED_COMMAND = "uv run --locked python scripts/measure_product_answers.py"

ACCEPTED_TIER2_ANSWER_BUDGET_S = 35
UNACCEPTED_TIER2_ANSWER_BUDGET_PROPOSAL_S = 45
UNACCEPTED_PROPOSAL_STATUS = "unaccepted"

VERDICT_CONCLUSIVE = "CONCLUSIVE"
VERDICT_INCONCLUSIVE = "INCONCLUSIVE"

HUMAN_OWNER_HOLD_MESSAGE = "Verification requires an explicit human owner actor."

RUN_FIELDS = (
    "abstain",
    "dataset_id",
    "dataset_status",
    "direct_answer",
    "human_first_hold",
    "product_tier2_8thread_answer_budget_ms",
)
BOOL_FIELDS = ("direct_answer", "abstain", "human_first_hold")
STR_FIELDS = ("dataset_id", "dataset_status")

_DIRECT_CLAIM = "Production deploys require a tested rollback plan."
_TIER2_8THREAD = {
    "os_name": "measurement",
    "os_release": "measurement",
    "architecture": "measurement",
    "cpu_threads": 8,
    "total_ram_gib": 16.0,
    "available_ram_gib": 8.0,
    "cpp_runtime_ready": False,
    "cpp_runtime_detail": "measurement",
    "gpu_backend": "none",
    "gpu_name": "",
    "vram_gib": 0.0,
    "ollama_reachable": True,
    "installed_ollama_models": ("qwen2.5-coder:7b",),
    "model_sizes_bytes": {"qwen2.5-coder:7b": 1_000_000_000},
}


class MeasurementError(Exception):
    """The measurer could not produce an exact report."""


def dataset_file() -> Path:
    return Path(__file__).resolve().parents[1] / "docs" / "retrieval-evaluation-proposed.json"


def exact_whole_number(value: object, name: str) -> int:
    """Return an int that is already whole. Refuse every other number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MeasurementError(f"{name} must be an int or an integral float")
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value) or not value.is_integer():
            raise MeasurementError(f"refusing to round {name}")
        if value == 0.0 and math.copysign(1.0, value) < 0:
            raise MeasurementError(f"refusing to round {name}")
        as_int = int(value)
        if as_int < 0:
            raise MeasurementError(f"{name} must be >= 0")
        if float(as_int) != value:
            raise MeasurementError(f"refusing to round {name}")
        return as_int
    as_int = int(value)
    if as_int < 0:
        raise MeasurementError(f"{name} must be >= 0")
    return as_int


def direct_answer_happened(*, events: list, model_calls: int) -> bool:
    if type(model_calls) is not int:
        raise MeasurementError("model_calls must be an int")
    if type(events) is not list:
        raise MeasurementError("events must be a list")
    if model_calls != 0:
        return False
    saw_claim = False
    for event in events:
        if type(event) is not dict:
            return False
        kind = event.get("type")
        if kind in {"abstain", "error", "token"}:
            return False
        if kind != "context":
            continue
        verified = event.get("verified") or []
        if type(verified) is not list:
            return False
        for item in verified:
            if type(item) is not dict:
                continue
            claim = item.get("claim")
            if type(claim) is str and claim != "" and not claim.isspace():
                saw_claim = True
    return saw_claim


def abstain_happened(*, events: list, model_calls: int) -> bool:
    if type(model_calls) is not int:
        raise MeasurementError("model_calls must be an int")
    if type(events) is not list:
        raise MeasurementError("events must be a list")
    if model_calls != 0:
        return False
    saw_abstain = False
    for event in events:
        if type(event) is not dict:
            return False
        kind = event.get("type")
        if kind in {"token", "error"}:
            return False
        if kind == "context":
            verified = event.get("verified") or []
            if type(verified) is not list:
                return False
            if len(verified) > 0:
                return False
        if kind == "abstain":
            text = event.get("text")
            if type(text) is not str or text == "":
                return False
            saw_abstain = True
    return saw_abstain


def human_first_hold_happened(
    *,
    agent_error: str | None,
    human_error: str | None,
    files_written: bool,
) -> bool:
    if type(files_written) is not bool:
        raise MeasurementError("files_written must be a bool")
    if agent_error is not None and type(agent_error) is not str:
        raise MeasurementError("agent_error must be a str or None")
    if human_error is not None and type(human_error) is not str:
        raise MeasurementError("human_error must be a str or None")
    return (
        agent_error == HUMAN_OWNER_HOLD_MESSAGE
        and human_error != HUMAN_OWNER_HOLD_MESSAGE
        and files_written is False
    )


def read_dataset_record(path: Path) -> dict[str, str]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if type(payload) is not dict:
        raise MeasurementError("dataset file must contain an object")
    dataset_id = payload.get("dataset_id")
    status = payload.get("status")
    if type(dataset_id) is not str or dataset_id == "" or type(status) is not str or status == "":
        raise MeasurementError("dataset file is missing dataset_id or status")
    return {"dataset_id": dataset_id, "dataset_status": status}


def read_product_tier2_8thread_answer_budget_ms() -> int:
    from hardware_profile import classify_hardware_tier

    profile = classify_hardware_tier(**_TIER2_8THREAD)
    return exact_whole_number(
        getattr(profile, "answer_p95_slo_ms", None),
        "product_tier2_8thread_answer_budget_ms",
    )


def validate_run(run: object) -> dict[str, object]:
    if type(run) is not dict:
        raise MeasurementError("a run must be a dict")
    if set(run) != set(RUN_FIELDS):
        raise MeasurementError("a run must contain exactly the measurement fields")
    cleaned: dict[str, object] = {}
    for name in BOOL_FIELDS:
        if type(run[name]) is not bool:
            raise MeasurementError(f"{name} must be a bool")
        cleaned[name] = run[name]
    for name in STR_FIELDS:
        if type(run[name]) is not str:
            raise MeasurementError(f"{name} must be a str")
        cleaned[name] = run[name]
    budget = run["product_tier2_8thread_answer_budget_ms"]
    if type(budget) is not int:
        raise MeasurementError("refusing to round product_tier2_8thread_answer_budget_ms")
    if budget < 0:
        raise MeasurementError("product_tier2_8thread_answer_budget_ms must be >= 0")
    cleaned["product_tier2_8thread_answer_budget_ms"] = budget
    return cleaned


def reject_nonexact_numbers(value: object, *, where: str) -> None:
    if isinstance(value, bool) or isinstance(value, (int, str)):
        return
    if isinstance(value, float):
        raise MeasurementError(f"refusing to round {where}")
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise MeasurementError(f"refusing to round {where}")
            reject_nonexact_numbers(item, where=f"{where}.{key}")
        return
    if type(value) is list:
        for index, item in enumerate(value):
            reject_nonexact_numbers(item, where=f"{where}[{index}]")
        return
    raise MeasurementError(f"{where} has unsupported value {type(value).__name__}")


def measure(runner: Callable[[], Mapping[str, object]]) -> dict[str, object]:
    first = validate_run(runner())
    second = validate_run(runner())
    conclusive = first == second
    report: dict[str, object] = {
        "accepted_tier2_answer_budget_s": ACCEPTED_TIER2_ANSWER_BUDGET_S,
        "runs": [dict(first), dict(second)],
        "tier2_answer_budget_proposal_s": UNACCEPTED_TIER2_ANSWER_BUDGET_PROPOSAL_S,
        "tier2_answer_budget_proposal_status": UNACCEPTED_PROPOSAL_STATUS,
        "verdict": VERDICT_CONCLUSIVE if conclusive else VERDICT_INCONCLUSIVE,
    }
    if conclusive:
        report["observed"] = dict(first)
    reject_nonexact_numbers(report, where="report")
    return report


def canonical_bytes(report: object) -> bytes:
    reject_nonexact_numbers(report, where="report")
    if type(report) is not dict:
        raise MeasurementError("report must be a dict")
    text = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return (text + "\n").encode("utf-8")


def _files(root: Path) -> tuple[str, ...]:
    return tuple(sorted(str(path.relative_to(root)) for path in root.rglob("*") if path.is_file()))


def _model_counters() -> tuple[dict[str, int], Callable, Callable]:
    calls = {"n": 0}

    def stream_fn(*_args: object, **_kwargs: object):
        calls["n"] += 1
        return iter(())

    def json_fn(*_args: object, **_kwargs: object) -> str:
        calls["n"] += 1
        return "{}"

    return calls, stream_fn, json_fn


def _chat(brain: Path, query: str) -> tuple[list, int]:
    from streaming_chat import ChatPaths, chat_events

    calls, stream_fn, json_fn = _model_counters()
    events = list(
        chat_events(
            query,
            mode="instant",
            paths=ChatPaths.for_brain(brain, policy_path=brain / "absent-host-policy.json"),
            stream_fn=stream_fn,
            json_fn=json_fn,
        )
    )
    return events, calls["n"]


def _prepare_brain(root: Path) -> None:
    for relative in ("0-raw/inbox", "2-atoms", "notes", ".sidecar"):
        (root / relative).mkdir(parents=True, exist_ok=True)


def _collect_direct_events() -> tuple[list, int]:
    from lexical_store import rebuild_lexical_index
    from notes_store import NotePaths, create_note, get_note, verify_note_excerpt

    with tempfile.TemporaryDirectory() as directory:
        brain = Path(directory)
        _prepare_brain(brain)
        paths = NotePaths.for_brain(str(brain))
        saved = create_note("Deploys", _DIRECT_CLAIM + "\nExtra.", paths=paths)
        note = get_note(str(saved["filename"]), paths=paths)
        verify_note_excerpt(
            str(saved["filename"]),
            _DIRECT_CLAIM,
            actor="owner",
            expected_note_sha256=str(note.sha256),
            paths=paths,
        )
        rebuild_lexical_index(str(brain / "2-atoms"), str(brain / ".sidecar" / "lexical.sqlite3"))
        return _chat(brain, "production deploys rollback")


def _collect_abstain_events() -> tuple[list, int]:
    from lexical_store import rebuild_lexical_index

    with tempfile.TemporaryDirectory() as directory:
        brain = Path(directory)
        _prepare_brain(brain)
        rebuild_lexical_index(str(brain / "2-atoms"), str(brain / ".sidecar" / "lexical.sqlite3"))
        return _chat(brain, "zzzzqqq unmatched token")


def probe_direct_answer() -> bool:
    try:
        events, model_calls = _collect_direct_events()
    except MeasurementError:
        raise
    except Exception as exc:
        raise MeasurementError(f"direct_answer probe failed: {type(exc).__name__}") from exc
    return direct_answer_happened(events=events, model_calls=model_calls)


def probe_abstain() -> bool:
    try:
        events, model_calls = _collect_abstain_events()
    except MeasurementError:
        raise
    except Exception as exc:
        raise MeasurementError(f"abstain probe failed: {type(exc).__name__}") from exc
    return abstain_happened(events=events, model_calls=model_calls)


def _verification_error(paths: object, actor: str) -> str | None:
    from notes_store import NoteError, verify_note_excerpt

    try:
        verify_note_excerpt(
            "missing.md",
            "x",
            actor=actor,
            expected_note_sha256="0" * 64,
            paths=paths,
        )
    except NoteError as exc:
        return str(exc)
    return None


def probe_human_first_hold() -> bool:
    from notes_store import NotePaths

    try:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = NotePaths.for_brain(directory)
            before = _files(root)
            agent_error = _verification_error(paths, "agent")
            human_error = _verification_error(paths, "owner")
            files_written = before != _files(root)
    except MeasurementError:
        raise
    except Exception as exc:
        raise MeasurementError(f"human_first_hold probe failed: {type(exc).__name__}") from exc
    return human_first_hold_happened(
        agent_error=agent_error,
        human_error=human_error,
        files_written=files_written,
    )


def observe_product_once() -> dict[str, object]:
    dataset = read_dataset_record(dataset_file())
    return {
        "direct_answer": probe_direct_answer(),
        "abstain": probe_abstain(),
        "human_first_hold": probe_human_first_hold(),
        "dataset_id": dataset["dataset_id"],
        "dataset_status": dataset["dataset_status"],
        "product_tier2_8thread_answer_budget_ms": read_product_tier2_8thread_answer_budget_ms(),
    }


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv:
        print("measure_product_answers accepts no arguments", file=sys.stderr)
        return 2
    try:
        report = measure(observe_product_once)
        payload = canonical_bytes(report)
    except MeasurementError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    sys.stdout.buffer.write(payload)
    return 0 if report["verdict"] == VERDICT_CONCLUSIVE else 2


if __name__ == "__main__":
    raise SystemExit(main())
