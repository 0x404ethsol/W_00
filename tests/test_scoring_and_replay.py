import unittest

from rts_pmf.replay_lessons import ReplayEvent, replay_to_lessons
from rts_pmf.scoring import RawPerformanceMetrics, score_post_match


class ScoringAndReplayTests(unittest.TestCase):
    def test_post_match_scoring_outputs_style_xp(self) -> None:
        perf = score_post_match(
            RawPerformanceMetrics(
                unspent_resource_ratio=0.12,
                effective_apm=175,
                scouting_uptime=0.62,
                team_ping_response_time_sec=2.1,
                control_group_usage=0.75,
                missed_supply_blocks=1,
                anti_air_reaction_failures=0,
            )
        )
        self.assertGreater(perf.style_xp, 45)
        self.assertLessEqual(perf.style_xp, 100)

    def test_replay_lessons_extracts_high_impact_mistakes(self) -> None:
        lessons = replay_to_lessons(
            [
                ReplayEvent(2.33, "resource_float", 1400),
                ReplayEvent(7.10, "missed_anti_air", 1),
                ReplayEvent(5.00, "idle_production", 24),
            ]
        )
        markers = {l.marker for l in lessons}
        self.assertIn("resource_float", markers)
        self.assertIn("missed_anti_air", markers)


if __name__ == "__main__":
    unittest.main()
