"""Stage 1 v2 independent checker package (PR-1a: partial slice, accepts nothing)."""
from . import envelope

__all__ = ["verify_certificate"]


def verify_certificate(question: str, certificate: dict, answer: str) -> bool:
    """PR-1a partial slice: always False (fail closed) until the accepting scalar slice lands."""
    try:
        envelope.envelope_ok(question, certificate, answer, ("arithmetic",))
    except Exception:
        return False
    return False
