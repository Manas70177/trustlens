"""Support/conflict classification and risk-signal detection.

Deterministic keyword + numeric-entity heuristics, matching Sec. 15's
risk signal framework. These are explicitly heuristics, not proof of
wrongdoing (Sec. 15 preamble) -- explanation text must reflect that.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

YEAR_PATTERN = re.compile(r"\b(19|20)\d{2}\b")


@dataclass
class RiskSignal:
    signal_type: str
    severity: str  # low | medium | high
    explanation: str
    related_claim_id: str = ""


@dataclass
class ConflictRecord:
    claim_id: str
    claim_text: str
    supporting: List[str] = field(default_factory=list)
    conflicting: List[str] = field(default_factory=list)
    detail: str = ""


def _extract_years(text: str) -> set:
    return set(int(y) for y in YEAR_PATTERN.findall(text)) if text else set()


def detect_conflicts(claims: list, external_sources: list) -> List[ConflictRecord]:
    """Compare identity/operational claims against external snippets.

    This looks for direct numeric (year) disagreements, which is a
    conservative, explainable signal rather than a general NLP
    contradiction detector.
    """
    conflicts: List[ConflictRecord] = []

    for claim in claims:
        if claim.claim_category not in ("identity", "operational"):
            continue
        claim_years = re.findall(r"\b(19|20)\d{2}\b", claim.claim_text)
        if not claim_years:
            continue
        claim_year_full = re.findall(r"\b(?:19|20)\d{2}\b", claim.claim_text)
        if not claim_year_full:
            continue
        claim_year = claim_year_full[0]

        supporting, conflicting = [], []
        for source in external_sources:
            snippet_years = re.findall(r"\b(?:19|20)\d{2}\b", source.snippet or "")
            if not snippet_years:
                continue
            if claim_year in snippet_years:
                supporting.append(source.url)
            else:
                conflicting.append(source.url)

        if conflicting:
            claim.evidence_status = "conflicting"
            conflicts.append(
                ConflictRecord(
                    claim_id=claim.claim_id,
                    claim_text=claim.claim_text,
                    supporting=supporting,
                    conflicting=conflicting,
                    detail=f"Claim states {claim_year}; at least one independent source suggests a different year.",
                )
            )
        elif supporting:
            claim.evidence_status = "supported"
        claim.supporting_sources = supporting
        claim.conflicting_sources = conflicting

    return conflicts


def detect_risk_signals(claims: list, external_sources: list, conflicts: List[ConflictRecord], independent_count: int, total_sources: int) -> List[RiskSignal]:
    signals: List[RiskSignal] = []

    for conflict in conflicts:
        signals.append(
            RiskSignal(
                signal_type="timeline_anomaly" if any(
                    re.search(r"since|founded|established", conflict.claim_text, re.I) for _ in [0]
                ) else "identity_mismatch",
                severity="medium",
                explanation=f"Independent sources disagree with the claim: \"{conflict.claim_text}\".",
                related_claim_id=conflict.claim_id,
            )
        )

    if total_sources >= 3 and independent_count <= max(1, total_sources // 3):
        signals.append(
            RiskSignal(
                signal_type="source_dependency",
                severity="low",
                explanation="Several sources appear to reproduce the same wording; independent confirmation is limited.",
            )
        )

    if not external_sources:
        signals.append(
            RiskSignal(
                signal_type="recency_gap",
                severity="low",
                explanation="No independent external evidence was found for this target.",
            )
        )

    return signals
