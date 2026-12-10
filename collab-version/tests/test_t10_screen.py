"""T10: the screen side of the Step 4 polish.

Gaps between story lines, auto_wait, centered endings, fades between modes,
day_reset, the combat hover text and the Combat stats panel. T9's functions
(game.state.auto_wait, game.mechanics.combat_stats / format_combat_help) are
replaced by fakes here, or removed to test the fallbacks, so these tests pass
before and after the T9 merge.

No TTY needed: the Terminal runs on a pipe (input) and a BytesIO (output), with a
clock that steps forward on every read so waits finish at once.
"""

import io
import os
import unittest
from unittest import mock

import game.mechanics
import game.state
from game.state import AUTO_SPEED, GameState
from ui import combat_view, tui
from ui.layout import Layout, Rect
from ui.scene_pane import (COMBAT_PANEL_TITLE, ScenePane, combat_panel_lines,
                           draw_combat_stats)
from ui.story_pane import WAIT_MARK, StoryPane
from ui.term import BAD, BLOCK, FOCUS, GOOD, TEXT, Terminal
from ui.tui import TerminalUI, hour_steps, parse_time
from ui.widgets import BIG_FONT_ROWS, big_text, crack_cells, draw_tooltip


class StepClock:
    def __init__(self, step=0.05):
        self.now = 1000.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


def fmt(n):
    n = round(float(n), 2)
    return str(int(n)) if n.is_integer() else str(n)


# Fakes for T9's interfaces (the shapes in the T9 ticket's "Shared with T10")
FAKE_STATS = {
    "attack": 8.0, "block": 2.0, "heal": 5.0, "focus": 5.0, "armor": 5.0,
    "gear": [{"slot": "Weapon", "name": "Magic Spear", "effect": "8 attack, +5 focus"},
             {"slot": "Armor", "name": "Magic Tunic", "effect": "5 armor, heal 5"}],
}
FAKE_TEMPLATES = {
    "attack": "Attack - deal damage [{attack}]",
    "block": "Block - block damage [{block}]",
    "heal": "Heal - recover health [{heal}]",
    "focus": "Focus - increase damage for one turn [+{focus}]",
    "run": "Run - try to escape the battle",
}


def fake_combat_stats(state):
    return {k: (list(v) if isinstance(v, list) else v) for k, v in FAKE_STATS.items()}


def fake_format_combat_help(stats):
    nums = {k: fmt(v) for k, v in stats.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return {k: v.format(**nums) for k, v in FAKE_TEMPLATES.items()}


class UITest(unittest.TestCase):
    cols, rows = 120, 34
    clock_step = 0.05

    def setUp(self):
        self.r, self.w = os.pipe()
        self.out = io.BytesIO()
        self.term = Terminal(self.cols, self.rows, in_fd=self.r, out=self.out)
        self.state = GameState()
        self.ui = TerminalUI(self.term, clock=StepClock(self.clock_step))
        self.ui.start(self.state)
        self.frames = []                 # dims after every flush
        real_flush = self.term.flush

        def flush():
            real_flush()
            self.frames.append(dict(self.term._dims))
        self.term.flush = flush

    def tearDown(self):
        del self.term.flush
        self.ui.stop()
        os.close(self.r)
        os.close(self.w)

    def send(self, data: bytes):
        os.write(self.w, data)

    def text(self, rect):
        return "\n".join("".join(self.term.get(x, y)[0] for x in range(rect.x, rect.right))
                         for y in range(rect.y, rect.bottom))

    def story_rows(self):
        return [r[0] for r in self.ui.story_pane.wrapped()]


def key(rect):
    return (rect.x, rect.y, rect.w, rect.h)


# ---------------------------------------------------------------------------------------
# 1. Gap between story lines
# ---------------------------------------------------------------------------------------
class TestGaps(UITest):
    def test_story_timed_line_and_log_get_one_empty_row(self):
        self.ui.story("a story line", 0)
        self.ui.timed_line("a timed line", 0)
        self.ui.log("a log line")
        self.assertEqual(self.story_rows(), ["a story line", "", "a timed line", "", "a log line", ""])

    def test_dots_stay_together_and_banners_get_no_gap(self):
        self.ui.log("before")
        self.ui.dots(3, 0)
        self.ui.banner("\n+--+\n|  |\n+--+\n")
        self.ui.log("after")
        self.assertEqual(self.story_rows(), ["before", "", ".", ".", ".", "", "+--+", "|  |", "+--+",
                                       "after", ""])

    def test_ending_gap_banner_is_eight_empty_rows(self):
        self.ui.banner("\n" * 8)
        self.assertEqual(self.story_rows(), [""] * 8)

    def test_wrapped_line_gets_one_gap_after_all_its_rows(self):
        pane = StoryPane(Rect(1, 0, 20, 10))
        pane.add("the quick brown fox jumps over the lazy dog", gap=True)
        self.assertEqual([r[0] for r in pane.wrapped()],
                         ["the quick brown fox", "jumps over the lazy", "dog", ""])

    def test_scrolling_counts_the_gaps(self):
        pane = StoryPane(Rect(1, 0, 20, 6))
        for i in range(10):
            pane.add(f"line {i}", gap=True)
        self.assertEqual(pane.max_scroll(), 20 - 6)
        pane.scroll = pane.max_scroll()
        self.assertEqual([r[0] for r in pane.visible_rows()],
                         ["line 0", "", "line 1", "", "line 2", ""])
        pane.scroll = 1
        self.assertEqual(pane.visible_rows()[-1][0], "line 9")

    def test_history_limit_with_gaps(self):
        pane = StoryPane(Rect(1, 0, 20, 6))
        with mock.patch("ui.story_pane.HISTORY_LIMIT", 6):
            for i in range(5):
                pane.add(f"line {i}", gap=True)
        self.assertEqual([r[0] for r in pane.wrapped()],
                         ["line 2", "", "line 3", "", "line 4", ""])

    def test_manual_wait_mark_is_on_the_text_row_not_the_gap(self):
        self.state.text_mode = "manual"
        pane = self.ui.story_pane
        pane.add("waiting here", gap=True)
        pane.waiting = True
        self.ui._render()
        n = len(pane.visible_rows())
        y = n - 2
        x = pane.rect.x + len("waiting here")
        self.assertEqual(self.text(Rect(x, y, len(WAIT_MARK), 1)), WAIT_MARK)
        self.assertEqual(self.text(Rect(pane.rect.x, n - 1, 20, 1)).strip(), "")

    def test_continue_button_below_the_gap(self):
        pane = self.ui.story_pane
        self.ui.log("one line")
        group = pane.show_continue("Continue")
        self.ui._render()
        self.assertEqual(group.buttons[0].rect.y, 2)      # line, gap, button
        pane.hide_continue()


# ---------------------------------------------------------------------------------------
# 2. Auto timing
# ---------------------------------------------------------------------------------------
class TestAutoWait(UITest):
    def waits(self, call):
        seen = []
        real_run = self.ui.run

        def run(view, discard_input=False):
            seen.append(getattr(view, "seconds", None))
            return real_run(view, discard_input)

        with mock.patch.object(self.ui, "run", run):
            call()
        return seen

    def test_story_uses_game_state_auto_wait(self):
        calls = []

        def fake_auto_wait(text, delay):
            calls.append((text, delay))
            return 0.123

        with mock.patch.object(game.state, "auto_wait", fake_auto_wait, create=True):
            seen = self.waits(lambda: self.ui.story("You wake up.", 3))
        self.assertEqual(calls, [("You wake up.", 3)])
        self.assertEqual(seen, [0.123])

    def test_fallback_without_auto_wait(self):
        with mock.patch.dict(game.state.__dict__):
            game.state.__dict__.pop("auto_wait", None)
            seen = self.waits(lambda: self.ui.story("You wake up.", 3))
            self.assertAlmostEqual(tui.auto_wait("x", 2), 2 * AUTO_SPEED)
        self.assertAlmostEqual(seen[0], 3 * AUTO_SPEED)

    def test_manual_mode_does_not_use_it(self):
        self.state.text_mode = "manual"
        fake = mock.Mock(return_value=5.0)
        self.send(b"\r")
        with mock.patch.object(game.state, "auto_wait", fake, create=True):
            self.ui.story("manual", 3)
        fake.assert_not_called()


# ---------------------------------------------------------------------------------------
# 3. Centered endings
# ---------------------------------------------------------------------------------------
BANNER = "\n   /\\   \n  /  \\  trailing   \n /____\\\\ \n"


class TestCentering(unittest.TestCase):
    def pane(self, width):
        p = StoryPane(Rect(1, 0, width, 30))
        p.set_centered(True)
        return p

    def test_banner_centered_as_one_block_at_two_widths(self):
        lines = BANNER.split("\n")[1:-1]
        block_w = max(len(l.rstrip()) for l in lines)
        for width in (118, 80):
            p = self.pane(width)
            p.add_block(BANNER)
            rows = p.wrapped()
            x = (width - block_w) // 2
            self.assertEqual([r.x for r in rows], [x] * len(lines), width)
            # drawn exactly as written: no stripped backslashes or trimmed spaces
            self.assertEqual([r.text for r in rows], lines, width)

    def test_text_lines_wrap_at_min_100_and_center_one_by_one(self):
        text = " ".join(["word"] * 60)
        for width, wrap in ((118, 100), (80, 76)):
            p = self.pane(width)
            p.add(text, gap=True)
            rows = p.wrapped()
            self.assertEqual(rows[-1].text, "")
            for r in rows[:-1]:
                self.assertLessEqual(len(r.text), wrap)
                self.assertEqual(r.x, (width - len(r.text)) // 2, (width, r.text))
            self.assertTrue(any(len(r.text) > wrap - 5 for r in rows[:-1]))

    def test_dots_are_centered(self):
        p = self.pane(118)
        p.add(".")
        self.assertEqual(p.wrapped()[0].x, (118 - 1) // 2)

    def test_wide_banner_starts_at_the_left_and_is_cropped(self):
        p = self.pane(20)
        p.add_block("x" * 30)
        self.assertEqual((p.wrapped()[0].x, p.wrapped()[0].text), (0, "x" * 20))

    def test_not_centered_outside_ending_mode(self):
        p = StoryPane(Rect(1, 0, 58, 30))
        p.add_block(BANNER)
        p.add("hello")
        self.assertEqual({r.x for r in p.wrapped()}, {0})


class TestCenteredOnScreen(UITest):
    def test_ending_mode_centers_and_the_mark_follows_its_line(self):
        ui = self.ui
        ui.ending_mode(True)
        self.assertTrue(ui.story_pane.centered)
        ui.banner(BANNER)
        ui.story_pane.add("The End", gap=True)
        ui.story_pane.waiting = True
        ui._render()
        story = ui.layout.story
        rows = ui.story_pane.visible_rows()
        line_y = len(rows) - 2
        x = story.x + (story.w - len("The End")) // 2
        self.assertEqual(self.text(Rect(x, line_y, 7 + len(WAIT_MARK), 1)), "The End" + WAIT_MARK)
        block_w = max(len(line.rstrip()) for line in BANNER.split("\n"))   # 16
        top = story.x + (story.w - block_w) // 2
        self.assertEqual(self.text(Rect(top, 0, 8, 1)), "   /\\   ")
        self.assertEqual(self.text(Rect(top, 1, 16, 1)), "  /  \\  trailing")
        ui.story_pane.waiting = False
        ui.ending_mode(False)
        self.assertFalse(ui.story_pane.centered)


# ---------------------------------------------------------------------------------------
# 4. Fades between modes
# ---------------------------------------------------------------------------------------
class TestModeFades(UITest):
    def screen_key(self):
        return (0, 0, self.term.cols, self.term.rows)

    def test_ending_mode_fades_out_and_in_and_restores_dims(self):
        self.ui.ending_mode(True)
        factors = [f[self.screen_key()] for f in self.frames if self.screen_key() in f]
        self.assertIn(0.0, factors)
        self.assertTrue(any(0.0 < f < 1.0 for f in factors))
        black = factors.index(0.0)
        self.assertTrue(any(0.0 < f < 1.0 for f in factors[:black]))    # fading out
        self.assertTrue(any(0.0 < f < 1.0 for f in factors[black:]))    # fading in
        self.assertEqual(self.term._dims, {})
        self.assertIsNone(self.ui.layout.right)

        self.frames.clear()
        self.ui.ending_mode(False)
        self.assertTrue(any(f.get(self.screen_key()) == 0.0 for f in self.frames))
        self.assertEqual(self.term._dims, {})
        self.assertIsNotNone(self.ui.layout.right)

    def test_no_fade_when_the_mode_does_not_change(self):
        self.ui.ending_mode(False)
        self.assertFalse(any(self.screen_key() in f for f in self.frames))

    def test_ending_mode_after_death_clears_the_dark_half(self):
        self.ui.death()
        self.ui.ending_mode(True)
        self.assertEqual(self.term._dims, {})
        self.assertFalse(self.ui._dark)

    def test_start_begins_black_and_fades_in(self):
        r, w = os.pipe()
        term = Terminal(120, 34, in_fd=r, out=io.BytesIO())
        frames = []
        real_flush = term.flush

        def flush():
            real_flush()
            frames.append(dict(term._dims))
        term.flush = flush
        ui = TerminalUI(term, clock=StepClock())
        try:
            ui.start(GameState())
            screen = (0, 0, 120, 34)
            factors = [f.get(screen, 1.0) for f in frames]
            self.assertLessEqual(factors[0], 0.25)            # (the step clock skips step 0)
            self.assertEqual(factors, sorted(factors))        # only gets brighter
            self.assertTrue(any(0.0 < f < 1.0 for f in factors))
            self.assertEqual(term._dims, {})
        finally:
            ui.stop()
            os.close(r)
            os.close(w)


# ---------------------------------------------------------------------------------------
# 5. day_reset
# ---------------------------------------------------------------------------------------
class TestHourSteps(unittest.TestCase):
    def test_midnight_back_to_six(self):
        times, durations = hour_steps("12:00 AM", "6:00 AM")
        self.assertEqual(len(times), 19)
        self.assertEqual(times[:3], ["12:00 AM", "11:00 PM", "10:00 PM"])
        self.assertIn("12:00 PM", times)
        self.assertEqual(times[-2:], ["7:00 AM", "6:00 AM"])
        self.assertEqual(len(durations), 18)

    def test_durations_shrink_then_stop_at_the_floor(self):
        _, d = hour_steps("12:00 AM", "6:00 AM")
        self.assertAlmostEqual(d[0], 0.7)
        self.assertAlmostEqual(d[1], 0.7 * 0.8)
        floor_at = d.index(min(d))
        for a, b in zip(d[:floor_at], d[1:floor_at + 1]):
            self.assertLess(b, a)
        self.assertAlmostEqual(min(d), 0.08)
        self.assertTrue(all(abs(x - 0.08) < 1e-9 for x in d[floor_at:]))
        self.assertGreater(len(d) - floor_at, 3)          # several steps at the floor

    def test_parse_time(self):
        self.assertEqual(parse_time("12:00 AM"), 0)
        self.assertEqual(parse_time("6:00 AM"), 360)
        self.assertEqual(parse_time("12:00 PM"), 720)
        self.assertEqual(parse_time("11:00 PM"), 23 * 60)
        self.assertIsNone(parse_time("noon"))

    def test_unreadable_times_still_show_both(self):
        self.assertEqual(hour_steps("late", "early")[0], ["late", "early"])


class TestBigFontAndCrack(unittest.TestCase):
    def test_big_text_has_every_needed_character(self):
        for text in ("12:00 AM", "11:00 PM", "6:00 AM", "3/14/22", "0123456789"):
            rows = big_text(text)
            self.assertEqual(len(rows), BIG_FONT_ROWS)
            self.assertEqual(len({len(r) for r in rows}), 1, text)
            self.assertTrue(all(set(r) <= {" ", "█"} for r in rows))
        self.assertLessEqual(len(big_text("12:00 AM")[0]), Layout(120, 34).right.w)

    def test_crack_starts_at_one_point_and_reaches_the_edges(self):
        w, h = 59, 34
        cells = crack_cells(w, h, seed=1)
        self.assertEqual(cells[0][3], 0.0)
        self.assertEqual(cells[-1][3], 1.0)
        self.assertTrue(all(0 <= x < w and 0 <= y < h for x, y, _, _ in cells))
        self.assertTrue(set(ch for _, _, ch, _ in cells) <= set("/\\|_-*"))
        xs = [x for x, _, _, _ in cells]
        ys = [y for _, y, _, _ in cells]
        self.assertTrue(min(xs) == 0 or max(xs) == w - 1 or min(ys) == 0 or max(ys) == h - 1)
        self.assertEqual(cells, crack_cells(w, h, seed=1))       # same seed, same crack

    def test_crack_does_not_touch_the_game_random(self):
        import random
        random.seed(5)
        a = random.random()
        random.seed(5)
        crack_cells(40, 20, seed=3)
        self.assertEqual(random.random(), a)


class TestDayReset(UITest):
    clock_step = 0.1

    def run_reset(self, date):
        shown = []
        real = tui.draw_big_text

        def record(term, rect, text, fg=None):
            if not shown or shown[-1] != text:
                shown.append(text)
            real(term, rect, text, fg)

        crack_frames = []
        real_call = tui._CrackLayer.__call__

        def crack_call(layer, term, now):
            crack_frames.append(now)
            real_call(layer, term, now)

        self.blotch_frames = []          # bytes sent by each frame of the blotch phase
        real_flush = self.term.flush

        def flush():
            before = len(self.out.getvalue())
            real_flush()
            if isinstance(self.ui._right_layer, tui._BlotchLayer):
                self.blotch_frames.append(len(self.out.getvalue()) - before)
        self.term.flush = flush
        with mock.patch.object(tui, "draw_big_text", record), \
                mock.patch.object(tui._CrackLayer, "__call__", crack_call):
            self.ui.day_reset("12:00 AM", "6:00 AM", date)
        self.term.flush = real_flush
        return shown, crack_frames

    def test_phases_with_a_date(self):
        story = self.ui.layout.story
        self.ui.log("the story stays")
        shown, crack = self.run_reset("3/14/22")
        times, _ = hour_steps("12:00 AM", "6:00 AM")
        self.assertGreater(len(crack), 5)
        self.assertEqual(shown, times + ["3/14/22"])
        self.assertFalse(any(key(story) in f for f in self.frames))
        right = key(self.ui.layout.right)
        self.assertTrue(any(f.get(right) == 0.0 for f in self.frames))
        self.assertTrue(self.ui._dark)
        self.assertIsNone(self.ui._right_layer)
        self.assertGreater(len(self.blotch_frames), 5)          # the blotch phase ran

    def test_phases_without_a_date(self):
        shown, crack = self.run_reset(None)
        times, _ = hour_steps("12:00 AM", "6:00 AM")
        self.assertEqual(shown, times)
        self.assertGreater(len(crack), 5)
        self.assertGreater(len(self.blotch_frames), 5)

    def test_blotches_come_between_crack_and_clock_and_end_black(self):
        order = []
        real_corrupt = tui._BlotchLayer.__call__
        real_crack = tui._CrackLayer.__call__
        real_big = tui.draw_big_text
        right_at_clock = []

        def corrupt(layer, term, rect, now):
            order.append("blotches")
            real_corrupt(layer, term, rect, now)

        def crack(layer, term, now):
            order.append("crack")
            real_crack(layer, term, now)

        def big(term, rect, text, fg=None):
            if not right_at_clock:
                # the first clock frame: the blotches left every cell black
                last = self.last_corrupt
                right_at_clock.append([last.cell(i) for i in range(len(last.step_of))])
            order.append("clock")
            real_big(term, rect, text, fg)

        real_init = tui._BlotchLayer.__init__

        def init(layer, *a, **k):
            real_init(layer, *a, **k)
            self.last_corrupt = layer

        with mock.patch.object(tui._BlotchLayer, "__call__", corrupt), \
                mock.patch.object(tui._BlotchLayer, "__init__", init), \
                mock.patch.object(tui._CrackLayer, "__call__", crack), \
                mock.patch.object(tui, "draw_big_text", big):
            self.ui.day_reset("12:00 AM", "6:00 AM", None)
        phases = [p for i, p in enumerate(order) if i == 0 or order[i - 1] != p]
        self.assertEqual(phases, ["crack", "blotches", "clock"])
        self.assertTrue(self.last_corrupt.done)
        self.assertTrue(all(c[0] == " " and c[2] == (0, 0, 0) for c in right_at_clock[0]))

    def test_blotches_run_at_15_fps(self):
        seen = []
        real_run = self.ui.run

        def run(view, discard_input=False, fps=30):
            seen.append((type(view).__name__, discard_input, fps))
            return real_run(view, discard_input, fps)

        with mock.patch.object(self.ui, "run", run):
            self.ui.day_reset("12:00 AM", "6:00 AM", None)
        self.assertIn(("_UntilDone", True, tui.BLOTCH_FPS), seen)
        self.assertEqual(tui.BLOTCH_FPS, 15)

    def test_blotch_frames_stay_under_25_kb(self):
        from ui import menus

        class Box:
            def draw(self, term, rect, now):
                term.fill(rect, "#")

        for cols, rows in ((120, 34), (160, 45)):
            self.term.resize(cols, rows)
            self.ui._sync_size()
            self.ui.set_scene("volcano")
            menus.set_open(self.ui, Box())
            self.run_reset(None)
            self.assertGreater(len(self.blotch_frames), 5, (cols, rows))
            self.assertLess(max(self.blotch_frames), 25_000, (cols, rows))

    def test_leaves_no_dim_behind_once_the_scene_is_set(self):
        self.run_reset("3/14/22")
        self.assertEqual(self.term._dims, {key(self.ui.layout.right): 0.0})   # black, as after death()
        self.ui.set_scene("beach")
        self.assertEqual(self.term._dims, {})
        self.assertIn("Status", self.text(self.ui.layout.status))

    def test_input_is_discarded(self):
        self.send(b"i\r \x1b[A")
        self.run_reset(None)
        self.assertFalse(self.ui.scene_pane.inventory_open)
        self.assertEqual(self.term.read_events(0), [])

    def test_crack_is_drawn_over_the_open_box_and_status(self):
        from ui import menus

        class Box:
            def draw(self, term, rect, now):
                term.fill(rect, "#")

        menus.set_open(self.ui, Box())
        layer = tui._CrackLayer(self.ui, seed=2)
        layer.t0 = 0.0
        self.ui._render()
        layer(self.term, tui.CRACK_GROW)            # fully grown
        right = self.ui.layout.right
        for x, y, ch, _ in layer.cells:
            self.assertEqual(self.term.get(right.x + x, right.y + y)[0], ch)
        self.assertTrue(any(right.y + y >= self.ui.layout.status.y for _, y, _, _ in layer.cells))
        menus.discard_open(self.ui)

    def test_open_box_is_dropped(self):
        from ui import menus
        menus.set_open(self.ui, mock.Mock())
        self.run_reset(None)
        self.assertIsNone(menus.open_view(self.ui))

    def test_in_ending_mode_it_returns_at_once(self):
        self.ui.ending_mode(True)
        shown, crack = self.run_reset("3/14/22")
        self.assertEqual((shown, crack), ([], []))


# ---------------------------------------------------------------------------------------
# 6-7. Combat hover text and the Combat stats panel
# ---------------------------------------------------------------------------------------
class TestCombatHelpAndPanel(UITest):
    def setUp(self):
        super().setUp()
        p1 = mock.patch.object(game.mechanics, "combat_stats", fake_combat_stats, create=True)
        p2 = mock.patch.object(game.mechanics, "format_combat_help", fake_format_combat_help, create=True)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)

    def tooltips(self):
        return {a: b.tooltip for a, b in zip(combat_view.ACTIONS, combat_view._state.group.buttons)}

    def panel_text(self):
        return self.text(self.ui.layout.status)

    def test_hover_text_and_panel_from_the_stats(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20)
        tips = self.tooltips()
        self.assertEqual(tips["attack"], "Attack - deal damage [8]")
        self.assertEqual(tips["focus"], "Focus - increase damage for one turn [+5]")
        self.assertEqual(tips["heal"], "Heal - recover health [5]")
        text = self.panel_text()
        self.assertIn(COMBAT_PANEL_TITLE, text)
        # T12: the player's half of the split panel; effects wrap under the names
        self.assertIn("Weapon: Magic Spear", text)
        self.assertIn("8 attack, +5 focus", text)
        self.assertIn("Armor: Magic Tunic", text)
        self.assertIn("5 armor, heal 5", text)
        self.assertIn("Attack 8  Block 2  Heal 5", text)
        self.assertIn("Focus +5  Armor 5", text)
        self.assertNotIn("Health", text)

    def test_focus_shows_in_both_and_goes_away(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20)
        self.ui.combat_event("player", "focus_on", 5)
        self.assertEqual(self.tooltips()["attack"], "Attack - deal damage [13]")
        self.ui._render()
        self.assertIn("Attack 13  Block 2", self.panel_text())
        st = self.ui.layout.status
        y = next(y for y in range(st.y, st.bottom) if "Attack 13" in self.text(Rect(st.x, y, st.w, 1)))
        x = st.x + self.text(Rect(st.x, y, st.w, 1)).index("13")
        self.assertEqual(self.term.get(x, y)[1], BAD)            # T10b: Attack is always red
        self.ui.combat_event("player", "focus_off")
        self.assertEqual(self.tooltips()["attack"], "Attack - deal damage [8]")
        self.ui._render()
        self.assertIn("Attack 8  Block 2", self.panel_text())

    def test_hovered_attack_is_drawn_with_the_number(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20)
        group = combat_view._state.group
        group.hover = 0
        self.ui._render()
        box = self.ui.overlay_rect()
        self.assertIn("Attack - deal damage [8]", self.text(box).replace("\n", " "))
        group.hover = None

    def test_panel_goes_back_to_status_with_flashes(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20)
        self.state.hp = 12
        self.ui._render()
        self.assertEqual(self.ui.scene_pane.flashes, {})
        self.send(b"\r")
        self.ui.combat_end("win", "You defeated the wolf!")
        self.assertFalse(self.ui.scene_pane.frozen)
        self.assertIsNone(self.ui.scene_pane.combat_stats)
        text = self.panel_text()
        self.assertIn("Health", text)
        self.assertNotIn(COMBAT_PANEL_TITLE, text)
        self.assertEqual(self.ui.scene_pane.flashes["hp"][0], "bad")

    def test_lost_fight_then_death(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20)
        self.ui.combat_end("lose")
        self.ui.death()
        self.assertFalse(self.ui.scene_pane.frozen)


class TestCombatFallbacks(UITest):
    """Before T9's merge: stats from state.snapshot(), COMBAT_HELP formatted here."""

    def test_fallback_stats_from_the_snapshot(self):
        self.state.weapon, self.state.weapon_dmg = "Magic Spear", 8
        self.state.armor_name, self.state.armor = "Magic Tunic", 5
        self.state.inventory = ("Wristwatch", "Shield")
        stats = combat_view.fallback_stats(self.state.snapshot())
        self.assertEqual({k: stats[k] for k in combat_view.STAT_KEYS},
                         {"attack": 8, "block": 5, "heal": 5, "focus": 5, "armor": 5})
        self.assertEqual(stats["gear"][0], {"slot": "Weapon", "name": "Magic Spear",
                                            "effect": "8 attack, +5 focus"})
        self.assertEqual([g["slot"] for g in stats["gear"]], ["Weapon", "Armor", "Shield"])

    def test_no_weapon(self):
        stats = combat_view.fallback_stats(GameState().snapshot())
        self.assertEqual(stats["gear"], [{"slot": "Weapon", "name": "None", "effect": "0.5 attack"}])
        self.assertEqual(stats["attack"], 0.5)

    def test_without_t9_functions(self):
        """The fallback gives exactly the T10b strings, whatever COMBAT_HELP says."""
        self.state.weapon, self.state.weapon_dmg = "Magic Spear", 8
        self.state.armor_name, self.state.armor = "Magic Tunic", 5
        with mock.patch.dict(game.mechanics.__dict__):
            game.mechanics.__dict__.pop("combat_stats", None)
            game.mechanics.__dict__.pop("format_combat_help", None)
            game.mechanics.COMBAT_HELP = {k: "something else" for k in FAKE_TEMPLATES}
            self.ui.combat_begin("wolf", 7, 7, 20, 20)
            tips = [b.tooltip for b in combat_view._state.group.buttons[:4]]
            self.assertEqual(tips, ["Attack - deal damage [8]", "Block - block damage [2]",
                                    "Heal - recover health [5]",
                                    "Focus - increase damage for one turn [+5]"])
            self.ui.combat_event("player", "focus_on", 5)
            self.assertEqual(combat_view._state.group.buttons[0].tooltip,
                             "Attack - deal damage [13]")
            for tip in tips:
                for name in ("Magic", "Spear", "Tunic", "Shield"):
                    self.assertNotIn(name, tip)
            self.ui.combat_event("player", "focus_off")
            self.send(b"\r")
            self.ui.combat_end("win", "won")

    def test_fallback_with_no_gear(self):
        with mock.patch.dict(game.mechanics.__dict__):
            game.mechanics.__dict__.pop("combat_stats", None)
            game.mechanics.__dict__.pop("format_combat_help", None)
            self.ui.combat_begin("wolf", 7, 7, 20, 20)
            self.assertEqual(combat_view._state.group.buttons[0].tooltip,
                             "Attack - deal damage [0.5]")
            self.assertIn("Weapon: None - 0.5 attack", self.text(self.ui.layout.status))
            self.send(b"\r")
            self.ui.combat_end("win", "won")


class TestColoredValues(UITest):
    """T10b: the bracketed numbers, and the same numbers in the panel, are colored."""

    def setUp(self):
        super().setUp()
        p1 = mock.patch.object(game.mechanics, "combat_stats", fake_combat_stats, create=True)
        p2 = mock.patch.object(game.mechanics, "format_combat_help", fake_format_combat_help, create=True)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)

    def colored(self, rect, text):
        """(colors of `text`'s characters, colors of the characters around it) on screen."""
        for y in range(rect.y, rect.bottom):
            row = "".join(self.term.get(x, y)[0] for x in range(rect.x, rect.right))
            i = row.find(text)
            if i >= 0:
                return [self.term.get(rect.x + i + k, y)[1] for k in range(len(text))], \
                       (self.term.get(rect.x + i - 1, y)[1], self.term.get(rect.x + i + len(text), y)[1])
        self.fail(f"{text!r} not on screen")

    def test_hover_values_are_colored_and_the_rest_is_not(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20)
        group = combat_view._state.group
        box = self.ui.overlay_rect()
        for i, (value, color) in enumerate((("8", BAD), ("2", BLOCK), ("5", GOOD), ("+5", FOCUS))):
            group.hover = i
            self.ui._render()
            colors, around = self.colored(Rect(box.x, box.bottom - 4, box.w, 3), "[" + value + "]")
            self.assertEqual(colors[0], TEXT)                     # "["
            self.assertEqual(colors[1:-1], [color] * len(value))  # the number ("+" too)
            self.assertEqual(colors[-1], TEXT)                    # "]"
            self.assertEqual(around[0], TEXT)
        group.hover = 4                                           # Run: no number, no color
        self.ui._render()
        colors, _ = self.colored(Rect(box.x, box.bottom - 4, box.w, 3), "Run - try to escape")
        self.assertEqual(set(colors), {TEXT})
        group.hover = None

    def test_panel_numbers_use_the_same_colors(self):
        self.ui.combat_begin("wolf", 7, 7, 20, 20)
        self.ui._render()
        st = self.ui.layout.status
        for label, value, color in (("Attack", "8", BAD), ("Block", "2", BLOCK), ("Heal", "5", GOOD),
                                    ("Focus", "+5", FOCUS), ("Armor", "5", TEXT)):
            colors, _ = self.colored(st, f"{label} {value}")
            self.assertEqual(colors[-len(value):], [color] * len(value), label)

    def test_help_segments(self):
        segs = combat_view.help_segments("focus", "Focus - increase damage for one turn [+5]")
        self.assertEqual(segs, [("Focus - increase damage for one turn [", None), ("+5", FOCUS),
                                ("]", None)])
        self.assertEqual(combat_view.help_segments("run", "Run - x"), [("Run - x", None)])


class TestColoredTooltip(unittest.TestCase):
    def test_wrapping_keeps_the_colors(self):
        term = Terminal(40, 10, out=io.BytesIO())
        box = Rect(0, 0, 20, 6)                        # 16 columns of text: wraps onto 3 rows
        segs = [("Attack - damage the ", None), ("enemy", GOOD), (" a lot [", None),
                ("13", BAD), ("]", None)]
        draw_tooltip(term, box, segs, TEXT, max_lines=3)
        cells = {}
        for y in range(box.y, box.bottom):
            for x in range(box.x, box.right):
                ch, fg = term.get(x, y)[:2]
                if ch.strip():
                    cells.setdefault(fg, "")
                    cells[fg] += ch
        self.assertEqual(cells[GOOD], "enemy")
        self.assertEqual(cells[BAD], "13")
        self.assertEqual(cells[TEXT], "Attack-damagethealot[]")

    def test_plain_text_still_works(self):
        term = Terminal(40, 10, out=io.BytesIO())
        draw_tooltip(term, Rect(0, 0, 20, 4), "hello", TEXT)
        self.assertIn("hello", "".join(term.get(x, 2)[0] for x in range(20)))

    def test_cut_text_keeps_colors_before_the_ellipsis(self):
        term = Terminal(40, 10, out=io.BytesIO())
        segs = [("one two three four five six seven ", None), ("eight", BAD), (" nine ten", None)]
        draw_tooltip(term, Rect(0, 0, 14, 4), segs, TEXT, max_lines=1)
        row = "".join(term.get(x, 2)[0] for x in range(14))
        self.assertIn("…", row)
        self.assertNotIn(BAD, [term.get(x, 2)[1] for x in range(14)])


class TestBlotchLayer(unittest.TestCase):
    """The blotch phase on its own (T10c), one step per frame at 15 fps."""

    def picture(self, w, h):
        return [("x", (200, 180, 90), (10, 20, 30), 0)] * (w * h)

    def run_frames(self, w=59, h=34, fps=15):
        layer = tui._BlotchLayer(self.picture(w, h), Rect(0, 0, w, h), seed=4)
        log = []                      # (t, cells changed, share darkened, share black)
        last = len(tui.BLOTCH_STEPS) - 1
        k = 0
        while not layer.done and k < 400:
            t = k / fps
            changed = layer.step(t)
            log.append((t, changed, sum(s >= 0 for s in layer.step_of) / (w * h),
                        sum(s == last for s in layer.step_of) / (w * h)))
            k += 1
        return layer, log

    def share_at(self, log, t, col=2):
        return next(row[col] for row in log if row[0] >= t - 1e-9)

    def test_few_and_slow_at_first_then_faster(self):
        _, log = self.run_frames()
        self.assertLess(self.share_at(log, 1.0), 0.06)
        gains = [self.share_at(log, t + 0.5) - self.share_at(log, t) for t in (0.5, 1.0, 1.5, 2.0)]
        self.assertEqual(gains, sorted(gains))                         # speeding up
        self.assertGreater(self.share_at(log, 3.0), 0.85)

    def test_ends_all_black_in_about_four_seconds(self):
        layer, log = self.run_frames()
        self.assertTrue(layer.done)
        self.assertTrue(3.5 <= log[-1][0] <= 5.0, log[-1][0])
        self.assertTrue(all(c == (" ", TEXT, (0, 0, 0), 0) for c in map(layer.cell, range(59 * 34))))

    def test_only_greys_and_black(self):
        for _, color in tui.BLOTCH_STEPS:
            self.assertEqual(len(set(color)), 1, color)              # r == g == b
            self.assertLessEqual(color[0], 80)                       # dark
        self.assertEqual(tui.BLOTCH_STEPS[-1][1], (0, 0, 0))
        layer = tui._BlotchLayer(self.picture(30, 10), Rect(0, 0, 30, 10), seed=1)
        allowed = {c for _, c in tui.BLOTCH_STEPS}
        for k in range(70):
            layer.step(k / 15)
            for i in range(300):
                if layer.step_of[i] >= 0:
                    ch, _fg, bg, _a = layer.cell(i)
                    self.assertEqual(ch, " ")
                    self.assertIn(bg, allowed)

    def test_dark_cells_come_in_clusters(self):
        """Darkened cells touch other darkened cells: patches, not scattered dots."""
        w, h = 59, 34
        layer = tui._BlotchLayer(self.picture(w, h), Rect(0, 0, w, h), seed=2)
        for k in range(31):                              # up to t = 2.0 s
            layer.step(k / 15)
        dark = {(i % w, i // w) for i, s in enumerate(layer.step_of) if s >= 0}
        self.assertGreater(len(dark), 50)
        lonely = [c for c in dark
                  if not any((c[0] + dx, c[1] + dy) in dark
                             for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        self.assertLess(len(lonely) / len(dark), 0.05)
        # and there is more than one patch: blotches start in different places
        self.assertGreater(len({(x // 15, y // 9) for x, y in dark}), 2)

    def test_rim_is_grey_and_middle_is_black(self):
        w, h = 59, 34
        layer = tui._BlotchLayer(self.picture(w, h), Rect(0, 0, w, h), seed=2)
        for k in range(34):
            layer.step(k / 15)
        steps = set(layer.step_of)
        self.assertTrue({0, 1, 2} <= steps)            # grey rims and black middles at once

    def test_cells_changed_per_frame_are_capped(self):
        layer, log = self.run_frames(w=118, h=60)
        self.assertTrue(all(changed <= tui.BLOTCH_CAP for _, changed, _, _ in log))

    def test_times_are_deterministic_and_bounded(self):
        a = tui.blotch_times(40, 20, seed=3)
        self.assertEqual(a, tui.blotch_times(40, 20, seed=3))
        self.assertTrue(all(0 <= t <= tui.BLOTCH_BLACK_BY for t in a))
        import random
        random.seed(5)
        x = random.random()
        random.seed(5)
        tui.blotch_times(40, 20, seed=3)
        self.assertEqual(random.random(), x)            # never touches the game's random

    def test_resize_mid_phase_carries_on(self):
        layer = tui._BlotchLayer(self.picture(30, 10), Rect(0, 0, 30, 10), seed=1)
        term = Terminal(80, 30, out=io.BytesIO())
        for k in range(10):
            layer(term, Rect(0, 0, 30, 10), k / 15)
        layer(term, Rect(0, 0, 50, 20), 10 / 15)
        self.assertEqual(len(layer.step_of), 50 * 20)
        k = 11
        while not layer.done and k < 400:
            layer(term, Rect(0, 0, 50, 20), k / 15)
            k += 1
        self.assertTrue(layer.done)

    def test_frozen_picture_is_the_first_frame(self):
        pic = [(ch, (100, 100, 100), (0, 0, 0), 0) for ch in "abcdefghij" * 3]
        layer = tui._BlotchLayer(pic, Rect(2, 1, 10, 3), seed=1)
        term = Terminal(20, 6, out=io.BytesIO())
        layer(term, Rect(2, 1, 10, 3), 0.0)
        shown = "".join(term.get(x, y)[0] for y in range(1, 4) for x in range(2, 12))
        self.assertEqual(shown, "abcdefghij" * 3)


class TestPanelDrawing(unittest.TestCase):
    def test_panel_lines(self):
        gear, row = combat_panel_lines(dict(FAKE_STATS, attack=13.0))
        self.assertEqual(gear[0], ("Weapon:", "Magic Spear - 8 attack, +5 focus"))
        self.assertEqual(row, [("Attack", "13"), ("Block", "2"), ("Heal", "5"), ("Focus", "+5"),
                               ("Armor", "5")])

    def test_three_gear_rows_fit_the_status_box(self):
        stats = dict(FAKE_STATS, gear=FAKE_STATS["gear"] + [
            {"slot": "Shield", "name": "Shield", "effect": "+3 block"}])
        lay = Layout(120, 34)
        term = Terminal(120, 34, out=io.BytesIO())
        draw_combat_stats(term, lay.status, stats)
        text = "\n".join("".join(term.get(x, y)[0] for x in range(lay.status.x, lay.status.right))
                         for y in range(lay.status.y, lay.status.bottom))
        for part in ("Combat stats", "Weapon: Magic Spear", "Armor: Magic Tunic",
                     "Shield: Shield - +3 block", "Attack 8  Block 2  Heal 5  Focus +5  Armor 5"):
            self.assertIn(part, text)

    def test_freeze_without_stats_is_an_empty_box(self):
        pane = ScenePane(snapshot=GameState().snapshot)
        lay = Layout(120, 34)
        pane.set_rects(lay.art, lay.status, lay.overlay)
        pane.freeze()
        term = Terminal(120, 34, out=io.BytesIO())
        pane.draw(term, 0.0)
        st = lay.status
        inside = "".join(term.get(x, y)[0] for y in range(st.y + 1, st.bottom - 1)
                         for x in range(st.x + 1, st.right - 1))
        self.assertEqual(inside.strip(), "")


if __name__ == "__main__":
    unittest.main()
