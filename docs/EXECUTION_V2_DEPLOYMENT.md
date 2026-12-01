# Weekly closed-session execution v2 — deploy and declare explicitly

## Scope

This patch changes execution, not the trend/momentum parameters or ETF universe.
It includes the previously supplied reference-inspired offline evidence tools.
DO NOT install the previous research ZIP separately; this combined patch replaces it.

## Operator steps (one deployment plus one explicit declaration)

1. Copy all files from combined-parity-repair.zip into the existing repository,
   preserving folders and replacing matching files. Commit and push using GitHub
   Desktop. Do not delete existing logs, results, or config files.
2. Confirm CI passes. New dependency exchange-calendars is installed automatically
   by existing live requirements. Full local suite: 94 passed (Python 3.13 in this
   workspace); GitHub's configured Python 3.11 CI must also pass after deployment.
3. GitHub -> Actions -> **Declare execution v2 baseline** -> Run workflow -> main
   -> tick the confirmation -> Run workflow. No Alpaca credentials are required
   by this declaration job. It archives the old baseline under
   config/baseline_history and commits a NEW timestamp/code baseline, retaining
   the same declared account. Rerunning with unchanged code does not move the date.
4. Confirm that job and its config commit succeeded. On an eligible execution day,
   live orders are blocked until the current fingerprint matches the declaration.
   Do not simply edit the old hash to claim the November 16 window was unchanged.
5. Leave both existing heartbeat jobs enabled; no URL/body changes. They continue
   checking daily. Trades are now permitted only on the first exchange session
   after a completed weekly decision. Existing holdings are retained until that
   eligible session. Deployment midweek does NOT force an immediate trade.

The report may correctly warn about absent new-window provenance until the next
eligible trading check. Monitor-only days log decisions but do not claim a new
broker/provenance check. Snapshots remain daily. Prior returns remain losses;
this patch does not promise to earn them back or confer competition eligibility.

## Policy and parity contract

- Shared scripts/weekly_policy.py supplies the same weekly calendar/replay to
  the historical target builder and live workers.
- On every live check, all rows dated today in New York or later are excluded,
  even after today's market close. The most recent completed session must exist
  with finite latest prices for every required symbol.
- Weekly signal dates are actual final XNYS sessions of a week; an incomplete
  current week is not falsely finalized. Good Friday and Monday holidays use
  the exchange calendar. Bounded calendar coverage is 1990-2040; fail outside it.
- Replay begins at the existing 2007-06-01 research boundary with history from
  2006 and updates the scaler only on weekly signal dates. Each process therefore
  reconstructs identical state for identical inputs; no mutable scaler save file.
- Execute only the next exchange session, with the existing broker market-open
  gate. Retry slots that day can recover a missed/closed-market attempt. A missed
  entire eligible session is NOT silently caught up later; operator review is
  needed and the account keeps existing holdings. This is a deliberate limit.
- --force cannot bypass the weekly calendar or completed-week idempotency. Live
  --date historical override is rejected; use the offline backtest instead.
- Live still compares actual drifting broker holdings to the 2% band. The original
  historical simulator compares target changes. Close-to-close simulated returns
  also differ from actual 09:50 fills. This repair establishes signal/state/calendar
  parity, NOT exact fill, return or holdings-path equality with that simplified
  simulator. Do not claim those residual modeling differences have been solved.

## Submission, fills and restart safety

results/weekly_execution.json is a durable weekly intent journal:
- completed for the same weekly ID => no second execution, even --force;
- in_flight => fail loudly and require reconciliation, never blindly retry;
- market closed before submission => no intent consumed, eligible-day retry allowed.

The runner no longer wraps the order-producing rebalance in automatic retries.
It saves returned order IDs, waits up to 60 seconds per submitted order for a full
fill, and logs broker status/quantity/price to logs/order_reconciliation.csv.
Rejected, missing, partially filled or unresolved orders leave in_flight state
and fail the run. Existing executor still sells then buys; no claim of atomic
portfolio execution. Logs/results publication runs even after failure so intent
and reconciliation evidence can survive.

If in_flight: open the failure and inspect Alpaca orders/positions. Do NOT delete
state and click rerun blindly. Resolve/cancel outstanding orders and reconcile
holdings before explicitly clearing/recovering the intent. This is an exceptional
incident workflow, not routine manual trading. Automatic recovery of ambiguous
submissions is intentionally not attempted.

Limits: a killed runner or failed Git push can lose a local intent written before
an order; GitHub-committed files are not a transactional broker database. Broker
client-order-ID persistence and atomic external storage would be needed for a
stronger crash guarantee. No exactly-once claim is made. Workflows share the
existing concurrency group, including the declaration workflow.

## Evidence retained

results/signal_inputs/weekly-YYYY-MM-DD.csv archives the first captured input
panel for each decision. Later checks reconstruct from freshly downloaded history;
vendors can revise adjusted history. The archive is not silently overwritten.
If perfect revision-proof reproduction is needed, pin a validated historical
snapshot/feed and hash each replay input. Latest-symbol validation does not prove
all earlier historical bars were available point-in-time.

## Tests

94 passing locally, including prior suite, reference-inspired evidence tests,
weekly/holiday boundaries, unfinished-bar exclusion, shared target/scaler parity,
missing latest-symbol data, monitor-only broker exclusion, duplicate suppression,
unresolved submission refusal, timeout without blind retry, successful fill
reconciliation, and baseline archive/idempotence. Synthetic fixtures are tests,
not substituted live market data. No broker credentials used in these tests.

## Separate research additions

scripts/evidence_review.py remains offline and is not added to trading workflows.
See docs/REFERENCE_BOT_REVIEW.md for inspiration, licensing and statistical
caveats. It does not implement a matched random-portfolio benchmark or claim a
statistical edge. No reference-repository source code was copied.

Commit summary:
Repair weekly closed-bar execution parity and add offline evidence review
