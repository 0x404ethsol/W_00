import unittest

from rts_pmf.models import SeasonProgress
from rts_pmf.rivalry import update_rivalry
from rts_pmf.models import RivalryRecord
from rts_pmf.season import apply_ranked_result


class RivalryAndSeasonTests(unittest.TestCase):
    def test_rivalry_grudge_increases_on_losses(self) -> None:
        record = RivalryRecord(
            opponentTeamId="opp-1",
            matchesPlayed=3,
            wins=1,
            streak=-2,
            grudgeLevel=20,
        )
        updated = update_rivalry(record, won=False)
        self.assertEqual(updated.matchesPlayed, 4)
        self.assertGreater(updated.grudgeLevel, record.grudgeLevel)

    def test_season_demotion_protection(self) -> None:
        progress = SeasonProgress(
            seasonId="s1",
            rank="Gold",
            divisionPoints=610,
            passTier=4,
            missionProgress={"demotion_shield": 1},
        )
        updated = apply_ranked_result(progress, won=False, performance_score=10)
        self.assertEqual(updated.rank, "Gold")
        self.assertEqual(updated.divisionPoints, 610)
        self.assertEqual(updated.missionProgress.get("demotion_shield"), 0)


if __name__ == "__main__":
    unittest.main()
