#!/usr/bin/env python3
"""Patch the agents record with Codex's authenticated credit balance."""

from __future__ import annotations

import json
import math
import os
import select
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


MONTHLY_CREDIT_MAX = 2625.0


def rpc(proc: subprocess.Popen[bytes], request_id: int, method: str, params: dict | None = None) -> dict:
    payload = json.dumps({"id": request_id, "method": method, "params": params or {}}).encode() + b"\n"
    assert proc.stdin is not None
    proc.stdin.write(payload)
    proc.stdin.flush()
    assert proc.stdout is not None
    pending = b""
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        ready, _, _ = select.select([proc.stdout], [], [], 0.25)
        if not ready:
            continue
        chunk = os.read(proc.stdout.fileno(), 65536)
        if not chunk:
            break
        pending += chunk
        while b"\n" in pending:
            line, pending = pending.split(b"\n", 1)
            try:
                message = json.loads(line)
            except (ValueError, TypeError):
                continue
            if isinstance(message, dict) and message.get("id") == request_id:
                return message
    raise RuntimeError(f"Codex app-server did not answer {method}")


def read_balance() -> float:
    codex = shutil.which("codex")
    if not codex:
        raise RuntimeError("codex not found")
    proc = subprocess.Popen(
        [codex, "-s", "read-only", "-a", "on-request", "app-server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=os.environ.copy(),
    )
    try:
        rpc(proc, 1, "initialize", {"clientInfo": {"name": "lion.agents", "version": "1"}})
        assert proc.stdin is not None
        proc.stdin.write(b'{"method":"initialized","params":{}}\n')
        proc.stdin.flush()
        response = rpc(proc, 2, "account/rateLimits/read")
        result = response.get("result")
        if not isinstance(result, dict):
            raise RuntimeError("Codex returned no rate limits")
        buckets = result.get("rateLimitsByLimitId")
        bucket = buckets.get("codex") if isinstance(buckets, dict) else result.get("rateLimits")
        credits = bucket.get("credits") if isinstance(bucket, dict) else None
        raw = credits.get("balance") if isinstance(credits, dict) else None
        balance = float(raw)
        if not math.isfinite(balance) or balance < 0 or balance > 1_000_000_000_000:
            raise RuntimeError("Codex returned an invalid credit balance")
        return balance
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            proc.kill()


def main() -> int:
    state_home = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
    record_path = state_home / "omarchy/agents/usage/codex.json"
    if not record_path.is_file():
        return 0
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
        if not isinstance(record, dict):
            return 1
        balance = read_balance()
        record["balance"] = {
            "remaining": balance,
            # The widget uses funded as the denominator for its remaining
            # meter. This is the account's monthly auto-reload maximum, not
            # an API spend estimate.
            "funded": MONTHLY_CREDIT_MAX,
            "spent": max(0.0, MONTHLY_CREDIT_MAX - balance),
            "currency": "CREDITS",
            "estimated": False,
        }
        record_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w", dir=record_path.parent, prefix=".codex.", delete=False, encoding="utf-8"
        ) as handle:
            json.dump(record, handle, separators=(",", ":"))
            handle.write("\n")
            temporary = Path(handle.name)
        os.replace(temporary, record_path)
        return 0
    except (OSError, RuntimeError, ValueError, TypeError, json.JSONDecodeError):
        return 1


if __name__ == "__main__":
    sys.exit(main())
