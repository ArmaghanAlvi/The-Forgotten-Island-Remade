"""Screen geometry (contract section 5).

Column ranges in the contract are inclusive: with C columns the story pane
covers x = 1 .. C//2 - 2, the divider is column C//2 and the right half covers
x = C//2 + 1 .. C - 1 (the last column).

Extras: Rect.right / bottom / contains() / inset(), Layout.too_small_message.
"""

from __future__ import annotations

from dataclasses import dataclass

MIN_COLS = 120
MIN_ROWS = 34
STATUS_ROWS = 9


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    @property
    def right(self) -> int:
        """First column after the rect."""
        return self.x + self.w

    @property
    def bottom(self) -> int:
        """First row after the rect."""
        return self.y + self.h

    def contains(self, x: int, y: int) -> bool:
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h

    def inset(self, dx: int, dy: int | None = None) -> "Rect":
        dy = dx if dy is None else dy
        return Rect(self.x + dx, self.y + dy, max(0, self.w - 2 * dx), max(0, self.h - 2 * dy))


class Layout:
    def __init__(self, cols: int, rows: int, ending_mode: bool = False) -> None:
        self.cols = cols
        self.rows = rows
        self.ending_mode = ending_mode
        self.too_small = cols < MIN_COLS or rows < MIN_ROWS
        half = cols // 2
        self.divider = Rect(half, 0, 1, rows)

        if ending_mode:
            self.story = Rect(1, 0, max(0, cols - 2), rows)
            self.right = self.art = self.status = self.overlay = None
            return

        self.story = Rect(1, 0, max(0, half - 2), rows)
        self.right = Rect(half + 1, 0, max(0, cols - 1 - half), rows)
        status_h = min(STATUS_ROWS, rows)
        self.status = Rect(self.right.x, rows - status_h, self.right.w, status_h)
        self.art = Rect(self.right.x, 0, self.right.w, rows - status_h)

        art = self.art
        w = min(art.w, max(46, round(0.64 * art.w)))
        h = min(art.h, max(16, round(0.62 * art.h)))
        self.overlay = Rect(art.x + (art.w - w) // 2, art.y + (art.h - h) // 2, w, h)

    def with_ending_mode(self, on: bool) -> "Layout":
        return Layout(self.cols, self.rows, ending_mode=on)

    @property
    def too_small_message(self) -> str:
        return f"Please make the window larger (need {MIN_COLS}×{MIN_ROWS}, now {self.cols}×{self.rows})"

    def __repr__(self) -> str:
        return f"Layout({self.cols}, {self.rows}, ending_mode={self.ending_mode})"
