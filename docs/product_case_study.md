# TrustLens — Product Case Study

## Problem discovery

People encounter information from websites, directories, review platforms,
and AI-generated summaries every day. The hard problem isn't that
information can be false — it's that people can't quickly tell which
evidence is independent, current, consistent, and relevant to the claim
they're trying to check.

## Why existing information workflows are insufficient

Search engines return links, not evidence structure. Generic AI chat
answers return a confident-sounding conclusion with no visible sourcing.
Neither shows a user *why* they should or shouldn't trust something —
they hide the reasoning behind either a ranking algorithm or a fluent
paragraph.

## Product hypothesis

If a tool organizes evidence — sources, claims, conflicts, independence,
recency — and shows its reasoning instead of asserting a verdict, people
can make faster, better-calibrated trust decisions than either a search
results page or an unstructured AI answer gives them.

## User journey

Paste a URL → TrustLens validates it → identifies the site → extracts
checkable claims → gathers independent evidence → flags conflicts and
duplication → produces a Trust Report with an explainable score → the
user opens Evidence Explorer to see exactly which sources back or
contradict each claim.

## Information architecture

Five screens: **Home** (start an investigation), **Investigating** (live
progress, not a blank spinner), **Trust Report** (score + findings),
**Evidence Explorer** (claim-by-claim source inspection), **Methodology**
(the formula, in plain language).

## Trust framework

A weighted, documented, reproducible heuristic across five dimensions —
Identity, Evidence, Consistency, Recency, Independence — computed by
deterministic code, never by the LLM. See `docs/methodology.md`.

## Technical architecture

Streamlit frontend, Python backend, SQLite storage, an LLM used
specifically for claim extraction/explanation (with a rule-based
fallback), and a no-auth web search step for independent evidence. See
`docs/architecture.md`.

## Key design decisions

- **The LLM never scores.** It extracts and explains; deterministic code
  applies the documented weights. This makes the score auditable and
  reproducible — a recruiter or reviewer can read `trust_engine.py` and
  know exactly why a score is what it is.
- **Source count ≠ evidence count.** Near-duplicate sources are clustered
  before being counted as independent confirmation (Sec. 13.3).
- **Careful language, everywhere.** "Evidence supports this claim," never
  "this claim is true." Risk signals are framed as things that deserve
  attention, not proof of wrongdoing.
- **Graceful degradation over false confidence.** An unreachable site, a
  failed search, or a missing API key each produce an honest
  "insufficient evidence" state — never a guess standing in for missing
  evidence.

## AI versus deterministic logic

| Task | Mechanism | Why |
|---|---|---|
| Claim extraction | LLM (rule-based fallback) | Natural-language understanding |
| Source similarity | Deterministic text-similarity | Detect likely copied content |
| Date/consistency checks | Deterministic Python | Auditable |
| Score calculation | Deterministic Python | Transparent and reproducible |

## Prototype and testing

`pytest` covers the trust-scoring formula (reproducibility, bounds),
claim extraction (empty input, fallback behavior, bounded output), and
source-independence clustering. UI and network-facing code is isolated
so the core logic can be tested without internet access.

## Limitations

An experimental heuristic, not a scientific measurement; V1 evidence
gathering depends on what's publicly searchable; claim extraction quality
without an API key is intentionally conservative. TrustLens does not
certify legitimacy and does not replace human judgment.

## Future roadmap

V1.1 — business/place verification and a stronger source graph.
V2 — broader claim verification across the open web.
V2.1 — message/transaction-intent safety analysis, without ever handling
secrets. V3 — a TrustLens API for developers.
