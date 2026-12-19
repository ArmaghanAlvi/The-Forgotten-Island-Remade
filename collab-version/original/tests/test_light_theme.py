"""Tests for the light theme in ui.term: the color swap, and that dark is untouched. No TTY needed."""

import io
import unittest
from unittest import mock

from ui import term
from ui.term import BAD, BLACK, BLOCK, DIM, FOCUS, GOOD, HOVER_BG, INK, PAPER, TEXT, Terminal, light_color
from ui.widgets import PRESSED_BG

WHITE = (255, 255, 255)


class TestSgr(unittest.TestCase):
    def setUp(self):
        self.term = Terminal(10, 2, out=io.BytesIO())

    def test_dark_sends_the_plain_colors(self):
        with mock.patch.object(term, "LIGHT_THEME", False):
            self.assertEqual(self.term._sgr(GOOD, HOVER_BG, 0, False),
                             "\x1b[0;38;2;80;220;100;48;2;50;55;80m")

    def test_light_sends_the_swapped_colors(self):
        with mock.patch.object(term, "LIGHT_THEME", True):
            fg, bg = light_color(GOOD), light_color(HOVER_BG, background=True)
            self.assertEqual(self.term._sgr(GOOD, HOVER_BG, 0, False),
                             "\x1b[0;38;2;%d;%d;%d;48;2;%d;%d;%dm" % (fg + bg))

    def test_pen_holds_the_original_colors(self):
        with mock.patch.object(term, "LIGHT_THEME", True):
            self.term._sgr(GOOD, HOVER_BG, 0, False)
            self.assertEqual(self.term._pen, (GOOD, HOVER_BG, 0))
            self.assertEqual(self.term._sgr(GOOD, HOVER_BG, 0, False), "")     # nothing changed


class TestLightColor(unittest.TestCase):
    def test_black_is_paper_and_white_is_ink(self):
        for background in (False, True):
            self.assertEqual(light_color(BLACK, background=background), PAPER)
            self.assertEqual(light_color(WHITE, background=background), INK)

    def test_grays_never_get_lighter_as_the_input_does(self):
        for background in (False, True):
            got = [term._luminance(light_color((v, v, v), background=background)) for v in range(256)]
            for v in range(255):
                self.assertLessEqual(got[v + 1], got[v], (v, background))

    def test_readable_on_paper(self):
        for name, color, least in (("TEXT", TEXT, 7), ("GOOD", GOOD, 4.5), ("BAD", BAD, 4.5),
                                   ("BLOCK", BLOCK, 4.5), ("FOCUS", FOCUS, 4.5), ("DIM", DIM, 4)):
            with self.subTest(name):
                self.assertGreaterEqual(term._contrast(light_color(color), PAPER), least)

    def test_text_is_readable_on_highlighted_buttons(self):
        for name, bg in (("HOVER_BG", HOVER_BG), ("PRESSED_BG", PRESSED_BG)):
            with self.subTest(name):
                ratio = term._contrast(light_color(TEXT), light_color(bg, background=True))
                self.assertGreaterEqual(ratio, 4.5)


if __name__ == "__main__":
    unittest.main()
