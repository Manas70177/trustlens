# TrustLens V1 Architecture

```
TRUSTLENS
  |
  Streamlit Frontend (app/frontend.py)
  |
  Python Backend (app/pipeline.py orchestrates the investigation)
  |
  +----------------------------+----------------------------+
  |                            |                             |
  URL / Web Data          Evidence Store                 AI Layer
  |                            |                             |
  v                            v                             v
  web_utils.py             db.py (SQLite)              claim_extractor.py
  evidence_search.py       investigations table        (LLM + fallback)
  |                            |                             |
  +----------------------------+----------------------------+
                               |
                          TRUST ENGINE (trust_engine.py)
              Identity | Evidence | Consistency | Recency | Independence
                               |
                               v
                         TRUST REPORT (report_builder.py)
                               |
                        EVIDENCE EXPLORER (frontend.py)
```

## Pipeline (`app/pipeline.py`)

```
investigate_url(url)
  -> normalize_url(url)                    # web_utils.py, deterministic
  -> collect_site_metadata(url)            # web_utils.py, requests + BeautifulSoup
  -> extract_claims(text)                  # claim_extractor.py, LLM or rule-based
  -> gather_evidence(query, domain)        # evidence_search.py, no-auth web search
  -> group_sources(evidence)               # source_analyzer.py, text-similarity clustering
  -> detect_conflicts(claims, evidence)    # evidence_analyzer.py
  -> detect_risk_signals(...)              # evidence_analyzer.py
  -> calculate_dimensions(...)             # trust_engine.py, deterministic
  -> calculate_trust_score(...)            # trust_engine.py, deterministic
  -> build_report(...)                     # report_builder.py
  -> return TrustReport
```

## Module responsibilities

| Module | Responsibility |
|---|---|
| `frontend.py` | Streamlit UI and page navigation only — no business logic |
| `pipeline.py` | Orchestrates the investigation, emits stage progress |
| `web_utils.py` | URL normalization, site fetch/parse (deterministic + network) |
| `evidence_search.py` | External evidence collection (no-auth web search) |
| `claim_extractor.py` | Turns page text into bounded, checkable claims |
| `source_analyzer.py` | Groups near-duplicate sources into independence clusters |
| `evidence_analyzer.py` | Support/conflict classification, risk signals |
| `trust_engine.py` | Deterministic, reproducible dimension + overall scoring |
| `report_builder.py` | Assembles UI-ready `TrustReport` objects |
| `db.py` | SQLite persistence of investigations |

## Key architecture rule

**The LLM never decides the final score.** `claim_extractor.py` extracts
and (optionally) helps phrase evidence; `trust_engine.py` is plain,
auditable Python arithmetic applied to structured inputs. This keeps the
score reproducible and explainable, per the product principles.

## Data model

See `app/db.py` and the `Investigation`, `Website`, `Claim`, `Source`,
`Evidence`, `RiskSignal`, `Score` entities described in the product
blueprint (Sec. 19).

## Failure modes

Every network-touching function (`collect_site_metadata`,
`gather_evidence`) catches its own exceptions and degrades to an
"insufficient evidence" result rather than raising — the frontend never
crashes on a bad or unreachable URL; it shows the documented empty/error
states instead (see Sec. 24 of the blueprint).
