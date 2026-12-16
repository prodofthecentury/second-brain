# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Split a recall query into the original question plus at most three clauses.

The planner is lexical. It does not call a model, embed text, or walk the graph.
"""

from __future__ import annotations

import re

from lexical_store import FTS_STOP_WORDS, TOKEN_PATTERN


# Original query, then at most this many clauses. Extra clauses are ignored.
MAX_PLANNED_CLAUSES = 3

# Separators are the whitespace-bounded words the clause planner is allowed to split on,
# plus a semicolon. "android" and "versus" inside a token are not separators.
_CLAUSE_SEPARATOR = re.compile(r"(?i)(?:\s+(?:and|versus|vs)\s+|;)")


def _content_terms(text: str) -> set[str]:
    """Non-stopword tokens, using the same token and stop list as trusted recall."""
    return {
        term.casefold()
        for term in TOKEN_PATTERN.findall(str(text or ""))
        if term.casefold() not in FTS_STOP_WORDS and len(term) > 1
    }


def plan_subqueries(query: str) -> tuple[str, ...]:
    """Return the original query, then each kept clause.

    Length is 0 for an empty query, 1 when the query does not split (or every
    considered clause is shorter than two content terms), and at most 4 when it
    does: the original plus the first three clauses. A clause with fewer than
    two non-stopword terms is dropped. Later clauses are not pulled forward to
    fill that slot, and pieces are not split again.
    """
    stripped = " ".join(str(query or "").split())
    if not stripped:
        return ()
    pieces = [piece.strip() for piece in _CLAUSE_SEPARATOR.split(stripped) if piece.strip()]
    if len(pieces) <= 1:
        return (stripped,)
    kept: list[str] = []
    for piece in pieces[:MAX_PLANNED_CLAUSES]:
        if len(_content_terms(piece)) >= 2:
            kept.append(piece)
    if not kept:
        return (stripped,)
    return (stripped, *kept)
