#!/usr/bin/env python3.12
"""T5 menus demo: python3.12 tools/demo_menus.py [--stub] (from inside collab-version/extended/).

Runs, in order:
  1. the action menu with Hunt disabled
  2. the real Manage resources flow (game.mechanics.manage_resources):
     collect -> pick 2 materials -> notices; craft list with unaffordable options disabled
  3. a story choice (closes with a fade)
  4. the action menu again, then rest (fade to black, wait, fade back, notice)
  5. close_menu with a fade

It uses T4's TerminalUI if ui/tui.py exists and starts; otherwise (or with
--stub) a minimal stand-in built from T2's engine, with a colored pattern as
the art. Mouse and keyboard (arrows, digits, Enter) both work. Ctrl-C quits.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game import mechanics  # noqa: E402
from game.state import GameState  # noqa: E402
from ui import menus  # noqa: E402
from ui.layout import Layout  # noqa: E402
from ui.loop import run_view, wait  # noqa: E402
from ui.term import DIM, FOCUS, TEXT, Terminal  # noqa: E402
from ui.widgets import draw_box, draw_too_small, wrap_text  # noqa: E402


class StandInUI:
    """Just enough of TerminalUI for ui.menus: term, layout, run, wait, log, state."""

    story_pane = None
    scene_pane = None

    def __init__(self, term, state):
        self.term = term
        self.state = state
        self.lines = []
        self._layout = None

    # ---- the attributes ui.menus uses -------------------------------------

    @property
    def layout(self):
        t = self.term
        if self._layout is None or (self._layout.cols, self._layout.rows) != (t.cols, t.rows):
            self._layout = Layout(t.cols, t.rows)
        return self._layout

    def _overlay(self):
        lay = self.layout
        return None if lay.too_small else lay.overlay

    def run(self, view):
        return run_view(self.term, view, self._overlay, [self.draw_left, self.draw_right])

    def wait(self, seconds):
        wait(self.term, seconds, [self.draw_left, self.draw_right, self.draw_menu])

    def log(self, text):
        self.lines.append(text)
        del self.lines[:-300]

    # ---- GameUI methods game.mechanics calls -------------------------------

    def story(self, text, delay):
        self.log(text)
        self.wait(delay * 0.3)

    def menu(self, title, options, disabled=None, message=None):
        return menus.menu(self, title, options, disabled, message)

    def choose(self, prompt, options, disabled=None):
        return menus.choose(self, prompt, options, disabled)

    def notice(self, text, button="OK"):
        menus.notice(self, text, button)

    def close_menu(self, fade=True):
        menus.close_menu(self, fade)

    def rest(self, healed):
        menus.rest(self, healed)

    # ---- background layers ---------------------------------------------------

    def draw_menu(self, term, now):
        menus.draw_open_menu(self, term, now)

    def draw_left(self, term, now):
        lay = self.layout
        if lay.too_small:
            draw_too_small(term, lay)
            return
        s = lay.story
        term.put(s.x, 0, "T5 menus demo (stand-in story pane)", TEXT, bold=True)
        wrapped = []
        for line in self.lines:
            wrapped.extend(wrap_text(line, s.w) or [""])
        visible = s.h - 2
        for i, line in enumerate(wrapped[-visible:]):
            term.put(s.x, 2 + i, line, FOCUS if line.startswith("[demo]") else TEXT)
        for y in range(lay.rows):
            term.put(lay.divider.x, y, "│", DIM)

    def draw_right(self, term, now):
        lay = self.layout
        if lay.too_small:
            return
        a = lay.art
        chars = "~≈^*#%@+"
        for y in range(a.h):
            line = "".join(chars[(x // 3 + y) % len(chars)] for x in range(a.w))
            for x0 in range(0, a.w, 4):
                r = 40 + (x0 * 200) // max(1, a.w)
                g = 60 + (y * 180) // max(1, a.h)
                b = 200 - (x0 * 150) // max(1, a.w)
                term.put(a.x + x0, a.y + y, line[x0:x0 + 4], (r, g, b), (r // 6, g // 6, b // 5))
        snap = self.state.snapshot()
        st = lay.status
        draw_box(term, st, "Status (stand-in)")
        m = snap["materials"]
        rows = [
            f"Health: {snap['health_word']}  HP {mechanics.fmt(snap['hp'])}/{snap['max_hp']}",
            f"Weapon: {snap['weapon'] or '-'}   Items: {', '.join(snap['items'])}",
            f"Sticks {m['sticks']}  Stone {m['stone']}  Vines {m['vines']}  Shell {m['turtle_shell']}",
            f"Window {term.cols}×{term.rows}   overlay {lay.overlay.w}×{lay.overlay.h}",
        ]
        for i, text in enumerate(rows):
            term.put(st.x + 2, st.y + 2 + i, text[: st.w - 4], TEXT)


def sequence(ui, state):
    say = ui.log
    say("[demo] 1. Action menu. Hunt is disabled: hover it to see why.")
    picked = ui.menu("What do you want to do?", list(mechanics.ACTIONS),
                     {"Hunt": "You need a spear or a bow"}, "Action 1 of 2")
    say(f"You picked: {picked}")

    say("[demo] 2. Manage resources (the game's own flow). Collect first; "
        "then Craft shows unaffordable recipes disabled.")
    mechanics.manage_resources(ui, state)

    say("[demo] 3. A story choice. The box closes with a fade after you pick.")
    picked = ui.choose("Which way do you want to go?", ["Straight", "Right", "Left"])
    say(f"You picked: {picked}")

    say("[demo] 4. Action menu again; whatever you pick, the demo rests next.")
    state.hp = 7
    ui.menu("What do you want to do?", list(mechanics.ACTIONS),
            {"Hunt": "You need a spear or a bow"}, "Action 2 of 2")
    mechanics.rest(ui, state)

    say("[demo] 5. close_menu(fade=True): only the art remains.")
    ui.close_menu(fade=True)
    say("[demo] Done. Closing in 2 seconds.")
    ui.wait(2.0)


def run_with_tui(state):
    from ui.tui import TerminalUI   # T4; may not exist yet
    ui = TerminalUI()
    ui.start(state)
    try:
        sequence(ui, state)
    finally:
        ui.stop()


def run_with_stand_in(state):
    with Terminal() as term:
        sequence(StandInUI(term, state), state)


def main():
    state = GameState()
    if "--stub" not in sys.argv:
        try:
            import ui.tui  # noqa: F401
        except ImportError:
            pass
        else:
            run_with_tui(state)
            return
    run_with_stand_in(state)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
