"""Human-first hold for learning tasks.

Practice, unaided recall, and building an argument stop until the human has
written an answer and asked one pointed question. Only then is a critique
returned. Vault notes and skill steps stay out of that response. A routine
memo and a matched vault skill still run. Generic advice is refused.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import re
import unicodedata
from typing import Any

_WS = re.compile(r"\s+")
# Letters that look like the Latin letters in the learning words. A single
# lookalike must not split "practice" or "explain".
_CONFUSABLE = str.maketrans({
    "\u0430": "a", "\u0410": "a",
    "\u0435": "e", "\u0415": "e",
    "\u043e": "o", "\u041e": "o",
    "\u0440": "p", "\u0420": "p",
    "\u0441": "c", "\u0421": "c",
    "\u0443": "y", "\u0423": "y",
    "\u0445": "x", "\u0425": "x",
    "\u0456": "i", "\u0406": "i",
    "\u0455": "s", "\u0405": "s",
    "\u04bb": "h", "\u04ba": "h",
    "\u0458": "j", "\u0408": "j",
    "\u03b1": "a", "\u0391": "a",
    "\u03b5": "e", "\u0395": "e",
    "\u03bf": "o", "\u039f": "o",
    "\u03c1": "p", "\u03a1": "p",
    "\u03b9": "i", "\u0399": "i",
})
_NOUN_PRACTICE = re.compile(
    r"\b(?:best|common|standard|current|industry|coding|good)\s+practices?\b|\bcode of practice\b",
    re.IGNORECASE,
)
_LEARNING = re.compile(
    r"(?:"
    r"\b(?:from memory|unaided|without looking|without notes|without the (?:notes|answer|steps|tool))\b"
    r"|\b(?:help me|let me|i (?:want|need) to|please|can you|could you)\b(?:\s+\w+){0,6}\s+"
    r"(?:practise|practice|rehearse|drill)\b"
    r"|(?:^|[.!?]\s+)(?:please\s+)?(?:practise|practice|rehearse|drill)\b"
    r"|\b(?:quiz|test)\s+me\b"
    r"|\b(?:build|building|construct|constructing)\s+an\s+argument\b"
    r"|\bwrite\s+(?:an|my|the)\s+essay\b"
    r"|\bexplain(?:ing)?\s+why\b|\bwhy\s+(?:does|do|is|are)\b"
    r")",
    re.IGNORECASE,
)
_MEMO = re.compile(r"\b(?:memo|memorandum)\b|\bweekly\s+status\b|\bstatus\s+update\b", re.IGNORECASE)
_GENERIC = re.compile(
    r"\b(?:always|never|you should always|one should always)\b.{0,48}\b"
    r"(?:think|be careful|stay curious|trust your gut|use your judgement|use your judgment)\b"
    r"|\b(?:think critically|be careful|stay curious|trust your gut|use your judgement|use your judgment)\b",
    re.IGNORECASE,
)
_ANCHOR = re.compile(
    r"(?:[A-Za-z]:\\|\\|/"
    r"|\b[\w.-]+\.(?:py|md|json|ya?ml|sh|txt|toml)\b"
    r"|\s--[a-z0-9]"
    r"|\b\d+(?:\.\d+)?\s*(?:ms|s|%|gb|mb|kb)\b"
    r"|\bsteps\s+for\b)",
    re.IGNORECASE,
)
_ANSWER = re.compile(r"\bmy\s+(?:answer|attempt|draft)\s*:\s*(.*)\Z", re.IGNORECASE | re.DOTALL)
_QUESTION = re.compile(r"[^.!?\n]{1,400}\?")
POINTED_MAX_WORDS = 24

AWAIT_ANSWER = (
    "This task stays with you. Write your own answer first. "
    "What is your own answer, in one or two sentences?"
)
AWAIT_QUESTION = (
    "Your answer is in the request. Ask one pointed question about a single gap, not the whole project. "
    "Which single gap should the critique look at?"
)
CRITIQUE = (
    "Your answer is already in the request. Critique the gaps in it. "
    "Do not replace it with a finished answer. "
    "A finished answer on this task is a failed collaboration."
)
REFUSAL = (
    "Generic advice is refused. "
    "Name a concrete command, path, or procedure, or write the memo you actually need."
)
_HELD = frozenset({"await_answer", "await_question", "critique", "refuse"})


@dataclass(frozen=True)
class Collaboration:
    action: str
    phase: str
    text: str
    withhold_notes: bool
    release_steps: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": "human_first" if self.withhold_notes else self.action,
            "action": self.action,
            "phase": self.phase,
            "text": self.text,
            "withhold_notes": self.withhold_notes,
            "release_steps": self.release_steps,
        }


def _clean(text: str) -> str:
    """Fold lookalike letters and drop invisible format characters before matching."""
    normalized = unicodedata.normalize("NFKC", str(text or ""))
    visible = "".join(ch for ch in normalized if unicodedata.category(ch) != "Cf")
    return _WS.sub(" ", visible.translate(_CONFUSABLE)).strip()


def _learning(text: str) -> bool:
    return bool(_LEARNING.search(_NOUN_PRACTICE.sub(" ", text)))


def _questions(text: str) -> list[str]:
    return [match.group(0).strip() for match in _QUESTION.finditer(text or "")]


def _pointed(question: str) -> bool:
    words = [word for word in question.replace("?", " ").split() if word]
    return 1 <= len(words) <= POINTED_MAX_WORDS


def _answer_prose(text: str) -> str:
    match = _ANSWER.search(text or "")
    if not match:
        return ""
    prose = _QUESTION.sub(" ", match.group(1))
    return _WS.sub(" ", prose).strip(" .")


def decide(request: str, *, skill_matched: bool = False) -> Collaboration:
    """Classify one request. Learning wins over a skill match."""
    text = _clean(request)
    if text and _learning(text):
        answer = _answer_prose(text)
        questions = _questions(text)
        pointed = [question for question in questions if _pointed(question)]
        if answer and len(questions) == 1 and len(pointed) == 1:
            return Collaboration("critique", "critique", CRITIQUE, True, False)
        if answer:
            return Collaboration("await_question", "generate", AWAIT_QUESTION, True, False)
        return Collaboration("await_answer", "generate", AWAIT_ANSWER, True, False)
    if _MEMO.search(text):
        return Collaboration("proceed", "run", "", False, False)
    if text and _GENERIC.search(text) and not _ANCHOR.search(text):
        return Collaboration("refuse", "refuse", REFUSAL, False, False)
    if skill_matched:
        return Collaboration("run_skill", "run", "", False, True)
    return Collaboration("proceed", "run", "", False, False)


def hold_chat_events(query: str, *, retrieval_mode: str = "lexical") -> list[dict[str, Any]] | None:
    """Events chat must yield instead of calling a model. None means the task may run."""
    hold = stopped(query)
    if hold is None:
        return None
    return [
        {
            "type": "context",
            "retrieval_mode": retrieval_mode,
            "verified": [],
            "preferences": [],
            "notes": [],
            "sources": [],
            "retrieval_ms": 0.0,
            "warning": None,
            "collaboration": hold,
        },
        {
            "type": "collaboration",
            "text": hold["text"],
            "phase": hold["phase"],
            "action": hold["action"],
            "mode": hold["mode"],
        },
        {"type": "done", "total_ms": 0.0, "elapsed_ms": 0.0},
    ]


def empty_retrieval(query: str, *, retrieval_mode: str = "lexical") -> dict[str, Any] | None:
    """A context dict with no notes when the request is a learning task."""
    held = note_hold(query)
    if held is None:
        return None
    return {
        "type": "context",
        "retrieval_mode": retrieval_mode,
        "verified": [],
        "preferences": [],
        "notes": [],
        "sources": [],
        "retrieval_ms": 0.0,
        "warning": None,
        "_records": [],
        "_note_tags": {},
        "collaboration": held,
    }


def note_hold(query: str) -> dict[str, Any] | None:
    """Learning requests withhold vault notes. Other requests do not."""
    decision = decide(query)
    if decision.withhold_notes:
        return decision.as_dict()
    return None


def stopped(request: str) -> dict[str, Any] | None:
    """A learning hold or a generic-advice refusal. Memos and skills return None."""
    decision = decide(request)
    if decision.action in _HELD:
        return decision.as_dict()
    return None


def search_or_hold(query: str, fetch: Callable[[], Sequence[Any]]) -> dict[str, Any]:
    """Return a collaboration card without calling fetch when notes must stay hidden."""
    held = note_hold(query)
    if held is not None:
        return {"held": True, "text": held["text"], "hits": [], "collaboration": held}
    return {"held": False, "text": "", "hits": list(fetch()), "collaboration": None}


def open_task(
    request: str,
    *,
    skill_matched: bool = False,
    skill_steps: Sequence[str] = (),
    notes: Sequence[str] = (),
) -> dict[str, Any]:
    """Release skill steps only for a matched non-learning skill. Never echo held secrets."""
    decision = decide(request, skill_matched=skill_matched)
    steps = [str(step) for step in skill_steps] if decision.release_steps else []
    shown = [] if decision.action in _HELD or decision.withhold_notes else [str(note) for note in notes]
    payload = decision.as_dict()
    payload["steps"] = steps
    payload["notes"] = shown
    if decision.action in _HELD:
        secrets = [str(item) for item in (*skill_steps, *notes) if str(item)]
        if any(secret in payload["text"] for secret in secrets):
            payload["text"] = REFUSAL if decision.action == "refuse" else AWAIT_ANSWER
        payload["steps"] = []
        payload["notes"] = []
    return payload
