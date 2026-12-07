import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.source_analyzer import group_sources, independent_source_count
from app.web_utils import InvalidURLError, normalize_url


def _source(url, snippet):
    return SimpleNamespace(url=url, snippet=snippet)


def test_normalize_url_adds_scheme():
    assert normalize_url("example.com").startswith("https://")


def test_normalize_url_rejects_empty():
    try:
        normalize_url("   ")
        assert False, "expected InvalidURLError"
    except InvalidURLError:
        pass


def test_copied_snippets_are_grouped_together():
    sources = [
        _source("https://a.example/page", "Example Co has operated since 2012 in the research sector."),
        _source("https://b.example/page", "Example Co has operated since 2012 in the research sector."),
        _source("https://c.example/page", "A completely different independent description of the company."),
    ]
    groups = group_sources(sources)
    assert groups["https://a.example/page"] == groups["https://b.example/page"]
    assert groups["https://c.example/page"] != groups["https://a.example/page"]


def test_independent_count_less_than_or_equal_total():
    sources = [
        _source("https://a.example/page", "Same text here for dependency test purposes today."),
        _source("https://b.example/page", "Same text here for dependency test purposes today."),
    ]
    assert independent_source_count(sources) <= len(sources)
