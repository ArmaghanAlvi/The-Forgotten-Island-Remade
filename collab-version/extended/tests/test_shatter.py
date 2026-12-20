"""day_reset's shatter step (ui.shatter): crack, then the glass splinters and the
shards slip apart, then the blotches, then the clock.

No TTY needed: the Terminal runs on a pipe (input) and a BytesIO (output), with a
clock that steps forward on every read so waits finish at once.
"""

import io
import os
import unittest
from unittest import mock

from game.state import GameState
from ui import shatter, tui
from ui.layout import Rect
from ui.term import Terminal
from ui.tui import TerminalUI


class StepClock:
    def __init__(self, step=0.05):
        self.now = 1000.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


class Recorder:
    """A Terminal stand-in that only remembers put() calls."""

    def __init__(self):
        self.puts = {}

    def put(self, x, y, text, fg=None, bg=None, bold=False, italic=False):
        self.puts[(x, y)] = text


def picture(w, h):
    return [("abcdefghij"[i % 10], (200, 200, 200), (0, 0, 0), 0) for i in range(w * h)]


class TestShards(unittest.TestCase):
    def test_every_cell_is_in_exactly_one_shard(self):
        sh = shatter.Shards(60, 34, seed=1)
        self.assertEqual(len(sh.shard), 60 * 34)
        self.assertEqual(sorted(i for cs in sh.cells for i in cs), list(range(60 * 34)))
        self.assertGreater(sh.count, 10)

    def test_same_seed_same_shards(self):
        a, b = shatter.Shards(60, 34, seed=3), shatter.Shards(60, 34, seed=3)
        self.assertEqual(a.shard, b.shard)
        self.assertEqual(a.edges, b.edges)
        self.assertNotEqual(a.shard, shatter.Shards(60, 34, seed=4).shard)

    def test_fine_cracks_start_at_the_impact(self):
        sh = shatter.Shards(60, 34, seed=1)
        times = [t for t, _i, _ch in sh.edges]
        self.assertEqual(times, sorted(times))
        self.assertTrue(all(0.0 <= t <= 1.0 for t in times))

    def test_tiny_areas(self):
        for w, h in ((1, 1), (2, 1), (1, 3), (5, 2)):
            sh = shatter.Shards(w, h, seed=0)
            self.assertEqual(sorted(i for cs in sh.cells for i in cs), list(range(w * h)))


class TestSlipLayer(unittest.TestCase):
    def setUp(self):
        self.rect = Rect(61, 0, 59, 34)
        self.layer = shatter.SlipLayer(picture(59, 34), self.rect, seed=1)

    def test_shards_start_in_place_and_slip_a_few_cells(self):
        L = self.layer
        for s in range(L.shards.count):
            self.assertEqual(L.offset(s, 0.0), (0, 0))
            dx, dy = L.offset(s, 10.0)
            self.assertLessEqual(abs(dx), 4)
            self.assertLessEqual(abs(dy), 2)
        self.assertTrue(any(L.offset(s, 10.0) != (0, 0) for s in range(L.shards.count)))

    def test_shards_stop_moving_after_slip_move(self):
        L = self.layer
        for s in range(L.shards.count):
            self.assertEqual(L.offset(s, shatter.SLIP_MOVE), L.offset(s, shatter.SLIP_DONE))

    def test_done_after_splinter_and_slip(self):
        L, term = self.layer, Recorder()
        L(term, self.rect, 0.0)
        L(term, self.rect, shatter.SPLINTER + shatter.SLIP_DONE - 0.01)
        self.assertFalse(L.done)
        L(term, self.rect, shatter.SPLINTER + shatter.SLIP_DONE)
        self.assertTrue(L.done)

    def test_draws_only_inside_its_rect(self):
        L, term = self.layer, Recorder()
        for t in (0.0, 0.2, 0.5, 0.7, 1.5):
            L(term, self.rect, t)
        r = self.rect
        self.assertTrue(all(r.x <= x < r.x + r.w and r.y <= y < r.y + r.h for x, y in term.puts))

    def test_resize_ends_it_at_once(self):
        L = self.layer
        L(Recorder(), Rect(61, 0, 40, 20), 0.0)
        self.assertTrue(L.done)

    def test_pause_before_the_blotches_is_about_0_7_s(self):
        # the shards stop at SLIP_MOVE; the blotches start SLIP_DONE + SHATTER_HOLD
        pause = shatter.SLIP_DONE - shatter.SLIP_MOVE + tui.SHATTER_HOLD
        self.assertAlmostEqual(pause, 0.7, places=2)


class TestDayResetOrder(unittest.TestCase):
    def setUp(self):
        self.r, self.w = os.pipe()
        self.term = Terminal(120, 34, in_fd=self.r, out=io.BytesIO())
        self.ui = TerminalUI(self.term, clock=StepClock(0.05))
        self.ui.start(GameState())
        self.ui.set_scene("forest")

    def tearDown(self):
        self.ui.stop()
        os.close(self.r)
        os.close(self.w)

    def test_crack_then_slip_then_blotches_then_clock(self):
        order = []
        real = {"crack": tui._CrackLayer.__call__, "slip": shatter.SlipLayer.__call__,
                "blotches": tui._BlotchLayer.__call__}
        real_big = tui.draw_big_text

        def wrap(name):
            def call(layer, *a):
                order.append(name)
                real[name](layer, *a)
            return call

        def big(term, rect, text, fg=None):
            order.append("clock")
            real_big(term, rect, text, fg)

        with mock.patch.object(tui._CrackLayer, "__call__", wrap("crack")), \
                mock.patch.object(shatter.SlipLayer, "__call__", wrap("slip")), \
                mock.patch.object(tui._BlotchLayer, "__call__", wrap("blotches")), \
                mock.patch.object(tui, "draw_big_text", big):
            self.ui.day_reset("12:00 AM", "6:00 AM", None)
        phases = [p for i, p in enumerate(order) if i == 0 or order[i - 1] != p]
        self.assertEqual(phases, ["crack", "slip", "blotches", "clock"])

    def test_blotches_start_from_the_slipped_picture(self):
        seen = {}
        real_init = tui._BlotchLayer.__init__
        real_slip = shatter.SlipLayer.__init__

        def slip_init(layer, *a, **k):
            real_slip(layer, *a, **k)
            seen["slip"] = layer

        def blotch_init(layer, pic, rect, seed=0):
            seen["slip_done"] = seen["slip"].done
            seen["pic"] = list(pic)
            real_init(layer, pic, rect, seed)

        with mock.patch.object(shatter.SlipLayer, "__init__", slip_init), \
                mock.patch.object(tui._BlotchLayer, "__init__", blotch_init):
            self.ui.day_reset("12:00 AM", "6:00 AM", None)
        self.assertTrue(seen["slip_done"])
        self.assertNotEqual(seen["pic"], seen["slip"].picture)     # the shards moved

    def test_no_slip_when_already_dark(self):
        self.ui._dark = True
        with mock.patch.object(shatter, "SlipLayer", side_effect=AssertionError("ran")):
            self.ui.day_reset("12:00 AM", "6:00 AM", None)


if __name__ == "__main__":
    unittest.main()
