import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "score_sync", Path(__file__).resolve().parents[1] / "roles/kids/files/platypus-score-sync.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ScoreSyncTest(unittest.TestCase):
    def test_merge_deduplicates_without_losing_metadata(self):
        first = {"name": "A", "score": 12, "timestamp": 1, "ship": "blue"}
        second = {"name": "B", "score": 42, "timestamp": 2}
        self.assertEqual(module.merge([[first], [first, second]]), [first, second])

    def test_sync_preserves_other_save_fields_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            home = root / "home"
            profile = (home / ".steam/debian-installation/steamapps/compatdata/123/pfx/drive_c/"
                       "users/steamuser/AppData/LocalLow/Claymatic Games/Platypus Reclayed/"
                       "Store/Steam_test/Cloud/profile_0.json")
            profile.parent.mkdir(parents=True)
            own = {"name": "A", "score": 12, "timestamp": 1}
            other = {"name": "B", "score": 42, "timestamp": 2}
            profile.write_text(json.dumps({"stringValues": {"HighScores": json.dumps([own])},
                                           "intValues": {"UnlockAll": 7}}))
            shared = root / "shared"
            for user in module.USERS:
                (shared / user).mkdir(parents=True)
            (shared / "romy/scores.json").write_text(json.dumps([other]))
            with patch.object(module, "game_running", return_value=False):
                module.sync(home, "oscar", shared)
                updated = json.loads(profile.read_text())
                self.assertEqual(updated["intValues"]["UnlockAll"], 7)
                self.assertEqual(json.loads(updated["stringValues"]["HighScores"]), [own, other])
                backups = list((home / ".local/state/kidsbook-platypus-sync").glob("*profile_0.json"))
                self.assertEqual(len(backups), 1)
                self.assertEqual(json.loads(backups[0].read_text())["intValues"]["UnlockAll"], 7)
                module.sync(home, "oscar", shared)
                self.assertEqual(len(list(backups[0].parent.glob("*profile_0.json"))), 1)

    def test_running_game_never_updates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(module, "game_running", return_value=True):
                module.sync(root / "home", "oscar", root / "shared")
            self.assertFalse((root / "shared").exists())

    def test_bad_snapshot_is_rejected(self):
        with self.assertRaises(ValueError):
            module.records([{"name": "A", "score": "invalid"}])
        with self.assertRaises(ValueError):
            module.records({"not": "a list"})


if __name__ == "__main__":
    unittest.main()
