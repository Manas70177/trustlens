import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.trust_engine import DimensionScores, calculate_trust_score


def test_overall_score_matches_documented_formula():
    dims = DimensionScores(identity=94, evidence=84, consistency=72, recency=88, independence=80)
    expected = round(94 * 0.25 + 84 * 0.25 + 72 * 0.20 + 88 * 0.15 + 80 * 0.15, 1)
    assert calculate_trust_score(dims) == expected


def test_score_is_reproducible_for_identical_inputs():
    dims_a = DimensionScores(identity=60, evidence=60, consistency=60, recency=60, independence=60)
    dims_b = DimensionScores(identity=60, evidence=60, consistency=60, recency=60, independence=60)
    assert calculate_trust_score(dims_a) == calculate_trust_score(dims_b)


def test_score_bounded_between_0_and_100():
    dims = DimensionScores(identity=100, evidence=100, consistency=100, recency=100, independence=100)
    assert calculate_trust_score(dims) == 100.0
    dims_zero = DimensionScores(identity=0, evidence=0, consistency=0, recency=0, independence=0)
    assert calculate_trust_score(dims_zero) == 0.0
