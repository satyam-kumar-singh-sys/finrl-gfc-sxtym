"""Offline evidence hygiene, not a trading signal or an edge certificate.

Original implementation; methodological inspiration documented in
 docs/REFERENCE_BOT_REVIEW.md. No broker/network calls or external code imports.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd


def session_equity(frame: pd.DataFrame) -> tuple[pd.Series, dict]:
    """Deduplicate by NY capture date, not unverified date_ny labels.

    Exchange calendar removes weekends/holidays. Require exchange_calendars;
    fail closed rather than silently treating every weekday as an exchange day.
    Retain last capture within each session date; NOT official close prices.
    """
    import exchange_calendars as xcals
    required = {"time_utc", "equity"}
    if not required.issubset(frame.columns):
        raise ValueError("equity file requires time_utc and equity")
    f = frame.copy()
    ts = pd.to_datetime(f.time_utc, utc=True, errors="raise")
    f["capture"] = ts
    f["session"] = ts.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
    f["equity"] = pd.to_numeric(f.equity, errors="raise")
    if not np.isfinite(f.equity).all() or (f.equity <= 0).any():
        raise ValueError("equity must be finite and positive")
    if f.empty:
        raise ValueError("no equity evidence")
    cal = xcals.get_calendar("XNYS", start="1990-01-01", end="2040-12-31")
    sessions = cal.sessions_in_range(f.session.min(), f.session.max()).strftime("%Y-%m-%d")
    valid = f.session.isin(sessions)
    kept = f.loc[valid].sort_values("capture")
    unique = kept.drop_duplicates("session", keep="last")
    mismatches = int((f.date_ny.astype(str) != f.session).sum()) if "date_ny" in f else None
    series = unique.set_index("session").equity
    series.index = pd.to_datetime(series.index)
    missing = sorted(set(sessions) - set(unique.session))
    return series, {"raw_rows": len(f), "non_session_rows_excluded": int((~valid).sum()),
                    "duplicate_session_rows_excluded": len(kept)-len(unique),
                    "capture_date_label_mismatches": mismatches,
                    "unique_observed_sessions": len(unique), "missing_sessions": missing,
                    "valuation_basis": "last capture per NY session date, not official closing prices"}


def block_mean_interval(returns, *, block: int = 5, draws: int = 2000, seed: int = 42):
    """Circular moving-block bootstrap of daily mean; diagnostic, not edge test."""
    r = np.asarray(returns, dtype=float)
    if not np.isfinite(r).all() or block < 1 or draws < 1:
        raise ValueError("finite returns and positive block/draws required")
    if len(r) < max(20, 4*block):
        return {"status": "insufficient_history", "n_returns": len(r)}
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, len(r), (draws, int(np.ceil(len(r)/block))))
    indexes = (starts[..., None] + np.arange(block)) % len(r)
    means = r[indexes.reshape(draws, -1)[:, :len(r)]].mean(axis=1)
    low, high = np.quantile(means, [.025, .975])
    return {"status": "exploratory_only", "n_returns": len(r), "mean_daily": float(r.mean()),
            "interval_95": [float(low), float(high)], "block_sessions": block,
            "seed": seed, "draws": draws,
            "warning": "not adjusted for strategy selection, nonstationarity or repeated inspection"}


def review(frame: pd.DataFrame, initial: float = 100000.0) -> dict:
    if not np.isfinite(initial) or initial <= 0:
        raise ValueError("initial equity must be positive")
    eq, hygiene = session_equity(frame)
    if eq.empty:
        raise ValueError("no exchange-session valuations")
    # Never bridge a missing session as though its multi-day return were daily.
    uncertainty = ({"status": "missing_sessions", "missing": hygiene["missing_sessions"]}
                   if hygiene["missing_sessions"] else block_mean_interval(eq.pct_change().dropna()))
    return {"hygiene": hygiene, "first_observed_session": str(eq.index[0].date()),
            "last_observed_session": str(eq.index[-1].date()),
            "last_equity": float(eq.iloc[-1]), "pnl_vs_supplied_initial": float(eq.iloc[-1]-initial),
            "return_vs_supplied_initial": float(eq.iloc[-1]/initial-1),
            "mean_return_uncertainty": uncertainty,
            "verdict": "NO_EDGE_CLAIM: descriptive evidence only; no matched null or prospective protocol result"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--equity", type=Path, default=Path("results/daily_equity.csv"))
    ap.add_argument("--output", type=Path, default=Path("results/evidence_review.json"))
    ap.add_argument("--initial-equity", type=float, default=100000.0)
    a = ap.parse_args()
    payload = review(pd.read_csv(a.equity), a.initial_equity)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(payload, indent=2)+"\n")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
