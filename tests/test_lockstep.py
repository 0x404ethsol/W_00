import unittest

from rts_pmf.lockstep import LockstepStore, LockstepTurnCommand


class LockstepTests(unittest.TestCase):
    def test_turn_bundle_seals_with_authoritative_hash(self) -> None:
        store = LockstepStore()
        store.create_match("m1", ["p1", "p2"])
        store.submit_command(
            LockstepTurnCommand(
                match_id="m1",
                turn=4,
                player_id="p1",
                seq=1,
                command_type="move",
                payload={"x": 200, "y": 140},
            )
        )
        store.submit_command(
            LockstepTurnCommand(
                match_id="m1",
                turn=4,
                player_id="p2",
                seq=1,
                command_type="attack",
                payload={"targetId": "u_8"},
            )
        )
        # Duplicate sequence from same player should be dropped.
        store.submit_command(
            LockstepTurnCommand(
                match_id="m1",
                turn=4,
                player_id="p2",
                seq=1,
                command_type="attack",
                payload={"targetId": "u_9"},
            )
        )

        bundle = store.seal_turn("m1", 4)
        self.assertEqual(bundle.turn, 4)
        self.assertEqual(len(bundle.accepted_commands), 2)
        self.assertEqual(len(bundle.dropped_commands), 1)
        self.assertTrue(bundle.authoritative_hash)

    def test_hash_audit_reports_desync(self) -> None:
        store = LockstepStore()
        store.create_match("m2", ["p1", "p2"])
        store.submit_command(
            LockstepTurnCommand(
                match_id="m2",
                turn=1,
                player_id="p1",
                seq=1,
                command_type="move",
                payload={"x": 10, "y": 20},
            )
        )
        bundle = store.seal_turn("m2", 1)
        store.report_hash("m2", 1, "p1", bundle.authoritative_hash)
        store.report_hash("m2", 1, "p2", "bad-hash")
        audit = store.audit_turn("m2", 1)
        self.assertEqual(audit["status"], "desync")
        self.assertEqual(audit["mismatchedPlayers"], ["p2"])
        self.assertEqual(len(audit["desyncReports"]), 1)
        self.assertEqual(audit["desyncReports"][0]["divergenceClass"], "hash_mismatch")

    def test_turn_ack_and_resync_window(self) -> None:
        store = LockstepStore()
        store.create_match("m3", ["p1", "p2"])
        store.submit_command(
            LockstepTurnCommand(
                match_id="m3",
                turn=2,
                player_id="p1",
                seq=1,
                command_type="move",
                payload={"x": 14, "y": 29},
            )
        )
        store.submit_command(
            LockstepTurnCommand(
                match_id="m3",
                turn=2,
                player_id="p2",
                seq=1,
                command_type="move",
                payload={"x": 15, "y": 31},
            )
        )
        store.seal_turn("m3", 2)

        ack = store.ack_turn("m3", 2, "p1")
        self.assertFalse(ack["allAcked"])
        self.assertEqual(ack["ackedCount"], 1)

        ack = store.ack_turn("m3", 2, "p2")
        self.assertTrue(ack["allAcked"])
        self.assertEqual(ack["ackedCount"], 2)

        resync = store.resync_window("m3", 1, 3)
        self.assertEqual(resync["bundleCount"], 1)
        self.assertEqual(resync["bundles"][0]["turn"], 2)


if __name__ == "__main__":
    unittest.main()
