import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.claim_extractor import extract_claims


def test_no_text_returns_no_claims():
    assert extract_claims("", source_id="example.com") == []


def test_rule_based_fallback_extracts_identity_claim(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    text = "Our company has been operating since 2012 and offers consulting services to clients worldwide."
    claims = extract_claims(text, source_id="example.com")
    assert any(c.claim_category == "identity" for c in claims)


def test_extracted_claims_are_bounded():
    text = " ".join([f"We provide service number {i} to our customers since {2000 + i}." for i in range(30)])
    claims = extract_claims(text, source_id="example.com")
    assert len(claims) <= 12
