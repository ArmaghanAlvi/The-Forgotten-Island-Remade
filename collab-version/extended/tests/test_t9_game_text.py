"""T9 tests: title screen, combat numbers, auto timing, day reset, raft memory, endings,
banners and spelling."""
import ast
import builtins
import contextlib
import io
import random
import re
import unittest
from pathlib import Path
from unittest import mock

import main
from game import endings, flow, mechanics, story
from game.mechanics import (COMBAT_HELP, RECIPES, combat_stats, craft_disabled_reason, fight,
                            format_combat_help)
from game.state import AUTO_SPEED, GameState, TimeUp, auto_wait
from game.ui_api import GameUI
from tests.test_game_flow import RoutePlayer
from ui.plain import OutOfAnswers, PlainUI, ScriptedUI

GAME_DIR = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------------------
#                                     Title screen
# ---------------------------------------------------------------------------------------
class TitleTests(unittest.TestCase):
    def test_phrases(self):
        text = " ".join(" ".join(main.title_lines(160)).split())
        self.assertIn("You wake up on an island with no memory of how you got there.", text)
        self.assertNotIn("You are wake up", text)
        self.assertIn("Keep an eye on the status box to see the state of your health.", text)
        self.assertNotIn("Make sure to check your status", text)
        self.assertIn("Hover over any option to see what it does.", text)
        self.assertNotIn('type "help"', text)
        self.assertIn("In Manual mode, press Enter, Space or click to continue. Good Luck!", text)

    def test_phrases_survive_a_narrow_terminal(self):
        text = " ".join(" ".join(main.title_lines(80)).split())
        for phrase in ("You wake up on an island", "Keep an eye on the status box to see the state of your health.",
                       "Hover over any option to see what it does.",
                       "In Manual mode, press Enter, Space or click to continue."):
            self.assertIn(phrase, text)

    def _check_centered(self, cols):
        lines = main.title_lines(cols)
        # art: each block has one left offset, centering the block as a whole
        blocks = main.title_art_blocks(cols)
        n = 1                                     # title_lines starts with a blank line
        for i, block in enumerate(blocks):
            if i:
                self.assertEqual(lines[n], "")
                n += 1
            width = max(len(r.rstrip()) for r in block)
            pad = max(0, (cols - width) // 2)
            for raw, shown in zip(block, lines[n:n + len(block)]):
                if raw.strip():
                    self.assertEqual(shown, " " * pad + raw.rstrip(), (cols, raw))
            n += len(block)
        # text and separator lines: each centered on its own
        for line in lines[n:]:
            if not line.strip():
                continue
            visible = main.display_width(line.strip())
            self.assertLessEqual(visible, cols, line)
            left = len(line) - len(line.lstrip())
            self.assertEqual(left, (cols - visible) // 2, (cols, line))

    def test_centered_at_80_columns(self):
        self._check_centered(80)

    def test_centered_at_160_columns(self):
        self._check_centered(160)
        lines = main.title_lines(160)
        # at 160 the 2022 line breaks are kept
        for line in main.HOW_TO_PLAY_PROSE:
            self.assertIn(line, [l.strip() for l in lines])

    def test_the_and_forgotten_side_by_side_when_wide(self):
        the, forgotten, island = main.art_blocks(main.TITLE_ART)
        combined = [(t.rstrip().ljust(27) + "    " + f.rstrip()).rstrip() for t, f in zip(the, forgotten)]
        width = max(len(r) for r in combined)
        self.assertEqual(width, 27 + 4 + 81)
        for cols in (160, width + 4):
            lines = main.title_lines(cols)
            pad = " " * ((cols - width) // 2)
            self.assertEqual(lines[1:9], [pad + r for r in combined], cols)   # one block, one offset
            self.assertEqual(lines[9], "")
            island_pad = " " * ((cols - 54) // 2)
            self.assertEqual(lines[10:18], [island_pad + r.rstrip() for r in island], cols)
            self.assertEqual(lines[18:20], ["", ""])

    def test_stacked_when_too_narrow(self):
        the, forgotten, island = main.art_blocks(main.TITLE_ART)
        for cols in (80, 115):            # 112 + 2 x 2 margin doesn't fit
            self.assertEqual(main.title_art_blocks(cols), [the, forgotten, island])
            lines = main.title_lines(cols)
            pad = " " * ((cols - 27) // 2)
            self.assertEqual(lines[1:9], [pad + r.rstrip() for r in the], cols)
            self.assertEqual(lines[9], "")
        self.assertEqual(len(main.title_art_blocks(116)), 2)

    def test_art_unchanged(self):
        # the title art prints the same characters as before (only centered)
        for block in main.art_blocks(main.TITLE_ART):
            for row in block:
                self.assertNotIn("\\\\", row)
        self.assertIn(r"\_______/\_______)(_______/|/     \||/    )_)(______/", main.TITLE_ART)

    def test_title_screen_prompts_centered_and_mode_typed(self):
        answers = iter(["banana", "Manual", ""])
        prompts = []

        def fake_input(prompt=""):
            prompts.append(prompt)
            return next(answers)

        out = io.StringIO()
        size = mock.Mock(columns=120)
        with mock.patch.object(main.os, "system"), \
                mock.patch.object(main.shutil, "get_terminal_size", return_value=size), \
                mock.patch.object(builtins, "input", fake_input), contextlib.redirect_stdout(out):
            mode = main.title_screen()
        self.assertEqual(mode, "manual")
        question = prompts[0].split("\n")[0]
        self.assertEqual(question.strip(), main.MODE_PROMPT)
        self.assertEqual(len(question) - len(question.lstrip()), (120 - len(main.MODE_PROMPT)) // 2)
        self.assertIn("Invalid input", out.getvalue())
        self.assertEqual(prompts[-1].strip(), main.START_PROMPT)
        self.assertEqual(len(prompts[-1]) - len(prompts[-1].lstrip()), (120 - len(main.START_PROMPT)) // 2)

    def test_mode_prompt_wording_and_both_words_work(self):
        self.assertEqual(main.MODE_PROMPT, "What mode do you want text display to be: Manual, or Auto")
        for typed, mode in (("Auto", "auto"), ("manual", "manual"), ("  AUTO ", "auto")):
            answers = iter([typed, ""])
            with mock.patch.object(main.os, "system"), \
                    mock.patch.object(builtins, "input", lambda prompt="": next(answers)), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main.title_screen(), mode)

    def test_how_to_play_layout(self):
        for cols in (120, 160):
            lines = [l.strip() for l in main.title_lines(cols)]
            health = lines.index("You can also fish and hunt for food. Keep an eye on the status box "
                                 "to see the state of your health.")
            self.assertEqual(lines[health + 1], "")
            self.assertEqual(lines[health + 2], "Hover over any option to see what it does.")
            self.assertEqual(lines[health + 3], "In Manual mode, press Enter, Space or click to continue.")
            self.assertEqual(lines[health + 4], "Good Luck!")
            self.assertNotIn("your health.", lines)


# ---------------------------------------------------------------------------------------
#                                  Combat numbers
# ---------------------------------------------------------------------------------------
class CombatStatsTests(unittest.TestCase):
    def test_no_gear(self):
        st = combat_stats(GameState())
        self.assertEqual(st, {"attack": 0.5, "block": 2.0, "heal": 2.0, "focus": 2.0, "armor": 0.0,
                              "gear": [{"slot": "Weapon", "name": "None", "effect": "0.5 attack"}],
                              "penalty": None})

    def test_magic_spear(self):
        st = combat_stats(GameState(weapon="Magic Spear", weapon_dmg=8))
        self.assertEqual((st["attack"], st["focus"]), (8.0, 5.0))
        self.assertEqual(st["gear"], [{"slot": "Weapon", "name": "Magic Spear", "effect": "8 attack, +5 focus"}])

    def test_magic_tunic(self):
        st = combat_stats(GameState(armor_name="Magic Tunic", armor=5))
        self.assertEqual((st["heal"], st["armor"]), (5.0, 5.0))
        self.assertEqual(st["gear"][1], {"slot": "Armor", "name": "Magic Tunic", "effect": "5 armor, heal 5"})

    def test_shield(self):
        st = combat_stats(GameState(inventory=("Wristwatch", "Shield")))
        self.assertEqual(st["block"], 5.0)
        self.assertEqual(st["gear"][-1], {"slot": "Shield", "name": "Shield", "effect": "+3 block"})
        self.assertEqual([g["slot"] for g in st["gear"]], ["Weapon", "Shield"])   # no empty Armor slot

    def test_ordinary_gear(self):
        st = combat_stats(GameState(weapon="Stone Spear", weapon_dmg=4, armor_name="Leather Tunic", armor=1))
        self.assertEqual(st["gear"], [{"slot": "Weapon", "name": "Stone Spear", "effect": "4 attack"},
                                      {"slot": "Armor", "name": "Leather Tunic", "effect": "1 armor"}])
        self.assertEqual((st["focus"], st["heal"]), (2.0, 2.0))

    def test_does_not_change_the_state(self):
        state = GameState(weapon_dmg=3)          # no weapon: fight() uses 0.5
        combat_stats(state)
        self.assertEqual(state.weapon_dmg, 3)

    def _fight_numbers(self, state, answers, seed=0, enemy="fox"):
        ui = ScriptedUI(answers)
        ui.start(state)
        random.seed(seed)
        with contextlib.suppress(OutOfAnswers):
            fight(ui, state, enemy)
        return [args for name, args in ui.calls if name == "combat_event"]

    def test_matches_fights_numbers(self):
        cases = [GameState(),
                 GameState(weapon="Magic Spear", weapon_dmg=8),
                 GameState(armor_name="Magic Tunic", armor=5),
                 GameState(inventory=("Wristwatch", "Shield")),
                 GameState(weapon="Magic Spear", weapon_dmg=8, armor_name="Magic Tunic", armor=5,
                           inventory=("Wristwatch", "Shield"))]
        for state in cases:
            with self.subTest(weapon=state.weapon, armor=state.armor_name, items=state.inventory):
                state.hp = 10
                st = combat_stats(state)
                evs = self._fight_numbers(state, ["block", "heal", "focus"])
                self.assertIn(("player", "block_on", st["block"]), evs)
                # hp is at most 10 when healing, so the whole heal amount lands
                heal = next(e for e in evs if e[:2] == ("player", "heal"))
                self.assertEqual(heal[2], st["heal"])
                self.assertIn(("player", "focus_on", st["focus"]), evs)
                # attack: the fox has no armor and never blocks, so the damage is the attack
                state2 = GameState(weapon=state.weapon, weapon_dmg=state.weapon_dmg)
                evs = self._fight_numbers(state2, ["attack"])
                dmg = next(e for e in evs if e[:2] == ("enemy", "damage"))
                self.assertEqual(dmg[2], min(5, combat_stats(state2)["attack"]))

    def test_armor_number_is_what_stops_enemy_damage(self):
        state = GameState(armor_name="Leather Tunic", armor=1, hunger=5, hp=20)   # Satiated: cap 20
        self.assertEqual(combat_stats(state)["armor"], 1)
        ui = ScriptedUI(["block", "heal", "block", "heal"])
        ui.start(state)
        random.seed(0)
        with contextlib.suppress(OutOfAnswers):
            fight(ui, state, "fox")               # the fox hits for 1: armor 1 stops all of it
        evs = [e for n, e in ui.calls if n == "combat_event" and e[0] == "player"]
        self.assertNotIn("damage", [e[1] for e in evs])
        self.assertIn(("player", "blocked", 0, 20), evs)
        self.assertEqual(state.hp, 20)


class CombatHelpTests(unittest.TestCase):
    def test_templates(self):
        self.assertEqual(COMBAT_HELP, {
            "attack": "Attack - deal damage [{attack}]",
            "block": "Block - block damage [{block}]",
            "heal": "Heal - recover health [{heal}]",
            "focus": "Focus - increase damage for one turn [+{focus}]",
            "run": "Run - try to escape the battle",
        })

    def test_format_without_trailing_zero(self):
        self.assertEqual(format_combat_help(combat_stats(GameState())), {
            "attack": "Attack - deal damage [0.5]",
            "block": "Block - block damage [2]",
            "heal": "Heal - recover health [2]",
            "focus": "Focus - increase damage for one turn [+2]",
            "run": "Run - try to escape the battle",
        })
        full = format_combat_help(combat_stats(GameState(
            weapon="Magic Spear", weapon_dmg=8, armor_name="Magic Tunic", armor=5,
            inventory=("Wristwatch", "Shield"))))
        self.assertEqual(full["attack"], "Attack - deal damage [8]")
        self.assertEqual(full["block"], "Block - block damage [5]")
        self.assertEqual(full["heal"], "Heal - recover health [5]")
        self.assertEqual(full["focus"], "Focus - increase damage for one turn [+5]")


class HealAndArmorTests(unittest.TestCase):
    def _heal_line(self, state):
        ui = ScriptedUI(["heal"])
        ui.start(state)
        random.seed(0)
        with contextlib.suppress(OutOfAnswers):
            fight(ui, state, "fox")
        return next(line for line in ui.output if line.startswith("You take a moment"))

    def test_heal_message_shows_hp_actually_healed(self):
        # Satiated (hunger 5): the HP cap is 20
        self.assertEqual(self._heal_line(GameState(hp=19, hunger=5)),
                         "You take a moment to catch your breath. You recovered 1 hp and have 20/20 hp.")
        self.assertEqual(self._heal_line(GameState(hp=17, hunger=5, armor_name="Magic Tunic", armor=5)),
                         "You take a moment to catch your breath. You recovered 3 hp and have 20/20 hp.")
        self.assertEqual(self._heal_line(GameState(hp=20, hunger=5)),
                         "You take a moment to catch your breath. You recovered 0 hp and have 20/20 hp.")
        self.assertEqual(self._heal_line(GameState(hp=10, hunger=5)),
                         "You take a moment to catch your breath. You recovered 2 hp and have 12/20 hp.")
        # T11: healing stops at the current cap (Hungry: 17)
        self.assertEqual(self._heal_line(GameState(hp=16)),
                         "You take a moment to catch your breath. You recovered 1 hp and have 17/17 hp.")

    def test_shell_armor_refused_when_armor_is_better(self):
        shell = next(r for r in RECIPES if r.name == "Shell Armor")
        mats = {"sticks": 0, "stone": 0, "vines": 0, "turtle_shell": 6}
        better = GameState(armor_name="Chain Mail Armor", armor=2, materials=dict(mats))
        self.assertEqual(craft_disabled_reason(better, shell), "You already have better armor")
        for armor in (0, 1):            # same rule as the weapons: equal is allowed
            st = GameState(armor=armor, materials=dict(mats))
            self.assertIsNone(craft_disabled_reason(st, shell))
        # the weapons' rule, for comparison
        wooden = next(r for r in RECIPES if r.name == "Wooden Spear")
        st = GameState(weapon="Stone Spear", weapon_dmg=4, materials={"sticks": 4, "stone": 0, "vines": 0, "turtle_shell": 0})
        self.assertEqual(craft_disabled_reason(st, wooden), "You already have a better weapon")


# ---------------------------------------------------------------------------------------
#                                    Auto timing
# ---------------------------------------------------------------------------------------
class AutoWaitTests(unittest.TestCase):
    def test_short_line_uses_the_longer_term(self):
        self.assertAlmostEqual(auto_wait("So close.", 3), 3 * AUTO_SPEED)              # authored pause
        self.assertAlmostEqual(auto_wait("So close.", 0), 0.9 + 0.045 * 9)            # reading time
        self.assertAlmostEqual(auto_wait("", 0), 0.9)

    def test_long_line_and_cap(self):
        line = "x" * 100
        self.assertAlmostEqual(auto_wait(line, 3), 0.9 + 0.045 * 100)
        self.assertEqual(auto_wait("x" * 400, 3), 8.0)
        self.assertEqual(auto_wait("x", 20), 8.0)

    def test_escape_codes_do_not_count(self):
        text = "You should be dead. You \x1B[3mremember\x1B[0m dying."
        visible = "You should be dead. You remember dying."
        self.assertAlmostEqual(auto_wait(text, 0), 0.9 + 0.045 * len(visible))

    def test_plain_ui_auto_mode_waits_auto_wait(self):
        waits = []

        class Recorder(PlainUI):
            def _sleep(self, seconds):
                waits.append(seconds)

        out = io.StringIO()
        ui = Recorder(stdin=io.StringIO(""), stdout=out)
        ui.start(GameState(text_mode="auto"))
        line = "You hear voices coming from that direction. Human voices."
        ui.story(line, 3)
        self.assertEqual(waits, [auto_wait(line, 3)])
        # one empty line after the story line
        self.assertEqual(out.getvalue(), line + "\n\n")


# ---------------------------------------------------------------------------------------
#                                  Day reset and deaths
# ---------------------------------------------------------------------------------------
def play(ui, seed, state=None):
    random.seed(seed)
    return flow.run(ui, state or GameState())


class DayResetTests(unittest.TestCase):
    def test_base_class_default_calls_death(self):
        calls = []

        class Minimal(GameUI):
            pass
        for name in GameUI.__abstractmethods__:
            setattr(Minimal, name, lambda self, *a, **k: None)
        Minimal.death = lambda self: calls.append("death")
        Minimal.__abstractmethods__ = frozenset()
        Minimal().day_reset("12:00 AM", "6:00 AM", None)
        self.assertEqual(calls, ["death"])

    def test_midnight_calls_day_reset_first_loop_without_date(self):
        state = GameState(minutes=1020)
        ui = ScriptedUI(["Rest", "Rest", "Rest"])
        with self.assertRaises(OutOfAnswers):
            play(ui, 0, state)
        self.assertEqual(ui.calls_named("day_reset"), [("12:00 AM", "6:00 AM", None)])
        self.assertEqual(ui.calls_named("death"), [])
        # the restart passage that follows reveals the date
        self.assertIn("You stare blankly into the sky.", ui.output)       # Extended
        self.assertIn("It reads 3/14/22.", ui.output)

    def test_midnight_after_a_death_shows_the_date(self):
        state = GameState(minutes=1020, death_count=1, day=2)
        ui = ScriptedUI(["Rest", "Rest", "Rest"])
        with self.assertRaises(OutOfAnswers):
            play(ui, 0, state)
        self.assertEqual(ui.calls_named("day_reset"), [("12:00 AM", "6:00 AM", "3/14/22")])

    def test_second_midnight_shows_the_date(self):
        state = GameState(minutes=1020)
        ui = ScriptedUI(["Rest"] * 3 + ["Rest"] * 3)
        with mock.patch.object(story, "start_story", side_effect=self._time_out):
            with self.assertRaises(OutOfAnswers):
                play(ui, 0, state)
        self.assertEqual(ui.calls_named("day_reset")[:2],
                         [("12:00 AM", "6:00 AM", None), ("12:00 AM", "6:00 AM", "3/14/22")])
        self.assertEqual(ui.calls_named("death"), [])

    @staticmethod
    def _time_out(ui, state):
        if len(ui.calls_named("day_reset")) >= 2:
            raise OutOfAnswers("stop")
        raise TimeUp("midnight")

    def test_starvation_and_story_deaths_call_death(self):
        state = GameState(hunger=19)
        ui = ScriptedUI(["Rest", "Rest", "Rest"])
        with self.assertRaises(OutOfAnswers):
            play(ui, 0, state)
        self.assertEqual(len(ui.calls_named("death")), 1)
        self.assertEqual(ui.calls_named("day_reset"), [])

        ui = RoutePlayer("die", limit=400)
        with contextlib.suppress(OutOfAnswers):
            play(ui, 2)
        self.assertGreaterEqual(len(ui.calls_named("death")), 1)
        self.assertEqual(ui.calls_named("day_reset"), [])

    def test_plain_ui_day_reset_lines(self):
        out = io.StringIO()
        ui = PlainUI(stdin=io.StringIO(""), stdout=out)
        with mock.patch.object(PlainUI, "_sleep"):
            ui.day_reset("12:00 AM", "6:00 AM", "3/14/22")
            ui.day_reset("12:00 AM", "6:00 AM", None)
        self.assertEqual(out.getvalue().split("\n"),
                         ["*the world cracks*", "12:00 AM ... 6:00 AM", "3/14/22",
                          "*the world cracks*", "12:00 AM ... 6:00 AM", ""])


# ---------------------------------------------------------------------------------------
#                                    Raft death memory
# ---------------------------------------------------------------------------------------
class NoAxPlayer(RoutePlayer):
    """Branch 1 without ever crafting a Stone Ax: dies at the unfamiliar beach (Event 6a)."""
    WANTED = ("Stone Knife", "Stone Spear", "Wooden Spear", "Stone Dagger")


class RaftMemoryTests(unittest.TestCase):
    def _memory_starts(self, ui):
        first = story.RAFT_MEMORY[0]
        return [i for i, c in enumerate(ui.calls) if c == ("story", (first, 3))]

    def test_failed_escape_sets_the_flag(self):
        # no Stone Ax
        state = GameState(inventory=("Wristwatch", "Stone Knife"))
        ui = ScriptedUI(["Right", "Rest"])
        ui.start(state)
        self.assertEqual(story.branch1(ui, state), "death")
        self.assertTrue(state.raft_death)
        # a Stone Ax but too few vines
        state = GameState(inventory=("Wristwatch", "Stone Knife", "Stone Ax"))
        ui = ScriptedUI(["Right", "Rest"])
        ui.start(state)
        self.assertEqual(story.branch1(ui, state), "death")
        self.assertTrue(state.raft_death)

    def test_other_branch1_deaths_do_not_set_it(self):
        for answers, inventory in ((["Straight"], ("Stone Knife",)), (["Left"], ("Stone Knife",)), ([], ())):
            state = GameState(inventory=("Wristwatch",) + inventory)
            ui = ScriptedUI(answers)
            ui.start(state)
            self.assertEqual(story.branch1(ui, state), "death")
            self.assertFalse(state.raft_death)

    def test_memory_plays_once_after_each_raft_death(self):
        ui = NoAxPlayer("fight")
        play(ui, 1)                       # dies at Event 6a day after day, until Insanity
        event1 = "A pang of hunger hits your stomach, and You feel like you haven't eaten for days."
        story_lines = [(i, c[1][0]) for i, c in enumerate(ui.calls) if c[0] == "story"]
        days = [i for i, line in story_lines if line == event1]
        raft_deaths = 0
        for day, next_day in zip(days, days[1:]):
            lines = [line for i, line in story_lines if day <= i < next_day]
            raft_died = "You go still and everything goes black." in lines
            raft_deaths += raft_died
            memory = [i for i, line in story_lines if next_day - 12 <= i < next_day
                      and line == story.RAFT_MEMORY[0]]
            self.assertEqual(len(memory), 1 if raft_died else 0, lines[-3:])
            if memory:
                s = memory[0]
                self.assertEqual(ui.calls[s:s + 5], [("story", (line, 3)) for line in story.RAFT_MEMORY])
                self.assertEqual(ui.calls[s - 1][0], "dots")                     # the passage's dots
                self.assertNotEqual(ui.calls[s - 2][0], "dots")                  # no doubled dots
                self.assertEqual(ui.calls[s + 5], ("dots", ()))                  # then dots again
                self.assertEqual(s + 6, next_day)                                # then Event 1
        self.assertGreaterEqual(raft_deaths, 2)                                  # every time
        self.assertEqual(ui.output.count(story.RAFT_MEMORY[3]), raft_deaths)

    def test_never_after_other_deaths(self):
        ui = RoutePlayer("die")
        play(ui, 1)
        self.assertEqual(self._memory_starts(ui), [])
        self.assertFalse(any(line in ui.output for line in story.RAFT_MEMORY))

    def test_flag_cleared_after_playing(self):
        state = GameState(raft_death=True, death_count=2, day=3)
        ui = ScriptedUI([])
        with self.assertRaises(OutOfAnswers):
            flow.run(ui, state)
        # (a new game plays the intro, not the restart passage)
        self.assertEqual(self._memory_starts(ui), [])
        ui = ScriptedUI([])
        ui.start(state)
        story.restart_text(ui, state)
        self.assertEqual(len(self._memory_starts(ui)), 1)
        self.assertFalse(state.raft_death)
        ui2 = ScriptedUI([])
        ui2.start(state)
        story.restart_text(ui2, state)
        self.assertEqual(self._memory_starts(ui2), [])


# ---------------------------------------------------------------------------------------
#                                       Endings
# ---------------------------------------------------------------------------------------
class EndingSceneTests(unittest.TestCase):
    def run_ending(self, name, state=None):
        state = state or GameState()
        ui = ScriptedUI(["Quit"])
        ui.start(state)
        ui.calls.clear()                  # only the ending's own calls
        self.assertEqual(endings.run_ending(ui, state, name), "quit")
        return ui

    def idx(self, ui, call):
        return ui.calls.index(call)

    def assert_gap_after(self, ui, art):
        b = self.idx(ui, ("banner", (art,)))
        self.assertEqual(ui.calls[b + 1], ("banner", ("\n" * 8,)))

    def test_escape(self):
        ui = self.run_ending("escape")
        self.assertEqual(ui.calls[0], ("ending_mode", (True,)))
        self.assertEqual(ui.calls[1], ("story", ("You drift in the ocean for a while.", 3)))
        self.assertEqual(ui.calls_named("ending_mode"), [(True,)])
        self.assertEqual(ui.calls_named("set_scene"), [])
        self.assertIn(("banner", (endings.ESCAPE_ART,)), ui.calls)
        self.assert_gap_after(ui, endings.ESCAPE_ART)

    def test_new_beginnings(self):
        ui = self.run_ending("new_beginnings")
        self.assertEqual(ui.calls[0], ("ending_mode", (True,)))
        self.assertEqual(ui.calls[1], ("story", ("You live the rest of your life on the island.", 3)))
        self.assertEqual(ui.calls_named("ending_mode"), [(True,)])
        self.assertEqual(ui.calls_named("set_scene"), [])
        self.assertIn(("banner", (endings.NEW_BEGINNINGS_ART,)), ui.calls)
        self.assert_gap_after(ui, endings.NEW_BEGINNINGS_ART)

    def test_insanity(self):
        ui = self.run_ending("insanity")
        self.assertEqual(ui.calls[0], ("ending_mode", (True,)))
        self.assertEqual(ui.calls_named("ending_mode"), [(True,)])
        self.assertEqual(ui.calls_named("set_scene"), [])
        self.assert_gap_after(ui, endings.INSANITY_ART)
        gap = self.idx(ui, ("banner", ("\n" * 8,)))
        self.assertEqual(ui.calls[gap + 1], ("timed_line", ("You have unlocked 1/3 endings!", 3)))

    def test_gap_before_the_next_text_in_all_endings(self):
        for name in ("escape", "new_beginnings"):
            ui = self.run_ending(name)
            gap = self.idx(ui, ("banner", ("\n" * 8,)))
            self.assertEqual(ui.calls[gap + 1], ("log", ("You have unlocked 1/3 endings!",)))

    def test_hospital_scene_kept_but_unused(self):
        from art.scenes import SCENES
        self.assertIn("hospital", SCENES)
        for path in (GAME_DIR / "game").glob("*.py"):
            self.assertNotIn('"hospital"', path.read_text(), path.name)


# ---------------------------------------------------------------------------------------
#                                       Banners
# ---------------------------------------------------------------------------------------
def blocks(art):
    out, cur = [], []
    for line in art.split("\n"):
        if line.strip():
            cur.append(line.rstrip())
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


class BannerTests(unittest.TestCase):
    """The "epic" figlet font used by the title and New Beginnings draws every letter 9
    columns wide, 8 rows tall. So each word block is 9 x letters wide, and the same letter
    must look the same wherever it appears (rows can't drift or merge)."""

    EPIC = {"title": (main.TITLE_ART, ["THE", "FORGOTTEN", "ISLAND"]),
            "new_beginnings": (endings.NEW_BEGINNINGS_ART, ["NEW", "BEGINNINGS", "ENDING"])}

    def test_epic_banners_letters_line_up(self):
        for name, (art, words) in self.EPIC.items():
            cells = {}
            bs = blocks(art)
            self.assertEqual(len(bs), len(words), name)
            for blk, word in zip(bs, words):
                width = 9 * len(word)
                self.assertEqual(len(blk), 8, (name, word))
                self.assertEqual(max(len(r) for r in blk), width, (name, word))
                for r, row in enumerate(blk):
                    self.assertLessEqual(len(row), width, (name, word, r))
                    row = row.ljust(width)
                    for i, letter in enumerate(word):
                        cells.setdefault((letter, r), set()).add(row[9 * i:9 * i + 9])
            bad = {k: v for k, v in cells.items() if len(v) > 1}
            self.assertEqual(bad, {}, name)

    def test_the_g_and_i_row_is_fixed(self):
        row = blocks(endings.NEW_BEGINNINGS_ART)[1][1]
        self.assertEqual(row, r"(  ___ \ (  ____ \(  ____ \\__   __/( (    /|( (    /|\__   __/( (    /|(  ____ \(  ____ " + "\\")
        self.assertEqual(len(row), 90)

    def test_other_ending_banners_have_even_rows(self):
        # Escape (roman font, 9 rows a word) and Insanity (poison font, 10 rows a word)
        for art, height, max_width in ((endings.ESCAPE_ART, 9, 65), (endings.INSANITY_ART, 10, 70)):
            for blk in blocks(art):
                self.assertEqual(len(blk), height)
                body = [len(r) for r in blk[2:-2]]
                self.assertLessEqual(max(len(r) for r in blk), max_width)
                self.assertLessEqual(max(body) - min(body), 6)

    def test_banners_are_printed_exactly(self):
        out = io.StringIO()
        PlainUI(stdin=io.StringIO(""), stdout=out).banner(endings.NEW_BEGINNINGS_ART)
        self.assertEqual(out.getvalue(), endings.NEW_BEGINNINGS_ART + "\n")


# ---------------------------------------------------------------------------------------
#                                      Spelling
# ---------------------------------------------------------------------------------------
MISSPELLINGS = ("recongnising", "remmeber", "definately", "enterance", "immidiately", "momement",
                "hald a minute", "tradititons", "granchildren", "aggresively", "preperations",
                "straght", "unfamilar", "langauge", "ocassionally", "somehting", "weapin",
                "flys", "out side", "Its the", "Its better", "its no use", "know its real")


class SpellingTests(unittest.TestCase):
    def test_listed_misspellings_are_gone(self):
        texts = {p.name: p.read_text() for p in (GAME_DIR / "game").glob("*.py")}
        title = " ".join(main.title_lines(160))
        for word in MISSPELLINGS:
            for name, text in texts.items():
                self.assertNotIn(word, text, f"{word!r} in game/{name}")
            self.assertNotIn(word, title)

    def test_fixed_words_are_there(self):
        text = " ".join(p.read_text() for p in (GAME_DIR / "game").glob("*.py"))
        for word in ("recognising", "remember anything", "definitely", "village entrance", "immediately",
                     "a moment to", "half a minute", "traditions", "grandchildren", "aggressively",
                     "preparations", "straight into", "unfamiliar beach", "different language",
                     "occasionally", "see something", "flies through", "go outside", "It's the",
                     "It's better", "it's no use", "know it's real"):
            self.assertIn(word, text)


if __name__ == "__main__":
    unittest.main()
