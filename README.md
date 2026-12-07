# TrustLens

> Before you trust it, check the evidence.
>**Live demo:** https://your-app-name.streamlit.app

TrustLens is an evidence-driven trust analysis layer that helps people
evaluate online information by showing the evidence, source
independence, conflicts, and uncertainty behind a result — instead of
handing them an opaque true/false verdict.

## Problem

People encounter information from websites, directories, review
platforms, social profiles, search results, and AI-generated content.
The hard problem isn't just that information can be false — it's that
people can't quickly tell which evidence is independent, current,
consistent, and relevant.

## Product idea

A user submits a website URL. TrustLens gathers relevant evidence,
extracts checkable claims, checks for inconsistencies across independent
sources, and produces a transparent Trust Report with a score anyone can
audit down to the underlying evidence.

## Why this matters

Search engines return links. AI chatbots return confident paragraphs.
Neither shows *why* you should trust something. TrustLens's
differentiation is evidence structure: claims connected to sources,
sources evaluated for independence, conflicts surfaced, uncertainty
represented, and scoring rules made visible.

## V1 scope

**In scope:** URL input, website identity extraction, claim extraction,
evidence collection, source-independence heuristics, conflict detection,
risk-signal analysis, a transparent Trust Report, and an Evidence
Explorer.

**Out of scope for V1:** mobile app, browser extension, accounts,
large-scale crawling, automated legal/financial advice, definitive
fake-review classification, and — always — collecting passwords, OTPs,
or banking credentials.

## Demo

```
1. Open TrustLens (python run.py)
2. Paste a public website URL
3. Watch the investigation stages run
4. Read the overall confidence + dimension scores
5. Open a conflict and see the two disagreeing sources
6. Open Evidence Explorer and inspect the claim-by-claim evidence
```

## Architecture

See [`docs/architecture.md`](docs/architecture.md) for the full pipeline
diagram and module breakdown.

```
URL -> normalize -> site metadata -> claim extraction -> evidence search
    -> source clustering -> conflict/risk detection -> Trust Engine
    -> Trust Report -> Evidence Explorer
```

## Trust methodology

```
Trust Confidence = Identity × 0.25 + Evidence × 0.25 + Consistency × 0.20
                  + Recency × 0.15 + Independence × 0.15
```

The LLM extracts and explains evidence. It **never** decides the score —
`app/trust_engine.py` is deterministic Python, so identical inputs always
reproduce the same result. Full detail: [`docs/methodology.md`](docs/methodology.md).

## Evidence model

Evidence types: `official`, `independent_directory`,
`reputable_publication`, `user_generated`, `technical`, `derived`.
Evidence status: `supported`, `conflicting`, `uncertain`, `insufficient`,
`outdated`. Source count is never treated as evidence count — near-
duplicate sources are clustered before being counted as independent
confirmation.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | Python |
| AI | Anthropic API (claim extraction/explanation only) |
| Data analysis | Pandas-ready structures |
| Database | SQLite |
| Evidence search | No-auth web search (no paid API key required) |
| Testing | pytest |

## Installation

```bash
git clone https://github.com/Manas70177/trustlens.git
cd trustlens
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | No | Enables LLM-based claim extraction. Without it, a deterministic rule-based extractor is used automatically. |
| `TRUSTLENS_MODEL` | No | Defaults to `claude-sonnet-4-6`. |
| `TRUSTLENS_DB_PATH` | No | Defaults to `data/trustlens.db`. |

Never commit a real `.env` file — it's already in `.gitignore`.

## Running locally

```bash
python run.py
# or
streamlit run app/frontend.py
```

Then open the local URL Streamlit prints (usually `http://localhost:8501`).

## Example investigation

Paste any public URL (e.g. `https://example.com`) into the Home page and
click **CHECK**. TrustLens will validate the URL, fetch the site, extract
claims, search for independent evidence, and render a Trust Report you
can drill into via Evidence Explorer.

## Limitations

TrustLens V1 is an experimental product heuristic, not a scientific
measurement, a legal certification, or a guarantee that a site is safe.
Evidence gathering depends on what's publicly searchable. It is not a
replacement for human judgment.

## Responsible AI

TrustLens uses careful language by design — "evidence supports this
claim," never "this claim is true"; risk signals are framed as things
that deserve attention, not proof of wrongdoing. It never requests
passwords, OTPs, or other secrets, and treats all external web content as
untrusted input.

## Roadmap

| Version | Expansion |
|---|---|
| V1 | Website Trust Analysis |
| V1.1 | Business/place verification, stronger source graph |
| V2 | Claim verification across the open web |
| V2.1 | Message/transaction-intent safety analysis (no secrets) |
| V3 | TrustLens API for developers |

## Future API

V1 has no production API server — `app/pipeline.py`'s `investigate_url()`
is the internal service boundary. A public API is planned for V3 once the
core evidence model has stabilized against real usage.

## Product case study

The full product-thinking write-up — problem discovery, hypothesis, IA,
trust framework, key design decisions, AI-vs-deterministic tradeoffs, and
limitations — is in [`docs/product_case_study.md`](docs/product_case_study.md).

## Testing

```bash
pytest tests/ -v
```

## License

MIT — see [`LICENSE`](LICENSE).
