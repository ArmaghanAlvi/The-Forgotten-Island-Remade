"""Extended: perks (game.perks). Earning each one, its effect, what keeps and what clears
them, and the status box's Perks row."""
import random
import unittest.mock
import unittest

from game import flow, mechanics, perks
from game.mechanics import RECIPES, combat_stats, fight
from game.state import (HEALTHY, MARTIAL_ARTIST, METABOLISM, MINDFUL, RECKLESS, TOUGH_SKIN,
                        GameState, hp_cap, hunger_word)
from ui import combat_view
from ui.plain import ScriptedUI
from ui.scene_pane import diff_snapshots, perks_text

from tests.test_t12_screen import UITest


def started(state, answers=()):
    ui = ScriptedUI(list(answers))
    ui.start(state)
    return ui


class MartialArtistTests(unittest.TestCase):
    def win_unarmed(self, enemy, **kw):
        state = GameState(hunger=5, hp=20, **kw)
        ui = started(state, ["attack"] * 200)
        random.seed(3)
        with unittest.mock.patch.dict(mechanics.ENEMIES, {enemy: mechanics.Enemy(1, 0)}):
            self.assertEqual(fight(ui, state, enemy), "win")
        return state, ui

    def test_unarmed_win_against_a_cougar(self):
        state, ui = self.win_unarmed("cougar")
        self.assertIn(MARTIAL_ARTIST, state.perks)
        self.assertIn("Perk unlocked: Martial artist! (+2 attack)", ui.output)

    def test_fox_and_wolf_dont_count(self):
        for enemy in ("fox", "wolf"):
            state, _ui = self.win_unarmed(enemy)
            self.assertNotIn(MARTIAL_ARTIST, state.perks)

    def test_a_weapon_doesnt_count(self):
        state, _ui = self.win_unarmed("cougar", weapon="Wooden Spear", weapon_dmg=2)
        self.assertNotIn(MARTIAL_ARTIST, state.perks)

    def test_plus_two_attack(self):
        state = GameState(perks={MARTIAL_ARTIST})
        self.assertEqual(combat_stats(state)["attack"], 2.5)
        state.weapon, state.weapon_dmg = "Stone Spear", 4
        self.assertEqual(combat_stats(state)["attack"], 6)
        self.assertEqual(state.snapshot()["attack"], 6)
        # the gear line keeps the weapon's own number
        self.assertEqual(combat_stats(state)["gear"][0]["effect"], "4 attack")


class RecklessTests(unittest.TestCase):
    def fight_fox(self, state, answers):
        ui = started(state, answers)
        with unittest.mock.patch.dict(mechanics.ENEMIES, {"fox": mechanics.Enemy(1, 0)}):
            fight(ui, state, "fox")
        return ui

    def test_three_fights_without_blocking(self):
        state = GameState(weapon="Wooden Spear", weapon_dmg=2)
        for i in range(2):
            self.fight_fox(state, ["attack"])
            self.assertNotIn(RECKLESS, state.perks)
        ui = self.fight_fox(state, ["attack"])
        self.assertIn(RECKLESS, state.perks)
        self.assertTrue(any(line.startswith("Perk unlocked: Reckless!") for line in ui.output))

    def test_a_block_in_this_life_spoils_it(self):
        state = GameState(weapon="Wooden Spear", weapon_dmg=2)
        self.fight_fox(state, ["block", "attack"])
        for i in range(3):
            self.fight_fox(state, ["attack"])
        self.assertNotIn(RECKLESS, state.perks)
        state.new_day()                     # a new life starts over
        state.weapon, state.weapon_dmg = "Wooden Spear", 2
        for i in range(3):
            self.fight_fox(state, ["attack"])
        self.assertIn(RECKLESS, state.perks)

    def test_third_fight_counts_even_when_the_day_ends_in_it(self):
        from game.state import TimeUp

        class Midnight(ScriptedUI):
            def combat_choose(self, *a, **k):
                raise TimeUp("midnight")

        state = GameState(life_combats=2)
        ui = Midnight()
        ui.start(state)
        with self.assertRaises(TimeUp):
            fight(ui, state, "fox")
        self.assertIn(RECKLESS, state.perks)

    def test_no_block_dodges_and_rage(self):
        state = GameState(weapon="Wooden Spear", weapon_dmg=2, hunger=5, hp=20, perks={RECKLESS})
        ui = started(state, ["attack"] * 5)
        random.seed(0)
        with unittest.mock.patch.dict(mechanics.ENEMIES, {"bear": mechanics.Enemy(9, 1)}):
            self.assertEqual(fight(ui, state, "bear"), "win")
        # Block is offered disabled
        self.assertIn(("combat_choose", (True, False)), ui.calls)
        # attacks of 2, 3, 4: 9 hp gone in three attacks
        damage = [a[2] for name, a in ui.calls if name == "combat_event" and a[:2] == ("enemy", "damage")]
        self.assertEqual(damage, [2, 3, 4])
        self.assertEqual(state.rage, 0)                  # back to base after the fight
        self.assertEqual(combat_stats(state)["attack"], 2)

    def test_dodge_is_about_a_quarter(self):
        state = GameState(hunger=5, hp=20, perks={RECKLESS})
        random.seed(11)
        dodged = hit = 0
        for _ in range(400):
            ui = started(state, ["attack"] * 2)
            state.hp = 20
            with unittest.mock.patch.dict(mechanics.ENEMIES, {"fox": mechanics.Enemy(50, 1)}):
                with unittest.mock.patch.object(mechanics, "roll_enemy_action", lambda w: "attack"):
                    try:
                        fight(ui, state, "fox")
                    except Exception:
                        pass
            out = ui.output
            dodged += sum("you dodged" in line for line in out)
            hit += sum(line.startswith("The fox attacked you. You have") for line in out)
        share = dodged / (dodged + hit)
        self.assertTrue(0.18 < share < 0.32, share)


class MetabolismTests(unittest.TestCase):
    def test_earned_when_the_life_ends_at_seven_or_less(self):
        state = GameState()
        state.eat(5)                          # 12 -> 7
        perks.on_life_end(state)
        self.assertIn(METABOLISM, state.perks)

    def test_going_back_to_eight_spoils_it(self):
        state = GameState()
        state.eat(6)                          # 6
        state.add_hunger(2)                   # 8
        state.eat(4)                          # 4
        perks.on_life_end(state)
        self.assertNotIn(METABOLISM, state.perks)

    def test_never_reaching_seven(self):
        state = GameState()
        state.eat(4)                          # 8
        perks.on_life_end(state)
        self.assertNotIn(METABOLISM, state.perks)

    def test_new_bands(self):
        words = [hunger_word(h, True) for h in (0, 6, 7, 12, 13, 17, 18, 21)]
        self.assertEqual(words, ["Full", "Full", "Satiated", "Satiated", "Hungry", "Hungry",
                                 "Starving", "Starving"])
        self.assertEqual((hp_cap(12, True), hp_cap(13, True), hp_cap(18, True)), (20, 17, 14))
        state = GameState(perks={METABOLISM}, hunger=20)
        self.assertEqual(state.advance_minutes(120), None)        # 21: still alive
        self.assertEqual(state.advance_minutes(120), "starved")   # 22
        state = GameState(hunger=19)
        self.assertEqual(state.advance_minutes(120), "starved")   # without it, 20

    def test_the_day_starts_satiated_with_it(self):
        state = GameState(perks={METABOLISM})
        state.new_day()
        self.assertEqual((state.hunger, state.hunger_word(), state.hp, state.hp_cap()),
                         (12, "Satiated", 20, 20))


class ToughSkinTests(unittest.TestCase):
    def test_shell_armor_gives_it(self):
        recipe = next(r for r in RECIPES if r.name == "Shell Armor")
        state = GameState()
        state.materials["turtle_shell"] = 20
        mechanics._craft(state, recipe)
        self.assertIn(TOUGH_SKIN, state.perks)
        self.assertEqual(combat_stats(state)["armor"], recipe.value + 1)
        state.new_day()
        self.assertEqual((state.armor, combat_stats(state)["armor"], state.snapshot()["armor"]),
                         (0, 1, 1))

    def test_other_armor_doesnt(self):
        state = GameState()
        perks.on_armor(state, "Chain Mail Armor")
        self.assertEqual(state.perks, set())


class HealthyTests(unittest.TestCase):
    def test_fifteen_heals_and_a_rest(self):
        state = GameState()
        for _ in range(14):
            perks.on_heal(state)
        perks.on_rest(state)
        self.assertNotIn(HEALTHY, state.perks)
        perks.on_heal(state)
        self.assertIn(HEALTHY, state.perks)
        self.assertEqual(combat_stats(state)["heal"], 4)

    def test_a_rest_is_needed(self):
        state = GameState()
        for _ in range(20):
            perks.on_heal(state)
        self.assertNotIn(HEALTHY, state.perks)

    def test_counts_start_over_each_life(self):
        state = GameState()
        for _ in range(10):
            perks.on_heal(state)
        perks.on_rest(state)
        state.new_day()
        for _ in range(5):
            perks.on_heal(state)
        self.assertNotIn(HEALTHY, state.perks)

    def test_rest_announces_it(self):
        state = GameState(life_heals=15, hp=10)
        ui = started(state)
        mechanics.rest(ui, state)
        self.assertIn(HEALTHY, state.perks)
        self.assertIn("Perk unlocked: Healthy! (+2 heal)", ui.output)


class KeepingPerksTests(unittest.TestCase):
    def test_kept_through_new_day_and_play_again(self):
        state = GameState(perks={TOUGH_SKIN, HEALTHY})
        state.new_day()
        state.reset_for_new_game()
        self.assertEqual(state.perks, {TOUGH_SKIN, HEALTHY})

    def test_flow_announces_and_clears(self):
        """A life that ends at hunger 7 or less earns Improved metabolism; then the
        Insanity ending takes it away."""
        state = GameState(sanity=4)
        calls = []

        def fake_story(ui, st):
            if not calls:
                calls.append("day1")
                st.eat(6)
                st.death_count += 1
                return "death"
            calls.append("after")
            return "quit-now"

        class Stop(Exception):
            pass

        def fake_ending(ui, st, outcome):
            calls.append(("ending", outcome, set(st.perks)))
            return "quit"

        ui = ScriptedUI()
        ui.start(state)
        with unittest.mock.patch.object(flow.story, "intro", lambda ui, st: None), \
                unittest.mock.patch.object(flow.story, "start_story", fake_story), \
                unittest.mock.patch.object(flow.endings, "run_ending", fake_ending):
            flow._play(ui, state)
        self.assertIn("Perk unlocked: Improved metabolism! (hunger takes longer to wear you down)",
                      ui.output)
        self.assertEqual(calls, ["day1", ("ending", "insanity", set())])
        self.assertEqual(state.perks, set())


class StatusRowTests(unittest.TestCase):
    def test_perks_text_shortens(self):
        names = [MARTIAL_ARTIST, TOUGH_SKIN]
        self.assertEqual(perks_text(names, 40), "Martial artist, Tough skin")
        self.assertEqual(perks_text(names, 20), "Martial, Tough")
        self.assertEqual(perks_text(names, 10), "2 (see Inventory)")
        self.assertEqual(perks_text([], 40), "")

    def test_new_perk_flashes(self):
        self.assertEqual(diff_snapshots({"perks": ()}, {"perks": (HEALTHY,)}).get("perks"), "good")

    def test_plain_status_line_only_with_perks(self):
        state = GameState()
        ui = started(state)
        ui._print_status()
        self.assertFalse(any(line.startswith("Perks:") for line in ui.output))
        state.perks.add(RECKLESS)
        ui._print_status()
        self.assertIn("Perks: Reckless", ui.output)


class StatusBoxTests(UITest):
    def status_text(self):
        self.ui._render()
        return self.text(self.ui.layout.status)

    def test_no_row_until_a_perk(self):
        self.assertNotIn("Perks", self.status_text())
        self.state.perks.add(TOUGH_SKIN)
        self.assertIn("Perks   Tough skin", self.status_text())

    def test_block_button_disabled_when_reckless(self):
        self.ui.combat_begin("fox", 5, 5, 20, 20)
        st = combat_view._state
        st.can_block = False
        lay = combat_view.layout_for(self.ui.layout.overlay, st)
        group = st.ensure_group(lay)
        block = group.buttons[combat_view.ACTIONS.index("block")]
        self.assertTrue(block.disabled)
        self.assertEqual(block.tooltip, combat_view.BLOCK_DISABLED)


if __name__ == "__main__":
    unittest.main()


class BeachSecretTests(unittest.TestCase):
    """Extended: "Walk the beach" from 8 PM, and the passage that unlocks Mindful (any
    walk chosen at 11 PM or later)."""

    def test_walk_appears_at_8_pm(self):
        from game import story
        from ui.plain import OutOfAnswers
        # Event 1 (3 rests, then +1 hour) moves the clock 4 hours: 7:59 PM or 8:00 PM
        for start, shown in ((599, False), (600, True)):
            state = GameState(minutes=start, hunger=0)
            ui = started(state, ["Rest"] * 3 + ["Beach", "Rest"])
            with self.assertRaises(OutOfAnswers):
                story.start_story(ui, state)
            menus = [args for name, args in ui.calls if name == "menu"
                     and args[0] == "What do you want to do?"]
            self.assertEqual(story.WALK in menus[3][1], shown)

    def secret_run(self, deaths):
        """Rest x3 from 4 PM (Event 1, then +1 hour) reaches 8 PM; three walks reach 11 PM
        and the fourth plays the secret."""
        from game import story
        from game.state import TimeUp
        state = GameState(minutes=600, hunger=0, death_count=deaths)
        answers = ["Rest"] * 3 + ["Beach", story.WALK] * 4
        ui = started(state, answers)
        random.seed(5)
        with self.assertRaises(TimeUp) as cm:
            story.start_story(ui, state)
        self.assertEqual(cm.exception.reason, "midnight")
        return state, ui

    def test_the_secret(self):
        from game import story
        state, ui = self.secret_run(deaths=3)
        out = [line for line in ui.output if line]
        self.assertIn(story.WALK_TEXT, out)
        i = out.index("The beach is quite beautiful at night.")
        self.assertEqual(out[i + 1:i + 4], ["It wouldn't be so bad to stay here forever.",
                                            "It was better than the blood and pain.",
                                            "After everything, don't you deserve some rest?"])
        dots = [line for line in out if line == "."]
        self.assertEqual(len(dots), 12)                  # 11:00 PM to 11:59 PM, 5 min each, one "." a line
        j = out.index("...what is that?")
        self.assertIn(out[j + 1], story.SECRET_ENDS)
        self.assertEqual(state.watch, "11:59 PM")
        self.assertIn(MINDFUL, state.perks)
        self.assertEqual(state.hunger, 3)        # 7 hours from 4 PM; the quiet last hour adds none
        self.assertEqual(out.count(story.WALK_TEXT), 3)      # not on the secret's walk
        self.assertEqual(len(ui.calls_named("walk")), 3)

    def test_lines_depend_on_deaths(self):
        _state, ui = self.secret_run(deaths=0)
        self.assertNotIn("It was better than the blood and pain.", ui.output)
        _state, ui = self.secret_run(deaths=1)
        self.assertIn("It was better than the blood and pain.", ui.output)
        self.assertNotIn("After everything, don't you deserve some rest?", ui.output)

    def test_a_walk_before_11_pm_is_an_hour(self):
        from game import story
        state = GameState(minutes=17 * 60 - 1, hunger=0)     # 10:59 PM
        ui = started(state)
        story.walk_the_beach(ui, state)
        self.assertEqual(state.watch, "11:59 PM")
        self.assertIn(story.WALK_TEXT, ui.output)
        self.assertEqual(ui.calls_named("walk"), [()])
        self.assertNotIn(MINDFUL, state.perks)
        self.assertNotIn("The beach is quite beautiful at night.", ui.output)

    def test_any_walk_at_11_pm_plays_the_secret(self):
        from game import story
        from game.state import TimeUp
        state = GameState(minutes=17 * 60, hunger=0)          # 11:00 PM, first walk
        ui = started(state)
        with self.assertRaises(TimeUp):
            story.walk_the_beach(ui, state)
        self.assertIn(MINDFUL, state.perks)
        self.assertNotIn(story.WALK_TEXT, ui.output)

    def test_flow_resets_the_day_then_announces(self):
        from ui.plain import OutOfAnswers
        state = GameState(minutes=600, hunger=0)
        from game import story
        ui = ScriptedUI(["Rest"] * 3 + ["Beach", story.WALK] * 4)
        ui.start(state)
        with unittest.mock.patch.object(flow.story, "intro", lambda ui, st: None):
            with self.assertRaises(OutOfAnswers):
                flow._play(ui, state)
        names = [name for name, _a in ui.calls]
        reset = names.index("day_reset")
        news = ui.calls.index(("story", ("Perk unlocked: Mindful! (time passes more slowly)", 2)))
        self.assertLess(reset, news)
        self.assertEqual((state.restarts, state.death_count), (1, 0))

    def test_mindful_slows_the_live_clock(self):
        from ui import tui
        self.assertEqual(tui.live_minute(GameState()), tui.LIVE_MINUTE)
        self.assertEqual(tui.live_minute(GameState(perks={MINDFUL})), 1.0)


class StarvationTextTests(unittest.TestCase):
    def test_lines_before_the_death(self):
        class Stop(Exception):
            pass

        def story(ui, st, calls=[]):
            calls.append(1)
            if len(calls) > 1:
                raise Stop
            mechanics.pass_time(st, 120)          # hunger 19 -> 20

        state = GameState(hunger=19, minutes=500)
        ui = ScriptedUI()
        ui.start(state)
        with unittest.mock.patch.object(flow.story, "intro", lambda ui, st: None), \
                unittest.mock.patch.object(flow.story, "start_story", story), \
                unittest.mock.patch.object(flow.story, "restart_text", lambda ui, st: None):
            with self.assertRaises(Stop):
                flow._play(ui, state)
        stories = [a[0] for name, a in ui.calls if name == "story"]
        self.assertEqual(stories[:3], list(flow.STARVED_LINES))
        names = [name for name, _a in ui.calls]
        self.assertLess(names.index("story"), names.index("death"))
        self.assertEqual(state.death_count, 1)


class WalkScreenTests(UITest):
    def test_walk_keeps_art_and_status(self):
        from ui import menus
        self.ui.walk()
        self.ui._render()
        self.assertIsNone(menus.open_view(self.ui))
        self.assertIn("Status", self.text(self.ui.layout.status))


class MenuCenteringTests(unittest.TestCase):
    def test_four_actions_are_centered(self):
        from ui import menus
        from ui.layout import Layout
        lay = Layout(120, 34)
        for opts in (["Rest", "Hunt", "Manage resources"],
                     ["Rest", "Hunt", "Manage resources", "Walk the beach"]):
            g = menus.layout_menu(lay.overlay, lay.art, opts, None, "What do you want to do?",
                                  ["You need a spear or a bow"])
            above = g.buttons[0].y - (g.box.y + 1)
            below = (g.box.bottom - 1) - g.buttons[-1].bottom
            self.assertLessEqual(abs(above - below), 1, (opts, above, below))
            self.assertLessEqual(g.buttons[-1].bottom, g.tooltip_y)


class FirstWakeUpTextTests(unittest.TestCase):
    """Extended: the first restart passage after starving, and after the first reset."""

    def passage(self, **kw):
        from game import story
        state = GameState(**kw)
        ui = ScriptedUI()
        ui.start(state)
        story.restart_text(ui, state)
        return [line for line in ui.output if line and line != "."]

    def test_combat_death_unchanged(self):
        out = self.passage(death_count=1, last_end="death")
        self.assertIn("You rip off your shirt and feel for your wounds.", out)
        self.assertIn("And yet there isn't even a scar.", out)

    def test_starved(self):
        out = self.passage(death_count=1, last_end="starved")
        self.assertEqual(out, [
            "Your eyes fly open and you get up with a startled cry.",
            "You clutch your stomach, feeling a phantom pain.",
            "And yet the pangs have subsided.",
            "You should be dead. You \x1B[3mremember\x1B[0m dying.",
            "You check your watch to see what time it is.",
            "What you see in the small box that tells the date makes your heart stop.",
            "It reads 3/14/22.",
        ])

    def test_first_reset(self):
        out = self.passage(restarts=1, last_end="midnight")
        self.assertEqual(out, [
            "You stare blankly into the sky.",
            "...blue? Was it day time?",
            "You sit up slowly...is this the beach?",
            "You rub your eyes. You must be going crazy. Just moments ago you were\u2014",
            "You catch sight of the watch while lowering your hands.",
            "What you see in the small box that tells the date makes your heart stop.",
            "It reads 3/14/22.",
        ])

    def test_flow_records_how_the_day_ended(self):
        class Stop(Exception):
            pass

        seen = []

        def story_fn(ui, st, calls=[]):
            calls.append(1)
            if len(calls) > 1:
                raise Stop
            mechanics.pass_time(st, 120)          # hunger 19 -> 20

        def restart(ui, st):
            seen.append(st.last_end)

        state = GameState(hunger=19, minutes=500)
        ui = ScriptedUI()
        ui.start(state)
        with unittest.mock.patch.object(flow.story, "intro", lambda ui, st: None), \
                unittest.mock.patch.object(flow.story, "start_story", story_fn), \
                unittest.mock.patch.object(flow.story, "restart_text", restart):
            with self.assertRaises(Stop):
                flow._play(ui, state)
        self.assertEqual(seen, ["starved"])
