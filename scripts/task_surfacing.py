# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""What a learning or completion task shows the human.

Learning tasks show the human's own draft and one pointed-question slot.
The vault procedure stays off that surface until the critique step.
Completion tasks show the skill steps.

This module is only the human-visible projection. It does not rank retrieval,
choose an inference mode, check vault paths, or measure answers.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass


class SurfacingContractError(ValueError):
    """The task cannot be shown without breaking the human-visible contract."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


_ALLOWED_KEYS = frozenset(
    {
        "kind",
        "step",
        "human_draft",
        "pointed_question",
        "vault_procedure",
        "skill_steps",
    }
)


@dataclass(frozen=True)
class HumanSurface:
    """The only task fields a human surface may render."""

    task_kind: str
    step: str
    human_draft: str | None
    pointed_question_slots: int
    pointed_question: str | None
    skill_steps: tuple[str, ...] | None
    vault_procedure: tuple[str, ...] | None

    def public_payload(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "task_kind": self.task_kind,
            "step": self.step,
            "pointed_question_slots": self.pointed_question_slots,
            "shows_vault_procedure": self.vault_procedure is not None,
            "shows_skill_steps": self.skill_steps is not None,
        }
        if self.task_kind == "learning":
            payload["human_draft"] = "" if self.human_draft is None else self.human_draft
            payload["pointed_question"] = "" if self.pointed_question is None else self.pointed_question
            if self.vault_procedure is not None:
                payload["vault_procedure"] = list(self.vault_procedure)
        elif self.task_kind == "completion":
            payload["skill_steps"] = list(self.skill_steps or ())
        return payload


def present_to_human(payload: Mapping[str, object]) -> HumanSurface:
    """Project a task onto the fields the human is allowed to see."""
    if not isinstance(payload, Mapping):
        raise SurfacingContractError("payload")
    extra = [str(key) for key in payload if str(key) not in _ALLOWED_KEYS]
    if extra:
        raise SurfacingContractError("extra_key:" + ",".join(sorted(extra)))

    kind = payload.get("kind")
    if kind not in ("learning", "completion"):
        raise SurfacingContractError("kind")
    step = payload.get("step")
    if kind == "learning" and step not in ("attempt", "critique"):
        raise SurfacingContractError("learning_step")
    if kind == "completion" and step != "work":
        raise SurfacingContractError("completion_step")

    draft = _text(payload, "human_draft", "draft_type")
    question = _text(payload, "pointed_question", "question_type")
    procedure = _steps(payload, "vault_procedure", "procedure_type")
    skill_steps = _steps(payload, "skill_steps", "skill_steps_type")

    if kind == "learning":
        return HumanSurface(
            task_kind="learning",
            step=str(step),
            human_draft=draft,
            pointed_question_slots=1,
            pointed_question=question,
            skill_steps=None,
            vault_procedure=procedure if step == "critique" else None,
        )
    return HumanSurface(
        task_kind="completion",
        step="work",
        human_draft=None,
        pointed_question_slots=0,
        pointed_question=None,
        skill_steps=skill_steps,
        vault_procedure=None,
    )


def render_human_card(surface: HumanSurface) -> str:
    """Plain-text card a terminal or page can show the human."""
    if surface.task_kind == "learning":
        lines = [
            "Learning task",
            f"Step: {surface.step}",
            "",
            "Your draft:",
            "" if surface.human_draft is None else surface.human_draft,
            "",
            "Pointed question:",
            "" if surface.pointed_question is None else surface.pointed_question,
        ]
        if surface.vault_procedure is not None:
            lines.extend(["", "Vault procedure:"])
            lines.extend(f"{index}. {step}" for index, step in enumerate(surface.vault_procedure, start=1))
        return "\n".join(lines) + "\n"
    if surface.task_kind == "completion":
        lines = [
            "Completion task",
            f"Step: {surface.step}",
            "",
            "Skill steps:",
        ]
        lines.extend(f"{index}. {step}" for index, step in enumerate(surface.skill_steps or (), start=1))
        return "\n".join(lines) + "\n"
    raise SurfacingContractError("kind")


def _text(payload: Mapping[str, object], key: str, code: str) -> str:
    if key not in payload or payload[key] is None:
        return ""
    value = payload[key]
    if not isinstance(value, str):
        raise SurfacingContractError(code)
    return value


def _steps(payload: Mapping[str, object], key: str, code: str) -> tuple[str, ...]:
    if key not in payload or payload[key] is None:
        return ()
    value = payload[key]
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise SurfacingContractError(code)
    steps: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise SurfacingContractError(code)
        steps.append(item)
    return tuple(steps)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="second-brain task",
        description="Show a learning or completion task to the human.",
    )
    parser.add_argument("--json", action="store_true", help="Print the public JSON payload.")
    parser.add_argument("--payload", help="Task JSON object. Otherwise read a file path or stdin.")
    parser.add_argument("path", nargs="?", help="JSON file describing the task.")
    args = parser.parse_args(argv)
    try:
        if args.payload is not None:
            raw = args.payload
        elif args.path:
            with open(args.path, encoding="utf-8") as handle:
                raw = handle.read()
        else:
            raw = sys.stdin.read()
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise SurfacingContractError("payload")
        shown = present_to_human(data)
    except SurfacingContractError as exc:
        print(f"surfacing_contract:{exc.code}", file=sys.stderr)
        return 2
    except (json.JSONDecodeError, OSError):
        print("surfacing_contract:payload", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(shown.public_payload(), ensure_ascii=False, indent=2))
    else:
        sys.stdout.write(render_human_card(shown))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
