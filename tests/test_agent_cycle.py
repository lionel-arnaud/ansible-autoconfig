"""The cycle's ordering guarantees — each stage can only narrow what reaches
the broker, and any failure stops rather than falling through to a default."""
from __future__ import annotations

import datetime as dt
import json
from types import SimpleNamespace

import pytest

from trading_agent.agent import run_cycle
from trading_agent.audit import AuditLog
from trading_agent.broker import Broker, BrokerUnavailableError
from trading_agent.config import Config, LIVE_ENDPOINT
from trading_agent.guardrails import OrderIntent, approve_for_test
from trading_agent.reasoning import ReasoningClient
from trading_agent.state import State

OPEN = dt.datetime(2026, 9, 11, 14, 30, tzinfo=dt.timezone.utc)   # 10:30 ET
CLOSED = dt.datetime(2026, 9, 12, 14, 30, tzinfo=dt.timezone.utc)  # Saturday


class Feed:
    def upcoming_trials(self, **k):
        return []

    def recent_news(self, **k):
        return []


def mk(tmp_path, proposals_json):
    return dict(
        state=State(tmp_path / "s.db"),
        config=Config.for_testing(),
        broker=Broker.for_testing(),
        feed=Feed(),
        reasoner=ReasoningClient(transport=lambda _p: proposals_json),
        audit=AuditLog(tmp_path / "a.log"),
    )


BUY = '{"proposals":[{"symbol":"MRNA","side":"buy","notional_usd":100,"rationale":"r"}]}'


def test_a_clean_cycle_submits(tmp_path):
    r = run_cycle(**mk(tmp_path, BUY), now=OPEN)
    assert r.ran and r.submitted == 1


def test_market_closed_does_nothing(tmp_path):
    r = run_cycle(**mk(tmp_path, BUY), now=CLOSED)
    assert not r.ran and r.submitted == 0 and "closed" in r.skipped_reason


def test_kill_switch_stops_the_cycle_before_any_work(tmp_path):
    kw = mk(tmp_path, BUY)
    kw["state"].set_kill_switch(True)
    r = run_cycle(**kw, now=OPEN)
    assert not r.ran and r.submitted == 0 and "kill switch" in r.skipped_reason


def test_unreachable_reasoning_opens_nothing(tmp_path):
    kw = mk(tmp_path, BUY)
    kw["reasoner"] = ReasoningClient(transport=lambda _p: (_ for _ in ()).throw(OSError("down")))
    r = run_cycle(**kw, now=OPEN)
    assert r.submitted == 0 and "reasoning unavailable" in r.skipped_reason


def test_a_proposal_over_the_limit_is_rejected_not_clamped(tmp_path):
    """Silently shrinking an oversized order would hide a misbehaving model."""
    big = '{"proposals":[{"symbol":"MRNA","side":"buy","notional_usd":10000,"rationale":"r"}]}'
    r = run_cycle(**mk(tmp_path, big), now=OPEN)
    assert r.submitted == 0 and any("max_position" in x for x in r.rejected)


def test_the_full_chain_is_auditable_from_the_order_id(tmp_path):
    kw = mk(tmp_path, BUY)
    r = run_cycle(**kw, now=OPEN)
    chain = kw["audit"].chain_for_order(r.orders[0])
    assert [e["event"] for e in chain][-3:] == ["proposal", "guardrail", "order"]


def test_daily_trade_budget_is_spent_only_on_accepted_orders(tmp_path):
    kw = mk(tmp_path, BUY)
    run_cycle(**kw, now=OPEN)
    assert kw["state"].trades_today(OPEN) == 1


# --- O-07: real-money buys require a stored view -----------------------------

def test_paper_trading_can_start_without_a_view(tmp_path):
    """The paper warm-up must not be blocked by the consultation backlog."""
    from trading_agent.views import ViewStore

    kw = mk(tmp_path, BUY)
    kw["views"] = ViewStore(tmp_path / "v.db")
    r = run_cycle(**kw, now=OPEN)
    assert r.submitted == 1


def test_live_buy_without_a_view_is_rejected(tmp_path):
    """Real-money buys remain tied to a pre-recorded operator judgment."""
    from trading_agent.views import ViewStore

    kw = mk(tmp_path, BUY)
    kw["config"] = Config.for_testing(endpoint=LIVE_ENDPOINT)
    kw["views"] = ViewStore(tmp_path / "v.db")
    r = run_cycle(**kw, now=OPEN)
    assert r.submitted == 0
    assert any("no view" in x for x in r.rejected)


def test_a_positive_view_permits_the_trade(tmp_path):
    r = run_cycle(**live_cycle(tmp_path), now=OPEN)
    assert r.submitted == 1


def live_cycle(tmp_path, *, pnl=(0.0, 0.0), age=0, baseline=1000, read_only=False):
    from trading_agent.views import View, ViewStore

    kw = mk(tmp_path, BUY)
    kw["config"] = Config.for_testing(endpoint=LIVE_ENDPOINT, live_read_only=read_only)
    vs = ViewStore(tmp_path / "v.db")
    vs.record(View("MRNA", "MRNA", "positive", 4, "phase 3 looks strong", OPEN))
    kw["views"] = vs
    client = kw["broker"]._client
    client.get_account = lambda: SimpleNamespace(
        cash="1000", buying_power="1000", trading_blocked=False,
        account_blocked=False, shorting_enabled=False,
    )
    client.get_clock = lambda: SimpleNamespace(is_open=True)
    client.get_open_position = lambda symbol: next(
        p for p in client.positions if p.symbol == symbol
    )
    kw["broker"] = Broker(client, paper=False, read_only=read_only,
                          portfolio_history=lambda now: SimpleNamespace(
                              base_value=baseline, base_value_asof="2026-09-10",
                              timestamp=[now.timestamp() - age - 60, now.timestamp() - age],
                              profit_loss=pnl,
                          ))
    return kw


def test_live_daily_loss_latches_after_an_intraday_recovery(tmp_path):
    kw = live_cycle(tmp_path, pnl=(-55, -10))
    result = run_cycle(**kw, now=OPEN)
    assert result.submitted == 0
    assert kw["state"].daily_pnl_usd(OPEN) == -10
    assert State(tmp_path / "s.db").loss_breaker_tripped(OPEN)
    assert "daily_loss" in result.rejected[0]


@pytest.mark.parametrize("data", [{"age": 181}, {"baseline": 0}])
def test_unverified_pnl_blocks_live_buys(tmp_path, data):
    kw = live_cycle(tmp_path, **data)
    assert run_cycle(**kw, now=OPEN).submitted == 0
    assert not kw["broker"]._client.submitted


@pytest.mark.parametrize(("pending_symbol", "pending_notional", "reason"), [
    ("MRNA", "20", "max_position"),
    ("OTHER", "620", "max_deployed"),
    ("OTHER", None, "unverified live buy risk"),
])
def test_live_exposure_includes_positions_and_pending_buys(tmp_path, pending_symbol,
                                                          pending_notional, reason):
    kw = live_cycle(tmp_path)
    client = kw["broker"]._client
    client.positions = [_held("MRNA", 35)]
    client.open_orders = [SimpleNamespace(
        symbol=pending_symbol, side="buy", notional=pending_notional, legs=None,
    )]
    result = run_cycle(**kw, now=OPEN)
    assert result.submitted == 0
    assert reason in result.rejected[0]


def test_live_reserves_a_new_buy_before_the_broker_reads_reflect_it(tmp_path):
    kw = live_cycle(tmp_path)
    first = json.loads(BUY)["proposals"][0]
    second = {**first, "notional_usd": 60}
    kw["reasoner"] = ReasoningClient(
        transport=lambda _: json.dumps({"proposals": [first, second]}),
    )
    result = run_cycle(**kw, now=OPEN)
    assert result.submitted == 1
    assert "max_position" in result.rejected[0]


def test_live_loss_breaker_does_not_block_an_exit(tmp_path):
    kw = live_cycle(tmp_path)
    kw["broker"]._client.positions = [_held("MRNA", 130)]
    kw["state"].trip_loss_breaker(OPEN)
    kw["reasoner"] = ReasoningClient(transport=lambda _: BUY.replace('"buy"', '"sell"'))
    assert run_cycle(**kw, now=OPEN).submitted == 1


def test_read_only_live_blocks_every_broker_write(tmp_path):
    kw = live_cycle(tmp_path, read_only=True)
    broker = kw["broker"]
    assert run_cycle(**kw, now=OPEN).skipped_reason == "live account is read-only"
    with pytest.raises(BrokerUnavailableError, match="read-only"):
        broker.submit(approve_for_test(OrderIntent("MRNA", "buy", 100)))
    with pytest.raises(BrokerUnavailableError, match="read-only"):
        broker.close_position(approve_for_test(OrderIntent("MRNA", "sell", 100)))
    assert "read-only" in broker.cancel_all_orders()["error"]


def test_no_opinion_blocks_the_trade(tmp_path):
    """Explicitly declining to judge must not read as consent."""
    from trading_agent.views import View, ViewStore

    kw = mk(tmp_path, BUY)
    kw["config"] = Config.for_testing(endpoint=LIVE_ENDPOINT)
    vs = ViewStore(tmp_path / "v.db")
    vs.record(View("MRNA", "MRNA", "no_opinion", 0, "outside my area", OPEN))
    kw["views"] = vs
    r = run_cycle(**kw, now=OPEN)
    assert r.submitted == 0
    assert any("no view" in x or "no_opinion" in x for x in r.rejected)


def test_closing_a_position_needs_no_view(tmp_path):
    """Getting out is risk reduction and must not wait on anyone."""
    from trading_agent.views import ViewStore

    sell = '{"proposals":[{"symbol":"MRNA","side":"sell","notional_usd":100,"rationale":"exit"}]}'
    kw = mk(tmp_path, sell)
    kw["views"] = ViewStore(tmp_path / "v.db")
    r = run_cycle(**kw, now=OPEN)
    assert r.submitted == 1, "a sell must not be gated on a view"


# --- ACCEPTANCE C1, C3 — the approval gate inside a real cycle --------------

GATED = ('{"proposals":[{"symbol":"MRNA","side":"buy","notional_usd":300,'
         '"rationale":"phase 3 readout"}]}')


def _gated(tmp_path):
    kw = mk(tmp_path, GATED)
    kw["config"] = Config.for_testing(approval_threshold_usd=250.0,
                                      max_position_usd=1000.0,
                                      max_deployed_usd=1000.0)
    return kw


def test_c1_a_gated_order_is_asked_about_and_not_submitted(tmp_path):
    kw = _gated(tmp_path)
    asked = []
    r = run_cycle(**kw, ask=lambda key, payload: asked.append((key, payload)),
                  now=OPEN)
    assert r.submitted == 0
    assert any("approval_required" in x for x in r.rejected)
    assert len(asked) == 1
    assert asked[0][1]["notional_usd"] == 300
    assert kw["state"].pending_approvals()


def test_c1_the_question_is_asked_once_not_every_cycle(tmp_path):
    kw = _gated(tmp_path)
    asked = []
    for _ in range(3):
        run_cycle(**kw, ask=lambda key, payload: asked.append(key), now=OPEN)
    assert len(asked) == 1


def test_c1_a_granted_approval_lets_the_next_cycle_submit(tmp_path):
    kw = _gated(tmp_path)
    keys = []
    run_cycle(**kw, ask=lambda key, _p: keys.append(key), now=OPEN)
    kw["state"].set_approval(keys[0], "granted")

    r = run_cycle(**kw, now=OPEN)
    assert r.submitted == 1, r.rejected


def test_c3_silence_past_the_deadline_denies_rather_than_submits(tmp_path):
    kw = _gated(tmp_path)
    kw["config"] = Config.for_testing(approval_threshold_usd=250.0,
                                      max_position_usd=1000.0,
                                      max_deployed_usd=1000.0,
                                      approval_ttl_seconds=3600.0)
    run_cycle(**kw, ask=lambda *_: None, now=OPEN)

    later = OPEN + dt.timedelta(hours=2)
    r = run_cycle(**kw, now=later)
    assert r.submitted == 0
    assert any("denied" in x for x in r.rejected), r.rejected
    assert not kw["state"].pending_approvals()


def test_c1_a_failing_notification_does_not_open_the_gate(tmp_path):
    """If Telegram is down the operator never sees the question — which must
    mean the order waits, not that it goes through unasked."""
    kw = _gated(tmp_path)

    def boom(_key, _payload):
        raise OSError("telegram down")

    r = run_cycle(**kw, ask=boom, now=OPEN)
    assert r.submitted == 0


# --- selling when the operator changes their mind ---------------------------

NOTHING = '{"proposals":[]}'


def _held(symbol="MRNA", value=200.0, pct=-0.10):
    import types

    return types.SimpleNamespace(symbol=symbol, qty=2.0, market_value=value,
                                 unrealized_pl=value * pct, unrealized_plpc=pct)


def _with_view(tmp_path, stance, *, proposals=NOTHING):
    from trading_agent.views import View, ViewStore

    kw = mk(tmp_path, proposals)
    kw["views"] = ViewStore(tmp_path / "v.db")
    if stance:
        kw["views"].record(View("MRNA", "NCT1", stance, 2, "changed my mind",
                                OPEN, OPEN + dt.timedelta(days=90)))
    kw["broker"]._client.positions = [_held()]
    return kw


def test_a_flipped_call_sells_the_position(tmp_path):
    """The position existed because of a recorded call. Withdraw the call and
    the reason for holding is gone."""
    kw = _with_view(tmp_path, "negative")
    told = []
    r = run_cycle(**kw, notify=told.append, now=OPEN)

    assert len(r.exits) == 1
    assert kw["broker"]._client.closed == ["MRNA"]
    assert told and "Sold MRNA" in told[0]
    assert [e["event"] for e in kw["audit"].entries() if e["event"] == "exit"]


def test_skipping_also_withdraws_the_reason_to_hold(tmp_path):
    kw = _with_view(tmp_path, "no_opinion")
    assert len(run_cycle(**kw, now=OPEN).exits) == 1


def test_a_call_that_still_stands_leaves_the_position_alone(tmp_path):
    kw = _with_view(tmp_path, "positive")
    assert run_cycle(**kw, now=OPEN).exits == []
    assert kw["broker"]._client.closed == [] if hasattr(kw["broker"]._client, "closed") else True


def test_an_expired_or_missing_call_is_reported_not_liquidated(tmp_path):
    """Views expire after ninety days by design. Selling a portfolio because an
    opinion aged out would be a surprise, not a decision."""
    kw = _with_view(tmp_path, None)
    assert run_cycle(**kw, now=OPEN).exits == []
    assert any(e["event"] == "held_without_view" for e in kw["audit"].entries())


def test_a_broker_that_cannot_list_positions_stops_the_cycle(tmp_path):
    """An outage must not look like having nothing to manage."""
    kw = _with_view(tmp_path, "negative")

    def boom():
        raise OSError("down")

    kw["broker"]._client.get_all_positions = boom
    r = run_cycle(**kw, now=OPEN)
    # Reconcile asks for positions first and already fails closed, so the cycle
    # stops there. Either way it stops: what matters is that it never proceeds
    # believing the portfolio is empty.
    assert not r.ran and r.exits == [] and "down" in r.skipped_reason


def test_the_model_is_shown_what_is_held(tmp_path):
    """It used to be handed an empty portfolio, so it could not reason about
    what it already owned."""
    seen = {}
    kw = _with_view(tmp_path, "positive")
    kw["reasoner"] = ReasoningClient(
        transport=lambda payload: seen.update(payload) or NOTHING)
    run_cycle(**kw, now=OPEN)
    assert any("MRNA" in p for p in seen.get("positions", []))


def test_a_negative_call_does_not_license_buying(tmp_path):
    """The gate asked whether the operator held an opinion, and "no, this will
    fail" is an opinion — so a trial called a failure could still be bought."""
    from trading_agent.views import View, ViewStore

    kw = mk(tmp_path, BUY)
    kw["config"] = Config.for_testing(endpoint=LIVE_ENDPOINT)
    kw["views"] = ViewStore(tmp_path / "v.db")
    kw["views"].record(View("MRNA", "NCT1", "negative", 4, "the comparator is weak",
                            OPEN, OPEN + dt.timedelta(days=90)))
    r = run_cycle(**kw, now=OPEN)

    assert r.submitted == 0
    assert any("negative view recorded" in x for x in r.rejected), r.rejected


def test_a_positive_call_still_licenses_buying(tmp_path):
    from trading_agent.views import View, ViewStore

    kw = mk(tmp_path, BUY)
    kw["views"] = ViewStore(tmp_path / "v.db")
    kw["views"].record(View("MRNA", "NCT1", "positive", 4, "derisked",
                            OPEN, OPEN + dt.timedelta(days=90)))
    assert run_cycle(**kw, now=OPEN).submitted == 1
