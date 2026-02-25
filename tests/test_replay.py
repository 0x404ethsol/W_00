import unittest

from rts_pmf.replay import (
    CommandEnvelope,
    ReplayFile,
    ReplayHeader,
    run_replay_to_state_hashes,
    state_hash,
    verify_replay_determinism,
)


class ReplayTests(unittest.TestCase):
    def test_state_hash_stable_for_same_snapshot(self) -> None:
        snapshot = {"tick": 10, "resources": {"p1": 500}, "units": {"p1": 4}}
        h1 = state_hash(snapshot)
        h2 = state_hash(snapshot)
        self.assertEqual(h1, h2)

    def test_replay_verification_reports_deterministic(self) -> None:
        replay = ReplayFile(
            header=ReplayHeader(
                simVersion="0.1.0",
                mapHash="classic_plateau_v1",
                rulesChecksum="rules-v1",
                seed="seed-1",
                mode="2v2",
            ),
            commands=[
                CommandEnvelope(1, "p1", "gather", {"amount": 120}, 1),
                CommandEnvelope(2, "p2", "gather", {"amount": 120}, 1),
                CommandEnvelope(3, "p1", "train_unit", {"cost": 90, "count": 1}, 2),
                CommandEnvelope(4, "p2", "capture_objective", {"objectiveId": "intel_uplink"}, 2),
            ],
            metadata={"winner": "team_a"},
        )

        deterministic, final_hash, frames = verify_replay_determinism(replay, runs=4)
        self.assertTrue(deterministic)
        self.assertEqual(frames, 4)
        self.assertEqual(len(final_hash), 64)

    def test_replay_hash_count_matches_commands(self) -> None:
        replay = ReplayFile(
            header=ReplayHeader("0.1.0", "map", "rules", "seed", "1v1"),
            commands=[
                CommandEnvelope(1, "p1", "gather", {"amount": 100}, 1),
                CommandEnvelope(2, "p1", "spend", {"amount": 60}, 2),
            ],
            metadata={},
        )
        hashes = run_replay_to_state_hashes(replay)
        self.assertEqual(len(hashes), 2)


if __name__ == "__main__":
    unittest.main()
