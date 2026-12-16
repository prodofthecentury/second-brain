#!/usr/bin/env python3
"""Decide whether gork may execute one formerly owner-only item.

The caller classifies the item. This module does not name repo items, read
git, or touch the network.

EXECUTE only when the actor is exactly "gork", the item is formerly
owner-only, it is not a secret, it is not a laptop push to master, HALT is
absent, the Overseer verdict is exactly "WORKED" for that exact sha, and the
Risk Gate line is a non-STOP clearance (exactly "GO", or "GO-WITH-CHANGES"
with an optional space and tail). Silence is WAIT. A STOP line is REFUSE.
HALT wins over every other result.
"""

from __future__ import annotations

EXECUTE = "EXECUTE"
WAIT = "WAIT"
REFUSE = "REFUSE"
HALT = "HALT"
OUT_OF_SCOPE = "OUT_OF_SCOPE"

_GORK = "gork"
_WORKED = "WORKED"
_STOP = "STOP"
_GO = "GO"
_GO_WITH_CHANGES = "GO-WITH-CHANGES"


def _blank(value: object) -> bool:
    return not isinstance(value, str) or value.strip() == ""


def _overseer_for_this_sha(verdict: object, overseer_sha: object, sha: object) -> str:
    """WORKED, OTHER, or SILENT for this action sha. A different sha is silence."""
    if _blank(verdict) or _blank(overseer_sha) or _blank(sha):
        return "SILENT"
    if overseer_sha != sha:
        return "SILENT"
    if verdict == _WORKED:
        return "WORKED"
    return "OTHER"


def _risk_kind(code: object) -> str:
    """CLEAR, STOP, SILENT, or OTHER. Only the documented one-line answers count."""
    if code is None or _blank(code):
        return "SILENT"
    if not isinstance(code, str):
        return "OTHER"
    if code == _STOP or code.startswith(_STOP + " "):
        return "STOP"
    if code == _GO:
        return "CLEAR"
    if code == _GO_WITH_CHANGES or code.startswith(_GO_WITH_CHANGES + " "):
        return "CLEAR"
    return "OTHER"


def decide(
    *,
    actor: object,
    sha: object,
    formerly_owner_only: object,
    secret: object,
    laptop_push_to_master: object,
    halt: object,
    overseer_verdict: object,
    overseer_sha: object,
    risk_gate: object,
) -> str:
    """Return EXECUTE, WAIT, REFUSE, HALT, or OUT_OF_SCOPE."""
    flags = (halt, secret, laptop_push_to_master, formerly_owner_only)
    if any(type(flag) is not bool for flag in flags) or not isinstance(actor, str):
        return REFUSE
    if halt:
        return HALT
    if secret or laptop_push_to_master:
        return REFUSE
    if not formerly_owner_only:
        return OUT_OF_SCOPE
    if actor != _GORK:
        return REFUSE
    overseer = _overseer_for_this_sha(overseer_verdict, overseer_sha, sha)
    risk = _risk_kind(risk_gate)
    if risk == "STOP" or overseer == "OTHER":
        return REFUSE
    if overseer == "WORKED" and risk == "CLEAR":
        return EXECUTE
    return WAIT
