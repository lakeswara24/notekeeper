"""Notekeeper tool: keyword search over local Markdown notes.

Pure, deterministic Python. No network, no model, no side effects:
the tool only reads files under the notes directory and returns text.
It is exposed to OpenMinion with ``@tool(min_scope="READ_ONLY",
idempotent=True)`` in :mod:`app` / :mod:`demo`.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

NOTES_DIR = Path(__file__).resolve().parent / "notes"

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# Words too common to pick a passage: they match nearly every line and
# drown out the distinctive terms (e.g. "the" / "is" in an intro line
# beating "prize" in the prize list).
_STOPWORDS = frozenset(
    "a an and are as at be but by can could do does for from how i if in into "
    "is it its me my no not of on or our so that the this to us was we what "
    "when where which who will with would you your".split()
)


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _load_notes(notes_dir: Path | None = None) -> list[dict]:
    """Return every ``*.md`` note as ``{"name", "title", "body"}``.

    Sorted by file name so results are deterministic.
    """
    directory = Path(notes_dir) if notes_dir is not None else NOTES_DIR
    notes = []
    if not directory.is_dir():
        return notes
    for path in sorted(directory.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        title = lines[0].lstrip("# ").strip() if lines else path.stem
        notes.append({"name": path.name, "title": title, "body": text})
    return notes


def _snippet(body: str, query_tokens: set[str], title_tokens: set[str], max_lines: int = 3) -> str:
    """Best-matching passage of the note for the query.

    Scores each non-empty line by how many distinct query tokens it
    contains, ignoring tokens already in the note title (those decided
    *which* note matched; the snippet should surface the most
    distinctive content inside it). Takes the best line plus the next
    lines after it, so an answer list (e.g. the prize split) comes out
    whole instead of only its heading. Ties keep document order.
    Falls back to the first non-heading lines when nothing matches.
    """
    effective = (query_tokens - title_tokens) - _STOPWORDS
    if not effective:
        effective = query_tokens - _STOPWORDS or query_tokens
    lines = [line.strip() for line in body.splitlines()]
    nonempty = [(i, line) for i, line in enumerate(lines) if line]
    best_i, best_score = -1, 0
    for i, line in nonempty:
        score = len(set(_tokens(line)) & effective)
        if score > best_score:
            best_i, best_score = i, score
    if best_i < 0:
        picked = [
            line for _i, line in nonempty if not line.startswith("#")
        ][:max_lines]
        return " | ".join(picked)
    picked = []
    for i in range(best_i, len(lines)):
        if len(picked) >= max_lines:
            break
        if lines[i]:
            picked.append(lines[i])
    return " | ".join(picked)


def search_notes_raw(query: str, top_k: int = 3) -> str:
    """Search local Markdown notes for ``query`` and return a text summary.

    Scoring: each query token in the title counts 3, in the body counts 1.
    Notes with a score of 0 are not returned. Ties break by file name, so
    the same query always returns the same order.
    """
    query_tokens = set(_tokens(query))
    if not query_tokens:
        return "No search terms found in your question. Try asking about a topic, e.g. 'providers' or 'prize split'."
    if top_k < 1:
        top_k = 1

    scored = []
    for note in _load_notes():
        title_tokens = _tokens(note["title"])
        body_tokens = _tokens(note["body"])
        title_hits = sum(1 for t in query_tokens if t in title_tokens)
        body_hits = sum(1 for t in query_tokens if t in body_tokens)
        score = 3 * title_hits + body_hits
        if score > 0:
            scored.append((score, note["name"], note))
    scored.sort(key=lambda item: (-item[0], item[1]))

    if not scored:
        return (
            f'No note mentions "{query}". '
            "The notes cover: OpenMinion SDK, Cortensor Hackathon #5, "
            "providers, sessions, and tool scopes."
        )

    parts = []
    for score, _name, note in scored[:top_k]:
        snippet = _snippet(note["body"], query_tokens, set(_tokens(note["title"])))
        parts.append(f"[{note['name']}] {note['title']}\n{snippet}")
    return "\n\n".join(parts)


def search_notes(query: str, top_k: int = 3) -> str:
    """Search my local Markdown notes for ``query`` and quote the best matches.

    Use this whenever the answer might be in the notes: SDK facts, the
    Cortensor hackathon rules, provider options, sessions, or tool scopes.
    Returns matching note titles and snippets, or says nothing matched.
    """
    if os.environ.get("NOTEKEEPER_DEBUG") == "1":
        print(f"[tool] search_notes called query={query!r} top_k={top_k}", file=sys.stderr)
    return search_notes_raw(query, top_k=top_k)


def as_openminion_tool():
    """Return :func:`search_notes` decorated as an OpenMinion tool.

    The import is lazy so unit tests can import this module without
    paying the SDK import cost. Scope is READ_ONLY and the tool is
    idempotent: it only reads local files and returns text.
    """
    from openminion import tool

    return tool(search_notes, min_scope="READ_ONLY", idempotent=True)
