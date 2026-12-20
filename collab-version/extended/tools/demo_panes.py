#!/usr/bin/env python3
"""T4 demo: python3.12 tools/demo_panes.py (from inside collab-version/extended/).

A fake ~90-second sequence that uses only TerminalUI's own parts (no menus,
hunt or combat views):
  story lines in auto mode, then manual mode (press Enter/Space or click the story)
  every scene, stat changes with green and red flashes, the inventory panel,
  a freeze/unfreeze, a death fade, the hour-24 day_reset (with a date, then
  without: crack, dark blotches spreading until it is black, the clock running
  back, the date), and ending mode on and off (with a centered banner).

Pass --reset to jump straight to the two day_reset runs.

Pass --blotches for the sanity blotches (T12) on a shortened timer: Unstable (1-3
blotches, 4 s, at most 20% of the right half) about every 12 s, then Fractured (3-5
blotches, 7 s, at most 60%) about every 10 s, over the art, the status box and an
open menu. In the game they come about every 75 and 40 seconds (+-10%, T12c); the
demo can't keep that ratio, since a Fractured burst lasts 7 s.

The Inventory button (or "i") and the mouse wheel on the story work during the
pauses. Ctrl-C quits and leaves the terminal clean.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from art.scenes import SCENES  # noqa: E402
from game.state import GameState, watch_text  # noqa: E402
from ui.scene_pane import sanity_word  # noqa: E402
from ui.tui import SANITY_BLOTCHES, BlotchLevel, SanityBlotches, TerminalUI, _TimerView  # noqa: E402

SCENE_ORDER = ["beach", "forest", "mysterious_forest", "tribe_camp", "village",
               "cave", "volcano", "unknown_beach", "ocean"]

TITLE = """
+----------------------------------------+
|   THE FORGOTTEN ISLAND  -  panes demo  |
+----------------------------------------+
"""


ENDING_BANNER = r"""
  _____ _            _____           _
 |_   _| |__   ___  | ____|_ __   __| |
   | | | '_ \ / _ \ |  _| | '_ \ / _` |
   | | | | | |  __/ | |___| | | | (_| |
   |_| |_| |_|\___| |_____|_| |_|\__,_|
"""

DEMO_STATS = {"attack": 2, "block": 2, "heal": 2, "focus": 2, "armor": 2,
              "gear": [{"slot": "Weapon", "name": "Wooden Spear", "effect": "2 attack"},
                       {"slot": "Armor", "name": "Turtle Shell Armor", "effect": "2 armor"}]}
DEMO_ENEMY = {"name": "wolf", "temperament": "Aggressive", "temperament_at": None, "hp": 7,
              "max_hp": 7, "attack": 2, "armor": 0, "heal": 0, "focus": 1, "block": None}

# --blotches: the levels' own sizes and windows, on a much shorter timer
DEMO_TIMER = {"Unstable": (12.0, 1.2), "Fractured": (10.0, 1.0)}   # (every, jitter): +-10%


class DemoState(GameState):
    """GameState with a sanity level the demo sets (state.sanity_level() is T11's)."""

    LEVEL_SANITY = {"Sane": 20, "Fraying": 13, "Unstable": 8, "Fractured": 3}

    def __init__(self, **kw):
        super().__init__(**kw)
        self.demo_level = "Sane"

    def sanity_level(self):
        return self.demo_level

    def snapshot(self):
        s = super().snapshot()
        n = self.LEVEL_SANITY.get(self.demo_level, 20)
        s.update(sanity=n, sanity_word=sanity_word(n))
        return s


def blotches_demo(ui, state):
    """Both levels of the sanity blotches on a shortened timer."""
    levels = {k: BlotchLevel(DEMO_TIMER[k][0], DEMO_TIMER[k][1], v.count, v.window, v.cap)
              for k, v in SANITY_BLOTCHES.items()}
    ui.blotches = SanityBlotches(ui, levels)
    ui.set_scene("forest")
    ui.log("Sanity blotches (T12), on a shortened timer.")
    ui.log("Sane: nothing.")
    pause(ui, 3.0)
    state.demo_level = "Unstable"
    ui.log("Unstable: 1-3 blotches every ~12 s here (~75 s in the game), each burst 4 s, "
           "never more than 20% of the right half.")
    pause(ui, 28.0)
    state.demo_level = "Fractured"
    ui.log("Fractured: 3-5 blotches every ~10 s here (~40 s in the game), each burst 7 s, "
           "never more than 60%. They cover any open box too.")
    from ui import menus
    menus.set_open(ui, menus.MenuView(ui, "Actions", ["Rest", "Hunt", "Manage resources"]))
    pause(ui, 30.0)
    menus.discard_open(ui)
    ui.log("A death: no blotches while it fades.")
    ui.death()
    ui.set_scene("beach")
    pause(ui, 12.0)
    state.demo_level = "Sane"
    ui.log("Back to Sane: they stop.")
    pause(ui, 3.0)


def day_reset_demo(ui, state):
    """The hour-24 restart, as the game calls it: first with a date, then without."""
    ui.log("Hour 24: day_reset(\"12:00 AM\", \"6:00 AM\", \"3/14/22\").")
    ui.log("  1. a crack spreads over the right half (1.5 s, holds 0.5 s)")
    ui.log("  2. dark grey and black blotches spread over the frozen picture, "
           "few and slow at first, then faster, until it is all black (~4 s)")
    ui.log("  3. the clock runs back from 12:00 AM to 6:00 AM, slowly at first")
    ui.log("  4. the date, 3/14/22")
    ui.log("  5. black, until the beach scene fades in")
    pause(ui, 1.0)
    ui.day_reset("12:00 AM", "6:00 AM", "3/14/22")
    state.new_day()
    ui.set_scene("beach")
    ui.log("  ...back on the beach (the beach scene fades in, as after a death).")
    pause(ui, 1.5)
    ui.log("Again, without a date (the first loop of a playthrough): "
           "day_reset(\"12:00 AM\", \"6:00 AM\", None). Same steps, no date.")
    pause(ui, 1.0)
    ui.day_reset("12:00 AM", "6:00 AM", None)
    state.new_day()
    ui.set_scene("beach")
    ui.log("  ...back on the beach.")
    pause(ui, 1.5)


def pause(ui, seconds):
    """Like ui.wait, but the inventory button and the story wheel keep working."""
    ui.run(_TimerView(seconds))


def main():
    state = DemoState()
    ui = TerminalUI()
    ui.start(state)
    try:
        ui.set_scene("beach")
        if "--blotches" in sys.argv[1:]:
            blotches_demo(ui, state)
            ui.wait_continue("Quit")
            return
        if "--reset" in sys.argv[1:]:
            day_reset_demo(ui, state)
            ui.wait_continue("Quit")
            return
        ui.banner(TITLE)
        ui.log("T4 demo: story pane, scene pane, status box.")

        # ---- story lines, auto mode ---------------------------------------
        ui.story("Auto mode: each line waits its delay × AUTO_SPEED, then the next one comes.", 2)
        ui.story("The waves wash over your feet as you wake up on an unfamiliar beach.", 2)
        ui.story("Long lines wrap at word boundaries to the width of the story pane, "
                 "so nothing is ever cut off in the middle of a word, however long the "
                 "sentence goes on.", 2.5)
        ui.story("Scroll the mouse wheel over this pane to read back through the history.", 2)

        # ---- manual mode -------------------------------------------------
        state.text_mode = "manual"
        ui.story("Manual mode: press Enter or Space, or click anywhere on this pane.", 0)
        ui.story("There is no (ENTER) text; one empty row follows each line.", 0)
        ui.story("One more, then a small Continue button.", 0)
        ui.wait_continue()
        state.text_mode = "auto"

        # ---- all nine scenes ---------------------------------------------
        ui.log("Every scene, centered in the art area:")
        for key in SCENE_ORDER:
            assert key in SCENES
            ui.set_scene(key)
            ui.log("  " + key)
            pause(ui, 1.4)
            state.minutes += 60   # the watch only: no hunger, no TimeUp
            state.watch = watch_text(state.minutes)

        # ---- flashes -----------------------------------------------------
        ui.set_scene("forest")
        ui.log("Stat changes flash for 1.2 s: green is good, red is bad.")
        pause(ui, 1.2)
        ui.log("  You trip on a root: HP down (red).")
        state.hp -= 6
        pause(ui, 1.6)
        ui.log("  Your stomach growls: hunger up (red).")
        state.hunger += 4
        pause(ui, 1.6)
        ui.log("  You craft a wooden spear: attack up, Inventory flashes green.")
        state.weapon, state.weapon_dmg = "Wooden Spear", 2
        state.materials["sticks"] += 4
        pause(ui, 1.6)
        ui.log("  You eat some berries: hunger down, HP up (green).")
        state.hunger -= 6
        state.hp += 3
        state.inventory = state.inventory + ("Berries",)
        pause(ui, 1.6)
        ui.log("  You drop a stick: Inventory flashes red.")
        state.materials["sticks"] -= 1
        pause(ui, 1.6)

        # ---- inventory panel ---------------------------------------------
        ui.log("The Inventory button (or i) opens a panel over the art.")
        ui.scene_pane.toggle_inventory()
        pause(ui, 1.5)
        ui.log("  Materials change while it is open: they flash in the panel.")
        state.materials["stone"] += 2
        state.materials["vines"] += 1
        pause(ui, 2.5)
        ui.scene_pane.close_inventory()
        ui.log("  Closed (click Inventory again or press Esc).")
        pause(ui, 1.2)

        # ---- freeze / unfreeze -------------------------------------------
        ui.log("Freeze: during a fight the status box shows the Combat stats panel, "
               "split: you on the left, the enemy on the right (T12).")
        ui.scene_pane.freeze(stats=lambda: dict(DEMO_STATS, focused=False),
                             enemy=lambda now: DEMO_ENEMY)
        pause(ui, 1.0)
        ui.log("  (the fight changes HP, armor and hunger while it is frozen)")
        state.hp -= 5
        state.armor, state.armor_name = 2, "Turtle Shell Armor"
        state.hunger += 3
        pause(ui, 2.0)
        ui.scene_pane.unfreeze()
        ui.log("  Unfrozen: everything the fight changed flashes once.")
        pause(ui, 2.0)

        # ---- death fade ----------------------------------------------------
        ui.log("Death: the right half fades to black and back; the story stays.")
        pause(ui, 0.8)
        ui.death()
        state.new_day()
        state.day = 2
        ui.set_scene("beach")
        ui.log("  ...back on the beach, day 2.")
        pause(ui, 1.5)

        day_reset_demo(ui, state)

        # ---- ending mode ---------------------------------------------------
        ui.log("Ending mode: the right half goes away and the story pane takes the full width.")
        pause(ui, 1.0)
        ui.ending_mode(True)
        ui.story("This line is in ending mode: centered, and it can run across most of the "
                 "screen before it wraps (at 100 columns at most), the way the endings print "
                 "their long passages.", 3)
        ui.dots(3, 0.5)
        ui.banner(ENDING_BANNER)
        ui.banner("\n" * 8)
        ui.story("The banner above is centered as one block; the dots are centered too.", 3)
        ui.ending_mode(False)
        ui.log("Ending mode off: the split screen is back.")
        pause(ui, 1.0)

        ui.log("That's the demo.")
        ui.wait_continue("Quit")
    finally:
        ui.stop()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
