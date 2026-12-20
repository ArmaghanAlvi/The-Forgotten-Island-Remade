"""Overlay menus, story choices, notices and the rest sequence (T5).

Every function takes the TerminalUI first. It uses only these attributes
(T4 requirement 6): ui.term, ui.layout, ui.run(view) and, for choose(),
ui.log(text). Every animation runs through ui.run(view), so the story pane
and scene pane keep drawing underneath.

    choose(ui, prompt, options, disabled=None) -> str
    menu(ui, title, options, disabled=None, message=None) -> str
    notice(ui, text, button="OK") -> None
    close_menu(ui, fade=True) -> None
    rest(ui, healed) -> None

Extras beyond the contract:
    draw_open_menu(ui, term, now)   draws the overlay that is open but not
        waiting for input (between two calls). TerminalUI draws it as a
        background layer, so the box stays solid until close_menu fades it.
    set_open(ui, view) / open_view(ui) / discard_open(ui)
        the overlay that is "open": the last menu or notice, the hunt box after
        hunt_result, or the combat box during a fight. Anything with
        draw(term, rect, now) can be open; close_menu fades whichever it is.
    layout_menu(overlay, art, options, message, title, tooltips)   pure geometry,
        used by MenuView and the tests. Hover reasons wrap onto up to
        MAX_TOOLTIP_LINES rows at the bottom of the box.

Geometry: the box is layout.overlay. When its contents don't fit (the craft
list on a 120x34 window), it first tries removing the gaps between button
rows and making the box wider, then grows it up to the art area minus a
margin, so some art always shows around it.
"""

from __future__ import annotations

import weakref
from dataclasses import dataclass, field

from .layout import Rect
from .loop import Key, Mouse, Resize, View
from .term import TEXT
from .widgets import (Button, ButtonGroup, draw_box, draw_text_centered, draw_tooltip,
                      tooltip_lines, tooltip_width, wrap_text)

__all__ = ["choose", "menu", "notice", "close_menu", "rest", "draw_open_menu",
           "set_open", "open_view", "discard_open",
           "layout_menu", "button_columns", "MenuView", "MenuButton", "MenuGeometry"]

FADE_STEPS = 8          # contract section 7: 6-10 steps
CLOSE_FADE = 0.4        # seconds for close_menu(fade=True)
REST_FADE = 0.7         # rest: fade out, and fade back in
REST_HOLD = 2.0         # rest: seconds of black in between

MAX_SINGLE_COLUMN = 4   # up to 4 buttons stacked vertically, more go in 2 columns
PAD_X = 2               # border + one space on each side of the box
COL_GAP = 2             # columns between the two button columns
MIN_BUTTON_W = 24       # single-column buttons are at least this wide (if they fit)
ART_MARGIN_X = 2        # a grown box leaves at least this much art on each side
ART_MARGIN_Y = 1        # ... and above and below
MAX_TOOLTIP_LINES = 3   # hover reasons wrap onto at most this many rows


# --------------------------------------------------------------------------
# Geometry (pure, tested on its own)
# --------------------------------------------------------------------------

def button_columns(count: int) -> int:
    return 1 if count <= MAX_SINGLE_COLUMN else 2


def _label_height(label: str, width: int, max_lines: int | None = None) -> int:
    """Rows for a bordered button this wide: label lines + 2."""
    lines = max(1, len(wrap_text(label, max(1, width - 4))))
    if max_lines is not None:
        lines = min(lines, max_lines)
    return lines + 2


def _place_buttons(options, x0: int, y0: int, content_w: int, gap_y: int,
                   max_lines: int | None = None) -> tuple[list[Rect], int]:
    """Button rects starting at (x0, y0) inside a content area content_w wide.

    Returns (rects, total height). One column: buttons share one width and are
    centered. Two columns: row by row, a lone last button is centered.
    """
    n = len(options)
    if n == 0:
        return [], 0
    rects: list[Rect] = []
    if button_columns(n) == 1:
        w = min(content_w, max(MIN_BUTTON_W, max(len(o) for o in options) + 6))
        x = x0 + (content_w - w) // 2
        y = y0
        for i, label in enumerate(options):
            h = _label_height(label, w, max_lines)
            rects.append(Rect(x, y, w, h))
            y += h + (gap_y if i < n - 1 else 0)
        return rects, y - y0
    gap_x = COL_GAP + (content_w - COL_GAP) % 2     # odd leftover goes in the gap, so it stays centered
    col_w = (content_w - gap_x) // 2
    y = y0
    for row_start in range(0, n, 2):
        pair = options[row_start:row_start + 2]
        h = max(_label_height(label, col_w, max_lines) for label in pair)
        if len(pair) == 2:
            rects.append(Rect(x0, y, col_w, h))
            rects.append(Rect(x0 + col_w + gap_x, y, col_w, h))
        else:
            rects.append(Rect(x0 + (content_w - col_w) // 2, y, col_w, h))
        y += h + (gap_y if row_start + 2 < n else 0)
    return rects, y - y0


@dataclass
class MenuGeometry:
    box: Rect
    message: list[str]          # wrapped message lines, already cut to fit
    message_y: int              # row of the first message line
    buttons: list[Rect]
    tooltip_y: int              # first of the box's bottom inner lines (disabled reasons)
    content_w: int = 0
    compact: bool = False       # True when labels had to be cut to one line
    tooltip_lines: int = 1      # rows kept for the hover reason (wrapped)


def _measure(options, message, w: int, gap_y: int, max_lines=None, tooltips=()):
    content_w = max(1, w - 2 * PAD_X)
    msg = wrap_text(message, content_w) if message else []
    _, buttons_h = _place_buttons(options, 0, 0, content_w, gap_y, max_lines)
    sep = 1 if msg and options else 0
    content_h = len(msg) + sep + buttons_h
    tips = tooltip_lines(tooltips, tooltip_width(w), MAX_TOOLTIP_LINES)
    return msg, content_h, content_h + 2 + tips   # + top border, tooltip lines, bottom border


def _centered(art: Rect, w: int, h: int) -> Rect:
    return Rect(art.x + (art.w - w) // 2, art.y + (art.h - h) // 2, w, h)


def layout_menu(overlay: Rect, art: Rect | None, options: list[str],
                message: str | None = None, title: str | None = None,
                tooltips=()) -> MenuGeometry:
    """Where the box, the message and each button go.

    The box is `overlay` when everything fits. Otherwise, in order of
    preference: drop the gaps between button rows, widen the box, grow it
    (up to `art` minus a margin), and finally cut labels to one line.
    `tooltips` are the hover reasons; enough bottom rows are kept for the
    longest one wrapped (up to MAX_TOOLTIP_LINES).
    """
    tooltips = [t for t in (tooltips or ()) if t]
    art = art or overlay
    max_w = max(overlay.w, art.w - 2 * ART_MARGIN_X)
    max_h = max(overlay.h, art.h - 2 * ART_MARGIN_Y)
    widths = list(range(overlay.w, max_w + 1, 2))
    if widths[-1] != max_w:
        widths.append(max_w)

    chosen = None
    for limit in (overlay.h, max_h):            # 1: keep the height, 2: let it grow
        for w in widths:
            for gap in (1, 0):
                msg, content_h, need = _measure(options, message, w, gap, None, tooltips)
                if need <= limit:
                    chosen = (w, max(overlay.h, need), gap, msg, content_h, None)
                    break
            if chosen:
                break
        if chosen:
            break

    compact = chosen is None
    if compact:                                  # last resort: one-line labels
        w, gap, max_lines = max_w, 0, 1
        msg, content_h, need = _measure(options, message, w, gap, max_lines, tooltips)
        if need > max_h and msg:
            room = max(0, len(msg) - (need - max_h))
            msg = msg[:room]
            if msg:
                msg[-1] = msg[-1][: max(0, len(msg[-1]) - 1)] + "…"
            sep = 1 if msg and options else 0
            content_h = len(msg) + sep + _place_buttons(options, 0, 0, w - 2 * PAD_X, gap, 1)[1]
        chosen = (w, max_h, gap, msg, content_h, max_lines)

    w, h, gap, msg, content_h, max_lines = chosen
    box = overlay if (w, h) == (overlay.w, overlay.h) else _centered(art, w, h)
    content_w = w - 2 * PAD_X
    x0 = box.x + PAD_X
    tips = tooltip_lines(tooltips, tooltip_width(w), MAX_TOOLTIP_LINES)
    tooltip_y = box.y + box.h - 1 - tips
    area_top, area_h = box.y + 1, box.h - 2 - tips   # rows between the top border and the tooltip lines
    # Extended: centered in the whole box (tooltip rows included, as they look empty
    # until a hover), but never running into the tooltip rows. With four actions (the
    # beach's "Walk the beach") the old centering left no row above the buttons.
    top = area_top + max(0, min(area_h - content_h, (box.h - 2 - content_h) // 2))
    sep = 1 if msg and options else 0
    rects, _ = _place_buttons(options, x0, top + len(msg) + sep, content_w, gap, max_lines)
    return MenuGeometry(box, msg, top, rects, tooltip_y, content_w, compact, tips)


# --------------------------------------------------------------------------
# Buttons that can show more than two lines (long craft recipes)
# --------------------------------------------------------------------------

class MenuButton(Button):
    def lines(self) -> list[str]:
        inner_w = max(1, self.rect.w - 4)
        inner_h = max(1, self.rect.h - 2)
        wrapped = wrap_text(self.label, inner_w) or [""]
        if len(wrapped) <= inner_h:
            return wrapped
        keep = wrapped[: inner_h - 1]
        last = " ".join(wrapped[inner_h - 1:])
        if len(last) > inner_w:
            last = last[: inner_w - 1] + "…"
        return keep + [last]


# --------------------------------------------------------------------------
# Per-UI state: which menu is open, where the mouse was, which rects are dimmed
# --------------------------------------------------------------------------

@dataclass
class _OverlayState:
    open_view: "MenuView | None" = None
    last_mouse: tuple[int, int] | None = None
    dimmed: set = field(default_factory=set)


_states: "weakref.WeakKeyDictionary[object, _OverlayState]" = weakref.WeakKeyDictionary()


def _state(ui) -> _OverlayState:
    st = _states.get(ui)
    if st is None:
        st = _OverlayState()
        _states[ui] = st
    return st


def _usable(layout) -> bool:
    return (layout is not None and not getattr(layout, "too_small", False)
            and getattr(layout, "overlay", None) is not None)


def _set_dim(ui, st: _OverlayState, rect, factor: float) -> None:
    ui.term.set_dim(rect, factor)
    if factor >= 1.0:
        st.dimmed.discard(rect)
    else:
        st.dimmed.add(rect)


def _undim_all(ui, st: _OverlayState) -> None:
    for rect in list(st.dimmed):
        ui.term.set_dim(rect, 1.0)
    st.dimmed.clear()


def _step(progress: float, steps: int = FADE_STEPS) -> float:
    """Progress 0..1 snapped to `steps` even steps (stepped fades, contract section 7)."""
    return min(steps, int(max(0.0, progress) * steps + 1e-9)) / steps


# --------------------------------------------------------------------------
# Views
# --------------------------------------------------------------------------

class MenuView(View):
    """A box with an optional title (in the top border), message and buttons.

    Returns the chosen label. Disabled options can't be chosen by mouse or
    keyboard; hovering one shows its reason on the box's bottom line.
    With fade_in=(rect_fn, duration), `rect_fn()` (the right half) fades in
    from black first and input is ignored until it has.
    """

    def __init__(self, ui, title: str | None, options: list[str],
                 disabled: dict[str, str] | None = None, message: str | None = None,
                 fade_in: tuple | None = None) -> None:
        self.ui = ui
        self.uses_dim = fade_in is not None
        self.title = title
        self.options = list(options)
        self.disabled = dict(disabled or {})
        self.message = message
        self.done = False
        self.result = None
        self.geometry: MenuGeometry | None = None
        self._key = None
        self.group = ButtonGroup([
            MenuButton(label, Rect(0, 0, 0, 0), label in self.disabled, self.disabled.get(label))
            for label in self.options])
        self._fade_in = fade_in
        self._t0 = None
        self._fade_done = fade_in is None
        self._fade_rect = None
        self._mouse_restored = False

    # ---- geometry ---------------------------------------------------------

    def sync(self, rect=None) -> MenuGeometry | None:
        layout = getattr(self.ui, "layout", None)
        overlay = layout.overlay if _usable(layout) else rect
        if overlay is None:
            return None
        art = getattr(layout, "art", None) if layout is not None else None
        key = (overlay, art)
        if key != self._key:
            self._key = key
            self.geometry = layout_menu(overlay, art, self.options, self.message, self.title,
                                        list(self.disabled.values()))
            for b, r in zip(self.group.buttons, self.geometry.buttons):
                b.rect = r
        return self.geometry

    # ---- View -------------------------------------------------------------

    def tick(self, now: float) -> None:
        if self._t0 is None:
            self._t0 = now

    def _draw_fade_in(self, now: float) -> None:
        st = _state(self.ui)
        rect_fn, duration = self._fade_in
        rect = rect_fn()
        if self._fade_rect is not None and rect != self._fade_rect:
            _set_dim(self.ui, st, self._fade_rect, 1.0)
        self._fade_rect = rect
        t0 = self._t0 if self._t0 is not None else now
        f = 1.0 if duration <= 0 else _step((now - t0) / duration)
        if rect is not None:
            _set_dim(self.ui, st, rect, f)
        if f >= 1.0:
            self._fade_done = True

    def draw(self, term, rect, now: float) -> None:
        g = self.sync(rect)
        if not self._fade_done:
            self._draw_fade_in(now)
        if g is None:
            return
        if not self._mouse_restored and self._fade_done:
            self._mouse_restored = True
            last = _state(self.ui).last_mouse
            if last is not None:            # hover shows at once if the mouse is already there
                self.group.on_event(Mouse("move", *last))
        draw_box(term, g.box, self.title)
        for i, line in enumerate(g.message):
            draw_text_centered(term, Rect(g.box.x + PAD_X, 0, g.content_w, 1),
                               g.message_y + i, line, TEXT)
        self.group.draw(term)
        draw_tooltip(term, g.box, self.group.hovered_tooltip(), TEXT, g.tooltip_lines)

    def on_event(self, ev) -> None:
        if isinstance(ev, Mouse):
            _state(self.ui).last_mouse = (ev.x, ev.y)
        if isinstance(ev, Resize) or not self._fade_done or self.geometry is None:
            return
        if not isinstance(ev, (Key, Mouse)):
            return
        label = self.group.on_event(ev)
        if label is not None and label not in self.disabled:
            self.done, self.result = True, label


class _TimedView(View):
    """Base for the fades: timing starts at the first tick, ignores all input,
    and finishes only after the final step has been drawn."""

    def __init__(self, ui, duration: float) -> None:
        self.ui = ui
        self.duration = duration
        self.done = False
        self.result = None
        self._t0 = None
        self._final_drawn = False

    def progress(self, now: float) -> float:
        if self._t0 is None or self.duration <= 0:
            return 1.0 if self._t0 is not None else 0.0
        return min(1.0, (now - self._t0) / self.duration)

    def tick(self, now: float) -> None:
        if self._t0 is None:
            self._t0 = now
        # Finish after the last frame, or anyway if the UI stopped drawing (window too small).
        if self._final_drawn or now - self._t0 > self.duration + 1.0:
            self.done = True

    def on_event(self, ev) -> None:   # input during a fade is thrown away
        if isinstance(ev, Mouse):
            _state(self.ui).last_mouse = (ev.x, ev.y)


def _box_of(view, rect):
    """The rect a view's box covers: a menu's (possibly grown) box, else the overlay rect."""
    sync = getattr(view, "sync", None)
    if sync is not None:
        g = sync(rect)
        return g.box if g is not None else None
    return rect


class _CloseFade(_TimedView):
    """Box contents dim to black, then the art under the box comes back from black.
    Works for any open overlay (a menu, the hunt box, the combat box)."""

    uses_dim = True

    def __init__(self, ui, menu_view, duration: float = CLOSE_FADE) -> None:
        super().__init__(ui, duration)
        self.menu_view = menu_view
        self._rects: set = set()

    def draw(self, term, rect, now: float) -> None:
        st = _state(self.ui)
        if rect is None:
            return
        box = _box_of(self.menu_view, rect)
        if box is None:
            return
        for old in self._rects - {box}:
            _set_dim(self.ui, st, old, 1.0)
        self._rects = {box}
        p = _step(self.progress(now))
        if p < 0.5:                               # first half: the box fades out
            self.menu_view.draw(term, rect, now)
            _set_dim(self.ui, st, box, 1.0 - 2 * p)
        else:                                     # second half: the art fades in
            _set_dim(self.ui, st, box, 2 * p - 1.0)
        if p >= 1.0:
            self._final_drawn = True


class _DimView(_TimedView):
    """Dims rect_fn() from `start` to `end` in even steps; draws `under` (an
    open menu) on top without letting it take input."""

    uses_dim = True

    def __init__(self, ui, rect_fn, start: float, end: float, duration: float,
                 under: MenuView | None = None) -> None:
        super().__init__(ui, duration)
        self.rect_fn = rect_fn
        self.start, self.end = start, end
        self.under = under
        self._rect = None

    def draw(self, term, rect, now: float) -> None:
        st = _state(self.ui)
        if self.under is not None:
            self.under.draw(term, rect, now)
        r = self.rect_fn()
        if self._rect is not None and r != self._rect:
            _set_dim(self.ui, st, self._rect, 1.0)
        self._rect = r
        p = _step(self.progress(now))
        if r is not None:
            _set_dim(self.ui, st, r, self.start + (self.end - self.start) * p)
        if p >= 1.0:
            self._final_drawn = True


# --------------------------------------------------------------------------
# Public functions (TerminalUI delegates to these)
# --------------------------------------------------------------------------

def menu(ui, title: str, options: list[str], disabled: dict[str, str] | None = None,
         message: str | None = None) -> str:
    """Overlay menu that stays open after a pick; a following menu swaps in place."""
    st = _state(ui)
    view = MenuView(ui, title, options, disabled, message)
    result = ui.run(view)
    st.open_view = view
    return result


def choose(ui, prompt: str, options: list[str], disabled: dict[str, str] | None = None) -> str:
    """Story choice: prompt to the story pane, options as overlay buttons, closes after."""
    ui.log(prompt)
    result = menu(ui, None, options, disabled, prompt)
    close_menu(ui, fade=True)
    return result


def notice(ui, text: str, button: str = "OK") -> None:
    """Text in the overlay with one button. The box stays open, like menu()."""
    menu(ui, None, [button], None, text)


def close_menu(ui, fade: bool = True) -> None:
    """Take the open box away (a menu, the hunt box or the combat box) so only the
    art shows; with fade, over about 0.4 s."""
    st = _state(ui)
    view, st.open_view = st.open_view, None
    if view is None:
        return
    if fade:
        try:
            ui.run(_CloseFade(ui, view))
        finally:
            _undim_all(ui, st)


def set_open(ui, view) -> None:
    """Make `view` the open overlay: drawn between calls, faded by close_menu.
    None closes it at once, without a fade."""
    _state(ui).open_view = view


def open_view(ui):
    return _state(ui).open_view


def discard_open(ui) -> None:
    """Forget the open overlay without a fade (e.g. once death() has blacked out the right half)."""
    st = _state(ui)
    st.open_view = None
    _undim_all(ui, st)


def _overlay_rect(ui):
    get = getattr(ui, "overlay_rect", None)
    if get is not None:
        return get()
    layout = getattr(ui, "layout", None)
    return layout.overlay if _usable(layout) else None


def draw_open_menu(ui, term, now: float) -> None:
    """Background layer: the open overlay, drawn without taking input."""
    view = _state(ui).open_view
    if view is None:
        return
    rect = _overlay_rect(ui)
    if rect is not None:
        view.draw(term, rect, now)


def rest(ui, healed: float) -> None:
    """Right half to black (~0.7 s), black for ~2 s, back (~0.7 s) with the heal notice."""
    from game.mechanics import rest_message

    st = _state(ui)

    def right():
        layout = getattr(ui, "layout", None)
        return layout.right if _usable(layout) else None

    under = st.open_view
    try:
        ui.run(_DimView(ui, right, 1.0, 0.0, REST_FADE, under=under))
        ui.run(_DimView(ui, right, 0.0, 0.0, REST_HOLD, under=under))
        st.open_view = None
        view = MenuView(ui, None, ["OK"], None, rest_message(healed), fade_in=(right, REST_FADE))
        ui.run(view)
        st.open_view = view
    finally:
        _undim_all(ui, st)
