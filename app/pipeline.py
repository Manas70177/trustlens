"""Orchestrates a single investigation end-to-end.

Mirrors the function chain in Sec. 20:
investigate_url -> normalize_url -> collect_site_metadata -> extract_claims
-> gather_evidence -> group_sources -> detect_conflicts
-> calculate_dimensions -> calculate_trust_score -> build_report
"""
from __future__ import annotations

import uuid
from typing import Callable, Optional

from . import db
from .claim_extractor import extract_claims
from .evidence_analyzer import detect_conflicts, detect_risk_signals
from .evidence_search import gather_evidence
from .report_builder import TrustReport, build_report
from .source_analyzer import group_sources, independent_source_count
from .trust_engine import calculate_dimensions, calculate_trust_score
from .web_utils import InvalidURLError, collect_site_metadata, normalize_url

STAGES = [
    "URL validated",
    "Website identity",
    "Extracting claims",
    "Gathering evidence",
    "Checking conflicts",
    "Building trust report",
]

ProgressCallback = Optional[Callable[[int, str], None]]


def investigate_url(raw_url: str, progress: ProgressCallback = None, max_evidence: int = 8) -> TrustReport:
    """Run the full V1 investigation pipeline for one URL."""

    def emit(stage_index: int, note: str = ""):
        if progress:
            progress(stage_index, note)

    url = normalize_url(raw_url)
    emit(0, url)

    site_meta = collect_site_metadata(url)
    emit(1, site_meta.title or site_meta.domain)

    claims = extract_claims(site_meta.text_content, source_id=site_meta.domain) if site_meta.reachable else []
    emit(2, f"{len(claims)} claims found")

    query = site_meta.title or site_meta.domain
    external_sources = gather_evidence(query, target_domain=site_meta.domain, max_results=max_evidence)
    emit(3, f"{len(external_sources)} sources found")

    conflicts = detect_conflicts(claims, external_sources)
    independence_map = group_sources(external_sources)
    independent_count = independent_source_count(external_sources)
    risk_signals = detect_risk_signals(claims, external_sources, conflicts, independent_count, len(external_sources))
    emit(4, f"{len(conflicts)} conflicts found")

    dimensions = calculate_dimensions(site_meta, claims, external_sources, conflicts, independent_count)
    overall_score = calculate_trust_score(dimensions)

    report = build_report(
        site_meta=site_meta,
        claims=claims,
        external_sources=external_sources,
        conflicts=conflicts,
        risk_signals=risk_signals,
        dimensions=dimensions,
        overall_score=overall_score,
        independent_count=independent_count,
    )
    emit(5, f"score {overall_score}/100")

    investigation_id = str(uuid.uuid4())[:8]
    try:
        db.save_investigation(
            investigation_id=investigation_id,
            url=url,
            domain=site_meta.domain,
            status="complete",
            overall_score=overall_score,
            report_dict={"findings": [f.text for f in report.findings]},
        )
    except Exception:
        pass  # persistence is best-effort; never block the report on it

    return report
