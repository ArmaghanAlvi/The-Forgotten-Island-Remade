"""Flash directions for every status field (UI_CONTRACT.md section 4), checked on the
drawn status box with a real GameState: the color each cell is drawn in, both ways,
plus the HP cap's "-N", the Inventory button and the flash after a fight unfreezes the
box. No TTY needed."""

import io
import os
import unittest

from game.state import GameState
from ui.layout import Layout
from ui.scene_pane import TAG_COLOR, ScenePane, diff_snapshots
from ui.term import BAD, GOOD, TEXT, Terminal

COLOR_NAMES = {GOOD: "GOOD", BAD: "BAD", TEXT: "TEXT"}


class PaneTest(unittest.TestCase):
    def setUp(self):
        self.r, self.w = os.pipe()
        self.term = Terminal(120, 34, in_fd=self.r, out=io.BytesIO())
        self.state = GameState()
        self.state.new_day()                  # hunger 12 (Hungry), HP 17, cap 17
        self.pane = ScenePane(snapshot=self.state.snapshot)
        lay = Layout(120, 34)
        self.pane.set_rects(lay.art, lay.status, lay.art)
        self.pane.set_scene("beach")
        self.now = 0.0
        self.frame()                          # the first frame never flashes

    def tearDown(self):
        os.close(self.r)
        os.close(self.w)

    def frame(self, dt=0.1):
        self.now += dt
        self.term.clear()
        self.pane.draw(self.term, self.now)

    def colors(self, needle, rect=None):
        """The set of colors (by name) of the non-space cells of `needle` in rect."""
        rect = rect or self.pane.status
        for y in range(rect.y, rect.bottom):
            line = "".join(self.term.get(x, y)[0] for x in range(rect.x, rect.right))
            i = line.find(needle)
            if i >= 0:
                xs = range(rect.x + i, rect.x + i + len(needle))
                got = {self.term.get(x, y)[1] for x in xs if self.term.get(x, y)[0].strip()}
                return {COLOR_NAMES.get(c, c) for c in got}
        self.fail(f"{needle!r} not on screen")

    def changed(self, change):
        """Apply change(state), draw a frame, return the pane's diff."""
        old = self.state.snapshot()
        change(self.state)
        self.frame()
        return diff_snapshots(old, self.state.snapshot())


class TestStatusRowFlashes(PaneTest):
    def test_hunger_down_is_good(self):
        d = self.changed(lambda s: s.eat(1))                # 12 -> 11, still Hungry
        self.assertEqual(d.get("hunger"), "good")
        self.assertEqual(self.colors("Hungry (11)"), {"GOOD"})

    def test_hunger_up_is_bad(self):
        d = self.changed(lambda s: s.add_hunger(1))         # 12 -> 13
        self.assertEqual(d.get("hunger"), "bad")
        self.assertEqual(self.colors("Hungry (13)"), {"BAD"})

    def test_sanity_up_is_good(self):
        self.state.sanity = 15
        self.frame(2)                                       # let that flash end
        d = self.changed(lambda s: s.change_sanity(1))
        self.assertEqual(d.get("sanity"), "good")
        self.assertEqual(self.colors("(16)"), {"GOOD"})

    def test_sanity_down_is_bad(self):
        d = self.changed(lambda s: s.change_sanity(-2))
        self.assertEqual(d.get("sanity"), "bad")
        self.assertEqual(self.colors("(18)"), {"BAD"})

    def test_hp_up_is_good_and_down_is_bad(self):
        self.state.hp = 10
        self.frame(2)
        self.changed(lambda s: setattr(s, "hp", 12))
        self.assertEqual(self.colors("HP 12"), {"GOOD"})
        self.assertEqual(self.colors("/20"), {"GOOD"})      # "/20" follows HP
        self.frame(2)
        self.changed(lambda s: setattr(s, "hp", 9))
        self.assertEqual(self.colors("HP 9"), {"BAD"})
        self.assertEqual(self.colors("/20"), {"BAD"})

    def test_attack_and_armor_both_ways(self):
        st = self.pane.status

        def value_colors(label):
            for y in range(st.y, st.bottom):
                line = "".join(self.term.get(x, y)[0] for x in range(st.x, st.right))
                i = line.find(label)
                if i >= 0:
                    x0 = st.x + i + len(label)
                    return {COLOR_NAMES.get(self.term.get(x, y)[1]) for x in range(x0, st.right - 1)
                            if self.term.get(x, y)[0].strip()}
            self.fail(label)

        self.changed(lambda s: setattr(s, "weapon_dmg", 3))
        self.assertEqual(value_colors("Attack"), {"GOOD"})
        self.frame(2)
        self.changed(lambda s: setattr(s, "weapon_dmg", 1))
        self.assertEqual(value_colors("Attack"), {"BAD"})
        self.frame(2)
        self.changed(lambda s: setattr(s, "armor", 5))
        self.assertEqual(value_colors("Armor"), {"GOOD"})
        self.frame(2)
        self.changed(lambda s: setattr(s, "armor", 2))
        self.assertEqual(value_colors("Armor"), {"BAD"})

    def test_flash_ends_back_on_normal(self):
        self.changed(lambda s: s.eat(1))
        self.frame(1.3)
        self.assertEqual(self.colors("Hungry (11)"), {"TEXT"})

    def test_watch_minutes_and_day_never_flash(self):
        d = self.changed(lambda s: s.advance_minutes(30))
        self.assertEqual(d, {})
        self.assertEqual(self.colors("6:30 AM"), {"TEXT"})


class TestHpCapFlashes(PaneTest):
    def test_cap_up_is_good_and_tag_stays_red(self):
        self.state.add_hunger(4)                            # 16: Starving, cap 14
        self.frame(2)
        self.assertEqual(self.colors(" -6"), {COLOR_NAMES.get(TAG_COLOR, TAG_COLOR)})
        d = self.changed(lambda s: s.eat(3))                # 13: Hungry, cap 17
        self.assertEqual(d.get("hp_cap"), "good")
        self.assertEqual(d.get("hunger"), "good")
        self.assertEqual(self.colors(" -3"), {"GOOD"})
        self.assertEqual(self.colors("[Hungry]"), {"BAD"})  # cap_reason never flashes
        self.frame(1.3)
        self.assertEqual(self.colors(" -3"), {"BAD"})       # back to the red tag

    def test_cap_down_is_bad(self):
        d = self.changed(lambda s: s.add_hunger(3))         # 15: Starving, cap 14
        self.assertEqual(d.get("hp_cap"), "bad")
        self.assertEqual(d.get("hunger"), "bad")
        self.assertEqual(self.colors(" -6"), {"BAD"})

    def test_cap_gone_after_a_meal(self):
        d = self.changed(lambda s: s.eat(4))                # 8: Satiated, cap 20
        self.assertEqual(d.get("hp_cap"), "good")
        self.assertEqual(self.colors("Satiated (8)"), {"GOOD"})


class TestInventoryFlashes(PaneTest):
    def button_border(self):
        btn = self.pane.inventory_button()
        return COLOR_NAMES.get(self.term.get(btn.rect.x, btn.rect.y)[1])

    def test_item_gained_is_good_lost_is_bad(self):
        d = self.changed(lambda s: setattr(s, "inventory", s.inventory + ("Bow",)))
        self.assertEqual((d.get("item:Bow"), d.get("inventory")), ("good", "good"))
        self.assertEqual(self.button_border(), "GOOD")
        self.frame(2)
        d = self.changed(lambda s: setattr(s, "inventory", ("Wristwatch",)))
        self.assertEqual(d.get("inventory"), "bad")
        self.assertEqual(self.button_border(), "BAD")

    def test_materials_both_ways(self):
        d = self.changed(lambda s: s.materials.__setitem__("sticks", 2))
        self.assertEqual((d.get("material:sticks"), d.get("inventory")), ("good", "good"))
        self.frame(2)
        d = self.changed(lambda s: s.materials.__setitem__("sticks", 0))
        self.assertEqual((d.get("material:sticks"), d.get("inventory")), ("bad", "bad"))

    def test_weapon_and_armor_follow_their_numbers(self):
        def arm(s):
            s.weapon, s.weapon_dmg = "Wooden Spear", 2
            s.armor_name, s.armor = "Bark Armor", 3
        d = self.changed(arm)
        self.assertEqual({k: d[k] for k in ("weapon", "armor_name", "inventory")},
                         {"weapon": "good", "armor_name": "good", "inventory": "good"})
        self.frame(2)

        def disarm(s):
            s.weapon, s.weapon_dmg = None, 0.5
            s.armor_name, s.armor = None, 0
        d = self.changed(disarm)
        self.assertEqual({k: d[k] for k in ("weapon", "armor_name", "inventory")},
                         {"weapon": "bad", "armor_name": "bad", "inventory": "bad"})
        self.assertEqual(self.button_border(), "BAD")


class TestUnfreezeFlash(PaneTest):
    """combat_end unfreezes the box, which flashes what the fight changed, once."""

    def fight(self, change):
        self.pane.freeze()
        self.frame()
        change(self.state)
        self.frame()
        self.assertEqual(self.pane.flashes, {})             # frozen: nothing flashes yet
        self.pane.unfreeze()
        self.frame()

    def test_fight_losses_flash_bad(self):
        def lose(s):
            s.hp -= 5
            s.add_hunger(1)                                 # ran away: +1 hunger
            s.change_sanity(-1)
        self.fight(lose)
        self.assertEqual(self.colors("HP 12"), {"BAD"})
        self.assertEqual(self.colors("Hungry (13)"), {"BAD"})
        self.assertEqual(self.colors("(19)"), {"BAD"})

    def test_fight_gains_flash_good(self):
        self.state.sanity = 15
        self.state.hp = 10
        self.frame(2)

        def win(s):
            s.hp = 15
            s.eat(2)
            s.change_sanity(1)
            s.materials["turtle_shell"] += 2
        self.fight(win)
        self.assertEqual(self.colors("HP 15"), {"GOOD"})
        self.assertEqual(self.colors("Hungry (10)"), {"GOOD"})
        self.assertEqual(self.colors("(16)"), {"GOOD"})
        self.assertEqual(self.pane.flash("inventory", self.now), "good")

    def test_flashes_only_once(self):
        self.fight(lambda s: s.add_hunger(1))
        self.frame(1.3)
        self.assertEqual(self.colors("Hungry (13)"), {"TEXT"})


if __name__ == "__main__":
    unittest.main()
