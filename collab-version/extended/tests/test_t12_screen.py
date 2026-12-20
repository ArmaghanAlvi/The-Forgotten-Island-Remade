"""T12: the screen side of the Step 5 mechanics wave.

The live clock and TimeUp, the status box (HP cap tag, Sanity row, live Watch), the
split combat panel with the enemy's numbers, misses in combat and hunting, the
ambient sanity blotches and glitch lines in the story pane.

T11's game functions (state.advance_minutes, state.sanity_level, game.state.TimeUp,
the new snapshot keys, enemy_info) are faked here, so these tests pass before and
after the T11 merge. No TTY needed: the Terminal runs on a pipe and a BytesIO.
"""

import io
import os
import random
import unittest
from unittest import mock

import game.mechanics
from game.state import GameState
from ui import combat_view, hunt_view, menus, tui
from ui.hunt_view import MISSED_TEXT, HuntView
from ui.layout import Layout, Rect
from ui.loop import Key, View
from ui.scene_pane import (ScenePane, enemy_panel_rows, flow_stats, health_segments, hp_pieces,
                           sanity_word)
from ui.story_pane import StoryPane
from ui.term import BAD, DIM, HOVER_BG, TEXT, Terminal
from ui.tui import (SANITY_BLOTCHES, SANITY_STEPS, BlotchLevel, SanityBlotches, TerminalUI,
                    burst_cover, peak_cover, plan_burst, time_up_class)

GREYS = {c for _a, c in SANITY_STEPS}


class StepClock:
    def __init__(self, step=0.05):
        self.now = 1000.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


class FakeState(GameState):
    """GameState with T11's interfaces faked: the new snapshot keys, advance_minutes
    (records its calls; gives `reason` once `limit` minutes have passed) and
    sanity_level."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.hp = 20
        self.hunger = 10
        self.t_sanity = 20
        self.t_cap = 20
        self.t_reason = None
        self.t_minutes = 0
        self.t_level = "Sane"
        self.advanced = []
        self.limit = None
        self.reason = "midnight"

    def advance_minutes(self, n):
        self.advanced.append(n)
        self.t_minutes += n
        h, m = divmod(360 + self.t_minutes, 60)
        self.watch = f"{h % 12 or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"
        if self.limit is not None and self.t_minutes >= self.limit:
            return self.reason
        return None

    def sanity_level(self):
        return self.t_level

    def snapshot(self):
        s = super().snapshot()
        s.pop("insanity", None)
        s.pop("insanity_word", None)
        s.update(sanity=self.t_sanity, sanity_word=sanity_word(self.t_sanity), hp_cap=self.t_cap,
                 cap_reason=self.t_reason, minutes=self.t_minutes)
        return s


class Hold(View):
    """An overlay view (draws its own box) that is done after `seconds`."""

    def __init__(self, seconds):
        self.seconds = seconds
        self.t0 = None

    def tick(self, now):
        if self.t0 is None:
            self.t0 = now
        if now - self.t0 >= self.seconds:
            self.done = True


class UITest(unittest.TestCase):
    cols, rows = 120, 34

    def setUp(self):
        self.r, self.w = os.pipe()
        self.out = io.BytesIO()
        self.term = Terminal(self.cols, self.rows, in_fd=self.r, out=self.out)
        self.state = FakeState()
        self.clock = StepClock()
        with mock.patch.dict(os.environ, {"FI_TEST_FAST": ""}):
            self.ui = TerminalUI(self.term, clock=self.clock)
        self.ui.start(self.state)
        self.ui.set_scene("forest")

    def tearDown(self):
        self.ui.stop()
        os.close(self.r)
        os.close(self.w)
        combat_view.reset()

    def text(self, rect):
        return "\n".join("".join(self.term.get(x, y)[0] for x in range(rect.x, rect.right))
                         for y in range(rect.y, rect.bottom))

    def find(self, rect, needle):
        """(x, y) of the first cell of `needle` inside rect, or None."""
        for y in range(rect.y, rect.bottom):
            line = "".join(self.term.get(x, y)[0] for x in range(rect.x, rect.right))
            i = line.find(needle)
            if i >= 0:
                return rect.x + i, y
        return None

    def assert_clean(self):
        """What TimeUp must leave: no dims, no open box, no fight, nothing frozen."""
        self.assertEqual(self.term._dims, {})
        self.assertIsNone(menus.open_view(self.ui))
        self.assertEqual(self.ui._overlay_view_depth, 0)
        self.assertEqual(self.ui._fade_active, 0)
        self.assertFalse(self.ui.scene_pane.frozen)
        self.assertFalse(combat_view._state.active)
        self.assertTrue(self.ui._inventory_enabled)


# ---------------------------------------------------------------------------------------
# 1. The live clock
# ---------------------------------------------------------------------------------------
class TestLiveClock(UITest):
    def test_whole_steps_and_the_remainder_carries_over(self):
        # one in-game minute per tui.LIVE_MINUTE (0.5) real seconds
        ui = self.ui
        self.assertEqual(tui.LIVE_MINUTE, 0.5)
        f1 = tui._Frame(ui, Hold(9), live=True)
        self.assertIsNone(ui._advance_clock(f1, 10.0))          # the first frame only starts it
        ui._advance_clock(f1, 11.25)                            # 1.25 s = 2 minutes + 0.25
        self.assertEqual(self.state.advanced, [1, 1])
        self.assertAlmostEqual(ui._clock_carry, 0.25)
        f2 = tui._Frame(ui, Hold(9), live=True)                 # time between views doesn't count
        ui._advance_clock(f2, 100.0)
        ui._advance_clock(f2, 100.2)                            # 0.25 + 0.2 = 0.45
        self.assertEqual(len(self.state.advanced), 2)
        ui._advance_clock(f2, 100.4)                            # 0.45 + 0.2 = 0.65
        self.assertEqual(len(self.state.advanced), 3)
        self.assertAlmostEqual(ui._clock_carry, 0.15)

    def test_runs_inside_an_overlay_view(self):
        self.ui.run(Hold(3.0))                                  # 3.0 / 0.5 = 6 minutes
        self.assertIn(len(self.state.advanced), (5, 6))
        self.assertTrue(all(n == 1 for n in self.state.advanced))

    def test_watch_updates_live(self):
        self.ui.run(Hold(2.6))
        self.ui._render()
        self.assertIn(self.state.watch, self.text(self.ui.layout.status))
        self.assertNotEqual(self.state.watch, "6:00 AM")

    def test_never_during_story_lines_dots_fades_death_or_day_reset(self):
        ui = self.ui
        ui.story("A long story line that waits a while in auto mode.", 4)
        ui.timed_line("timed", 1.5)
        ui.dots(3, 1.0)
        ui.wait(2.0)
        ui.fade(ui._right, 1.0, 0.0, duration=1.5)
        ui.fade(ui._right, 0.0, 1.0, duration=1.5)
        ui.close_menu(fade=True)
        ui.death()
        ui.set_scene("beach")
        ui.day_reset("12:00 AM", "6:00 AM", "3/14/22")
        self.assertEqual(self.state.advanced, [])

    def test_never_during_rest(self):
        with mock.patch.object(menus, "rest", lambda ui, healed: ui.run(Hold(3.0))):
            self.ui.rest(4)
        self.assertEqual(self.state.advanced, [])

    def test_never_with_fi_test_fast(self):
        with mock.patch.dict(os.environ, {"FI_TEST_FAST": "1"}):
            ui = TerminalUI(self.term)
        ui.start(self.state)
        ui.run(Hold(5.0))
        self.assertEqual(self.state.advanced, [])

    def test_without_advance_minutes_nothing_happens(self):
        state = GameState()                     # before T11: no advance_minutes
        self.ui.state = state
        self.ui.run(Hold(2.5))
        self.assertLess(self.ui._clock_carry, 1.0)


# ---------------------------------------------------------------------------------------
# 2. TimeUp leaves nothing behind
# ---------------------------------------------------------------------------------------
class TestTimeUp(UITest):
    def setUp(self):
        super().setUp()
        self.state.limit = 1

    def check(self, call, reason="midnight"):
        self.state.reason = reason
        with self.assertRaises(time_up_class()) as cm:
            call()
        self.assertEqual(cm.exception.reason, reason)
        self.assert_clean()

    def test_from_a_menu(self):
        self.check(lambda: self.ui.menu("Actions", ["Rest", "Hunt"], None, "What now?"))

    def test_from_a_story_choice_and_after_an_open_menu(self):
        self.state.limit = None
        menus.set_open(self.ui, menus.MenuView(self.ui, "Old", ["A"]))
        self.state.limit = 0
        self.check(lambda: self.ui.choose("Which way?", ["Left", "Right"]), "starved")

    def test_from_the_hunt(self):
        self.check(lambda: self.ui.hunt("hunt", "deer", 30.0, (0.25, 0.75)))
        self.assertNotIn("flush", vars(self.term))          # the flush hook is gone

    def test_from_the_hunt_result(self):
        self.check(lambda: self.ui.hunt_result("You caught a deer."))

    def test_from_combat(self):
        self.state.limit = None
        self.ui.combat_begin("wolf", 7, 7, 20, 20, {"temperament": "Erratic", "attack": 2,
                                                     "armor": 0, "heal": 0})
        self.assertTrue(self.ui.scene_pane.frozen)
        self.state.limit = 0
        self.check(lambda: self.ui.combat_choose(True), "starved")
        self.ui._render()
        self.assertIn("Health", self.text(self.ui.layout.status))     # the normal status is back

    def test_from_a_combat_event(self):
        self.state.limit = None
        self.ui.combat_begin("bear", 16, 16, 20, 20)
        self.state.limit = 0
        self.check(lambda: [self.ui.combat_event("enemy", "heal", 1, 16) for _ in range(5)])

    def test_the_next_call_works_normally(self):
        self.check(lambda: self.ui.menu("Actions", ["Rest"]))
        self.state.limit = None
        self.ui.death()
        self.ui.set_scene("beach")
        self.assertEqual(self.term._dims, {})


# ---------------------------------------------------------------------------------------
# 3. The status box
# ---------------------------------------------------------------------------------------
class TestStatusBox(UITest):
    def test_cap_tag_and_sanity_row(self):
        s = self.state
        s.hp, s.t_cap, s.t_reason, s.hunger, s.t_sanity = 12.5, 14, "Starving", 16, 8
        self.ui._render()
        st = self.ui.layout.status
        text = self.text(st)
        for part in ("HP 12.5/20 -6 [Starving]", "Starving (16)", "Sanity", "Unstable (8)"):
            self.assertIn(part, text)
        self.assertNotIn("Insanity", text)
        # T12c: the "-6" and the tag are red, the HP numbers are not
        x, y = self.find(st, "-6 [Starving]")
        for i in range(len("-6 [Starving]")):
            if self.term.get(x + i, y)[0] != " ":
                self.assertEqual(self.term.get(x + i, y)[1], BAD)
        hx, hy = self.find(st, "HP 12.5/20")
        self.assertEqual((y, x), (hy, hx + len("HP 12.5/20 ")))

    def test_hungry_and_no_cap(self):
        s = self.state
        s.hp, s.t_cap, s.t_reason = 17, 17, "Hungry"
        self.ui._render()
        self.assertIn("Healthy  HP 17/20 -3 [Hungry]", self.text(self.ui.layout.status))
        s.t_cap, s.t_reason = 20, None
        self.ui._render()
        text = self.text(self.ui.layout.status)
        self.assertIn("Healthy  HP 17/20", text)
        head = text.split("Hunger")[0]
        self.assertNotIn("[", head)
        self.assertNotIn("-", head.split("HP")[1])

    def test_hp_pieces(self):
        self.assertEqual(hp_pieces({"hp": 17, "max_hp": 20, "hp_cap": 17, "cap_reason": "Hungry"}),
                         [("HP 17", "hp"), ("/20", "hp_max"), (" -3", "hp_cap"), (" [Hungry]", "tag")])
        self.assertEqual(hp_pieces({"hp": 12, "max_hp": 20, "hp_cap": 14, "cap_reason": "Starving"}),
                         [("HP 12", "hp"), ("/20", "hp_max"), (" -6", "hp_cap"), (" [Starving]", "tag")])
        self.assertEqual(hp_pieces({"hp": 17, "max_hp": 20, "hp_cap": 20, "cap_reason": None}),
                         [("HP 17", "hp"), ("/20", "hp_max")])
        self.assertEqual(hp_pieces({"hp": 17, "max_hp": 20}), [("HP 17", "hp"), ("/20", "hp_max")])

    def test_longest_health_row_fits_beside_the_right_column(self):
        snap = {"health_word": "Unhealthy", "hp": 9.25, "max_hp": 20, "hp_cap": 14,
                "cap_reason": "Starving"}
        pieces = health_segments(snap, 30)
        self.assertLessEqual(sum(len(t) for t, _ in pieces), 30)
        self.assertEqual("".join(t for t, _ in pieces), "HP 9.25/20 -6 [Starving]")   # word dropped
        roomy = health_segments(snap, 40)
        self.assertEqual("".join(t for t, _ in roomy), "Unhealthy  HP 9.25/20 -6 [Starving]")

    def test_longest_health_row_at_120x34(self):
        s = self.state
        s.hp, s.t_cap, s.t_reason, s.hunger = 13.75, 14, "Starving", 19
        self.ui._render()
        st = self.ui.layout.status
        x, y = self.find(st, "HP 13.75/20 -6 [Starving]")
        ax, ay = self.find(st, "Attack")
        self.assertEqual(y, ay)
        self.assertLess(x + len("HP 13.75/20 -6 [Starving]"), ax)   # a gap before Attack

    def test_hp_flash_moves_the_max_too(self):
        self.ui._render()
        self.state.hp = 15
        self.ui._render()
        st = self.ui.layout.status
        x, y = self.find(st, "HP 15/20")
        self.assertEqual(self.term.get(x + 3, y)[1], BAD)
        self.assertEqual(self.term.get(x + len("HP 15/"), y)[1], BAD)

    def test_sanity_falls_back_to_insanity_before_t11(self):
        def old_snapshot():   # a pre-T11 snapshot: insanity only, no sanity keys
            s = dict(GameState().snapshot(), insanity=12)
            s.pop("sanity", None)
            s.pop("sanity_word", None)
            return s
        pane = ScenePane(snapshot=old_snapshot)
        lay = Layout(120, 34)
        pane.set_rects(lay.art, lay.status, lay.overlay)
        term = Terminal(120, 34, out=io.BytesIO())
        pane.draw(term, 0.0)
        text = "\n".join("".join(term.get(x, y)[0] for x in range(lay.status.x, lay.status.right))
                         for y in range(lay.status.y, lay.status.bottom))
        self.assertIn("Sanity  Unstable (8)", text)


# ---------------------------------------------------------------------------------------
# 4. The split combat panel
# ---------------------------------------------------------------------------------------
INFO = {"temperament": "Aggressive", "attack": 2, "armor": 0, "heal": 1}


class TestEnemyPanel(UITest):
    def panel(self):
        self.ui._render()
        return self.text(self.ui.layout.status)

    def halves(self):
        st = self.ui.layout.status
        lw = (st.w + 1) // 2
        left = Rect(st.x, st.y, lw, st.h)
        right = Rect(st.x + lw - 1, st.y, st.w - lw + 1, st.h)
        return left, right

    def test_content(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20, INFO)
        left, right = self.halves()
        self.ui._render()
        r = self.text(right)
        for part in ("Wolf", "Temperament Aggressive", "HP 7/7", "Attack 2", "Armor 0",
                     "Heal 1", "Focus +0"):
            self.assertIn(part, r)
        self.assertNotIn("Block", r)
        lt = self.text(left)
        self.assertIn("Combat stats", lt)
        self.assertIn("Attack", lt)
        # one box split by a shared border
        st = self.ui.layout.status
        self.assertEqual(self.term.get(right.x, st.y)[0], "┬")
        self.assertEqual(self.term.get(right.x, st.bottom - 1)[0], "┴")
        self.assertEqual(self.term.get(st.right - 1, st.y + 3)[0], "│")

    def test_value_colors(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20, INFO)
        self.ui.combat_event("enemy", "focus_on", 3)
        self.ui.combat_event("enemy", "block_on", 2)
        _, right = self.halves()
        self.ui._render()
        colors = {}
        for label in ("Attack ", "Heal ", "Focus ", "Block "):
            x, y = self.find(right, label)
            colors[label.strip()] = self.term.get(x + len(label), y)[1]
        from ui.scene_pane import VALUE_COLORS
        self.assertEqual(colors, {"Attack": VALUE_COLORS["attack"], "Heal": VALUE_COLORS["heal"],
                                  "Focus": VALUE_COLORS["focus"], "Block": VALUE_COLORS["block"]})

    def test_live_updates(self):
        ui = self.ui
        ui.combat_begin("Guardian Beast", 100, 100, 20, 20,
                        {"temperament": "Strong Willed", "attack": 8, "armor": 1, "heal": 5})
        _, right = self.halves()
        ui.combat_event("enemy", "focus_on", 5)
        ui.combat_event("enemy", "focus_on", 10)       # the stacked total
        self.panel()
        self.assertIn("Focus +10", self.text(right))
        ui.combat_event("enemy", "block_on", 3)
        self.assertIn("Block 3", self.panel())
        ui.combat_event("enemy", "damage", 32, 68)
        self.assertIn("HP 68/100", self.panel())
        ui.combat_event("enemy", "temperament", info="Defensive")
        text = self.panel()
        self.assertIn("Defensive", text)
        self.assertNotIn("Strong Willed", text)
        ui.combat_event("enemy", "block_off")
        ui.combat_event("enemy", "focus_off")
        text = self.panel()
        self.assertNotIn("Block", self.text(right))
        self.assertIn("Focus +0", text)

    def test_temperament_change_is_highlighted_for_a_moment(self):
        ui = self.ui
        ui.combat_begin("Guardian Beast", 100, 100, 20, 20, dict(INFO, temperament="Strong Willed"))
        _, right = self.halves()
        ui.combat_event("enemy", "temperament", info="Serene")
        ui._render()
        x, y = self.find(right, "Serene")
        changed = combat_view._state.temperament_at
        self.assertIsNotNone(changed)
        info = combat_view.enemy_panel()
        from ui.scene_pane import draw_enemy_stats
        draw_enemy_stats(self.term, right, info, changed + 0.1)
        self.assertEqual(self.term.get(x, y)[2], HOVER_BG)
        draw_enemy_stats(self.term, right, info, changed + 5.0)
        self.assertNotEqual(self.term.get(x, y)[2], HOVER_BG)

    def test_hp_lands_with_the_hit(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20, INFO)
        st = combat_view._state
        t = self.clock.now + 10
        st.foe.set_hp(3, t + combat_view.SLIDE_OUT)      # as event() does for a damage event
        self.assertEqual(combat_view.enemy_panel(now=t)["hp"], 7)
        self.assertEqual(combat_view.enemy_panel(now=t + 1.0)["hp"], 3)

    def test_without_enemy_info_numbers_come_from_the_enemy_table(self):
        self.ui.combat_begin("bear", 16, 16, 20, 20)
        _, right = self.halves()
        self.ui._render()
        r = self.text(right)
        e = game.mechanics.ENEMIES["bear"]
        self.assertIn(f"Attack {combat_view.fmt_num(e.atk)}", r)
        self.assertNotIn("Temperament", r)

    def test_starving_tag_on_the_player_side(self):
        def stats(state):
            return {"attack": 7.0, "block": 2.0, "heal": 1.0, "focus": 2.0, "armor": 0.0,
                    "penalty": "Starving",
                    "gear": [{"slot": "Weapon", "name": "Stone Spear", "effect": "8 attack"}]}
        with mock.patch.object(game.mechanics, "combat_stats", stats):
            self.ui.combat_begin("wolf", 7, 7, 20, 20, INFO)
            left, _ = self.halves()
            self.ui._render()
            x, y = self.find(left, "[Starving]")
            self.assertEqual(y, left.y)                          # in the title border
            self.assertEqual(self.term.get(x, y)[1], BAD)
            self.assertIn("Attack 7", self.text(left))

    def test_fits_at_120x34_with_the_longest_content(self):
        gear = [{"slot": "Weapon", "name": "Magic Spear", "effect": "8 attack, +5 focus"},
                {"slot": "Armor", "name": "Chain Mail Armor", "effect": "3 armor"},
                {"slot": "Shield", "name": "Shield", "effect": "+3 block"}]

        def stats(state):
            return {"attack": 12.5, "block": 5.0, "heal": 5.0, "focus": 5.0, "armor": 3.0,
                    "penalty": "Starving", "gear": gear}
        with mock.patch.object(game.mechanics, "combat_stats", stats):
            self.ui.combat_begin("Guardian Beast", 100, 100, 20, 20,
                                 {"temperament": "Strong Willed", "attack": 8, "armor": 1, "heal": 5})
            self.ui.combat_event("enemy", "focus_on", 16)
            self.ui.combat_event("enemy", "block_on", 3)
            left, right = self.halves()
            self.ui._render()
            lt, rt = self.text(left), self.text(right)
        for part in ("Weapon: Magic Spear", "Armor: Chain Mail Armor", "Shield: Shield",
                     "Attack 12.5", "Block 5", "Heal 5", "Focus +5", "Armor 3"):
            self.assertIn(part, lt)
        for part in ("Strong Willed", "HP 100/100", "Attack 8", "Armor 1", "Heal 5",
                     "Focus +16", "Block 3"):
            self.assertIn(part, rt)

    def test_flow_stats_abbreviates_only_when_needed(self):
        items = [("attack", "Attack", "12.5"), ("block", "Block", "5"), ("heal", "Heal", "5"),
                 ("focus", "Focus", "+16"), ("armor", "Armor", "3")]
        rows = flow_stats(items, 26, 2)
        self.assertEqual(len(rows), 2)
        self.assertEqual([lab for _k, lab, _v in rows[0]], ["Attack", "Block"])   # 28 > 26 with Heal
        rows = flow_stats(items, 26, 1)
        self.assertEqual([lab for r in rows for _k, lab, _v in r][0], "Atk")
        wide = flow_stats(items, 60, 1)
        self.assertEqual(len(wide), 1)
        self.assertEqual(wide[0][0][1], "Attack")

    def test_enemy_rows(self):
        head, items = enemy_panel_rows({"name": "fox", "hp": 5, "max_hp": 5, "attack": 1,
                                        "armor": 0, "heal": None, "focus": 0, "block": None})
        self.assertEqual(head, [("HP", "5/5")])
        self.assertEqual(items, [("attack", "Attack", "1"), ("armor", "Armor", "0"),
                                 ("focus", "Focus", "+0")])


class TestEnemyStreak(UITest):
    """T12b: combat_event("enemy", "streak", amount, info=kind)."""

    INFO = {"temperament": "Aggressive", "attack": 2, "armor": 0, "heal": 1, "block": 2}

    def right(self):
        st = self.ui.layout.status
        lw = (st.w + 1) // 2
        return Rect(st.x + lw - 1, st.y, st.w - lw + 1, st.h)

    def panel(self):
        self.ui._render()
        return self.text(self.right())

    def mark_color(self, needle):
        """The color of the ▲ at the end of `needle` in the enemy panel."""
        self.ui._render()
        x, y = self.find(self.right(), needle)
        cell = self.term.get(x + len(needle) - 1, y)
        self.assertEqual(cell[0], "▲")
        return cell[1]

    def test_attack_streak_shows_the_value_and_a_mark_in_its_color(self):
        from ui.scene_pane import VALUE_COLORS
        self.ui.combat_begin("goblin", 10, 10, 20, 20, self.INFO)
        self.assertNotIn("▲", self.panel())
        self.ui.combat_event("enemy", "streak", 3, info="attack")
        self.assertIn("Attack 3▲", self.panel())
        self.assertEqual(self.mark_color("Attack 3▲"), VALUE_COLORS["attack"])
        self.ui.combat_event("enemy", "streak", 4, info="attack")
        self.assertIn("Attack 4▲", self.panel())

    def test_back_to_base_removes_the_mark(self):
        self.ui.combat_begin("goblin", 10, 10, 20, 20, self.INFO)
        self.ui.combat_event("enemy", "streak", 4, info="attack")
        self.ui.combat_event("enemy", "streak", 2, info="attack")
        text = self.panel()
        self.assertIn("Attack 2", text)
        self.assertNotIn("▲", text)

    def test_heal_streak(self):
        from ui.scene_pane import VALUE_COLORS
        self.ui.combat_begin("goblin", 10, 10, 20, 20, self.INFO)
        self.ui.combat_event("enemy", "streak", 3, info="heal")
        self.assertIn("Heal 3▲", self.panel())
        self.assertEqual(self.mark_color("Heal 3▲"), VALUE_COLORS["heal"])
        self.assertNotIn("Attack 2▲", self.panel())

    def test_block_streak_shows_only_while_block_is_up(self):
        from ui.scene_pane import VALUE_COLORS
        self.ui.combat_begin("goblin", 10, 10, 20, 20, self.INFO)
        self.ui.combat_event("enemy", "streak", 3, info="block")
        self.assertNotIn("Block", self.panel())
        self.ui.combat_event("enemy", "block_on", 3)
        self.assertIn("Block 3▲", self.panel())
        self.assertEqual(self.mark_color("Block 3▲"), VALUE_COLORS["block"])
        self.ui.combat_event("enemy", "streak", 2, info="block")
        text = self.panel()
        self.assertIn("Block 2", text)
        self.assertNotIn("▲", text)
        self.ui.combat_event("enemy", "block_off")
        self.assertNotIn("Block", self.panel())

    def test_block_base_is_the_first_block_without_enemy_info(self):
        info = dict(self.INFO)
        del info["block"]
        self.ui.combat_begin("tribesman", 15, 15, 20, 20, info)
        self.ui.combat_event("enemy", "block_on", 2)
        self.assertNotIn("▲", self.panel())          # no streak yet: no mark
        self.ui.combat_event("enemy", "streak", 3, info="block")
        self.assertIn("Block 3▲", self.panel())

    def test_no_mark_without_a_streak_event(self):
        self.ui.combat_begin("goblin", 10, 10, 20, 20, dict(self.INFO, block=1))
        self.ui.combat_event("enemy", "block_on", 2)    # above the base, but no streak
        self.assertNotIn("▲", self.panel())

    def test_ignored_for_the_player_and_unknown_kinds(self):
        self.ui.combat_begin("goblin", 10, 10, 20, 20, self.INFO)
        self.ui.combat_event("player", "streak", 9, info="attack")
        self.ui.combat_event("enemy", "streak", 9, info="focus")
        text = self.panel()
        self.assertNotIn("▲", text)
        self.assertNotIn("9", text)

    def test_streak_is_not_animated_in_the_box(self):
        self.ui.combat_begin("goblin", 10, 10, 20, 20, self.INFO)
        st = combat_view._state
        self.ui.combat_event("enemy", "streak", 3, info="attack")
        self.assertIsNone(st.slide)
        self.assertEqual(st.foe.floats, [])
        self.assertIsNone(st.foe.flash)

    def test_everything_raised_still_fits_at_120x34(self):
        self.ui.combat_begin("Guardian Beast", 100, 100, 20, 20,
                             {"temperament": "Strong Willed", "attack": 8, "armor": 1, "heal": 5,
                              "block": 3})
        ui = self.ui
        ui.combat_event("enemy", "focus_on", 16)
        ui.combat_event("enemy", "block_on", 3)
        ui.combat_event("enemy", "streak", 11, info="attack")
        ui.combat_event("enemy", "streak", 8, info="heal")
        ui.combat_event("enemy", "streak", 6, info="block")
        text = self.panel()
        for part in ("Strong Willed", "HP 100/100", "Attack 11▲", "Armor 1", "Heal 8▲",
                     "Focus +16", "Block 6▲"):
            self.assertIn(part, text)
        r = self.right()
        for y in range(r.y + 1, r.bottom - 1):              # borders intact
            self.assertEqual(self.term.get(r.right - 1, y)[0], "│")
            self.assertEqual(self.term.get(r.x, y)[0], "│")

    def test_panel_rows(self):
        head, items = enemy_panel_rows({"hp": 5, "max_hp": 5, "attack": 3, "attack_up": True,
                                        "armor": 0, "heal": 1, "heal_up": False, "focus": 0,
                                        "block": 2, "block_up": True})
        self.assertEqual(items, [("attack", "Attack", "3▲"), ("armor", "Armor", "0"),
                                 ("heal", "Heal", "1"), ("focus", "Focus", "+0"),
                                 ("block", "Block", "2▲")])


def bar_left_of(test, needle):
    """The HP bar's cells [(char, fg)] just left of its "hp/max" numbers in the overlay."""
    x, y = test.find(test.ui.layout.overlay, needle)
    cells = []
    bx = x - 2
    while test.term.get(bx, y)[0] in "█░":
        cells.insert(0, test.term.get(bx, y)[:2])
        bx -= 1
    return cells


class TestHpCapInCombat(UITest):
    """T12c: the player's HP bar spans 20 with the capped part dark grey; the player's
    half of the combat panel has the status box's HP row."""

    INFO = {"temperament": "Aggressive", "attack": 2, "armor": 0, "heal": 0}

    def begin(self, hp, cap, reason, player_max=20):
        self.state.hp, self.state.t_cap, self.state.t_reason = hp, cap, reason
        self.ui.combat_begin("wolf", 7, 7, hp, player_max, self.INFO)
        self.ui._render()

    def left_half(self):
        st = self.ui.layout.status
        return Rect(st.x, st.y, (st.w + 1) // 2, st.h)

    def test_capped_cells(self):
        self.assertEqual(combat_view.capped_cells(17, 20, 14), 2)
        self.assertEqual(combat_view.capped_cells(14, 20, 14), 4)
        self.assertEqual(combat_view.capped_cells(20, 20, 14), 0)
        self.assertEqual(combat_view.capped_cells(None, 20, 14), 0)
        self.assertEqual(combat_view.capped_cells(19.9, 20, 14), 1)     # any cap shows
        self.assertEqual(combat_view.capped_cells(14, 20, 20), 6)       # 1 cell per HP
        self.assertEqual(combat_view.capped_cells(17, 20, 20), 3)

    def test_hungry_bar(self):
        self.begin(17, 17, "Hungry")
        cells = bar_left_of(self, "17/20")
        w = len(cells)
        capped = combat_view.capped_cells(17, 20, w)
        self.assertGreater(capped, 0)
        self.assertEqual(cells[-capped:], [("█", combat_view.CAP_COLOR)] * capped)
        self.assertEqual(cells[0], ("█", combat_view.GOOD))
        self.assertNotIn(("█", combat_view.CAP_COLOR), cells[:-capped])

    def test_starving_bar_below_the_cap(self):
        self.begin(12, 14, "Starving")
        cells = bar_left_of(self, "12/20")
        w = len(cells)
        capped = combat_view.capped_cells(14, 20, w)
        self.assertEqual(capped, w - round(14 / 20 * w))
        self.assertEqual(cells[-capped:], [("█", combat_view.CAP_COLOR)] * capped)
        self.assertIn(("░", DIM), cells)                      # 12 of the 14 allowed
        filled = sum(1 for c in cells if c == ("█", combat_view.GOOD))
        self.assertEqual(filled, round(12 / 20 * w))

    def test_no_cap_no_grey(self):
        self.begin(20, 20, None)
        cells = bar_left_of(self, "20/20")
        self.assertNotIn(("█", combat_view.CAP_COLOR), cells)
        self.assertIn("HP 20/20", self.text(self.left_half()))
        self.assertNotIn("[", self.text(self.left_half()).split("\n")[1])

    def test_full_width_even_if_player_max_is_the_cap(self):
        self.begin(17, 17, "Hungry", player_max=17)
        self.assertIsNotNone(self.find(self.ui.layout.overlay, "17/20"))
        self.assertIsNone(self.find(self.ui.layout.overlay, "17/17"))

    def test_player_panel_hp_row(self):
        self.begin(12, 14, "Starving")
        half = self.left_half()
        text = self.text(half)
        self.assertIn("HP 12/20 -6 [Starving]", text)
        x, y = self.find(half, "-6 [Starving]")
        self.assertEqual(y, half.y + 1)                       # the panel's first row
        self.assertEqual(self.term.get(x, y)[1], BAD)
        self.assertEqual(self.term.get(x + 4, y)[1], BAD)
        hx, _ = self.find(half, "HP 12/20")
        self.assertEqual(self.term.get(hx, y)[1], TEXT)

    def test_cap_drop_during_the_fight(self):
        self.begin(17, 17, "Hungry")
        self.state.t_cap, self.state.t_reason = 14, "Starving"
        self.ui._render()
        self.assertIsNotNone(self.find(self.ui.layout.overlay, "14/20"))   # HP never above the cap
        self.assertIn("HP 14/20 -6 [Starving]", self.text(self.left_half()))

    def test_heal_up_to_the_cap(self):
        self.begin(12, 17, "Hungry")
        self.ui.combat_event("player", "heal", 5, 17)
        self.ui._render()
        cells = bar_left_of(self, "17/20")
        capped = combat_view.capped_cells(17, 20, len(cells))
        self.assertEqual(cells[:len(cells) - capped],
                         [("█", combat_view.GOOD)] * (len(cells) - capped))

    def test_everything_fits_at_120x34_with_magic_gear(self):
        s = self.state
        s.weapon, s.weapon_dmg = "Magic Spear", 8
        s.armor_name, s.armor = "Magic Tunic", 5
        s.inventory = s.inventory + ("Shield",)
        self.begin(12.5, 14, "Starving")
        text = self.text(self.left_half())
        for part in ("HP 12.5/20 -6 [Starving]", "Magic Spear", "Magic Tunic", "Shield",
                     "Attack 8", "Focus +5", "Armor 5"):
            self.assertIn(part, text)


class TestBossPhaseBar(UITest):
    """T12c: the boss's HP bar and temperament follow its phase."""

    BOSS = {"temperament": "Strong Willed", "attack": 8, "armor": 1, "heal": 5, "block": 2,
            "boss": True}

    def right_half(self):
        st = self.ui.layout.status
        lw = (st.w + 1) // 2
        return Rect(st.x + lw - 1, st.y, st.w - lw + 1, st.h)

    def bar_color(self, needle):
        cells = bar_left_of(self, needle)
        return cells[-1][1]        # Extended: the enemy's bar is filled from the right

    def temperament_color(self, name):
        x, y = self.find(self.right_half(), name)
        return self.term.get(x, y)[1]

    def test_every_phase_and_back_up(self):
        from ui.term import BLOCK, FOCUS, GOOD
        ui = self.ui
        ui.combat_begin("Guardian Beast", 100, 100, 20, 20, self.BOSS)
        ui._render()
        self.assertEqual(self.bar_color("100/100"), FOCUS)
        self.assertIn("Temperament: Strong Willed", self.text(self.right_half()))
        self.assertEqual(self.temperament_color("Strong Willed"), FOCUS)
        steps = [(60, "Defensive", BLOCK), (30, "Aggressive", BAD), (15, "Serene", GOOD)]
        hp = 100
        for new_hp, phase, color in steps:
            ui.combat_event("enemy", "damage", hp - new_hp, new_hp)
            ui.combat_event("enemy", "temperament", info=phase)
            hp = new_hp
            ui._render()
            self.assertEqual(self.bar_color(f"{new_hp}/100"), color, phase)
            self.assertIn("Temperament: " + phase, self.text(self.right_half()))
            self.assertEqual(self.temperament_color(phase), color)
        # a heal back up into the Aggressive phase
        ui.combat_event("enemy", "heal", 5, 20)
        ui.combat_event("enemy", "temperament", info="Aggressive")
        ui._render()
        self.assertEqual(self.bar_color("20/100"), BAD)
        self.assertIn("Temperament: Aggressive", self.text(self.right_half()))

    def test_serene_is_green_even_below_20_percent(self):
        from ui.term import GOOD
        info = dict(self.BOSS, temperament="Serene")
        self.ui.combat_begin("Guardian Beast", 10, 100, 20, 20, info)
        self.ui._render()
        self.assertEqual(self.bar_color("10/100"), GOOD)
        x, y = self.find(self.right_half(), "10/100")
        self.assertEqual(self.term.get(x, y)[1], TEXT)        # no 20% rule in the panel

    def test_normal_enemies_keep_the_20_percent_rule(self):
        from ui.term import GOOD
        info = {"temperament": "Defensive", "attack": 2, "armor": 1, "heal": 1}
        self.ui.combat_begin("goblin", 10, 10, 20, 20, info)
        self.ui._render()
        self.assertEqual(self.bar_color("10/10"), GOOD)
        self.ui.combat_event("enemy", "damage", 8, 2)
        self.ui._render()
        self.assertEqual(self.bar_color("2/10"), BAD)
        text = self.text(self.right_half())
        self.assertIn("Temperament Defensive", text)
        self.assertNotIn("Temperament:", text)

    def test_bars_drain_away_from_each_other(self):
        # Extended: the player's bar empties toward the left, the enemy's toward the right
        info = {"temperament": "Defensive", "attack": 2, "armor": 1, "heal": 1}
        self.state.hp = 10
        self.ui.combat_begin("goblin", 10, 10, 10, 20, info)
        self.ui.combat_event("enemy", "damage", 5, 5)
        self.ui._render()
        player = "".join(ch for ch, _fg in bar_left_of(self, "10/20"))
        enemy = "".join(ch for ch, _fg in bar_left_of(self, "5/10"))
        self.assertRegex(player, r"^█+░+$")
        self.assertRegex(enemy, r"^░+█+$")

    def test_boss_flag_only_from_enemy_info(self):
        info = dict(self.BOSS)
        del info["boss"]
        self.ui.combat_begin("Guardian Beast", 15, 100, 20, 20, info)
        self.ui._render()
        self.assertEqual(self.bar_color("15/100"), BAD)       # the 20% rule


# ---------------------------------------------------------------------------------------
# 5. Misses
# ---------------------------------------------------------------------------------------
class TestCombatMiss(UITest):
    def test_attacker_slides_and_a_dim_miss_shows_by_the_target(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20, INFO)
        st = combat_view._state
        self.ui.combat_event("enemy", "miss")
        self.assertEqual(st.slide[0], "player")                 # the attacker slid over
        self.assertEqual(st.foe.hp, 7)
        self.assertIsNone(st.foe.flash)                         # no flash
        f = st.foe.floats[-1]
        self.assertEqual((f.text, f.color), ("miss", DIM))
        self.assertGreaterEqual(f.t0, st.slide[1] + combat_view.SLIDE_OUT)   # lands at the far point
        box = self.ui.overlay_rect()
        term = Terminal(120, 34, out=io.BytesIO())
        lay = combat_view.draw_combat(term, box, f.t0 + combat_view.FLOAT_IN + 0.05, st)
        row = "".join(term.get(x, lay.symbol_y)[0] for x in range(box.x, box.right))
        self.assertIn("miss", row)
        self.assertNotIn("-", row.replace("miss", ""))

    def test_player_miss_on_the_enemy_side(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20, INFO)
        st = combat_view._state
        self.ui.combat_event("player", "miss")
        self.assertEqual(st.slide[0], "enemy")
        self.assertEqual(st.player.hp, 20)
        self.assertEqual(st.player.floats[-1].text, "miss")


BOX = Rect(10, 3, 46, 16)


class FakeClock:
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t


def frame(view, term, clock, t):
    clock.t = t
    view.tick(t)
    if view.done:
        return
    term.clear()
    view.draw(term, BOX, t)
    view.frame_flushed(t)


class TestHuntMiss(unittest.TestCase):
    def letter_at(self, term, view):
        from ui.hunt_view import _Geometry
        geo = _Geometry(BOX)
        return term.get(geo.animal_x, geo.figure_y)[0]

    def round(self, sanity_miss, press_after):
        term = Terminal(80, 30, out=io.BytesIO())
        clock = FakeClock()
        v = HuntView("hunt", "deer", 1.0, (0.25, 0.75), clock=clock, sanity_miss=sanity_miss)
        frame(v, term, clock, 100.0)
        frame(v, term, clock, 101.0)            # the letter appears
        self.assertEqual(self.letter_at(term, v), "D")
        clock.t = 101.0 + press_after
        v.on_event(Key("enter"))
        return v, term, clock

    def test_on_time_press_misses_blinks_and_says_so(self):
        v, term, clock = self.round(True, 0.4)
        self.assertEqual(v.outcome, "missed")
        shown = []
        t = clock.t
        while not v.done:
            frame(v, term, clock, t)
            if not v.done:
                text = "\n".join("".join(term.get(x, y)[0] for x in range(BOX.x, BOX.right))
                                 for y in range(BOX.y, BOX.bottom))
                self.assertIn(MISSED_TEXT, text)
                shown.append(self.letter_at(term, v) == "D")
            t += 0.05
        self.assertEqual(v.result, "missed")
        self.assertTrue(any(shown) and not all(shown))           # it blinks...
        term.clear()
        v.draw(term, BOX, t)                                     # ...and is gone once done
        self.assertNotEqual(self.letter_at(term, v), "D")

    def test_early_and_late_stay_early_and_late(self):
        v, _, _ = self.round(True, 0.1)
        self.assertEqual(v.outcome, "early")
        v, _, _ = self.round(True, 0.9)
        self.assertEqual(v.outcome, "late")

    def test_without_sanity_miss_a_hit_is_a_hit(self):
        v, _, _ = self.round(False, 0.4)
        self.assertEqual(v.outcome, "hit")

    def test_fast_mode(self):
        r, w = os.pipe()
        try:
            term = Terminal(120, 34, in_fd=r, out=io.BytesIO())
            with mock.patch.dict(os.environ, {"FI_TEST_FAST": "1", "FI_TEST_HUNT": "hit"}):
                ui = TerminalUI(term)
                ui.start(GameState())
                self.assertEqual(ui.hunt("hunt", "deer", 1, (0.25, 0.75), sanity_miss=True), "missed")
                self.assertEqual(ui.hunt("hunt", "deer", 1, (0.25, 0.75)), "hit")
            with mock.patch.dict(os.environ, {"FI_TEST_FAST": "1", "FI_TEST_HUNT": "late"}):
                self.assertEqual(ui.hunt("hunt", "deer", 1, (0.25, 0.75), sanity_miss=True), "late")
            ui.stop()
        finally:
            os.close(r)
            os.close(w)


# ---------------------------------------------------------------------------------------
# 6. Sanity blotches
# ---------------------------------------------------------------------------------------
class FakeUI:
    """What SanityBlotches reads from TerminalUI."""

    def __init__(self, level="Sane", rect=Rect(61, 0, 59, 34)):
        self.state = mock.Mock()
        self.state.sanity_level = lambda: self.level
        self.level = level
        self.rect = rect
        self.ok = True

    def _blotches_allowed(self):
        return self.ok

    def _right(self):
        return self.rect


def simulate(ui, blot, until, dt=0.5, t0=0.0, each=None):
    """Steps the layer every dt seconds; returns the burst start times."""
    starts = []
    t = t0
    seen = blot.bursts
    while t <= until:
        blot.step(t, ui.level if ui.ok else None, ui.rect if ui.ok else None, ui.ok)
        if blot.bursts != seen:
            seen = blot.bursts
            starts.append(t)
        if each:
            each(t)
        t += dt
    return starts


class TestBlotchScheduling(unittest.TestCase):
    def test_none_when_sane_or_fraying(self):
        for level in ("Sane", "Fraying"):
            ui = FakeUI(level)
            blot = SanityBlotches(ui)
            simulate(ui, blot, 2000, dt=1.0)
            self.assertEqual(blot.bursts, 0, level)
            self.assertEqual(blot.shown, {})

    def test_unstable_about_every_75_seconds(self):
        ui = FakeUI("Unstable")
        blot = SanityBlotches(ui)
        starts = simulate(ui, blot, 1200, dt=0.5)
        self.assertGreaterEqual(len(starts), 14)
        gaps = [b - a for a, b in zip([0.0] + starts, starts)]
        self.assertTrue(all(67.5 - 1 <= g <= 82.5 + 1 for g in gaps), gaps)    # +-10%
        self.assertGreater(max(gaps) - min(gaps), 3)              # randomized

    def test_fractured_about_every_40_seconds(self):
        ui = FakeUI("Fractured")
        blot = SanityBlotches(ui)
        starts = simulate(ui, blot, 800, dt=0.5)
        gaps = [b - a for a, b in zip([0.0] + starts, starts)]
        self.assertGreaterEqual(len(starts), 17)
        self.assertTrue(all(36 - 1 <= g <= 44 + 1 for g in gaps), gaps)
        self.assertGreater(max(gaps) - min(gaps), 1.5)
        self.assertEqual(SANITY_BLOTCHES["Fractured"].window, 7.0)     # durations unchanged
        self.assertEqual(SANITY_BLOTCHES["Unstable"].window, 4.0)
        self.assertEqual((SANITY_BLOTCHES["Unstable"].cap, SANITY_BLOTCHES["Fractured"].cap),
                         (0.20, 0.60))

    def test_getting_worse_moves_the_next_burst_closer(self):
        ui = FakeUI("Unstable")
        blot = SanityBlotches(ui)
        simulate(ui, blot, 10)
        ui.level = "Fractured"
        starts = simulate(ui, blot, 400, t0=10.5)
        self.assertLessEqual(starts[0], 10.5 + 140 + 1)

    def test_burst_sizes_and_window(self):
        for level, (lo, hi), window in (("Unstable", (1, 3), 4.0), ("Fractured", (3, 5), 7.0)):
            counts = set()
            for seed in range(40):
                bl = plan_burst(level, 59, 34, random.Random(seed))
                counts.add(len(bl))
                self.assertTrue(all(0 <= b.start < b.end <= window for b in bl))
                self.assertEqual(max(b.end for b in bl), window)
                self.assertEqual(min(b.start for b in bl), 0.0)
            self.assertEqual(counts, set(range(lo, hi + 1)), level)

    def test_staggered_timing(self):
        late_start = early_end = 0
        for seed in range(30):
            bl = plan_burst("Fractured", 59, 34, random.Random(seed))
            late_start += sum(1 for b in bl if b.start > 0)
            early_end += sum(1 for b in bl if b.end < 7.0)
            # not all at once: some cells appear later than others
            first = burst_cover(bl, 0.3)
            later = [b for b in bl if b.start > 0.3]
            if later:
                lb = later[0]
                mid = (lb.start + lb.end) / 2
                self.assertFalse(any(burst_cover([lb], 0.3)))
                self.assertTrue(burst_cover([lb], mid))
            self.assertIsInstance(first, dict)
        self.assertGreater(late_start, 30)
        self.assertGreater(early_end, 30)

    def test_coverage_caps(self):
        for level in ("Unstable", "Fractured"):
            cap = SANITY_BLOTCHES[level].cap
            for (w, h) in ((59, 34), (79, 45), (119, 70), (30, 10)):
                for seed in range(15):
                    bl = plan_burst(level, w, h, random.Random(seed))
                    self.assertLessEqual(peak_cover(bl), cap * w * h, (level, w, h, seed))
                    win = SANITY_BLOTCHES[level].window
                    for k in range(int(win * 10) + 1):
                        self.assertLessEqual(len(burst_cover(bl, k / 10)), cap * w * h)

    def test_shown_cells_respect_the_cap_too(self):
        for level in ("Unstable", "Fractured"):
            ui = FakeUI(level)
            levels = {k: BlotchLevel(1.0, 0.0, v.count, v.window, v.cap)
                      for k, v in SANITY_BLOTCHES.items()}
            blot = SanityBlotches(ui, levels)
            simulate(ui, blot, 60, dt=1 / 30)
            self.assertGreater(blot.bursts, 3)
            self.assertGreater(blot.max_cover, 0)
            self.assertLessEqual(blot.max_cover, levels[level].cap * 59 * 34)

    def test_growing_then_shrinking(self):
        bl = plan_burst("Unstable", 59, 34, random.Random(2))
        sizes = [len(burst_cover(bl, k / 10)) for k in range(41)]
        peak = sizes.index(max(sizes))
        self.assertTrue(0 < peak < 40)
        self.assertEqual(sizes[0], 0)
        self.assertEqual(sizes[-1], 0)

    def test_dropped_when_not_allowed_and_a_pause_after(self):
        ui = FakeUI("Fractured")
        levels = {k: BlotchLevel(5.0, 0.0, v.count, v.window, v.cap) for k, v in SANITY_BLOTCHES.items()}
        blot = SanityBlotches(ui, levels)
        simulate(ui, blot, 7.0, dt=0.1)
        self.assertEqual(blot.bursts, 1)
        self.assertTrue(blot.shown)
        ui.ok = False                                   # a fade starts
        simulate(ui, blot, 20.0, dt=0.1, t0=7.1)
        self.assertEqual(blot.shown, {})
        self.assertEqual(blot.bursts, 1)                # none while not allowed
        ui.ok = True
        starts = simulate(ui, blot, 30.0, dt=0.1, t0=20.1)
        self.assertGreaterEqual(starts[0], 20.0 + tui.SANITY_RESUME - 0.05)

    def test_back_to_sane_ends_the_burst(self):
        ui = FakeUI("Fractured")
        levels = {k: BlotchLevel(1.0, 0.0, v.count, v.window, v.cap) for k, v in SANITY_BLOTCHES.items()}
        blot = SanityBlotches(ui, levels)
        simulate(ui, blot, 3.0, dt=0.1)
        self.assertTrue(blot.shown)
        ui.level = "Fraying"
        simulate(ui, blot, 3.2, dt=0.1, t0=3.1)
        self.assertEqual(blot.shown, {})

    def test_own_random_only(self):
        random.seed(9)
        x = random.random()
        random.seed(9)
        ui = FakeUI("Fractured")
        simulate(ui, SanityBlotches(ui, {k: BlotchLevel(1.0, 0.0, v.count, v.window, v.cap)
                                          for k, v in SANITY_BLOTCHES.items()}), 20, dt=0.25)
        self.assertEqual(random.random(), x)


class TestBlotchesOnScreen(UITest):
    def setUp(self):
        super().setUp()
        levels = {k: BlotchLevel(1.0, 0.0, v.count, v.window, v.cap) for k, v in SANITY_BLOTCHES.items()}
        self.ui.blotches = SanityBlotches(self.ui, levels)
        self.state.t_level = "Fractured"

    def grey_cells(self, rect):
        return [(x, y) for y in range(rect.y, rect.bottom) for x in range(rect.x, rect.right)
                if self.term.get(x, y)[0] == " " and self.term.get(x, y)[2] in GREYS - {(0, 0, 0)}]

    def tick(self, seconds, dt=1 / 30):
        sizes = []
        end = self.clock.now + seconds
        while self.clock.now < end:
            self.clock.now += dt
            before = self.term.bytes_sent
            self.ui._render()
            sizes.append(self.term.bytes_sent - before)
        return sizes

    def test_drawn_over_the_right_half_and_any_open_box(self):
        menus.set_open(self.ui, menus.MenuView(self.ui, "Actions", ["Rest", "Hunt", "Manage resources"]))
        self.tick(4.0)
        self.assertGreater(self.ui.blotches.bursts, 0)
        shown = self.ui.blotches.shown
        self.assertTrue(shown)
        right = self.ui._right()
        for (y, x), k in shown.items():
            self.assertEqual(self.term.get(right.x + x, right.y + y), (" ", SANITY_STEPS[k][1],
                                                                      SANITY_STEPS[k][1], 0))
        story = self.ui.layout.story
        self.assertFalse(self.grey_cells(story))          # never on the story side

    def test_frame_size_during_a_burst(self):
        menus.set_open(self.ui, menus.MenuView(self.ui, "Actions", ["Rest", "Hunt", "Manage resources"]))
        sizes = self.tick(9.0)
        self.assertGreater(self.ui.blotches.bursts, 0)
        self.assertLess(max(sizes), 15_000)

    def test_frame_size_on_a_large_window(self):
        r, w = os.pipe()
        try:
            term = Terminal(240, 70, in_fd=r, out=io.BytesIO())
            clock = StepClock(0.0)
            ui = TerminalUI(term, clock=clock)
            ui.blotches = SanityBlotches(ui, {k: BlotchLevel(0.5, 0.0, v.count, v.window, v.cap)
                                              for k, v in SANITY_BLOTCHES.items()})
            clock.step = 0.01
            ui.start(self.state)
            ui.set_scene("volcano")
            clock.step = 0.0
            sizes = []
            for _ in range(30 * 8):
                clock.now += 1 / 30
                before = term.bytes_sent
                ui._render()
                sizes.append(term.bytes_sent - before)
            self.assertGreater(ui.blotches.bursts, 0)
            self.assertLess(max(sizes), 15_000)
            ui.stop()
        finally:
            os.close(r)
            os.close(w)

    def test_none_during_fades_death_or_day_reset(self):
        self.tick(3.0)
        self.assertTrue(self.ui.blotches.shown)
        seen = []
        real = self.ui.blotches.__call__

        def spy(term, now):
            real(term, now)
            if not self.ui._blotches_allowed():
                seen.append(len(self.ui.blotches.shown) + len(self.grey_cells(self.ui._right())
                                                               if self.ui._right_layer is None else []))
        self.ui.blotches = mock.Mock(side_effect=spy)
        self.ui.blotches.shown = {}
        ui = self.ui
        ui.fade(ui._right, 1.0, 0.3, duration=0.4)
        ui.fade(ui._right, 0.3, 1.0, duration=0.4)
        ui.close_menu(fade=True)
        ui.death()
        ui.set_scene("beach")
        ui.day_reset("12:00 AM", "6:00 AM", None)
        self.assertTrue(seen)
        self.assertEqual(sum(seen), 0)

    def test_none_when_sane(self):
        self.state.t_level = "Sane"
        self.tick(6.0)
        self.assertEqual(self.ui.blotches.bursts, 0)
        self.assertFalse(self.grey_cells(self.ui._right()))

    def test_none_in_ending_mode(self):
        self.ui.ending_mode(True)
        self.tick(4.0)
        self.assertEqual(self.ui.blotches.shown, {})


# ---------------------------------------------------------------------------------------
# 7. Glitch lines in the story pane
# ---------------------------------------------------------------------------------------
class TestGlitchLines(unittest.TestCase):
    GLITCH = "#%&@$?!/\\|*=~^"

    def pane_rows(self, text, width=30):
        pane = StoryPane(Rect(1, 0, width, 20))
        pane.add(text, gap=True)
        term = Terminal(width + 2, 20, out=io.BytesIO())
        pane.draw(term)
        drawn = ["".join(term.get(x, y)[0] for x in range(term.cols)) for y in range(20)]
        return [r.text for r in pane.wrapped()], drawn, term

    def test_long_runs_without_spaces_wrap_at_the_width(self):
        text = (self.GLITCH * 6)[:70] + " The w#v%s w&sh ov@r y$ur f!et."
        rows, drawn, term = self.pane_rows(text)
        self.assertTrue(all(len(r) <= 30 for r in rows))
        self.assertEqual("".join(rows).replace(" ", ""), text.replace(" ", ""))
        self.assertTrue(all(term.get(31, y)[0] == " " for y in range(20)))   # nothing past the pane

    def test_backslashes_are_kept(self):
        rows, _, _ = self.pane_rows("a\\b\\\\c")
        self.assertEqual(rows[0], "a\\b\\\\c")

    def test_broken_escape_codes_never_leak(self):
        for text in ("You #[3mremember\x1b[0m dying.",       # ESC replaced
                     "You \x1b%3mremember\x1b[0m dying.",     # "[" replaced
                     "You \x1b@3mremember\x1b[0m dying.",
                     "You \x1b[#mremember\x1b[0m dying.",     # the 3 replaced
                     "You \x1b[3mremember#[0m dying."):
            rows, drawn, term = self.pane_rows(text)
            joined = "".join(rows)
            for bad in ("\x1b", "[3m", "[0m", "3m"):
                self.assertNotIn(bad, joined, text)
            self.assertIn("remember", joined)
            self.assertTrue(all("\x1b" not in line for line in drawn))

    def test_intact_italics_still_work(self):
        pane = StoryPane(Rect(1, 0, 40, 5))
        pane.add("You \x1b[3mremember\x1b[0m dying.")
        row = pane.wrapped()[0]
        self.assertEqual(row.text, "You remember dying.")
        self.assertTrue(row.flags[4] and not row.flags[0])

    def test_control_characters_dropped(self):
        rows, _, _ = self.pane_rows("a\x07b\x00c")
        self.assertEqual(rows[0], "abc")


if __name__ == "__main__":
    unittest.main()
