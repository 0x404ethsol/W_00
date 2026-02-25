import unittest

from rts_pmf.matchmaking import assemble_match
from rts_pmf.models import QueueMode, QueueRequest, RoleIntent


class MatchmakingTests(unittest.TestCase):
    def test_2v2_role_aware_assembly(self) -> None:
        requests = [
            QueueRequest("p1", QueueMode.TWO_V_TWO, None, "us-east", RoleIntent.MACRO_ANCHOR, ["f1"], []),
            QueueRequest("p2", QueueMode.TWO_V_TWO, None, "us-east", RoleIntent.HARASS, ["f1"], []),
            QueueRequest("p3", QueueMode.TWO_V_TWO, None, "us-east", RoleIntent.SUPPORT, ["f1"], []),
            QueueRequest("p4", QueueMode.TWO_V_TWO, None, "us-east", RoleIntent.AIR_CONTROL, ["f1"], []),
        ]
        mmr = {
            "p1": {QueueMode.TWO_V_TWO: 1500},
            "p2": {QueueMode.TWO_V_TWO: 1510},
            "p3": {QueueMode.TWO_V_TWO: 1490},
            "p4": {QueueMode.TWO_V_TWO: 1505},
        }
        result = assemble_match(requests=requests, mode=QueueMode.TWO_V_TWO, mmr_by_player=mmr)
        self.assertEqual(len(result.team_a.player_ids), 2)
        self.assertEqual(len(result.team_b.player_ids), 2)
        self.assertLessEqual(result.mmr_gap, 20)
        self.assertGreaterEqual(result.role_coverage_score, 0.5)

    def test_3v3_party_constraints(self) -> None:
        requests = [
            QueueRequest("p1", QueueMode.THREE_V_THREE, "partyA", "us-east", RoleIntent.MACRO_ANCHOR, ["f1"], []),
            QueueRequest("p2", QueueMode.THREE_V_THREE, "partyA", "us-east", RoleIntent.HARASS, ["f1"], []),
            QueueRequest("p3", QueueMode.THREE_V_THREE, None, "us-east", RoleIntent.SUPPORT, ["f1"], []),
            QueueRequest("p4", QueueMode.THREE_V_THREE, None, "us-east", RoleIntent.AIR_CONTROL, ["f1"], []),
            QueueRequest("p5", QueueMode.THREE_V_THREE, None, "us-east", RoleIntent.FLEX, ["f1"], []),
            QueueRequest("p6", QueueMode.THREE_V_THREE, None, "us-east", RoleIntent.MACRO_ANCHOR, ["f1"], []),
        ]
        mmr = {pid: {QueueMode.THREE_V_THREE: 1500 + i * 5} for i, pid in enumerate(["p1", "p2", "p3", "p4", "p5", "p6"]) }
        result = assemble_match(requests=requests, mode=QueueMode.THREE_V_THREE, mmr_by_player=mmr)
        self.assertEqual(len(result.team_a.player_ids), 3)
        self.assertEqual(len(result.team_b.player_ids), 3)
        team_a = set(result.team_a.player_ids)
        team_b = set(result.team_b.player_ids)
        # Party members should remain on the same team.
        self.assertTrue({"p1", "p2"}.issubset(team_a) or {"p1", "p2"}.issubset(team_b))


if __name__ == "__main__":
    unittest.main()
