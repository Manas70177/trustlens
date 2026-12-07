"""Deterministic Trust Engine.

Per Sec. 12 and the "Important architecture rule" in Sec. 16: the LLM
never decides the final score. This module applies the documented,
reproducible weighting so identical inputs always produce the same
output score.

Trust Confidence = Identity x 0.25 + Evidence x 0.25 + Consistency x 0.20
                    + Recency x 0.15 + Independence x 0.15

The result is an experimental product heuristic (0-100), not a
probability or a legitimacy percentage (Sec. 12, Sec. 27).
"""
from __future__ import annotations

from dataclasses import dataclass

WEIGHTS = {
    "identity": 0.25,
    "evidence": 0.25,
    "consistency": 0.20,
    "recency": 0.15,
    "independence": 0.15,
}


@dataclass
class DimensionScores:
    identity: float
    evidence: float
    consistency: float
    recency: float
    independence: float

    def overall(self) -> float:
        score = (
            self.identity * WEIGHTS["identity"]
            + self.evidence * WEIGHTS["evidence"]
            + self.consistency * WEIGHTS["consistency"]
            + self.recency * WEIGHTS["recency"]
            + self.independence * WEIGHTS["independence"]
        )
        return round(max(0.0, min(100.0, score)), 1)


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


def calculate_dimensions(site_meta, claims: list, external_sources: list, conflicts: list, independent_count: int) -> DimensionScores:
    """Compute the five dimension scores from structured pipeline outputs.

    Every branch here is simple, auditable arithmetic -- intentionally
    so a reviewer (or a recruiter reading the code) can see exactly why
    a score moved, per Sec. 11.2.
    """
    total_sources = len(external_sources)

    # Identity: reachable site + title/description present + at least
    # one official/matching source.
    identity = 20.0
    if site_meta.reachable:
        identity += 30.0
    if site_meta.title:
        identity += 20.0
    if site_meta.description:
        identity += 15.0
    if any(s.source_type == "official" for s in external_sources):
        identity += 15.0
    identity = _clamp(identity)

    # Evidence quality: scales with the number of claims that have
    # *any* supporting or conflicting evidence attached (i.e. were
    # actually checked against something).
    checked = [c for c in claims if c.supporting_sources or c.conflicting_sources]
    if claims:
        evidence = 30.0 + 60.0 * (len(checked) / len(claims))
    else:
        evidence = 25.0  # no checkable claims found -- low but not zero
    evidence = _clamp(evidence)

    # Consistency: penalize per detected conflict, relative to claims checked.
    if checked:
        conflict_ratio = len(conflicts) / max(1, len(checked))
        consistency = 100.0 - (conflict_ratio * 70.0)
    else:
        consistency = 55.0  # unknown, not proven consistent
    consistency = _clamp(consistency)

    # Recency: based on whether the page fetch succeeded "now" and
    # whether external sources were retrievable at all.
    recency = 40.0
    if site_meta.reachable:
        recency += 35.0
    if total_sources > 0:
        recency += 25.0
    recency = _clamp(recency)

    # Independence: ratio of independent source clusters to raw source count.
    if total_sources > 0:
        independence = 30.0 + 70.0 * (independent_count / total_sources)
    else:
        independence = 20.0
    independence = _clamp(independence)

    return DimensionScores(
        identity=round(identity, 1),
        evidence=round(evidence, 1),
        consistency=round(consistency, 1),
        recency=round(recency, 1),
        independence=round(independence, 1),
    )


def calculate_trust_score(dimensions: DimensionScores) -> float:
    return dimensions.overall()
