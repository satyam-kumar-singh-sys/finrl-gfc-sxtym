# Reference bot review and safe adoption

Reviewed public repository https://github.com/Zak1206/ibkr-week-trading-bot at
efae1648c3ac68f2373bd8796e32a68df5a6d21d. Files inspected: README.md,
docs/protocole-verdict-bot.md, scripts/parity_week_strategy.py,
scripts/track_week_strategy.py, scripts/edge_report.py,
scripts/performance_net.py and scripts/test_execution_safety.py (selected sections;
not a security audit of the entire large main.py or broker implementation).

## Licensing and attribution

No LICENSE file was found in the inspected checkout. Public visibility is not
permission to redistribute source. No source from this repository was copied or
ported into this patch. scripts/evidence_review.py is an original implementation
of general statistical/data-quality methods. Ask the author for licensing terms
before copying entire files or adapting source. This file credits methodological
inspiration, not an endorsement or a claimed collaboration.

## What transfers

1. Frozen forward evaluation protocol and append-only incident record. We already
   have provenance, but a baseline hash alone is not a statistical protocol.
2. Live/backtest parity checks exercising the actual signal pipeline on identical
   closed inputs. This is directly relevant to our unresolved weekly/daily and
   in-progress-bar mismatch. Documentation alone does not fix that mismatch.
3. Net execution reconciliation: stable order IDs, fills, fees, partial fills,
   canceled orders and mark-to-market equity. Do not copy IBKR's commission model
   into Alpaca. Existing pending_new rows are not closed-trade records.
4. Matched placebo controls and exposure-aware benchmarks, not only SPY. Compare
   our allocation policy against cash/BIL, a fixed risk-matched ETF portfolio,
   and an appropriate random timing null, with identical funding and costs.
5. Honest uncertainty and explicit INCONCLUSIVE outcomes. Add block-based return
   diagnostics and refuse a claim when the sample is inadequate.
6. Input/event timestamp evidence and per-decision reasons. Preserve the data
   that actually drove an order; downloading history later is not an exact replay.

## What not to transplant

The reference trades the US market too; the key mismatch is strategy, instrument
universe, broker, capital, trade horizon and evaluation unit, not simply country.
Its one-position high-volatility stock breakout, VIX 22 rule, -10%/+25% exits,
profit-conditional time exit, and sizing are a different system. Its backtest is
not evidence those rules improve our ETF allocation. Reported 47% annual return
is the author's modeled result, not independently verified performance.

Do not import IBKR API plumbing, minimum commissions, Telegram configuration,
whole-share assumptions or its large main.py into FinRL/Alpaca. A 50% circuit
breaker is not an appropriate copied risk budget. Our existing 18.6% monitor
threshold is only an operational alert rule, not an automatic stop or proof of
acceptable risk.

## Statistical caveats in the reference

- Its README explicitly acknowledges hindsight-selected stocks and random entries
  achieving much of the return. That transparency is valuable.
- A 95th-percentile rank is not universally 'edge demonstrated.' Its meaning
  depends on a defensible null, exchangeability, sample selection and multiplicity.
  Selecting the best of about 40 attempts matters. A new future sample helps but
  a fixed trade count does not guarantee power or durable profitability.
- A summed per-trade score from potentially overlapping random entries is not an
  investable one-position account-equity strategy. It answers an entry-level
  question. Do not present it as an apples-to-apples wealth benchmark for us.
- Excluding entries unresolved by review time can create duration/outcome
  selection, especially with profit-conditional exits. Mark open holdings or
  specify and apply an identical censoring policy.
- Random trades on the same tickers/time periods can be strongly dependent.
  Counting 60 trades or 1,000 random bots does not produce 60 independent economic
  observations or remove selection bias. A t statistic below 1 does not establish
  that a universal 300-trade threshold solves the problem.
- The published protocol includes subsequent rule changes in its incident log.
  Distinguish original frozen rules from amended versions before interpreting
  the headline performance and verdict language.

## Implemented now: evidence review, offline only

Original scripts/evidence_review.py:
- Uses actual NY capture dates and an XNYS exchange calendar.
- Removes duplicate session captures and weekend/holiday rows from the analytical
  view; raw records are never edited.
- Flags missing sessions and date-label disagreement; does not turn a multi-day
  gap into one daily return.
- Reports equity/P&L against an explicit supplied starting balance.
- Provides seeded moving-block bootstrap diagnostics only after a minimum sample;
  never returns an edge claim. The minimum is a reporting guard, not a power claim.
- Makes no broker or network calls. No workflow modification or auto-execution.

Run:

    pip install -r requirements-evidence.txt
    python -m scripts.evidence_review

At the fetched checkout, 37 snapshot rows become 11 distinct exchange sessions:
9 non-session rows and 17 duplicate-session rows are excluded. Latest session
November 30; equity $97,391.74; P/L -$2,608.26 (-2.6083%). Only 10 daily return
observations: INSUFFICIENT HISTORY. Counts include setup sessions and are not a
competition eligibility certificate. This is capture-time valuation, not an
exchange-certified closing NAV.

Combined execution-v2 and research suite: 94 passed locally. The exchange-calendar
dependency is now required by the execution policy as well. See EXECUTION_V2_DEPLOYMENT.md.

## Still required before calling this integration complete

The combined package now includes execution v2: see EXECUTION_V2_DEPLOYMENT.md
for closed-bar/weekly/state parity repairs, fill gating, explicit baseline
activation and remaining limitations. This evidence-review script itself remains
offline and does not change live decisions.

Matched random allocation benchmarks require a defined ETF-portfolio null:
preserve universe, initial cash, admissible decision dates, gross exposure,
turnover/holding-period distribution and identical feasible execution/costs.
Freeze primary score/horizon/null/seed count and selection accounting BEFORE
examining a new forward result. Do not pick random controls after seeing which
one the strategy beats. This implementation intentionally does not label a
bootstrap interval a random-bot comparison.

No borrowed strategy is promoted. Any candidate needs a separately versioned,
shadow-only experiment with realistic timing, costs and hold-out safeguards.
