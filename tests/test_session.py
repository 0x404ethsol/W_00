import unittest

from rts_pmf.session import SessionStore


class SessionTests(unittest.TestCase):
    def test_lobby_match_flow(self) -> None:
        store = SessionStore()
        lobby = store.create_lobby("2v2", "p1")
        store.join_lobby(lobby.lobby_id, "p2")

        store.ready_lobby(lobby.lobby_id, "p1", True)
        store.ready_lobby(lobby.lobby_id, "p2", True)

        match = store.start_match(lobby.lobby_id)
        self.assertTrue(match.started)

        store.push_command(match.match_id, {"tick": 4, "commandType": "move"})
        frame = store.pull_frame(match.match_id, since_tick=0)
        self.assertEqual(frame["tick"], 4)
        self.assertEqual(len(frame["commands"]), 1)

        ended = store.end_match(match.match_id, winner_team="team_a")
        self.assertTrue(ended.ended)


if __name__ == "__main__":
    unittest.main()
