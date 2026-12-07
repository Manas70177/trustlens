"""Claim extraction.

Per Sec. 16 of the blueprint: the LLM is used for natural-language
understanding (finding and phrasing claims), but it must not invent
claims, and it never decides the trust score -- that stays in
trust_engine.py as deterministic code.

If no ANTHROPIC_API_KEY is configured, extraction falls back to a
transparent rule-based extractor so the app still runs end-to-end for
local demos and tests.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from dataclasses import dataclass, field
from typing import List

CLAIM_CATEGORIES = [
    "identity",
    "location",
    "service",
    "policy",
    "operational",
    "reputation",
]

SYSTEM_PROMPT = """You extract checkable factual claims from website text for an \
evidence-analysis tool called TrustLens. Rules:
- Only extract claims that are explicitly present in the provided text.
- Never invent, infer, or embellish a claim that is not stated.
- Each claim must be a short, checkable, self-contained statement.
- Categorize each claim as one of: identity, location, service, policy, operational, reputation.
- Return ONLY a JSON array of objects with fields: claim_text, claim_category.
- If there are no clear claims, return an empty JSON array [].
- Return at most 12 claims, prioritizing the most checkable/specific ones."""


@dataclass
class Claim:
    claim_id: str
    claim_text: str
    claim_category: str
    source_id: str
    evidence_status: str = "insufficient"
    supporting_sources: List[str] = field(default_factory=list)
    conflicting_sources: List[str] = field(default_factory=list)
    recency: str = "unknown"
    independence_indicator: str = "unknown"


# --- Rule-based fallback -----------------------------------------------

_CATEGORY_PATTERNS = {
    "identity": re.compile(r"\b(since|founded|established|incorporated)\b", re.I),
    "location": re.compile(r"\b(located at|address|headquartered|based in)\b", re.I),
    "service": re.compile(r"\b(we (provide|offer)|our services include|specializ)", re.I),
    "policy": re.compile(r"\b(refund|return policy|warranty|terms of service|privacy policy)\b", re.I),
    "operational": re.compile(r"\b(open|hours|monday|tuesday|available 24|closed)\b", re.I),
    "reputation": re.compile(r"\b(rated|reviews?|customers?|award|certified|trusted by)\b", re.I),
}


def _rule_based_extract(text: str) -> List[dict]:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    claims: List[dict] = []
    for sentence in sentences:
        sentence = sentence.strip()
        if len(sentence) < 15 or len(sentence) > 260:
            continue
        for category, pattern in _CATEGORY_PATTERNS.items():
            if pattern.search(sentence):
                claims.append({"claim_text": sentence, "claim_category": category})
                break
        if len(claims) >= 12:
            break
    return claims


# --- LLM-backed extraction ----------------------------------------------

def _llm_extract(text: str) -> List[dict]:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return _rule_based_extract(text)

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        model = os.environ.get("TRUSTLENS_MODEL", "claude-sonnet-4-6")
        response = client.messages.create(
            model=model,
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": text[:8000]}],
        )
        raw = "".join(block.text for block in response.content if getattr(block, "type", "") == "text")
        raw = raw.strip()
        raw = re.sub(r"^```(json)?|```$", "", raw, flags=re.MULTILINE).strip()
        parsed = json.loads(raw)
        if not isinstance(parsed, list):
            return _rule_based_extract(text)
        cleaned = []
        for item in parsed:
            if not isinstance(item, dict):
                continue
            claim_text = str(item.get("claim_text", "")).strip()
            category = str(item.get("claim_category", "")).strip().lower()
            if claim_text and category in CLAIM_CATEGORIES:
                cleaned.append({"claim_text": claim_text, "claim_category": category})
        return cleaned or _rule_based_extract(text)
    except Exception:
        # Any API/parse failure degrades to the deterministic fallback
        # rather than failing the investigation.
        return _rule_based_extract(text)


def extract_claims(text: str, source_id: str) -> List[Claim]:
    """Turn raw site text into a bounded list of checkable claims."""
    if not text or not text.strip():
        return []

    raw_claims = _llm_extract(text)
    claims = [
        Claim(
            claim_id=str(uuid.uuid4())[:8],
            claim_text=c["claim_text"],
            claim_category=c["claim_category"],
            source_id=source_id,
        )
        for c in raw_claims
    ]
    return claims
