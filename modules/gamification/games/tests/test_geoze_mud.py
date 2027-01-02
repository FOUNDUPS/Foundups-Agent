import unittest

from modules.gamification.games.src.geoze_mud import MemoryGeozeStore, private_entitlement, route_geoze_mud_command


class GeozeMudTest(unittest.TestCase):
    def setUp(self):
        self.store = MemoryGeozeStore()
        self.n = 0

    def play(self, text, user="synthetic-author", channel="move2japan"):
        self.n += 1
        return route_geoze_mud_command(
            text,
            channel_key=channel,
            author_id=user,
            event_id=f"synthetic-message-{self.n}",
            store=self.store,
            now_ms=self.n * 1000,
        )

    def test_exact_token_and_wrong_channel(self):
        self.assertIsNone(self.play("!geozex"))
        self.assertIsNone(self.play("!geoze", channel="foundups"))
        self.assertIn("HP 3/3", self.play("!geoze"))

    def test_solvable_route_unlocks_only_that_player(self):
        for command in (
            "!geoze graze in moss",
            "!geoze east into cover",
            "!geoze hide to avoid a hunter",
            "!geoze north to a seam",
            "!geoze search to find P",
        ):
            reply = self.play(command)
            self.assertIsInstance(reply, str)
        self.assertTrue(private_entitlement(
            channel_key="move2japan", author_id="synthetic-author", store=self.store
        ))
        self.assertFalse(private_entitlement(
            channel_key="move2japan", author_id="other-author", store=self.store
        ))

    def test_replay_is_suppressed_and_state_is_persistent(self):
        first = route_geoze_mud_command(
            "!geoze join", channel_key="move2japan", author_id="a",
            event_id="same", store=self.store, now_ms=0
        )
        second = route_geoze_mud_command(
            "!geoze join", channel_key="move2japan", author_id="a",
            event_id="same", store=self.store, now_ms=9000
        )
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertIn("HP 3/3", self.play("!geoze status", user="a"))

    def test_bounded_usage_and_independent_lives(self):
        reply = self.play("!geoze " + "x" * 500)
        self.assertLessEqual(len(reply), 280)
        other = self.play("!geoze", user="b")
        self.assertIn("HP 3/3", other)


if __name__ == "__main__":
    unittest.main()