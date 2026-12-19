"""Tests for ui.widgets: boxes, buttons, ButtonGroup event handling."""

import io
import unittest

from ui.layout import Layout, Rect
from ui.loop import Key, Mouse
from ui.term import BOX_BORDER, DIM, HOVER_BG, Terminal
from ui.widgets import (Button, ButtonGroup, draw_box, draw_too_small, draw_tooltip,
                        wrap_text)


def vertical(labels, disabled=()):
    """Buttons stacked vertically: rows 0-2, 4-6, 8-10, ..., x 0..19."""
    return ButtonGroup([Button(l, Rect(0, i * 4, 20, 3), l in disabled,
                               "nope" if l in disabled else None)
                        for i, l in enumerate(labels)])


def grid():
    """2x2 grid: A B / C D, plus E centered below."""
    rects = [Rect(0, 0, 10, 3), Rect(12, 0, 10, 3), Rect(0, 4, 10, 3), Rect(12, 4, 10, 3), Rect(6, 8, 10, 3)]
    return ButtonGroup([Button(l, r) for l, r in zip("ABCDE", rects)])


def center(b):
    return b.rect.x + b.rect.w // 2, b.rect.y + 1


class TestButtonGroupKeyboard(unittest.TestCase):
    def test_arrows_then_enter(self):
        g = vertical(["Rest", "Hunt", "Manage resources"])
        self.assertIsNone(g.focus)
        self.assertIsNone(g.on_event(Key("down")))
        self.assertEqual(g.focus, 0)
        g.on_event(Key("down"))
        self.assertEqual(g.focus, 1)
        self.assertEqual(g.on_event(Key("enter")), "Hunt")
        self.assertEqual(g.chosen, 1)

    def test_up_from_nothing_goes_to_last(self):
        g = vertical(["a", "b", "c"])
        g.on_event(Key("up"))
        self.assertEqual(g.focus, 2)

    def test_enter_without_focus_does_nothing(self):
        g = vertical(["a", "b"])
        self.assertIsNone(g.on_event(Key("enter")))

    def test_enter_with_single_button(self):
        g = vertical(["OK"])
        self.assertEqual(g.on_event(Key("enter")), "OK")
        self.assertEqual(g.on_event(Key("space")), "OK")

    def test_digits(self):
        g = vertical(["a", "b", "c"])
        self.assertEqual(g.on_event(Key("3")), "c")
        self.assertIsNone(g.on_event(Key("4")))
        self.assertIsNone(g.on_event(Key("0")))

    def test_disabled_skipped_by_keyboard(self):
        g = vertical(["Rest", "Hunt", "Manage"], disabled={"Hunt"})
        g.on_event(Key("down"))
        g.on_event(Key("down"))
        self.assertEqual(g.focus, 2)                 # jumped over Hunt
        self.assertIsNone(g.on_event(Key("2")))      # digit on disabled
        g.on_event(Key("up"))
        self.assertEqual(g.focus, 0)

    def test_tab_cycles_and_wraps(self):
        g = vertical(["a", "b", "c"], disabled={"b"})
        g.on_event(Key("tab"))
        self.assertEqual(g.focus, 0)
        g.on_event(Key("tab"))
        self.assertEqual(g.focus, 2)
        g.on_event(Key("tab"))
        self.assertEqual(g.focus, 0)
        g.on_event(Key("shift-tab"))
        self.assertEqual(g.focus, 2)

    def test_grid_navigation(self):
        g = grid()
        g.focus = 0
        g.on_event(Key("right"))
        self.assertEqual(g.buttons[g.focus].label, "B")
        g.on_event(Key("down"))
        self.assertEqual(g.buttons[g.focus].label, "D")
        g.on_event(Key("left"))
        self.assertEqual(g.buttons[g.focus].label, "C")
        g.on_event(Key("down"))
        self.assertEqual(g.buttons[g.focus].label, "E")
        g.on_event(Key("down"))                      # nothing below: stays
        self.assertEqual(g.buttons[g.focus].label, "E")
        g.on_event(Key("up"))
        self.assertIn(g.buttons[g.focus].label, "CD")

    def test_all_disabled(self):
        g = vertical(["a", "b"], disabled={"a", "b"})
        g.on_event(Key("down"))
        self.assertIsNone(g.focus)
        self.assertIsNone(g.on_event(Key("enter")))

    def test_initial_focus(self):
        g = ButtonGroup([Button("a", Rect(0, 0, 9, 3)), Button("b", Rect(0, 4, 9, 3))], focus=1)
        self.assertEqual(g.on_event(Key("enter")), "b")


class TestButtonGroupMouse(unittest.TestCase):
    def test_hover_moves_focus_and_click_chooses(self):
        g = vertical(["a", "b", "c"])
        x, y = center(g.buttons[1])
        self.assertIsNone(g.on_event(Mouse("move", x, y)))
        self.assertEqual(g.focus, 1)
        self.assertIsNone(g.on_event(Mouse("down", x, y)))
        self.assertEqual(g.pressed, 1)
        self.assertEqual(g.on_event(Mouse("up", x, y)), "b")
        self.assertIsNone(g.pressed)

    def test_release_elsewhere_cancels(self):
        g = vertical(["a", "b"])
        x, y = center(g.buttons[0])
        g.on_event(Mouse("down", x, y))
        self.assertIsNone(g.on_event(Mouse("up", x, y + 4)))
        self.assertIsNone(g.on_event(Mouse("up", x, y)))   # no press pending any more

    def test_disabled_not_clickable_but_tooltip_shows(self):
        g = vertical(["Rest", "Hunt"], disabled={"Hunt"})
        x, y = center(g.buttons[1])
        g.on_event(Mouse("move", x, y))
        self.assertIsNone(g.focus)                  # no highlight on a disabled button
        self.assertEqual(g.hovered_tooltip(), "nope")
        g.on_event(Mouse("down", x, y))
        self.assertIsNone(g.on_event(Mouse("up", x, y)))

    def test_mouse_leaving_clears_mouse_focus_but_not_keyboard_focus(self):
        g = vertical(["a", "b"])
        x, y = center(g.buttons[0])
        g.on_event(Mouse("move", x, y))
        g.on_event(Mouse("move", 50, 50))
        self.assertIsNone(g.focus)
        g.on_event(Key("down"))
        g.on_event(Mouse("move", 50, 50))
        self.assertEqual(g.focus, 0)
        self.assertIsNone(g.hovered_tooltip())

    def test_hover_then_keyboard_then_enter_share_one_highlight(self):
        g = vertical(["a", "b", "c"])
        x, y = center(g.buttons[0])
        g.on_event(Mouse("move", x, y))
        g.on_event(Key("down"))
        self.assertEqual(g.focus, 1)
        self.assertEqual(g.on_event(Key("enter")), "b")

    def test_wheel_ignored(self):
        g = vertical(["a"])
        x, y = center(g.buttons[0])
        self.assertIsNone(g.on_event(Mouse("wheel_up", x, y)))
        self.assertIsNone(g.focus)

    def test_tooltip_of_focused_button(self):
        g = ButtonGroup([Button("Attack", Rect(0, 0, 10, 3), tooltip="Hit it")])
        g.on_event(Key("down"))
        self.assertEqual(g.hovered_tooltip(), "Hit it")


class TestDrawing(unittest.TestCase):
    def setUp(self):
        self.term = Terminal(40, 12, out=io.BytesIO())

    def row(self, y, x0=0, x1=None):
        x1 = self.term.cols if x1 is None else x1
        return "".join(self.term.get(x, y)[0] for x in range(x0, x1))

    def test_draw_box_with_title(self):
        draw_box(self.term, Rect(0, 0, 12, 4), "Hi")
        self.assertEqual(self.row(0, 0, 12), "┌─ Hi ─────┐")
        self.assertEqual(self.row(1, 0, 12), "│          │")
        self.assertEqual(self.row(3, 0, 12), "└──────────┘")
        self.assertEqual(self.term.get(0, 0)[1], BOX_BORDER)

    def test_button_states(self):
        b = Button("Go", Rect(0, 0, 10, 3))
        b.draw(self.term, hovered=True)
        self.assertEqual(self.term.get(4, 1), ("G", self.term.get(4, 1)[1], HOVER_BG, False))
        b.draw(self.term)
        self.assertNotEqual(self.term.get(4, 1)[2], HOVER_BG)
        b.draw(self.term, pressed=True)
        self.assertTrue(self.term.get(4, 1)[3])        # pressed label is bold
        d = Button("No", Rect(0, 4, 10, 3), disabled=True)
        d.draw(self.term, hovered=True, pressed=True)
        self.assertEqual(self.term.get(4, 5)[1], DIM)
        self.assertNotEqual(self.term.get(4, 5)[2], HOVER_BG)

    def test_label_wraps_to_two_lines(self):
        label = "Fade the right half"
        self.assertEqual(Button.needed_height(label, 14), 4)
        self.assertEqual(Button.needed_height("Short", 14), 3)
        b = Button(label, Rect(0, 0, 14, 4))
        self.assertEqual(b.lines(), ["Fade the", "right half"])
        b.draw(self.term)
        self.assertIn("Fade the", self.row(1, 0, 14))
        self.assertIn("right half", self.row(2, 0, 14))

    def test_label_truncated_when_no_room(self):
        b = Button("A very long label indeed", Rect(0, 0, 10, 3))
        self.assertEqual(len(b.lines()), 1)
        self.assertTrue(b.lines()[0].endswith("…"))
        self.assertLessEqual(len(b.lines()[0]), 6)

    def test_group_draw_highlights_focus(self):
        g = vertical(["a", "b"])
        g.focus = 1
        g.draw(self.term)
        self.assertEqual(self.term.get(5, 5)[2], HOVER_BG)
        self.assertNotEqual(self.term.get(5, 1)[2], HOVER_BG)

    def test_tooltip_on_bottom_line(self):
        r = Rect(0, 0, 30, 6)
        draw_box(self.term, r)
        draw_tooltip(self.term, r, "You need a spear or a bow")
        self.assertIn("You need a spear or a bow", self.row(4, 0, 30))

    def test_too_small_message_centered(self):
        draw_too_small(self.term, Layout(40, 12))
        text = "".join(self.row(y) for y in range(12))
        self.assertIn("Please make the window", text)

    def test_wrap_text(self):
        self.assertEqual(wrap_text("one two three", 7), ["one two", "three"])
        self.assertEqual(wrap_text("a\n\nb", 5), ["a", "", "b"])
        self.assertEqual(wrap_text("abcdefgh", 3), ["abc", "def", "gh"])


if __name__ == "__main__":
    unittest.main()
