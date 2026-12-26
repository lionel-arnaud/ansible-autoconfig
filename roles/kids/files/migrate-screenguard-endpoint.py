"""Move a ScreenGuard pairing to a new address for the same server."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit


def migrate(path: Path, previous: str, target: str) -> bool:
    url = urlsplit(target)
    if url.scheme != "wss" or not url.hostname or url.path != "/ws":
        raise ValueError("The new endpoint must be a TLS WebSocket URL ending in /ws")
    if not path.exists():
        return False
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)) as db, db:
        # Preserve the pairing token, device ID, and all cached rules and usage.
        updated = db.execute(
            "UPDATE server_connection SET server_url = ? "
            "WHERE id = 1 AND server_url = ? AND server_url <> ? AND cloud_account IS NULL",
            (target, previous, target),
        )
        return updated.rowcount == 1


if __name__ == "__main__":
    print("changed" if migrate(Path(sys.argv[1]), sys.argv[2], sys.argv[3]) else "unchanged")
