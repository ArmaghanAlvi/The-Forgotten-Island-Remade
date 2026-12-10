"""Tests for ui.combat_view (T7). No TTY: a fake ui drives the views with a fake clock."""

import io
import unittest
from unittest import mock

from ui import combat_view as cv
from ui.layout import Layout, Rect
from ui.loop import Key, Mouse
from ui.term import BAD, BLOCK, FOCUS, GOOD, TEXT, Terminal

FPS = 30

# Long help texts (the 2022 wording), so wrapping is tested whatever COMBAT_HELP says (T10)
LONG_HELP = {
    "attack": "Attack - does as much damage as your weapon to the enemy (no weapon means only 0.5 damage)",
    "block": "Block - Blocks 2 damage from the enemy (5 if you have a shield)",
    "heal": "Heal - Recovers 2 health (5 if you have a Magic Tunic)",
    "focus": "Focus - +2 damage for one turn (5 if you have a Magic Spear)",
    "run": "Run - Allows you to escape the battle; doesn't always work",
}


class FakeUI:
    """The ui object from T4 requirement 6, minus the panes. run() steps a fake clock."""

    def __init__(self, cols=120, rows=34):
        self.term = Terminal(cols, rows, out=io.BytesIO())
        self.layout = Layout(cols, rows)
        self.now = 1000.0
        self.inputs = []          # list of (seconds into the next run, event)
        self.runs = []            # (view, seconds it ran)
        self.frame_hook = None    # called as hook(seconds into the run) after each draw

    def run(self, view):
        t0 = self.now
        pending = sorted(self.inputs, key=lambda p: p[0])
        self.inputs = []
        for _ in range(FPS * 30):
            view.tick(self.now)
            if view.done:
                break
            self.term.clear()
            view.draw(self.term, self.layout.overlay, self.now)
            if self.frame_hook is not None:
                self.frame_hook(self.now - t0)
            while pending and pending[0][0] <= self.now - t0:
                view.on_event(pending.pop(0)[1])
                if view.done:
                    break
            if view.done:
                break
            self.now += 1.0 / FPS
        else:
            raise AssertionError("view never finished")
        self.runs.append((view, self.now - t0))
        return view.result

    def row(self, y):
        return "".join(self.term.get(x, y)[0] for x in range(self.term.cols))

    def find(self, text):
        for y in range(self.term.rows):
            x = self.row(y).find(text)
            if x >= 0:
                return x, y
        return None


def center(rect):
    return rect.x + rect.w // 2, rect.y + rect.h // 2


# ---------------------------------------------------------------------------------------
class TestFormatting(unittest.TestCase):
    def test_no_trailing_zero(self):
        self.assertEqual(cv.fmt_num(2.0), "2")
        self.assertEqual(cv.fmt_num(20), "20")
        self.assertEqual(cv.fmt_num(0.5), "0.5")
        self.assertEqual(cv.fmt_num(13.5), "13.5")
        self.assertEqual(cv.fmt_num(0.0), "0")
        self.assertEqual(cv.fmt_num(-0.0), "0")
        self.assertEqual(cv.fmt_num(100.0), "100")

    def test_float_noise_is_rounded(self):
        self.assertEqual(cv.fmt_num(0.1 + 0.2), "0.3")
        self.assertEqual(cv.fmt_num(1 / 3), "0.33")

    def test_floats_and_bar_numbers_use_it(self):
        side = cv.Side("@", 20.0, 20.0)
        side.apply("damage", 2.0, 18.0, 0.0)
        side.apply("heal", 0.5, 18.5, 0.0)
        self.assertEqual([f.text for f in side.floats], ["-2", "+0.5"])

        ui = FakeUI()
        cv.begin(ui, "wolf", 7.0, 7.0, 13.5, 20.0)
        self.assertIsNotNone(ui.find("13.5/20"))
        self.assertIsNotNone(ui.find("7/7"))
        self.assertIsNone(ui.find(".0/"))


class TestBarColor(unittest.TestCase):
    def test_exactly_20_percent_is_red(self):
        self.assertEqual(cv.bar_color(4, 20), BAD)
        self.assertEqual(cv.bar_color(1, 5), BAD)
        self.assertEqual(cv.bar_color(20, 100), BAD)

    def test_above_20_percent_is_green(self):
        self.assertEqual(cv.bar_color(4.5, 20), GOOD)
        self.assertEqual(cv.bar_color(20.5, 100), GOOD)
        self.assertEqual(cv.bar_color(20, 20), GOOD)

    def test_low_and_zero(self):
        self.assertEqual(cv.bar_color(0, 20), BAD)
        self.assertEqual(cv.bar_color(0.5, 20), BAD)
        self.assertEqual(cv.bar_color(0, 0), BAD)

    def test_bar_cells(self):
        self.assertEqual(cv.bar_cells(20, 20, 10), 10)
        self.assertEqual(cv.bar_cells(10, 20, 10), 5)
        self.assertEqual(cv.bar_cells(0, 20, 10), 0)
        self.assertEqual(cv.bar_cells(0.5, 100, 10), 1)     # alive shows at least one cell
        self.assertEqual(cv.bar_cells(30, 20, 10), 10)

    def test_bar_animates_to_new_value(self):
        side = cv.Side("W", 10.0, 10.0)
        side.apply("damage", 4, 6, 0.0)
        mid = side.shown_hp(cv.BAR_SECONDS / 2)
        self.assertTrue(6 < mid < 10, mid)
        self.assertEqual(side.shown_hp(cv.BAR_SECONDS + 0.01), 6)
        self.assertEqual(side.hp, 6)


class TestSymbols(unittest.TestCase):
    def test_enemy_symbol(self):
        self.assertEqual(cv.enemy_symbol("wolf"), "W")
        self.assertEqual(cv.enemy_symbol("armored zombie"), "A")
        self.assertEqual(cv.enemy_symbol("Guardian Beast"), "G")
        self.assertEqual(cv.enemy_symbol(""), "?")


class TestStateColors(unittest.TestCase):
    def test_damage_flash_returns_to_text(self):
        s = cv.Side("@", 20, 20)
        s.apply("damage", 2, 18, 5.0)
        self.assertEqual(s.color(5.1), BAD)
        self.assertEqual(s.color(5.0 + cv.FLASH_SECONDS + 0.01), TEXT)

    def test_heal_flash_is_green(self):
        s = cv.Side("@", 10, 20)
        s.apply("heal", 2, 12, 0.0)
        self.assertEqual(s.color(0.2), GOOD)
        self.assertEqual(s.color(0.5), TEXT)

    def test_flash_returns_to_block_blue(self):
        s = cv.Side("@", 20, 20)
        s.apply("block_on", 2, None, 0.0)
        self.assertEqual(s.color(0.0), BLOCK)
        s.apply("damage", 1, 19, 1.0)
        self.assertEqual(s.color(1.2), BAD)
        self.assertEqual(s.color(1.5), BLOCK)
        s.apply("block_off", 0, None, 2.0)
        self.assertEqual(s.color(2.0), TEXT)

    def test_flash_returns_to_focus_orange(self):
        s = cv.Side("W", 7, 7)
        s.apply("focus_on", 1, None, 0.0)
        s.apply("heal", 0, 7, 0.5)
        self.assertEqual(s.color(0.6), GOOD)
        self.assertEqual(s.color(1.0), FOCUS)
        s.apply("focus_off", 0, None, 2.0)
        self.assertEqual(s.color(2.0), TEXT)

    def test_block_and_focus_together(self):
        s = cv.Side("@", 20, 20)
        s.apply("focus_on", 2, None, 0.0)
        s.apply("block_on", 2, None, 0.0)
        self.assertEqual(s.color(0.0), BLOCK)     # most recent wins
        s.apply("block_off", 0, None, 1.0)
        self.assertEqual(s.color(1.0), FOCUS)     # still focused

    def test_blocked_shows_blue_text_no_flash(self):
        s = cv.Side("W", 7, 7)
        s.apply("blocked", 0, 7, 0.0)
        self.assertEqual(s.floats[0].text, "blocked")
        self.assertEqual(s.floats[0].color, BLOCK)
        self.assertEqual(s.color(0.1), TEXT)

    def test_float_fades_in_and_out(self):
        f = cv.Float("-2", BAD, 0.0)
        self.assertEqual(f.alpha(0.0), 0.0)
        self.assertEqual(f.alpha(cv.FLOAT_IN + 0.1), 1.0)
        self.assertTrue(0 < f.alpha(cv.FLOAT_IN / 2) < 1)
        total = cv.FLOAT_IN + cv.FLOAT_HOLD + cv.FLOAT_OUT
        self.assertAlmostEqual(total, 0.7, places=6)
        self.assertFalse(f.alive(total + 0.01))


class TestLayout(unittest.TestCase):
    def check(self, box):
        lay = cv.compute_layout(box)
        b = lay.buttons
        self.assertEqual(list(b), cv.ACTIONS)
        inner = box.inset(1, 1)
        for name, r in b.items():
            self.assertTrue(r.x >= inner.x and r.right <= inner.right, (name, r, box))
            self.assertTrue(r.y >= lay.arena.bottom, (name, r))
            self.assertTrue(r.bottom <= lay.tooltip_y, (name, r, lay.tooltip_y))
            if name == "run":                                 # Run may be compact (B3-CC-F)
                self.assertIn(r.h, (cv.BUTTON_H, cv.COMPACT_RUN_H), (name, r, box))
            else:
                self.assertEqual(r.h, cv.BUTTON_H, (name, r, box))
        # 2x2 grid
        self.assertEqual(b["attack"].y, b["block"].y)
        self.assertEqual(b["heal"].y, b["focus"].y)
        self.assertEqual(b["attack"].x, b["heal"].x)
        self.assertEqual(b["block"].x, b["focus"].x)
        self.assertGreaterEqual(b["heal"].y, b["attack"].bottom)
        self.assertGreater(b["block"].x, b["attack"].right)
        self.assertEqual(b["attack"].w, b["block"].w)
        # Run: below the grid, smaller, centered under it
        self.assertGreaterEqual(b["run"].y, b["heal"].bottom)
        self.assertLess(b["run"].w, b["attack"].w)
        grid_mid = (b["attack"].x + b["block"].right) / 2
        run_mid = b["run"].x + b["run"].w / 2
        self.assertLessEqual(abs(grid_mid - run_mid), 1)
        # Grid centered in the box
        box_mid = box.x + box.w / 2
        self.assertLessEqual(abs(grid_mid - box_mid), 1)
        # arena rows: ground under symbols under bars, all inside the arena
        self.assertEqual(lay.ground_y, lay.symbol_y + 1)
        self.assertLess(lay.bar_y, lay.symbol_y)
        self.assertGreaterEqual(lay.bar_y, lay.arena.y)
        self.assertLess(lay.ground_y, lay.arena.bottom)
        self.assertEqual(lay.tooltip_y, box.bottom - 2)
        return lay

    def test_minimum_overlay(self):
        lay = self.check(Rect(10, 5, 46, 16))
        self.assertGreaterEqual(lay.arena.h, cv.ARENA_MIN)

    def test_real_layouts(self):
        for cols, rows in ((120, 34), (160, 45), (200, 50), (240, 70)):
            self.check(Layout(cols, rows).overlay)

    def test_big_box_puts_arena_in_top_half(self):
        box = Layout(200, 50).overlay
        lay = self.check(box)
        self.assertLessEqual(lay.arena.bottom, box.y + box.h // 2 + 2)
        self.assertIsNotNone(lay.label_y)


def _gaps(lay):
    """(between the grid rows, before Run, after Run) for a CombatLayout."""
    b = lay.buttons
    return (b["heal"].y - b["attack"].bottom, b["run"].y - b["heal"].bottom,
            lay.tooltip_y - b["run"].bottom)


def _flat(lay):
    """A CombatLayout as a flat tuple, in the order of TestSpacing.OLD_BOXES."""
    a = lay.arena
    out = [a.x, a.y, a.w, a.h, lay.ground_y, lay.symbol_y, lay.bar_y, lay.label_y,
           lay.tooltip_y, lay.tooltip_lines]
    for name in cv.ACTIONS:
        r = lay.buttons[name]
        out += [r.x, r.y, r.w, r.h]
    return tuple(out)


class TestSpacing(unittest.TestCase):
    """B3-CC-F: the arena keeps its normal spacing (ARENA_FULL rows, names row) before
    the buttons get gaps; Run goes to one row when full height would squash the arena."""

    # box height -> arena rows, names row, Run height, gaps (grid / before Run / after Run)
    EXPECTED = {
        16: (6, True, 1, (0, 0, 0)),
        17: (6, True, 1, (1, 0, 0)),
        18: (6, True, 3, (0, 0, 0)),
        19: (6, True, 3, (1, 0, 0)),
        20: (6, True, 3, (1, 1, 0)),
        21: (6, True, 3, (1, 1, 1)),
        22: (7, True, 3, (1, 1, 1)),
    }

    # compute_layout's output before B3-CC-F (recorded with the old code) for every
    # layout that already had ARENA_FULL or more arena rows; these must not change.
    # (h, tip_lines) for Rect(10, 5, 46, h) -> arena x,y,w,h, ground_y, symbol_y, bar_y,
    # label_y, tooltip_y, tooltip_lines, then x,y,w,h of attack, block, heal, focus, run
    OLD_BOXES = {
        (21, 1): (11, 6, 44, 6, 11, 10, 8, 7, 24, 1, 12, 12, 20, 3, 34, 12, 20, 3, 12, 16, 20, 3, 34, 16, 20, 3, 26, 20, 13, 3),
        (22, 1): (11, 6, 44, 7, 12, 11, 9, 8, 25, 1, 12, 13, 20, 3, 34, 13, 20, 3, 12, 17, 20, 3, 34, 17, 20, 3, 26, 21, 13, 3),
        (22, 2): (11, 6, 44, 6, 11, 10, 8, 7, 24, 2, 12, 12, 20, 3, 34, 12, 20, 3, 12, 16, 20, 3, 34, 16, 20, 3, 26, 20, 13, 3),
        (23, 1): (11, 6, 44, 8, 12, 11, 9, 8, 26, 1, 12, 14, 20, 3, 34, 14, 20, 3, 12, 18, 20, 3, 34, 18, 20, 3, 26, 22, 13, 3),
        (23, 2): (11, 6, 44, 7, 12, 11, 9, 8, 25, 2, 12, 13, 20, 3, 34, 13, 20, 3, 12, 17, 20, 3, 34, 17, 20, 3, 26, 21, 13, 3),
        (23, 3): (11, 6, 44, 6, 11, 10, 8, 7, 24, 3, 12, 12, 20, 3, 34, 12, 20, 3, 12, 16, 20, 3, 34, 16, 20, 3, 26, 20, 13, 3),
        (24, 1): (11, 6, 44, 9, 13, 12, 10, 9, 27, 1, 12, 15, 20, 3, 34, 15, 20, 3, 12, 19, 20, 3, 34, 19, 20, 3, 26, 23, 13, 3),
        (24, 2): (11, 6, 44, 8, 12, 11, 9, 8, 26, 2, 12, 14, 20, 3, 34, 14, 20, 3, 12, 18, 20, 3, 34, 18, 20, 3, 26, 22, 13, 3),
        (24, 3): (11, 6, 44, 7, 12, 11, 9, 8, 25, 3, 12, 13, 20, 3, 34, 13, 20, 3, 12, 17, 20, 3, 34, 17, 20, 3, 26, 21, 13, 3),
        (25, 1): (11, 6, 44, 10, 13, 12, 10, 9, 28, 1, 12, 16, 20, 3, 34, 16, 20, 3, 12, 20, 20, 3, 34, 20, 20, 3, 26, 24, 13, 3),
        (25, 2): (11, 6, 44, 9, 13, 12, 10, 9, 27, 2, 12, 15, 20, 3, 34, 15, 20, 3, 12, 19, 20, 3, 34, 19, 20, 3, 26, 23, 13, 3),
        (25, 3): (11, 6, 44, 8, 12, 11, 9, 8, 26, 3, 12, 14, 20, 3, 34, 14, 20, 3, 12, 18, 20, 3, 34, 18, 20, 3, 26, 22, 13, 3),
        (26, 1): (11, 6, 44, 11, 14, 13, 11, 10, 29, 1, 12, 17, 20, 3, 34, 17, 20, 3, 12, 21, 20, 3, 34, 21, 20, 3, 26, 25, 13, 3),
        (26, 2): (11, 6, 44, 10, 13, 12, 10, 9, 28, 2, 12, 16, 20, 3, 34, 16, 20, 3, 12, 20, 20, 3, 34, 20, 20, 3, 26, 24, 13, 3),
        (26, 3): (11, 6, 44, 9, 13, 12, 10, 9, 27, 3, 12, 15, 20, 3, 34, 15, 20, 3, 12, 19, 20, 3, 34, 19, 20, 3, 26, 23, 13, 3),
        (27, 1): (11, 6, 44, 12, 14, 13, 11, 10, 30, 1, 12, 18, 20, 3, 34, 18, 20, 3, 12, 22, 20, 3, 34, 22, 20, 3, 26, 26, 13, 3),
        (27, 2): (11, 6, 44, 11, 14, 13, 11, 10, 29, 2, 12, 17, 20, 3, 34, 17, 20, 3, 12, 21, 20, 3, 34, 21, 20, 3, 26, 25, 13, 3),
        (27, 3): (11, 6, 44, 10, 13, 12, 10, 9, 28, 3, 12, 16, 20, 3, 34, 16, 20, 3, 12, 20, 20, 3, 34, 20, 20, 3, 26, 24, 13, 3),
        (28, 1): (11, 6, 44, 12, 14, 13, 11, 10, 31, 1, 12, 18, 20, 3, 34, 18, 20, 3, 12, 22, 20, 3, 34, 22, 20, 3, 26, 26, 13, 3),
        (28, 2): (11, 6, 44, 12, 14, 13, 11, 10, 30, 2, 12, 18, 20, 3, 34, 18, 20, 3, 12, 22, 20, 3, 34, 22, 20, 3, 26, 26, 13, 3),
        (28, 3): (11, 6, 44, 11, 14, 13, 11, 10, 29, 3, 12, 17, 20, 3, 34, 17, 20, 3, 12, 21, 20, 3, 34, 21, 20, 3, 26, 25, 13, 3),
        (29, 1): (11, 6, 44, 13, 15, 14, 12, 11, 32, 1, 12, 19, 20, 3, 34, 19, 20, 3, 12, 23, 20, 3, 34, 23, 20, 3, 26, 27, 13, 3),
        (29, 2): (11, 6, 44, 12, 14, 13, 11, 10, 31, 2, 12, 18, 20, 3, 34, 18, 20, 3, 12, 22, 20, 3, 34, 22, 20, 3, 26, 26, 13, 3),
        (29, 3): (11, 6, 44, 12, 14, 13, 11, 10, 30, 3, 12, 18, 20, 3, 34, 18, 20, 3, 12, 22, 20, 3, 34, 22, 20, 3, 26, 26, 13, 3),
        (30, 1): (11, 6, 44, 13, 15, 14, 12, 11, 33, 1, 12, 20, 20, 3, 34, 20, 20, 3, 12, 24, 20, 3, 34, 24, 20, 3, 26, 28, 13, 3),
        (30, 2): (11, 6, 44, 13, 15, 14, 12, 11, 32, 2, 12, 19, 20, 3, 34, 19, 20, 3, 12, 23, 20, 3, 34, 23, 20, 3, 26, 27, 13, 3),
        (30, 3): (11, 6, 44, 12, 14, 13, 11, 10, 31, 3, 12, 18, 20, 3, 34, 18, 20, 3, 12, 22, 20, 3, 34, 22, 20, 3, 26, 26, 13, 3),
    }
    # (cols, rows) -> the same, for Layout(cols, rows).overlay (one help row)
    OLD_WINDOWS = {
        (200, 50): (120, 9, 61, 10, 16, 15, 13, 12, 31, 1, 129, 19, 20, 3, 151, 19, 20, 3, 129, 23, 20, 3, 151, 23, 20, 3, 144, 27, 13, 3),
        (240, 70): (143, 12, 74, 17, 23, 22, 20, 19, 47, 1, 159, 32, 20, 3, 181, 32, 20, 3, 159, 36, 20, 3, 181, 36, 20, 3, 173, 40, 13, 3),
    }

    def test_table_one_help_line(self):
        for h, (arena_h, names, run_h, gaps) in self.EXPECTED.items():
            lay = cv.compute_layout(Rect(10, 5, 46, h), 1)
            self.assertEqual(lay.arena.h, arena_h, h)
            self.assertEqual(lay.label_y is not None, names, h)
            self.assertEqual(lay.buttons["run"].h, run_h, h)
            self.assertEqual(_gaps(lay), gaps, h)

    def test_top_part_keeps_normal_spacing(self):
        for h in range(16, 31):
            lay = cv.compute_layout(Rect(10, 5, 46, h), 1)
            self.assertGreaterEqual(lay.arena.h, cv.ARENA_FULL, h)
            self.assertIsNotNone(lay.label_y, h)
            self.assertEqual(lay.bar_y, lay.symbol_y - 2, h)

    def test_roomy_layouts_unchanged(self):
        for (h, tips), old in self.OLD_BOXES.items():
            self.assertEqual(_flat(cv.compute_layout(Rect(10, 5, 46, h), tips)), old, (h, tips))
        for (cols, rows), old in self.OLD_WINDOWS.items():
            lay = cv.compute_layout(Layout(cols, rows).overlay, old[9])
            self.assertEqual(_flat(lay), old, (cols, rows))


# ---------------------------------------------------------------------------------------
class TestFlow(unittest.TestCase):
    def setUp(self):
        self.ui = FakeUI()
        cv.begin(self.ui, "wolf", 7, 7, 20, 20)

    def button(self, action):
        return cv._state.group.buttons[cv.ACTIONS.index(action)]

    def test_begin_resets_state(self):
        cv.event(self.ui, "player", "block_on", 2)
        cv.begin(self.ui, "fox", 5, 5, 12, 20)
        st = cv._state
        self.assertEqual(st.foe.symbol, "F")
        self.assertEqual(st.player.hp, 12)
        self.assertEqual(st.player.modes, [])
        self.assertTrue(st.active)

    def test_digit_chooses(self):
        self.ui.inputs = [(0.1, Key("1"))]
        self.assertEqual(cv.choose(self.ui, True), "attack")
        self.ui.inputs = [(0.1, Key("4"))]
        self.assertEqual(cv.choose(self.ui, True), "focus")
        self.ui.inputs = [(0.1, Key("5"))]
        self.assertEqual(cv.choose(self.ui, True), "run")

    def test_arrows_and_enter(self):
        self.ui.inputs = [(0.1, Key("down")), (0.2, Key("down")), (0.3, Key("right")), (0.4, Key("enter"))]
        self.assertEqual(cv.choose(self.ui, True), "focus")
        self.ui.inputs = [(0.1, Key("down")), (0.2, Key("enter"))]   # from Focus down to Run
        self.assertEqual(cv.choose(self.ui, True), "run")
        self.ui.inputs = [(0.1, Key("up")), (0.2, Key("up")), (0.3, Key("right")), (0.4, Key("enter"))]
        self.assertEqual(cv.choose(self.ui, True), "block")          # Run -> Heal -> Attack -> Block

    def test_arrows_skip_disabled_run(self):
        self.ui.inputs = [(0.1, Key("down")), (0.2, Key("down")), (0.3, Key("down")), (0.4, Key("enter"))]
        self.assertEqual(cv.choose(self.ui, False), "heal")          # Down from Heal stays put

    def test_run_disabled(self):
        # Draw once so the buttons have their rects.
        cv.draw_combat(self.ui.term, self.ui.layout.overlay, self.ui.now, cv._state)
        hx, hy = center(self.button("heal").rect)
        rx, ry = center(self.button("run").rect)
        # "5", Enter, and a click on Run all do nothing; then a click on Heal.
        self.ui.inputs = [(0.1, Key("5")), (0.2, Key("enter")),
                          (0.3, Mouse("move", rx, ry)), (0.35, Mouse("down", rx, ry)), (0.4, Mouse("up", rx, ry)),
                          (0.5, Mouse("down", hx, hy)), (0.55, Mouse("up", hx, hy))]
        self.assertEqual(cv.choose(self.ui, False), "heal")
        run = self.button("run")
        self.assertTrue(run.disabled)
        self.assertEqual(run.tooltip, "You can't run from this fight")

    def test_disabled_run_tooltip_on_hover(self):
        cv.draw_combat(self.ui.term, self.ui.layout.overlay, self.ui.now, cv._state)
        rx, ry = center(self.button("run").rect)
        self.ui.inputs = [(0.1, Mouse("move", rx, ry)), (0.5, Key("2"))]
        self.assertEqual(cv.choose(self.ui, False), "block")
        # last frame was drawn while hovering Run
        self.assertIn("You can't run from this fight", self.tip_text())

    def test_hover_shows_combat_help(self):
        cv.draw_combat(self.ui.term, self.ui.layout.overlay, self.ui.now, cv._state)
        hx, hy = center(self.button("heal").rect)
        self.ui.inputs = [(0.1, Mouse("move", hx, hy)), (0.5, Key("1"))]
        cv.choose(self.ui, True)
        # the whole help text shows, wrapped onto the box's bottom rows (no "…")
        self.assertEqual(self.tip_text(), cv.help_texts(cv.live_stats())["heal"])

    @mock.patch.object(cv, "help_texts", lambda stats: dict(LONG_HELP))
    def test_long_help_wraps_inside_the_box(self):
        for cols, rows in ((120, 34), (160, 45)):
            self.ui = FakeUI(cols, rows)
            cv.begin(self.ui, "wolf", 7, 7, 20, 20)
            cv.draw_combat(self.ui.term, self.ui.layout.overlay, self.ui.now, cv._state)
            ax, ay = center(self.button("attack").rect)
            self.ui.inputs = [(0.1, Mouse("move", ax, ay)), (0.5, Key("2"))]
            cv.choose(self.ui, True)
            self.assertEqual(self.tip_text(), LONG_HELP["attack"], (cols, rows))
            box = self.ui.layout.overlay
            lay = cv.layout_for(box)
            self.assertEqual(lay.box, box)                      # the box keeps its size
            self.assertGreaterEqual(lay.tooltip_lines, 2)
            for name, r in lay.buttons.items():                 # buttons stay above the help rows
                self.assertLessEqual(r.bottom, lay.tooltip_y, (cols, rows, name))

    def tip_text(self):
        """The help rows at the bottom of the box, joined into one string."""
        lay = cv.layout_for(self.ui.layout.overlay)
        box = self.ui.layout.overlay
        parts = [self.ui.row(y)[box.x + 1: box.right - 1].strip()
                 for y in range(lay.tooltip_y, lay.tooltip_y + lay.tooltip_lines)]
        return " ".join(p for p in parts if p)

    def test_mouse_click_chooses(self):
        cv.draw_combat(self.ui.term, self.ui.layout.overlay, self.ui.now, cv._state)
        bx, by = center(self.button("block").rect)
        self.ui.inputs = [(0.1, Mouse("move", bx, by)), (0.2, Mouse("down", bx, by)), (0.25, Mouse("up", bx, by))]
        self.assertEqual(cv.choose(self.ui, True), "block")

    def test_event_waits_for_animation(self):
        cv.event(self.ui, "enemy", "damage", 2, 5)
        _, secs = self.ui.runs[-1]
        self.assertGreaterEqual(secs, cv.EVENT_SECONDS - 0.01)
        self.assertLess(secs, 0.8)
        self.assertEqual(cv._state.foe.hp, 5)
        self.assertIsNotNone(self.ui.find("5/7"))

    def test_keys_during_event_are_dropped(self):
        self.ui.inputs = [(0.1, Key("1"))]
        cv.event(self.ui, "player", "heal", 0, 20)
        self.ui.inputs = [(0.1, Key("3"))]
        self.assertEqual(cv.choose(self.ui, True), "heal")

    def test_symbol_color_on_screen(self):
        cv.event(self.ui, "player", "block_on", 2)
        x, y = self.ui.find("@")
        self.assertEqual(self.ui.term.get(x, y)[1], BLOCK)

    def test_end_lose_returns_at_once(self):
        n = len(self.ui.runs)
        cv.end(self.ui, "lose")
        self.assertEqual(len(self.ui.runs), n)
        self.assertFalse(cv._state.active)

    def test_end_win_shows_message_then_fades(self):
        cv.end(self.ui, "win", "You defeated the wolf!")
        view, secs = self.ui.runs[-1]
        self.assertGreaterEqual(secs, cv.END_HOLD + cv.FADE_SECONDS - 0.05)
        self.assertLess(secs, cv.END_HOLD + cv.FADE_SECONDS + 0.3)
        self.assertEqual(self.ui.term._dims, {})      # dim reset: only the art remains
        self.assertFalse(cv._state.active)

    def test_end_enter_skips_wait(self):
        self.ui.inputs = [(0.2, Key("enter"))]
        cv.end(self.ui, "fled", "You got away safely.")
        _, secs = self.ui.runs[-1]
        self.assertLess(secs, 0.3 + cv.FADE_SECONDS + 0.1)

    def test_end_message_is_centered(self):
        view = cv.EndView(cv._state, "You defeated the wolf!")
        rect = self.ui.layout.overlay
        self.ui.term.clear()
        view.tick(0.0)
        view.draw(self.ui.term, rect, 0.0)
        x, y = self.ui.find("You defeated the wolf!")
        self.assertLessEqual(abs((x + len("You defeated the wolf!") / 2) - (rect.x + rect.w / 2)), 1)
        self.assertLessEqual(abs(y - (rect.y + rect.h // 2)), 1)
        self.assertIsNone(self.ui.find("Attack"))     # box cleared: no buttons


# ---------------------------------------------------------------------------------------
# T10c: the attacker slides over, the hit lands at the far point, it slides back
# ---------------------------------------------------------------------------------------
class TestAttackSlide(unittest.TestCase):
    def setUp(self):
        self.ui = FakeUI()
        cv.begin(self.ui, "wolf", 7, 7, 20, 20)
        self.lay = cv.layout_for(self.ui.layout.overlay)

    def symbol_x(self, ch):
        row = self.ui.row(self.lay.symbol_y)
        return row.find(ch)

    def record(self, who, kind, amount, hp, target_ch):
        """Run one event; per frame: (t, @ x, enemy x, target symbol color, row text)."""
        frames = []

        def hook(t):
            y = self.lay.symbol_y
            tx = self.symbol_x(target_ch)
            frames.append((t, self.symbol_x("@"), self.symbol_x("W"),
                           self.ui.term.get(tx, y)[1] if tx >= 0 else None, self.ui.row(y),
                           self.ui.row(self.lay.bar_y)))
        self.ui.frame_hook = hook
        cv.event(self.ui, who, kind, amount, hp)
        self.ui.frame_hook = None
        return frames

    def test_slide_fraction(self):
        st = cv.CombatState("wolf", 7, 7, 20, 20)
        st.slide = ("player", 10.0)
        self.assertEqual(cv.slide_fraction(st, "player", 10.0), 0.0)
        self.assertAlmostEqual(cv.slide_fraction(st, "player", 10.0 + cv.SLIDE_OUT - 1e-9), 1.0, 3)
        self.assertGreater(cv.slide_fraction(st, "player", 10.05), 0.5)      # quick out
        self.assertEqual(cv.slide_fraction(st, "player", 10.0 + cv.SLIDE_OUT + cv.SLIDE_BACK), 0.0)
        self.assertEqual(cv.slide_fraction(st, "enemy", 10.1), 0.0)          # only the attacker
        self.assertAlmostEqual(cv.SLIDE_OUT, 0.15)
        self.assertAlmostEqual(cv.SLIDE_BACK, 0.15)

    def test_player_attack_slides_right_and_hit_lands_at_the_far_point(self):
        home_p, home_e = self.symbol_x("@"), self.symbol_x("W")
        bar_row = self.ui.row(self.lay.bar_y)
        enemy_bar = bar_row.rfind("█", 0, bar_row.rfind("7/7"))      # the enemy bar's right end
        enemy_bar_start = bar_row.rfind(" ", 0, enemy_bar) + 1
        frames = self.record("enemy", "damage", 3, 4, "W")
        far = max(f[1] for f in frames)
        self.assertEqual(far, enemy_bar_start)                       # where the enemy's bar starts
        self.assertGreater(far - home_p, (home_e - home_p) / 2)     # a bit over halfway
        t_far = min(f[0] for f in frames if f[1] == far)
        self.assertAlmostEqual(t_far, cv.SLIDE_OUT, delta=0.05)
        self.assertEqual(frames[-1][1], home_p)                      # back home
        self.assertTrue(all(f[2] == home_e for f in frames))         # the enemy stays put
        before = [f for f in frames if f[0] < cv.SLIDE_OUT - 0.02]
        after = [f for f in frames if cv.SLIDE_OUT + 0.02 < f[0] < cv.SLIDE_OUT + 0.3]
        self.assertTrue(before and after)
        self.assertNotIn(BAD, [f[3] for f in before])                # no flash yet
        self.assertTrue(all("-3" not in f[4] for f in before))       # no "-3" yet
        self.assertTrue(all("7/7" in f[5] for f in before))          # HP number not yet changed
        self.assertIn(BAD, [f[3] for f in after])                    # the hit lands
        self.assertTrue(any("4/7" in f[5] for f in after))

    def test_whole_event_takes_about_0_7_seconds(self):
        cv.event(self.ui, "enemy", "damage", 2, 5)
        _, secs = self.ui.runs[-1]
        self.assertAlmostEqual(secs, cv.SLIDE_OUT + cv.EVENT_SECONDS, delta=0.05)
        self.assertAlmostEqual(secs, 0.7, delta=0.06)

    def test_enemy_attack_slides_left(self):
        home_p, home_e = self.symbol_x("@"), self.symbol_x("W")
        frames = self.record("player", "damage", 2, 18, "@")
        nearest = min(f[2] for f in frames)
        self.assertLess(nearest, home_e)
        self.assertGreater(home_e - nearest, (home_e - home_p) / 2)  # a bit over halfway
        self.assertGreater(nearest, home_p)                          # never onto the player
        self.assertTrue(all(f[1] == home_p for f in frames))         # the player stays put
        self.assertEqual(frames[-1][2], home_e)
        before = [f for f in frames if f[0] < cv.SLIDE_OUT - 0.02]
        self.assertNotIn(BAD, [f[3] for f in before])
        self.assertIn(BAD, [f[3] for f in frames])

    def test_distances_match_both_ways(self):
        home_p, home_e = self.symbol_x("@"), self.symbol_x("W")
        p = self.record("enemy", "damage", 1, 6, "W")
        e = self.record("player", "damage", 1, 19, "@")
        self.assertEqual(max(f[1] for f in p) - home_p, home_e - min(f[2] for f in e))

    def test_blocked_also_slides_and_shows_blocked_at_the_far_point(self):
        frames = self.record("enemy", "blocked", 0, 7, "W")
        self.assertGreater(max(f[1] for f in frames), frames[0][1])
        before = [f for f in frames if f[0] < cv.SLIDE_OUT - 0.02]
        self.assertTrue(all("blocked" not in f[4] for f in before))
        self.assertTrue(any("blocked" in f[4] for f in frames))

    def test_heal_and_modes_do_not_slide(self):
        home_p, home_e = self.symbol_x("@"), self.symbol_x("W")
        for who, kind in (("player", "heal"), ("enemy", "heal"), ("player", "focus_on"),
                          ("enemy", "block_on")):
            frames = self.record(who, kind, 2, None, "@")
            self.assertTrue(all(f[1] == home_p and f[2] == home_e for f in frames), kind)


if __name__ == "__main__":
    unittest.main()
