"""Story pane: the left half (UX overhaul, T4).

Keeps the whole story history, word-wraps it to the pane's width, and shows the
newest lines at the bottom. The mouse wheel scrolls back through the history;
any new line scrolls back to the bottom.

The pane only draws and keeps state. TerminalUI (ui/tui.py) decides when to wait.

Extras other tickets may use:
  StoryPane.add(text, fg=TEXT, bold=False)   one story line (wrapped)
  StoryPane.add_block(block, fg=TEXT)        lines kept as they are (banners)
  StoryPane.show_continue(label) / hide_continue()   the small Continue button
  StoryPane.continue_group                   its ButtonGroup while shown, else None
  StoryPane.waiting                          True draws a dim marker after the last line
"""

from __future__ import annotations

from ui.layout import Rect
from ui.loop import Mouse
from ui.term import DIM, TEXT
from ui.widgets import Button, ButtonGroup, wrap_text

HISTORY_LIMIT = 3000      # logical lines kept
WHEEL_STEP = 3            # rows per wheel tick
WAIT_MARK = " ▸"          # after the last line while a manual-mode line waits
MORE_BELOW = "▼ newer text below (scroll down)"


class StoryPane:
    def __init__(self, rect: Rect | None = None) -> None:
        self.rect = rect
        self.entries: list[tuple[str, tuple, bool, bool]] = []   # (text, fg, bold, keep_as_is)
        self.scroll = 0                   # rows scrolled up from the bottom
        self.waiting = False
        self.continue_group: ButtonGroup | None = None
        self._continue_label: str | None = None
        self._wrap_cache: tuple[int, int, list] | None = None   # (width, n_entries, rows)

    # ---- content ------------------------------------------------------------

    def set_rect(self, rect: Rect | None) -> None:
        if rect != self.rect:
            self.rect = rect
            self._wrap_cache = None
            self.scroll = min(self.scroll, self.max_scroll())

    def add(self, text: str, fg=TEXT, bold: bool = False) -> None:
        self._append((str(text), fg, bold, False))

    def add_block(self, block: str, fg=TEXT) -> None:
        lines = str(block).split("\n")
        # drop the empty first/last line a triple-quoted banner usually has
        if lines and not lines[0].strip():
            lines = lines[1:]
        if lines and not lines[-1].strip():
            lines = lines[:-1]
        for line in lines:
            self._append((line.rstrip(), fg, False, True))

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

    def wrapped(self) -> list[tuple[str, tuple, bool]]:
        """Every display row: (text, fg, bold). Cached per width."""
        width = self.rect.w if self.rect else 0
        cache = self._wrap_cache
        if cache and cache[0] == width and cache[1] <= len(self.entries):
            rows = cache[2]
            start = cache[1]
        else:
            rows, start = [], 0
        for text, fg, bold, as_is in self.entries[start:]:
            if as_is:
                rows.append((text[:width], fg, bold))
            else:
                for line in wrap_text(text, width) or [""]:
                    rows.append((line, fg, bold))
        self._wrap_cache = (width, len(self.entries), rows)
        return rows

    def _text_height(self) -> int:
        """Rows available for text (the Continue button takes 3 rows under the text)."""
        if not self.rect:
            return 0
        return max(1, self.rect.h - (3 if self._continue_label else 0))

    def max_scroll(self) -> int:
        if not self.rect:
            return 0
        return max(0, len(self.wrapped()) - self._text_height())

    def visible_rows(self) -> list[tuple[str, tuple, bool]]:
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
        return Rect(r.x, r.y + n, w, 3)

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
        for i, (text, fg, bold) in enumerate(rows):
            term.put(r.x, r.y + i, text, fg, bold=bold)
        scrolled = self.scroll > 0 and self.max_scroll() > 0
        if self.waiting and rows and not scrolled:
            last, _, _ = rows[-1]
            x = r.x + len(last)
            if x + len(WAIT_MARK) <= r.right:
                term.put(x, r.y + len(rows) - 1, WAIT_MARK, DIM)
        if self.continue_group is not None:
            btn = self.continue_group.buttons[0]
            btn.rect = self._continue_rect()
            if not scrolled:
                self.continue_group.draw(term)
        if scrolled:
            term.fill(Rect(r.x, r.bottom - 1, r.w, 1))
            msg = MORE_BELOW[: r.w]
            term.put(r.x + max(0, (r.w - len(msg)) // 2), r.bottom - 1, msg, DIM, bold=True)
