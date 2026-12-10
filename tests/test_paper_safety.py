"""ACCEPTANCE E1-E3 — live trading must be unreachable by accident."""
from __future__ import annotations

import pathlib

import pytest

from trading_agent.commands import handle_command
from trading_agent.config import Config
from trading_agent.state import State
from trading_agent.telegram_bot import Telegram

PAPER = "https://paper-api.alpaca.markets"
LIVE = "https://api.alpaca.markets"


def test_e1_default_endpoint_is_paper(monkeypatch):
    monkeypatch.delenv("TRADING_MODE", raising=False)
    monkeypatch.delenv("LIVE_CONFIRMED", raising=False)
    assert PAPER in Config.from_env(_require_secrets=False).endpoint


def test_e2_mode_alone_does_not_reach_live(monkeypatch):
    """One variable must not be enough. A typo, a stale shell, a copied unit
    file — any single mistake would otherwise put real money on the line."""
    monkeypatch.setenv("TRADING_MODE", "live")
    monkeypatch.delenv("LIVE_CONFIRMED", raising=False)
    assert PAPER in Config.from_env(_require_secrets=False).endpoint


def test_e2_confirmation_alone_does_not_reach_live(monkeypatch):
    monkeypatch.delenv("TRADING_MODE", raising=False)
    monkeypatch.setenv("LIVE_CONFIRMED", "yes")
    assert PAPER in Config.from_env(_require_secrets=False).endpoint


def test_e2_live_requires_both_signals(monkeypatch):
    monkeypatch.setenv("TRADING_MODE", "live")
    monkeypatch.setenv("LIVE_CONFIRMED", "yes")
    assert LIVE in Config.from_env(_require_secrets=False).endpoint


def test_live_defaults_to_read_only(monkeypatch):
    monkeypatch.setenv("TRADING_MODE", "live")
    monkeypatch.setenv("LIVE_CONFIRMED", "yes")
    monkeypatch.delenv("LIVE_READ_ONLY", raising=False)
    assert Config.from_env(_require_secrets=False).live_read_only
    monkeypatch.setenv("LIVE_READ_ONLY", "no")
    assert not Config.from_env(_require_secrets=False).live_read_only


def test_staged_live_account_stays_halted_until_explicit_resume(tmp_path):
    state = State(tmp_path / "live.db")
    state.initialize_halted()
    assert state.kill_switch_engaged()
    assert not handle_command("/resume", state=state, resumable=False).changed
    assert state.kill_switch_engaged()
    assert handle_command("/resume", state=state).changed
    state.initialize_halted()
    assert not state.kill_switch_engaged()


def test_live_ignores_pre_start_and_edited_resume_messages(monkeypatch):
    telegram = Telegram("token", "1")
    monkeypatch.setattr(telegram, "updates", lambda _: [
        {"update_id": 1, "message": {"chat": {"id": 1}, "date": 100, "text": "/resume"}},
        {"update_id": 2, "edited_message": {"chat": {"id": 1}, "date": 101, "text": "/resume"}},
        {"update_id": 3, "message": {"chat": {"id": 1}, "date": 99, "text": "/stop"}},
        {"update_id": 4, "message": {"chat": {"id": 1}, "date": 102, "text": "/resume"}},
    ])
    assert telegram.messages_from_owner(resume_after=100) == (["/stop", "/resume"], 5)


def test_e3_live_url_is_not_hardcoded_outside_config():
    """Only config.py may name the live endpoint. Anywhere else is a path that
    could bypass the two-signal gate."""
    root = pathlib.Path(__file__).resolve().parent.parent / "trading_agent"
    offenders = [
        p.name
        for p in root.rglob("*.py")
        if p.name != "config.py" and "api.alpaca.markets" in p.read_text()
    ]
    assert not offenders, f"live endpoint referenced outside config.py: {offenders}"
