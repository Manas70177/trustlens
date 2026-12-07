"""External evidence collection.

Uses DuckDuckGo's no-auth HTML endpoint so V1 does not require a paid
search API key to demonstrate the evidence-gathering workflow. Every
result is treated as untrusted external content (Sec. 26 of the
blueprint) -- it is stored with a retrieval timestamp and never
executed or trusted implicitly.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List

import requests
from bs4 import BeautifulSoup

from .web_utils import USER_AGENT, REQUEST_TIMEOUT, get_domain

SEARCH_URL = "https://html.duckduckgo.com/html/"


@dataclass
class ExternalSource:
    url: str
    name: str
    snippet: str
    source_type: str  # official | independent_directory | reputable_publication | user_generated | technical
    retrieved_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def classify_source_type(url: str, target_domain: str) -> str:
    domain = get_domain(url)
    if domain == target_domain:
        return "official"
    if any(d in domain for d in ("wikipedia.org", "crunchbase.com", "opencorporates.com", "bbb.org")):
        return "independent_directory"
    if any(d in domain for d in ("reuters.com", "apnews.com", "bloomberg.com", "nytimes.com", "theguardian.com")):
        return "reputable_publication"
    if any(d in domain for d in ("reddit.com", "trustpilot.com", "yelp.com", "quora.com")):
        return "user_generated"
    return "independent_directory"


def gather_evidence(query: str, target_domain: str, max_results: int = 8) -> List[ExternalSource]:
    """Search the open web for independent mentions of the target.

    Returns an empty list (never raises) if search is unavailable, so
    the pipeline degrades to "insufficient evidence" rather than
    crashing -- per Sec. 24 error/empty-state rules.
    """
    try:
        resp = requests.post(
            SEARCH_URL,
            data={"q": query},
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
    except requests.RequestException:
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    results: List[ExternalSource] = []

    for result in soup.select(".result")[: max_results * 2]:
        link = result.select_one(".result__a")
        snippet_tag = result.select_one(".result__snippet")
        if not link or not link.get("href"):
            continue

        href = link["href"]
        # DuckDuckGo html endpoint sometimes wraps links in a redirect param.
        m = re.search(r"uddg=([^&]+)", href)
        if m:
            import urllib.parse as up

            href = up.unquote(m.group(1))

        if not href.startswith("http"):
            continue

        name = link.get_text(strip=True)
        snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

        results.append(
            ExternalSource(
                url=href,
                name=name or get_domain(href),
                snippet=snippet,
                source_type=classify_source_type(href, target_domain),
            )
        )
        if len(results) >= max_results:
            break

    return results
