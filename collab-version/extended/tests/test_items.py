"""Extended: hide and bone, the Bone Spear, Hide Armor, Wooden Shield and Torch, the
kind-first Craft menu, and the capture that takes everything but the Stone Knife."""
import random
import unittest
import unittest.mock

from game import mechanics, story
from game.mechanics import (BOSS, RECIPES, combat_stats, craft_disabled_reason, focus_after,
                            enemy_weights, miss_chance)
from game.state import GameState
from ui.plain import ScriptedUI
from ui.tui import SANITY_BLOTCHES, SanityBlotches


def started(state, answers=()):
    ui = ScriptedUI(list(answers))
    ui.start(state)
    return ui


def recipe(name):
    return next(r for r in RECIPES if r.name == name)


class RecipeTests(unittest.TestCase):
    def test_new_recipes(self):
        self.assertEqual((recipe("Bone Spear").cost, recipe("Bone Spear").value), ({"sticks": 2, "bone": 2}, 6))
        self.assertEqual((recipe("Hide Armor").cost, recipe("Hide Armor").value), ({"hide": 6}, 3))
        self.assertEqual(recipe("Wooden Shield").cost, {"sticks": 5})
        self.assertEqual(recipe("Torch").cost, {"sticks": 1, "hide": 1})

    def test_ranking(self):
        # Bone Spear below the Magic Spear, Hide Armor between Shell Armor and the Magic Tunic,
        # the Wooden Shield below the goblin's Shield
        self.assertLess(recipe("Bone Spear").value, 8)
        self.assertLess(recipe("Shell Armor").value, recipe("Hide Armor").value)
        self.assertLess(recipe("Hide Armor").value, 5)
        self.assertLess(mechanics.WOODEN_SHIELD_BLOCK, mechanics.SHIELD_BLOCK)

    def test_wooden_shield_block_and_a_shield_wins(self):
        state = GameState(inventory=("Wristwatch", "Wooden Shield"))
        self.assertEqual(combat_stats(state)["block"], 3)
        state.inventory += ("Shield",)
        self.assertEqual(combat_stats(state)["block"], 5)
        state.materials["sticks"] = 5
        self.assertEqual(craft_disabled_reason(state, recipe("Wooden Shield")), "You already have a better shield")

    def test_one_wooden_shield(self):
        state = GameState(inventory=("Wooden Shield",))
        state.materials["sticks"] = 5
        self.assertEqual(craft_disabled_reason(state, recipe("Wooden Shield")), "You already have a shield")

    def test_torches_stack(self):
        state = GameState()
        state.materials.update(sticks=2, hide=2)
        ui = started(state, ["Craft", "Tools", "Torch", "Craft", "Tools", "Torch"])
        mechanics.manage_resources(ui, state)
        self.assertEqual(mechanics.torches(state), 2)

    def test_kind_menu_disables_empty_kinds(self):
        state = GameState()
        state.materials.update(sticks=1, hide=1)
        ui = started(state, ["Craft", "Back", "Collect resources", "Vines", "Vines",
                             "Collect resources", "Vines", "Vines"])
        mechanics.manage_resources(ui, state)
        kinds = next(a for a in ui.calls_named("menu") if a[0] == mechanics.CRAFT_KIND_PROMPT)
        self.assertEqual(set(kinds[2]), {"Weapons", "Armor and shields"})


class DropTests(unittest.TestCase):
    def test_animal_parts(self):
        state = GameState()
        with unittest.mock.patch.object(mechanics.random, "randint", side_effect=[1, 3, 1, 2]):
            got = mechanics.animal_parts(state, ("hide", "bone"))
        self.assertEqual(got, ["3 hide", "2 bone"])
        self.assertEqual((state.materials["hide"], state.materials["bone"]), (3, 2))

    def test_rates(self):
        random.seed(5)
        state = GameState()
        hides = bones = 0
        for _ in range(4000):
            got = mechanics.animal_parts(state, ("hide", "bone"))
            hides += any("hide" in g for g in got)
            bones += any("bone" in g for g in got)
        self.assertAlmostEqual(hides / 4000, 0.5, delta=0.03)
        self.assertAlmostEqual(bones / 4000, 0.5, delta=0.03)

    def test_who_drops_what(self):
        for animal in ("fox", "wolf", "cougar", "bear", "beast", "armored beast"):
            self.assertEqual(mechanics.FIGHT_PARTS[animal], ("hide", "bone"))
        for other in ("tribesman", "goblin", "zombie", "armored zombie", BOSS):
            self.assertNotIn(other, mechanics.FIGHT_PARTS)
        self.assertEqual(mechanics.HUNT_PARTS["duck"], ("bone",))

    def test_fight_win_message(self):
        state = GameState(hunger=5, hp=20, weapon="Stone Spear", weapon_dmg=4)
        ui = started(state, ["attack"] * 50)
        with unittest.mock.patch.object(mechanics, "animal_parts", return_value=["2 hide"]):
            with unittest.mock.patch.dict(mechanics.ENEMIES, {"fox": mechanics.Enemy(1, 0)}):
                self.assertEqual(mechanics.fight(ui, state, "fox"), "win")
        self.assertIn("You take 2 hide from the fox.", ui.output)


class TorchTests(unittest.TestCase):
    def test_miss_chance_halved(self):
        state = GameState(sanity=3)                  # Fractured: 1/2
        self.assertEqual(miss_chance(state), 0.5)
        state.inventory += ("Torch",)
        self.assertEqual(miss_chance(state), 0.25)

    def test_two_torches_add_focus(self):
        state = GameState(inventory=("Torch",))
        self.assertEqual(combat_stats(state)["focus"], 2)
        state.inventory += ("Torch",)
        self.assertEqual(combat_stats(state)["focus"], 3)

    def test_boss_focus(self):
        for n, step in ((0, 5), (2, 5), (3, 4), (4, 3), (6, 3)):
            state = GameState(inventory=("Torch",) * n)
            self.assertEqual(mechanics.boss_focus(state), step, n)
        # the cap is still 3 stacks: 12 with 3 torches
        self.assertEqual(focus_after(BOSS, "Strong Willed", 8, 4), 12)
        self.assertEqual(focus_after(BOSS, "Strong Willed", 12, 4), 12)
        self.assertNotIn("focus", enemy_weights(BOSS, "Strong Willed", 100, 100, 12, 4))
        self.assertIn("focus", enemy_weights(BOSS, "Strong Willed", 100, 100, 12, 5))

    def test_blotches_half_as_often(self):
        class FakeUI:
            state = GameState(inventory=("Torch",))
        cfg = SANITY_BLOTCHES["Unstable"]
        with_torch = SanityBlotches(FakeUI(), seed=1).interval(cfg)
        FakeUI.state = GameState()
        without = SanityBlotches(FakeUI(), seed=1).interval(cfg)
        self.assertAlmostEqual(with_torch, 2 * without)



class CaveTests(unittest.TestCase):
    def inspections(self, inventory):
        state = GameState(inventory=inventory, hunger=0, hp=20)
        ui = started(state, ["Forest", "Cave", "Rest"])
        with unittest.mock.patch.object(mechanics, "combat", side_effect=["win", "lose"]):
            self.assertEqual(story.branch2(ui, state), "death")
        return ui.calls_named("wait_continue").count(("Inspect more closely",))

    def test_a_torch_means_one_look(self):
        self.assertEqual(self.inspections(("Wristwatch",)), 4)
        self.assertEqual(self.inspections(("Wristwatch", "Torch")), 1)


class CaptureTests(unittest.TestCase):
    def test_everything_but_the_knife_goes_and_the_escape_still_works(self):
        seen = {}

        class Watch(ScriptedUI):
            def notice(inner, text, button="OK"):
                seen.setdefault("notice", (text, dict(inner.state.materials)))
                return super().notice(text, button)

        state = GameState(inventory=("Wristwatch", "Stone Knife", "Bow", "Stone Ax"))
        state.materials.update(sticks=9, stone=9, vines=9, hide=9, bone=9, turtle_shell=9)
        ui = Watch(["Right", "Manage resources", "Collect resources", "Sticks", "Stone",
                    "Craft", "Tools", "Stone Ax"])
        ui.start(state)
        random.seed(0)
        self.assertEqual(story.branch1(ui, state), "escape")
        text, mats = seen["notice"]
        self.assertEqual(text, "+4 vines")
        self.assertEqual(mats, {"sticks": 0, "stone": 0, "vines": 4, "turtle_shell": 0, "hide": 0, "bone": 0})
        self.assertNotIn("Wristwatch", state.inventory)
        self.assertNotIn("Bow", state.inventory)
        self.assertIn("You take the vines you cut earlier and use them to bind the logs together, making a raft.",
                      ui.output)

    def test_without_crafting_the_ax_you_die(self):
        state = GameState(inventory=("Stone Knife",))
        ui = started(state, ["Right", "Rest"])
        random.seed(0)
        self.assertEqual(story.branch1(ui, state), "death")


if __name__ == "__main__":
    unittest.main()
