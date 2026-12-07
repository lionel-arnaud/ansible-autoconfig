"""ScreenGuard reconciliation must not undo parent-managed time policies."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from jinja2 import Environment


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        template = Path("roles/server/templates/screenguard-reconcile.py.j2").read_text()
        env = Environment()
        env.filters["to_json"] = json.dumps
        env.filters["ternary"] = lambda value, yes, no: yes if value else no
        code = env.from_string(template).render(
            screenguard_server_bind="127.0.0.1",
            screenguard_server_port=8088,
            screenguard_admin_password_file="/dev/null",
            screenguard_admin_username="test",
            screenguard_profiles=[{"username": "romy", "display_name": "Romy"}],
            screenguard_trial_schedules=[{"day_of_week": 1, "start_time": "16:00", "end_time": "21:00"}],
            screenguard_trial_daily_limits=[{"day_of_week": 1, "allowed_minutes": 15}],
            screenguard_timezone="Europe/Paris",
            screenguard_preserve_tasks_on_lock=False,
            screenguard_lockout_grace_minutes=0,
        )
        self.module = {"__name__": "screenguard_reconcile_test"}
        exec(compile(code, "screenguard-reconcile.py", "exec"), self.module)

    def run_reconciliation(self, existing, schedules, limits):
        calls = []

        def request(path, method="GET", body=None, token=None):
            calls.append((path, method, body))
            if path == "/auth/status":
                return {"setup_needed": False}
            if path == "/auth/login":
                return {"token": "token"}
            if path == "/profiles" and method == "GET":
                return {"profiles": [{"id": 1, "display_name": "Romy"}] if existing else []}
            if path == "/profiles" and method == "POST":
                return {"id": 1}
            if path == "/agents":
                return {"agents": []}
            if path == "/profiles/1":
                return {"preserve_tasks_on_lock": False, "lockout_grace_minutes": 0,
                        "schedules": schedules, "daily_limits": limits}
            if path == "/profiles/1/blocked-domains":
                return {"blocked_domains": []}
            return {}

        self.module["request"] = request
        with patch.object(sys, "argv", ["screenguard-reconcile"]):
            self.module["main"]()
        return [(path, body) for path, method, body in calls if method == "PUT"]

    def test_existing_custom_and_empty_policies_are_preserved(self):
        for schedules, limits in [
            ([{"day_of_week": 1, "start_time": "08:00", "end_time": "20:00"}],
             [{"day_of_week": 1, "allowed_minutes": 90}]),
            ([], []),
        ]:
            with self.subTest(schedules=schedules, limits=limits):
                self.assertEqual(self.run_reconciliation(True, schedules, limits), [])

    def test_new_profile_receives_default_policy(self):
        calls = self.run_reconciliation(False, [], [])
        self.assertEqual([path for path, _ in calls],
                         ["/profiles/1/schedules", "/profiles/1/daily-limits"])
        self.assertEqual(calls[1][1]["limits"][0]["allowed_minutes"], 15)


if __name__ == "__main__":
    unittest.main()
