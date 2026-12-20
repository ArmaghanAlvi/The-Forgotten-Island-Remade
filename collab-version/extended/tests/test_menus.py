"""Tests for ui.menus: button layout math, disabled options, message wrapping,
and the menu / choose / notice / close_menu / rest sequences on a fake clock."""

import io
import unittest

from game import mechanics
from ui import menus
from ui.layout import Layout, Rect
from ui.loop import Key, Mouse
from ui.menus import MenuView, button_columns, layout_menu
from ui.term import Terminal
from ui.widgets import wrap_text

# Extended: Craft shows one kind of recipe at a time; this is the longest kind's menu
CRAFT = max(([r.label for r in mechanics.recipes_of(k)] + [mechanics.CRAFT_BACK]
             for k in mechanics.CRAFT_KINDS), key=len)
SIZES = [(120, 34), (140, 40), (160, 45), (200, 60), (300, 80)]


class FakeUI:
    """The parts of TerminalUI that ui.menus uses, with a simulated clock.

    script(view, now) returns the events to feed after each frame."""

    def __init__(self, cols=120, rows=34, script=None):
        self.term = Terminal(cols, rows, out=io.BytesIO())
        self.layout = Layout(cols, rows)
        self.now = 100.0
        self.script = script or (lambda view, now: [])
        self.logged = []
        self.frames = 0
        self.dims_seen = []

    def log(self, text):
        self.logged.append(text)

    def run(self, view):
        start = self.now
        while not view.done:
            view.tick(self.now)
            if view.done:
                break
            self.term.clear()
            view.draw(self.term, self.layout.overlay, self.now)
            self.term.flush()
            self.frames += 1
            self.dims_seen.append(dict(self.term._dims))
            for ev in self.script(view, self.now):
                view.on_event(ev)
                if view.done:
                    break
            self.now += 1 / 30
            if self.now - start > 30:
                raise AssertionError("view never finished")
        return view.result

    def row_text(self, y):
        return "".join(self.term.get(x, y)[0] for x in range(self.term.cols))


def press(*names):
    """A script that sends one key per frame to interactive menus."""
    queue = [Key(n) for n in names]

    def script(view, now):
        if isinstance(view, MenuView) and view._fade_done and queue:
            return [queue.pop(0)]
        return []
    return script


def center(rect):
    return rect.x + rect.w // 2, rect.y + rect.h // 2


def overlaps(a, b):
    return a.x < b.right and b.x < a.right and a.y < b.bottom and b.y < a.bottom


class TestLayoutMath(unittest.TestCase):
    def test_columns(self):
        self.assertEqual([button_columns(n) for n in range(1, 10)], [1, 1, 1, 1, 2, 2, 2, 2, 2])

    def test_small_menu_uses_the_overlay(self):
        lay = Layout(120, 34)
        g = layout_menu(lay.overlay, lay.art, ["Hunt", "Fish"], None, "Do you want to hunt or fish?")
        self.assertEqual(g.box, lay.overlay)
        self.assertEqual(len({r.x for r in g.buttons}), 1)        # one column
        self.assertEqual(len({r.w for r in g.buttons}), 1)
        a, b = g.buttons
        self.assertGreater(b.y, a.bottom - 1)

    def test_vertical_up_to_four(self):
        for cols, rows in SIZES:
            lay = Layout(cols, rows)
            g = layout_menu(lay.overlay, lay.art, list(mechanics.ACTIONS), "Action 1 of 2", "What?")
            xs = {r.x for r in g.buttons}
            self.assertEqual(len(xs), 1, (cols, rows))
            ys = [r.y for r in g.buttons]
            self.assertEqual(ys, sorted(ys))

    def test_two_columns_above_four(self):
        lay = Layout(160, 45)
        opts = CRAFT if len(CRAFT) % 2 == 0 else CRAFT + ["Extra"]   # no lone last button
        g = layout_menu(lay.overlay, lay.art, opts, mechanics.CRAFT_NOTE, "What do you want to craft?")
        self.assertEqual(len({r.x for r in g.buttons}), 2)
        for i in range(0, len(opts), 2):            # each row: same y and height, left then right
            left, right = g.buttons[i], g.buttons[i + 1]
            self.assertEqual((left.y, left.h), (right.y, right.h))
            self.assertLess(left.right, right.x)

    def test_lone_last_button_is_centered(self):
        lay = Layout(160, 45)
        g = layout_menu(lay.overlay, lay.art, list("ABCDE"))
        last = g.buttons[-1]
        mid = g.box.x + g.box.w / 2
        self.assertAlmostEqual(last.x + last.w / 2, mid, delta=1)

    def test_everything_inside_the_box_and_art(self):
        menus_to_try = [
            (list(mechanics.ACTIONS), "Action 1 of 2"),
            (["Collect resources", "Craft"], "You can make 2 actions"),
            (["Sticks", "Stone", "Vines"], "You can collect 2 different material types (one action)"),
            (CRAFT, mechanics.CRAFT_NOTE),
            (["OK"], mechanics.COLLECT_TEXT["Vines"][1]),
            (["Straight", "Right", "Left"], "Which way do you want to go?"),
        ]
        for cols, rows in SIZES:
            lay = Layout(cols, rows)
            for options, message in menus_to_try:
                g = layout_menu(lay.overlay, lay.art, options, message, "Title")
                box, art = g.box, lay.art
                where = (cols, rows, options[0])
                self.assertTrue(art.x <= box.x and box.right <= art.right, where)
                self.assertTrue(art.y <= box.y and box.bottom <= art.bottom, where)
                self.assertGreaterEqual(box.w, lay.overlay.w, where)
                self.assertGreaterEqual(box.h, lay.overlay.h, where)
                self.assertFalse(g.compact, where)
                inner = box.inset(2, 1)
                for r in g.buttons:
                    self.assertTrue(inner.x <= r.x and r.right <= inner.right, where)
                    self.assertTrue(box.y < r.y and r.bottom <= g.tooltip_y, where)
                for a in range(len(g.buttons)):
                    for b in range(a + 1, len(g.buttons)):
                        self.assertFalse(overlaps(g.buttons[a], g.buttons[b]), where)
                msg_end = g.message_y + len(g.message)
                if g.buttons:
                    self.assertLessEqual(msg_end, g.buttons[0].y, where)

    def test_art_still_shows_around_a_grown_box(self):
        lay = Layout(120, 34)
        g = layout_menu(lay.overlay, lay.art, CRAFT, mechanics.CRAFT_NOTE, "What do you want to craft?")
        self.assertGreaterEqual(g.box.x - lay.art.x, menus.ART_MARGIN_X)
        self.assertGreaterEqual(g.box.y - lay.art.y, menus.ART_MARGIN_Y)
        self.assertGreaterEqual(lay.art.bottom - g.box.bottom, menus.ART_MARGIN_Y)

    def test_craft_labels_shown_in_full(self):
        for cols, rows in SIZES:
            ui = FakeUI(cols, rows)
            view = MenuView(ui, "What do you want to craft?", CRAFT, None, mechanics.CRAFT_NOTE)
            view.sync()
            for b in view.group.buttons:
                self.assertEqual(" ".join(b.lines()).split(), b.label.split(), (cols, rows))
                self.assertFalse(any("…" in line for line in b.lines()))

    def test_compact_fallback_when_nothing_fits(self):
        overlay, art = Rect(10, 2, 46, 16), Rect(0, 0, 60, 18)
        g = layout_menu(overlay, art, [f"Option number {i}" for i in range(12)], "x " * 200)
        self.assertTrue(g.compact)
        self.assertTrue(all(r.h == 3 for r in g.buttons))
        self.assertLessEqual(g.box.bottom, art.bottom)


class TestWrapping(unittest.TestCase):
    def test_long_message_wraps_inside_the_box(self):
        text = mechanics.COLLECT_TEXT["Vines"][1]
        lay = Layout(120, 34)
        g = layout_menu(lay.overlay, lay.art, ["OK"], text)
        self.assertGreater(len(g.message), 2)
        self.assertTrue(all(len(line) <= g.content_w for line in g.message))
        self.assertEqual(g.message[-1], "+2 vines")                  # the "\n" is kept
        self.assertEqual(" ".join(g.message).split(), text.split())  # no words lost

    def test_wrapped_message_is_drawn_inside_the_box(self):
        text = mechanics.COLLECT_TEXT["Sticks"][1]
        ui = FakeUI(script=press("enter"))
        menus.notice(ui, text)
        g = menus._state(ui).open_view.geometry
        drawn = []
        for i in range(len(g.message)):
            row = ui.row_text(g.message_y + i)
            self.assertEqual(row[: g.box.x].strip("~≈^*#%@+ "), "")
            drawn.append(row[g.box.x + 1: g.box.right - 1].strip())
        self.assertEqual(drawn, g.message)

    def test_menu_button_wraps_beyond_two_lines(self):
        b = menus.MenuButton("Stone Dagger (Weapon): 1 stick, 1 stone", Rect(0, 0, 20, 5))
        self.assertEqual(len(b.lines()), 3)
        b.rect = Rect(0, 0, 20, 3)
        self.assertEqual(len(b.lines()), 1)
        self.assertTrue(b.lines()[0].endswith("…"))
        self.assertEqual(wrap_text("", 10), [""])


class TestDisabled(unittest.TestCase):
    def make(self):
        ui = FakeUI()
        disabled = {"Hunt": "You need a spear or a bow"}
        view = MenuView(ui, "What do you want to do?", list(mechanics.ACTIONS), disabled, "Action 1 of 2")
        view.tick(0)
        view.draw(ui.term, ui.layout.overlay, 0)
        rects = {b.label: b.rect for b in view.group.buttons}
        return ui, view, rects

    def click(self, view, rect):
        x, y = center(rect)
        for kind in ("move", "down", "up"):
            view.on_event(Mouse(kind, x, y))

    def test_mouse_cannot_pick_disabled(self):
        ui, view, rects = self.make()
        self.click(view, rects["Hunt"])
        self.assertFalse(view.done)
        self.click(view, rects["Rest"])
        self.assertTrue(view.done)
        self.assertEqual(view.result, "Rest")

    def test_keyboard_cannot_pick_disabled(self):
        ui, view, rects = self.make()
        view.on_event(Key("2"))                      # digit for Hunt
        self.assertFalse(view.done)
        view.on_event(Key("down"))                   # Rest
        view.on_event(Key("down"))                   # skips Hunt
        view.on_event(Key("enter"))
        self.assertEqual(view.result, "Manage resources")

    def test_hover_disabled_shows_reason_on_bottom_line(self):
        ui, view, rects = self.make()
        x, y = center(rects["Hunt"])
        view.on_event(Mouse("move", x, y))
        ui.term.clear()
        view.draw(ui.term, ui.layout.overlay, 0)
        g = view.geometry
        self.assertIn("You need a spear or a bow", ui.row_text(g.tooltip_y))
        view.on_event(Mouse("move", *center(rects["Rest"])))
        ui.term.clear()
        view.draw(ui.term, ui.layout.overlay, 0)
        self.assertNotIn("spear", ui.row_text(g.tooltip_y))

    def test_menu_function_skips_disabled_keys(self):
        ui = FakeUI(script=press("2", "1"))
        got = menus.menu(ui, "What do you want to do?", list(mechanics.ACTIONS),
                         {"Hunt": "You need a spear or a bow"})
        self.assertEqual(got, "Rest")


class TestSequences(unittest.TestCase):
    def test_menu_stays_open_and_swaps(self):
        ui = FakeUI(script=press("1", "3"))
        self.assertEqual(menus.menu(ui, "A", ["x", "y"]), "x")
        first = menus._state(ui).open_view
        self.assertIsNotNone(first)
        self.assertEqual(menus.menu(ui, "B", ["p", "q", "r"]), "r")
        self.assertIsNot(menus._state(ui).open_view, first)

    def test_choose_logs_prompt_and_closes_with_fade(self):
        ui = FakeUI(script=press("2"))
        got = menus.choose(ui, "Where do you want to go?", ["Beach", "Forest"])
        self.assertEqual(got, "Forest")
        self.assertEqual(ui.logged, ["Where do you want to go?"])
        self.assertIsNone(menus._state(ui).open_view)
        self.assertEqual(ui.term._dims, {})
        box = Layout(120, 34).overlay
        factors = [d.get((box.x, box.y, box.w, box.h)) for d in ui.dims_seen]
        self.assertIn(0.0, factors)                  # dipped to black on the way out

    def test_close_fade_takes_about_0_4_s(self):
        ui = FakeUI(script=press("1"))
        menus.menu(ui, "A", ["x"])
        t0 = ui.now
        menus.close_menu(ui, fade=True)
        self.assertAlmostEqual(ui.now - t0, menus.CLOSE_FADE, delta=0.1)
        menus.close_menu(ui)                         # nothing open: no-op
        self.assertAlmostEqual(ui.now - t0, menus.CLOSE_FADE, delta=0.1)

    def test_close_without_fade_is_immediate(self):
        ui = FakeUI(script=press("1"))
        menus.menu(ui, "A", ["x"])
        t0 = ui.now
        menus.close_menu(ui, fade=False)
        self.assertEqual(ui.now, t0)
        self.assertIsNone(menus._state(ui).open_view)

    def test_notice_waits_for_its_button(self):
        ui = FakeUI(script=press("x", "enter"))
        self.assertIsNone(menus.notice(ui, "Hello", "Got it"))
        self.assertEqual(menus._state(ui).open_view.options, ["Got it"])

    def test_rest_sequence(self):
        # Enter is pressed every frame: it must be ignored until the fade-in ends.
        def script(view, now):
            if isinstance(view, MenuView) and len(view.options) > 1:
                return [Key("1")]                    # the action menu before resting
            return [Key("enter")]
        ui = FakeUI(script=script)
        menus.menu(ui, "What do you want to do?", list(mechanics.ACTIONS))
        t0 = ui.now
        menus.rest(ui, 10)
        elapsed = ui.now - t0
        total = 2 * menus.REST_FADE + menus.REST_HOLD
        self.assertGreaterEqual(elapsed, total - 0.05)
        self.assertLess(elapsed, total + 0.4)
        right = Layout(120, 34).right
        key = (right.x, right.y, right.w, right.h)
        factors = [d.get(key, 1.0) for d in ui.dims_seen]
        self.assertIn(0.0, factors)
        steps = sorted(set(factors))
        self.assertTrue(6 <= len(steps) - 1 <= 10, steps)   # stepped fade
        self.assertEqual(ui.term._dims, {})                 # nothing left dimmed
        view = menus._state(ui).open_view
        self.assertEqual(view.message, "You rested and gained 10 hp!")
        self.assertEqual(view.result, "OK")

    def test_resize_moves_the_box(self):
        ui = FakeUI(script=press("1"))
        view = MenuView(ui, "A", ["x", "y"])
        g1 = view.sync()
        ui.layout = Layout(200, 60)
        g2 = view.sync()
        self.assertNotEqual(g1.box, g2.box)
        self.assertEqual(view.group.buttons[0].rect, g2.buttons[0])

    def test_draw_open_menu_layer(self):
        ui = FakeUI(script=press("1"))
        menus.menu(ui, "Title here", ["x"])
        ui.term.clear()
        menus.draw_open_menu(ui, ui.term, ui.now)
        self.assertIn("Title here", ui.row_text(ui.layout.overlay.y))
        menus.close_menu(ui, fade=False)
        ui.term.clear()
        menus.draw_open_menu(ui, ui.term, ui.now)
        self.assertNotIn("Title here", ui.row_text(ui.layout.overlay.y))


if __name__ == "__main__":
    unittest.main()
