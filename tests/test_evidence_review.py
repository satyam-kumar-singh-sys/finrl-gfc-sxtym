import numpy as np
import pandas as pd
import pytest

from scripts.evidence_review import block_mean_interval, review, session_equity


def test_exchange_calendar_dedup_and_capture_date():
    pytest.importorskip("exchange_calendars")
    f = pd.DataFrame({
        "time_utc": ["2026-11-25T21:20:00Z", "2026-11-26T03:20:00Z",
                     "2026-11-26T21:20:00Z", "2026-11-28T21:20:00Z"],
        "date_ny": ["2026-11-25", "2026-11-26", "2026-11-26", "2026-11-28"],
        "equity": [100, 101, 102, 103]})
    eq, info = session_equity(f)
    assert list(eq.values) == [101]  # second UTC capture still Nov 25 NY
    assert info["duplicate_session_rows_excluded"] == 1
    assert info["non_session_rows_excluded"] == 2  # Thanksgiving and Saturday
    assert info["capture_date_label_mismatches"] == 1
    assert "2026-11-27" in info["missing_sessions"]


def test_short_history_never_claims_edge():
    assert block_mean_interval([.01]*10)["status"] == "insufficient_history"


def test_bootstrap_is_reproducible_and_constant_series_exact():
    a = block_mean_interval([.001]*40)
    assert a == block_mean_interval([.001]*40)
    assert a["interval_95"] == pytest.approx([.001, .001])


def test_invalid_returns_fail():
    with pytest.raises(ValueError):
        block_mean_interval([np.nan]*30)


def test_review_preserves_input_and_is_descriptive():
    pytest.importorskip("exchange_calendars")
    f = pd.DataFrame({"time_utc": ["2026-11-23T21:20:00Z"], "equity": [97320.]})
    original = f.copy(deep=True)
    result = review(f)
    assert result["pnl_vs_supplied_initial"] == -2680
    assert result["verdict"].startswith("NO_EDGE_CLAIM")
    pd.testing.assert_frame_equal(f, original)


def test_missing_sessions_do_not_become_daily_returns():
    pytest.importorskip("exchange_calendars")
    f = pd.DataFrame({"time_utc": ["2026-11-23T21:20:00Z", "2026-11-25T21:20:00Z"],
                      "equity": [100, 101]})
    assert review(f)["mean_return_uncertainty"]["status"] == "missing_sessions"
