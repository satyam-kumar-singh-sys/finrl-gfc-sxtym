import numpy as np
import pandas as pd
import pytest
from scripts.weekly_policy import weekly_dates, live_plan, replay
from scripts.backtest import build_targets
from src.strategies.adaptive_trend import ATAConfig


def prices():
    import exchange_calendars as xc
    idx = xc.get_calendar('XNYS', start='1990-01-01', end='2040-12-31').sessions_in_range('2006-01-03','2026-11-30').tz_localize(None)
    cfg = ATAConfig()
    syms = sorted(set(cfg.core_symbols()) | set(cfg.satellites) | {cfg.cash_symbol})
    rng = np.random.default_rng(13)
    return pd.DataFrame(100*np.exp(np.cumsum(rng.normal(.0001,.01,(len(idx),len(syms))),axis=0)),index=idx,columns=syms)


def test_partial_week_and_good_friday():
    idx = pd.bdate_range('2026-03-30','2026-04-02')  # Good Friday April 3
    assert list(weekly_dates(idx)) == [pd.Timestamp('2026-04-02')]
    assert weekly_dates(pd.bdate_range('2026-03-30','2026-04-01')).empty


def test_live_replay_matches_backtest_and_ignores_unfinished_bar():
    p = prices();cfg = ATAConfig()
    r,panel,ident,eligible = live_plan(p,cfg,now='2026-11-30T14:50:00Z')
    assert eligible and ident == '2026-11-27'
    dates = weekly_dates(panel.index[panel.index >= '2007-06-01'])
    expected = build_targets(panel,dates,cfg).iloc[-1]
    actual = {x.symbol:x.weight for x in r.weights.itertuples()}
    for sym in expected.index:
        assert actual.get(sym,0) == pytest.approx(expected[sym])
    p.loc['2026-11-30'] *= 10
    other,_,_,_ = live_plan(p,cfg,now='2026-11-30T14:50:00Z')
    pd.testing.assert_frame_equal(r.weights,other.weights)
    assert r.metadata['vol_scaler'] == other.metadata['vol_scaler']


def test_no_midweek_or_weekend_execution_and_missing_symbol_fails():
    p=prices();cfg=ATAConfig()
    assert not live_plan(p,cfg,now='2026-11-25T15:00:00Z')[3]
    assert not live_plan(p,cfg,now='2026-11-28T15:00:00Z')[3]
    with pytest.raises(ValueError):
        live_plan(p.drop(columns=[cfg.cash_symbol]),cfg,now='2026-11-30T15:00:00Z')
    p.loc['2026-11-27',cfg.cash_symbol]=np.nan
    with pytest.raises(ValueError):
        live_plan(p,cfg,now='2026-11-30T15:00:00Z')


def test_duplicate_and_unresolved_week_are_blocked_before_broker(monkeypatch, tmp_path):
    import json
    from types import SimpleNamespace
    from scripts import run_daily as r
    monkeypatch.setattr(r,'RES_DIR',tmp_path)
    monkeypatch.setattr(r,'LOG_DIR',tmp_path)
    monkeypatch.setattr(r,'compute_signal',lambda _: (SimpleNamespace(metadata={
        'weekly_id':'2026-11-27','execution_session':True}), {'BIL':.98}))
    monkeypatch.setattr(r,'alpaca',lambda: pytest.fail('broker should not be called'))
    state=tmp_path/'weekly_execution.json'
    state.write_text(json.dumps({'weekly_id':'2026-11-27','status':'completed'}))
    r.rebalance()
    state.write_text(json.dumps({'weekly_id':'2026-11-27','status':'in_flight'}))
    with pytest.raises(RuntimeError,match='unresolved'):
        r.rebalance()


def test_baseline_activation_preserves_old_boundary(monkeypatch,tmp_path):
    import json,hashlib
    from scripts import activate_execution_v2 as a
    (tmp_path/'config').mkdir()
    old={'start_utc':'2026-11-16T00:00:00Z','account_number':'paper','code_sha':'old'}
    path=tmp_path/'config/evaluation_baseline.json'
    path.write_text(json.dumps(old))
    monkeypatch.setattr(a.guards,'code_fingerprint',lambda:'new')
    a.activate(tmp_path)
    new=json.loads(path.read_text())
    assert new['account_number']=='paper' and new['code_sha']=='new'
    assert new['config_sha']==hashlib.sha256(json.dumps(a.cfg_dict(),sort_keys=True,default=str).encode()).hexdigest()[:16]
    history=list((tmp_path/'config/baseline_history').glob('*.json'))
    assert json.loads(history[0].read_text())==old
    a.activate(tmp_path)
    assert json.loads(path.read_text())==new


def test_nonexecution_session_never_calls_broker(monkeypatch,tmp_path):
    from types import SimpleNamespace
    from scripts import run_daily as r
    monkeypatch.setattr(r,'compute_signal',lambda _: (SimpleNamespace(metadata={
        'weekly_id':'2026-11-27','execution_session':False}), {'BIL':.98}))
    monkeypatch.setattr(r,'alpaca',lambda: pytest.fail('broker should not be called'))
    monkeypatch.setattr(r,'LOG_DIR',tmp_path)
    r.rebalance(force=True)


@pytest.mark.parametrize('outcome',['closed','timeout','filled'])
def test_execution_intent_and_fill_gate(monkeypatch,tmp_path,outcome):
    import json
    from types import SimpleNamespace
    from scripts import run_daily as r
    for name in ['RES_DIR','LOG_DIR','ROOT']:
        monkeypatch.setattr(r,name,tmp_path)
    (tmp_path/'config').mkdir()
    (tmp_path/'config/evaluation_baseline.json').write_text(json.dumps({'code_sha':'test'}))
    monkeypatch.setattr(r.guards,'code_fingerprint',lambda:'test')
    monkeypatch.setattr(r.guards,'write_provenance',lambda **_:None)
    guard=SimpleNamespace(ok=True,notes={},summary=lambda:'OK')
    monkeypatch.setattr(r.guards,'evaluate',lambda **_:guard)
    meta=dict(weekly_id='2026-11-27',execution_session=True,as_of='2026-11-27',
              risk_state='defensive',vol_scaler=1.,vol_20d_estimate=0.,core_weight=0.,satellite_weight=0.,gates={})
    monkeypatch.setattr(r,'compute_signal',lambda _: (SimpleNamespace(metadata=meta),{'BIL':.98}))
    calls=[]
    class Broker:
        def get_account_info(self):return {'equity':100000,'cash':100000}
        def get_positions(self):return []
        def _is_market_open(self):return outcome!='closed'
        def execute_portfolio_rebalance(self,**kw):
            calls.append(kw)
            if outcome=='timeout':raise TimeoutError('accepted or not: unknown')
            return {'orders_placed':1,'orders':[{'order_id':'abc','symbol':'BIL','side':'buy','quantity':10}]}
        def wait_for_order_fill(self,*a,**kw):
            return SimpleNamespace(status='filled',filled_quantity=10,average_fill_price=91.)
    monkeypatch.setattr(r,'alpaca',Broker)
    if outcome=='timeout':
        with pytest.raises(TimeoutError):r.rebalance()
        assert len(calls)==1
        assert json.loads((tmp_path/'weekly_execution.json').read_text())['status']=='in_flight'
        with pytest.raises(RuntimeError,match='unresolved'):r.rebalance()
        assert len(calls)==1
    else:
        r.rebalance()
        if outcome=='closed':
            assert not calls and not (tmp_path/'weekly_execution.json').exists()
        else:
            assert json.loads((tmp_path/'weekly_execution.json').read_text())['status']=='completed'
            assert 'filled' in (tmp_path/'order_reconciliation.csv').read_text()
