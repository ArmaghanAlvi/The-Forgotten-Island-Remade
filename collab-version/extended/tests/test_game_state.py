"""GameState tests: snapshot shape, status words, new_day, reset."""
import unittest

from game.state import (AUTO_SPEED, GameState, cap_reason, health_word, hp_cap, hunger_word,
                        sanity_word, watch_text)


class StateTests(unittest.TestCase):
    def test_snapshot_shape(self):
        snap = GameState().snapshot()
        self.assertEqual(set(snap), {
            "hp", "max_hp", "hp_cap", "cap_reason", "hunger", "sanity", "attack", "armor",
            "weapon", "armor_name", "items", "materials", "watch", "minutes", "day",
            "health_word", "hunger_word", "sanity_word", "perks"})
        self.assertEqual(snap["max_hp"], 20)
        self.assertEqual((snap["hp"], snap["hp_cap"], snap["cap_reason"]), (17, 17, "Hungry"))
        self.assertEqual((snap["hunger"], snap["sanity"], snap["minutes"], snap["watch"]),
                         (12, 20, 0, "6:00 AM"))
        self.assertEqual(snap["items"], ("Wristwatch",))
        self.assertEqual(snap["materials"], {"sticks": 0, "stone": 0, "vines": 0, "turtle_shell": 0,
                                             "hide": 0, "bone": 0})
        self.assertEqual((snap["health_word"], snap["hunger_word"], snap["sanity_word"]),
                         ("Healthy", "Hungry", "Sane"))

    def test_snapshot_is_a_fresh_copy(self):
        state = GameState()
        snap = state.snapshot()
        snap["materials"]["sticks"] = 99
        state.materials["stone"] = 3
        self.assertEqual(state.materials["sticks"], 0)
        self.assertEqual(snap["materials"]["stone"], 0)
        self.assertIsNot(state.snapshot(), state.snapshot())

    def test_status_words(self):
        self.assertEqual([health_word(h) for h in (20, 15, 14.5, 10, 9, 5.5, 5, 0)],
                         ["Healthy", "Healthy", "Moderate", "Moderate", "Unhealthy", "Unhealthy", "Dying", "Dying"])
        self.assertEqual([hunger_word(h) for h in (0, 4, 5, 9, 10, 14, 15, 19)],
                         ["Full", "Full", "Satiated", "Satiated", "Hungry", "Hungry", "Starving", "Starving"])
        self.assertEqual([sanity_word(s) for s in (20, 16, 15, 11, 10, 6, 5, 1, 0, -3)],
                         ["Sane", "Sane", "Fraying", "Fraying", "Unstable", "Unstable",
                          "Fractured", "Fractured", "Gone", "Gone"])
        self.assertEqual(GameState(sanity=7).sanity_level(), "Unstable")

    def test_hp_caps(self):
        self.assertEqual([hp_cap(h) for h in (0, 4, 5, 9, 10, 14, 15, 19)],
                         [20, 20, 20, 20, 17, 17, 14, 14])
        self.assertEqual([cap_reason(h) for h in (4, 9, 10, 15)], [None, None, "Hungry", "Starving"])

    def test_watch_text(self):
        self.assertEqual([watch_text(m) for m in (0, 83, 360, 361, 420, 1079, 1080)],
                         ["6:00 AM", "7:23 AM", "12:00 PM", "12:01 PM", "1:00 PM", "11:59 PM", "12:00 AM"])

    def test_new_day(self):
        state = GameState(death_count=2, restarts=1, hp=3, weapon="Bone Spear", weapon_dmg=3,
                          armor=1, armor_name="Leather Tunic", hunger=17, sanity=9, minutes=840,
                          hunger_minutes=50, watch="8:00 PM", setting="volcano", scene="volcano",
                          inventory=("Stone Knife",), endings={"escape"})
        state.materials["vines"] = 6
        state.new_day()
        self.assertEqual(state.day, 4)
        self.assertEqual(state.sanity, 9)          # game.flow takes the sanity costs
        self.assertEqual((state.hp, state.weapon_dmg, state.armor, state.hunger), (17, 0.5, 0, 12))
        self.assertEqual((state.minutes, state.hunger_minutes, state.watch, state.setting, state.scene),
                         (0, 0, "6:00 AM", "beach", "beach"))
        self.assertEqual((state.weapon, state.armor_name, state.inventory), (None, None, ("Wristwatch",)))
        self.assertEqual(state.materials["vines"], 0)
        self.assertEqual((state.death_count, state.restarts, state.endings), (2, 1, {"escape"}))

    def test_reset_for_new_game_keeps_endings_and_mode(self):
        state = GameState(text_mode="manual", death_count=3, sanity=4, endings={"escape"}, hp=4)
        state.reset_for_new_game()
        self.assertEqual(state, GameState(text_mode="manual", endings={"escape"}))

    def test_auto_speed(self):
        self.assertEqual(AUTO_SPEED, 0.62)


if __name__ == "__main__":
    unittest.main()
