"""TerminalUI: the split-screen GameUI (UX overhaul, T4).

Left: the story pane (ui/story_pane.py). Right: the scene art and the status box
(ui/scene_pane.py). Overlay screens are delegated to ui/menus.py (T5),
ui/hunt_view.py (T6) and ui/combat_view.py (T7), imported lazily inside the
methods that use them.

What those modules get, as `ui`:
  ui.term          the Terminal
  ui.layout        the current Layout (rebuilt on every resize; in ending mode
                   ui.layout.overlay is None: use the rect passed to View.draw)
  ui.state         the GameState
  ui.story_pane    StoryPane: .add(text), .add_block(block), .clear()
  ui.scene_pane    ScenePane: .freeze(), .unfreeze(), .set_scene(key)
  ui.run(view, discard_input=False) -> view.result
                   runs a View in the overlay rect over the story and scene panes.
                   It also handles resizes, the too-small pause, the mouse wheel
                   on the story pane and the Inventory button (unless the view has
                   allow_inventory = False).
  ui.wait(seconds, layers=None, discard_input=True)
                   keeps drawing the panes (plus `layers`) for `seconds`.
  ui.fade(rect, start, end, duration=0.6, steps=8, layers=None)
                   a stepped set_dim fade over the panes; leaves the final factor.
  ui.layers(extra=None) -> the background layer list, for loop.run_view/wait/fade.
  ui.overlay_rect() -> where run() puts the view (None while the window is too small).
  ui.extra_layers  a list of layer(term, now) callables drawn over the art on every
                   frame, in every wait.
  ui.clock()       the clock all of this uses; it doesn't advance while the game is
                   paused because the window is too small.

The open overlay (T8): whatever ui.menus says is open (the last menu or notice, the
hunt box after hunt_result, the combat box during a fight) is drawn as a background
layer on every frame, so it stays solid between calls (e.g. a ui.log() between two
menus) until close_menu fades it, a new overlay view replaces it, or death() /
ending_mode(True) drop it. It is not drawn while an overlay view runs (that view
draws the box itself); views with keeps_overlay = True (the story pane's own waits)
leave it drawn.

Dims (T8): while a view that fades with set_dim runs (uses_dim = True) or ui.fade()
runs, a resize never clears the dims; the fade itself moves its dim to the new rect.

FI_TEST_FAST=1 (tests only): the clock jumps ahead on every read, so every wait and
animation finishes at once, and hunt() returns FI_TEST_HUNT (default "hit") at once.

Step 4 (T10):
  - story, timed_line and log put one empty row after their line; dots() keeps its
    "." lines together and puts the empty row after the group; banners get none.
  - auto mode waits game.state.auto_wait(text, delay) (T9) after a story line, or
    delay * AUTO_SPEED until that exists.
  - ending mode centers the story pane (StoryPane.set_centered).
  - ending_mode() fades the whole screen to black and back in (MODE_FADE each way);
    start() begins black and fades in.
  - day_reset(end_time, start_time, date_text): the hour-24 restart. A crack spreads
    over the right half, which fades to black; a large clock steps back hour by hour
    (hour_steps); then the date if there is one; then black, as after death().
  - during a fight the status box shows the Combat stats panel (ui.scene_pane), with
    numbers from ui.combat_view.panel_stats().
"""

from __future__ import annotations

import os
import time

from game.state import AUTO_SPEED
from game.ui_api import GameUI
from ui import loop
from ui.layout import Layout, Rect
from ui.loop import Key, Mouse, Resize, View
from ui.scene_pane import ScenePane
from ui.story_pane import StoryPane
from ui.term import DIM, TEXT, Terminal
from ui.widgets import crack_cells, draw_big_text, draw_too_small

DEATH_FADE = 0.8
DEATH_HOLD = 0.6
FADE_STEPS = 8
MODE_FADE = 0.4          # ending_mode() and start(): each half of the fade (T10)

# day_reset (T10)
CRACK_GROW = 1.5         # the crack spreads over this long...
CRACK_HOLD = 0.5         # ...then stays
RESET_FADE = 0.6         # every fade to black in day_reset
CLOCK_HOLD = 1.0         # on the first and the last time shown
STEP_FIRST = 0.7         # the first hour step; each next one is STEP_FACTOR times as long
STEP_FACTOR = 0.8
STEP_FLOOR = 0.08
DATE_HOLD = 1.5
CRACK_COLOR = (250, 250, 250)
CLOCK_COLOR = TEXT


def auto_wait(text: str, delay: float) -> float:
    """How long auto mode waits after a story line: game.state.auto_wait (T9), or
    delay * AUTO_SPEED while that doesn't exist yet."""
    try:
        from game.state import auto_wait as game_auto_wait
    except ImportError:
        return delay * AUTO_SPEED
    return game_auto_wait(text, delay)


# --------------------------------------------------------------------------
# day_reset helpers (T10)
# --------------------------------------------------------------------------

def parse_time(text: str) -> int | None:
    """"12:00 AM" -> minutes after midnight (0); "6:00 AM" -> 360. None if unreadable."""
    try:
        clock, half = str(text).strip().upper().split()
        h, m = clock.split(":")
        h, m = int(h), int(m)
    except ValueError:
        return None
    if half not in ("AM", "PM") or not (1 <= h <= 12 and 0 <= m < 60):
        return None
    return (h % 12 + (12 if half == "PM" else 0)) * 60 + m


def format_time(minutes: int) -> str:
    """Minutes after midnight -> "11:00 PM" (the game's watch format)."""
    minutes %= 24 * 60
    h, m = divmod(minutes, 60)
    return f"{h % 12 or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"


def hour_steps(end_time: str, start_time: str, first: float = STEP_FIRST,
               factor: float = STEP_FACTOR, floor: float = STEP_FLOOR):
    """The clock running back from end_time to start_time, one hour at a time.

    Returns (times, durations): times is every time shown, end_time first and
    start_time last ("12:00 AM", "11:00 PM", ..., "6:00 AM": 19 entries);
    durations[i] is how long step i (to times[i + 1]) stays on screen: `first`, then
    each one `factor` times the one before, never under `floor`."""
    end, start = parse_time(end_time), parse_time(start_time)
    if end is None or start is None:
        times = [str(end_time)] if end_time == start_time else [str(end_time), str(start_time)]
    else:
        back = (end - start) % (24 * 60)
        times = [format_time(end - 60 * k) for k in range(back // 60 + 1)]
        if back % 60:
            times.append(format_time(start))
    durations = []
    d = first
    for _ in range(len(times) - 1):
        durations.append(max(floor, d))
        d *= factor
    return times, durations


def fast_mode() -> bool:
    """FI_TEST_FAST is set (tests only)."""
    return os.environ.get("FI_TEST_FAST", "") not in ("", "0")


class _FastClock:
    """FI_TEST_FAST: time moves on by STEP at every read, so waits end at once."""

    STEP = 0.25

    def __init__(self, base=time.monotonic) -> None:
        self.t = base()

    def __call__(self) -> float:
        self.t += self.STEP
        return self.t


# --------------------------------------------------------------------------
# Small views used for the story pane's own waits
# --------------------------------------------------------------------------

class _TimerView(View):
    """Done after `seconds`. Keys and clicks are ignored (the inventory still works)."""

    keeps_overlay = True

    def __init__(self, seconds: float) -> None:
        self.seconds = max(0.0, seconds)
        self.end = None

    def tick(self, now: float) -> None:
        if self.end is None:
            self.end = now + self.seconds
        if now >= self.end:
            self.done = True


class _ManualView(View):
    """Manual mode: done on Enter, Space or a click on the story pane."""

    keeps_overlay = True

    def __init__(self, story_pane: StoryPane) -> None:
        self.story_pane = story_pane

    def on_event(self, ev) -> None:
        if isinstance(ev, Key) and ev.name in ("enter", "space"):
            self.done = True
        elif isinstance(ev, Mouse) and ev.kind == "down" and self.story_pane.hit(ev.x, ev.y):
            self.done = True


class _ContinueView(View):
    """The small Continue button under the last story line."""

    keeps_overlay = True

    def __init__(self, story_pane: StoryPane, label: str) -> None:
        self.group = story_pane.show_continue(label)

    def on_event(self, ev) -> None:
        if self.group.on_event(ev) is not None:
            self.done = True


class _Frame(View):
    """Wraps every view ui.run() shows: resizes, the too-small pause, the story
    wheel and the Inventory button are handled here before the view sees events."""

    def __init__(self, ui: "TerminalUI", inner: View) -> None:
        self.ui = ui
        self.inner = inner

    @property
    def done(self):
        return self.inner.done

    @property
    def result(self):
        return self.inner.result

    def tick(self, now: float) -> None:
        self.inner.tick(now)

    def draw(self, term, rect, now: float) -> None:
        self.inner.draw(term, rect, now)
        self.ui._layer_top(term, now)

    def on_event(self, ev) -> None:
        ui = self.ui
        if isinstance(ev, Resize):
            ui._sync_size()
            self.inner.on_event(ev)
            return
        if ui.layout.too_small:
            return
        if ui.story_pane.on_event(ev):
            return
        if not ui._ending and ui.scene_pane.on_event(ev, ui._inventory_allowed(self.inner)):
            return
        self.inner.on_event(ev)


class _CrackLayer:
    """day_reset: a crack that spreads over the right half in CRACK_GROW seconds,
    drawn over the art, the status box and any open box. Rebuilt if the window is
    resized (same seed, same timing)."""

    def __init__(self, ui: "TerminalUI", seed: int = 0) -> None:
        self.ui = ui
        self.seed = seed
        self.t0 = None
        self.rect = None
        self.cells = []

    def __call__(self, term, now: float) -> None:
        r = self.ui._right()
        if r is None or self.ui.layout.too_small:
            return
        if self.t0 is None:
            self.t0 = now
        if r != self.rect:
            self.rect = r
            self.cells = crack_cells(r.w, r.h, self.seed)
        grown = (now - self.t0) / CRACK_GROW if CRACK_GROW > 0 else 1.0
        for x, y, ch, t in self.cells:
            if t > grown:
                break
            term.put(r.x + x, r.y + y, ch, CRACK_COLOR, (0, 0, 0), bold=True)


# --------------------------------------------------------------------------
# TerminalUI
# --------------------------------------------------------------------------

class TerminalUI(GameUI):
    def __init__(self, term: Terminal | None = None, clock=time.monotonic) -> None:
        """term: an existing Terminal to draw on (tests pass one built on a pipe and
        a BytesIO; it is used as it is and never entered or restored). By default
        start() opens a real Terminal and stop() restores it."""
        self.term = term
        self._owns_term = term is None
        self._entered = False
        self._fast = fast_mode()
        if self._fast and clock is time.monotonic:
            clock = _FastClock(clock)
        self._base_clock = clock
        self._paused_total = 0.0
        self.state = None
        self.layout: Layout | None = None
        self.story_pane = StoryPane()
        self.scene_pane: ScenePane | None = None
        self.extra_layers: list = []
        self._ending = False
        self._dark = False              # right half left black by death()
        self._inventory_enabled = True
        self._overlay_view_depth = 0    # > 0 while a view that draws its own box runs
        self._fade_active = 0           # > 0 while a set_dim fade runs
        self._right_layer = None        # day_reset: (term, rect, now) drawn instead of the right half
        self._resets = 0                # day_reset count (seeds the crack)

    # ---- lifecycle ------------------------------------------------------------

    def start(self, state) -> None:
        self.state = state
        if self.term is None:
            self.term = Terminal()
        if self._owns_term and not self._entered:
            self.term.__enter__()
            self._entered = True
        self.scene_pane = ScenePane(snapshot=state.snapshot)
        scene = getattr(state, "scene", None)
        if scene in self.scene_pane.scenes:
            self.scene_pane.set_scene(scene)
        self.relayout()
        # begin black, then fade in (the title screen before this can't fade out)
        self.fade(self._screen, 0.0, 1.0, duration=MODE_FADE)
        self._render()

    def stop(self) -> None:
        if self._entered:
            self.term.restore()
            self._entered = False

    # ---- clock, layout, layers ----------------------------------------------

    def clock(self) -> float:
        return self._base_clock() - self._paused_total

    def relayout(self) -> None:
        t = self.term
        self.layout = Layout(t.cols, t.rows, ending_mode=self._ending)
        lay = self.layout
        self.story_pane.set_centered(self._ending)
        self.story_pane.set_rect(lay.story)
        if self.scene_pane is not None:
            self.scene_pane.set_rects(lay.art, lay.status, lay.overlay)
        if not self._fade_active:       # a running fade moves its own dim to the new rect
            t.clear_dims()
        if self._dark and lay.right is not None:
            t.set_dim(lay.right, 0.0)
        t.full_redraw()

    def _sync_size(self) -> None:
        t = self.term
        t.poll_resize()
        if self.layout is None or (t.cols, t.rows) != (self.layout.cols, self.layout.rows):
            self.relayout()

    def overlay_rect(self) -> Rect | None:
        lay = self.layout
        if lay is None or lay.too_small:
            return None
        if lay.overlay is not None:
            return lay.overlay
        # ending mode: the same size the overlay normally has, centered on the screen
        size = Layout(lay.cols, lay.rows).overlay
        return Rect((lay.cols - size.w) // 2, (lay.rows - size.h) // 2, size.w, size.h)

    def _layer_main(self, term, now: float) -> None:
        self._sync_size()
        if self.layout.too_small:
            self._pause_until_big()
            term.clear()
        lay = self.layout
        self.story_pane.draw(term, now)
        if self._ending:
            self._layer_open_overlay(term, now)
            return
        for y in range(lay.divider.y, lay.divider.bottom):
            term.put(lay.divider.x, y, "│", DIM)
        if self._right_layer is not None:
            # day_reset: the right half is black with the clock or the date on it
            self.scene_pane.update(now)
            term.fill(lay.right)
            self._right_layer(term, lay.right, now)
            return
        self.scene_pane.draw(term, now, panel=False)
        self._layer_open_overlay(term, now)
        for layer in self.extra_layers:
            layer(term, now)

    def _layer_open_overlay(self, term, now: float) -> None:
        """The open box (menu, hunt box, combat box) between calls."""
        if self._overlay_view_depth:
            return
        from ui import menus
        menus.draw_open_menu(self, term, now)

    def _layer_top(self, term, now: float) -> None:
        if not self._ending and not self.layout.too_small and self._right_layer is None:
            self.scene_pane.draw_panel(term, now)

    def layers(self, extra=None) -> list:
        return [self._layer_main] + list(extra or []) + [self._layer_top]

    def _render(self) -> None:
        """Draw one frame now (for calls that change the screen without waiting)."""
        t = self.term
        now = self.clock()
        t.clear()
        for layer in self.layers():
            layer(t, now)
        t.flush()

    def _pause_until_big(self) -> None:
        """Window too small: show only the message until it is big enough again.
        The time spent here doesn't count on ui.clock()."""
        t = self.term
        t0 = self._base_clock()
        saved = t.dims_snapshot()        # a running fade's dims come back afterwards
        while self.layout.too_small:
            t.clear_dims()               # the message itself is never dimmed
            draw_too_small(t, self.layout)
            t.flush()
            t.read_events(0.25)          # keys and clicks are thrown away; resizes apply
            self._sync_size()
        if self._fade_active:
            t.restore_dims(saved)
        self.relayout()                  # also puts back the death() darkness
        self._paused_total += self._base_clock() - t0

    def _inventory_allowed(self, view) -> bool:
        return self._inventory_enabled and not self._ending and getattr(view, "allow_inventory", True)

    # ---- helpers for the overlay modules -----------------------------------

    def run(self, view: View, discard_input: bool = False):
        covers = not getattr(view, "keeps_overlay", False)
        dims = bool(getattr(view, "uses_dim", False))
        self._overlay_view_depth += covers
        self._fade_active += dims
        try:
            return loop.run_view(self.term, _Frame(self, view), self.overlay_rect, self.layers(),
                                 discard_input=discard_input, clock=self.clock)
        finally:
            self._overlay_view_depth -= covers
            self._fade_active -= dims

    def wait(self, seconds: float, layers=None, discard_input: bool = True) -> None:
        loop.wait(self.term, seconds, self.layers(layers), discard_input=discard_input,
                  clock=self.clock)

    def fade(self, rect, start: float, end: float, duration: float = 0.6,
             steps: int = FADE_STEPS, layers=None) -> None:
        """A stepped set_dim fade over the panes; leaves the final factor. rect may be
        a zero-argument callable, so the fade follows a resize."""
        rect_fn = rect if callable(rect) else (lambda: rect)
        steps = max(1, steps)
        t0 = self.clock()
        last = []

        def layer(term, now):
            r = rect_fn()
            if last and last[0] != r and last[0] is not None:
                term.set_dim(last[0], 1.0)
            last[:] = [r]
            k = steps if duration <= 0 else min(steps, int((now - t0) / duration * steps))
            if r is not None:
                term.set_dim(r, start + (end - start) * k / steps)

        self._fade_active += 1
        try:
            r = rect_fn()
            if r is not None:
                self.term.set_dim(r, start)
            self.wait(duration, list(layers or []) + [layer])
            r = rect_fn()
            if r is not None:
                self.term.set_dim(r, end)
            self.term.flush()
        finally:
            self._fade_active -= 1

    def _right(self):
        return self.layout.right if self.layout is not None else None

    def _screen(self):
        t = self.term
        return Rect(0, 0, t.cols, t.rows)

    def _ensure_visible(self) -> None:
        """If death() left the right half black, fade it back in."""
        if not self._dark:
            return
        self._dark = False
        if self._right() is not None:
            self.fade(self._right, 0.0, 1.0, duration=DEATH_FADE)
            if self._right() is not None:
                self.term.set_dim(self._right(), 1.0)
        self._render()

    # ---- story pane -----------------------------------------------------------

    def story(self, text: str, delay: float) -> None:
        self.story_pane.add(text, gap=True)
        if self.state is not None and self.state.text_mode == "manual":
            self.story_pane.waiting = True
            try:
                self.run(_ManualView(self.story_pane))
            finally:
                self.story_pane.waiting = False
            self._render()
        else:
            self.run(_TimerView(auto_wait(text, delay)))

    def timed_line(self, text: str, seconds: float) -> None:
        self.story_pane.add(text, gap=True)
        self.wait(seconds)

    def log(self, text: str) -> None:
        self.story_pane.add(text, gap=True)
        self._render()

    def banner(self, block: str) -> None:
        self.story_pane.add_block(block)
        self._render()

    def clear_story(self) -> None:
        self.story_pane.clear()
        self._render()

    def dots(self, count: int = 3, seconds: float = 1.0) -> None:
        """The original speed (1 s each by default) in both modes; every key and
        click meanwhile is thrown away. The "." lines stay together; the empty row
        comes after the last one."""
        for i in range(count):
            self.story_pane.add(".")
            if i == count - 1:
                self.story_pane.add_gap()
            self.wait(seconds, discard_input=True)       # never scaled by AUTO_SPEED

    def wait_continue(self, label: str = "Continue") -> None:
        self._ensure_visible()
        try:
            self.run(_ContinueView(self.story_pane, label))
        finally:
            self.story_pane.hide_continue()
        self._render()

    # ---- right half -----------------------------------------------------------

    def set_scene(self, scene: str) -> None:
        self.scene_pane.set_scene(scene)
        if self._dark:
            self._ensure_visible()
        else:
            self._render()

    def choose(self, prompt: str, options: list[str], disabled: dict[str, str] | None = None) -> str:
        from ui import menus
        self._ensure_visible()
        return menus.choose(self, prompt, options, disabled)

    def menu(self, title: str, options: list[str], disabled: dict[str, str] | None = None,
             message: str | None = None) -> str:
        from ui import menus
        self._ensure_visible()
        return menus.menu(self, title, options, disabled, message)

    def notice(self, text: str, button: str = "OK") -> None:
        from ui import menus
        self._ensure_visible()
        menus.notice(self, text, button)

    def close_menu(self, fade: bool = True) -> None:
        from ui import menus
        menus.close_menu(self, fade)

    def rest(self, healed: float) -> None:
        from ui import menus
        self._ensure_visible()
        self.scene_pane.close_inventory()
        menus.rest(self, healed)

    def hunt(self, kind: str, animal: str, delay: float, window: tuple[float, float]) -> str:
        from ui import hunt_view
        self._ensure_visible()
        self.scene_pane.close_inventory()
        if self._fast:                       # FI_TEST_FAST: no real-time round
            hunt_view._last_kind = hunt_view._kind(kind)
            hunt_view._last_scene = self.scene_pane.scene
            return os.environ.get("FI_TEST_HUNT", "hit")
        self._inventory_enabled = False      # the timing must not be interrupted
        try:
            return hunt_view.hunt(self, kind, animal, delay, window)
        finally:
            self._inventory_enabled = True

    def hunt_result(self, text: str) -> None:
        from ui import hunt_view
        self._inventory_enabled = False
        try:
            hunt_view.hunt_result(self, text)
        finally:
            self._inventory_enabled = True

    def combat_begin(self, enemy: str, enemy_hp: float, enemy_max: float,
                     player_hp: float, player_max: float) -> None:
        from ui import combat_view
        self._ensure_visible()
        state = self.state
        self.scene_pane.freeze(stats=lambda: combat_view.panel_stats(state))
        self._render()
        combat_view.begin(self, enemy, enemy_hp, enemy_max, player_hp, player_max)

    def combat_choose(self, can_run: bool) -> str:
        from ui import combat_view
        return combat_view.choose(self, can_run)

    def combat_event(self, who: str, kind: str, amount: float = 0, hp: float | None = None) -> None:
        from ui import combat_view
        combat_view.event(self, who, kind, amount, hp)

    def combat_end(self, result: str, message: str = "") -> None:
        from ui import combat_view
        try:
            combat_view.end(self, result, message)
        finally:
            self.scene_pane.unfreeze()
            self._render()

    def death(self) -> None:
        from ui import menus
        self.scene_pane.close_inventory()
        if self._right() is None:             # ending mode: nothing to fade
            menus.discard_open(self)
            return
        if not self._dark:
            # whatever box is open (e.g. the combat box after a loss) fades with the art
            self.fade(self._right, 1.0, 0.0, duration=DEATH_FADE)
            self._dark = True
        menus.discard_open(self)
        self.wait(DEATH_HOLD)
        # stays black: the next set_scene() (or any overlay) fades it back in

    def ending_mode(self, on: bool) -> None:
        """on: the right half goes away and the story pane takes the full width,
        centered. Switching fades the whole screen to black, changes the layout, then
        fades back in (MODE_FADE each way)."""
        from ui import menus
        on = bool(on)
        switching = on != self._ending
        if switching:
            self.fade(self._screen, 1.0, 0.0, duration=MODE_FADE)
        if on:
            self.scene_pane.close_inventory()
            menus.discard_open(self)
            self._dark = False
        self._ending = on
        self.relayout()
        if switching:
            self.term.set_dim(self._screen(), 0.0)      # still black after the relayout
            self.fade(self._screen, 0.0, 1.0, duration=MODE_FADE)
        self._render()

    def day_reset(self, end_time: str, start_time: str, date_text: str | None) -> None:
        """The hour-24 restart: a crack, the clock running back, the date (if given),
        then the right half stays black like after death(); the next set_scene()
        fades it back in. Input is thrown away; the story pane stays visible."""
        from ui import menus
        self.scene_pane.close_inventory()
        if self._right() is None:             # ending mode: nothing to show it on
            menus.discard_open(self)
            return
        self._resets += 1
        shown = [str(end_time)]

        def show(term, rect, now):
            draw_big_text(term, rect, shown[0], CLOCK_COLOR)

        try:
            # 1. the crack spreads over everything on the right, then it all goes black
            if not self._dark:
                crack = _CrackLayer(self, seed=self._resets)
                self.wait(CRACK_GROW + CRACK_HOLD, [crack])
                self.fade(self._right, 1.0, 0.0, duration=RESET_FADE, layers=[crack])
            menus.discard_open(self)
            self._dark = False
            # 2. the clock runs back, slowly at first
            times, durations = hour_steps(end_time, start_time)
            self._right_layer = show
            self.term.set_dim(self._right(), 1.0)
            self.wait(CLOCK_HOLD)
            for t, d in zip(times[1:], durations):
                shown[0] = t
                self.wait(d)
            self.wait(CLOCK_HOLD)
            # 3. the date
            if date_text is not None:
                self.fade(self._right, 1.0, 0.0, duration=RESET_FADE)
                shown[0] = str(date_text)
                self.term.set_dim(self._right(), 1.0)
                self.wait(DATE_HOLD)
            # 4. black; the game sets the beach scene next, which fades in
            self.fade(self._right, 1.0, 0.0, duration=RESET_FADE)
        finally:
            self._right_layer = None
            self._dark = True
            if self._right() is not None:
                self.term.set_dim(self._right(), 0.0)
        self._render()
