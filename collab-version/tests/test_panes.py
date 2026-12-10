"""Tests for ui.story_pane and ui.scene_pane (T4). No TTY needed."""

import io
import os
import unittest

from art.scenes import SCENES
from game.state import GameState
from ui.layout import Layout, Rect
from ui.loop import Key, Mouse
from ui.scene_pane import FLASH_SECONDS, ScenePane, diff_snapshots, direction, sanity_word
from ui.story_pane import StoryPane
from ui.term import BAD, GOOD, TEXT, Terminal


class NewState(GameState):
    """GameState with T11's snapshot shape (sanity, hp_cap, cap_reason, minutes; no
    insanity), so these tests pass before and after T11 is merged."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.hp = 20
        self.hunger = 10
        self.t_sanity = 20
        self.t_cap = 20
        self.t_reason = None

    def snapshot(self):
        s = super().snapshot()
        s.pop("insanity", None)
        s.pop("insanity_word", None)
        s.update(sanity=self.t_sanity, sanity_word=sanity_word(self.t_sanity), hp_cap=self.t_cap,
                 cap_reason=self.t_reason, minutes=0)
        return s


def make_term(cols=120, rows=34):
    r, w = os.pipe()
    term = Terminal(cols, rows, in_fd=r, out=io.BytesIO())
    term._test_fds = (r, w)
    return term


def close_term(term):
    for fd in term._test_fds:
        os.close(fd)


def row_text(term, y, x0=0, x1=None):
    x1 = term.cols if x1 is None else x1
    return "".join(term.get(x, y)[0] for x in range(x0, x1))


# --------------------------------------------------------------------------
# Flash direction and snapshot diffing
# --------------------------------------------------------------------------

class TestDirection(unittest.TestCase):
    def test_up_is_good(self):
        for key in ("hp", "attack", "armor", "material"):
            self.assertEqual(direction(key, 1, 2), "good", key)
            self.assertEqual(direction(key, 2, 1), "bad", key)

    def test_up_is_bad(self):
        for key in ("hunger",):
            self.assertEqual(direction(key, 1, 2), "bad", key)
            self.assertEqual(direction(key, 2, 1), "good", key)

    def test_sanity_and_cap_up_are_good(self):
        for key in ("sanity", "hp_cap"):
            self.assertEqual(direction(key, 1, 2), "good", key)
            self.assertEqual(direction(key, 2, 1), "bad", key)
        for key in ("cap_reason", "minutes", "insanity"):
            self.assertIsNone(direction(key, 1, 2), key)

    def test_neutral(self):
        self.assertIsNone(direction("hp", 5, 5))
        self.assertIsNone(direction("day", 1, 2))
        self.assertIsNone(direction("watch", "6:00 AM", "7:00 AM"))

    def test_fractions(self):
        self.assertEqual(direction("hp", 19.5, 20), "good")
        self.assertEqual(direction("attack", 0.5, 0.25), "bad")


class TestDiffSnapshots(unittest.TestCase):
    def setUp(self):
        self.state = NewState()

    def diff(self, change):
        old = self.state.snapshot()
        change(self.state)
        return diff_snapshots(old, self.state.snapshot())

    def test_first_snapshot_never_flashes(self):
        self.assertEqual(diff_snapshots(None, self.state.snapshot()), {})

    def test_no_change(self):
        self.assertEqual(self.diff(lambda s: None), {})

    def test_hp_down_is_bad_and_word_follows(self):
        d = self.diff(lambda s: setattr(s, "hp", 8))
        self.assertEqual(d, {"hp": "bad"})        # health_word has no cell of its own

    def test_hunger_and_sanity(self):
        def change(s):
            s.hunger = 4
            s.t_sanity = 16
        self.assertEqual(self.diff(change), {"hunger": "good", "sanity": "bad"})

    def test_cap_flashes_but_its_reason_and_minutes_never_do(self):
        def change(s):
            s.t_cap = 17
            s.t_reason = "Hungry"
        self.assertEqual(self.diff(change), {"hp_cap": "bad"})
        old = self.state.snapshot()
        new = dict(old, minutes=old["minutes"] + 30, watch="6:30 AM")
        self.assertEqual(diff_snapshots(old, new), {})

    def test_watch_and_day_never_flash(self):
        def change(s):
            s.watch = "9:00 AM"
            s.day = 3
        self.assertEqual(self.diff(change), {})

    def test_weapon_gained_follows_attack(self):
        def change(s):
            s.weapon = "Wooden Spear"
            s.weapon_dmg = 2
        self.assertEqual(self.diff(change), {"attack": "good", "weapon": "good", "inventory": "good"})

    def test_weapon_lost(self):
        self.state.weapon, self.state.weapon_dmg = "Bow", 3

        def change(s):
            s.weapon, s.weapon_dmg = None, 0.5
        self.assertEqual(self.diff(change), {"attack": "bad", "weapon": "bad", "inventory": "bad"})

    def test_armor_gained(self):
        def change(s):
            s.armor, s.armor_name = 2, "Turtle Shell Armor"
        self.assertEqual(self.diff(change), {"armor": "good", "armor_name": "good", "inventory": "good"})

    def test_materials(self):
        d = self.diff(lambda s: s.materials.update(sticks=3))
        self.assertEqual(d, {"material:sticks": "good", "inventory": "good"})
        d = self.diff(lambda s: s.materials.update(sticks=1))
        self.assertEqual(d, {"material:sticks": "bad", "inventory": "bad"})

    def test_items(self):
        d = self.diff(lambda s: setattr(s, "inventory", s.inventory + ("Berries",)))
        self.assertEqual(d, {"item:Berries": "good", "inventory": "good"})
        d = self.diff(lambda s: setattr(s, "inventory", ("Berries",)))
        self.assertEqual(d, {"inventory": "bad"})

    def test_gain_wins_over_loss_for_the_button(self):
        def change(s):
            s.materials["sticks"] = 0
            s.materials["stone"] = 1
        self.state.materials["sticks"] = 4
        d = self.diff(change)
        self.assertEqual(d["inventory"], "good")
        self.assertEqual(d["material:sticks"], "bad")
        self.assertEqual(d["material:stone"], "good")

    def test_snapshot_is_fresh_so_mutation_is_seen(self):
        old = self.state.snapshot()
        self.state.materials["vines"] += 1
        self.assertIn("material:vines", diff_snapshots(old, self.state.snapshot()))


# --------------------------------------------------------------------------
# ScenePane: flashes, freeze, drawing, inventory
# --------------------------------------------------------------------------

class TestScenePane(unittest.TestCase):
    def setUp(self):
        self.state = NewState()
        self.pane = ScenePane(snapshot=self.state.snapshot)
        lay = Layout(120, 34)
        self.layout = lay
        self.pane.set_rects(lay.art, lay.status, lay.overlay)
        self.term = make_term()

    def tearDown(self):
        close_term(self.term)

    def test_flash_lasts_1_2_seconds(self):
        self.pane.update(0.0)
        self.state.hp = 10
        self.pane.update(1.0)
        self.assertEqual(self.pane.flash("hp", 1.0), "bad")
        self.assertEqual(self.pane.flash("hp", 1.0 + FLASH_SECONDS - 0.01), "bad")
        self.assertIsNone(self.pane.flash("hp", 1.0 + FLASH_SECONDS))
        self.assertEqual(FLASH_SECONDS, 1.2)

    def test_freeze_then_unfreeze_diffs_against_before_the_freeze(self):
        self.pane.update(0.0)
        self.pane.freeze()
        self.state.hp = 12
        self.assertEqual(self.pane.update(1.0), {})          # frozen: nothing
        self.state.hp = 9
        self.state.t_sanity = 16
        self.assertEqual(self.pane.update(2.0), {})
        self.pane.unfreeze()
        changes = self.pane.update(3.0)
        self.assertEqual(changes, {"hp": "bad", "sanity": "bad"})
        self.assertEqual(self.pane.flash("hp", 3.1), "bad")

    def test_freeze_clears_running_flashes_and_closes_inventory(self):
        self.pane.update(0.0)
        self.state.hp = 5
        self.pane.update(0.1)
        self.pane.toggle_inventory()
        self.pane.freeze()
        self.assertEqual(self.pane.flashes, {})
        self.assertFalse(self.pane.inventory_open)
        self.pane.toggle_inventory()
        self.assertFalse(self.pane.inventory_open)

    def test_frozen_status_is_an_empty_box(self):
        self.pane.freeze()
        self.pane.draw(self.term, 0.0)
        st = self.layout.status
        for y in range(st.y + 1, st.bottom - 1):
            self.assertEqual(row_text(self.term, y, st.x + 1, st.right - 1).strip(), "")
        self.assertEqual(self.term.get(st.x, st.y)[0], "┌")

    def test_status_box_shows_every_stat(self):
        self.state.hp = 9.5
        self.pane.draw(self.term, 0.0)
        st = self.layout.status
        text = "\n".join(row_text(self.term, y, st.x, st.right) for y in range(st.y, st.bottom))
        for part in ("Health", "Unhealthy  HP 9.5/20", "Hunger", "Hungry (10)", "Sanity",
                     "Sane (20)", "Attack", "0.5", "Armor", "Watch", "6:00 AM", "Day", "Inventory"):
            self.assertIn(part, text)
        self.assertNotIn("20.0", text)

    def test_status_flash_colors(self):
        self.pane.draw(self.term, 0.0)
        self.state.hp = 5
        self.state.hunger = 2
        self.pane.draw(self.term, 1.0)
        st = self.layout.status
        colors = {}
        for y in range(st.y, st.bottom):
            line = row_text(self.term, y, st.x, st.right)
            for word in ("Dying", "Full"):
                i = line.find(word)
                if i >= 0:
                    colors[word] = self.term.get(st.x + i, y)[1]
        self.assertEqual(colors, {"Dying": BAD, "Full": GOOD})
        self.pane.draw(self.term, 1.0 + FLASH_SECONDS)   # after 1.2 s: back to normal
        for y in range(st.y, st.bottom):
            line = row_text(self.term, y, st.x, st.right)
            i = line.find("Dying")
            if i >= 0:
                self.assertEqual(self.term.get(st.x + i, y)[1], TEXT)

    def test_scene_centered_when_it_fits(self):
        lay = Layout(160, 40)            # art is 79 x 31: bigger than 72 x 22
        self.pane.set_rects(lay.art, lay.status, lay.overlay)
        self.pane.set_scene("beach")
        term = make_term(160, 40)
        try:
            self.pane.draw_art(term)
            sc = SCENES["beach"]
            x0 = lay.art.x + (lay.art.w - len(sc.rows[0])) // 2
            y0 = lay.art.y + (lay.art.h - len(sc.rows)) // 2
            for j, row in enumerate(sc.rows):
                self.assertEqual(row_text(term, y0 + j, x0, x0 + len(row)), row)
        finally:
            close_term(term)

    def test_scene_cropped_evenly_when_too_wide(self):
        self.pane.set_scene("ocean")     # 120 cols: art is 59 wide, scene 72
        self.pane.draw_art(self.term)
        a = self.layout.art
        sc = SCENES["ocean"]
        cx = (len(sc.rows[0]) - a.w) // 2
        y0 = a.y + (a.h - len(sc.rows)) // 2
        for j, row in enumerate(sc.rows):
            self.assertEqual(row_text(self.term, y0 + j, a.x, a.right), row[cx: cx + a.w])

    def test_scene_uses_palette_colors(self):
        self.pane.set_scene("beach")
        self.pane.draw_art(self.term)
        sc = SCENES["beach"]
        a = self.layout.art
        cx = (len(sc.rows[0]) - a.w) // 2
        y0 = a.y + (a.h - len(sc.rows)) // 2
        for j in range(len(sc.rows)):
            for i in range(a.w):
                key = sc.colors[j][cx + i]
                want = TEXT if key == " " else sc.palette.get(key, TEXT)
                self.assertEqual(self.term.get(a.x + i, y0 + j)[1], want)

    def test_unknown_scene_is_an_error(self):
        with self.assertRaises(KeyError):
            self.pane.set_scene("moon")

    def test_inventory_button_click_and_keys(self):
        btn = self.pane.inventory_button()
        self.assertTrue(self.layout.status.contains(btn.rect.x, btn.rect.y))
        cx, cy = btn.rect.x + 2, btn.rect.y + 1
        self.assertTrue(self.pane.on_event(Mouse("down", cx, cy)))
        self.assertTrue(self.pane.on_event(Mouse("up", cx, cy)))
        self.assertTrue(self.pane.inventory_open)
        # while open, other keys are swallowed and Esc closes
        self.assertTrue(self.pane.on_event(Key("enter")))
        self.assertTrue(self.pane.on_event(Key("esc")))
        self.assertFalse(self.pane.inventory_open)
        self.assertTrue(self.pane.on_event(Key("i")))
        self.assertTrue(self.pane.inventory_open)
        self.pane.on_event(Mouse("down", cx, cy))
        self.pane.on_event(Mouse("up", cx, cy))
        self.assertFalse(self.pane.inventory_open)
        # not allowed (e.g. during a hunt): events pass through untouched
        self.assertFalse(self.pane.on_event(Key("i"), allow_inventory=False))
        self.assertFalse(self.pane.inventory_open)
        self.assertFalse(self.pane.on_event(Key("enter")))

    def test_inventory_panel_lists_everything(self):
        s = self.state
        s.weapon, s.weapon_dmg = "Wooden Spear", 2
        s.inventory = ("Wristwatch", "Berries", "Berries")
        s.materials.update(sticks=3, turtle_shell=1)
        self.pane.toggle_inventory()
        self.pane.draw(self.term, 0.0)
        r = self.layout.overlay
        text = "\n".join(row_text(self.term, y, r.x, r.right) for y in range(r.y, r.bottom))
        for part in ("Inventory", "Wooden Spear (attack 2)", "none (armor 0)", "Wristwatch",
                     "Berries ×2", "Sticks 3", "Stone 0", "Vines 0", "Turtle shell 1", "Esc"):
            self.assertIn(part, text)


# --------------------------------------------------------------------------
# StoryPane: wrapping, history, scrolling, Continue button
# --------------------------------------------------------------------------

class TestStoryPane(unittest.TestCase):
    def setUp(self):
        self.pane = StoryPane(Rect(1, 0, 20, 6))
        self.term = make_term(40, 10)

    def tearDown(self):
        close_term(self.term)

    def test_wraps_at_words(self):
        self.pane.add("the quick brown fox jumps over the lazy dog")
        rows = [r[0] for r in self.pane.wrapped()]
        self.assertEqual(rows, ["the quick brown fox", "jumps over the lazy", "dog"])
        self.assertTrue(all(len(r) <= 20 for r in rows))

    def test_rewraps_when_width_changes(self):
        self.pane.add("the quick brown fox jumps over the lazy dog")
        self.pane.set_rect(Rect(1, 0, 50, 6))
        self.assertEqual([r[0] for r in self.pane.wrapped()], ["the quick brown fox jumps over the lazy dog"])

    def test_banner_kept_as_is_and_cropped(self):
        self.pane.add_block("\n  /\\   x\n /  \\  " + "y" * 30 + "\n")
        self.assertEqual([r[0] for r in self.pane.wrapped()], ["  /\\   x", " /  \\  " + "y" * 13])

    def test_newest_lines_at_bottom_and_history_kept(self):
        for i in range(10):
            self.pane.add(f"line {i}")
        self.pane.draw(self.term)
        self.assertEqual(row_text(self.term, 0, 1, 21).strip(), "line 4")
        self.assertEqual(row_text(self.term, 5, 1, 21).strip(), "line 9")
        self.assertEqual(len(self.pane.entries), 10)

    def test_wheel_scrolls_back_and_new_text_returns_to_bottom(self):
        for i in range(10):
            self.pane.add(f"line {i}")
        self.assertTrue(self.pane.on_event(Mouse("wheel_up", 3, 2)))
        self.assertEqual(self.pane.scroll, 3)
        self.assertEqual(self.pane.visible_rows()[0][0], "line 1")
        self.pane.on_event(Mouse("wheel_up", 3, 2))
        self.assertEqual(self.pane.scroll, 4)            # capped at the top
        self.assertFalse(self.pane.on_event(Mouse("wheel_up", 30, 2)))   # outside the pane
        self.pane.add("new")
        self.assertEqual(self.pane.scroll, 0)
        self.assertEqual(self.pane.visible_rows()[-1][0], "new")

    def test_no_blank_line_and_no_enter_text(self):
        self.pane.add("one")
        self.pane.waiting = True
        self.pane.add("two")
        self.pane.draw(self.term)
        self.assertEqual([r[0] for r in self.pane.wrapped()], ["one", "two"])
        screen = "".join(row_text(self.term, y) for y in range(self.term.rows))
        self.assertNotIn("ENTER", screen)

    def test_continue_button_under_last_line(self):
        self.pane.add("hello")
        group = self.pane.show_continue("Continue")
        self.pane.draw(self.term)
        rect = group.buttons[0].rect
        self.assertEqual(rect.y, 1)
        self.assertIn("Continue", row_text(self.term, 2))
        # with a full pane the text scrolls up to make room for the button
        for i in range(10):
            self.pane.add(f"line {i}")
        self.pane.draw(self.term)
        self.assertEqual(len(self.pane.visible_rows()), 3)
        self.assertEqual(group.buttons[0].rect.y, 3)
        self.pane.hide_continue()
        self.assertIsNone(self.pane.continue_group)

    def test_clear(self):
        self.pane.add("x")
        self.pane.clear()
        self.assertEqual(self.pane.wrapped(), [])


if __name__ == "__main__":
    unittest.main()
