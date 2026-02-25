import tempfile
import unittest
from pathlib import Path

from rts_pmf.telemetry import TelemetryStore, event_from_payload


class TelemetryTests(unittest.TestCase):
    def test_ingest_and_stats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = TelemetryStore(Path(tmp) / "events.jsonl")
            events = [
                event_from_payload({"eventType": "match.lifecycle", "playerId": "p1", "mode": "2v2", "payload": {"phase": "start"}}),
                event_from_payload({"eventType": "combat.exchange", "playerId": "p1", "mode": "2v2", "payload": {"value": 10}}),
                event_from_payload({"eventType": "combat.exchange", "playerId": "p2", "mode": "2v2", "payload": {"value": 20}}),
                event_from_payload({"eventType": "landing.view", "playerId": "p3", "mode": "marketing", "payload": {"screen": "hero"}}),
            ]
            ingested = store.ingest(events)
            stats = store.stats()

            self.assertEqual(ingested, 4)
            self.assertEqual(stats["total"], 4)
            self.assertEqual(stats["byEventType"]["combat.exchange"], 2)
            self.assertEqual(stats["byFamily"]["landing"], 1)
            self.assertIn("onboarding", stats["taxonomy"])


if __name__ == "__main__":
    unittest.main()
