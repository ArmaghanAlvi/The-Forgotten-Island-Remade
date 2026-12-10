"""Boxes, buttons and button groups (contract sections 6 and 7).

Extras beyond the contract:
  wrap_text(text, width) -> list[str]      word wrap; long words are split
  draw_text_centered(term, rect, y, text, fg=TEXT, bold=False)
  fit_lines(text, width, max_lines)        wrap_text cut to max_lines; the last kept line ends in "…"
  tooltip_lines(texts, width, max_lines=3) rows needed to show the longest of texts wrapped
  draw_tooltip(term, rect, text, fg, max_lines=1)
                                           text wrapped onto the last max_lines inner rows of a box;
                                           text may be [(str, color or None), ...] segments (T10)
  segments_text(text) -> (plain, colors)   flatten such segments
  draw_too_small(term, layout)             the centered "make the window larger" message
  Button.lines(width) / Button.needed_height(label, width)   label wrapping (1 or 2 lines)
  A Button less than 3 rows high is drawn compact: one row, "‹ label ›", no border.
  ButtonGroup(buttons, focus=None), .draw(term), .focus, .hover, .reset()
  big_text(text) -> 5 rows; draw_big_text(term, rect, text, fg)   the large clock font (T10)
  crack_cells(w, h, seed) -> [(x, y, char, t)]   the day_reset crack, t in 0..1 (T10)
"""

from __future__ import annotations

import random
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


def fit_lines(text: str, width: int, max_lines: int) -> list[str]:
    """wrap_text(text, width), at most max_lines lines; if text didn't fit, the last
    line is cut and ends in "…"."""
    lines = wrap_text(text, width) if text else []
    if max_lines <= 0 or width <= 0:
        return []
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    last = " ".join([kept[-1]] + lines[max_lines:])
    kept[-1] = last if len(last) <= width else last[: max(0, width - 1)] + "…"
    return kept


TOOLTIP_PAD = 2          # columns kept free on each side of a tooltip inside its box


def tooltip_width(box_w: int) -> int:
    return max(1, box_w - 2 * TOOLTIP_PAD)


def tooltip_lines(texts, width: int, max_lines: int = 3) -> int:
    """Rows needed to show the longest of `texts` wrapped to `width` (1..max_lines)."""
    need = 1
    for t in texts:
        if t:
            need = max(need, len(wrap_text(t, width)))
    return max(1, min(max_lines, need))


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


def segments_text(text) -> tuple[str, list | None]:
    """A tooltip's text and per-character colors. text is a str, or a list of
    (str, RGB or None) segments (None = the default color). Colors are None for a str."""
    if text is None:
        return "", None
    if isinstance(text, str):
        return text, None
    plain, colors = [], []
    for seg, color in text:
        plain.append(seg)
        colors.extend([color] * len(seg))
    return "".join(plain), colors


def _put_colored(term, x: int, y: int, line: str, colors, fg) -> None:
    """line in runs of one color each (None in colors = fg)."""
    j, n = 0, len(line)
    while j < n:
        c = colors[j] if j < len(colors) else None
        k = j + 1
        while k < n and (colors[k] if k < len(colors) else None) == c:
            k += 1
        term.put(x + j, y, line[j:k], c or fg)
        j = k


def draw_tooltip(term, rect, text, fg=TEXT, max_lines: int = 1) -> None:
    """Show text in the last `max_lines` inner rows of a box (its bottom lines),
    word-wrapped, each line centered, the block centered in those rows. Text that
    needs more lines is cut with "…".

    text may also be a list of (str, color) segments (T10): each character keeps its
    segment's color across the wrapping (color None = fg; the "…" is fg)."""
    if not text or rect is None or rect.h < 3:
        return
    plain, colors = segments_text(text)
    if not plain:
        return
    max_lines = max(1, min(max_lines, rect.h - 2))
    inner = rect.inset(TOOLTIP_PAD, 0)
    lines = fit_lines(plain, inner.w, max_lines)
    top = rect.y + rect.h - 1 - max_lines + (max_lines - len(lines)) // 2
    cur = 0
    for i, line in enumerate(lines):
        if colors is None:
            draw_text_centered(term, inner, top + i, line, fg)
            continue
        line = line[: max(0, inner.w)]
        x = inner.x + (inner.w - len(line)) // 2
        # find the line in the text (wrapping only drops spaces between lines)
        body = line[:-1] if line.endswith("…") and plain.find(line, cur) < 0 else line
        at = plain.find(body, cur) if body else -1
        if at < 0:
            term.put(x, top + i, line, fg)
            continue
        line_colors = colors[at: at + len(body)] + [None] * (len(line) - len(body))
        cur = at + len(body)
        _put_colored(term, x, top + i, line, line_colors, fg)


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
        # Every state paints an opaque background (BLACK, HOVER_BG or PRESSED_BG), so
        # nothing underneath ever shows through a button.
        if self.disabled:
            bg, border, fg, bold = BLACK, DIM, DIM, False
        elif pressed:
            bg, border, fg, bold = PRESSED_BG, HOVER_BORDER, TEXT, True
        elif hovered:
            bg, border, fg, bold = HOVER_BG, HOVER_BORDER, TEXT, False
        else:
            bg, border, fg, bold = BLACK, BOX_BORDER, TEXT, False
        if self.rect.h < 3:                 # compact: one row, no border
            r = self.rect
            term.fill(r, " ", TEXT, bg)
            label = self.label
            if len(label) + 4 <= r.w:
                text = "‹ " + label + " ›"
            else:
                text = label if len(label) <= r.w else label[: max(0, r.w - 1)] + "…"
            draw_text_centered(term, r, r.y + (r.h - 1) // 2, text, fg, bold, bg)
            if border is BOX_BORDER and len(text) == len(label) + 4:   # idle: brackets in the border color
                x = r.x + (r.w - len(text)) // 2
                term.put(x, r.y + (r.h - 1) // 2, "‹", BOX_BORDER, bg)
                term.put(x + len(text) - 1, r.y + (r.h - 1) // 2, "›", BOX_BORDER, bg)
            return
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
TIE_COLS = 1.5           # arrow targets this close in line count as equally close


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
        # First choice: the nearest button in the same row (left/right) or the same
        # column (up/down), i.e. one whose rows (or columns) overlap the current one.
        # So Right from the left button of a grid row goes to its neighbour, never to a
        # centered button in the row below. Among the nearest, the one most in line
        # wins; two within TIE_COLS of each other count as a tie: the earlier one.
        lined = []
        for i in enabled:
            if i == self.focus:
                continue
            r = self.buttons[i].rect
            if dx:
                lined_up = r.y < cur.bottom and cur.y < r.bottom
            else:
                lined_up = r.x < cur.right and cur.x < r.right
            if not lined_up:
                continue
            ox, oy = r.x + r.w / 2 - cx, r.y + r.h / 2 - cy
            along = ox * dx + oy * dy
            if along > 0.5:
                lined.append((along, abs(oy) if dx else abs(ox), i))
        if lined:
            nearest = min(a for a, _, _ in lined)
            row = [(across, i) for a, across, i in lined if a <= nearest + 0.5]
            least = min(across for across, _ in row)
            self.focus = min(i for across, i in row if across <= least + TIE_COLS)
            self._focus_by_mouse = False
            return
        # Otherwise: the nearest button in that direction, by distance along the arrow
        # plus twice the distance across it.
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


# --------------------------------------------------------------------------
# Large clock font (T10, day_reset): an original 5-row block font
# --------------------------------------------------------------------------

BIG_FONT_ROWS = 5
_BIG_SRC = {
    "0": ["#####", "#   #", "#   #", "#   #", "#####"],
    "1": ["  #  ", " ##  ", "  #  ", "  #  ", " ### "],
    "2": ["#####", "    #", "#####", "#    ", "#####"],
    "3": ["#####", "    #", " ####", "    #", "#####"],
    "4": ["#   #", "#   #", "#####", "    #", "    #"],
    "5": ["#####", "#    ", "#####", "    #", "#####"],
    "6": ["#####", "#    ", "#####", "#   #", "#####"],
    "7": ["#####", "    #", "   # ", "  #  ", "  #  "],
    "8": ["#####", "#   #", "#####", "#   #", "#####"],
    "9": ["#####", "#   #", "#####", "    #", "#####"],
    ":": ["   ", " # ", "   ", " # ", "   "],
    "/": ["    #", "   # ", "  #  ", " #   ", "#    "],
    " ": ["   ", "   ", "   ", "   ", "   "],
    "A": [" ### ", "#   #", "#####", "#   #", "#   #"],
    "M": ["#   #", "## ##", "# # #", "#   #", "#   #"],
    "P": ["#### ", "#   #", "#### ", "#    ", "#    "],
}
BIG_FONT = {ch: [row.replace("#", "█") for row in rows] for ch, rows in _BIG_SRC.items()}


def big_text(text: str) -> list[str]:
    """text in the large font: BIG_FONT_ROWS strings of equal width, one column between
    letters. Characters the font doesn't have are drawn as a space."""
    glyphs = [BIG_FONT.get(ch.upper(), BIG_FONT[" "]) for ch in str(text)]
    if not glyphs:
        return [""] * BIG_FONT_ROWS
    return [" ".join(g[i] for g in glyphs) for i in range(BIG_FONT_ROWS)]


def draw_big_text(term, rect, text: str, fg=TEXT) -> None:
    """text in the large font, centered in rect. If it doesn't fit, plain text instead."""
    if rect is None or rect.w <= 0 or rect.h <= 0:
        return
    rows = big_text(text)
    w = len(rows[0])
    if w > rect.w or len(rows) > rect.h:
        draw_text_centered(term, rect, rect.y + rect.h // 2, str(text), fg, bold=True)
        return
    x = rect.x + (rect.w - w) // 2
    y = rect.y + (rect.h - len(rows)) // 2
    for i, row in enumerate(rows):
        term.put(x, y + i, row, fg)


# --------------------------------------------------------------------------
# The crack (T10, day_reset)
# --------------------------------------------------------------------------

_CRACK_DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
CRACK_FORKS = 8           # most extra branches one crack gets


def _crack_char(dx: int, dy: int, rng) -> str:
    if dy == 0:
        return "_" if rng.random() < 0.4 else "-"
    if dx == 0:
        return "|"
    return "\\" if dx == dy else "/"


def crack_cells(w: int, h: int, seed: int = 0, origin=None) -> list[tuple[int, int, str, float]]:
    """A crack across a w x h area: [(x, y, char, t)], t from 0 (the first cell, at the
    origin) to 1 (the farthest cell). Branches start from one point, wander within 45°
    of their heading (so each one always reaches an edge) and fork now and then.
    Deterministic for a seed; uses its own Random, never the game's."""
    if w <= 0 or h <= 0:
        return []
    rng = random.Random(seed)
    ox, oy = origin if origin is not None else (int(w * 0.42), int(h * 0.38))
    ox, oy = max(0, min(w - 1, ox)), max(0, min(h - 1, oy))
    cells: dict[tuple[int, int], tuple[str, int]] = {(ox, oy): ("*", 0)}
    first = rng.randrange(8)
    branches = [(ox, oy, (first + k * 8 // 5) % 8, 0) for k in range(5)]
    forks = 0
    while branches:
        x, y, main, dist = branches.pop()
        d = main
        while True:
            r = rng.random()
            if r < 0.22:
                d = (main + 1) % 8
            elif r < 0.44:
                d = (main - 1) % 8
            elif r < 0.7:
                d = main
            dx, dy = _CRACK_DIRS[d]
            x, y, dist = x + dx, y + dy, dist + 1
            if not (0 <= x < w and 0 <= y < h):
                break
            if (x, y) not in cells:
                cells[(x, y)] = (_crack_char(dx, dy, rng), dist)
            if forks < CRACK_FORKS and dist > 2 and rng.random() < 0.05:
                forks += 1
                branches.append((x, y, (main + rng.choice((-2, -1, 1, 2))) % 8, dist))
    far = max(dist for _, dist in cells.values()) or 1
    out = [(x, y, ch, dist / far) for (x, y), (ch, dist) in cells.items()]
    out.sort(key=lambda c: c[3])
    return out
