"""Verify a ScreenGuard endpoint move does not reset or replace a pairing."""

import runpy
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

migrate = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "roles/kids/files/migrate-screenguard-endpoint.py")
)["migrate"]
OLD = "ws://192.168.1.100:8088/ws"
NEW = "wss://server.example.test:8443/ws"


class TestScreenGuardEndpoint(unittest.TestCase):
    def test_move_only_expected_local_pairing(self):
        cases = [(OLD, None, True), (NEW, None, False), (OLD, "cloud", False)]
        for previous, cloud, changed in cases:
            with self.subTest(previous=previous, cloud=cloud), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "agent.db"
                with closing(sqlite3.connect(path)) as db, db:
                    db.execute(
                        "CREATE TABLE server_connection (id INTEGER PRIMARY KEY, server_url TEXT, "
                        "auth_token TEXT, agent_id TEXT, cloud_account TEXT)"
                    )
                    db.execute(
                        "INSERT INTO server_connection VALUES (1, ?, 'test-token', 'test-id', ?)",
                        (previous, cloud),
                    )
                self.assertEqual(migrate(path, OLD, NEW), changed)
                self.assertFalse(migrate(path, OLD, NEW))
                with closing(sqlite3.connect(path)) as db:
                    row = db.execute("SELECT * FROM server_connection").fetchone()
                self.assertEqual(row, (1, NEW if changed else previous, "test-token", "test-id", cloud))

    def test_missing_database_is_not_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "agent.db"
            self.assertFalse(migrate(path, OLD, NEW))
            self.assertFalse(path.exists())
