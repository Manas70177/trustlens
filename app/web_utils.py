"""Deterministic URL handling and site metadata collection.

Per the blueprint, URL normalization and date/metadata handling are
deterministic Python, not LLM tasks.
"""
from __future__ import annotations

import re
import urllib.parse as urlparse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

import requests
from bs4 import BeautifulSoup

USER_AGENT = "TrustLensBot/0.1 (+https://github.com/; evidence-analysis research tool)"
REQUEST_TIMEOUT = 10


class InvalidURLError(ValueError):
    """Raised when a submitted URL cannot be normalized/validated."""


def normalize_url(raw_url: str) -> str:
    """Normalize a user-submitted URL into a canonical https(s) form.

    Deterministic: no network access, no model involved.
    """
    if not raw_url or not raw_url.strip():
        raise InvalidURLError("Enter a valid public URL.")

    candidate = raw_url.strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://", candidate):
        candidate = "https://" + candidate

    parsed = urlparse.urlparse(candidate)

    if parsed.scheme not in ("http", "https"):
        raise InvalidURLError("Enter a valid public URL.")
    if not parsed.netloc or "." not in parsed.netloc:
        raise InvalidURLError("Enter a valid public URL.")

    netloc = parsed.netloc.lower()
    path = parsed.path or "/"
    normalized = urlparse.urlunparse((parsed.scheme, netloc, path, "", parsed.query, ""))
    return normalized


def get_domain(url: str) -> str:
    netloc = urlparse.urlparse(url).netloc.lower()
    return netloc[4:] if netloc.startswith("www.") else netloc


@dataclass
class SiteMetadata:
    url: str
    domain: str
    title: Optional[str] = None
    description: Optional[str] = None
    text_content: str = ""
    headings: list = field(default_factory=list)
    fetched_at: str = ""
    reachable: bool = False
    status_code: Optional[int] = None
    error: Optional[str] = None


def collect_site_metadata(url: str) -> SiteMetadata:
    """Fetch the target page and extract basic identity metadata.

    Network calls are isolated here so the rest of the pipeline can be
    tested without internet access (see tests/test_source_analysis.py).
    """
    domain = get_domain(url)
    meta = SiteMetadata(url=url, domain=domain, fetched_at=datetime.now(timezone.utc).isoformat())

    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
        meta.status_code = resp.status_code
        if resp.status_code >= 400:
            meta.error = f"Site responded with status {resp.status_code}."
            return meta

        soup = BeautifulSoup(resp.text, "html.parser")
        meta.reachable = True

        if soup.title and soup.title.string:
            meta.title = soup.title.string.strip()

        desc_tag = soup.find("meta", attrs={"name": "description"}) or soup.find(
            "meta", attrs={"property": "og:description"}
        )
        if desc_tag and desc_tag.get("content"):
            meta.description = desc_tag["content"].strip()

        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()

        meta.headings = [h.get_text(strip=True) for h in soup.find_all(["h1", "h2", "h3"]) if h.get_text(strip=True)][:25]

        text = soup.get_text(separator=" ")
        text = re.sub(r"\s+", " ", text).strip()
        meta.text_content = text[:12000]  # bound the content passed downstream

    except requests.RequestException as exc:
        meta.error = "TrustLens could not retrieve the site. No conclusion is made."
        meta.reachable = False

    return meta
