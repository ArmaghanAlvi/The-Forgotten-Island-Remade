"""Extended: the changes made after the Original Directed version was frozen.

Hunger gives back HP, scene changes fade the art, the enemy's HP bar is mirrored
(those two are also covered in test_t11_mechanics / test_t12_screen), "hurl", and the
ending titles centered word by word like the title screen.
"""

import unittest
from unittest import mock

from game import endings
from game.state import GameState
from ui.layout import Rect
from ui.story_pane import StoryPane

from tests.test_t12_screen import UITest


class SceneFadeTests(UITest):
    def record_dims(self, call):
        calls = []
        real = self.term.set_dim

        def spy(rect, factor):
            calls.append((rect, factor, self.ui.scene_pane.scene))
            return real(rect, factor)

        with mock.patch.object(self.term, "set_dim", spy):
            call()
        return calls

    def test_new_scene_fades_only_the_art(self):
        art, status = self.ui.layout.art, self.ui.layout.status
        calls = self.record_dims(lambda: self.ui.set_scene("cave"))
        self.assertTrue(calls)
        self.assertTrue(all(rect == art for rect, _f, _s in calls))      # never the status box
        self.assertNotIn(status, [rect for rect, _f, _s in calls])
        black = [scene for _r, f, scene in calls if f == 0.0]
        self.assertIn("forest", black)                                   # old scene fades out
        self.assertIn("cave", black)                                     # new one starts black
        self.assertEqual(calls[-1][1], 1.0)                              # and ends fully shown
        self.assertEqual(self.ui.scene_pane.scene, "cave")

    def test_same_scene_does_not_fade(self):
        self.assertEqual(self.record_dims(lambda: self.ui.set_scene("forest")), [])

    def test_after_death_the_right_half_fades_in_as_before(self):
        self.ui.death()
        calls = self.record_dims(lambda: self.ui.set_scene("beach"))
        self.assertTrue(calls)
        self.assertTrue(all(rect == self.ui.layout.right for rect, _f, _s in calls))


class HungerHealTests(unittest.TestCase):
    def test_eat_returns_and_adds_the_cap_difference(self):
        state = GameState(hunger=12, hp=17)
        self.assertEqual(state.eat(3), 3)            # 9: Satiated
        self.assertEqual((state.hp, state.hp_cap()), (20, 20))
        self.assertEqual(state.eat(5), 0)            # already at the top cap
        self.assertEqual(state.hp, 20)


class FishingAndShellTests(unittest.TestCase):
    def test_fish_turtle_split_is_60_40(self):
        from game import mechanics
        seen = []

        class UI:
            def menu(self, *a, **k):
                return "Fish"

            def hunt(self, kind, animal, *a, **k):
                seen.append(animal)
                return "late"

            def hunt_result(self, text):
                pass

        for roll, animal in ((1, "fish"), (6, "fish"), (7, "turtle"), (10, "turtle")):
            seen.clear()
            with mock.patch.object(mechanics.random, "randint", side_effect=[roll, 5]):
                mechanics.hunt(UI(), GameState(weapon="Stone Spear"))
            self.assertEqual(seen, [animal], roll)

    def test_shell_armor_costs_6_shards(self):
        from game.mechanics import RECIPES
        shell = next(r for r in RECIPES if r.name == "Shell Armor")
        self.assertEqual(shell.cost, {"turtle_shell": 6})
        self.assertIn("6 turtleshell shards", shell.label)
        self.assertIn("-6 turtleshell shards", shell.message)


class TextTests(unittest.TestCase):
    def test_hurl_not_toss(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parent.parent / "game" / "story.py").read_text()
        self.assertIn("you hurl it into the volcano.", source)
        self.assertNotIn("toss it into the volcano", source)


class EndingTitleTests(unittest.TestCase):
    def words(self, art):
        return [w for w in art.split("\n\n") if w.strip()]

    def test_each_word_is_centered_on_its_own(self):
        pane = StoryPane(Rect(0, 0, 200, 60))
        pane.set_centered(True)
        for art in (endings.ESCAPE_ART, endings.NEW_BEGINNINGS_ART, endings.INSANITY_ART):
            pane.clear()
            pane.add_block(art)
            rows = pane.wrapped()
            start = 0
            for word in self.words(art):
                lines = word.split("\n")
                width = max(len(line.rstrip()) for line in lines)
                got = rows[start:start + len(lines)]
                self.assertEqual([r.text for r in got], lines)
                self.assertTrue(all(r.x == (200 - width) // 2 for r in got), word[:20])
                start += len(lines) + 1                  # the empty line between words

    def test_not_centered_outside_ending_mode(self):
        pane = StoryPane(Rect(0, 0, 200, 60))
        pane.add_block(endings.NEW_BEGINNINGS_ART)
        self.assertTrue(all(r.x == 0 for r in pane.wrapped()))


if __name__ == "__main__":
    unittest.main()
