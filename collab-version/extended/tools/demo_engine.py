#!/usr/bin/env python3
"""T2 engine demo: python3.12 tools/demo_engine.py (from inside collab-version/extended/).

Left half: scrolling text and the last key or mouse event.
Right half: a colored test pattern standing in for art, a status box, and an
overlay with four buttons (one fades the right half, one is disabled).
Press q to quit. Ctrl-C also quits and leaves the terminal clean.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ui.layout import Layout, Rect  # noqa: E402
from ui.loop import Key, Mouse, Resize, View, fade, run_view, wait  # noqa: E402
from ui.term import DIM, FOCUS, TEXT, Terminal  # noqa: E402
from ui.widgets import (Button, ButtonGroup, draw_box, draw_text_centered,  # noqa: E402
                        draw_tooltip, draw_too_small, wrap_text)

FILLER = [
    "The tide crawls up the sand and slides back again.",
    "Somewhere behind the trees, something snaps a branch.",
    "This pane scrolls: a new line arrives every 0.6 seconds.",
    "Only changed cells are sent, so an idle screen sends nothing.",
    "Try hovering the buttons on the right, or use the arrow keys, Tab and 1-4.",
    "Resize the window below 120x34 to see the too-small message.",
]
FADE_LABEL = "Fade the right half"


class Demo:
    def __init__(self, term):
        self.term = term
        self.lines: list[str] = []
        self.next_line = 0.0
        self.count = 0
        self.last_event = "(no event yet)"
        self.message = "Hover or click a button. Press q to quit."
        self.layout = None
        self.group = None
        self.relayout()

    # ---- layout -------------------------------------------------------------

    def relayout(self):
        t = self.term
        if self.layout and (self.layout.cols, self.layout.rows) == (t.cols, t.rows):
            return
        self.layout = Layout(t.cols, t.rows)
        self.group = self.build_group(self.group)

    def build_group(self, old):
        ov = self.layout.overlay
        inner = ov.inset(2, 1)
        bw = (inner.w - 2) // 2
        bh = max(Button.needed_height(FADE_LABEL, bw), 3)
        y0 = inner.y + 4
        specs = [("Alpha", False, None), ("Bravo", False, None),
                 (FADE_LABEL, False, None),
                 ("Locked", True, "Locked: disabled buttons explain why on hover")]
        buttons = []
        for i, (label, disabled, tip) in enumerate(specs):
            col, row = i % 2, i // 2
            rect = Rect(inner.x + col * (bw + 2), y0 + row * (bh + 1), bw, bh)
            buttons.append(Button(label, rect, disabled, tip))
        group = ButtonGroup(buttons)
        if old is not None:
            group.focus = old.focus
        return group

    def overlay_rect(self):
        return None if self.layout.too_small else self.layout.overlay

    def log(self, text):
        self.lines.append(text)
        del self.lines[:-200]

    # ---- background layers ----------------------------------------------

    def draw_left(self, term, now):
        self.relayout()
        lay = self.layout
        if lay.too_small:
            draw_too_small(term, lay)
            return
        if now >= self.next_line:
            self.count += 1
            self.log(f"{self.count:3d}  {FILLER[self.count % len(FILLER)]}")
            self.next_line = now + 0.6
        s = lay.story
        term.put(s.x, 0, "Engine demo — story pane", TEXT, bold=True)
        wrapped = []
        for line in self.lines:
            wrapped.extend(wrap_text(line, s.w))
        visible = s.h - 4
        for i, line in enumerate(wrapped[-visible:]):
            term.put(s.x, 2 + i, line, TEXT)
        term.put(s.x, s.h - 1, ("Last event: " + self.last_event)[: s.w], FOCUS)
        for y in range(lay.rows):
            term.put(lay.divider.x, y, "│", DIM)

    def draw_right(self, term, now):
        lay = self.layout
        if lay.too_small:
            return
        a = lay.art
        chars = "~≈^*#%@+"
        for y in range(a.h):
            row = []
            for x in range(a.w):
                row.append(chars[(x // 3 + y) % len(chars)])
            line = "".join(row)
            # one put per color band keeps this cheap
            for x0 in range(0, a.w, 4):
                r = 40 + (x0 * 200) // max(1, a.w)
                g = 60 + (y * 180) // max(1, a.h)
                b = 200 - (x0 * 150) // max(1, a.w)
                term.put(a.x + x0, a.y + y, line[x0:x0 + 4], (r, g, b), (r // 6, g // 6, b // 5))
        st = lay.status
        draw_box(term, st, "Status")
        info = [
            f"Window: {term.cols}×{term.rows}   overlay: {lay.overlay.w}×{lay.overlay.h}",
            "Only changed cells are sent; idle frames send nothing.",
            "Keys: arrows / Tab / 1-4 / Enter, q quits",
        ]
        for i, text in enumerate(info):
            term.put(st.x + 2, st.y + 2 + i, text[: st.w - 4], TEXT)


class ButtonsView(View):
    def __init__(self, demo):
        self.demo = demo

    def draw(self, term, rect, now):
        d = self.demo
        draw_box(term, rect, "Overlay")
        inner = rect.inset(2, 1)
        for i, line in enumerate(wrap_text(d.message, inner.w)[:2]):
            draw_text_centered(term, inner, inner.y + 1 + i, line, TEXT)
        d.group.draw(term)
        draw_tooltip(term, rect, d.group.hovered_tooltip(), DIM)

    def on_event(self, ev):
        d = self.demo
        d.last_event = repr(ev)
        if isinstance(ev, Resize):
            return
        if isinstance(ev, Key) and ev.name == "q":
            self.done, self.result = True, "quit"
            return
        if d.layout.too_small:
            return
        label = d.group.on_event(ev)
        if label == FADE_LABEL:
            self.done, self.result = True, "fade"
        elif label:
            d.message = f"You clicked: {label}"
            d.log(f"     [clicked {label}]")


def main():
    with Terminal() as term:
        demo = Demo(term)
        while True:
            view = ButtonsView(demo)
            result = run_view(term, view, demo.overlay_rect, [demo.draw_left, demo.draw_right])
            if result == "quit":
                break
            if result == "fade":
                demo.message = "Fading..."
                demo.log("     [fading the right half]")

                def overlay_layer(t, now):
                    r = demo.overlay_rect()
                    if r is not None:
                        view.draw(t, r, now)

                layers = [demo.draw_left, demo.draw_right, overlay_layer]
                right = demo.layout.right
                fade(term, right, 1.0, 0.0, layers, duration=0.7, steps=8)
                wait(term, 0.6, layers)            # clicks and keys here are thrown away
                fade(term, right, 0.0, 1.0, layers, duration=0.7, steps=8)
                term.clear_dims()
                demo.group.chosen = None
                demo.message = "Faded out and back in."


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
