import unittest

from rts_pmf.onboarding import ONBOARDING_STEPS, OnboardingStore


class OnboardingTests(unittest.TestCase):
    def test_current_returns_default_state(self) -> None:
        store = OnboardingStore()
        current = store.current("p1")
        self.assertEqual(current["state"]["stepId"], ONBOARDING_STEPS[0]["stepId"])
        self.assertEqual(current["state"]["completion"], 0.0)

    def test_complete_step_advances_and_tracks_signals(self) -> None:
        store = OnboardingStore()
        result = store.complete_step(
            player_id="p2",
            step_id=str(ONBOARDING_STEPS[0]["stepId"]),
            skill_signals={"macro": 0.83, "scouting": 0.47},
        )
        self.assertTrue(result["updated"])
        self.assertEqual(result["completedStep"], ONBOARDING_STEPS[0]["stepId"])
        self.assertEqual(result["nextStep"], ONBOARDING_STEPS[1]["stepId"])
        self.assertGreater(result["state"]["completion"], 0.0)
        self.assertAlmostEqual(result["state"]["skillSignals"]["macro"], 0.83)


if __name__ == "__main__":
    unittest.main()
