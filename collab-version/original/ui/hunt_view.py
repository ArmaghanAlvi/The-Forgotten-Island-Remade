"""Hunting / fishing minigame in the overlay box (ticket T6, contract sections 3 and 7).

    hunt(ui, kind, animal, delay, window, sanity_miss=False) -> "hit" | "early" | "late" | "missed"
    hunt_result(ui, text)

Sanity miss (T12): the game rolls it before calling. If the press is on time (a hit)
but sanity_miss is True, the letter blinks and vanishes as on a late shot, the box
shows MISSED_TEXT ("You...missed?") and hunt() returns "missed".

The ui object is TerminalUI (T4 requirement 6): ui.term, ui.layout, ui.run(view).
ui.log(text) is used, if present, to put the old intro lines in the story pane.
ui.scene_pane.scene, if present, picks the ground color (art.scenes.ground_style).
After hunt() and hunt_result() the box is the open overlay (ui.menus.set_open),
so it stays on screen until the next menu replaces it or close_menu fades it.

The box (BLACK, BOX_BORDER) is split in two:
  top half     a ground line with "@" standing near the left end; the animal's
               first letter (uppercase) appears near the right end. The ground
               is "─" in the scene's ground color, or a blue "~" when fishing.
  bottom half  the instructions, later the result text and a Continue button

Timing:
  - The delay starts when the first frame of the box has been flushed.
  - Reaction time is measured from the moment the frame that contains the
    letter has been flushed (hunt() hooks term.flush while the view runs).
  - Enter, Space, or a mouse press inside the box count as a press.
  - classify(): no letter yet -> "early"; reaction < window[0] -> "early"
    (as in the original game, where a press under the minimum was "too
    early"); window[0] <= reaction <= window[1] -> "hit"; later -> "late".
    No press by window[1] -> "late".
  - Input buffered before the box opened is thrown away (discard_pending).

Extras beyond the contract:
  classify(appeared_at, pressed_at, window)   the pure timing rule
  HuntView(kind, animal, delay, window, clock=time.monotonic)
      .frame_flushed(t)   called right after each flush (the timing anchor)
      .reaction           seconds from the letter to the press, or None
  ResultView(kind, text)
  play(ui, kind, animal, delay, window) -> HuntView   hunt() without the
      unwrapping, so demos can read the reaction time
  discard_pending(term)
"""

from __future__ import annotations

import time
from contextlib import contextmanager

from art.scenes import ground_style

from .layout import Rect
from .loop import Key, Mouse, View
from .term import BAD, BLACK, BOX_BORDER, DIM, TEXT
from .widgets import Button, ButtonGroup, draw_box, draw_text_centered, wrap_text

INSTRUCTIONS = {
    "hunt": "You slowly draw back your bow. Press Enter, Space or click when it appears.",
    "fish": "You slowly draw back your spear. Press Enter, Space or click to throw when it appears.",
}
TITLES = {"hunt": "Hunting", "fish": "Fishing"}
GROUND = {"hunt": "─", "fish": "~"}   # the line's character; its color comes from the scene
CONTINUE = "Continue"
MISSED_TEXT = "You...missed?"

_last_kind = "hunt"     # hunt_result() has no kind argument; it reuses the last hunt's
_last_scene = None      # ... and the last hunt's scene (ground color)


def _scene_of(ui):
    return getattr(getattr(ui, "scene_pane", None), "scene", None)


def _kind(kind: str) -> str:
    return "fish" if kind == "fish" else "hunt"


# --------------------------------------------------------------------------
# Timing rule
# --------------------------------------------------------------------------

def classify(appeared_at: float | None, pressed_at: float, window: tuple[float, float]) -> str:
    """"hit" | "early" | "late" for a press at pressed_at.

    appeared_at is when the frame with the letter was flushed, or None if the
    letter hasn't appeared yet. Both window edges count as a hit.
    """
    if appeared_at is None or pressed_at < appeared_at:
        return "early"
    reaction = pressed_at - appeared_at
    if reaction < window[0]:
        return "early"
    if reaction <= window[1]:
        return "hit"
    return "late"


def timed_out(appeared_at: float | None, now: float, window: tuple[float, float]) -> bool:
    """True once the window has passed without a press."""
    return appeared_at is not None and now - appeared_at > window[1]


# --------------------------------------------------------------------------
# Drawing helpers shared by both views
# --------------------------------------------------------------------------

def _lerp(a, b, t: float):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class _Geometry:
    """Positions inside the box. bottom_rows: rows the bottom half needs."""

    MIN_TOP = 4      # blank row, figure row, ground row, divider

    def __init__(self, rect, bottom_rows: int = 0) -> None:
        self.rect = rect
        mid = rect.y + rect.h // 2
        # Move the divider up if the bottom half needs more room (long results).
        avail_needed = bottom_rows + 1                 # + bottom border
        mid = min(mid, rect.bottom - 1 - avail_needed)
        self.mid = max(rect.y + self.MIN_TOP, mid)
        # A blank row between ground and divider, unless that would push "@" onto the border row.
        self.ground_y = self.mid - 2 if self.mid - rect.y >= 5 else self.mid - 1
        self.figure_y = self.ground_y - 1
        self.ground_x0 = rect.x + 2
        self.ground_x1 = rect.right - 3                # inclusive
        self.player_x = rect.x + 4
        self.animal_x = rect.right - 6
        self.flash_y = rect.y + 1 + max(0, (self.figure_y - rect.y - 1) // 2)
        self.bottom = (self.mid + 1, rect.bottom - 2)  # inclusive rows of the bottom half
        self.text_w = max(10, rect.w - 4)


def _draw_scene(term, rect, kind: str, geo: _Geometry, scene: str | None = None) -> None:
    draw_box(term, rect, TITLES[kind])
    x, w = rect.x, rect.w
    term.put(x, geo.mid, "├" + "─" * (w - 2) + "┤", BOX_BORDER)
    ch, color = ground_style(scene, water=(kind == "fish"), char=GROUND[kind])
    term.put(geo.ground_x0, geo.ground_y, ch * (geo.ground_x1 - geo.ground_x0 + 1), color)
    term.put(geo.player_x, geo.figure_y, "@", TEXT, bold=True)


def _draw_lines_centered(term, rect, top: int, lines: list[str], fg=TEXT) -> None:
    for i, line in enumerate(lines):
        draw_text_centered(term, rect, top + i, line, fg)


# --------------------------------------------------------------------------
# The minigame view
# --------------------------------------------------------------------------

class HuntView(View):
    HIT_HOLD = 0.2        # letter shown in BAD before it fades
    HIT_FADE = 0.4        # then fades to black in FADE_STEPS steps (~0.6 s in all)
    FADE_STEPS = 8
    BLINK = 0.15          # late: off/on halves; 3 blinks, then gone
    BLINKS = 3
    EARLY_FLASH = 0.75    # "Too early!" flashes on/off every EARLY_STEP
    EARLY_STEP = 0.15

    def __init__(self, kind: str, animal: str, delay: float, window: tuple[float, float],
                 clock=time.monotonic, scene: str | None = None, sanity_miss: bool = False) -> None:
        self.kind = _kind(kind)
        self.sanity_miss = bool(sanity_miss)
        self.scene = scene
        self.animal = animal
        self.letter = (animal[:1] or "?").upper()
        self.delay = max(0.0, float(delay))
        self.window = (float(window[0]), float(window[1]))
        self.clock = clock
        self.done = False
        self.result = None
        self.phase = "waiting"          # waiting -> showing -> anim_<outcome>
        self.opened_at: float | None = None
        self.appeared_at: float | None = None
        self.pressed_at: float | None = None
        self.reaction: float | None = None
        self.outcome: str | None = None
        self.anim_t0 = 0.0
        self._letter_drawn = False
        self._drawn_at: float | None = None
        self._first_draw_at: float | None = None
        self._await_flush = False
        self._rect = None

    # ---- timing ----------------------------------------------------------

    def frame_flushed(self, t: float) -> None:
        """Called right after a frame went out. Anchors the delay and the reaction time."""
        if self._rect is None:
            return                       # nothing of ours was in that frame
        if self.opened_at is None:
            self.opened_at = t
        if self._await_flush:
            self._await_flush = False
            self.appeared_at = t

    def _anim_duration(self) -> float:
        if self.outcome == "hit":
            return self.HIT_HOLD + self.HIT_FADE
        if self.outcome in ("late", "missed"):
            return 2 * self.BLINK * self.BLINKS
        return self.EARLY_FLASH

    def _finish(self, outcome: str, t: float) -> None:
        if outcome == "hit" and self.sanity_miss:
            outcome = "missed"              # on time, but the shot goes wide (T12)
        self.outcome = outcome
        self.phase = "anim_" + outcome
        self.anim_t0 = t
        if outcome in ("hit", "missed") or (outcome == "early" and self.appeared_at is not None
                                and self.pressed_at is not None):
            self.reaction = self.pressed_at - self.appeared_at

    def _fallback_anchors(self) -> None:
        # If the flush hook never ran (a ui whose run() flushes another object),
        # fall back to the time of the draw call; it is a few ms early at most.
        if self.opened_at is None and self._first_draw_at is not None:
            self.opened_at = self._first_draw_at
        if self._letter_drawn and self.appeared_at is None:
            self.appeared_at = self._drawn_at
            self._await_flush = False

    def tick(self, now: float) -> None:
        if self.phase == "waiting":
            if self.opened_at is None and self._first_draw_at is not None \
                    and now - self._first_draw_at > 0.5:
                self._fallback_anchors()
            if self.opened_at is not None and now - self.opened_at >= self.delay:
                self.phase = "showing"
        elif self.phase == "showing":
            if self._letter_drawn and self.appeared_at is None and now - self._drawn_at > 0.5:
                self._fallback_anchors()
            if timed_out(self.appeared_at, now, self.window):
                self._finish("late", self.appeared_at + self.window[1])
        elif now - self.anim_t0 >= self._anim_duration():
            self.done = True
            self.result = self.outcome

    # ---- input -----------------------------------------------------------

    def _is_press(self, ev) -> bool:
        if isinstance(ev, Key):
            return ev.name in ("enter", "space")
        if isinstance(ev, Mouse):
            return ev.kind == "down" and self._rect is not None and self._rect.contains(ev.x, ev.y)
        return False

    def on_event(self, ev) -> None:
        if self.phase not in ("waiting", "showing") or not self._is_press(ev):
            return
        t = self.clock()
        self.pressed_at = t
        appeared = None
        if self.phase == "showing" and self._letter_drawn:
            self._fallback_anchors()
            appeared = self.appeared_at
        self._finish(classify(appeared, t, self.window), t)

    # ---- drawing ---------------------------------------------------------

    def _letter_color(self, now: float):
        """Color of the animal letter, or None when it isn't shown."""
        if self.phase == "showing":
            return TEXT
        e = now - self.anim_t0
        if self.phase == "anim_hit":
            if e < self.HIT_HOLD:
                return BAD
            k = min(self.FADE_STEPS, int((e - self.HIT_HOLD) / self.HIT_FADE * self.FADE_STEPS))
            return None if k >= self.FADE_STEPS else _lerp(BAD, BLACK, k / self.FADE_STEPS)
        if self.phase in ("anim_late", "anim_missed"):
            half = int(e / self.BLINK)
            return TEXT if half < 2 * self.BLINKS and half % 2 == 1 else None
        return None                      # waiting, or early: no letter

    def draw(self, term, rect, now: float) -> None:
        if self.done:                    # drawn as the open overlay after the round: box only
            geo = _Geometry(rect)
            _draw_scene(term, rect, self.kind, geo, self.scene)
            self._draw_instructions(term, rect, geo)
            return
        self._rect = rect
        if self._first_draw_at is None:
            self._first_draw_at = now
        geo = _Geometry(rect)
        _draw_scene(term, rect, self.kind, geo, self.scene)

        if self.phase == "showing" and not self._letter_drawn:
            self._letter_drawn = True
            self._drawn_at = now
            self._await_flush = True
        color = self._letter_color(now)
        if color is not None:
            term.put(geo.animal_x, geo.figure_y, self.letter, color, bold=True)

        if self.phase == "anim_early":
            step = int((now - self.anim_t0) / self.EARLY_STEP)
            if step % 2 == 0:
                draw_text_centered(term, rect, geo.flash_y, "Too early!", BAD, bold=True)
        elif self.phase == "anim_missed":
            draw_text_centered(term, rect, geo.flash_y, MISSED_TEXT, TEXT)

        self._draw_instructions(term, rect, geo)

    def _draw_instructions(self, term, rect, geo) -> None:
        top, last = geo.bottom
        lines = wrap_text(INSTRUCTIONS[self.kind], geo.text_w)
        rows = last - top + 1
        lines = lines[:max(0, rows)]
        _draw_lines_centered(term, rect, top + max(0, (rows - len(lines)) // 2), lines)


# --------------------------------------------------------------------------
# The result view
# --------------------------------------------------------------------------

class ResultView(View):
    BUTTON_W = 14

    def __init__(self, kind: str, text: str, scene: str | None = None) -> None:
        self.kind = _kind(kind)
        self.scene = scene
        self.text = text
        self.done = False
        self.result = None
        self.group = ButtonGroup([Button(CONTINUE, None)])

    def layout(self, rect):
        """(geometry, text lines, button rect) for this box."""
        text_w = max(10, rect.w - 4)
        lines = wrap_text(self.text, text_w)
        # bottom half: blank, text, blank, 3-row button
        geo = _Geometry(rect, bottom_rows=len(lines) + 5)
        top, last = geo.bottom
        btn_y = last - 2
        max_lines = max(0, btn_y - 1 - (top + 1))
        lines = lines[:max_lines]
        bw = min(self.BUTTON_W, rect.w - 4)
        button = Rect(rect.x + (rect.w - bw) // 2, btn_y, bw, 3)
        return geo, lines, button

    def draw(self, term, rect, now: float) -> None:
        geo, lines, button = self.layout(rect)
        self.group.buttons[0].rect = button
        _draw_scene(term, rect, self.kind, geo, self.scene)
        top = geo.bottom[0]
        free = button.y - 1 - (top + 1)
        _draw_lines_centered(term, rect, top + 1 + max(0, (free - len(lines)) // 2), lines)
        self.group.draw(term)

    def on_event(self, ev) -> None:
        if self.group.buttons[0].rect is None:
            return                       # not drawn yet
        if self.group.on_event(ev) == CONTINUE:
            self.done = True
            self.result = CONTINUE


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------

def discard_pending(term, limit: int = 256) -> None:
    """Throw away keys and clicks that are already waiting to be read.

    A resize read here is re-queued (Terminal.requeue_resize) so the next read
    reports it again.
    """
    read = getattr(term, "read_events", None)
    if read is None:
        return
    resized = False
    for _ in range(limit):
        events = read(0)
        if not events:
            break
        resized = resized or any(type(ev).__name__ == "Resize" for ev in events)
    requeue = getattr(term, "requeue_resize", None)
    if resized and requeue is not None:
        requeue()


@contextmanager
def _flush_hook(term, callback):
    """Call callback() right after every term.flush() while the block runs."""
    had_own = "flush" in vars(term)
    original = term.flush

    def flush(*args, **kwargs):
        out = original(*args, **kwargs)
        callback()
        return out

    term.flush = flush
    try:
        yield
    finally:
        if had_own:
            term.flush = original
        else:
            del term.flush


def play(ui, kind: str, animal: str, delay: float, window: tuple[float, float],
         clock=time.monotonic, sanity_miss: bool = False) -> HuntView:
    """Run one round and return the finished view (result, reaction time)."""
    from game.mechanics import hunt_intro

    from ui import menus

    global _last_kind, _last_scene
    kind = _kind(kind)
    _last_kind = kind
    _last_scene = _scene_of(ui)
    log = getattr(ui, "log", None)
    if log is not None:
        for line in hunt_intro(kind, animal)[:2]:   # the third line talks about Enter prompts
            log(line)
    view = HuntView(kind, animal, delay, window, clock, scene=_last_scene, sanity_miss=sanity_miss)
    discard_pending(ui.term)
    with _flush_hook(ui.term, lambda: view.frame_flushed(view.clock())):
        ui.run(view)
    menus.set_open(ui, view)         # the box stays up until hunt_result replaces it
    return view


def hunt(ui, kind: str, animal: str, delay: float, window: tuple[float, float],
         sanity_miss: bool = False) -> str:
    return play(ui, kind, animal, delay, window, sanity_miss=sanity_miss).result


def hunt_result(ui, text: str) -> None:
    from ui import menus

    discard_pending(ui.term)
    view = ResultView(_last_kind, text, _last_scene)
    ui.run(view)
    menus.set_open(ui, view)         # close_menu (or the next menu) takes it away
