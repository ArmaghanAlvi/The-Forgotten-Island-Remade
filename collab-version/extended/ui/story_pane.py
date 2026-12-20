"""Story pane: the left half (UX overhaul, T4).

Keeps the whole story history, word-wraps it to the pane's width, and shows the
newest lines at the bottom. The mouse wheel scrolls back through the history;
any new line scrolls back to the bottom.

The pane only draws and keeps state. TerminalUI (ui/tui.py) decides when to wait.

Extras other tickets may use:
  StoryPane.add(text, fg=TEXT, bold=False, gap=False)   one story line (wrapped);
                                             gap=True adds one empty row after it (T10)
  StoryPane.add_gap()                        one empty row
  StoryPane.add_block(block, fg=TEXT)        banner lines drawn exactly as written
  StoryPane.set_centered(on)                 ending mode: center everything (T10)
  StoryPane.wrapped() / visible_rows()       Row(text, fg, bold, flags, x) tuples
  StoryPane.show_continue(label) / hide_continue()   the small Continue button
  StoryPane.continue_group                   its ButtonGroup while shown, else None
  StoryPane.waiting                          True draws a dim marker after the last line
  parse_styled(text) -> (plain, italic flags or None)

Escape codes in story text: SGR 3 / 23 / 0 (as in the 2022 line
"You \x1B[3mremember\x1B[0m dying.") turn italics on and off, and the words in
between are drawn in italics. Every other escape sequence is removed, so no raw
"[3m" can ever show up.

Glitch lines (T12): at low sanity the game corrupts some story lines with printable
ASCII (#%&@$?!/|*=~^ and backslashes). They are drawn like any other line: long runs
without spaces are broken at the pane's width, and if a glitch broke one of the line's escape codes
(the ESC or the "[" replaced), what is left of it ("[3m", "%3m") is removed too, so no
escape code leaks into the pane. Control characters never reach the screen.
"""

from __future__ import annotations

import re

from typing import NamedTuple

from ui.layout import Rect
from ui.loop import Mouse
from ui.term import DIM, ESCAPE_RE, TEXT
from ui.widgets import Button, ButtonGroup, wrap_text

HISTORY_LIMIT = 3000      # logical lines kept
WHEEL_STEP = 3            # rows per wheel tick
WAIT_MARK = " ▸"          # after the last line while a manual-mode line waits
MORE_BELOW = "▼ newer text below (scroll down)"
CENTER_MAX_WIDTH = 100   # ending mode: text lines wrap at min(100, width - 4)


# What is left of an SGR code once a glitch replaced its ESC: "[3m", "[0m", "[23m"
_SGR_REMNANT = re.compile(r"\[[0-9;]{0,4}m")
# ...or its "[" (after a lone ESC, or ESC + one char, has been dropped): "%3m", "3m"
_AFTER_BROKEN_ESC = re.compile(r"[!-/:-@\[-`{-~]?[0-9;]{0,3}m")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1a\x1c-\x1f\x7f]")


def _clean(seg: str) -> str:
    """A piece of story text between escape codes: SGR remnants and control
    characters (other than line breaks) removed."""
    if "[" in seg:
        seg = _SGR_REMNANT.sub("", seg)
    return _CONTROL.sub("", seg) if _CONTROL.search(seg) else seg


def parse_styled(text: str):
    """Split out escape codes. Returns (plain text, per-character italic flags), the
    flags None when nothing is italic. Only SGR italic on (3), off (23) and reset (0
    or empty) matter; any other escape sequence is dropped."""
    if "\x1b" not in text:
        text = _clean(text)
        return text, None
    out: list[str] = []
    flags: list[bool] = []
    italic = False
    pos = 0
    for m in ESCAPE_RE.finditer(text):
        if m.start() < pos:              # inside a broken code's remains, already skipped
            continue
        seg = _clean(text[pos:m.start()])
        out.append(seg)
        flags.extend([italic] * len(seg))
        pos = m.end()
        code = m.group()
        if not (code.startswith("\x1b[") or code.startswith("\x1b]")):
            # a lone ESC (a glitch replaced its "["): drop the rest of the code too
            rest = _AFTER_BROKEN_ESC.match(text, pos)
            if rest is not None:
                pos = rest.end()
            continue
        if code.startswith("\x1b[") and code.endswith("m"):
            params = code[2:-1].split(";") if code[2:-1] else ["0"]
            for p in params:
                if p in ("", "0", "23"):
                    italic = False
                elif p == "3":
                    italic = True
    seg = _clean(text[pos:])
    out.append(seg)
    flags.extend([italic] * len(seg))
    plain = "".join(out)
    return plain, (tuple(flags) if any(flags) else None)


def _wrap_styled(text: str, flags, width: int) -> list[tuple[str, tuple | None]]:
    """wrap_text, keeping each line's italic flags (found by locating the line in text)."""
    lines = wrap_text(text, width) or [""]
    if flags is None:
        return [(line, None) for line in lines]
    out = []
    cur = 0
    for line in lines:
        i = text.find(line, cur) if line else -1
        if i < 0:
            out.append((line, None))
            continue
        f = flags[i:i + len(line)]
        cur = i + len(line)
        out.append((line, f if any(f) else None))
    return out


class Row(NamedTuple):
    """One display row of the story pane."""
    text: str
    fg: tuple
    bold: bool
    flags: tuple | None          # italic flags per character, or None
    x: int = 0                   # columns from the pane's left edge (centered mode)


class StoryPane:
    def __init__(self, rect: Rect | None = None) -> None:
        self.rect = rect
        # (kind, text, fg, bold, italic flags or None, block width)
        # kind: "text" (wrapped), "block" (a banner line, kept as is) or "gap" (one empty row)
        self.entries: list[tuple] = []
        self.scroll = 0                   # rows scrolled up from the bottom
        self.waiting = False
        self.centered = False             # ending mode: everything centered (T10)
        self.continue_group: ButtonGroup | None = None
        self._continue_label: str | None = None
        self._wrap_cache: tuple | None = None   # (width, centered, n_entries, rows)

    # ---- content ------------------------------------------------------------

    def set_rect(self, rect: Rect | None) -> None:
        if rect != self.rect:
            self.rect = rect
            self._wrap_cache = None
            self.scroll = min(self.scroll, self.max_scroll())

    def set_centered(self, on: bool) -> None:
        """Ending mode (T10): text lines wrap at min(100, width - 4) and are centered one
        by one; each banner is centered as a block (one offset for all its lines), and
        since Extended each part of a banner between empty lines is its own block."""
        on = bool(on)
        if on != self.centered:
            self.centered = on
            self._wrap_cache = None
            self.scroll = min(self.scroll, self.max_scroll())

    def add(self, text: str, fg=TEXT, bold: bool = False, gap: bool = False) -> None:
        """One story line, word-wrapped. gap=True adds one empty row after it (T10:
        TerminalUI does that for story, timed_line and log)."""
        plain, flags = parse_styled(str(text))
        self._append(("text", plain, fg, bold, flags, 0))
        if gap:
            self.add_gap()

    def add_gap(self) -> None:
        """One empty row (the gap after a story line, or after a group of dots)."""
        self._append(("gap", "", TEXT, False, None, 0))

    def add_block(self, block: str, fg=TEXT) -> None:
        """A banner, drawn exactly as written: never wrapped, no spaces trimmed, no
        backslashes touched (only cropped at the pane's edge). The empty first and last
        line a triple-quoted banner usually has are dropped. A block of nothing but line
        breaks ("\\n" * 8, the ending gap) gives that many empty rows."""
        block = str(block)
        lines = block.split("\n")
        if all(not line.strip() for line in lines):
            lines = [""] * (len(lines) - 1)
        else:
            if not lines[0].strip():
                lines = lines[1:]
            if not lines[-1].strip():
                lines = lines[:-1]
        parsed = [parse_styled(line) for line in lines]
        # Extended: in ending mode each part of the banner between empty lines (each word
        # of the ending's title) is centered on its own, like the title screen's words.
        group: list = []

        def flush() -> None:
            width = max((len(plain.rstrip()) for plain, _ in group), default=0)
            for plain, flags in group:
                self._append(("block", plain, fg, False, flags, width))
            group.clear()

        for plain, flags in parsed:
            if plain.strip():
                group.append((plain, flags))
            else:
                flush()
                self._append(("block", plain, fg, False, flags, 0))
        flush()

    def _append(self, entry) -> None:
        self.entries.append(entry)
        if len(self.entries) > HISTORY_LIMIT:
            del self.entries[: len(self.entries) - HISTORY_LIMIT]
            self._wrap_cache = None
        self.scroll = 0

    def clear(self) -> None:
        self.entries.clear()
        self._wrap_cache = None
        self.scroll = 0
        self.waiting = False
        self.hide_continue()

    # ---- wrapping -----------------------------------------------------------

    def text_width(self) -> int:
        """Width text lines wrap at: the pane's width, or min(100, width - 4) centered."""
        width = self.rect.w if self.rect else 0
        if self.centered:
            return max(1, min(CENTER_MAX_WIDTH, width - 4))
        return width

    def wrapped(self) -> list[Row]:
        """Every display row (Row: text, fg, bold, italic flags, x offset). Cached per
        width and mode; gaps are empty rows, so scrolling counts them like any other."""
        width = self.rect.w if self.rect else 0
        cache = self._wrap_cache
        if cache and cache[0] == width and cache[1] == self.centered and cache[2] <= len(self.entries):
            rows = cache[3]
            start = cache[2]
        else:
            rows, start = [], 0
        center = self.centered
        tw = self.text_width()
        for kind, text, fg, bold, flags, block_w in self.entries[start:]:
            if kind == "gap":
                rows.append(Row("", fg, False, None, 0))
            elif kind == "block":
                x = max(0, (width - block_w) // 2) if center else 0
                room = max(0, width - x)
                f = flags[:room] if flags else None
                rows.append(Row(text[:room], fg, bold, f if f and any(f) else None, x))
            else:
                for line, f in _wrap_styled(text, flags, tw):
                    x = max(0, (width - len(line)) // 2) if center else 0
                    rows.append(Row(line, fg, bold, f, x))
        self._wrap_cache = (width, self.centered, len(self.entries), rows)
        return rows

    def ends_with_gap(self) -> bool:
        return bool(self.entries) and self.entries[-1][0] == "gap"

    def _text_height(self) -> int:
        """Rows available for text (the Continue button takes 3 rows under the text)."""
        if not self.rect:
            return 0
        return max(1, self.rect.h - (3 if self._continue_label else 0))

    def max_scroll(self) -> int:
        if not self.rect:
            return 0
        return max(0, len(self.wrapped()) - self._text_height())

    def visible_rows(self) -> list[Row]:
        rows = self.wrapped()
        h = self._text_height()
        end = len(rows) - min(self.scroll, self.max_scroll())
        return rows[max(0, end - h): end]

    # ---- continue button ------------------------------------------------------

    def show_continue(self, label: str = "Continue") -> ButtonGroup:
        self._continue_label = label
        self.scroll = 0
        self.continue_group = ButtonGroup([Button(label, self._continue_rect())])
        return self.continue_group

    def hide_continue(self) -> None:
        self._continue_label = None
        self.continue_group = None

    def _continue_rect(self) -> Rect:
        r = self.rect or Rect(0, 0, 0, 0)
        label = self._continue_label or "Continue"
        n = min(len(self.visible_rows()), self._text_height())
        w = min(max(12, len(label) + 6), max(1, r.w))
        x = r.x + (r.w - w) // 2 if self.centered else r.x
        return Rect(x, r.y + n, w, 3)

    # ---- events -------------------------------------------------------------

    def on_event(self, ev) -> bool:
        """Mouse wheel over the pane scrolls. Returns True if the event was used."""
        if not isinstance(ev, Mouse) or not self.rect or not self.rect.contains(ev.x, ev.y):
            return False
        if ev.kind == "wheel_up":
            self.scroll = min(self.max_scroll(), self.scroll + WHEEL_STEP)
            return True
        if ev.kind == "wheel_down":
            self.scroll = max(0, self.scroll - WHEEL_STEP)
            return True
        return False

    def hit(self, x: int, y: int) -> bool:
        return bool(self.rect) and self.rect.contains(x, y)

    # ---- drawing ------------------------------------------------------------

    def draw(self, term, now: float = 0.0) -> None:
        r = self.rect
        if not r or r.w <= 0 or r.h <= 0:
            return
        rows = self.visible_rows()
        for i, (text, fg, bold, flags, dx) in enumerate(rows):
            x0 = r.x + dx
            term.put(x0, r.y + i, text, fg, bold=bold)
            if flags:
                # redraw each italic run over the plain text
                j, n = 0, len(text)
                while j < n:
                    if not flags[j]:
                        j += 1
                        continue
                    k = j
                    while k < n and flags[k]:
                        k += 1
                    term.put(x0 + j, r.y + i, text[j:k], fg, bold=bold, italic=True)
                    j = k
        scrolled = self.scroll > 0 and self.max_scroll() > 0
        if self.waiting and rows and not scrolled:
            # right after the last text line (above the gap row, if there is one)
            i = len(rows) - 1
            if self.ends_with_gap() and i > 0:
                i -= 1
            text, _fg, _bold, _flags, dx = rows[i]
            x = r.x + dx + len(text)
            if x + len(WAIT_MARK) <= r.right:
                term.put(x, r.y + i, WAIT_MARK, DIM)
        if self.continue_group is not None:
            btn = self.continue_group.buttons[0]
            btn.rect = self._continue_rect()
            if not scrolled:
                self.continue_group.draw(term)
        if scrolled:
            term.fill(Rect(r.x, r.bottom - 1, r.w, 1))
            msg = MORE_BELOW[: r.w]
            term.put(r.x + max(0, (r.w - len(msg)) // 2), r.bottom - 1, msg, DIM, bold=True)
