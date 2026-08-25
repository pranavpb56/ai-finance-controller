# AI Finance Controller — Reconciliation Agent

Built for the Razorpay AI Buildathon, Track 04: **AI Finance Controller**.

> Build an agent that closes one finance-ops loop across a 50+ record batch
> of synthetic data, reporting its match rate and the exceptions it could
> not resolve. The bar: throughput plus measured accuracy plus an honest
> exception list.

## The loop this closes

**Bank statement ↔ internal ledger reconciliation** — the single most
common manual finance-ops task: for every transaction the bank says
happened, find the matching entry in the company's own books, and be
honest about the ones that don't line up.

## Why this loop, and why it's hard on purpose

50+ synthetic records were generated (`data/generate_data.py`, fixed seed
for reproducibility) across 9 scenario types, including several designed
specifically to defeat a naive matcher:

| Scenario | What makes it hard |
|---|---|
| `clean_exact` | Baseline — reference, date, amount all agree |
| `date_drift` | Settlement lands 1-4 days after the ledger entry |
| `amount_rounding` | Small bank-fee delta between bank and ledger amount |
| `reference_typo` | Single-character typo in the reference on one side |
| `partial_payment` | One invoice settled across **two** ledger entries that sum to the bank amount |
| `duplicate_entry` | The same transaction booked **twice** in the ledger — a real bookkeeping error that should be flagged, not silently resolved |
| `missing_counterpart` | Genuinely nothing to match — bank fee, interest, reversal. Correct answer is "no match" |
| `same_merchant_collision` | Two transactions to the same merchant, close in date, **references deliberately don't line up** between bank and ledger — forces the engine to discriminate on amount alone |
| `same_merchant_collision_hard` | Same as above but the two transaction amounts are within ~3% of each other — a genuinely hard case |

`data/ground_truth.json` holds the true mapping and is **never read by the
matching engine** — only by `engine/metrics.py`, after the fact, for
scoring. That separation is what keeps the accuracy number honest instead
of cherry-picked.

## Architecture

```
data/generate_data.py    synthetic bank_statement.csv + internal_ledger.csv + ground_truth.json
        ↓
engine/matcher.py         Tier 1: exact reference match
                           Tier 2: fuzzy composite score (amount + date + counterparty + reference)
                                   — also catches partial-payment splits and flags true duplicates
                           Tier 3: unresolved → handed to the agent, never silently dropped
        ↓
engine/agent.py           For every unresolved/flagged case: classifies the exception
                           and explains it in plain English. Uses Groq (openai/gpt-oss-120b)
                           when GROQ_API_KEY is set; otherwise a deterministic,
                           data-grounded fallback so the pipeline always runs end to end.
                           Never fabricates a match either way.
        ↓
engine/metrics.py         Scores matcher output against ground truth: match rate,
                           match correctness (not the same number), throughput,
                           per-scenario accuracy breakdown.
        ↓
run_reconciliation.py     Orchestrates the above, writes report.json
        ↓
frontend/render_dashboard.py   Renders report.json into a standalone dashboard.html
```

## Running it

```bash
pip install rapidfuzz --break-system-packages
python3 data/generate_data.py        # regenerate synthetic data (optional, already checked in)
python3 run_reconciliation.py        # run the full loop, writes report.json
python3 frontend/render_dashboard.py # renders frontend/dashboard.html
```

Open `frontend/dashboard.html` directly in a browser — no server required.

To run the agent layer against a real LLM instead of the local fallback:

```bash
export GROQ_API_KEY=your_key_here
python3 run_reconciliation.py
```

## What "the bar" looks like in this repo

- **Throughput**: reported in `report.json` / on the dashboard — load, match,
  and agent-reasoning time are measured separately, plus records/sec.
- **Measured accuracy**: `match_rate_pct` (how much got resolved) is reported
  separately from `match_correctness_pct` (how much of what got resolved was
  actually right) — a tool that matches everything but is often wrong should
  score worse than one that matches less but is always right, and this repo
  makes that visible instead of collapsing it into one number.
- **Honest exception list**: every unresolved or flagged item gets a
  data-grounded explanation in the dashboard's exception ledger, not just a
  "no match" stub.

## Known limitations (stated up front, not discovered by a judge)

- Synthetic data has clean signal by construction — real bank narrations are
  noisier (OCR artifacts, inconsistent encoding, free-text descriptions) and
  would likely lower match correctness below what's reported here.
- The fuzzy matcher's weights (`MATCH_THRESHOLD`, tier weights in
  `matcher.py`) were tuned against this dataset. A production version would
  need those calibrated against a labeled real-world sample, not synthetic data.
- The agent's local fallback mode is deterministic reasoning, not an LLM —
  it's there so the pipeline is demoable without an API key, but the "real"
  agent is the Groq-backed path.
