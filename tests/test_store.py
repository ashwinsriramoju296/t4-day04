import contextlib
import io
import json
import os
import tempfile
import unittest

from t4d4 import cli
from t4d4.store import DecisionStore


class StoreTests(unittest.TestCase):
    def test_missing_store_loads_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = DecisionStore(os.path.join(tmp, "missing.json"))
            self.assertEqual(store.load(), {"events": []})

    def test_append_keeps_previous_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = DecisionStore(os.path.join(tmp, "nested", "decisions.json"))
            first = store.append("TEST", {"synthetic": True}, {"decision": "A"})
            second = store.append("TEST", {"synthetic": False}, {"decision": "B"})
            self.assertNotEqual(first["event_id"], second["event_id"])
            events = store.events_for("TEST")
            self.assertEqual([e["decision"]["decision"] for e in events], ["A", "B"])
            self.assertTrue(events[0]["synthetic_input"])
            self.assertFalse(events[1]["synthetic_input"])

    def test_bad_store_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"wrong": []}, handle)
            with self.assertRaises(ValueError):
                DecisionStore(path).append("TEST", {}, {})

    def test_cli_error_returns_code_2(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(
                [
                    "roi",
                    "gridwindow",
                    "--assumptions",
                    '{"windows_per_week": 1}',
                ]
            )
        self.assertEqual(code, 2)
        self.assertIn("missing assumption", json.loads(buf.getvalue())["error"])


if __name__ == "__main__":
    unittest.main()
