import unittest

from rts_pmf.models import QueueMode
from rts_pmf.queue_health import QueueHealthState, evaluate_queue_health


class QueueHealthTests(unittest.TestCase):
    def test_low_concurrency_adds_incentives(self) -> None:
        state = QueueHealthState(
            mode=QueueMode.THREE_V_THREE,
            queue_depth=3,
            average_wait_seconds=150,
            region="us-east",
        )
        decision = evaluate_queue_health(state)
        self.assertGreaterEqual(decision.search_window_seconds, 60)
        self.assertIn("+15%_style_xp", decision.incentives)
        self.assertIn("priority_matchmaking_token", decision.incentives)

    def test_healthy_queue_has_neutral_bias(self) -> None:
        state = QueueHealthState(
            mode=QueueMode.ONE_V_ONE,
            queue_depth=30,
            average_wait_seconds=35,
            region="us-east",
        )
        decision = evaluate_queue_health(state)
        self.assertEqual(decision.map_weight_bias["classic_plateau"], 1.0)


if __name__ == "__main__":
    unittest.main()
