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
    over the right half; the glass shatters (ui.shatter.SlipLayer: fine cracks run along
    new shard edges, then the shards slip 1-3 cells apart and stop, ~1.2 s, then
    SHATTER_HOLD); dark grey and black blotches spread over the frozen picture
    until it is black (T10c, ~4 s at 15 fps, capped cells per frame); a large clock
    steps back hour by hour (hour_steps); then the date if there is one; then black,
    as after death().
  - during a fight the status box shows the Combat stats panel (ui.scene_pane), with
    numbers from ui.combat_view.panel_stats().

Step 5 (T12):
  - the live clock: while an overlay view runs (a view that draws its own box: menus,
    story choices, notices, the hunt and its result, combat), state.advance_minutes(1)
    is called once per LIVE_MINUTE real seconds (0.5; ui.clock(), so the too-small
    pause doesn't count; whole steps, the remainder carries over to the next such view). Never during
    story lines, dots, wait_continue, fades (views with uses_dim), rest, death or
    day_reset, and never with FI_TEST_FAST. When it returns a reason the view ends,
    the screen is cleaned up (no open box, no dims, the fight forgotten, the status box
    unfrozen) and TimeUp(reason) (game.state.TimeUp; time_up_class()) is raised out of
    the UI call.
  - hunt(..., sanity_miss=False) may return "missed"; combat_begin(..., enemy_info=None)
    and combat_event(..., info=None) pass the enemy's numbers and the new "miss" and
    "temperament" events to ui.combat_view; the status box's combat panel is split
    (player | enemy).
  - sanity blotches (SanityBlotches): while the right half shows, Unstable and
    Fractured sanity bring short bursts of dark grey and black blotches over the whole
    right half (art, status box, any box), read from state.sanity_level() every frame.
    Never during fades, death, day_reset, ending mode or the too-small pause.
"""

from __future__ import annotations

import math
import os
import random
import time
from dataclasses import dataclass

from game.state import AUTO_SPEED
from game.ui_api import GameUI
from ui import loop, shatter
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
LIVE_MINUTE = 0.5        # real seconds per in-game minute while the live clock runs (T12)
MINDFUL_MINUTE = 1.0     # Extended: the same with the Mindful perk


def live_minute(state) -> float:
    """Real seconds per game minute for this state: MINDFUL_MINUTE with the Mindful
    perk (Extended), else LIVE_MINUTE."""
    has_perk = getattr(state, "has_perk", None)
    return MINDFUL_MINUTE if has_perk is not None and has_perk("Mindful") else LIVE_MINUTE


# day_reset (T10)
CRACK_GROW = 1.5         # the crack spreads over this long...
CRACK_HOLD = 0.5         # ...then stays
SHATTER_HOLD = 0.25      # after the shatter, before the blotches start
SCENE_FADE = 0.4         # Extended: set_scene() fades the art out, then in, this long each way
RESET_FADE = 0.6         # every fade to black in day_reset
CLOCK_HOLD = 1.0         # on the first and the last time shown
STEP_FIRST = 0.7         # the first hour step; each next one is STEP_FACTOR times as long
STEP_FACTOR = 0.8
STEP_FLOOR = 0.08
DATE_HOLD = 1.5
CRACK_COLOR = (250, 250, 250)
CLOCK_COLOR = TEXT

# day_reset blotch phase (T10c), between the crack and the clock
BLOTCH_SECONDS = 4.0     # the whole phase (it ends once every cell is black after this)
BLOTCH_SEEDS = 28        # how many blotches; they start few and far between, then faster
BLOTCH_SEEDS_UNTIL = 3.0 # the last blotch starts here
BLOTCH_SEED_CURVE = 0.4  # start of blotch k: SEEDS_UNTIL * (k / SEEDS) ** CURVE (< 1: more later)
BLOTCH_GROW = 4.5        # a blotch growing this long would cover the whole right half
BLOTCH_POWER = 2.0       # growth speeds up (radius ~ age ** POWER)
BLOTCH_BLACK_BY = 3.4    # every cell has started to darken by now
BLOTCH_JITTER = 0.08     # ragged edges: each cell darkens up to this much later
BLOTCH_STEPS = ((0.0, (58, 58, 58)), (0.15, (32, 32, 32)), (0.35, (0, 0, 0)))  # age -> color
BLOTCH_MAX = 5.5         # never longer than this
BLOTCH_FPS = 15
BLOTCH_CAP = 2400        # cells changed per frame, in reading order (runs of one grey: ~1 byte each)
_BLACK = (0, 0, 0)


# sanity blotches (T12)
@dataclass(frozen=True)
class BlotchLevel:
    every: float             # seconds between bursts...
    jitter: float            # ...plus or minus up to this
    count: tuple             # (fewest, most) blotches in a burst
    window: float            # seconds a burst lasts
    cap: float               # never more than this share of the right half is covered


SANITY_BLOTCHES = {
    # T12c: about every 75 s and 40 s, randomized by +-10%
    "Unstable": BlotchLevel(every=75.0, jitter=7.5, count=(1, 3), window=4.0, cap=0.20),
    "Fractured": BlotchLevel(every=40.0, jitter=4.0, count=(3, 5), window=7.0, cap=0.60),
}
SANITY_FILL = (0.5, 0.9)       # a burst's planned peak: this share of its level's cap
SANITY_STEPS = ((0.0, (58, 58, 58)), (0.7, (32, 32, 32)), (1.5, (0, 0, 0)))  # rows inside the edge -> color
SANITY_EDGE_NOISE = 0.35       # ragged edges: each cell's edge moves by up to this many rows
SANITY_LATE_START = (0.08, 0.3)   # staggered: the other blotches start this share into the window
SANITY_EARLY_END = (0.7, 0.92)    # ...and all but one end this share into it
SANITY_CELL_BUDGET = 260       # cells changed per frame (keeps a frame small)
SANITY_RESUME = 1.5            # after a fade / death / day_reset, no burst for this long
SANITY_SEED = 0x5A17           # the blotches' own Random (never the game's)


def time_up_class():
    """game.state.TimeUp (T11), or a stand-in with the same shape until it exists."""
    try:
        from game.state import TimeUp
    except ImportError:
        return _TimeUp
    return TimeUp


class _TimeUp(Exception):
    """Stand-in for game.state.TimeUp before T11 is merged."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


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

    def __init__(self, ui: "TerminalUI", inner: View, live: bool = False) -> None:
        self.ui = ui
        self.inner = inner
        self.live = live                # the live clock runs while this view does (T12)
        self.clock_last = None
        self.time_up = None             # the reason advance_minutes gave, if it did

    @property
    def done(self):
        return self.inner.done or self.time_up is not None

    @property
    def result(self):
        return self.inner.result

    def tick(self, now: float) -> None:
        if self.live and self.time_up is None:
            self.time_up = self.ui._advance_clock(self, now)
            if self.time_up is not None:
                return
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


def blotch_times(w: int, h: int, seed: int = 0) -> list[float]:
    """When each cell of a w x h area (row by row) starts to darken: the moment the
    nearest growing blotch reaches it. Blotches start one by one (few at first, then
    faster), grow faster as they age, and have lumpy edges (each its own wobble
    around its center), so the dark spreads in clusters, not scattered cells. Every
    cell starts by BLOTCH_BLACK_BY. Uses its own Random, never the game's."""
    rng = random.Random(seed)
    n = w * h
    if n <= 0:
        return []
    full = math.hypot(w / 2, h) or 1.0          # columns count half: cells are tall
    seeds = []
    for k in range(BLOTCH_SEEDS):
        start = BLOTCH_SEEDS_UNTIL * (k / max(1, BLOTCH_SEEDS - 1)) ** BLOTCH_SEED_CURVE
        seeds.append((rng.uniform(0, w - 1), rng.uniform(0, h - 1), start,
                      rng.uniform(0.7, 1.3),                            # size
                      rng.uniform(0, 2 * math.pi), rng.uniform(0, 2 * math.pi)))
    inv = 1 / BLOTCH_POWER
    times = [BLOTCH_BLACK_BY] * n
    for sx, sy, start, size, p1, p2 in seeds:
        for y in range(h):
            dy = y - sy
            row = y * w
            for x in range(w):
                dx = (x - sx) / 2
                d = math.hypot(dx, dy)
                ang = math.atan2(dy, dx)
                reach = size * (1 + 0.28 * math.sin(3 * ang + p1) + 0.18 * math.sin(5 * ang + p2))
                t = start + BLOTCH_GROW * (d / (full * reach)) ** inv
                if t < times[row + x]:
                    times[row + x] = t
    return [min(BLOTCH_BLACK_BY, t + rng.random() * BLOTCH_JITTER) for t in times]


def blotch_color(age: float):
    """The color of a cell `age` seconds after it started to darken (None: not yet)."""
    color = None
    for at, c in BLOTCH_STEPS:
        if age >= at:
            color = c
    return color


class _BlotchLayer:
    """day_reset (T10c): dark blotches spread over the frozen right half. Each cell
    goes light grey at its moment (blotch_times), then darker grey, then black, so
    each blotch has a grey rim and a black middle. Each call is one frame and changes
    at most BLOTCH_CAP cells, in reading order, so changes come in runs of one color
    and a frame stays small. Drawn as ui._right_layer(term, rect, now)."""

    def __init__(self, picture, rect, seed: int = 0) -> None:
        self.seed = seed
        self.t0 = None
        self.done = False
        self._setup(picture, rect)

    def _setup(self, picture, rect) -> None:
        self.rect = rect
        n = rect.w * rect.h
        self.original = list(picture) if picture is not None else [(" ", TEXT, _BLACK, 0)] * n
        self.times = blotch_times(rect.w, rect.h, self.seed)
        self.step_of = [-1] * n                  # index into BLOTCH_STEPS shown, -1 = the picture

    def target(self, i: int, t: float) -> int:
        age = t - self.times[i]
        k = -1
        for j, (at, _c) in enumerate(BLOTCH_STEPS):
            if age >= at:
                k = j
        return k

    def step(self, t: float) -> int:
        """Advance to t seconds into the phase; returns how many cells changed."""
        last = len(BLOTCH_STEPS) - 1
        changed = 0
        all_black = True
        for i in range(len(self.step_of)):
            k = self.target(i, t)
            if k > self.step_of[i]:
                if changed < BLOTCH_CAP:
                    self.step_of[i] = k
                    changed += 1
            if self.step_of[i] != last:
                all_black = False
        if (t >= BLOTCH_SECONDS and all_black) or t >= BLOTCH_MAX:
            self.done = True
        return changed

    def cell(self, i: int):
        k = self.step_of[i]
        if k < 0:
            return self.original[i]
        return (" ", TEXT, BLOTCH_STEPS[k][1], 0)

    def __call__(self, term, rect, now: float) -> None:
        if self.t0 is None:
            self.t0 = now
        if rect != self.rect:                  # resized: carry on over a blank picture
            self._setup(None, rect)
        self.step(now - self.t0)
        r, w = self.rect, self.rect.w
        for k in range(len(self.step_of)):
            ch, fg, bg, attrs = self.cell(k)
            y, x = divmod(k, w)
            term.put(r.x + x, r.y + y, ch, fg, bg, bold=bool(attrs & 1), italic=bool(attrs & 2))


# --------------------------------------------------------------------------
# Sanity blotches (T12)
# --------------------------------------------------------------------------

def sanity_level_of(state) -> str:
    """state.sanity_level() (T11), or the level for the snapshot's sanity until it exists."""
    if state is None:
        return "Sane"
    fn = getattr(state, "sanity_level", None)
    if callable(fn):
        return fn()
    from ui.scene_pane import sanity_of
    try:
        return sanity_of(state.snapshot())[0]
    except Exception:          # noqa: BLE001 - a half-built state: no blotches
        return "Sane"


def _reach(ang: float, p1: float, p2: float) -> float:
    """A blotch's lumpy outline: how far it reaches in this direction (0.54 .. 1.46)."""
    return 1 + 0.28 * math.sin(3 * ang + p1) + 0.18 * math.sin(5 * ang + p2)


class Blotch:
    """One blotch of a burst, in cells of a w x h area. It grows from nothing at
    `start` to `radius` (rows; columns count half, as cells are tall) halfway through
    its life and shrinks back to nothing at `end`. cells: (y, x, edge) for every cell
    it can ever cover; a cell is covered while radius_at(t) >= edge, darker the
    further inside the edge it is (SANITY_STEPS)."""

    def __init__(self, cx: float, cy: float, radius: float, start: float, end: float,
                 p1: float, p2: float, noise_seed: int) -> None:
        self.cx, self.cy = cx, cy
        self.radius = radius
        self.start, self.end = start, end
        self.p1, self.p2 = p1, p2
        self.noise_seed = noise_seed
        self.cells: list = []

    def radius_at(self, t: float) -> float:
        if t <= self.start or t >= self.end or self.end <= self.start:
            return 0.0
        u = (t - self.start) / (self.end - self.start)
        return self.radius * math.sin(math.pi * u) ** 0.6

    def build(self, w: int, h: int) -> None:
        rng = random.Random(self.noise_seed)
        far = self.radius * 1.46 + SANITY_EDGE_NOISE + 1
        cells = []
        for y in range(max(0, int(self.cy - far)), min(h, int(self.cy + far) + 2)):
            dy = y - self.cy
            for x in range(max(0, int(self.cx - 2 * far)), min(w, int(self.cx + 2 * far) + 2)):
                dx = (x - self.cx) / 2
                d = math.hypot(dx, dy)
                edge = d / _reach(math.atan2(dy, dx), self.p1, self.p2)
                edge += rng.uniform(-SANITY_EDGE_NOISE, SANITY_EDGE_NOISE)
                if edge <= self.radius:
                    cells.append((y, x, edge))
        self.cells = cells


def burst_cover(blotches, t: float) -> dict:
    """{(y, x): SANITY_STEPS index} for a burst `t` seconds after it started: where
    blotches overlap, the darker one wins."""
    out: dict = {}
    for b in blotches:
        r = b.radius_at(t)
        if r <= 0:
            continue
        for y, x, edge in b.cells:
            depth = r - edge
            if depth < 0:
                continue
            k = 0
            for j, (at, _c) in enumerate(SANITY_STEPS):
                if depth >= at:
                    k = j
            key = (y, x)
            if out.get(key, -1) < k:
                out[key] = k
    return out


def peak_cover(blotches) -> int:
    """How many cells the burst could ever cover at once (every blotch at full size)."""
    seen = set()
    for b in blotches:
        seen.update((y, x) for y, x, _e in b.cells)
    return len(seen)


def plan_burst(level: str, w: int, h: int, rng: random.Random, levels=None) -> list[Blotch]:
    """The blotches of one burst at `level` in a w x h area (its own coordinates).
    Their count, sizes, places and staggered timing come from rng; the sizes are
    planned for SANITY_FILL of the level's cap and then shrunk until even all of them
    at full size at once cover at most `cap` of the area."""
    cfg = (levels or SANITY_BLOTCHES).get(level)
    if cfg is None or w <= 0 or h <= 0:
        return []
    n = rng.randint(*cfg.count)
    area = w * h
    target = rng.uniform(*SANITY_FILL) * cfg.cap * area
    weights = [rng.uniform(0.6, 1.4) for _ in range(n)]
    total = sum(weights)
    win = cfg.window
    first = rng.randrange(n)            # starts at once
    last = rng.randrange(n)             # lasts the whole window
    blotches = []
    for i, wt in enumerate(weights):
        radius = math.sqrt(target * wt / total / (2 * math.pi))
        start = 0.0 if (i == first or n == 1) else rng.uniform(*SANITY_LATE_START) * win
        end = win if (i == last or n == 1) else rng.uniform(*SANITY_EARLY_END) * win
        blotches.append(Blotch(rng.uniform(0.12, 0.88) * (w - 1), rng.uniform(0.12, 0.88) * (h - 1),
                               radius, start, end, rng.uniform(0, 2 * math.pi),
                               rng.uniform(0, 2 * math.pi), rng.randrange(1 << 30)))
    limit = cfg.cap * area
    for _ in range(20):
        for b in blotches:
            b.build(w, h)
        got = peak_cover(blotches)
        if got <= limit:
            break
        scale = math.sqrt(limit / got) * 0.95
        for b in blotches:
            b.radius *= scale
    return blotches


class SanityBlotches:
    """The ambient blotches (T12): a layer drawn last on every frame, over the whole
    right half. Each frame reads the sanity level; at Unstable or Fractured a burst
    comes about every SANITY_BLOTCHES[level].every seconds (randomized by jitter),
    using the UI's clock. While the UI says they're not allowed (fades, death,
    day_reset, ending mode, the too-small pause, the black right half) nothing is drawn,
    a running burst is dropped, and the next one waits SANITY_RESUME after that ends.
    At most SANITY_CELL_BUDGET cells change per frame, in reading order."""

    def __init__(self, ui, levels=None, seed: int = SANITY_SEED) -> None:
        self.ui = ui
        self.levels = levels or SANITY_BLOTCHES
        self.rng = random.Random(seed)
        self.level = None
        self.next_at = None
        self.resume_at = None
        self.burst = None                # (t0, rect, blotches, window)
        self.shown: dict = {}            # (y, x) -> SANITY_STEPS index, relative to rect
        self.rect = None
        self.last_now = None
        self.bursts = 0                  # how many have started (for tests and demos)
        self.max_cover = 0               # the most cells shown at once (for tests)

    def interval(self, cfg) -> float:
        scale = 1.0
        try:                             # Extended: a torch halves how often bursts come
            from game.mechanics import blotch_scale
            scale = blotch_scale(getattr(self.ui, "state", None))
        except Exception:                # noqa: BLE001 - no torches in this game version
            pass
        return max(0.5, scale * (cfg.every + self.rng.uniform(-cfg.jitter, cfg.jitter)))

    def allowed(self) -> bool:
        return self.ui._blotches_allowed()

    def _drop(self) -> None:
        self.burst = None
        self.shown = {}

    def step(self, now: float, level: str | None, rect, allowed: bool) -> None:
        """Advance to `now`: schedule, start or end a burst, move the shown cells toward it."""
        if not allowed or rect is None:
            if self.burst is not None or self.shown:
                self._drop()
            self.resume_at = now + SANITY_RESUME
            return
        cfg = self.levels.get(level)
        if cfg is None:                  # Sane, Fraying (or Gone): nothing, and no schedule
            self._drop()
            self.level, self.next_at = None, None
            return
        if level != self.level:
            due = now + self.interval(cfg)
            self.next_at = due if self.next_at is None else min(self.next_at, due)
            self.level = level
        if rect != self.rect:
            self._drop()
            self.rect = rect
        if self.burst is None and now >= self.next_at and (self.resume_at is None or now >= self.resume_at):
            blotches = plan_burst(level, rect.w, rect.h, self.rng, self.levels)
            self.burst = (now, rect, blotches, cfg.window)
            self.next_at = now + self.interval(cfg)
            self.bursts += 1
        target = {}
        if self.burst is not None:
            t0, _r, blotches, window = self.burst
            if now - t0 >= window:
                self.burst = None
            else:
                target = burst_cover(blotches, now - t0)
        changes = [c for c in self.shown if c not in target]
        changes += [c for c, k in target.items() if self.shown.get(c) != k]
        if changes:
            changes.sort()
            for c in changes[:SANITY_CELL_BUDGET]:
                k = target.get(c)
                if k is None:
                    self.shown.pop(c, None)
                else:
                    self.shown[c] = k
        self.max_cover = max(self.max_cover, len(self.shown))

    def __call__(self, term, now: float) -> None:
        allowed = self.allowed()
        rect = self.ui._right() if allowed else None
        if now != self.last_now:
            self.last_now = now
            level = sanity_level_of(self.ui.state) if allowed else None
            self.step(now, level, rect, allowed)
        if not allowed or rect is None or rect != self.rect:
            return
        for (y, x), k in self.shown.items():
            color = SANITY_STEPS[k][1]
            term.put(rect.x + x, rect.y + y, " ", color, color)


class _UntilDone(View):
    """Runs frames until `layer.done` (the frames themselves are drawn by the layer)."""

    keeps_overlay = True

    def __init__(self, layer) -> None:
        self.layer = layer

    def tick(self, now: float) -> None:
        if self.layer.done:
            self.done = True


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
        self._quiet = 0                 # > 0 during death(), day_reset() and rest(): no blotches (T12)
        self._clock_carry = 0.0         # the live clock's leftover real seconds, under LIVE_MINUTE (T12)
        self.blotches = SanityBlotches(self)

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
        self.blotches(term, now)         # over everything in the right half (T12)

    def _blotches_allowed(self) -> bool:
        """Sanity blotches may show: the right half is there and nothing is fading,
        dying or resetting."""
        lay = self.layout
        return (self.state is not None and lay is not None and not lay.too_small
                and lay.right is not None and not self._ending and not self._dark
                and self._right_layer is None and not self._fade_active and not self._quiet)

    # ---- the live clock (T12) ------------------------------------------------

    def _advance_clock(self, frame: "_Frame", now: float):
        """One frame of a live view: each whole LIVE_MINUTE of real time since the last
        frame (plus the carried remainder) becomes a state.advance_minutes(1) call. Returns the first
        reason one gives ("midnight" / "starved"), else None."""
        if frame.clock_last is None:
            frame.clock_last = now
            return None
        self._clock_carry += max(0.0, now - frame.clock_last)
        frame.clock_last = now
        advance = getattr(self.state, "advance_minutes", None)
        step = live_minute(self.state)
        if advance is None:
            self._clock_carry %= step
            return None
        while self._clock_carry >= step:
            self._clock_carry -= step
            reason = advance(1)
            if reason:
                self._clock_carry = 0.0
                return reason
        return None

    def _end_for_time_up(self) -> None:
        """TimeUp ended the running view: leave nothing behind (no open box, no dims,
        no fight, no frozen status box, no Continue button)."""
        from ui import combat_view, menus
        menus.discard_open(self)
        combat_view.reset()
        if self.scene_pane is not None:
            self.scene_pane.close_inventory()
            if self.scene_pane.frozen:
                self.scene_pane.unfreeze()
        self.story_pane.waiting = False
        self.story_pane.hide_continue()
        self._inventory_enabled = True
        self.term.clear_dims()
        if self._dark and self._right() is not None:
            self.term.set_dim(self._right(), 0.0)
        self._render()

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

    def run(self, view: View, discard_input: bool = False, fps: int = 30):
        """Runs `view` in the overlay. T12: if it is an overlay view (it draws its own
        box and doesn't fade), the live clock runs meanwhile; if that reaches midnight
        or starvation, the view ends, the screen is cleaned up and TimeUp is raised."""
        covers = not getattr(view, "keeps_overlay", False)
        dims = bool(getattr(view, "uses_dim", False))
        live = covers and not dims and not self._fast and not self._quiet
        frame = _Frame(self, view, live)
        self._overlay_view_depth += covers
        self._fade_active += dims
        try:
            result = loop.run_view(self.term, frame, self.overlay_rect, self.layers(),
                                   discard_input=discard_input, fps=fps, clock=self.clock)
        finally:
            self._overlay_view_depth -= covers
            self._fade_active -= dims
        if frame.time_up is not None:
            self._end_for_time_up()
            raise time_up_class()(frame.time_up)
        return result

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

    def _art(self):
        """The art's rect (the right half above the status box), or None."""
        lay = self.layout
        return lay.art if lay is not None and not lay.too_small else None

    def _capture_right(self) -> list:
        """The right half as it is in the buffer now (the last frame drawn), row by row."""
        r, t = self._right(), self.term
        return [t.get(x, y) for y in range(r.y, r.bottom) for x in range(r.x, r.right)]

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

    def dots(self, count: int = 3, seconds: float = 1.0, each=None) -> None:
        """The original speed (1 s each by default) in both modes; every key and
        click meanwhile is thrown away. The "." lines stay together; the empty row
        comes after the last one."""
        for i in range(count):
            if each is not None:
                each(i)                                   # Extended (the beach secret)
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
        """Extended: a change of scene fades the art to black and the new scene in
        (SCENE_FADE each way). Only the art fades: the story and the status box stay as
        they are. The first scene, the same scene again, and a scene set while the
        right half is black (after death() / day_reset()) don't fade the art."""
        old = self.scene_pane.scene
        fades = (not self._dark and old is not None and scene != old and not self._ending
                 and self._art() is not None)
        if fades:
            self.fade(self._art, 1.0, 0.0, duration=SCENE_FADE)
            self.scene_pane.set_scene(scene)      # swapped while the art is black
            self.fade(self._art, 0.0, 1.0, duration=SCENE_FADE)
            if self._art() is not None:
                self.term.set_dim(self._art(), 1.0)
            self._render()
            return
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
        self._quiet += 1                     # no live clock, no blotches (T12)
        try:
            menus.rest(self, healed)
        finally:
            self._quiet -= 1

    def walk(self) -> None:
        """Extended: "Walk the beach": the menu fades away, then a rest's pause
        (menus.REST_HOLD) with the art and status box still showing; the next menu()
        call brings the menu back."""
        from ui import menus
        self._ensure_visible()
        self.scene_pane.close_inventory()
        self._quiet += 1                     # no live clock (the walk's hour is passed after)
        try:
            menus.close_menu(self, True)
            self.wait(menus.REST_HOLD)
        finally:
            self._quiet -= 1

    def hunt(self, kind: str, animal: str, delay: float, window: tuple[float, float],
             sanity_miss: bool = False) -> str:
        from ui import hunt_view
        self._ensure_visible()
        self.scene_pane.close_inventory()
        if self._fast:                       # FI_TEST_FAST: no real-time round
            hunt_view._last_kind = hunt_view._kind(kind)
            hunt_view._last_scene = self.scene_pane.scene
            got = os.environ.get("FI_TEST_HUNT", "hit")
            return "missed" if got == "hit" and sanity_miss else got
        self._inventory_enabled = False      # the timing must not be interrupted
        try:
            return hunt_view.hunt(self, kind, animal, delay, window, sanity_miss=sanity_miss)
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
                     player_hp: float, player_max: float, enemy_info: dict | None = None) -> None:
        from ui import combat_view
        self._ensure_visible()
        state = self.state
        # the panel is split (player | enemy) as soon as begin() has set up the fight;
        # begin() draws its first frame at once
        panel = getattr(combat_view, "enemy_panel", None)
        hp_row = getattr(combat_view, "player_panel", None)
        self.scene_pane.freeze(stats=lambda: combat_view.panel_stats(state),
                               enemy=(lambda now: panel(now=now)) if panel else None,
                               player=(lambda now: hp_row(now=now)) if hp_row else None)
        combat_view.begin(self, enemy, enemy_hp, enemy_max, player_hp, player_max, enemy_info)

    def combat_choose(self, can_run: bool, can_block: bool = True) -> str:
        from ui import combat_view
        if can_block:
            return combat_view.choose(self, can_run)
        return combat_view.choose(self, can_run, can_block)

    def combat_event(self, who: str, kind: str, amount: float = 0, hp: float | None = None,
                     info: str | None = None) -> None:
        from ui import combat_view
        combat_view.event(self, who, kind, amount, hp, info)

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
        self._quiet += 1                      # no blotches (T12)
        try:
            if not self._dark:
                # whatever box is open (e.g. the combat box after a loss) fades with the art
                self.fade(self._right, 1.0, 0.0, duration=DEATH_FADE)
                self._dark = True
            menus.discard_open(self)
            self.wait(DEATH_HOLD)
        finally:
            self._quiet -= 1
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
        self._quiet += 1                      # no blotches of the sanity kind (T12)
        shown = [str(end_time)]

        def show(term, rect, now):
            draw_big_text(term, rect, shown[0], CLOCK_COLOR)

        try:
            # 1. the crack spreads over everything on the right
            if not self._dark:
                crack = _CrackLayer(self, seed=self._resets)
                self.wait(CRACK_GROW + CRACK_HOLD, [crack])
                # 1b. the glass shatters: fine cracks, then the shards slip apart
                slip = shatter.SlipLayer(self._capture_right(), self._right(), seed=self._resets)
                self._right_layer = slip
                self.run(_UntilDone(slip), discard_input=True, fps=BLOTCH_FPS)
                self.wait(SHATTER_HOLD)
                # 2. the picture freezes; dark blotches spread over it until it is black
                blotches = _BlotchLayer(self._capture_right(), self._right(), seed=self._resets)
                self._right_layer = blotches
                self.run(_UntilDone(blotches), discard_input=True, fps=BLOTCH_FPS)
            menus.discard_open(self)
            self._dark = False
            # 3. the clock runs back from black, slowly at first
            times, durations = hour_steps(end_time, start_time)
            self._right_layer = show
            self.term.set_dim(self._right(), 1.0)
            self.wait(CLOCK_HOLD)
            for t, d in zip(times[1:], durations):
                shown[0] = t
                self.wait(d)
            self.wait(CLOCK_HOLD)
            # 4. the date
            if date_text is not None:
                self.fade(self._right, 1.0, 0.0, duration=RESET_FADE)
                shown[0] = str(date_text)
                self.term.set_dim(self._right(), 1.0)
                self.wait(DATE_HOLD)
            # 5. black; the game sets the beach scene next, which fades in
            self.fade(self._right, 1.0, 0.0, duration=RESET_FADE)
        finally:
            self._quiet -= 1
            self._right_layer = None
            self._dark = True
            if self._right() is not None:
                self.term.set_dim(self._right(), 0.0)
        self._render()
