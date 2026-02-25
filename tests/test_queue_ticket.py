import unittest

from rts_pmf.models import MapSize, QueueMode, QueueRequest, RoleIntent
from rts_pmf.rts_service import RtsPmfService


class QueueTicketTests(unittest.TestCase):
    def test_enqueue_tracks_map_size_preference(self) -> None:
        service = RtsPmfService()
        response = service.enqueue(
            QueueRequest(
                playerId="p1",
                mode=QueueMode.ONE_V_ONE,
                partyId=None,
                region="na",
                roleIntent=RoleIntent.MACRO_ANCHOR,
                factionPool=["atlas"],
                mapVetoes=[],
                mapSizePreference=MapSize.MEDIUM,
            )
        )
        self.assertEqual(response["mapSizePreference"], "medium")
        self.assertEqual(response["queue_size"], 1)

    def test_queue_evaluation_includes_estimated_wait(self) -> None:
        service = RtsPmfService()
        service.enqueue(
            QueueRequest(
                playerId="p2",
                mode=QueueMode.TWO_V_TWO,
                partyId=None,
                region="eu",
                roleIntent=RoleIntent.FLEX,
                factionPool=["atlas"],
                mapVetoes=[],
                mapSizePreference=MapSize.ANY,
            )
        )
        health = service.evaluate_queue(QueueMode.TWO_V_TWO, "eu")
        self.assertIn("estimated_wait_seconds", health)
        self.assertGreater(float(health["estimated_wait_seconds"]), 0.0)


if __name__ == "__main__":
    unittest.main()

