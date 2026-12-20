"""T11: hunger, the clock, sanity, rest, sanity misses, glitch lines and the enemy AI.

Everything runs on ScriptedUI with fixed seeds, so it is repeatable.
"""
import contextlib
import random
import unittest
from collections import Counter
from unittest import mock

from game import endings, flow, mechanics, story
from game.mechanics import (BOSS, ENEMY_ACTIONS, TEMPERAMENTS, boss_temperament, combat_stats,
                            corrupt, enemy_weights, fight, glitch_line, roll_enemy_action,
                            temperament_weights)
from game.state import (DAY_MINUTES, GameState, TimeUp, cap_reason, hp_cap, hunger_word,
                        watch_text)
from ui.plain import OutOfAnswers, ScriptedUI


def started(state=None, answers=()):
    state = state or GameState()
    ui = ScriptedUI(answers)
    ui.start(state)
    return state, ui


def events(ui, who=None):
    return [a for n, a in ui.calls if n == "combat_event" and (who is None or a[0] == who)]


# ---------------------------------------------------------------------------------------
#                                    Hunger
# ---------------------------------------------------------------------------------------
class HungerTests(unittest.TestCase):
    def test_names_and_caps(self):
        table = {0: ("Full", 20, None), 4: ("Full", 20, None), 5: ("Satiated", 20, None),
                 9: ("Satiated", 20, None), 10: ("Hungry", 17, "Hungry"), 14: ("Hungry", 17, "Hungry"),
                 15: ("Starving", 14, "Starving"), 19: ("Starving", 14, "Starving")}
        for hunger, want in table.items():
            self.assertEqual((hunger_word(hunger), hp_cap(hunger), cap_reason(hunger)), want, hunger)

    def test_day_starts_hungry_at_17_of_17(self):
        state = GameState()
        self.assertEqual((state.hunger, state.hp, state.hp_cap()), (12, 17, 17))
        state = GameState(hunger=3, hp=4)
        state.new_day()
        self.assertEqual((state.hunger, state.hp, state.hp_cap()), (12, 17, 17))

    def test_hp_drops_to_the_cap_at_once(self):
        state = GameState(hunger=9, hp=20)
        state.add_hunger(1)                           # Hungry
        self.assertEqual(state.hp, 17)
        state.hunger, state.hunger_minutes = 14, 0
        state.advance_minutes(120)                    # Starving
        self.assertEqual((state.hunger, state.hp), (15, 14))
        state = GameState(hunger=14, hp=12)           # under the new cap: untouched
        state.add_hunger(1)
        self.assertEqual(state.hp, 12)

    def test_eating_gives_back_the_hp_hunger_took(self):
        # Extended: when eating raises the cap, HP goes up by as much as the cap did
        state, ui = started(GameState(hunger=15, hp=14, weapon="Stone Spear", weapon_dmg=4),
                            ["Fish", "hit"])
        random.seed(1)
        mechanics.hunt(ui, state)
        self.assertLess(state.hunger, 15)
        self.assertEqual(state.hp_cap(), 17)
        self.assertEqual(state.hp, 17)                       # Starving -> Hungry: +3
        state.eat(50)
        self.assertEqual((state.hunger, state.hp), (0, 20))  # Hungry -> Full: +3

    def test_eating_heals_only_what_the_cap_gave_back(self):
        state = GameState(hunger=12, hp=10)                  # Hungry, hurt in a fight
        self.assertEqual(state.eat(1), 0)                    # still Hungry: no change
        self.assertEqual(state.hp, 10)
        self.assertEqual(state.eat(4), 3)                    # 7: Satiated, cap 17 -> 20
        self.assertEqual(state.hp, 13)
        state = GameState(hunger=16, hp=5)                   # Starving
        self.assertEqual(state.eat(10), 6)                   # 6: Satiated, cap 14 -> 20
        self.assertEqual(state.hp, 11)

    def test_starving_penalties_in_combat_stats(self):
        fed = combat_stats(GameState(weapon="Magic Spear", weapon_dmg=8,
                                     armor_name="Magic Tunic", armor=5))
        starving = combat_stats(GameState(hunger=15, weapon="Magic Spear", weapon_dmg=8,
                                          armor_name="Magic Tunic", armor=5))
        self.assertIsNone(fed["penalty"])
        self.assertEqual(starving["penalty"], "Starving")
        self.assertEqual((starving["attack"], starving["heal"]), (fed["attack"] - 1, fed["heal"] - 1))
        self.assertEqual((starving["block"], starving["focus"], starving["armor"]),
                         (fed["block"], fed["focus"], fed["armor"]))
        self.assertEqual(starving["gear"], fed["gear"])           # the gear keeps its own numbers
        bare = combat_stats(GameState(hunger=19))
        self.assertEqual((bare["attack"], bare["heal"]), (0.0, 1.0))   # never below 0
        help_text = mechanics.format_combat_help(starving)
        self.assertEqual(help_text["attack"], "Attack - deal damage [7]")
        self.assertEqual(help_text["heal"], "Heal - recover health [4]")

    def test_fight_uses_the_starving_numbers(self):
        state, ui = started(GameState(hunger=15, hp=14, weapon="Stone Spear", weapon_dmg=4),
                            ["attack"])
        random.seed(0)
        with self.assertRaises(OutOfAnswers):
            fight(ui, state, "bear")
        self.assertIn(("enemy", "damage", 3, 13), events(ui))
        self.assertEqual(ui.calls_named("combat_begin")[0][3:5], (14, 14))   # player_max is the cap


# ---------------------------------------------------------------------------------------
#                                  The clock
# ---------------------------------------------------------------------------------------
class ClockTests(unittest.TestCase):
    def test_watch_shows_minutes(self):
        state = GameState()
        state.advance_minutes(83)
        self.assertEqual((state.minutes, state.watch, state.snapshot()["watch"]), (83, "7:23 AM", "7:23 AM"))
        self.assertEqual(watch_text(DAY_MINUTES), "12:00 AM")

    def test_hunger_from_time_carries_leftover_minutes_across_sources(self):
        state, ui = started(GameState(hunger=0, hp=20))
        mechanics.rest(ui, state)                          # 60
        self.assertEqual((state.minutes, state.hunger), (60, 0))
        for _ in range(30):                                # the live clock: 30 x 1 minute
            self.assertIsNone(state.advance_minutes(1))
        self.assertEqual((state.minutes, state.hunger), (90, 0))
        mechanics.run_away_time(state)                     # +1 hunger, +30 minutes
        self.assertEqual((state.minutes, state.hunger), (120, 2))
        mechanics.story_time(state)                        # +60: 60 left over
        self.assertEqual((state.minutes, state.hunger, state.hunger_minutes), (180, 2, 60))
        mechanics.story_time(state)
        self.assertEqual((state.minutes, state.hunger, state.hunger_minutes), (240, 3, 0))

    def test_advance_minutes_reasons(self):
        state = GameState(hunger=0, minutes=1000)
        self.assertIsNone(state.advance_minutes(79))
        self.assertEqual(state.advance_minutes(1), "midnight")
        self.assertEqual(state.minutes, DAY_MINUTES)
        state = GameState(hunger=19, hunger_minutes=100)
        self.assertIsNone(state.advance_minutes(19))
        self.assertEqual(state.advance_minutes(1), "starved")
        state = GameState(hunger=19, minutes=960)          # both at once: starvation wins
        self.assertEqual(state.advance_minutes(120), "starved")
        state = GameState(clock_paused=True)
        self.assertIsNone(state.advance_minutes(5000))
        self.assertEqual(state.minutes, 0)

    def test_story_jumps_are_one_hour_after_the_last_line(self):
        seen = []

        class Recorder(ScriptedUI):
            def choose(inner, prompt, options, disabled=None):
                seen.append((prompt, inner.state.minutes))
                return super().choose(prompt, options, disabled)

        state = GameState(hunger=0)
        ui = Recorder(["Village"])
        ui.start(state)
        with self.assertRaises(OutOfAnswers):            # the mysterious-forest fight
            story.branch2(ui, state)
        # Event 4b's jump comes after its last line, before the choice; the gift adds one more
        self.assertEqual(seen, [("Where do you want to go? To the forest, or the village?", 60)])
        self.assertEqual(state.minutes, 120)

    def test_starving_doubles_story_jumps(self):
        state = GameState(hunger=15)
        ui = ScriptedUI(["Village"])
        ui.start(state)
        with self.assertRaises(OutOfAnswers):
            story.branch2(ui, state)
        self.assertEqual(state.minutes, 240)

    def test_knockout_is_three_hours_never_doubled(self):
        for hunger in (0, 15):
            state = GameState(hunger=hunger, inventory=("Wristwatch",))   # no knife: burned
            ui = ScriptedUI()
            ui.start(state)
            self.assertEqual(story.branch1(ui, state), "death")
            self.assertEqual(state.minutes, 180, hunger)

    def test_running_costs(self):
        for hunger, minutes in ((0, 30), (15, 60)):
            state, ui = started(GameState(hunger=hunger), ["run"])
            random.seed(1)                                 # r_run != 1
            self.assertEqual(fight(ui, state, "wolf"), "fled")
            self.assertEqual((state.minutes, state.hunger), (minutes, hunger + 1))

    def test_running_can_starve(self):
        state, ui = started(GameState(hunger=19), ["run"])
        random.seed(1)
        with self.assertRaises(TimeUp) as ctx:
            fight(ui, state, "wolf")
        self.assertEqual(ctx.exception.reason, "starved")
        self.assertEqual(ui.calls_named("combat_end")[0][0], "fled")

    def test_rest_costs_one_hour_never_doubled(self):
        for hunger in (0, 15):
            state, ui = started(GameState(hunger=hunger, hp=5, sanity=10))
            mechanics.rest(ui, state)
            self.assertEqual(state.minutes, 60)
            self.assertEqual(state.hp, state.hp_cap())
            self.assertEqual(state.sanity, 11)
            self.assertEqual(ui.calls_named("rest"), [(state.hp_cap() - 5,)])
            self.assertIn(f"You rested and gained {state.hp_cap() - 5} hp!", ui.output)

    def test_rest_sanity_stops_at_20(self):
        state, ui = started(GameState(sanity=20))
        mechanics.rest(ui, state)
        self.assertEqual(state.sanity, 20)

    def test_rest_past_midnight_raises(self):
        state, ui = started(GameState(hunger=0, minutes=1020))
        with self.assertRaises(TimeUp) as ctx:
            mechanics.rest(ui, state)
        self.assertEqual(ctx.exception.reason, "midnight")


# ---------------------------------------------------------------------------------------
#                       TimeUp from anywhere, and the flow
# ---------------------------------------------------------------------------------------
class TimeUpUI(ScriptedUI):
    """Acts like TerminalUI's live clock: on the first call of `where`, `minutes` pass and
    TimeUp is raised out of that call."""

    def __init__(self, answers, where, minutes):
        super().__init__(answers)
        self.where, self.minutes, self.fired = where, minutes, False

    def _tick(self, name):
        if name == self.where and not self.fired:
            self.fired = True
            reason = self.state.advance_minutes(self.minutes)
            if reason:
                raise TimeUp(reason)

    def menu(self, *a, **k):
        self._tick("menu")
        return super().menu(*a, **k)

    def combat_choose(self, *a, **k):
        self._tick("combat")
        return super().combat_choose(*a, **k)


class TimeUpFlowTests(unittest.TestCase):
    def test_midnight_mid_menu_resets_the_day(self):
        state = GameState(hunger=0)
        ui = TimeUpUI([], "menu", DAY_MINUTES)
        random.seed(0)
        with self.assertRaises(OutOfAnswers):
            flow.run(ui, state)
        self.assertEqual(ui.calls_named("day_reset"), [("12:00 AM", "6:00 AM", None)])
        self.assertEqual(ui.calls_named("death"), [])
        self.assertEqual((state.restarts, state.death_count, state.sanity), (1, 0, 17))
        self.assertEqual((state.minutes, state.hunger), (0, 12))      # a new day

    def test_starvation_mid_menu_is_a_death(self):
        state = GameState(hunger=19)
        ui = TimeUpUI([], "menu", 120)
        random.seed(0)
        with self.assertRaises(OutOfAnswers):
            flow.run(ui, state)
        self.assertEqual(len(ui.calls_named("death")), 1)
        self.assertEqual(ui.calls_named("day_reset"), [])
        self.assertEqual((state.death_count, state.restarts, state.sanity), (1, 0, 16))

    def test_midnight_mid_fight(self):
        state = GameState(hunger=0)
        days = []

        def start_story(ui, st):
            days.append(st.day)
            if len(days) > 1:
                raise OutOfAnswers("stop")
            fight(ui, st, "wolf")
            raise AssertionError("the fight should have been cut short")

        ui = TimeUpUI(["attack"], "combat", DAY_MINUTES)
        random.seed(0)
        with mock.patch.object(story, "start_story", side_effect=start_story):
            with self.assertRaises(OutOfAnswers):
                flow.run(ui, state)
        self.assertEqual(ui.calls_named("combat_end"), [])             # interrupted
        self.assertEqual(len(ui.calls_named("day_reset")), 1)
        self.assertEqual(days, [1, 2])

    def test_no_time_passes_during_an_ending(self):
        state = GameState(minutes=1070, hunger=0)
        ui = TimeUpUI(["Quit"], "never", 0)
        seen = []
        real = ui.choose

        def choose(prompt, options, disabled=None):
            seen.append((state.clock_paused, state.advance_minutes(500)))
            return real(prompt, options, disabled)

        ui.choose = choose
        with mock.patch.object(story, "start_story", return_value="escape"):
            flow.run(ui, state)
        self.assertEqual(seen, [(True, None)])
        self.assertFalse(state.clock_paused)
        self.assertEqual(state.minutes, 1070)


# ---------------------------------------------------------------------------------------
#                                   Sanity
# ---------------------------------------------------------------------------------------
class SanityTests(unittest.TestCase):
    def run_days(self, state, outcomes, answers=()):
        """Play days whose story just returns (or raises) the given outcomes."""
        todo = list(outcomes)

        def start_story(ui, st):
            if not todo:
                raise OutOfAnswers("stop")
            outcome = todo.pop(0)
            if outcome in ("midnight", "starved"):
                raise TimeUp(outcome)
            if outcome == "death":
                st.death_count += 1
            return outcome

        ui = ScriptedUI(answers)
        random.seed(0)
        with mock.patch.object(story, "start_story", side_effect=start_story):
            with self.assertRaises(OutOfAnswers):
                flow.run(ui, state)
        return ui

    def test_costs(self):
        state = GameState()
        seen = []
        real = GameState.new_day

        def new_day(st):
            seen.append(st.sanity)
            real(st)

        with mock.patch.object(GameState, "new_day", new_day):
            self.run_days(state, ["death", "starved", "midnight"])
        self.assertEqual(seen, [16, 12, 9])
        self.assertEqual((state.death_count, state.restarts), (2, 1))

    def test_insanity_ending_at_zero_then_continue(self):
        for outcome, cost in (("death", 4), ("starved", 4), ("midnight", 3)):
            with self.subTest(outcome=outcome):
                state = GameState(sanity=cost)
                ui = self.run_days(state, [outcome], answers=["Continue"])
                self.assertEqual(state.endings, {"insanity"})
                self.assertIn("You don't know", [a[0] for a in ui.calls_named("timed_line")])
                # Continue: back to 20, then the cost of that restart
                self.assertEqual(state.sanity, 20 - cost)

    def test_continue_after_other_endings_costs_a_death(self):
        state = GameState(sanity=7)
        self.run_days(state, ["escape"], answers=["Continue"])
        self.assertEqual(state.endings, {"escape"})
        self.assertEqual(state.sanity, 16)

    def test_levels(self):
        self.assertEqual([GameState(sanity=s).sanity_level() for s in (20, 15, 10, 5, 0)],
                         ["Sane", "Fraying", "Unstable", "Fractured", "Gone"])


class MissTests(unittest.TestCase):
    RATES = {20: 0.0, 15: 1 / 8, 10: 1 / 4, 5: 1 / 2}

    def test_miss_rates_by_level(self):
        random.seed(11)
        for sanity, rate in self.RATES.items():
            state = GameState(sanity=sanity)
            n = 8000
            misses = sum(mechanics.roll_miss(state) for _ in range(n))
            self.assertAlmostEqual(misses / n, rate, delta=0.02, msg=sanity)

    def test_combat_misses(self):
        for sanity, rate in self.RATES.items():
            random.seed(sanity)
            attacks = misses = 0
            for _ in range(300):
                state = GameState(sanity=sanity, hunger=0, hp=20, weapon="Stone Dagger", weapon_dmg=1)
                ui = ScriptedUI(["attack"] * 3)
                ui.start(state)
                try:
                    fight(ui, state, "bear")
                except OutOfAnswers:
                    pass
                evs = events(ui, "enemy")
                misses += sum(1 for e in evs if e[1] == "miss")
                attacks += sum(1 for e in evs if e[1] in ("miss", "damage", "blocked"))
                if sanity == 20:
                    self.assertNotIn("You...missed?", ui.output)
            self.assertAlmostEqual(misses / attacks, rate, delta=0.04, msg=sanity)

    def test_a_miss_does_no_damage(self):
        state, ui = started(GameState(sanity=1, hunger=0, hp=20, weapon="Magic Spear", weapon_dmg=8),
                            ["focus", "attack"])
        with mock.patch.object(mechanics, "roll_miss", return_value=True):
            random.seed(0)
            with self.assertRaises(OutOfAnswers):
                fight(ui, state, "bear")
        evs = events(ui, "enemy")
        self.assertIn(("enemy", "miss"), evs)
        self.assertNotIn("damage", [e[1] for e in evs])
        self.assertIn("You...missed?", ui.output)
        self.assertIn(("player", "focus_off"), events(ui))          # the focus is spent

    def test_hunting_misses(self):
        for sanity, rate in self.RATES.items():
            random.seed(sanity)
            n = 600
            missed = 0
            for _ in range(n):
                state, ui = started(GameState(sanity=sanity, hunger=12, weapon="Stone Spear",
                                              weapon_dmg=4), ["Fish", "hit"])
                mechanics.hunt(ui, state)
                if ui.calls_named("hunt_result")[0] == ("You...missed?",):
                    missed += 1
                    self.assertEqual(state.hunger, 12)        # no food
                    self.assertTrue(ui.calls_named("hunt")[0][4])
            self.assertAlmostEqual(missed / n, rate, delta=0.05, msg=sanity)

    def test_sanity_miss_only_turns_a_hit(self):
        state, ui = started(GameState(sanity=1, weapon="Stone Spear", weapon_dmg=4),
                            ["Fish", "early"])
        with mock.patch.object(mechanics, "roll_miss", return_value=True):
            mechanics.hunt(ui, state)
        self.assertTrue(ui.calls_named("hunt_result")[0][0].startswith("You threw too early!"))


# ---------------------------------------------------------------------------------------
#                                 Glitch lines
# ---------------------------------------------------------------------------------------
class GlitchTests(unittest.TestCase):
    LINE = "You walk deeper and deeper into the forest, and have a feeling that you're lost."

    def gaps_and_shares(self, sanity, lines=4000):
        random.seed(sanity)
        state = GameState(sanity=sanity)
        gaps, shares, since = [], [], 0
        for _ in range(lines):
            out = glitch_line(state, self.LINE)
            since += 1
            if out != self.LINE:
                gaps.append(since)
                since = 0
                visible = [i for i, ch in enumerate(self.LINE) if not ch.isspace()]
                changed = sum(1 for i in visible if out[i] != self.LINE[i])
                shares.append(changed / len(visible))
                self.assertEqual(len(out), len(self.LINE))
                self.assertEqual([i for i, c in enumerate(out) if c == " "],
                                 [i for i, c in enumerate(self.LINE) if c == " "])
                self.assertTrue(all(out[i] in mechanics.GLITCH_CHARS for i in visible if out[i] != self.LINE[i]))
        return gaps, shares

    def test_unstable(self):
        gaps, shares = self.gaps_and_shares(8)
        self.assertGreater(len(gaps), 100)
        self.assertEqual((min(gaps), max(gaps)), (20, 30))
        self.assertGreaterEqual(min(shares), 0.29)
        self.assertLessEqual(max(shares), 0.51)

    def test_fractured(self):
        gaps, shares = self.gaps_and_shares(3)
        self.assertEqual((min(gaps), max(gaps)), (10, 20))
        self.assertGreaterEqual(min(shares), 0.39)
        self.assertLessEqual(max(shares), 0.71)

    def test_none_when_sane_or_fraying(self):
        for sanity in (20, 12):
            gaps, _ = self.gaps_and_shares(sanity, 500)
            self.assertEqual(gaps, [])

    def test_escape_codes_survive(self):
        random.seed(0)
        text = "You should be dead. You \x1B[3mremember\x1B[0m dying."
        out = corrupt(text, 0.7)
        self.assertIn("\x1B[3m", out)
        self.assertIn("\x1B[0m", out)
        self.assertNotEqual(out, text)
        self.assertTrue(all(ord(c) < 127 for c in out))

    def test_only_story_lines_are_touched(self):
        state = GameState(sanity=3, hunger=0, hp=20)
        ui = ScriptedUI(["Manage resources", "Collect resources", "Sticks", "Stone",
                         "Collect resources", "Sticks", "Stone"] * 3
                        + ["Forest", "attack", "attack", "attack", "attack", "attack", "attack"])
        ui.start(state)
        random.seed(5)
        with mock.patch.object(mechanics, "corrupt", return_value="<GLITCH>"), \
                mock.patch.dict(mechanics.GLITCH_GAPS, {"Fractured": (2, 3)}):
            with self.assertRaises(OutOfAnswers):
                story.intro(ui, state)
                story.start_story(ui, state)
            glitched = [(n, a) for n, a in ui.calls if "<GLITCH>" in repr(a)]
            self.assertGreaterEqual(len(glitched), 2)
            self.assertEqual({n for n, _ in glitched}, {"story"})
            # endings never glitch, nor do their story() lines
            ui2 = ScriptedUI(["Quit"])
            ui2.start(state)
            endings.run_ending(ui2, state, "escape")
            self.assertNotIn("<GLITCH>", repr(ui2.calls))


# ---------------------------------------------------------------------------------------
#                                Enemy AI
# ---------------------------------------------------------------------------------------
class TemperamentTests(unittest.TestCase):
    def assertWeights(self, got, want):
        self.assertEqual(set(got), set(want))
        for k in want:
            self.assertAlmostEqual(got[k], want[k], msg=k)
        self.assertAlmostEqual(sum(got.values()), 1.0)

    def test_base_weights(self):
        self.assertWeights(temperament_weights("Aggressive"), {"attack": .4, "block": .2, "heal": .2, "focus": .2})
        self.assertWeights(temperament_weights("Defensive"), {"attack": .2, "block": .4, "heal": .2, "focus": .2})
        self.assertWeights(temperament_weights("Serene"), {"attack": .2, "block": .2, "heal": .4, "focus": .2})
        self.assertWeights(temperament_weights("Strong Willed"), {"attack": .2, "block": .2, "heal": .2, "focus": .4})
        self.assertWeights(temperament_weights("Erratic"), {a: .25 for a in ENEMY_ACTIONS})

    def test_dropped_options(self):
        for t in TEMPERAMENTS:
            self.assertWeights(enemy_weights("fox", t, 2, 5), {"attack": 1.0})
        # wolf: attack and focus only
        self.assertWeights(enemy_weights("wolf", "Aggressive", 3, 7), {"attack": .6, "focus": .4})
        self.assertWeights(enemy_weights("wolf", "Defensive", 3, 7), {"attack": .5, "focus": .5})
        # bear and cougar can't block; at full HP they can't heal
        for name, hp in (("bear", 16), ("cougar", 12)):
            self.assertWeights(enemy_weights(name, "Serene", hp, hp), {"attack": .5, "focus": .5})
            self.assertWeights(enemy_weights(name, "Strong Willed", hp, hp), {"attack": .4, "focus": .6})
            self.assertWeights(enemy_weights(name, "Serene", 5, hp),
                               {"attack": .2 + .2 / 3, "heal": .4 + .2 / 3, "focus": .2 + .2 / 3})
            self.assertWeights(enemy_weights(name, "Erratic", 5, hp), {"attack": 1 / 3, "heal": 1 / 3, "focus": 1 / 3})
        # full HP for an enemy that can do everything else
        self.assertWeights(enemy_weights("goblin", "Serene", 10, 10), {"attack": .2 + .4 / 3, "block": .2 + .4 / 3,
                                                                       "focus": .2 + .4 / 3})
        self.assertWeights(enemy_weights("goblin", "Defensive", 10, 10), {"attack": .2 + .2 / 3, "block": .4 + .2 / 3,
                                                                          "focus": .2 + .2 / 3})

    def test_favored_action_keeps_the_highest_weight(self):
        for name in mechanics.ENEMIES:
            if not name:
                continue
            e = mechanics.ENEMIES[name]
            for t, favored in mechanics.TEMPERAMENT_FAVORS.items():
                for hp in (e.hp, e.hp / 2):
                    w = enemy_weights(name, t, hp, e.hp)
                    if favored in w:
                        self.assertEqual(max(w.values()), w[favored], (name, t, hp))
                        self.assertEqual(sorted(w.values())[-2:].count(w[favored]), 1, (name, t, hp))

    def test_roll_follows_the_weights(self):
        random.seed(3)
        weights = {"attack": .5, "block": .3, "focus": .2}
        counts = Counter(roll_enemy_action(weights) for _ in range(20000))
        for action, w in weights.items():
            self.assertAlmostEqual(counts[action] / 20000, w, delta=0.015)
        self.assertNotIn("heal", counts)

    def test_temperament_rolled_per_fight(self):
        random.seed(2)
        seen = Counter()
        for _ in range(2000):
            state, ui = started(GameState(weapon="Magic Spear", weapon_dmg=8), ["attack"])
            fight(ui, state, "fox")
            info = ui.calls_named("combat_begin")[0][5]
            seen[info["temperament"]] += 1
            self.assertEqual(set(info), {"temperament", "attack", "armor", "heal", "block", "boss"})
            self.assertEqual((info["block"], info["boss"]), (2.0, False))
        self.assertEqual(set(seen), set(TEMPERAMENTS))
        for t in TEMPERAMENTS:
            self.assertAlmostEqual(seen[t] / 2000, 0.2, delta=0.03)

    def test_enemy_changes(self):
        self.assertEqual((mechanics.ENEMIES["cougar"].heal, mechanics.ENEMIES["wolf"].atk,
                          mechanics.ENEMIES["wolf"].focus), (1, 2, 1))
        self.assertTrue(mechanics.enemy_can("cougar", "heal", 5, 12))


class BossTests(unittest.TestCase):
    def test_phases_at_the_boundaries(self):
        # T11c: 70-100% Strong Willed, 40-69% Defensive, 20-39% Serene, below 20% Aggressive
        want = {100: "Strong Willed", 70: "Strong Willed", 69.5: "Defensive", 69: "Defensive",
                40: "Defensive", 39.5: "Serene", 39: "Serene", 20: "Serene", 19.5: "Aggressive",
                19: "Aggressive", 1: "Aggressive", 0.5: "Aggressive"}
        for hp, t in want.items():
            self.assertEqual(boss_temperament(hp, 100), t, hp)
        # the share of max HP, not the raw HP
        self.assertEqual(boss_temperament(14, 20), "Strong Willed")
        self.assertEqual(boss_temperament(13.9, 20), "Defensive")

    def boss_fight(self, state, answers, rolls):
        ui = ScriptedUI(answers)
        ui.start(state)
        rolls = list(rolls)
        def roll(weights):
            return rolls.pop(0) if rolls else "block"

        with mock.patch.object(mechanics, "roll_enemy_action", side_effect=roll):
            random.seed(0)
            with self.assertRaises(OutOfAnswers):
                fight(ui, state, BOSS)
        return ui

    def test_no_rolled_temperament_and_phase_events(self):
        state = GameState(hunger=0, hp=20, weapon="Test Blade", weapon_dmg=32)
        ui = self.boss_fight(state, ["attack", "attack", "attack"], ["focus", "focus"])
        self.assertEqual(ui.calls_named("combat_begin")[0][5],
                         {"temperament": "Strong Willed", "attack": 8.0, "armor": 1.0, "heal": 5.0,
                          "block": 2.0, "boss": True})
        # 100 - (32 - 3 block - 1 armor) = 72: still Strong Willed; 72 - 31 = 41: Defensive;
        # 41 - 31 = 10: Aggressive (a phase can be skipped)
        self.assertEqual([e for e in events(ui, "enemy") if e[1] in ("damage", "temperament")],
                         [("enemy", "damage", 28, 72), ("enemy", "damage", 31, 41),
                          ("enemy", "temperament", "Defensive"),
                          ("enemy", "damage", 31, 10), ("enemy", "temperament", "Aggressive")])

    def test_focus_cap_is_three_stacks(self):
        state = GameState(hunger=0, hp=20, weapon="Magic Spear", weapon_dmg=8)
        ui = self.boss_fight(state, ["block"] * 5, ["focus"] * 4)
        focus = [e[2] for e in events(ui, "enemy") if e[1] == "focus_on"]
        self.assertEqual(focus, [5, 10, 15, 15])                  # the total stacked focus
        self.assertEqual(mechanics.focus_cap(BOSS), 15)
        self.assertNotIn("focus", enemy_weights(BOSS, "Strong Willed", 100, 100, 15))
        self.assertIn("focus", enemy_weights(BOSS, "Strong Willed", 100, 100, 10))

    def test_streaks_plus_one_uncapped_and_reset_on_a_break(self):
        state = GameState(hunger=0, hp=1000, weapon="Magic Spear", weapon_dmg=8)
        ui = self.boss_fight(state, ["focus"] * 9,
                             ["attack"] * 4 + ["block"] * 3 + ["attack"] + ["focus"])
        evs = events(ui, "enemy")
        self.assertEqual([e[2] for e in events(ui, "player") if e[1] == "damage"], [8, 9, 10, 11, 8])
        self.assertEqual([e[2] for e in evs if e[1] == "block_on"][1:], [2, 3, 4])   # [0]: its starting block
        self.assertEqual([(e[2], e[3]) for e in evs if e[1] == "streak"],
                         [(9, "attack"), (10, "attack"), (11, "attack"), (12, "attack"),
                          (8, "attack"), (3, "block"), (4, "block"), (5, "block"),
                          (9, "attack"), (2, "block"), (8, "attack")])
        self.assertEqual([mechanics.enemy_action_value(BOSS, "Serene", "heal", r) for r in (1, 2, 3, 10)],
                         [5, 6, 7, 14])

    def test_raw_hit_never_above_24(self):
        self.assertEqual([mechanics.enemy_action_value(BOSS, "Aggressive", "attack", r) for r in (1, 16, 17, 30)],
                         [8, 23, 24, 24])
        self.assertEqual(mechanics.enemy_hit(BOSS, 20, 15), 24)
        self.assertEqual(mechanics.enemy_hit(BOSS, 8, 15), 23)
        self.assertEqual(mechanics.enemy_hit("beast", 20, 15), 35)   # only the boss
        state = GameState(hunger=0, hp=1000, weapon="Magic Spear", weapon_dmg=8)
        ui = self.boss_fight(state, ["focus"] * 25, ["attack"] * 25)
        hits = [e[2] for e in events(ui, "player") if e[1] == "damage"]
        self.assertEqual(hits[:3], [8, 9, 10])
        self.assertEqual(max(hits), 24)
        self.assertEqual(hits[-1], 24)

    def test_one_hit_guarantee(self):
        # Full HP (Full hunger), Magic Tunic (5 armor), blocking without a Shield (2): the
        # boss's hardest hit, 24 raw, leaves 3 HP, whether from focus or a long attack streak.
        class FullHP(ScriptedUI):
            def combat_choose(inner, can_run):
                inner.state.hp = 20
                return super().combat_choose(can_run)

        for rolls in (["focus"] * 3 + ["attack"], ["attack"] * 22, ["focus"] * 3 + ["attack"] * 20):
            with self.subTest(rolls=len(rolls)):
                state = GameState(hunger=4, hp=20, weapon="Magic Spear", weapon_dmg=8,
                                  armor_name="Magic Tunic", armor=5)
                ui = FullHP(["block"] * (len(rolls) + 1))
                ui.start(state)
                rest = list(rolls)
                with mock.patch.object(mechanics, "roll_enemy_action",
                                       side_effect=lambda w: rest.pop(0) if rest else "block"):
                    random.seed(0)
                    with self.assertRaises(OutOfAnswers):
                        fight(ui, state, BOSS)
                left = [e[3] for e in events(ui, "player") if e[1] == "damage"]
                self.assertTrue(left)
                self.assertGreaterEqual(min(left), 3)
                self.assertEqual(ui.calls_named("combat_end"), [])
        self.assertEqual(min(left), 3)


class StreakTests(unittest.TestCase):
    """T11b: runs of the same enemy action, the buffs they give, and focus stacking."""

    def values(self, name, temperament, action, runs=9):
        return [mechanics.enemy_action_value(name, temperament, action, r) for r in range(1, runs + 1)]

    def test_buff_values_and_reset_after_three(self):
        self.assertEqual(self.values("wolf", "Aggressive", "attack"), [2, 3, 4, 5, 2, 3, 4, 5, 2])
        self.assertEqual(self.values("goblin", "Defensive", "block"), [2, 3, 4, 5, 2, 3, 4, 5, 2])
        self.assertEqual(self.values("cougar", "Serene", "heal"), [1, 1.5, 2, 2.5, 1, 1.5, 2, 2.5, 1])
        self.assertEqual(self.values("zombie", "Serene", "heal", 4), [3, 4.5, 6, 7.5])
        # only the temperament's own action, and never for Strong Willed or Erratic
        for t in ("Defensive", "Serene", "Strong Willed", "Erratic"):
            self.assertEqual(self.values("bear", t, "attack", 5), [4] * 5, t)
        for t in ("Aggressive", "Serene", "Strong Willed", "Erratic"):
            self.assertEqual(self.values("goblin", t, "block", 5), [2] * 5, t)
        for t in ("Aggressive", "Defensive", "Strong Willed", "Erratic"):
            self.assertEqual(self.values("zombie", t, "heal", 5), [3] * 5, t)

    def run_fight(self, name, temperament, rolls, answers, state=None):
        state = state or GameState(hunger=0, hp=1000, weapon="Stone Dagger", weapon_dmg=1)
        ui = ScriptedUI(answers)
        ui.start(state)
        rest = list(rolls)
        with mock.patch.object(mechanics.random, "choice", return_value=temperament), \
                mock.patch.object(mechanics, "roll_enemy_action", side_effect=lambda w: rest.pop(0)):
            random.seed(0)
            with contextlib.suppress(OutOfAnswers, IndexError):     # or the fight is won
                fight(ui, state, name)
        return ui, state

    def streaks(self, ui):
        return [(e[2], e[3]) for e in events(ui, "enemy") if e[1] == "streak"]

    def test_aggressive_attack_run(self):
        ui, _ = self.run_fight("bear", "Aggressive", ["attack"] * 5, ["block"] * 5)
        self.assertEqual(ui.calls_named("combat_begin")[0][5]["temperament"], "Aggressive")
        # the player blocks 2: the bear hits 4, 6, 8, 10, then 4 again
        self.assertEqual([e[2] for e in events(ui, "player") if e[1] == "damage"], [2, 4, 6, 8, 2])
        self.assertEqual(self.streaks(ui), [(6, "attack"), (8, "attack"), (10, "attack"),
                                            (4, "attack"), (6, "attack")])
        self.assertIn("The bear attacked you. You blocked 2 damage and have 994/20 hp remaining.", ui.output)

    def test_a_different_action_breaks_the_run(self):
        ui, _ = self.run_fight("bear", "Aggressive", ["attack", "attack", "focus", "attack", "attack"],
                               ["block"] * 5)
        # focus breaks the run (the attack value goes back to 4), then adds +1 to the next hit
        self.assertEqual([e[2] for e in events(ui, "player") if e[1] == "damage"], [2, 4, 3, 4])
        self.assertEqual(self.streaks(ui), [(6, "attack"), (8, "attack"), (4, "attack"),
                                            (6, "attack"), (8, "attack")])

    def test_defensive_block_run(self):
        ui, _ = self.run_fight("goblin", "Defensive", ["block"] * 5 + ["attack"],
                               ["focus"] * 5 + ["attack", "attack"],
                               GameState(hunger=0, hp=1000, weapon="Test Blade", weapon_dmg=9))
        evs = events(ui, "enemy")
        self.assertEqual([e[2] for e in evs if e[1] == "block_on"], [1, 2, 3, 4, 5, 2])  # [0]: its start
        self.assertEqual(self.streaks(ui), [(3, "block"), (4, "block"), (5, "block"), (2, "block"),
                                            (3, "block"), (2, "block")])
        # the player's focused hit (9 + 2) after the 5th block (2) and the armor (1) is stopped by 3
        self.assertIn("You attacked the goblin. The goblin blocked 3 damage, and has 2/10 hp remaining.",
                      ui.output)

    def test_serene_heal_run_stops_at_max_hp(self):
        state = GameState(hunger=0, hp=1000, weapon="Test Blade", weapon_dmg=10)
        ui, _ = self.run_fight("zombie", "Serene", ["heal"] * 3 + ["attack"],
                               ["attack"] + ["block"] * 4, state)
        heals = [e[2:] for e in events(ui, "enemy") if e[1] == "heal"]
        # 12 - (10 - 1 block) = 3; +3, +4.5, then +7.5 would pass 12: only 1.5
        self.assertEqual(heals, [(3, 6), (4.5, 10.5), (1.5, 12)])
        self.assertIn("The zombie recovered 4.5 hp and has 10.5/12 hp.", ui.output)
        self.assertEqual(self.streaks(ui), [(4.5, "heal"), (6, "heal"), (7.5, "heal"), (3, "heal")])

    def test_no_focus_stacking_for_aggressive_defensive_serene(self):
        for t in ("Aggressive", "Defensive", "Serene"):
            ui, _ = self.run_fight("beast", t, ["focus"] * 3, ["block"] * 3)
            self.assertEqual([e[2] for e in events(ui, "enemy") if e[1] == "focus_on"], [2, 2, 2], t)
            self.assertEqual(mechanics.focus_after("beast", t, 2), 2)

    def test_strong_willed_and_erratic_stack_focus_without_buffs(self):
        for t in ("Strong Willed", "Erratic"):
            ui, _ = self.run_fight("beast", t, ["focus"] * 5 + ["attack"] * 3, ["block"] * 8)
            self.assertEqual([e[2] for e in events(ui, "enemy") if e[1] == "focus_on"], [2, 4, 6, 8, 10], t)
            # 6 + 10 focus, then 6, 6 (block 2): no streak buffs
            self.assertEqual([e[2] for e in events(ui, "player") if e[1] == "damage"], [14, 4, 4], t)
            self.assertEqual(self.streaks(ui), [], t)



# ---------------------------------------------------------------------------------------
#                       T11c: boss phases, buffs and gear checks
# ---------------------------------------------------------------------------------------
def scripted_fight(name, answers, rolls, state, temperament="Erratic", weights_seen=None):
    """A real fight with the enemy's rolls (and a normal enemy's temperament) fixed. Ends when
    the answers or the rolls run out, or the fight is over."""
    ui = ScriptedUI(answers)
    ui.start(state)
    rest = list(rolls)

    def roll(weights):
        if weights_seen is not None:
            weights_seen.append(dict(weights))
        return rest.pop(0)

    with mock.patch.object(mechanics.random, "choice", return_value=temperament), \
            mock.patch.object(mechanics, "roll_enemy_action", side_effect=roll):
        random.seed(0)
        with contextlib.suppress(OutOfAnswers, IndexError):
            fight(ui, state, name)
    return ui


class BossPhaseTests(unittest.TestCase):
    """T11c: the Guardian Beast's phase follows its current HP, both ways."""

    def phase_fight(self, weights_seen=None):
        # Test Blade 30 against armor 1 (and the boss's starting block 3 on the first hit).
        # 100 -> 74 (Strong Willed) -> 45 (Defensive) -> 16 (Aggressive, Serene skipped);
        # then heals of 5, 6, 7, 8 (a +1 streak): 21 (Serene), 27, 34, 42 (Defensive).
        state = GameState(hunger=0, hp=20, weapon="Test Blade", weapon_dmg=30)
        return scripted_fight(BOSS, ["attack"] * 3 + ["block"] * 3,
                              ["focus", "focus", "heal", "heal", "heal", "heal"],
                              state, weights_seen=weights_seen)

    def test_phase_events_both_ways_right_after_the_change(self):
        ui = self.phase_fight()
        evs = events(ui, "enemy")
        self.assertEqual([e for e in evs if e[1] in ("damage", "heal", "temperament")],
                         [("enemy", "damage", 26, 74),
                          ("enemy", "damage", 29, 45), ("enemy", "temperament", "Defensive"),
                          ("enemy", "damage", 29, 16), ("enemy", "temperament", "Aggressive"),
                          ("enemy", "heal", 5, 21), ("enemy", "temperament", "Serene"),
                          ("enemy", "heal", 6, 27), ("enemy", "heal", 7, 34),
                          ("enemy", "heal", 8, 42), ("enemy", "temperament", "Defensive")])
        # each phase event is the very next UI call after the damage or heal that caused it
        calls = [c for c in ui.calls if c[0] == "combat_event"]
        for i, (_, args) in enumerate(calls):
            if args[1] == "temperament":
                self.assertIn(calls[i - 1][1][1], ("damage", "heal"), i)

    def test_rolls_use_the_current_phase_weights(self):
        seen = []
        self.phase_fight(seen)
        # the boss's HP and stacked focus at each of its 6 turns
        turns = [(74, 0, "Strong Willed"), (45, 5, "Defensive"), (16, 10, "Aggressive"),
                 (21, 10, "Serene"), (27, 10, "Serene"), (34, 10, "Serene")]
        self.assertEqual(len(seen), len(turns))
        for got, (hp, focus, phase) in zip(seen, turns):
            self.assertEqual(got, enemy_weights(BOSS, phase, hp, 100, focus), (hp, phase))
        self.assertEqual(max(seen[0], key=seen[0].get), "focus")    # Strong Willed favors focus
        self.assertEqual(max(seen[2], key=seen[2].get), "attack")   # Aggressive
        self.assertEqual(max(seen[3], key=seen[3].get), "heal")     # Serene

    def test_heal_back_up_to_strong_willed(self):
        # 100 - 27 = 73, then a 6 hit leaves 68 (Defensive); a heal of 5 is back to 73
        state = GameState(hunger=0, hp=20, weapon="Test Blade", weapon_dmg=31)
        ui = scripted_fight(BOSS, ["attack"] * 2 + ["block"],
                            ["focus", "focus", "heal"], state)
        self.assertEqual([e for e in events(ui, "enemy") if e[1] in ("damage", "heal", "temperament")],
                         [("enemy", "damage", 27, 73), ("enemy", "damage", 30, 43),
                          ("enemy", "temperament", "Defensive"),
                          ("enemy", "heal", 5, 48)])
        state = GameState(hunger=0, hp=20, weapon="Test Blade", weapon_dmg=9)
        # 100 - 5 = 95; then hits of 8: 87, 79, 71, 63 (Defensive); heal 5: 68; heal 6: 74
        ui = scripted_fight(BOSS, ["attack"] * 5 + ["block"] * 2,
                            ["focus"] * 4 + ["block", "heal", "heal"], state)
        phase = [e for e in events(ui, "enemy") if e[1] in ("heal", "temperament")]
        self.assertEqual(phase, [("enemy", "temperament", "Defensive"),
                                 ("enemy", "heal", 5, 68), ("enemy", "heal", 6, 74),
                                 ("enemy", "temperament", "Strong Willed")])

    def test_boss_rules_do_not_change_with_the_phase(self):
        for phase in ("Strong Willed", "Defensive", "Serene", "Aggressive"):
            self.assertEqual(mechanics.focus_after(BOSS, phase, 10), 15, phase)
            self.assertEqual(mechanics.focus_after(BOSS, phase, 15), 15, phase)
            self.assertEqual(mechanics.focus_after(BOSS, phase, 0), 5, phase)
            for action, base in (("attack", 8), ("block", 2), ("heal", 5)):
                self.assertEqual(mechanics.enemy_action_value(BOSS, phase, action, 4), base + 3, (phase, action))
            self.assertEqual(mechanics.enemy_action_value(BOSS, phase, "attack", 40), 24, phase)


class BuffOnlyTheOwnActionTests(unittest.TestCase):
    """T11c: a temperament buffs only its own action; Strong Willed and Erratic none."""

    def beast_fight(self, temperament):
        # Test Blade 15 against the beast's starting block 2: 16 -> 3. Then the beast heals
        # 5 times, attacks 5 times and blocks 5 times while the player blocks (2, no armor).
        state = GameState(hunger=0, hp=1000, weapon="Test Blade", weapon_dmg=15)
        return scripted_fight("beast", ["attack"] + ["block"] * 15,
                              ["heal"] * 5 + ["attack"] * 5 + ["block"] * 5, state, temperament)

    def test_only_the_favored_action_rises(self):
        favored = {"Aggressive": "attack", "Defensive": "block", "Serene": "heal",
                   "Strong Willed": None, "Erratic": None}
        for t, own in favored.items():
            with self.subTest(temperament=t):
                ui = self.beast_fight(t)
                enemy = events(ui, "enemy")
                heals = [e[2] for e in enemy if e[1] == "heal"]
                hits = [e[2] for e in events(ui, "player") if e[1] == "damage"]   # 6 - block 2
                blocks = [e[2] for e in enemy if e[1] == "block_on"][1:]          # [0]: its start
                self.assertEqual(len(heals), 5)
                self.assertEqual(hits, [4, 7, 10, 13, 4] if own == "attack" else [4] * 5)
                self.assertEqual(blocks, [2, 3, 4, 5, 2] if own == "block" else [2] * 5)
                if own == "heal":
                    # 3 -> 5 -> 8 -> 12, then +5 stops at 16 (max) and the last heal has no room
                    self.assertEqual(heals, [2, 3, 4, 4, 0])
                    # the 5th heal starts a new run (2), then an attack breaks it
                    self.assertEqual([e[2] for e in enemy if e[1] == "streak"], [3, 4, 5, 2, 3, 2])
                else:
                    self.assertEqual(heals, [2] * 5)
                infos = {e[3] for e in enemy if e[1] == "streak"}
                self.assertEqual(infos, {own} if own else set())

    def test_values_by_temperament_and_action(self):
        for name in ("goblin", "zombie", "beast", "armored beast", "bear"):
            for t in TEMPERAMENTS:
                for action in ("attack", "block", "heal"):
                    values = [mechanics.enemy_action_value(name, t, action, r) for r in range(1, 9)]
                    own = mechanics.STREAK_ACTIONS.get(t) == action
                    self.assertEqual(len(set(values)) > 1, own, (name, t, action))
                    self.assertEqual(min(values), values[0], (name, t, action))


class GearTests(unittest.TestCase):
    """T11c: the player's numbers in real fight turns match the gear."""

    def test_magic_spear_and_tunic(self):
        # armored beast: armor 4, starting block 3; HP 16
        state = GameState(hunger=0, hp=10, weapon="Magic Spear", weapon_dmg=8,
                          armor_name="Magic Tunic", armor=5)
        ui = scripted_fight("armored beast", ["attack", "attack", "focus", "attack", "heal"],
                            ["block", "focus", "focus", "focus", "focus"], state)
        dmg = [e[2:] for e in events(ui, "enemy") if e[1] == "damage"]
        # 8 - (3 + 4) = 1; 8 - (2 + 4) = 2 (its Block action gives 2); focused 8 + 5 - 4 = 9
        self.assertEqual(dmg, [(1, 15), (2, 13), (9, 4)])
        self.assertIn(("player", "focus_on", 5), events(ui, "player"))
        self.assertIn("You focus on your breathing and gain +5 attack for one turn.", ui.output)
        self.assertIn(("player", "heal", 5, 15), events(ui, "player"))
        self.assertIn("You take a moment to catch your breath. You recovered 5 hp and have 15/20 hp.", ui.output)
        self.assertEqual({k: combat_stats(state)[k] for k in ("attack", "focus", "heal", "armor", "block")},
                         {"attack": 8, "focus": 5, "heal": 5, "armor": 5, "block": 2})

    def test_magic_tunic_heal_when_starving(self):
        state = GameState(hunger=15, hp=5, weapon="Magic Spear", weapon_dmg=8,
                          armor_name="Magic Tunic", armor=5)
        ui = scripted_fight("armored beast", ["heal", "attack"], ["focus"], state)
        self.assertIn(("player", "heal", 4, 9), events(ui, "player"))
        self.assertIn("You take a moment to catch your breath. You recovered 4 hp and have 9/14 hp.",
                      ui.output)
        # Starving: attack 8 - 1 = 7, against armor 4 (its starting block is gone by then)
        self.assertEqual([e[2:] for e in events(ui, "enemy") if e[1] == "damage"], [(3, 13)])
        self.assertEqual(combat_stats(state)["attack"], 7)

    def test_bone_spear_attack_3(self):
        state = GameState(hunger=0, hp=20, weapon="Bone Spear", weapon_dmg=3,
                          armor_name="Leather Tunic", armor=1)
        ui = scripted_fight("wolf", ["attack", "attack"], ["focus"], state)
        self.assertEqual([e[2:] for e in events(ui, "enemy") if e[1] == "damage"], [(3, 4), (3, 1)])
        self.assertIn("You attacked the wolf. The wolf has 4/7 hp remaining.", ui.output)
        self.assertEqual(combat_stats(state)["attack"], 3)

    def test_shield_block_5(self):
        # beast attack 6 against block 5 (2 + Shield 3), no armor: 1 gets through
        state = GameState(hunger=0, hp=20, weapon="Stone Dagger", weapon_dmg=1, inventory=("Shield",))
        ui = scripted_fight("beast", ["block", "block"], ["attack", "focus"], state)
        self.assertEqual(events(ui, "player")[:3], [("player", "block_on", 5),
                                                   ("player", "damage", 1, 19),
                                                   ("player", "block_off")])
        self.assertIn("The beast attacked you. You blocked 5 damage and have 19/20 hp remaining.", ui.output)
        # with the Magic Tunic too, the Shield's 5 and the armor's 5 stop all 6
        state = GameState(hunger=0, hp=20, weapon="Magic Spear", weapon_dmg=8,
                          armor_name="Magic Tunic", armor=5, inventory=("Shield",))
        ui = scripted_fight("beast", ["block"], ["attack"], state)
        self.assertIn(("player", "blocked", 0, 20), events(ui, "player"))

    def test_story_gear_numbers(self):
        """The gear the story hands out has the numbers its text gives."""
        seen = {}

        class Recorder(ScriptedUI):
            def note(inner):
                st = inner.state
                if st.weapon in ("Bone Spear", "Magic Spear"):
                    seen.setdefault(st.weapon, (combat_stats(st), st.armor_name))

            def set_scene(inner, scene):         # the first scene after the story hands it out
                inner.note()
                return super().set_scene(scene)

            def combat_begin(inner, *args):
                inner.note()
                return super().combat_begin(*args)

        from tests.test_game_flow import RoutePlayer, play

        class Route(RoutePlayer, Recorder):
            pass

        for route, seed in (("fight", 1), ("talk", 46)):
            ui = Route(route, limit=1000)
            with contextlib.suppress(OutOfAnswers):
                play(ui, seed)
        def starving(stats):           # Starving takes 1 off attack and heal
            return 1 if stats["penalty"] == "Starving" else 0

        bone, armor = seen["Bone Spear"]
        self.assertEqual((bone["attack"] + starving(bone), bone["focus"], bone["armor"], armor),
                         (6, 2, 1, "Leather Tunic"))   # Extended: was 3
        magic, armor = seen["Magic Spear"]
        self.assertEqual((magic["attack"] + starving(magic), magic["focus"], magic["armor"],
                          magic["heal"] + starving(magic), armor), (8, 5, 5, 5, "Magic Tunic"))

if __name__ == "__main__":
    unittest.main()
