# TrustLens Methodology

TrustLens produces an **experimental product heuristic**, not a scientific
measurement and not a probability. A score of 78 does not mean there is a
78% chance a website is legitimate — it means the methodology below,
applied to the evidence TrustLens actually retrieved, produced a 78/100
evidence-confidence result.

## Formula

```
Trust Confidence = Identity × 0.25
                  + Evidence × 0.25
                  + Consistency × 0.20
                  + Recency × 0.15
                  + Independence × 0.15
```

| Dimension | Weight | What it measures |
|---|---|---|
| Identity | 25% | Strength of evidence that the site is what it claims to be |
| Evidence quality | 25% | Quality/relevance of evidence behind important claims |
| Consistency | 20% | Agreement or conflict across independent sources |
| Recency | 15% | How current the relevant evidence appears to be |
| Source independence | 15% | Whether evidence comes from genuinely separate sources |

## Evidence types

`official`, `independent_directory`, `reputable_publication`,
`user_generated`, `technical`, `derived` (a conclusion computed from
multiple pieces of evidence).

## Evidence status

`supported`, `conflicting`, `uncertain`, `insufficient`, `outdated`.

## Source independence

Source count is not evidence count. If several pages reproduce the same
wording, `app/source_analyzer.py` clusters them using text-similarity
(`difflib`) and treats the cluster as **one** independent confirmation,
not N confirmations.

## What the AI does and does not do

| Task | Mechanism |
|---|---|
| Claim extraction | LLM (with a deterministic rule-based fallback) |
| Claim categorization | LLM + validation against a fixed category list |
| Source similarity | Deterministic text-similarity heuristic |
| Date/consistency checks | Deterministic Python |
| **Score calculation** | **Deterministic Python — never the LLM** |
| Risk rules | Python rules, explainable in plain language |

The LLM extracts and helps explain evidence. It never decides the final
score — `app/trust_engine.py` applies the documented weights above to
structured inputs, so identical inputs always reproduce the same score.

## Language rules (responsible AI)

| Do | Avoid |
|---|---|
| "Evidence supports this claim." | "This claim is definitely true." |
| "We found conflicting information." | "This website is a scam." |
| "Evidence is insufficient." | "There is no evidence." |
| "This pattern may warrant investigation." | "These reviews are fake." |
| "Score based on the current TrustLens methodology." | "78 means 78% legitimate." |

## Limitations

- V1 evidence gathering depends on a public web search (no paid API key
  required), so results vary with what's publicly indexed.
- Claim extraction without an `ANTHROPIC_API_KEY` uses a conservative
  keyword-based fallback and will find fewer claims than the LLM path.
- TrustLens is not a legal certification service, a universal scam
  detector, or a replacement for human judgment.
