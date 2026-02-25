import unittest

from rts_pmf.parity import PARITY_STORE, ParityScenario
from rts_pmf.replay import CommandEnvelope, ReplayFile, ReplayHeader


def make_replay(duration: float = 10.0) -> ReplayFile:
    return ReplayFile(
        header=ReplayHeader(
            simVersion="0.1.0",
            mapHash="m1",
            rulesChecksum="r1",
            seed="seed",
            mode="1v1",
        ),
        commands=[
            CommandEnvelope(1, "p1", "gather", {"amount": 100}, 1),
            CommandEnvelope(2, "p1", "train_unit", {"cost": 80, "count": 1}, 2),
            CommandEnvelope(3, "p2", "gather", {"amount": 90}, 1),
        ],
        metadata={"duration": duration},
    )


class ParityTests(unittest.TestCase):
    def test_import_and_report(self) -> None:
        PARITY_STORE.references.clear()
        PARITY_STORE.state_hash_streams.clear()

        scenario = ParityScenario(
            scenario_id="scn-1",
            expected_window={"duration": 10.0},
            tolerances={"duration": 2.0, "command_count": 0.0},
            notes="test",
        )

        ref = make_replay(duration=10.0)
        PARITY_STORE.import_reference(scenario, ref)

        report = PARITY_STORE.parity_report("scn-1", make_replay(duration=11.5))
        self.assertTrue(report.pass_fail)
        self.assertTrue(report.hash_matches)

    def test_state_hash_stream(self) -> None:
        result = PARITY_STORE.add_state_hash_stream("match-1", ["h1", "h2"])
        self.assertEqual(result["totalHashes"], 2)


if __name__ == "__main__":
    unittest.main()
