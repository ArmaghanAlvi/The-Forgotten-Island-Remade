"""Tests for ui.tui.TerminalUI (T4). No TTY needed: the Terminal runs on a pipe
(input) and a BytesIO (output), and the overlay modules are replaced by fakes."""

import io
import os
import sys
import types
import unittest
from unittest import mock

import ui as ui_pkg
from game.state import AUTO_SPEED, GameState
from ui.layout import Layout, Rect
from ui.loop import View
from ui.term import BAD, GOOD, Terminal
from ui.tui import TerminalUI


class StepClock:
    """A clock that moves forward by `step` every time it is read, so fades and
    waits finish at once in tests."""

    def __init__(self, step=0.05):
        self.now = 1000.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


class TuiTestCase(unittest.TestCase):
    cols, rows = 120, 34

    def setUp(self):
        self.r, self.w = os.pipe()
        self.out = io.BytesIO()
        self.term = Terminal(self.cols, self.rows, in_fd=self.r, out=self.out)
        self.clock = StepClock()
        self.state = GameState()
        self.ui = TerminalUI(self.term, clock=self.clock)
        self.ui.start(self.state)

    def tearDown(self):
        self.ui.stop()
        os.close(self.r)
        os.close(self.w)

    def send(self, data: bytes):
        os.write(self.w, data)

    def click(self, x, y):
        self.send(b"\x1b[<0;%d;%dM\x1b[<0;%d;%dm" % (x + 1, y + 1, x + 1, y + 1))

    def screen(self, rect=None):
        t = self.term
        r = rect or Rect(0, 0, t.cols, t.rows)
        return "\n".join("".join(t.get(x, y)[0] for x in range(r.x, r.right))
                         for y in range(r.y, r.bottom))


class TestLifecycleAndLayout(TuiTestCase):
    def test_start_builds_panes_from_the_layout(self):
        ui = self.ui
        self.assertIs(ui.state, self.state)
        self.assertEqual((ui.layout.cols, ui.layout.rows), (120, 34))
        self.assertEqual(ui.story_pane.rect, ui.layout.story)
        self.assertEqual(ui.scene_pane.art, ui.layout.art)
        self.assertEqual(ui.scene_pane.status, ui.layout.status)
        self.assertEqual(ui.overlay_rect(), ui.layout.overlay)
        self.assertEqual(ui.scene_pane.scene, "beach")      # from state.scene
        self.assertGreater(len(self.out.getvalue()), 0)     # a first frame was drawn

    def test_frame_uses_the_layout(self):
        ui = self.ui
        ui.log("hello there")
        lay = ui.layout
        self.assertEqual(self.term.get(lay.story.x, 0)[0], "h")
        self.assertEqual(self.term.get(lay.divider.x, 5)[0], "│")
        self.assertEqual(self.term.get(lay.status.x, lay.status.y)[0], "┌")
        self.assertIn("Status", self.screen(lay.status))

    def test_resize_rebuilds_the_layout(self):
        self.term.resize(160, 40)
        self.ui._render()
        self.assertEqual((self.ui.layout.cols, self.ui.layout.rows), (160, 40))
        self.assertEqual(self.ui.story_pane.rect, Layout(160, 40).story)
        self.assertEqual(self.ui.scene_pane.status, Layout(160, 40).status)

    def test_too_small_has_no_overlay(self):
        self.term.resize(100, 30)
        self.ui._sync_size()
        self.assertTrue(self.ui.layout.too_small)
        self.assertIsNone(self.ui.overlay_rect())

    def test_too_small_pauses_until_big_enough(self):
        self.term.resize(100, 30)
        calls = []

        def read_events(timeout):
            calls.append(timeout)
            if len(calls) == 2:
                self.term.resize(130, 36)
            return []

        start_paused = self.ui._paused_total
        with mock.patch.object(self.term, "read_events", read_events):
            self.ui._render()
        self.assertEqual(len(calls), 2)
        self.assertIn(b"Please make the window larger (need 120", self.out.getvalue())
        self.assertFalse(self.ui.layout.too_small)
        self.assertGreater(self.ui._paused_total, start_paused)
        self.assertIn("Status", self.screen(self.ui.layout.status))

    def test_ending_mode(self):
        ui = self.ui
        ui.ending_mode(True)
        self.assertEqual(ui.layout.story, Rect(1, 0, 118, 34))
        self.assertIsNone(ui.layout.right)
        ui.log("x" * 100)                        # T10: centered (wraps at min(100, w - 4))
        y = len(ui.story_pane.visible_rows()) - 2   # the last row is the gap
        self.assertEqual(self.screen(Rect(1 + 9, y, 100, 1)), "x" * 100)
        self.assertNotIn("Status", self.screen())
        r = ui.overlay_rect()                    # menus still get a centered box
        self.assertEqual((r.w, r.h), (Layout(120, 34).overlay.w, Layout(120, 34).overlay.h))
        ui.ending_mode(False)
        self.assertEqual(ui.layout.story, Layout(120, 34).story)
        self.assertIn("Status", self.screen(ui.layout.status))


class TestStoryCalls(TuiTestCase):
    def test_auto_story_waits_delay_times_auto_speed(self):
        seen = []
        real_run = self.ui.run

        def run(view, discard_input=False):
            seen.append(getattr(view, "seconds", None))
            return real_run(view, discard_input)

        import game.state
        # T10: without game.state.auto_wait (before T9's merge) it is delay * AUTO_SPEED
        with mock.patch.object(self.ui, "run", run), \
                mock.patch.dict(game.state.__dict__):
            game.state.__dict__.pop("auto_wait", None)
            self.ui.story("auto line", 2)
        self.assertAlmostEqual(seen[0], 2 * AUTO_SPEED)
        self.assertEqual(self.ui.story_pane.wrapped()[-2][0], "auto line")

    def test_manual_story_waits_for_enter(self):
        self.state.text_mode = "manual"
        self.send(b"\r")
        self.ui.story("manual line", 5)
        self.assertEqual([r[0] for r in self.ui.story_pane.wrapped()], ["manual line", ""])
        self.assertFalse(self.ui.story_pane.waiting)

    def test_manual_story_click_on_story_pane(self):
        self.state.text_mode = "manual"
        lay = self.ui.layout
        self.click(lay.right.x + 3, 3)          # a click on the art does nothing
        self.click(lay.story.x + 3, 10)
        self.ui.story("clicked", 5)
        self.assertNotIn(b"ENTER", self.out.getvalue())

    def test_inventory_and_wheel_work_while_waiting(self):
        self.state.text_mode = "manual"
        for i in range(60):
            self.ui.story_pane.add(f"line {i}")
        self.send(b"\x1b[<64;5;5M")             # wheel up over the story
        self.send(b"i")                          # opens the inventory
        self.send(b"\r")                         # swallowed by the open panel
        self.send(b"\x1b")                       # Esc closes it
        self.send(b"\r")                         # this one finishes the line
        self.ui.story("waits", 1)
        self.assertFalse(self.ui.scene_pane.inventory_open)
        self.assertEqual(self.ui.story_pane.scroll, 3)

    def test_dots_and_lines(self):
        self.ui.dots(3, 0.01)
        self.ui.timed_line("timed", 0.01)
        self.ui.log("logged")
        self.ui.banner("\n+--+\n|  |\n+--+\n")
        rows = [r[0] for r in self.ui.story_pane.wrapped()]
        # T10: an empty row after each line and after the group of dots, none after banners
        self.assertEqual(rows, [".", ".", ".", "", "timed", "", "logged", "", "+--+", "|  |", "+--+"])
        self.ui.clear_story()
        self.assertEqual(self.ui.story_pane.wrapped(), [])

    def test_wait_continue_button(self):
        self.ui.story_pane.add("before")
        self.send(b"\r")
        self.ui.wait_continue("Onward")
        self.assertIsNone(self.ui.story_pane.continue_group)

    def test_wait_continue_click(self):
        self.ui.story_pane.add("before")
        lay = self.ui.layout
        self.click(lay.story.x + 3, 2)          # the button is right under the line
        self.ui.wait_continue()
        self.assertIn(b"Continue", self.out.getvalue())


class TestInventoryInRun(TuiTestCase):
    def test_i_opens_and_esc_closes_and_keys_are_swallowed(self):
        self.state.text_mode = "manual"
        self.send(b"i")
        self.send(b" ")                          # swallowed: the panel is open
        self.send(b"\x1b[A")                     # (an arrow, also swallowed)
        self.send(b"i")                          # closes it
        self.send(b"\r")                         # finishes the line
        self.ui.story("line", 1)
        self.assertFalse(self.ui.scene_pane.inventory_open)

    def test_view_can_refuse_the_inventory(self):
        class Refuses(View):
            allow_inventory = False

            def on_event(self, ev):
                self.done, self.result = True, ev

        self.send(b"i")
        ev = self.ui.run(Refuses())
        self.assertEqual(ev.name, "i")
        self.assertFalse(self.ui.scene_pane.inventory_open)

    def test_panel_drawn_over_the_overlay_view(self):
        class Box(View):
            def draw(self, term, rect, now):
                term.fill(rect, "#")
                self.done = True

        self.ui.scene_pane.toggle_inventory()
        self.ui.run(Box())
        ov = self.ui.layout.overlay
        self.assertIn("Inventory", self.screen(Rect(ov.x, ov.y, ov.w, 1)))


class TestFlashesInFrames(TuiTestCase):
    def test_changes_flash_on_the_next_frame(self):
        st = self.ui.layout.status
        self.state.hp = 4
        self.state.materials["sticks"] = 2
        self.ui._render()
        fgs = {self.term.get(x, y)[1] for y in range(st.y, st.bottom) for x in range(st.x, st.right)}
        self.assertIn(BAD, fgs)          # hp down
        self.assertIn(GOOD, fgs)         # the Inventory button: a material went up

    def test_freeze_and_unfreeze_through_combat(self):
        calls = []
        fake = types.ModuleType("ui.combat_view")
        fake.begin = lambda ui, *a: calls.append(("begin", a, ui.scene_pane.frozen))
        fake.choose = lambda ui, can_run: "attack"
        fake.event = lambda ui, *a: calls.append(("event", a))
        fake.end = lambda ui, result, message: calls.append(("end", result, message, ui.scene_pane.frozen))
        fake.panel_stats = lambda state: {"attack": 1, "gear": [], "focused": False}
        with mock.patch.dict(sys.modules, {"ui.combat_view": fake}), \
                mock.patch.object(ui_pkg, "combat_view", fake, create=True):
            self.ui.combat_begin("Wolf", 10, 10, 20, 20)
            self.ui._render()           # (the real begin() draws its first frame at once)
            st = self.ui.layout.status
            self.assertNotIn("Health", self.screen(st))     # the Combat stats panel instead (T10)
            self.assertIn("Combat stats", self.screen(st))
            self.state.hp = 11
            self.ui._render()
            self.assertEqual(self.ui.scene_pane.flashes, {})
            self.assertEqual(self.ui.combat_choose(True), "attack")
            self.ui.combat_event("player", "damage", 9, 11)
            self.ui.combat_end("win", "You won.")
        self.assertEqual(calls[0], ("begin", ("Wolf", 10, 10, 20, 20, None), True))
        self.assertEqual(calls[1], ("event", ("player", "damage", 9, 11, None)))
        self.assertEqual(calls[2], ("end", "win", "You won.", True))
        self.assertFalse(self.ui.scene_pane.frozen)
        self.assertEqual(self.ui.scene_pane.flashes["hp"][0], "bad")
        self.assertIn("Health", self.screen(self.ui.layout.status))


class TestDelegation(TuiTestCase):
    def fake_modules(self):
        calls = []
        menus = types.ModuleType("ui.menus")
        menus.choose = lambda ui, *a: calls.append(("choose", a)) or a[1][0]
        menus.menu = lambda ui, *a: calls.append(("menu", a)) or "Rest"
        menus.notice = lambda ui, *a: calls.append(("notice", a))
        menus.close_menu = lambda ui, *a: calls.append(("close_menu", a))
        menus.rest = lambda ui, *a: calls.append(("rest", a))
        hunt = types.ModuleType("ui.hunt_view")
        hunt.hunt = lambda ui, *a, **kw: calls.append(("hunt", a, ui._inventory_enabled)) or "hit"
        hunt.hunt_result = lambda ui, *a: calls.append(("hunt_result", a))
        mods = {"ui.menus": menus, "ui.hunt_view": hunt}
        return calls, mods

    def test_calls_reach_the_overlay_modules(self):
        calls, mods = self.fake_modules()
        with mock.patch.dict(sys.modules, mods), \
                mock.patch.object(ui_pkg, "menus", mods["ui.menus"], create=True), \
                mock.patch.object(ui_pkg, "hunt_view", mods["ui.hunt_view"], create=True):
            ui = self.ui
            self.assertEqual(ui.choose("Which way?", ["Left", "Right"], {"Right": "no"}), "Left")
            self.assertEqual(ui.menu("Actions", ["Rest", "Hunt"], None, "msg"), "Rest")
            ui.notice("Hello", "OK")
            ui.close_menu(False)
            ui.rest(4)
            self.assertEqual(ui.hunt("fish", "salmon", 1.5, (0.25, 0.75)), "hit")
            ui.hunt_result("You caught it.")
        self.assertEqual(calls, [
            ("choose", ("Which way?", ["Left", "Right"], {"Right": "no"})),
            ("menu", ("Actions", ["Rest", "Hunt"], None, "msg")),
            ("notice", ("Hello", "OK")),
            ("close_menu", (False,)),
            ("rest", (4,)),
            ("hunt", ("fish", "salmon", 1.5, (0.25, 0.75)), False),
            ("hunt_result", ("You caught it.",)),
        ])
        self.assertTrue(self.ui._inventory_enabled)

    def test_ui_exposes_what_the_views_need(self):
        for name in ("term", "layout", "run", "wait", "story_pane", "scene_pane", "state"):
            self.assertTrue(hasattr(self.ui, name), name)


class TestDeath(TuiTestCase):
    def test_death_fades_right_half_and_set_scene_brings_it_back(self):
        ui = self.ui
        ui.log("story stays visible")
        right = ui.layout.right
        key = (right.x, right.y, right.w, right.h)
        ui.death()
        self.assertTrue(ui._dark)
        self.assertEqual(self.term._dims.get(key), 0.0)
        self.assertNotIn((ui.layout.story.x, 0, ui.layout.story.w, 34), self.term._dims)
        ui.set_scene("forest")
        self.assertFalse(ui._dark)
        self.assertNotIn(key, self.term._dims)
        self.assertEqual(ui.scene_pane.scene, "forest")

    def test_death_in_ending_mode_does_nothing(self):
        self.ui.ending_mode(True)
        self.ui.death()
        self.assertFalse(self.ui._dark)


if __name__ == "__main__":
    unittest.main()
