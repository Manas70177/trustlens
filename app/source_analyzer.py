"""Source independence heuristics.

Per Sec. 13.3: source count must not equal evidence count. If several
pages reproduce the same text, they should be grouped as one
independence cluster rather than counted as separate confirmations.
This module is deterministic (difflib-based text similarity), matching
Sec. 16's "Source similarity" row.
"""
from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Dict, List

SIMILARITY_THRESHOLD = 0.72  # snippets above this are treated as dependent/copied


@dataclass
class SourceGroup:
    group_id: int
    member_urls: List[str]
    representative_text: str


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def group_sources(sources: list) -> Dict[str, int]:
    """Cluster sources whose snippet/description text is near-duplicate.

    Returns a mapping of source.url -> independence_group id. Sources
    in the same group should be treated as one independent
    confirmation, not N confirmations.
    """
    groups: List[SourceGroup] = []
    assignment: Dict[str, int] = {}

    for source in sources:
        text = getattr(source, "snippet", "") or getattr(source, "description", "") or ""
        placed = False
        for group in groups:
            if _similarity(text, group.representative_text) >= SIMILARITY_THRESHOLD:
                group.member_urls.append(source.url)
                assignment[source.url] = group.group_id
                placed = True
                break
        if not placed:
            new_group = SourceGroup(group_id=len(groups), member_urls=[source.url], representative_text=text)
            groups.append(new_group)
            assignment[source.url] = new_group.group_id

    return assignment


def independent_source_count(sources: list) -> int:
    assignment = group_sources(sources)
    return len(set(assignment.values())) if assignment else 0
