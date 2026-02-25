import unittest

from rts_pmf.lockstep import LockstepStore
from rts_pmf.realtime_gateway import RealtimeGateway


class RealtimeGatewayTests(unittest.TestCase):
    def test_turn_commands_ack_and_bundle(self) -> None:
        store = LockstepStore()
        gateway = RealtimeGateway(store=store)
        gateway.create_match({"matchId": "m1", "players": ["p1", "p2"]})

        envelopes = gateway.handle(
            "m1",
            "p1",
            {
                "type": "turn_commands",
                "sealAfterSubmit": True,
                "commands": [
                    {"turn": 3, "seq": 1, "commandType": "move", "payload": {"x": 120, "y": 80}}
                ],
            },
        )

        self.assertEqual(len(envelopes), 2)
        self.assertEqual(envelopes[0].type, "turn_ack")
        self.assertEqual(envelopes[1].type, "turn_bundle")
        self.assertTrue(envelopes[1].broadcast)
        self.assertEqual(envelopes[1].payload["turn"], 3)

    def test_hash_report_mismatch_emits_desync_notice(self) -> None:
        store = LockstepStore()
        gateway = RealtimeGateway(store=store)
        gateway.create_match({"matchId": "m2", "players": ["p1", "p2"]})

        gateway.handle(
            "m2",
            "p1",
            {
                "type": "turn_commands",
                "sealAfterSubmit": True,
                "commands": [
                    {"turn": 1, "seq": 1, "commandType": "move", "payload": {"x": 11, "y": 22}}
                ],
            },
        )

        envelopes = gateway.handle("m2", "p1", {"type": "hash_report", "turn": 1, "stateHash": "bad"})
        self.assertEqual(envelopes[0].type, "hash_report_ack")
        self.assertEqual(envelopes[1].type, "desync_notice")
        self.assertTrue(envelopes[1].broadcast)
        self.assertEqual(envelopes[1].payload["turn"], 1)

    def test_resync_request_returns_bundle_window(self) -> None:
        store = LockstepStore()
        gateway = RealtimeGateway(store=store)
        gateway.create_match({"matchId": "m3", "players": ["p1", "p2"]})

        gateway.handle(
            "m3",
            "p1",
            {
                "type": "turn_commands",
                "sealAfterSubmit": True,
                "commands": [
                    {"turn": 2, "seq": 1, "commandType": "move", "payload": {"x": 7, "y": 9}}
                ],
            },
        )

        envelopes = gateway.handle("m3", "p1", {"type": "resync_request", "fromTurn": 1, "toTurn": 3})
        self.assertEqual(len(envelopes), 1)
        self.assertEqual(envelopes[0].type, "resync_bundle")
        self.assertEqual(envelopes[0].payload["bundleCount"], 1)


if __name__ == "__main__":
    unittest.main()

