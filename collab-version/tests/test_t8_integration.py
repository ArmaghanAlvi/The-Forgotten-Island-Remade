"""T8: TerminalUI with the real menus / hunt / combat modules, plus the playtest fixes.

No TTY needed: the Terminal runs on a pipe (input) and a BytesIO (output), with a
clock that steps forward on every read so waits finish at once.
"""

import io
import os
import unittest
from unittest import mock

from art.scenes import PALETTE, SCENES, ground_style
from game.state import AUTO_SPEED, GameState
from ui import combat_view, hunt_view, menus
from ui.layout import Layout, Rect
from ui.loop import Key, Resize
from ui.plain import PlainUI
from ui.scene_pane import FLASH_SECONDS, INVENTORY_HINT
from ui.story_pane import StoryPane, parse_styled
from ui.term import ATTR_ITALIC, Terminal, strip_escapes
from ui.tui import TerminalUI
from ui.widgets import PRESSED_BG, Button, ButtonGroup, draw_tooltip, fit_lines

ACTIONS = ["Rest", "Hunt", "Manage resources"]


class StepClock:
    def __init__(self, step=0.05):
        self.now = 1000.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


class UITest(unittest.TestCase):
    cols, rows = 120, 34

    def setUp(self):
        self.r, self.w = os.pipe()
        self.out = io.BytesIO()
        self.term = Terminal(self.cols, self.rows, in_fd=self.r, out=self.out)
        self.clock = StepClock()
        self.state = GameState()
        self.ui = TerminalUI(self.term, clock=self.clock)
        self.ui.start(self.state)
        self.frames = []                 # (box corner char, dims) after every flush
        real_flush = self.term.flush

        def flush():
            real_flush()
            box = self.ui.layout.overlay
            corner = self.term.get(box.x, box.y)[0] if box is not None else None
            self.frames.append((corner, dict(self.term._dims)))
        self.term.flush = flush

    def tearDown(self):
        del self.term.flush
        self.ui.stop()
        os.close(self.r)
        os.close(self.w)

    def send(self, data: bytes):
        os.write(self.w, data)

    def row(self, y):
        return "".join(self.term.get(x, y)[0] for x in range(self.term.cols))


# ---------------------------------------------------------------------------------------
# 1 + A: the open box stays solid between menu calls
# ---------------------------------------------------------------------------------------
class TestOpenOverlayStays(UITest):
    def test_box_stays_between_menu_calls(self):
        self.send(b"1")
        self.assertEqual(self.ui.menu("What do you want to do?", ACTIONS), "Rest")
        self.frames.clear()
        self.ui.log("You find a comfortable place to rest, sit down, lean back, and close your eyes.")
        self.ui.story("a story line while it is open", 0.1)
        self.ui.wait(0.2)
        self.assertTrue(self.frames)
        self.assertTrue(all(c == "┌" for c, _ in self.frames), self.frames)
        self.send(b"2")
        self.assertEqual(self.ui.menu("What do you want to collect?", ["Sticks", "Stone", "Vines"]), "Stone")
        self.frames.clear()
        self.ui.close_menu()
        self.assertIsNone(menus.open_view(self.ui))
        self.ui.log("after")
        self.assertNotEqual(self.frames[-1][0], "┌")       # gone after close_menu

    def test_new_menu_replaces_the_old_box(self):
        self.send(b"3")
        self.ui.menu("What do you want to do?", ACTIONS)
        first = menus.open_view(self.ui)
        self.send(b"1")
        self.ui.menu("What do you want to do?", ["Collect resources", "Craft"])
        self.assertIsNot(menus.open_view(self.ui), first)

    def test_pressed_button_is_opaque(self):
        self.send(b"1")
        self.ui.menu("What do you want to do?", ACTIONS)
        self.ui.log("x")
        view = menus.open_view(self.ui)
        btn = view.group.buttons[0]                    # the chosen button, drawn pressed
        for x in range(btn.rect.x, btn.rect.right):
            for y in range(btn.rect.y, btn.rect.bottom):
                self.assertEqual(self.term.get(x, y)[2], PRESSED_BG, (x, y))

    def test_combat_box_stays_between_combat_calls(self):
        combat_view.begin(self.ui, "wolf", 7, 7, 20, 20)
        self.frames.clear()
        self.ui.log("You encountered a(n) wolf!")
        self.ui.log("It's your turn")
        self.assertTrue(all(c == "┌" for c, _ in self.frames), self.frames)
        self.ui.combat_end("win", "You defeated the wolf!")
        self.assertIsNone(menus.open_view(self.ui))
        self.ui.log("after the fight")
        self.assertNotEqual(self.frames[-1][0], "┌")

    def test_lost_fight_box_goes_with_death(self):
        self.ui.combat_begin("wolf", 7, 7, 1, 20)
        self.ui.combat_end("lose")
        self.assertIsNotNone(menus.open_view(self.ui))   # still up while the art fades
        self.ui.death()
        self.assertIsNone(menus.open_view(self.ui))


# ---------------------------------------------------------------------------------------
# C: close_menu fades whatever overlay is showing (the hunt box)
# ---------------------------------------------------------------------------------------
class TestCloseFadesHuntBox(UITest):
    def test_hunt_result_box_is_open_and_close_menu_fades_it(self):
        self.send(b"1")
        self.ui.menu("Do you want to hunt or fish?", ["Hunt", "Fish"])
        real_run = self.ui.run

        def run(view, discard_input=False):
            if isinstance(view, hunt_view.ResultView):
                view.done = True                    # as if Continue was pressed
                return None
            return real_run(view, discard_input)

        hunt_view._last_kind = "hunt"
        with mock.patch.object(self.ui, "run", run):
            self.ui.hunt_result("You hit the deer!")
        opened = menus.open_view(self.ui)
        self.assertIsInstance(opened, hunt_view.ResultView)
        self.frames.clear()
        self.ui.log("x")
        self.assertEqual(self.frames[-1][0], "┌")      # the hunt box is drawn, not the menu
        self.assertIn("Hunting", self.row(self.ui.layout.overlay.y))
        seen = []
        real_draw = opened.draw
        opened.draw = lambda *a: (seen.append(1), real_draw(*a))
        self.ui.close_menu()
        self.assertTrue(seen)                          # the fade drew the hunt box
        self.assertIsNone(menus.open_view(self.ui))
        self.assertEqual(self.term._dims, {})


# ---------------------------------------------------------------------------------------
# B: a resize during a fade doesn't clear its dims
# ---------------------------------------------------------------------------------------
class TestDimsDuringFades(UITest):
    def test_resize_mid_fade_keeps_the_fade(self):
        resized = []
        real_wait = self.ui.wait

        def wait(seconds, layers=None, discard_input=True):
            if not resized:
                resized.append(1)
                self.term.resize(140, 40)
            return real_wait(seconds, layers, discard_input)

        with mock.patch.object(self.ui, "wait", wait):
            self.ui.death()
        right = Layout(140, 40).right
        key = (right.x, right.y, right.w, right.h)
        self.assertIn(key, self.term._dims)
        self.assertEqual(self.term._dims[key], 0.0)
        self.assertEqual(len(self.term._dims), 1)       # the old rect was moved, not left behind


# ---------------------------------------------------------------------------------------
# 4, 5, 6: flash time, dots speed, inventory hint
# ---------------------------------------------------------------------------------------
class TestSmallFixes(UITest):
    def test_flash_is_1_2_seconds(self):
        self.assertEqual(FLASH_SECONDS, 1.2)

    def test_dots_wait_the_original_second_in_both_modes(self):
        for mode in ("auto", "manual"):
            self.state.text_mode = mode
            seen = []
            with mock.patch.object(self.ui, "wait", lambda s, layers=None, discard_input=True:
                                   seen.append((s, discard_input))):
                self.ui.dots(3)
            self.assertEqual(seen, [(1.0, True)] * 3)

    def test_dots_throw_away_enter(self):
        self.send(b"\r\r\r")
        self.ui.dots(2, 0.2)
        self.assertEqual(self.term.read_events(0.0), [])

    def test_plain_dots_not_scaled(self):
        slept = []
        ui = PlainUI(stdin=io.StringIO(), stdout=io.StringIO())
        ui._sleep = slept.append
        ui.dots(3)
        self.assertEqual(slept, [1.0, 1.0, 1.0])
        self.assertNotEqual(AUTO_SPEED, 1.0)

    def test_inventory_hint_text(self):
        self.assertEqual(INVENTORY_HINT, "Esc or Inventory to close")
        self.ui.scene_pane.toggle_inventory()
        self.ui._render()
        self.assertIn("Esc or Inventory to close", "\n".join(self.row(y) for y in range(self.rows)))


# ---------------------------------------------------------------------------------------
# 7: escape codes in the story pane
# ---------------------------------------------------------------------------------------
class TestStoryEscapes(unittest.TestCase):
    LINE = "You should be dead. You \x1B[3mremember\x1B[0m dying."

    def test_parse(self):
        plain, flags = parse_styled(self.LINE)
        self.assertEqual(plain, "You should be dead. You remember dying.")
        start = plain.index("remember")
        self.assertEqual([i for i, f in enumerate(flags) if f], list(range(start, start + 8)))
        self.assertEqual(parse_styled("plain"), ("plain", None))

    def test_italic_drawn_and_no_raw_codes(self):
        pane = StoryPane(Rect(0, 0, 18, 6))           # narrow: the line wraps
        pane.add(self.LINE)
        pane.add("odd \x1b[1;31mcolor\x1b[0m and a lone \x1b")
        term = Terminal(20, 6, out=io.BytesIO())
        pane.draw(term)
        text = ["".join(term.get(x, y)[0] for x in range(20)) for y in range(6)]
        self.assertNotIn("[", "".join(text))
        for y, line in enumerate(text):
            x = line.find("remember")
            if x >= 0:
                self.assertTrue(term.get(x, y)[3] & ATTR_ITALIC)
                self.assertFalse(term.get(x - 2, y)[3] & ATTR_ITALIC)
                break
        else:
            self.fail(text)
        self.assertIn("odd color and a lone", " ".join(" ".join(text).split()))

    def test_terminal_put_strips_and_italic_sgr(self):
        self.assertEqual(strip_escapes("a\x1b[3mb\x1b[0mc\x1b]0;t\x07d"), "abcd")
        out = io.BytesIO()
        term = Terminal(10, 1, out=out)
        term.put(0, 0, "x\x1b[3my")
        self.assertEqual(term.get(1, 0)[0], "y")
        term.flush()
        out.seek(0)
        out.truncate()
        term.put(3, 0, "it", italic=True)
        term.put(5, 0, "no")
        term.flush()
        data = out.getvalue()
        self.assertRegex(data, rb"\x1b\[(0;)?3[;m]")        # italic on ...
        self.assertIn(b"\x1b[23", data)                     # ... and off again for "no"


# ---------------------------------------------------------------------------------------
# 2: wrapped descriptions and hover reasons
# ---------------------------------------------------------------------------------------
class TestWrappedTooltips(unittest.TestCase):
    def test_fit_lines(self):
        self.assertEqual(fit_lines("aaa bbb ccc", 7, 3), ["aaa bbb", "ccc"])
        lines = fit_lines("aaa bbb ccc ddd eee", 7, 2)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[-1].endswith("…"))

    def test_draw_tooltip_wraps(self):
        term = Terminal(30, 10, out=io.BytesIO())
        box = Rect(0, 0, 30, 10)
        draw_tooltip(term, box, "You don't have enough materials to craft anything.", max_lines=3)
        rows = ["".join(term.get(x, y)[0] for x in range(30)).strip() for y in range(10)]
        self.assertEqual(" ".join(r for r in rows if r),
                         "You don't have enough materials to craft anything.")
        self.assertEqual(rows[9], "")                   # the border row stays free

    def test_menu_reason_wraps_without_dots(self):
        reason = "You don't have enough materials to craft anything at all, really."
        g = menus.layout_menu(Layout(120, 34).overlay, Layout(120, 34).art,
                              ["Collect resources", "Craft"], "You can make 2 actions", None, [reason])
        self.assertGreaterEqual(g.tooltip_lines, 2)
        for r in g.buttons:
            self.assertLessEqual(r.bottom, g.tooltip_y)

    def test_combat_help_fits_the_minimum_box(self):
        # T10: long help texts patched in, so this tests the 3-row case whatever
        # game.mechanics.COMBAT_HELP says after T9's shorter wording
        long_help = {
            "attack": "Attack - does as much damage as your weapon to the enemy (no weapon means only 0.5 damage)",
            "block": "Block - Blocks 2 damage from the enemy (5 if you have a shield)",
            "heal": "Heal - Recovers 2 health (5 if you have a Magic Tunic)",
            "focus": "Focus - +2 damage for one turn (5 if you have a Magic Spear)",
            "run": "Run - Allows you to escape the battle; doesn't always work",
        }
        with mock.patch.object(combat_view, "help_texts", lambda stats: dict(long_help)):
            self._check_minimum_box(long_help)

    def _check_minimum_box(self, help_text):
        box = Layout(120, 34).overlay
        lay = combat_view.layout_for(box)
        self.assertEqual(lay.tooltip_lines, 3)
        self.assertEqual(lay.buttons["run"].h, 1)        # Run goes compact to make room
        for r in lay.buttons.values():
            self.assertLessEqual(r.bottom, lay.tooltip_y)
        self.assertGreaterEqual(lay.arena.h, combat_view.ARENA_MIN)
        term = Terminal(120, 34, out=io.BytesIO())
        st = combat_view.CombatState("wolf", 7, 7, 20, 20)
        combat_view.draw_combat(term, box, 0.0, st)
        st.group.hover = st.group.focus = 0
        combat_view.draw_combat(term, box, 0.0, st, choosing=True)
        rows = ["".join(term.get(x, y)[0] for x in range(box.x + 1, box.right - 1)).strip()
                for y in range(lay.tooltip_y, lay.tooltip_y + lay.tooltip_lines)]
        self.assertEqual(" ".join(r for r in rows if r), help_text["attack"])
        run = st.group.buttons[4]
        self.assertIn("Run", "".join(term.get(x, run.rect.y)[0] for x in range(run.rect.x, run.rect.right)))


# ---------------------------------------------------------------------------------------
# E: arrow keys over a 2x2 grid with a centered button below
# ---------------------------------------------------------------------------------------
class TestGridArrows(unittest.TestCase):
    def test_right_from_heal_goes_to_focus(self):
        lay = combat_view.compute_layout(Layout(160, 45).overlay)
        group = ButtonGroup([Button(a, lay.buttons[a]) for a in combat_view.ACTIONS])
        group.focus = 2                                 # Heal
        group.on_event(Key("right"))
        self.assertEqual(group.focus, 3)                # Focus, not Run
        group.on_event(Key("down"))
        self.assertEqual(group.focus, 4)                # Run
        group.on_event(Key("up"))
        self.assertEqual(group.focus, 2)                # back up: Heal (the earlier of two)
        group.on_event(Key("up"))
        group.on_event(Key("right"))
        self.assertEqual(group.focus, 1)                # Attack -> Block

    def test_private_combat_arrow_map_is_gone(self):
        self.assertFalse(hasattr(combat_view, "ARROWS"))


# ---------------------------------------------------------------------------------------
# 3: ground color by scene, in one place
# ---------------------------------------------------------------------------------------
class TestGround(unittest.TestCase):
    def test_mapping(self):
        brown = {ground_style(s)[1] for s in ("forest", "village", "tribe_camp")}
        self.assertEqual(brown, {PALETTE["t"]})
        self.assertEqual(ground_style("cave")[1], SCENES["cave"].palette["k"])
        self.assertEqual(ground_style("mysterious_forest")[1], SCENES["mysterious_forest"].palette["m"])
        self.assertEqual(ground_style("beach")[1], SCENES["beach"].palette["s"])
        self.assertEqual(ground_style("unknown_beach")[1], SCENES["unknown_beach"].palette["S"])
        self.assertEqual(ground_style("volcano")[1], SCENES["volcano"].palette["R"])
        for scene in SCENES:
            self.assertEqual(ground_style(scene, water=True), ("~", SCENES["ocean"].palette["B"]))
        self.assertEqual(ground_style("ocean")[0], "~")

    def test_hunt_and_combat_use_it(self):
        term = Terminal(120, 34, out=io.BytesIO())
        box = Layout(120, 34).overlay
        v = hunt_view.HuntView("hunt", "deer", 1, (0.25, 0.75), scene="volcano")
        v.draw(term, box, 0.0)
        geo = hunt_view._Geometry(box)
        self.assertEqual(term.get(geo.ground_x0, geo.ground_y)[:2], ("─", SCENES["volcano"].palette["R"]))
        v = hunt_view.HuntView("fish", "fish", 1, (0.25, 0.75), scene="forest")
        v.draw(term, box, 0.0)
        self.assertEqual(term.get(geo.ground_x0, geo.ground_y)[:2], ("~", SCENES["ocean"].palette["B"]))
        st = combat_view.CombatState("wolf", 7, 7, 20, 20)
        st.scene = "cave"
        lay = combat_view.draw_combat(term, box, 0.0, st)
        self.assertEqual(term.get(lay.arena.x + 1, lay.ground_y)[:2], ("▔", SCENES["cave"].palette["k"]))


# ---------------------------------------------------------------------------------------
# D: re-queuing a resize
# ---------------------------------------------------------------------------------------
class TestRequeueResize(unittest.TestCase):
    def test_discard_pending_keeps_the_resize(self):
        r, w = os.pipe()
        self.addCleanup(os.close, r)
        self.addCleanup(os.close, w)
        term = Terminal(120, 34, in_fd=r, out=io.BytesIO())
        term._on_winch(None, None)                     # as if SIGWINCH arrived
        os.write(w, b"\r")
        hunt_view.discard_pending(term)
        evs = term.read_events(0.0)
        self.assertTrue(any(isinstance(e, Resize) for e in evs), evs)

    def test_hunt_view_no_longer_touches_private_flag(self):
        import inspect
        self.assertNotIn("_resized", inspect.getsource(hunt_view))


if __name__ == "__main__":
    unittest.main()
