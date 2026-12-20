#!/usr/bin/env python3
"""T6 hunt/fish demo: python3.12 tools/demo_hunt.py (from inside collab-version/extended/).

Plays several rounds of the hunting/fishing minigame against a minimal stand-in
ui built from T2's engine (story text on the left, a test pattern for the art
on the right). Each round: wait for the letter, press Enter / Space or click
inside the box, then Continue. Try pressing too early or not at all, too.
When it exits it prints each round's result and reaction time.
Ctrl-C quits early and still prints the rounds played so far.

T12: the last two rounds are played with sanity_miss=True (as the game does at low
sanity): an on-time press still misses, the letter blinks away, the box says
"You...missed?" and the result is "missed".
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game.mechanics import HUNT_WINDOW  # noqa: E402
from ui import hunt_view  # noqa: E402
from ui.layout import Layout  # noqa: E402
from ui.loop import run_view, wait  # noqa: E402
from ui.term import DIM, TEXT, Terminal  # noqa: E402
from ui.widgets import draw_box, draw_too_small, wrap_text  # noqa: E402

ROUNDS = [
    ("hunt", "deer", 2.0),
    ("fish", "fish", 1.5),
    ("hunt", "rabbit", 3.0),
    ("fish", "turtle", 2.5),
    ("hunt", "boar", 1.0),
    ("hunt", "duck", 4.0),
    ("hunt", "deer", 2.0, True),        # T12: sanity misses
    ("fish", "salmon", 1.5, True),
]


def result_text(kind, animal, result):
    """The same messages game.mechanics.hunt() passes to hunt_result (minus the hunger changes)."""
    if result == "missed":
        return "You...missed?"
    if result == "late":
        return f"You missed!\nThe {animal} got away."
    if result == "early":
        first = "You shot too early!" if kind == "hunt" else "You threw too early!"
        return f"{first}\nThe {animal} got away."
    lines = [f"You hit the {animal}!", f"You ate the {animal} and eased your hunger."]
    if animal == "turtle":
        lines.append("You also found 3 turtleshell shards.")
    lines.append("You are: Satisfied")
    return "\n".join(lines)


class StandInUI:
    """The parts of TerminalUI that hunt_view uses: term, layout, run, wait, log."""

    story_pane = None
    scene_pane = None
    state = None

    def __init__(self, term):
        self.term = term
        self.layout = Layout(term.cols, term.rows)
        self.lines = ["Hunt demo. Press Enter, Space or click inside the box when the letter appears."]

    # ---- the ui API ------------------------------------------------------

    def log(self, text):
        self.lines.append(text)
        del self.lines[:-300]

    def run(self, view):
        return run_view(self.term, view, self.overlay_rect, [self.draw_left, self.draw_right])

    def wait(self, seconds):
        wait(self.term, seconds, [self.draw_left, self.draw_right])

    # ---- background layers -------------------------------------------------

    def overlay_rect(self):
        return None if self.layout.too_small else self.layout.overlay

    def relayout(self):
        t = self.term
        if (self.layout.cols, self.layout.rows) != (t.cols, t.rows):
            self.layout = Layout(t.cols, t.rows)

    def draw_left(self, term, now):
        self.relayout()
        lay = self.layout
        if lay.too_small:
            draw_too_small(term, lay)
            return
        s = lay.story
        wrapped = []
        for line in self.lines:
            wrapped.extend(wrap_text(line, s.w))
        for i, line in enumerate(wrapped[-(s.h - 2):]):
            term.put(s.x, 1 + i, line, TEXT)
        for y in range(lay.rows):
            term.put(lay.divider.x, y, "│", DIM)

    def draw_right(self, term, now):
        lay = self.layout
        if lay.too_small:
            return
        a = lay.art
        chars = "^^~  ^*  ~~ "
        for y in range(a.h):
            g = 70 + (y * 120) // max(1, a.h)
            line = "".join(chars[(x * 7 + y * 3) % len(chars)] for x in range(a.w))
            term.put(a.x, a.y + y, line, (40, g, 60), (8, g // 6, 12))
        draw_box(term, lay.status, "Status (stand-in)")
        term.put(lay.status.x + 2, lay.status.y + 2, "Ctrl-C quits the demo.", DIM)


def main():
    played = []
    try:
        with Terminal() as term:
            ui = StandInUI(term)
            for n, (kind, animal, delay, *miss) in enumerate(ROUNDS, 1):
                sanity_miss = bool(miss and miss[0])
                ui.log("")
                ui.log(f"Round {n} of {len(ROUNDS)}: {kind}, {animal}, delay {delay:g} s"
                       + (" (sanity miss: an on-time press misses)" if sanity_miss else ""))
                view = hunt_view.play(ui, kind, animal, delay, HUNT_WINDOW, sanity_miss=sanity_miss)
                played.append((kind, animal, view.result, view.reaction))
                hunt_view.hunt_result(ui, result_text(kind, animal, view.result))
                ui.log(f"Result: {view.result}")
            ui.wait(0.3)
    except KeyboardInterrupt:
        pass
    print(f"Hunt demo: {len(played)} of {len(ROUNDS)} rounds played (window {HUNT_WINDOW[0]:g}-{HUNT_WINDOW[1]:g} s)")
    for i, (kind, animal, result, reaction) in enumerate(played, 1):
        rt = "-" if reaction is None else f"{reaction:.3f} s"
        print(f"  {i}. {kind:<4} {animal:<7} {result:<6}  reaction: {rt}")


if __name__ == "__main__":
    main()
