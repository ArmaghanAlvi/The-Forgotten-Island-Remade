"""Tests for ui.term (input parser, diff renderer, dims) and ui.loop. No TTY needed."""

import io
import os
import re
import time
import unittest

from ui.layout import Rect
from ui.loop import Key, Mouse, Resize, Tween, View, fade, run_view, wait
from ui.term import BLACK, TEXT, InputParser, Terminal


def parse(*chunks):
    p = InputParser()
    out = []
    for c in chunks:
        out.extend(p.feed(c))
    return out, p


class TestInputParser(unittest.TestCase):
    def test_simple_keys(self):
        evs, _ = parse(b"a Z\t\x7f\x08\r")
        self.assertEqual([e.name for e in evs], ["a", "space", "Z", "tab", "backspace", "backspace", "enter"])

    def test_enter_cr_lf_and_crlf(self):
        evs, _ = parse(b"\r", b"\n", b"\n", b"\r\n")
        # CR then LF (split across reads) is one Enter; a lone LF is one Enter.
        self.assertEqual([e.name for e in evs], ["enter", "enter", "enter"])

    def test_arrows_csi_and_ss3(self):
        evs, _ = parse(b"\x1b[A\x1b[B\x1b[C\x1b[D\x1bOA\x1b[1;5D")
        self.assertEqual([e.name for e in evs], ["up", "down", "right", "left", "up", "left"])

    def test_shift_tab_and_unknown_sequences_ignored(self):
        evs, _ = parse(b"\x1b[Z\x1b[3~\x1b[I\x1b[15~x")
        self.assertEqual([e.name for e in evs], ["shift-tab", "x"])

    def test_utf8_printable(self):
        evs, _ = parse("é".encode()[:1], "é".encode()[1:])
        self.assertEqual(evs, [Key("é")])

    def test_ctrl_c_is_reported(self):
        evs, _ = parse(b"\x03")
        self.assertEqual(evs, [Key("ctrl-c")])

    def test_sgr_mouse(self):
        evs, _ = parse(b"\x1b[<0;10;5M\x1b[<0;10;5m\x1b[<35;1;1M\x1b[<32;3;4M\x1b[<64;7;8M\x1b[<65;7;8M")
        self.assertEqual(evs, [
            Mouse("down", 9, 4), Mouse("up", 9, 4), Mouse("move", 0, 0),
            Mouse("move", 2, 3), Mouse("wheel_up", 6, 7), Mouse("wheel_down", 6, 7),
        ])

    def test_right_button_ignored(self):
        evs, _ = parse(b"\x1b[<2;5;5M\x1b[<2;5;5m")
        self.assertEqual(evs, [])

    def test_mouse_split_across_reads(self):
        seq = b"\x1b[<0;120;34M"
        for cut in range(1, len(seq)):
            evs, p = parse(seq[:cut], seq[cut:])
            self.assertEqual(evs, [Mouse("down", 119, 33)], f"cut at {cut}")
            self.assertFalse(p.pending)

    def test_every_byte_separately(self):
        data = b"\x1b[A" + b"\x1b[<35;2;3M" + b"q" + b"\x1bOB"
        evs, _ = parse(*(data[i:i + 1] for i in range(len(data))))
        self.assertEqual(evs, [Key("up"), Mouse("move", 1, 2), Key("q"), Key("down")])

    def test_lone_esc_waits_then_flushes(self):
        evs, p = parse(b"\x1b")
        self.assertEqual(evs, [])
        self.assertTrue(p.pending)
        self.assertEqual(p.flush(), [Key("esc")])
        self.assertFalse(p.pending)

    def test_partial_sequence_flushes_as_esc(self):
        evs, p = parse(b"\x1b[<0;1")
        self.assertEqual(evs, [])
        self.assertEqual(p.flush(), [Key("esc")])

    def test_esc_followed_by_key(self):
        evs, _ = parse(b"\x1bq")
        self.assertEqual(evs, [Key("esc"), Key("q")])

    def test_double_esc(self):
        evs, p = parse(b"\x1b\x1b")
        self.assertEqual(evs, [Key("esc")])
        self.assertEqual(p.flush(), [Key("esc")])

    def test_legacy_x10_mouse_skipped(self):
        evs, _ = parse(b"\x1b[M", b" !!", b"k")
        self.assertEqual(evs, [Key("k")])


class TestReadEvents(unittest.TestCase):
    """read_events on a pipe: real select/read without a TTY."""

    def setUp(self):
        self.r, self.w = os.pipe()
        self.term = Terminal(20, 5, in_fd=self.r, out=io.BytesIO())

    def tearDown(self):
        os.close(self.r)
        os.close(self.w)

    def test_split_sequence_across_writes(self):
        os.write(self.w, b"\x1b[<0;3")
        self.assertEqual(self.term.read_events(0.0), [])
        os.write(self.w, b";2M")
        self.assertEqual(self.term.read_events(0.1), [Mouse("down", 2, 1)])

    def test_lone_esc_after_timeout(self):
        os.write(self.w, b"\x1b")
        t0 = time.monotonic()
        evs = self.term.read_events(0.5)
        self.assertEqual(evs, [Key("esc")])
        self.assertLess(time.monotonic() - t0, 0.3)

    def test_ctrl_c_raises(self):
        os.write(self.w, b"\x03")
        with self.assertRaises(KeyboardInterrupt):
            self.term.read_events(0.1)

    def test_timeout_with_no_input(self):
        t0 = time.monotonic()
        self.assertEqual(self.term.read_events(0.05), [])
        self.assertGreaterEqual(time.monotonic() - t0, 0.04)

    def test_resize_event(self):
        self.term._resized = True
        self.term._query_size = lambda fallback: (30, 8)
        self.assertEqual(self.term.read_events(0.0), [Resize(30, 8)])
        self.assertEqual((self.term.cols, self.term.rows), (30, 8))


def strip_sync(data: bytes) -> bytes:
    return data.replace(b"\x1b[?2026h", b"").replace(b"\x1b[?2026l", b"")


class TestDiffRenderer(unittest.TestCase):
    def setUp(self):
        self.out = io.BytesIO()
        self.term = Terminal(20, 5, out=self.out)

    def take(self):
        data = self.out.getvalue()
        self.out.seek(0)
        self.out.truncate()
        return data

    def test_first_flush_paints_everything(self):
        self.term.flush()
        data = strip_sync(self.take())
        self.assertEqual(data.count(b" "), 20 * 5)
        self.assertIn(b"\x1b[0;38;2;220;220;220;48;2;0;0;0m", data)

    def test_idle_flush_sends_nothing(self):
        self.term.flush()
        self.take()
        self.term.put(0, 0, " ")       # same as before
        self.term.flush()
        self.assertEqual(self.take(), b"")

    def test_single_change_sends_one_short_run(self):
        self.term.flush()
        self.take()
        self.term.put(5, 2, "hi", fg=(255, 0, 0))
        self.term.flush()
        data = strip_sync(self.take())
        self.assertEqual(data, b"\x1b[3;6H\x1b[38;2;255;0;0mhi")

    def test_pen_state_carries_over(self):
        self.term.flush()
        self.term.put(0, 0, "a", fg=(1, 2, 3))
        self.term.flush()
        self.take()
        self.term.put(0, 1, "b", fg=(1, 2, 3))
        self.term.flush()
        self.assertEqual(strip_sync(self.take()), b"\x1b[2;1Hb")

    def test_bold_and_background(self):
        self.term.flush()
        self.take()
        self.term.put(0, 0, "X", fg=TEXT, bg=(9, 9, 9), bold=True)
        self.term.flush()
        self.assertEqual(strip_sync(self.take()), b"\x1b[1;1H\x1b[1;48;2;9;9;9mX")

    def test_two_runs_same_row_use_cursor_forward(self):
        self.term.flush()
        self.take()
        self.term.put(0, 0, "a")
        self.term.put(10, 0, "b")
        self.term.flush()
        self.assertEqual(strip_sync(self.take()), b"\x1b[1;1Ha\x1b[9Cb")

    def test_small_gap_is_rewritten(self):
        self.term.flush()
        self.take()
        self.term.put(0, 0, "a")
        self.term.put(3, 0, "b")
        self.term.flush()
        self.assertEqual(strip_sync(self.take()), b"\x1b[1;1Ha  b")

    def test_spaces_do_not_switch_foreground(self):
        self.term.flush()
        self.take()
        self.term.put(0, 0, "a b", fg=(200, 0, 0))
        self.term.put(1, 0, " ", fg=(0, 200, 0))   # space with another fg: invisible difference
        self.term.flush()
        self.assertEqual(strip_sync(self.take()), b"\x1b[1;1H\x1b[38;2;200;0;0ma b")

    def test_put_clips_and_keeps_bg(self):
        self.term.fill(Rect(0, 0, 20, 1), bg=(5, 5, 5))
        self.term.put(18, 0, "abcd")
        self.term.put(-2, 0, "xyz")
        self.assertEqual(self.term.get(0, 0), ("z", TEXT, (5, 5, 5), False))
        self.assertEqual(self.term.get(19, 0)[0], "b")
        self.term.put(0, 10, "off screen")      # no error

    def test_dim_scales_colors_at_flush(self):
        self.term.flush()
        self.take()
        self.term.put(0, 0, "a", fg=(200, 100, 50), bg=(100, 100, 100))
        self.term.set_dim(Rect(0, 0, 1, 1), 0.5)
        self.term.flush()
        self.assertEqual(strip_sync(self.take()), b"\x1b[1;1H\x1b[38;2;100;50;25;48;2;50;50;50ma")
        # The buffer itself keeps the real colors.
        self.assertEqual(self.term.get(0, 0)[1], (200, 100, 50))
        self.term.set_dim(Rect(0, 0, 1, 1), 1.0)
        self.term.flush()
        self.assertIn(b"38;2;200;100;50", self.take())

    def test_dim_to_black(self):
        self.term.put(0, 0, "a", fg=(200, 100, 50))
        self.term.set_dim(None, 0.0)
        self.assertTrue(all(c[1] == BLACK and c[2] == BLACK for c in self.term._effective_row(0)))

    def test_full_redraw_and_resize_repaint_everything(self):
        self.term.flush()
        self.take()
        self.term.full_redraw()
        self.term.flush()
        self.assertEqual(strip_sync(self.take()).count(b" "), 100)
        self.term.resize(10, 3)
        self.term.flush()
        self.assertEqual(strip_sync(self.take()).count(b" "), 30)

    def test_counters(self):
        self.term.flush()
        n = self.term.bytes_sent
        self.assertGreater(n, 0)
        self.term.flush()
        self.assertEqual(self.term.bytes_sent, n)
        self.assertEqual(self.term.frames_sent, 1)

    def test_last_column_resets_cursor(self):
        self.term.flush()
        self.take()
        self.term.put(19, 0, "x")
        self.term.put(0, 1, "y")
        self.term.flush()
        self.assertEqual(strip_sync(self.take()), b"\x1b[1;20Hx\x1b[2;1Hy")

    def test_screen_bytes_reproduce_buffer(self):
        """Replaying several diff frames onto a simulated screen gives the buffer."""
        screen = [[" "] * 20 for _ in range(5)]

        def apply(data):
            pos = [0, 0]
            for m in re.finditer(rb"\x1b\[(\d+);(\d+)H|\x1b\[(\d*)C|\x1b\[[0-9;?]*[mhl]|(.)", data, re.S):
                if m.group(1):
                    pos = [int(m.group(2)) - 1, int(m.group(1)) - 1]
                elif m.group(3) is not None:
                    pos[0] += int(m.group(3) or 1)
                elif m.group(4):
                    screen[pos[1]][pos[0]] = m.group(4).decode()
                    pos[0] += 1

        for k in range(5):
            self.term.put(k * 3, k, f"f{k}")
            self.term.put(0, (k + 2) % 5, "#" * (k + 1))
            self.term.flush()
            apply(self.take())
        for y in range(5):
            self.assertEqual("".join(screen[y]), "".join(self.term.get(x, y)[0] for x in range(20)))


# --------------------------------------------------------------------------
# Loop
# --------------------------------------------------------------------------

class FakeClock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


class ScriptedTerm(Terminal):
    """A Terminal whose input is a list of event batches; time is a FakeClock."""

    def __init__(self, clock, batches, cols=40, rows=10):
        super().__init__(cols, rows, out=io.BytesIO())
        self.clock = clock
        self.batches = list(batches)
        self.flushes = 0

    def read_events(self, timeout):
        self.clock.now += max(timeout, 0.001)
        return self.batches.pop(0) if self.batches else []

    def poll_resize(self):
        return None

    def flush(self):
        self.flushes += 1
        super().flush()


class Recorder(View):
    def __init__(self, stop_after=None):
        self.events = []
        self.draws = 0
        self.stop_after = stop_after

    def draw(self, term, rect, now):
        self.draws += 1
        term.put(rect.x, rect.y, "V")

    def on_event(self, ev):
        self.events.append(ev)
        if isinstance(ev, Key) and ev.name == "enter":
            self.done, self.result = True, "picked"


class TestLoop(unittest.TestCase):
    def test_tween(self):
        tw = Tween(0, 10, 2.0, now=5.0)
        self.assertEqual(tw.value(5.0), 0)
        self.assertEqual(tw.value(6.0), 5)
        self.assertEqual(tw.value(9.0), 10)
        self.assertFalse(tw.done(6.9))
        self.assertTrue(tw.done(7.0))
        self.assertEqual(Tween(1, 0, 0, now=0).value(0), 0)
        self.assertEqual(Tween(0, 1, 1, 0, ease=lambda p: p * p).value(0.5), 0.25)

    def test_run_view_draws_background_and_returns_result(self):
        clock = FakeClock()
        term = ScriptedTerm(clock, [[], [Key("x")], [Key("enter")]])
        seen = []
        view = Recorder()
        res = run_view(term, view, Rect(2, 2, 5, 5), [lambda t, now: seen.append(now)], clock=clock)
        self.assertEqual(res, "picked")
        self.assertEqual(view.events, [Key("x"), Key("enter")])
        self.assertTrue(seen and view.draws >= 1)
        self.assertEqual(term.get(2, 2)[0], "V")

    def test_run_view_discard_input_keeps_moves_and_resizes(self):
        clock = FakeClock()
        evs = [Key("a"), Mouse("down", 1, 1), Mouse("move", 3, 3), Resize(40, 10), Mouse("wheel_up", 0, 0)]
        term = ScriptedTerm(clock, [evs])

        class StopView(Recorder):
            def tick(self, now):
                if self.events:
                    self.done = True

        view = StopView()
        run_view(term, view, Rect(0, 0, 3, 3), [], discard_input=True, clock=clock)
        self.assertEqual(view.events, [Mouse("move", 3, 3), Resize(40, 10)])

    def test_run_view_rect_callable(self):
        clock = FakeClock()
        term = ScriptedTerm(clock, [[Key("enter")]])
        view = Recorder()
        run_view(term, view, lambda: Rect(7, 1, 2, 2), [], clock=clock)
        self.assertEqual(term.get(7, 1)[0], "V")

    def test_run_view_returns_at_once_when_done(self):
        clock = FakeClock()
        term = ScriptedTerm(clock, [])
        view = Recorder()
        view.done, view.result = True, 42
        self.assertEqual(run_view(term, view, Rect(0, 0, 1, 1), [], clock=clock), 42)
        self.assertEqual(view.draws, 0)

    def test_run_view_frame_rate(self):
        clock = FakeClock()
        term = ScriptedTerm(clock, [])

        class Timed(Recorder):
            def tick(self, now):
                if now >= 101.0:
                    self.done = True

        view = Timed()
        run_view(term, view, Rect(0, 0, 1, 1), [], fps=30, clock=clock)
        self.assertTrue(28 <= view.draws <= 32, view.draws)

    def test_wait_discards_input_and_lasts(self):
        clock = FakeClock()
        term = ScriptedTerm(clock, [[Key("enter")], [Mouse("down", 0, 0)]])
        frames = []
        wait(term, 0.5, [lambda t, now: frames.append(now)], clock=clock)
        self.assertGreaterEqual(clock.now, 100.5)
        self.assertLess(clock.now, 100.6)
        self.assertEqual(term.batches, [])         # input was read and thrown away
        self.assertTrue(10 <= len(frames) <= 18)

    def test_wait_zero_draws_one_frame(self):
        clock = FakeClock()
        term = ScriptedTerm(clock, [])
        frames = []
        wait(term, 0, [lambda t, now: frames.append(now)], clock=clock)
        self.assertEqual(len(frames), 1)

    def test_fade_steps_and_final_dim(self):
        clock = FakeClock()
        term = ScriptedTerm(clock, [])
        rect = Rect(0, 0, 4, 4)
        factors = []
        term.put(0, 0, "a", fg=(200, 200, 200))

        def layer(t, now):
            t.put(0, 0, "a", fg=(200, 200, 200))

        orig = term.set_dim

        def spy(r, f):
            factors.append(round(f, 3))
            orig(r, f)

        term.set_dim = spy
        fade(term, rect, 1.0, 0.0, [layer], duration=0.6, steps=8, clock=clock)
        distinct = sorted(set(factors), reverse=True)
        self.assertEqual(distinct[0], 1.0)
        self.assertEqual(distinct[-1], 0.0)
        self.assertTrue(6 <= len(distinct) <= 9, distinct)
        self.assertEqual(term._effective_row(0)[0][1], (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
