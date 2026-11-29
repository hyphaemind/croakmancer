"""Social-mode (sweepstakes) restricted wording checks.

The phrase list lives in social_restricted_terms.json so the TypeScript i18n tests read the same data.
Matching is case-insensitive on whole words, so "pay" matches "Pay" and "pays" but not "payload";
"stake" matches the word itself (and therefore the brand name, which must never appear anyway).
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

_DATA = Path(__file__).with_name("social_restricted_terms.json")


@lru_cache(maxsize=1)
def restricted_phrases() -> list[tuple[str, str]]:
    data = json.loads(_DATA.read_text(encoding="utf-8"))
    return [(p, r) for p, r in data["phrases"]]


@lru_cache(maxsize=1)
def _patterns() -> list[tuple[str, re.Pattern[str]]]:
    pats = []
    for phrase, _ in restricted_phrases():
        words = [re.escape(w) for w in re.split(r"\s+", phrase.replace("'", "'"))]
        pats.append((phrase, re.compile(r"(?<![A-Za-z])" + r"\s+".join(words) + r"(?![A-Za-z])", re.IGNORECASE)))
    return pats


def find_restricted(text: str) -> list[str]:
    """Return every restricted phrase present in ``text`` (deduplicated, in list order)."""
    normalized = text.replace("\u2019", "'")
    return [phrase for phrase, pat in _patterns() if pat.search(normalized)]
