import unittest

from rts_pmf.kpi import AlphaKPI, EconomyKPI, PreAlphaKPI, evaluate_alpha, evaluate_economy, evaluate_pre_alpha


class KpiTests(unittest.TestCase):
    def test_pre_alpha_pass_case(self) -> None:
        result = evaluate_pre_alpha(
            PreAlphaKPI(
                day1_return_rate=0.4,
                onboarding_completion_rate=0.8,
                replay_view_rate=0.3,
                average_matches_per_session=2.5,
            )
        )
        self.assertTrue(result.passed)

    def test_alpha_fails_on_mode_split(self) -> None:
        result = evaluate_alpha(
            AlphaKPI(
                day7_retention=0.25,
                ranked_conversion_rate=0.5,
                mode_split={"1v1": 0.7, "2v2": 0.2, "3v3": 0.1},
                queue_time_by_region_sec={"us-east": 150},
            )
        )
        self.assertFalse(result.passed)
        self.assertFalse(result.details["mode_split_stability"])

    def test_economy_requires_zero_integrity_violations(self) -> None:
        result = evaluate_economy(
            EconomyKPI(
                cosmetic_attach_rate=0.12,
                non_spender_retention_parity=0.93,
                integrity_violations=1,
            )
        )
        self.assertFalse(result.passed)


if __name__ == "__main__":
    unittest.main()
