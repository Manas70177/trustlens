"""Assembles structured pipeline output into UI-ready report objects.

Keeps Streamlit (frontend.py) free of business logic, per Sec. 20.1.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List


@dataclass
class Finding:
    status: str  # supported | warning | conflict | insufficient
    text: str


@dataclass
class TrustReport:
    url: str
    domain: str
    checked_at: str
    overall_score: float
    dimensions: dict
    findings: List[Finding]
    total_sources: int
    independent_sources: int
    conflict_count: int
    claims: list
    external_sources: list
    conflicts: list
    risk_signals: list
    reachable: bool
    error: str = ""


_STATUS_LANGUAGE = {
    "supported": "Evidence supports this claim.",
    "conflicting": "We found conflicting information.",
    "insufficient": "Evidence is insufficient.",
    "uncertain": "Evidence exists but is weak or ambiguous.",
}


def build_report(site_meta, claims: list, external_sources: list, conflicts: list, risk_signals: list, dimensions, overall_score: float, independent_count: int) -> TrustReport:
    findings: List[Finding] = []

    if not site_meta.reachable:
        findings.append(Finding(status="insufficient", text="TrustLens could not retrieve the site. No conclusion is made."))

    supported_claims = [c for c in claims if c.evidence_status == "supported"]
    for c in supported_claims[:3]:
        findings.append(Finding(status="supported", text=f"Supported: \"{c.claim_text}\""))

    for conflict in conflicts[:5]:
        findings.append(Finding(status="conflict", text=f"Conflict: {conflict.detail}"))

    for signal in risk_signals:
        findings.append(Finding(status="warning", text=signal.explanation))

    if not claims and site_meta.reachable:
        findings.append(Finding(status="insufficient", text="Not enough independent evidence was found for a useful assessment."))

    return TrustReport(
        url=site_meta.url,
        domain=site_meta.domain,
        checked_at=datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC"),
        overall_score=overall_score,
        dimensions={
            "Identity": dimensions.identity,
            "Evidence": dimensions.evidence,
            "Consistency": dimensions.consistency,
            "Recency": dimensions.recency,
            "Source quality": dimensions.independence,
        },
        findings=findings,
        total_sources=len(external_sources),
        independent_sources=independent_count,
        conflict_count=len(conflicts),
        claims=claims,
        external_sources=external_sources,
        conflicts=conflicts,
        risk_signals=risk_signals,
        reachable=site_meta.reachable,
        error=site_meta.error or "",
    )
