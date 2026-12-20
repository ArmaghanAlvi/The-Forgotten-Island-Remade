"""Rules tests: combat events, rest, hunting, resources and crafting."""
import ast
import random
import unittest
from pathlib import Path

from game import mechanics
from game.mechanics import COMBAT_HELP, HUNT_WINDOW, fight, fmt
from game.state import GameState
from ui.plain import OutOfAnswers, ScriptedUI

GAME_DIR = Path(__file__).resolve().parent.parent / "game"


def events(ui):
    return [args for name, args in ui.calls if name in ("combat_begin", "combat_event", "combat_end")]


class CombatTests(unittest.TestCase):
    def test_simple_fight_event_sequence(self):
        # The fox can only attack, so the enemy turns need no luck. Satiated: HP cap 20.
        state = GameState(weapon="Bone Spear", weapon_dmg=3, hunger=5, hp=20)
        ui = ScriptedUI(["block", "attack", "focus", "heal", "attack"])
        ui.start(state)
        random.seed(0)
        self.assertEqual(fight(ui, state, "fox"), "win")
        evs = events(ui)
        info = evs[0][5]
        self.assertIn(info["temperament"], mechanics.TEMPERAMENTS)
        self.assertEqual({k: v for k, v in info.items() if k != "temperament"},
                         {"attack": 1.0, "armor": 0.0, "heal": 0.0, "block": 2.0, "boss": False})
        self.assertEqual([evs[0][:5]] + evs[1:], [
            ("fox", 5, 5, 20, 20),                    # combat_begin
            ("player", "block_on", 2),
            ("player", "blocked", 0, 20),             # fox hits into the block
            ("player", "block_off"),
            ("enemy", "damage", 3, 2),                # 5 - 3
            ("player", "damage", 1, 19),
            ("player", "focus_on", 2),
            ("player", "damage", 1, 18),
            ("player", "heal", 2, 20),
            ("player", "damage", 1, 19),
            ("enemy", "damage", 2, 0),                # 3 + 2 focus, only 2 hp left
            ("player", "focus_off"),
            ("win", "You defeated the fox!"),         # combat_end
        ])
        self.assertIn("You encountered a(n) fox!", ui.output)
        self.assertIn("You blocked the fox's attack.", ui.output)
        self.assertIn("You attacked the fox. The fox has 2/5 hp remaining.", ui.output)
        self.assertIn("You focus on your breathing and gain +2 attack for one turn.", ui.output)
        self.assertIn("You take a moment to catch your breath. You recovered 2 hp and have 20/20 hp.", ui.output)
        self.assertEqual(state.hp, 19)
        self.assertEqual(state.weapon_dmg, 3)          # focus doesn't stick

    def test_losing_counts_a_death(self):
        state = GameState(hp=1)
        ui = ScriptedUI(["attack"])
        ui.start(state)
        random.seed(0)
        self.assertEqual(fight(ui, state, "fox"), "lose")
        self.assertEqual(state.death_count, 1)
        self.assertEqual(ui.calls_named("combat_end"), [("lose",)])
        self.assertIn("You lost to the fox.", ui.output)

    def test_enemy_block_on_and_off(self):
        # Enemies that start with a block (goblin: 1) show it until their first turn.
        state = GameState(weapon="Magic Spear", weapon_dmg=8)
        ui = ScriptedUI(["attack", "attack", "attack"])
        ui.start(state)
        random.seed(4)
        fight(ui, state, "goblin")
        evs = events(ui)
        self.assertEqual(evs[1], ("enemy", "block_on", 1))
        self.assertEqual(evs[2], ("enemy", "damage", 6, 4))         # 8 - (1 block + 1 armor)
        self.assertEqual(evs[3], ("enemy", "block_off"))

    def test_guardian_beast_cannot_be_run_from(self):
        state = GameState(setting="volcano")
        ui = ScriptedUI(["heal"])
        ui.start(state)
        random.seed(0)
        with self.assertRaises(OutOfAnswers):
            mechanics.combat(ui, state)
        self.assertEqual(ui.calls_named("combat_begin")[0][0], "Guardian Beast")
        self.assertEqual(ui.calls_named("combat_choose")[0], (False,))
        self.assertNotIn("Gaurdian Beast", Path(GAME_DIR / "mechanics.py").read_text())

    def test_running_away(self):
        state = GameState()
        random.seed(1)        # r_run != 1 for this seed
        ui = ScriptedUI(["run"])
        ui.start(state)
        self.assertEqual(fight(ui, state, "wolf"), "fled")
        result, message = ui.calls_named("combat_end")[0]
        self.assertEqual(result, "fled")
        self.assertIn("You got away safely.", message)

    def test_combat_help_kept_for_tooltips(self):
        self.assertEqual(set(COMBAT_HELP), {"attack", "block", "heal", "focus", "run"})
        self.assertNotIn("weapin", " ".join(COMBAT_HELP.values()))


class ActionTests(unittest.TestCase):
    def test_rest_heals_to_the_cap_and_reports(self):
        state = GameState(hp=5)                       # Hungry: cap 17
        ui = ScriptedUI()
        ui.start(state)
        mechanics.rest(ui, state)
        self.assertEqual(state.hp, 17)
        self.assertEqual(ui.calls_named("rest"), [(12,)])
        state.hunger = 4                              # Full: cap 20
        state.hp = 17.5
        mechanics.rest(ui, state)
        self.assertEqual(state.hp, 20)
        self.assertEqual(ui.calls_named("rest")[-1], (2.5,))
        self.assertIn("You rested and gained 2.5 hp!", ui.output)

    def test_hunt_calls_ui_with_window(self):
        state = GameState(inventory=("Wristwatch", "Bow"), hunger=12)
        ui = ScriptedUI(["Hunt", "hit"])
        ui.start(state)
        random.seed(0)
        mechanics.hunt(ui, state)
        (title, options, disabled), = ui.calls_named("menu")
        self.assertEqual(options, ["Hunt", "Fish"])
        self.assertEqual(disabled, {"Fish": "You don't have a spear to fish with"})
        kind, animal, delay, window, sanity_miss = ui.calls_named("hunt")[0]
        self.assertFalse(sanity_miss)                 # Sane: never
        self.assertEqual(kind, "hunt")
        self.assertIn(animal, ("deer", "rabbit", "duck", "boar"))
        self.assertTrue(1 <= delay <= 10)
        self.assertEqual(window, HUNT_WINDOW)
        text = ui.calls_named("hunt_result")[0][0]
        self.assertTrue(text.startswith(f"You hit the {animal}!"))
        self.assertLess(state.hunger, 12)

    def eat_one(self, choice, rolls, hunger=12):
        """Hunt or fish with random.randint giving `rolls` in order (animal, delay, then
        the fish's or turtle's own roll; when fishing, the animal roll is 1-10: 1-6 a fish). Returns (hunger taken off, state, result text)."""
        from unittest import mock
        state = GameState(inventory=("Wristwatch", "Bow"), weapon="Stone Spear",
                          weapon_dmg=4, hunger=hunger)
        ui = ScriptedUI([choice, "hit"])
        ui.start(state)
        with mock.patch.object(mechanics.random, "randint", side_effect=list(rolls) + [2] * 4):   # 2: no hide or bone
            mechanics.hunt(ui, state)
        return hunger - state.hunger, state, ui.calls_named("hunt_result")[0][0]

    def test_hunting_hunger_values(self):
        # animals = ("deer", "rabbit", "duck", "boar"), picked by randint(0, 3)
        for index, animal, food in ((1, "rabbit", 2), (2, "duck", 3), (0, "deer", 4), (3, "boar", 5)):
            eaten, _, text = self.eat_one("Hunt", (index, 5))
            self.assertEqual(eaten, food, animal)
            self.assertTrue(text.startswith(f"You hit the {animal}!\nYou ate the {animal} and eased your hunger."))

    def test_fishing_hunger_values(self):
        for roll in (1, 2, 3):                        # a fish: -1 to -3, random as before
            eaten, _, text = self.eat_one("Fish", (6, 5, roll))
            self.assertEqual(eaten, roll)
            self.assertTrue(text.startswith("You hit the fish!"))
        for shards in (2, 3, 4):                      # a turtle: -3, plus 2-4 shell shards
            eaten, state, text = self.eat_one("Fish", (7, 5, shards))
            self.assertEqual(eaten, 3)
            self.assertEqual(state.materials["turtle_shell"], shards)
            self.assertIn(f"You also found {shards} turtleshell shards.", text)

    def test_eating_never_goes_below_zero(self):
        eaten, state, _ = self.eat_one("Hunt", (3, 5), hunger=2)   # boar -5 from 2
        self.assertEqual((eaten, state.hunger), (2, 0))

    def test_hunt_early_and_late_messages(self):
        state = GameState(weapon="Stone Spear", weapon_dmg=4)
        ui = ScriptedUI(["Fish", "early", "Fish", "late"])
        ui.start(state)
        random.seed(0)
        mechanics.hunt(ui, state)
        mechanics.hunt(ui, state)
        early, late = [args[0] for args in ui.calls_named("hunt_result")]
        self.assertTrue(early.startswith("You threw too early!\nThe "))
        self.assertTrue(late.startswith("You missed!\nThe "))

    def test_collect_and_craft(self):
        state = GameState()
        ui = ScriptedUI(["Collect resources", "Sticks", "Stone",
                         "Collect resources", "Sticks", "Stone",
                         "Craft", "Tools", "Stone Ax",
                         "Craft", "Back", "Collect resources", "Vines", "Vines"])
        ui.start(state)
        mechanics.manage_resources(ui, state)
        mechanics.manage_resources(ui, state)
        self.assertEqual(state.materials, {"sticks": 2, "stone": 2, "vines": 4, "turtle_shell": 0,
                                           "hide": 0, "bone": 0})
        self.assertIn("Stone Ax", state.inventory)
        self.assertIn("You crafted a stone ax!\n-2 sticks\n-2 stone", [a[0] for a in ui.calls_named("notice")])

    def test_craft_disabled_reasons(self):
        state = GameState(weapon="Stone Spear", weapon_dmg=4)
        state.materials.update(sticks=4, stone=0, bone=2, hide=1)   # Bone Spear, Torch: open the kinds
        ui = ScriptedUI(["Craft", "Weapons", "Back", "Tools", "Back", "Back",
                         "Collect resources", "Vines", "Vines",
                         "Collect resources", "Vines", "Vines"])
        ui.start(state)
        mechanics.manage_resources(ui, state)
        disabled = {}
        for a in ui.calls_named("menu"):
            if a[0] == "What do you want to craft?":
                disabled.update(a[2])
        self.assertEqual(disabled["Wooden Spear: 4 sticks"], "You already have a better weapon")
        self.assertEqual(disabled["Stone Ax: 2 sticks, 2 stone"], "You don't have sufficient materials.")

    def test_craft_disabled_without_materials(self):
        state = GameState()
        ui = ScriptedUI(["Collect resources", "Vines", "Vines", "Collect resources", "Vines", "Vines"])
        ui.start(state)
        mechanics.manage_resources(ui, state)
        first = ui.calls_named("menu")[0]
        self.assertEqual(first[2], {"Craft": "You don't have enough materials to craft anything."})

    def test_fmt(self):
        self.assertEqual(fmt(2.0), "2")
        self.assertEqual(fmt(0.5), "0.5")
        self.assertEqual(fmt(20), "20")


class NoDirectIOTests(unittest.TestCase):
    def test_game_package_never_prints_reads_or_sleeps(self):
        banned_calls = {"print", "input"}
        banned_attrs = {("time", "sleep"), ("os", "system")}
        for path in GAME_DIR.glob("*.py"):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    f = node.func
                    if isinstance(f, ast.Name):
                        self.assertNotIn(f.id, banned_calls, f"{path.name}:{node.lineno}")
                    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
                        self.assertNotIn((f.value.id, f.attr), banned_attrs, f"{path.name}:{node.lineno}")
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = [a.name for a in node.names] + [getattr(node, "module", None) or ""]
                    self.assertNotIn("time", names, path.name)
                    self.assertFalse(any(n.startswith("ui") for n in names), path.name)


if __name__ == "__main__":
    unittest.main()
