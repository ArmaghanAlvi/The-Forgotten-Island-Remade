"""GameState tests: snapshot shape, status words, new_day, reset."""
import unittest

from game.state import AUTO_SPEED, GameState, health_word, hunger_word, insanity_word


class StateTests(unittest.TestCase):
    def test_snapshot_shape(self):
        snap = GameState().snapshot()
        self.assertEqual(set(snap), {
            "hp", "max_hp", "hunger", "insanity", "attack", "armor", "weapon", "armor_name",
            "items", "materials", "watch", "day", "health_word", "hunger_word", "insanity_word"})
        self.assertEqual(snap["max_hp"], 20)
        self.assertEqual(snap["items"], ("Wristwatch",))
        self.assertEqual(snap["materials"], {"sticks": 0, "stone": 0, "vines": 0, "turtle_shell": 0})
        self.assertEqual((snap["health_word"], snap["hunger_word"], snap["insanity_word"]),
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
        self.assertEqual([hunger_word(h) for h in (15, 14, 10, 9, 5, 4, 0)],
                         ["Starving", "Hungry", "Hungry", "Moderately Hungry", "Moderately Hungry", "Full", "Full"])
        self.assertEqual([insanity_word(i) for i in (20, 15, 14, 10, 9, 5, 4)],
                         ["Near-Insane", "Near-Insane", "Unstable", "Unstable", "Relatively Sane",
                          "Relatively Sane", "Sane"])

    def test_new_day(self):
        state = GameState(death_count=2, restarts=1, hp=3, weapon="Bone Spear", weapon_dmg=3,
                          armor=1, armor_name="Leather Tunic", hunger=17, insanity=4, hour=14,
                          watch="8:00 PM", setting="volcano", scene="volcano",
                          inventory=("Stone Knife",), endings={"escape"})
        state.materials["vines"] = 6
        state.new_day()
        self.assertEqual(state.day, 4)
        self.assertEqual(state.insanity, 8)
        self.assertEqual((state.hp, state.weapon_dmg, state.armor, state.hunger), (20, 0.5, 0, 10))
        self.assertEqual((state.hour, state.watch, state.setting, state.scene), (0, "6:00 AM", "beach", "beach"))
        self.assertEqual((state.weapon, state.armor_name, state.inventory), (None, None, ("Wristwatch",)))
        self.assertEqual(state.materials["vines"], 0)
        self.assertEqual((state.death_count, state.restarts, state.endings), (2, 1, {"escape"}))

    def test_reset_for_new_game_keeps_endings_and_mode(self):
        state = GameState(text_mode="manual", death_count=3, insanity=12, endings={"escape"}, hp=4)
        state.reset_for_new_game()
        self.assertEqual(state, GameState(text_mode="manual", endings={"escape"}))

    def test_auto_speed(self):
        self.assertEqual(AUTO_SPEED, 0.62)


if __name__ == "__main__":
    unittest.main()
