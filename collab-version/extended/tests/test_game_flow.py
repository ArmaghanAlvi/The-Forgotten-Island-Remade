"""Whole-game tests: ScriptedUI + fixed seeds drive game.flow.run from the intro."""
import contextlib
import random
import unittest

from game import endings, flow
from game.mechanics import (ACTIONS, CRAFT_KIND_PROMPT, CRAFT_KINDS, RECIPES, craft_disabled_reason,
                            recipes_of)
from game.state import GameState
from ui.plain import OutOfAnswers, ScriptedUI


class RoutePlayer(ScriptedUI):
    """Answers from a simple policy instead of a list, so a route survives RNG changes in
    small fights. `route` is "fight" (branch 1) or "talk" (branch 2); "die" runs from the
    tribe every day."""

    WANTED = ("Stone Knife", "Stone Ax", "Stone Spear", "Wooden Spear", "Stone Dagger")

    def __init__(self, route, last="Quit", limit=5000):
        super().__init__()
        self.route = route
        self.last = last          # answer at the ending's quit/continue choice
        self.limit = limit
        self.asked = 0
        self.focused = False
        self.enemy_focus = 0      # the enemy's stacked focus, from combat events

    def combat_event(self, who, kind, amount=0, hp=None, info=None):
        if who == "enemy" and kind == "focus_on":
            self.enemy_focus = amount
        elif who == "enemy" and kind == "focus_off":
            self.enemy_focus = 0
        return super().combat_event(who, kind, amount, hp, info)

    def combat_begin(self, *args):
        self.enemy_focus = 0
        self.fight_turns = 0
        return super().combat_begin(*args)

    def _wanted_recipe(self):
        st = self.state
        for name in self.WANTED:
            recipe = next(r for r in RECIPES if r.name == name)
            if craft_disabled_reason(st, recipe):
                continue
            if recipe.kind == "item" and name not in st.inventory:
                return recipe.label
            if recipe.kind == "weapon" and st.weapon_dmg < recipe.value:
                return recipe.label
        return None

    def _next_answer(self, kind, prompt, options, disabled):
        self.asked += 1
        if self.asked > self.limit:
            raise OutOfAnswers("policy limit reached")
        st = self.state
        if kind == "hunt":
            return "hit"
        if kind == "combat":
            self.fight_turns += 1
            # T11b: a healer can outlast a weak, missing player: run when a fight drags on
            if self.fight_turns > 40 and "Run" in options:
                return "run"
            # T11: block a big stacked hit (the boss focuses up to +15)
            # (Extended: not with the Reckless perk, which disables Block)
            if self.enemy_focus >= 10 and "Block" not in disabled:
                return "block"
            if st.hp <= 8:
                return "heal"
            if st.weapon == "Magic Spear" and not self.focused:
                self.focused = True
                return "focus"
            self.focused = False
            return "attack"
        if options == ACTIONS:
            if st.hp <= 12:
                return "Rest"
            # T11: on the long talk route, eat before Starving (the boss needs the HP cap)
            if self.route == "talk" and "Hunt" not in disabled and st.hunger >= 13:
                return "Hunt"
            return "Manage resources"
        if options == ["Collect resources", "Craft"]:
            return "Craft" if "Craft" not in disabled and self._wanted_recipe() else "Collect resources"
        if prompt == CRAFT_KIND_PROMPT:          # Extended: the kind, then the recipe
            label = self._wanted_recipe()
            return next((k for k in CRAFT_KINDS
                         if any(r.label == label for r in recipes_of(k))), "Back")
        if prompt == "What do you want to craft?":
            return self._wanted_recipe() or "Back"
        if options == ["Sticks", "Stone", "Vines"]:
            m = st.materials
            if m["vines"] < 4:
                return "Vines"
            return "Sticks" if m["sticks"] <= m["stone"] else "Stone"
        if options == ["Hunt", "Fish"]:
            return next(o for o in options if o not in disabled)
        # story choices
        if options == ["Beach", "Forest"]:
            return "Forest"
        if options == ["Left", "Right"]:
            return "Left"
        if options == ["Straight", "Right", "Left"]:
            return "Right"
        if options == ["Run", "Investigate"]:
            return "Run" if self.route == "die" else "Investigate"
        if options == ["Fight", "Talk"]:
            return "Fight" if self.route == "fight" else "Talk"
        if options == ["Village", "Forest"]:
            return "Village"
        if options == ["Cave", "Forest"]:
            return "Cave"
        if options in (["Quit", "Continue"], ["Quit", "Play again"]):
            return self.last
        raise AssertionError(f"policy has no answer for {prompt!r} {options}")


def play(ui, seed, state=None):
    random.seed(seed)
    return flow.run(ui, state or GameState())


class EndingTests(unittest.TestCase):
    def test_escape_ending(self):
        ui = RoutePlayer("fight")
        state = play(ui, 1)
        self.assertEqual(state.endings, {"escape"})
        self.assertIn(("ocean",), ui.calls_named("set_scene"))
        self.assertIn((True,), ui.calls_named("ending_mode"))
        self.assertIn("You are home.", ui.output)
        self.assertIn("You have unlocked 1/3 endings!", ui.output)
        # ending_mode(True) comes before the ending's first line, and no art during the ending
        names = [c[0] for c in ui.calls]
        first_line = ui.calls.index(("story", ("You drift in the ocean for a while.", 3)))
        self.assertEqual(names[first_line - 1], "ending_mode")
        self.assertNotIn("set_scene", names[first_line:])

    def test_new_beginnings_ending(self):
        ui = RoutePlayer("talk")
        state = play(ui, 115)     # a seed whose route beats the boss on day one (Extended items: was 46)
        self.assertEqual(state.endings, {"new_beginnings"})
        self.assertIn(("Guardian Beast", 100, 100), [args[:3] for args in ui.calls_named("combat_begin")])
        self.assertIn((False,), ui.calls_named("combat_choose"))   # can't run from the boss
        self.assertIn(("volcano",), ui.calls_named("set_scene"))
        self.assertIn("You fall asleep immediately, content.", ui.output)

    def test_insanity_ending_when_sanity_runs_out(self):
        ui = RoutePlayer("die")
        state = play(ui, 1)
        self.assertEqual(state.endings, {"insanity"})
        deaths = len(ui.calls_named("death"))
        self.assertEqual(state.death_count, deaths)
        # every death costs 4; every rest gives 1 back (never above 20)
        self.assertGreaterEqual(deaths, 5)
        self.assertLessEqual(state.sanity, 0)
        delays = [args[1] for args in ui.calls_named("timed_line") if args[0] == "You don't know"]
        self.assertEqual(delays, endings.insanity_delays())
        self.assertEqual(len(delays), 100)
        self.assertEqual(delays[0], 3.0)
        self.assertAlmostEqual(delays[1], 2.7)
        self.assertEqual(delays[-1], 0.05)

    def test_continue_after_ending_resets_sanity_and_counts_nothing(self):
        seen = []

        class Recorder(RoutePlayer):
            def set_scene(inner, scene):
                if inner.state.endings and not seen:
                    st = inner.state
                    seen.append((scene, st.sanity, st.death_count, st.restarts, st.day))
                return super().set_scene(scene)

        ui = Recorder("talk", last="Continue", limit=1000)
        with self.assertRaises(OutOfAnswers):
            play(ui, 115)
        self.assertIn("new_beginnings", ui.state.endings)
        self.assertIn((False,), ui.calls_named("ending_mode"))
        # first scene change after the ending: a new day at sanity 20 - 4, nothing counted
        self.assertEqual(seen, [("beach", 16, 0, 0, 1)])
        brace = ui.calls.index(("story", ("You brace yourself for what's about to happen.", 3)))
        self.assertNotIn("death", [c[0] for c in ui.calls[brace:brace + 5]])

    def test_play_again_keeps_endings_and_resets_state(self):
        seen = []

        class Recorder(RoutePlayer):
            def set_scene(inner, scene):
                if len(inner.state.endings) == 3 and not seen:
                    st = inner.state
                    seen.append((scene, st.death_count, st.restarts, st.day, st.sanity,
                                 st.text_mode, set(st.endings)))
                return super().set_scene(scene)

        state = GameState(text_mode="manual", endings={"escape", "insanity"},
                          death_count=3, restarts=2, sanity=17)
        ui = Recorder("talk", last="Play again", limit=1000)
        with self.assertRaises(OutOfAnswers):
            play(ui, 115, state)
        self.assertIn("You have unlocked all of the endings!", ui.output)
        # play again: back to the intro with a clean state that keeps the endings
        self.assertEqual(seen, [("beach", 0, 0, 1, 20, "manual", {"escape", "insanity", "new_beginnings"})])
        self.assertGreaterEqual(ui.output.count("You seem to be on the beach of an island."), 2)


class RestartTests(unittest.TestCase):
    def test_starvation_counts_as_a_death(self):
        state = GameState(hunger=19)        # two rests (2 hours) bring hunger to 20
        ui = ScriptedUI(["Rest", "Rest"])
        with self.assertRaises(OutOfAnswers):
            play(ui, 0, state)
        self.assertEqual(state.death_count, 1)
        self.assertEqual(state.restarts, 0)
        self.assertEqual(len(ui.calls_named("death")), 1)
        self.assertEqual(state.day, 2)
        self.assertEqual(state.hunger, 12)
        self.assertEqual(state.sanity, 16)
        self.assertIn("Your eyes fly open and you get up with a startled cry.", ui.output)

    def test_midnight_restart_increments_restarts(self):
        state = GameState(minutes=1020, watch="11:00 PM")      # one rest reaches 12:00 AM
        ui = ScriptedUI(["Rest"])
        with self.assertRaises(OutOfAnswers):
            play(ui, 0, state)
        self.assertEqual(state.restarts, 1)
        self.assertEqual(state.death_count, 0)
        # T9: the hour-24 restart is day_reset(), not death()
        self.assertEqual(ui.calls_named("death"), [])
        self.assertEqual(ui.calls_named("day_reset"), [("12:00 AM", "6:00 AM", None)])
        self.assertEqual(state.day, 2)
        self.assertEqual(state.sanity, 17)
        self.assertIn("...blue? Was it day time?", ui.output)      # Extended: new first-reset text
        # day_reset() comes before the restart text
        names = [c[0] for c in ui.calls]
        self.assertLess(names.index("day_reset"),
                        ui.calls.index(("story", ("You stare blankly into the sky.", 2))))

    def test_story_death_then_restart(self):
        # Event 3: running from the tribe kills you
        ui = RoutePlayer("die", limit=1000)
        with contextlib.suppress(OutOfAnswers):
            play(ui, 2)
        self.assertGreaterEqual(ui.state.death_count, 1)


class ActionMenuTests(unittest.TestCase):
    def test_status_is_gone_from_the_action_menu(self):
        ui = ScriptedUI(["Rest", "Rest", "Rest"])
        with self.assertRaises(OutOfAnswers):
            play(ui, 0)
        action_menus = [args for args in ui.calls_named("menu") if args[0] == "What do you want to do?"]
        self.assertEqual(len(action_menus), 3)
        for title, options, disabled, _message in action_menus:
            self.assertEqual(options, ["Rest", "Hunt", "Manage resources"])
            self.assertNotIn("Status", options)
            self.assertEqual(disabled, {"Hunt": "You need a spear or a bow"})
        self.assertEqual(len(ui.calls_named("close_menu")), 1)


if __name__ == "__main__":
    unittest.main()
