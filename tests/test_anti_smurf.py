import unittest

from rts_pmf.anti_smurf import AntiSmurfSignal, requires_calibration_queue, smurf_confidence


class AntiSmurfTests(unittest.TestCase):
    def test_high_confidence_smurf_goes_to_calibration(self) -> None:
        confidence = smurf_confidence(
            AntiSmurfSignal(
                account_age_days=4,
                win_rate_last_20=0.9,
                mechanics_percentile=0.98,
                surrender_rate=0.0,
            )
        )
        self.assertGreaterEqual(confidence, 0.65)
        self.assertTrue(requires_calibration_queue(confidence))


if __name__ == "__main__":
    unittest.main()
