import unittest

from rts_pmf.map_originality import originality_report, topology_similarity


def map_stub(map_id: str, x_shift: int = 0):
    return {
        "mapId": map_id,
        "width": 1200,
        "height": 720,
        "obstacles": [{"x": 500 + x_shift, "y": 220, "w": 120, "h": 100}],
        "resourceNodes": [
            {"x": 190 + x_shift, "y": 180},
            {"x": 1010 + x_shift, "y": 180},
            {"x": 600 + x_shift, "y": 360},
        ],
        "objectiveNodes": [
            {"x": 600 + x_shift, "y": 120},
            {"x": 600 + x_shift, "y": 600},
            {"x": 600 + x_shift, "y": 360},
        ],
    }


class MapOriginalityTests(unittest.TestCase):
    def test_similarity_high_for_matching_topology(self) -> None:
        a = map_stub("a")
        b = map_stub("b")
        score = topology_similarity(a, b)
        self.assertGreaterEqual(score, 0.9)

    def test_originality_report_flags_near_copy(self) -> None:
        candidate = map_stub("candidate")
        references = [map_stub("ref-near"), map_stub("ref-far", x_shift=180)]
        report = originality_report(candidate, references, threshold=0.82)
        self.assertFalse(report.passes)
        self.assertGreaterEqual(report.max_similarity, 0.82)


if __name__ == "__main__":
    unittest.main()
