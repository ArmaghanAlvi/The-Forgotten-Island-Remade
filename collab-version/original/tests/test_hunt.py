"""Tests for ui.hunt_view: timing classification (injectable clock), animations,
pre-buffered input, and the result box. No TTY needed."""

import io
import os
import unittest

from ui import hunt_view
from ui.hunt_view import HuntView, ResultView, classify, discard_pending, timed_out
from ui.layout import Layout, Rect
from ui.loop import Key, Mouse, Resize, run_view
from ui.term import BAD, TEXT, Terminal

WINDOW = (0.25, 0.75)
BOX = Rect(10, 3, 46, 16)


class FakeClock:
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t


def frame(view, term, clock, t, flush_delay=0.0):
    """One run_view-style frame at time t: tick, draw, flush (flush_delay later)."""
    clock.t = t
    view.tick(t)
    if view.done:
        return
    term.clear()
    view.draw(term, BOX, t)
    clock.t = t + flush_delay
    view.frame_flushed(clock.t)


def press(view, clock, t, ev=None):
    clock.t = t
    view.on_event(ev or Key("enter"))


def letter_cell(term, view):
    geo = hunt_view._Geometry(BOX)
    return term.get(geo.animal_x, geo.figure_y)


def opened_view(delay=2.0, kind="hunt", animal="deer"):
    """A view whose box opened (first flush) at t=100 and whose letter appeared at t=102."""
    clock = FakeClock()
    term = Terminal(80, 30, out=io.BytesIO())
    v = HuntView(kind, animal, delay, WINDOW, clock=clock)
    frame(v, term, clock, 100.0)
    frame(v, term, clock, 100.0 + delay)
    return v, term, clock


class TestClassify(unittest.TestCase):
    def test_no_letter_is_early(self):
        self.assertEqual(classify(None, 5.0, WINDOW), "early")

    def test_before_window_is_early(self):
        self.assertEqual(classify(10.0, 10.1, WINDOW), "early")
        self.assertEqual(classify(10.0, 10.0, WINDOW), "early")

    def test_window_edges_are_hits(self):
        self.assertEqual(classify(10.0, 10.25, WINDOW), "hit")
        self.assertEqual(classify(10.0, 10.5, WINDOW), "hit")
        self.assertEqual(classify(10.0, 10.75, WINDOW), "hit")

    def test_after_window_is_late(self):
        self.assertEqual(classify(10.0, 10.7501, WINDOW), "late")
        self.assertEqual(classify(10.0, 12.0, WINDOW), "late")

    def test_timed_out(self):
        self.assertFalse(timed_out(None, 99.0, WINDOW))
        self.assertFalse(timed_out(10.0, 10.75, WINDOW))
        self.assertTrue(timed_out(10.0, 10.76, WINDOW))


class TestHuntViewTiming(unittest.TestCase):
    def test_letter_waits_for_delay_from_first_flush(self):
        clock = FakeClock()
        term = Terminal(80, 30, out=io.BytesIO())
        v = HuntView("hunt", "rabbit", 2.0, WINDOW, clock=clock)
        frame(v, term, clock, 100.0)
        frame(v, term, clock, 101.99)
        self.assertEqual(letter_cell(term, v)[0], " ")
        self.assertIsNone(v.appeared_at)
        frame(v, term, clock, 102.0, flush_delay=0.004)
        self.assertEqual(letter_cell(term, v)[0], "R")
        self.assertAlmostEqual(v.appeared_at, 102.004)

    def test_early_press_before_letter(self):
        clock = FakeClock()
        term = Terminal(80, 30, out=io.BytesIO())
        v = HuntView("hunt", "deer", 2.0, WINDOW, clock=clock)
        frame(v, term, clock, 100.0)
        press(v, clock, 101.0)
        self.assertEqual(v.outcome, "early")
        self.assertIsNone(v.reaction)
        # The letter never appears, even after the delay has passed.
        for t in (101.1, 102.0, 102.5):
            frame(v, term, clock, t)
            self.assertEqual(letter_cell(term, v)[0], " ")
        frame(v, term, clock, 101.0 + HuntView.EARLY_FLASH + 0.001)
        self.assertTrue(v.done)
        self.assertEqual(v.result, "early")

    def test_early_press_shows_flash(self):
        clock = FakeClock()
        term = Terminal(80, 30, out=io.BytesIO())
        v = HuntView("fish", "fish", 2.0, WINDOW, clock=clock)
        frame(v, term, clock, 100.0)
        press(v, clock, 100.5)
        frame(v, term, clock, 100.51)
        geo = hunt_view._Geometry(BOX)
        row = "".join(term.get(x, geo.flash_y)[0] for x in range(BOX.x, BOX.right))
        self.assertIn("Too early!", row)

    def test_press_just_after_letter_is_early(self):
        v, term, clock = opened_view()
        press(v, clock, 102.1)
        self.assertEqual(v.outcome, "early")
        self.assertAlmostEqual(v.reaction, 0.1)
        frame(v, term, clock, 102.15)
        self.assertEqual(letter_cell(term, v)[0], " ")

    def test_hit_at_lower_edge(self):
        v, term, clock = opened_view()
        press(v, clock, 102.25)
        self.assertEqual(v.outcome, "hit")
        self.assertAlmostEqual(v.reaction, 0.25)

    def test_hit_at_upper_edge(self):
        v, term, clock = opened_view()
        press(v, clock, 102.75)
        self.assertEqual(v.outcome, "hit")
        self.assertAlmostEqual(v.reaction, 0.75)

    def test_late_press(self):
        v, term, clock = opened_view()
        press(v, clock, 102.8)
        self.assertEqual(v.outcome, "late")
        self.assertIsNone(v.reaction)

    def test_late_without_press(self):
        v, term, clock = opened_view()
        frame(v, term, clock, 102.7)
        self.assertEqual(v.phase, "showing")
        frame(v, term, clock, 102.76)
        self.assertEqual(v.outcome, "late")
        press(v, clock, 102.8)                     # too late to change anything
        self.assertEqual(v.outcome, "late")
        frame(v, term, clock, 102.75 + 2 * HuntView.BLINK * HuntView.BLINKS + 0.001)
        self.assertTrue(v.done)
        self.assertEqual(v.result, "late")

    def test_reaction_measured_from_flush_not_draw(self):
        clock = FakeClock()
        term = Terminal(80, 30, out=io.BytesIO())
        v = HuntView("hunt", "boar", 1.0, WINDOW, clock=clock)
        frame(v, term, clock, 100.0)
        frame(v, term, clock, 101.0, flush_delay=0.05)   # slow flush
        press(v, clock, 101.29)                           # 0.29 after draw, 0.24 after flush
        self.assertEqual(v.outcome, "early")
        self.assertAlmostEqual(v.reaction, 0.24)

    def test_inputs_that_count(self):
        for ev in (Key("enter"), Key("space"), Mouse("down", BOX.x + 5, BOX.y + 5)):
            v, term, clock = opened_view()
            press(v, clock, 102.4, ev)
            self.assertEqual(v.outcome, "hit", ev)

    def test_inputs_that_dont_count(self):
        v, term, clock = opened_view()
        for ev in (Key("a"), Key("esc"), Mouse("move", BOX.x + 5, BOX.y + 5),
                   Mouse("up", BOX.x + 5, BOX.y + 5), Mouse("down", 0, 0), Resize(120, 34)):
            press(v, clock, 102.4, ev)
        self.assertIsNone(v.outcome)

    def test_first_letter_uppercase(self):
        self.assertEqual(HuntView("fish", "turtle", 1, WINDOW).letter, "T")
        self.assertEqual(HuntView("hunt", "duck", 1, WINDOW).letter, "D")


class TestAnimations(unittest.TestCase):
    def test_hit_turns_bad_then_fades_out(self):
        v, term, clock = opened_view()
        press(v, clock, 102.4)
        frame(v, term, clock, 102.45)
        self.assertEqual(letter_cell(term, v)[:2], ("D", BAD))
        frame(v, term, clock, 102.4 + HuntView.HIT_HOLD + HuntView.HIT_FADE / 2)
        ch, fg = letter_cell(term, v)[:2]
        self.assertEqual(ch, "D")
        self.assertLess(sum(fg), sum(BAD))
        frame(v, term, clock, 102.4 + HuntView.HIT_HOLD + HuntView.HIT_FADE - 0.001)
        frame(v, term, clock, 102.4 + HuntView.HIT_HOLD + HuntView.HIT_FADE + 0.001)
        self.assertTrue(v.done)
        self.assertEqual(v.result, "hit")

    def test_late_blinks_three_times(self):
        v, term, clock = opened_view()
        frame(v, term, clock, 102.76)                  # late from t=102.75
        seen = []
        t = 102.75
        while not v.done:
            t += 0.01
            frame(v, term, clock, t)
            if not v.done:
                seen.append(letter_cell(term, v)[0] == "D")
        appearances = sum(1 for a, b in zip([False] + seen, seen) if b and not a)
        self.assertEqual(appearances, 3)
        self.assertEqual(v.result, "late")


class FakeUI:
    """Just enough of TerminalUI: term, layout, run(view), log()."""

    def __init__(self, term):
        self.term = term
        self.layout = Layout(term.cols, term.rows)
        self.logged = []

    def log(self, text):
        self.logged.append(text)

    def run(self, view):
        return run_view(self.term, view, self.layout.overlay, [], fps=200)


class FastHunt:
    """Shrink the animation times so a real-time round takes a fraction of a second."""

    def __enter__(self):
        self.saved = {k: getattr(HuntView, k) for k in ("HIT_HOLD", "HIT_FADE", "BLINK", "EARLY_FLASH")}
        for k in self.saved:
            setattr(HuntView, k, 0.01)
        return self

    def __exit__(self, *exc):
        for k, v in self.saved.items():
            setattr(HuntView, k, v)


class TestBufferedInput(unittest.TestCase):
    def setUp(self):
        self.r, self.w = os.pipe()
        self.term = Terminal(120, 34, in_fd=self.r, out=io.BytesIO())

    def tearDown(self):
        os.close(self.r)
        os.close(self.w)

    def test_discard_pending(self):
        os.write(self.w, b"\r \x1b[<0;30;10M\x1b[<0;30;10m")
        discard_pending(self.term)
        self.assertEqual(self.term.read_events(0.0), [])

    def test_buffered_enter_is_not_early(self):
        # Without discarding, this Enter would be read in the first frame -> "early".
        os.write(self.w, b"\r\r ")
        ui = FakeUI(self.term)
        with FastHunt():
            result = hunt_view.hunt(ui, "hunt", "deer", 0.02, (0.0, 0.03))
        self.assertEqual(result, "late")
        self.assertEqual(ui.logged[1], "You found a deer.")
        self.assertNotIn("flush", vars(self.term))          # hook removed

    def test_live_press_is_counted(self):
        ui = FakeUI(self.term)
        w = self.w

        class PressOnAppear(HuntView):
            def frame_flushed(self, t):
                super().frame_flushed(t)
                if self.appeared_at is not None and self.pressed_at is None:
                    os.write(w, b"\r")

        orig = hunt_view.HuntView
        hunt_view.HuntView = PressOnAppear
        try:
            with FastHunt():
                v = hunt_view.play(ui, "fish", "fish", 0.02, (0.0, 0.5))
        finally:
            hunt_view.HuntView = orig
        self.assertEqual(v.result, "hit")
        self.assertGreaterEqual(v.reaction, 0.0)
        self.assertLess(v.reaction, 0.5)


class TestResultView(unittest.TestCase):
    def setUp(self):
        self.term = Terminal(80, 30, out=io.BytesIO())

    def rows(self, rect):
        return ["".join(self.term.get(x, y)[0] for x in range(rect.x, rect.right))
                for y in range(rect.y, rect.bottom)]

    def test_long_result_fits_minimum_box(self):
        text = ("You hit the turtle!\nYou ate the turtle and eased your hunger.\n"
                "You also found 3 turtleshell shards.\nYou are: Satisfied")
        v = ResultView("fish", text)
        v.draw(self.term, BOX, 0.0)
        screen = "\n".join(self.rows(BOX))
        for part in ("You hit the turtle!", "turtleshell shards.", "You are: Satisfied",
                     "Continue", "@"):
            self.assertIn(part, screen)
        btn = v.group.buttons[0].rect
        self.assertLessEqual(btn.bottom, BOX.bottom - 1)

    def test_enter_continues(self):
        v = ResultView("hunt", "You missed!\nThe deer got away.")
        v.on_event(Key("enter"))                  # before the first draw: ignored safely
        self.assertFalse(v.done)
        v.draw(self.term, BOX, 0.0)
        v.on_event(Key("enter"))
        self.assertTrue(v.done)

    def test_click_continues(self):
        v = ResultView("hunt", "You missed!")
        v.draw(self.term, BOX, 0.0)
        b = v.group.buttons[0].rect
        v.on_event(Mouse("down", b.x + 2, b.y + 1))
        self.assertFalse(v.done)
        v.on_event(Mouse("up", b.x + 2, b.y + 1))
        self.assertTrue(v.done)

    def test_hunt_result_uses_last_kind(self):
        hunt_view._last_kind = "fish"
        seen = []

        class UI:
            term = None

            def run(self, view):
                seen.append(view)

        hunt_view.hunt_result(UI(), "x")
        self.assertEqual(seen[0].kind, "fish")


class TestInstructions(unittest.TestCase):
    def test_text_in_bottom_half(self):
        term = Terminal(80, 30, out=io.BytesIO())
        for kind, word in (("hunt", "bow"), ("fish", "spear")):
            v = HuntView(kind, "deer", 1, WINDOW)
            term.clear()
            v.draw(term, BOX, 0.0)
            geo = hunt_view._Geometry(BOX)
            bottom = " ".join("".join(term.get(x, y)[0] for x in range(BOX.x + 1, BOX.right - 1)).strip()
                              for y in range(geo.mid + 1, BOX.bottom - 1))
            self.assertIn(word, bottom)
            self.assertIn("Press Enter, Space or click", " ".join(bottom.split()))
            self.assertEqual(term.get(geo.player_x, geo.figure_y)[:2], ("@", TEXT))


if __name__ == "__main__":
    unittest.main()
