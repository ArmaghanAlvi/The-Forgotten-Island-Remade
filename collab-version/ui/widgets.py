"""Boxes, buttons and button groups (contract sections 6 and 7).

Extras beyond the contract:
  wrap_text(text, width) -> list[str]      word wrap; long words are split
  draw_text_centered(term, rect, y, text, fg=TEXT, bold=False)
  draw_tooltip(term, rect, text)           text on the last inner row of a box
  draw_too_small(term, layout)             the centered "make the window larger" message
  Button.lines(width) / Button.needed_height(label, width)   label wrapping (1 or 2 lines)
  ButtonGroup(buttons, focus=None), .draw(term), .focus, .hover, .reset()
"""

from __future__ import annotations

import textwrap

from .loop import Key, Mouse
from .term import BLACK, BOX_BORDER, DIM, HOVER_BG, TEXT

PRESSED_BG = (85, 95, 140)
HOVER_BORDER = TEXT


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

def wrap_text(text: str, width: int) -> list[str]:
    """Word-wrap each paragraph of text to width. Blank lines are kept."""
    if width <= 0:
        return []
    out: list[str] = []
    for para in text.split("\n"):
        if not para.strip():
            out.append("")
            continue
        out.extend(textwrap.wrap(para, width, break_long_words=True, break_on_hyphens=False) or [""])
    return out


def draw_text_centered(term, rect, y: int, text: str, fg=TEXT, bold: bool = False, bg=None) -> None:
    text = text[: max(0, rect.w)]
    x = rect.x + (rect.w - len(text)) // 2
    term.put(x, y, text, fg, bg, bold)


def draw_box(term, rect, title=None, bg=BLACK, border=BOX_BORDER) -> None:
    """A filled box with a single-line border and an optional title in the top edge."""
    if rect is None or rect.w < 2 or rect.h < 2:
        return
    x, y, w, h = rect.x, rect.y, rect.w, rect.h
    term.fill(rect, " ", TEXT, bg)
    term.put(x, y, "┌" + "─" * (w - 2) + "┐", border, bg)
    term.put(x, y + h - 1, "└" + "─" * (w - 2) + "┘", border, bg)
    for yy in range(y + 1, y + h - 1):
        term.put(x, yy, "│", border, bg)
        term.put(x + w - 1, yy, "│", border, bg)
    if title and w > 6:
        t = " " + title[: w - 6] + " "
        term.put(x + 2, y, t, TEXT, bg, bold=True)


def draw_tooltip(term, rect, text, fg=TEXT) -> None:
    """Show text centered on the last inner row of a box (its bottom line)."""
    if not text or rect is None or rect.h < 3:
        return
    inner = rect.inset(2, 0)
    line = text if len(text) <= inner.w else text[: max(0, inner.w - 1)] + "…"
    draw_text_centered(term, inner, rect.y + rect.h - 2, line, fg)


def draw_too_small(term, layout) -> None:
    term.clear()
    msg = layout.too_small_message
    lines = wrap_text(msg, max(10, term.cols - 2))
    top = max(0, term.rows // 2 - len(lines) // 2)
    for i, line in enumerate(lines):
        term.put(max(0, (term.cols - len(line)) // 2), top + i, line, TEXT)


# --------------------------------------------------------------------------
# Button
# --------------------------------------------------------------------------

class Button:
    def __init__(self, label: str, rect, disabled: bool = False, tooltip: str | None = None) -> None:
        self.label = label
        self.rect = rect
        self.disabled = disabled
        self.tooltip = tooltip

    @staticmethod
    def needed_height(label: str, width: int) -> int:
        """3 if the label fits on one line inside a button this wide, else 4 (two lines)."""
        return 3 if len(label) <= max(1, width - 4) else 4

    def lines(self) -> list[str]:
        inner_w = max(1, self.rect.w - 4)
        inner_h = max(1, self.rect.h - 2)
        if len(self.label) <= inner_w:
            return [self.label]
        wrapped = wrap_text(self.label, inner_w)
        if inner_h >= 2 and len(wrapped) <= 2:
            return wrapped
        if inner_h >= 2:
            first = wrapped[0]
            rest = " ".join(wrapped[1:])
            return [first, rest if len(rest) <= inner_w else rest[: inner_w - 1] + "…"]
        return [self.label[: inner_w - 1] + "…"]

    def hit(self, x: int, y: int) -> bool:
        return self.rect.contains(x, y)

    def draw(self, term, hovered: bool = False, pressed: bool = False) -> None:
        if self.disabled:
            bg, border, fg, bold = BLACK, DIM, DIM, False
        elif pressed:
            bg, border, fg, bold = PRESSED_BG, HOVER_BORDER, TEXT, True
        elif hovered:
            bg, border, fg, bold = HOVER_BG, HOVER_BORDER, TEXT, False
        else:
            bg, border, fg, bold = BLACK, BOX_BORDER, TEXT, False
        draw_box(term, self.rect, bg=bg, border=border)
        lines = self.lines()
        inner = self.rect.inset(2, 1)
        top = inner.y + max(0, (inner.h - len(lines)) // 2)
        for i, line in enumerate(lines[: max(1, inner.h)]):
            draw_text_centered(term, inner, top + i, line, fg, bold, bg)


# --------------------------------------------------------------------------
# ButtonGroup
# --------------------------------------------------------------------------

_DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


class ButtonGroup:
    """Keyboard focus and mouse hover/click over a list of buttons.

    One highlight: hovering a button with the mouse moves the focus there, and
    the arrow keys move it from wherever it is. Disabled buttons never get the
    focus and can never be chosen, but hovering one shows its tooltip.

    on_event(ev) returns the chosen label (Enter/Space on the focus, digit
    1-9, or a mouse press and release on the same button) or None.
    """

    def __init__(self, buttons: list[Button], focus: int | None = None) -> None:
        self.buttons = buttons
        self.focus: int | None = None     # highlighted button (keyboard or mouse)
        self.hover: int | None = None     # button under the mouse, disabled ones included
        self.pressed: int | None = None   # mouse is held down on this button
        self.chosen: int | None = None    # last chosen button (drawn pressed)
        self._focus_by_mouse = False
        self._mouse_xy = None
        if focus is not None and 0 <= focus < len(buttons) and not buttons[focus].disabled:
            self.focus = focus

    def reset(self) -> None:
        self.focus = self.hover = self.pressed = self.chosen = None
        self._focus_by_mouse = False

    # ---- queries --------------------------------------------------------

    def _enabled(self) -> list[int]:
        return [i for i, b in enumerate(self.buttons) if not b.disabled]

    def _at(self, x: int, y: int) -> int | None:
        for i, b in enumerate(self.buttons):
            if b.hit(x, y):
                return i
        return None

    def hovered_tooltip(self) -> str | None:
        for i in (self.hover, self.focus):
            if i is not None and self.buttons[i].tooltip:
                return self.buttons[i].tooltip
        return None

    # ---- drawing --------------------------------------------------------

    def draw(self, term) -> None:
        for i, b in enumerate(self.buttons):
            held = i == self.pressed and self.hover == i
            b.draw(term, hovered=(i == self.focus and not b.disabled),
                   pressed=(held or i == self.chosen) and not b.disabled)

    # ---- events ---------------------------------------------------------

    def _choose(self, i: int) -> str:
        self.chosen = i
        self.focus = i
        self.pressed = None
        return self.buttons[i].label

    def _move(self, name: str) -> None:
        enabled = self._enabled()
        if not enabled:
            return
        if self.focus is None or self.focus not in enabled:
            self.focus = enabled[-1] if name in ("up", "left", "shift-tab") else enabled[0]
            self._focus_by_mouse = False
            return
        if name in ("tab", "shift-tab"):
            k = enabled.index(self.focus) + (1 if name == "tab" else -1)
            self.focus = enabled[k % len(enabled)]
            self._focus_by_mouse = False
            return
        dx, dy = _DIRS[name]
        cur = self.buttons[self.focus].rect
        cx, cy = cur.x + cur.w / 2, cur.y + cur.h / 2
        best, best_score = None, None
        for i in enabled:
            if i == self.focus:
                continue
            r = self.buttons[i].rect
            ox, oy = r.x + r.w / 2 - cx, r.y + r.h / 2 - cy
            along = ox * dx + oy * dy           # distance in the arrow's direction
            if along <= 0.5:
                continue
            across = abs(oy) if dx else abs(ox)
            score = along + 2 * across
            if best_score is None or score < best_score:
                best, best_score = i, score
        if best is not None:
            self.focus = best
            self._focus_by_mouse = False

    def on_event(self, ev) -> str | None:
        if isinstance(ev, Key):
            name = ev.name
            if name in _DIRS or name in ("tab", "shift-tab"):
                self._move(name)
                return None
            if name in ("enter", "space"):
                if self.focus is not None and not self.buttons[self.focus].disabled:
                    return self._choose(self.focus)
                enabled = self._enabled()
                if self.focus is None and len(enabled) == 1:
                    return self._choose(enabled[0])
                return None
            if len(name) == 1 and "1" <= name <= "9":
                i = int(name) - 1
                if i < len(self.buttons) and not self.buttons[i].disabled:
                    return self._choose(i)
            return None

        if isinstance(ev, Mouse):
            if ev.kind not in ("move", "down", "up"):
                return None
            i = self._at(ev.x, ev.y)
            self.hover = i
            if i is not None and not self.buttons[i].disabled:
                self.focus = i
                self._focus_by_mouse = True
            elif self._focus_by_mouse:
                self.focus = None
                self._focus_by_mouse = False
            if ev.kind == "down":
                self.pressed = i if i is not None and not self.buttons[i].disabled else None
            elif ev.kind == "up":
                was = self.pressed
                self.pressed = None
                if was is not None and was == i:
                    return self._choose(i)
        return None
