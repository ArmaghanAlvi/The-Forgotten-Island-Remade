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
                   frame, in every wait (e.g. a menu box that stays open between calls).
  ui.clock()       the clock all of this uses; it doesn't advance while the game is
                   paused because the window is too small.
"""

from __future__ import annotations

import time

from game.state import AUTO_SPEED
from game.ui_api import GameUI
from ui import loop
from ui.layout import Layout, Rect
from ui.loop import Key, Mouse, Resize, View
from ui.scene_pane import ScenePane
from ui.story_pane import StoryPane
from ui.term import DIM, Terminal
from ui.widgets import draw_too_small

DEATH_FADE = 0.8
DEATH_HOLD = 0.6
FADE_STEPS = 8


# --------------------------------------------------------------------------
# Small views used for the story pane's own waits
# --------------------------------------------------------------------------

class _TimerView(View):
    """Done after `seconds`. Keys and clicks are ignored (the inventory still works)."""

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

    def __init__(self, story_pane: StoryPane) -> None:
        self.story_pane = story_pane

    def on_event(self, ev) -> None:
        if isinstance(ev, Key) and ev.name in ("enter", "space"):
            self.done = True
        elif isinstance(ev, Mouse) and ev.kind == "down" and self.story_pane.hit(ev.x, ev.y):
            self.done = True


class _ContinueView(View):
    """The small Continue button under the last story line."""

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
        self.story_pane.set_rect(lay.story)
        if self.scene_pane is not None:
            self.scene_pane.set_rects(lay.art, lay.status, lay.overlay)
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
            return
        for y in range(lay.divider.y, lay.divider.bottom):
            term.put(lay.divider.x, y, "│", DIM)
        self.scene_pane.draw(term, now, panel=False)
        for layer in self.extra_layers:
            layer(term, now)

    def _layer_top(self, term, now: float) -> None:
        if not self._ending and not self.layout.too_small:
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
        while self.layout.too_small:
            t.clear_dims()
            draw_too_small(t, self.layout)
            t.flush()
            t.read_events(0.25)          # keys and clicks are thrown away; resizes apply
            self._sync_size()
        self.relayout()                  # also puts back the death() darkness
        self._paused_total += self._base_clock() - t0

    def _inventory_allowed(self, view) -> bool:
        return self._inventory_enabled and not self._ending and getattr(view, "allow_inventory", True)

    # ---- helpers for the overlay modules -----------------------------------

    def run(self, view: View, discard_input: bool = False):
        return loop.run_view(self.term, _Frame(self, view), self.overlay_rect, self.layers(),
                             discard_input=discard_input, clock=self.clock)

    def wait(self, seconds: float, layers=None, discard_input: bool = True) -> None:
        loop.wait(self.term, seconds, self.layers(layers), discard_input=discard_input,
                  clock=self.clock)

    def fade(self, rect, start: float, end: float, duration: float = 0.6,
             steps: int = FADE_STEPS, layers=None) -> None:
        loop.fade(self.term, rect, start, end, self.layers(layers), duration=duration,
                  steps=steps, clock=self.clock)

    def _ensure_visible(self) -> None:
        """If death() left the right half black, fade it back in."""
        if not self._dark:
            return
        right = self.layout.right
        self._dark = False
        if right is not None:
            self.fade(right, 0.0, 1.0, duration=DEATH_FADE)
            self.term.set_dim(right, 1.0)
        self._render()

    # ---- story pane -----------------------------------------------------------

    def story(self, text: str, delay: float) -> None:
        self.story_pane.add(text)
        if self.state is not None and self.state.text_mode == "manual":
            self.story_pane.waiting = True
            try:
                self.run(_ManualView(self.story_pane))
            finally:
                self.story_pane.waiting = False
            self._render()
        else:
            self.run(_TimerView(delay * AUTO_SPEED))

    def timed_line(self, text: str, seconds: float) -> None:
        self.story_pane.add(text)
        self.wait(seconds)

    def log(self, text: str) -> None:
        self.story_pane.add(text)
        self._render()

    def banner(self, block: str) -> None:
        self.story_pane.add_block(block)
        self._render()

    def clear_story(self) -> None:
        self.story_pane.clear()
        self._render()

    def dots(self, count: int = 3, seconds: float = 1.0) -> None:
        for _ in range(count):
            self.story_pane.add(".")
            self.wait(seconds * AUTO_SPEED, discard_input=True)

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
        self.scene_pane.freeze()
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
        self.scene_pane.close_inventory()
        right = self.layout.right
        if right is None:                     # ending mode: nothing to fade
            return
        if not self._dark:
            self.fade(right, 1.0, 0.0, duration=DEATH_FADE)
            self._dark = True
        self.wait(DEATH_HOLD)
        # stays black: the next set_scene() (or any overlay) fades it back in

    def ending_mode(self, on: bool) -> None:
        on = bool(on)
        if on:
            self.scene_pane.close_inventory()
            self._dark = False
        self._ending = on
        self.relayout()
        self._render()
