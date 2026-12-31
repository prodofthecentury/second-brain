"""Stage 1 v2 independent checker package (PR-1f: accepts scalar arithmetic certificates only)."""
from . import envelope
from .align import CALC_LEADS, check_node, coverage_complete, frame
from .coverage import Proof, span_of
from .envelope import require
from .format import format_rational, has_decimal
from .literals import rat_out, same
from .replay import replay as replay_steps

__all__ = ["verify_certificate"]

FORMAT_KEYS = frozenset(("style", "prefer_decimal", "force_decimal", "unit_display", "rounding_mode", "rounding_places"))


def verify_certificate(question: str, certificate: dict, answer: str) -> bool:
    """True only if every scalar check passes and the formatted result equals answer. False on any rejection or error."""
    try:
        envelope.envelope_ok(question, certificate, answer, ("arithmetic",))
        ir = certificate["ir"]
        proof = Proof(question)
        start, end = span_of(ir)
        frame(proof, start, end, CALC_LEADS, True)
        check_node(proof, ir, 1)
        coverage_complete(proof)
        value = replay_steps(ir, certificate["steps"])
        require(same(certificate["result"], rat_out(value)))
        spec = certificate["format_spec"]
        expected = {
            "style": "bare_number", "prefer_decimal": has_decimal(ir), "force_decimal": False,
            "unit_display": None, "rounding_mode": None, "rounding_places": None,
        }
        require(type(spec) is dict and spec.keys() == FORMAT_KEYS and same(spec, expected))
        return format_rational(value, spec["prefer_decimal"]) == answer
    except Exception:
        pass
    return False
