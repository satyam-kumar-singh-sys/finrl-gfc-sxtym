"""Shared closed-session weekly policy; no broker access."""
from __future__ import annotations
import pandas as pd
import numpy as np
from src.strategies.adaptive_trend import AdaptiveTrendAllocationStrategy


def weekly_dates(index):
    import exchange_calendars as xcals
    idx = pd.DatetimeIndex(index).tz_localize(None).normalize()
    cal = xcals.get_calendar('XNYS', start='1990-01-01', end='2040-12-31')
    # Include calendar beyond the data end: do not call a partial week complete.
    sessions = cal.sessions_in_range(idx.min(), idx.max()+pd.Timedelta(days=7)).tz_localize(None)
    s = pd.Series(sessions, index=sessions)
    last = pd.DatetimeIndex(s.groupby(s.index.to_period('W')).last().values)
    return last.intersection(idx)


def replay(close, dates, cfg):
    """One shared state transition for backtests and stateless live workers."""
    strat = AdaptiveTrendAllocationStrategy(cfg)
    result = None
    for date in dates:
        result = strat.compute(close.loc[:date])
        yield date, result


def live_plan(close, cfg, now=None):
    import exchange_calendars as xcals
    now = pd.Timestamp.now(tz='UTC') if now is None else pd.Timestamp(now)
    if now.tzinfo is None:
        raise ValueError('clock must be timezone aware')
    today = now.tz_convert('America/New_York').normalize().tz_localize(None)
    panel = close.copy()
    panel.index = pd.DatetimeIndex(panel.index).tz_localize(None).normalize()
    if panel.index.has_duplicates:
        raise ValueError('duplicate daily price dates')
    panel = panel.sort_index().loc[lambda x: x.index < today]  # excludes all current-session bars
    cal = xcals.get_calendar('XNYS', start='1990-01-01', end='2040-12-31')
    prior = cal.sessions_in_range(today-pd.Timedelta(days=15), today-pd.Timedelta(days=1)).tz_localize(None)
    expected = prior[-1]
    if expected not in panel.index:
        raise ValueError(f'missing previous completed session {expected.date()}')
    required = set(cfg.core_symbols()) | set(cfg.satellites) | {cfg.cash_symbol}
    if not required.issubset(panel.columns):
        raise ValueError('required symbol missing')
    if not np.isfinite(panel.loc[expected, sorted(required)].astype(float)).all():
        raise ValueError('required symbol has stale/missing latest price')
    panel = panel.loc[:expected]
    dates = weekly_dates(panel.index[panel.index >= pd.Timestamp('2007-06-01')])
    if dates.empty:
        raise ValueError('no complete weekly decision')
    result = list(replay(panel, dates, cfg))[-1][1]
    signal = dates[-1]
    eligible = cal.sessions_in_range(signal+pd.Timedelta(days=1),signal+pd.Timedelta(days=10)).tz_localize(None)[0]
    return result, panel, str(signal.date()), today == eligible
