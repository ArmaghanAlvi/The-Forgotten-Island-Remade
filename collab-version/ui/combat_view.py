"""Combat view (T7): an animated combat box in the overlay.

Top part of the box: the arena. A ground line with "@" on the left and the
enemy's first letter (uppercase) on the right, each with an HP bar above it.
Bottom part: Attack / Block / Heal / Focus as a 2x2 grid and a smaller Run
button centered below. The box's bottom lines show the hovered button's help
text (game.mechanics.COMBAT_HELP), wrapped onto up to 3 rows; the rows are kept
for the longest help text, so the buttons don't move while hovering. When the
box is too short for that (the 46x16 minimum), Run becomes a one-row button.
The ground is "▔" in the scene's ground color (art.scenes.ground_style).

Called by TerminalUI (T4) with the ui object described in T4 requirement 6;
ui.run(view) and ui.term are used here, and ui.scene_pane.scene if present.
Between calls the combat box is the open overlay (ui.menus.set_open), so the
UI keeps drawing it when it redraws in between (e.g. ui.log).

    begin(ui, enemy, enemy_hp, enemy_max, player_hp, player_max)
    choose(ui, can_run) -> "attack" | "block" | "heal" | "focus" | "run"
    event(ui, who, kind, amount, hp)       returns after its animation
    end(ui, result, message)               win/fled: message, then fade out; lose: returns at once

All combat state lives in the module-level `_state`, reset by begin(). Every
animation is stored with its start time, so whichever view is running (choose,
event, end) keeps drawing it: a floating "-2" that outlasts its event keeps
fading while the buttons are waiting for the next choice.

Pure helpers (tested without a terminal): fmt_num, bar_color, bar_cells,
enemy_symbol, compute_layout, Side.apply / Side.color.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from art.scenes import ground_style
from game.mechanics import COMBAT_HELP
from ui.layout import Rect
from ui.loop import Key, Mouse, Tween, View
from ui.term import BAD, BLACK, BLOCK, BOX_BORDER, DIM, FOCUS, GOOD, TEXT
from ui.widgets import (Button, ButtonGroup, draw_box, draw_text_centered, draw_tooltip,
                        tooltip_lines, tooltip_width, wrap_text)

# ---- timings (seconds) -----------------------------------------------------------------
FLASH_SECONDS = 0.4          # damage / heal flash on the symbol
FLOAT_IN, FLOAT_HOLD, FLOAT_OUT = 0.15, 0.35, 0.2   # floating "+X" / "-X" (~0.7 s)
BAR_SECONDS = 0.4            # HP bar animation
EVENT_SECONDS = 0.55         # damage / heal / blocked: event() returns after this
STATE_SECONDS = 0.3          # block_on/off, focus_on/off: just the color change
BEGIN_SECONDS = 0.45         # bars fill up when the fight starts
END_HOLD = 1.2               # win/fled message stays at least this long (or until Enter/click)
END_HOLD_PER_CHAR = 0.025    # ...longer messages stay a little longer (capped at END_HOLD_MAX)
END_HOLD_MAX = 4.0
FADE_SECONDS = 0.6           # box fades to black, then the art fades back in
FADE_STEPS = 8

LOW_HP_FRACTION = 0.2        # bar is BAD at 20% of max or less
RUN_DISABLED = "You can't run from this fight"
HINT = "1-5, arrows + Enter, or click"
GROUND_CHAR = "▔"
MAX_TIP_LINES = 3

ACTIONS = ["attack", "block", "heal", "focus", "run"]
LABELS = {a: a.capitalize() for a in ACTIONS}
_BY_LABEL = {v: k for k, v in LABELS.items()}


# ---------------------------------------------------------------------------------------
#                                    Pure helpers
# ---------------------------------------------------------------------------------------
def fmt_num(n: float) -> str:
    """Numbers without a trailing ".0": 2, not 2.0; 0.5 stays 0.5; 15.25 stays 15.25."""
    n = round(float(n), 2)
    if n == 0:
        n = 0.0      # no "-0"
    if n.is_integer():
        return str(int(n))
    return f"{n:.2f}".rstrip("0").rstrip(".")


def bar_color(hp: float, max_hp: float):
    """GOOD when hp is above 20% of max, BAD at exactly 20% or less."""
    if max_hp <= 0:
        return BAD
    return GOOD if hp > LOW_HP_FRACTION * max_hp else BAD


def bar_cells(value: float, max_hp: float, width: int) -> int:
    """How many of `width` bar cells are filled. Any HP above 0 shows at least one cell."""
    if width <= 0 or max_hp <= 0 or value <= 0:
        return 0
    frac = min(1.0, value / max_hp)
    return max(1, min(width, round(frac * width)))


def enemy_symbol(name: str) -> str:
    name = (name or "").strip()
    return name[0].upper() if name else "?"


def _lerp(a, b, t: float):
    t = max(0.0, min(1.0, t))
    return tuple(int(x + (y - x) * t + 0.5) for x, y in zip(a, b))


@dataclass(frozen=True)
class CombatLayout:
    box: Rect
    arena: Rect                 # inside the border, above the buttons
    ground_y: int
    symbol_y: int
    bar_y: int
    label_y: int | None         # row for "You" / enemy name, when there is room
    buttons: dict               # action -> Rect, in ACTIONS order
    tooltip_y: int              # first of the box's bottom inner rows (help text)
    tooltip_lines: int = 1      # how many rows the help text may use


ARENA_MIN = 4                   # blank, bars, symbols, ground
BUTTON_H = 3
COMPACT_RUN_H = 1               # Run as a one-row button when the box is short


def tip_lines_for(width: int) -> int:
    """Rows the help line needs in a box this wide: the longest help text wrapped (1-3)."""
    texts = list(COMBAT_HELP.values()) + [RUN_DISABLED, HINT]
    return tooltip_lines(texts, tooltip_width(width), MAX_TIP_LINES)


def compute_layout(box: Rect, tip_lines: int = 1) -> CombatLayout:
    """Where everything goes inside the combat box (works for the 46x16 minimum and up).

    tip_lines rows at the bottom are kept for the help text. If the buttons and the
    arena don't fit above them, Run shrinks to one row."""
    x, y, w, h = box.x, box.y, box.w, box.h
    tip_lines = max(1, tip_lines)
    tooltip_y = y + h - 1 - tip_lines
    avail = max(0, h - 2 - tip_lines)           # rows y+1 .. tooltip_y-1
    run_h = BUTTON_H if avail >= 3 * BUTTON_H + ARENA_MIN else COMPACT_RUN_H
    need = 2 * BUTTON_H + run_h
    spare = max(0, avail - need - ARENA_MIN)
    gap_grid = 1 if spare >= 1 else 0           # between the two grid rows
    gap_run = 1 if spare >= 2 else 0            # between the grid and Run
    gap_tail = 1 if spare >= 3 else 0           # between Run and the help line
    buttons_h = need + gap_grid + gap_run + gap_tail
    arena_h = max(1, min(avail - buttons_h, max(ARENA_MIN, avail // 2)))
    arena = Rect(x + 1, y + 1, max(0, w - 2), arena_h)

    # Buttons go in the rows between the arena and the help line, centered there.
    free = avail - arena_h
    top = arena.bottom + max(0, (free - buttons_h) // 2)
    inner_w = max(0, w - 4)
    btn_w = max(8, min(20, (inner_w - 2) // 2))
    grid_w = 2 * btn_w + 2
    gx = x + (w - grid_w) // 2
    row2 = top + BUTTON_H + gap_grid
    run_y = row2 + BUTTON_H + gap_run
    run_w = max(8, (btn_w * 2) // 3)
    buttons = {
        "attack": Rect(gx, top, btn_w, BUTTON_H),
        "block": Rect(gx + btn_w + 2, top, btn_w, BUTTON_H),
        "heal": Rect(gx, row2, btn_w, BUTTON_H),
        "focus": Rect(gx + btn_w + 2, row2, btn_w, BUTTON_H),
        "run": Rect(x + (w - run_w) // 2, run_y, run_w, run_h),
    }

    # Arena rows, bottom up: ground, symbols, (gap), bars, (labels). With room to
    # spare, the stack (5 rows) sits a little up from the buttons instead of
    # leaving every blank row above it.
    roomy = arena_h >= 6
    lift = max(0, (arena_h - 6) // 2) if roomy else 0
    ground_y = arena.bottom - 1 - lift
    symbol_y = ground_y - 1
    bar_y = symbol_y - (2 if roomy else 1)
    label_y = bar_y - 1 if roomy else None
    return CombatLayout(box, arena, ground_y, symbol_y, bar_y, label_y, buttons, tooltip_y, tip_lines)


def layout_for(box: Rect) -> CombatLayout:
    """compute_layout with as many help rows as this box's width needs."""
    return compute_layout(box, tip_lines_for(box.w))


# ---------------------------------------------------------------------------------------
#                                     Combat state
# ---------------------------------------------------------------------------------------
@dataclass
class Float:
    text: str
    color: tuple
    t0: float

    def alpha(self, now: float) -> float:
        t = now - self.t0
        if t < 0:
            return 0.0
        if t < FLOAT_IN:
            return t / FLOAT_IN
        t -= FLOAT_IN
        if t < FLOAT_HOLD:
            return 1.0
        t -= FLOAT_HOLD
        return max(0.0, 1.0 - t / FLOAT_OUT)

    def alive(self, now: float) -> bool:
        return now - self.t0 < FLOAT_IN + FLOAT_HOLD + FLOAT_OUT


@dataclass
class Side:
    symbol: str
    hp: float
    max_hp: float
    modes: list = field(default_factory=list)   # "block" / "focus", most recent last
    flash: tuple | None = None                  # (color, start time)
    floats: list = field(default_factory=list)
    bar: Tween | None = None

    # ---- what to draw -----------------------------------------------------------------
    def state_color(self):
        """The color the symbol rests on: BLOCK or FOCUS while that mode is on, else TEXT."""
        if not self.modes:
            return TEXT
        return BLOCK if self.modes[-1] == "block" else FOCUS

    def color(self, now: float):
        if self.flash is not None:
            color, t0 = self.flash
            if 0 <= now - t0 < FLASH_SECONDS:
                return color
        return self.state_color()

    def shown_hp(self, now: float) -> float:
        if self.bar is None or self.bar.done(now):
            return self.hp
        return self.bar.value(now)

    # ---- events -----------------------------------------------------------------------
    def set_hp(self, hp: float, now: float) -> None:
        start = self.shown_hp(now)
        self.hp = max(0.0, float(hp))
        if start != self.hp:
            self.bar = Tween(start, self.hp, BAR_SECONDS, now)

    def apply(self, kind: str, amount: float, hp: float | None, now: float) -> float:
        """Apply one combat event; returns how long event() should keep animating."""
        self.floats = [f for f in self.floats if f.alive(now)]
        if kind == "damage":
            self.flash = (BAD, now)
            self.floats.append(Float("-" + fmt_num(amount), BAD, now))
            if hp is not None:
                self.set_hp(hp, now)
            return EVENT_SECONDS
        if kind == "heal":
            self.flash = (GOOD, now)
            self.floats.append(Float("+" + fmt_num(amount), GOOD, now))
            if hp is not None:
                self.set_hp(hp, now)
            return EVENT_SECONDS
        if kind == "blocked":
            self.floats.append(Float("blocked", BLOCK, now))
            if hp is not None:
                self.set_hp(hp, now)
            return EVENT_SECONDS
        if kind in ("block_on", "focus_on"):
            mode = kind[:-3]
            if mode in self.modes:
                self.modes.remove(mode)
            self.modes.append(mode)
            return STATE_SECONDS
        if kind in ("block_off", "focus_off"):
            mode = kind[:-4]
            if mode in self.modes:
                self.modes.remove(mode)
            return STATE_SECONDS
        return 0.0


class CombatState:
    def __init__(self, enemy: str = "", enemy_hp: float = 0, enemy_max: float = 0,
                 player_hp: float = 0, player_max: float = 0) -> None:
        self.enemy = enemy or ""
        self.player = Side("@", float(player_hp), float(player_max))
        self.foe = Side(enemy_symbol(enemy), float(enemy_hp), float(enemy_max))
        self.group: ButtonGroup | None = None
        self.can_run = True
        self.active = False
        self.scene: str | None = None            # ground color

    def side(self, who: str) -> Side:
        return self.player if who == "player" else self.foe

    def title(self) -> str:
        return self.enemy[:1].upper() + self.enemy[1:] if self.enemy else "???"

    def ensure_group(self, lay: CombatLayout) -> ButtonGroup:
        """One ButtonGroup for the whole fight, so hover and keyboard focus carry over."""
        if self.group is None:
            buttons = [Button(LABELS[a], lay.buttons[a], tooltip=COMBAT_HELP.get(a)) for a in ACTIONS]
            self.group = ButtonGroup(buttons)
        for a, b in zip(ACTIONS, self.group.buttons):
            b.rect = lay.buttons[a]
        run = self.group.buttons[ACTIONS.index("run")]
        run.disabled = not self.can_run
        run.tooltip = RUN_DISABLED if run.disabled else COMBAT_HELP.get("run")
        if run.disabled and self.group.focus == ACTIONS.index("run"):
            self.group.focus = None
        return self.group


_state = CombatState()


# ---------------------------------------------------------------------------------------
#                                       Drawing
# ---------------------------------------------------------------------------------------
def _draw_bar(term, x: int, y: int, width: int, side: Side, now: float) -> None:
    filled = bar_cells(side.shown_hp(now), side.max_hp, width)
    color = bar_color(side.hp, side.max_hp)
    term.put(x, y, "█" * filled, color, BLACK)
    term.put(x + filled, y, "░" * (width - filled), DIM, BLACK)
    term.put(x + width + 1, y, f"{fmt_num(side.hp)}/{fmt_num(side.max_hp)}", TEXT, BLACK)


def _draw_floats(term, side: Side, sym_x: int, y: int, right: bool, now: float) -> None:
    for f in side.floats:
        if not f.alive(now):
            continue
        a = f.alpha(now)
        if a <= 0:
            continue
        color = _lerp(BLACK, f.color, a)
        x = sym_x + 2 if right else sym_x - 1 - len(f.text)
        term.put(x, y, f.text, color, BLACK, bold=True)


def draw_arena(term, lay: CombatLayout, st: CombatState, now: float) -> None:
    a = lay.arena
    if a.w < 20:
        return
    # ground, colored by the scene (a blue "~" in the ocean)
    ch, color = ground_style(st.scene, char=GROUND_CHAR)
    term.put(a.x + 1, lay.ground_y, ch * max(0, a.w - 2), color, BLACK)

    num_w = max(len(f"{fmt_num(s.hp)}/{fmt_num(s.max_hp)}") for s in (st.player, st.foe))
    bar_w = max(5, min(14, (a.w - 8 - 2 * (num_w + 1)) // 2))

    # player on the left
    px = a.x + 2
    p_sym = px + bar_w // 2
    # enemy on the right: bar + numbers end 2 columns before the arena's edge
    e_num = len(f"{fmt_num(st.foe.hp)}/{fmt_num(st.foe.max_hp)}")
    ex = a.right - 2 - (bar_w + 1 + max(e_num, num_w))
    e_sym = ex + bar_w // 2

    if lay.bar_y >= a.y:
        _draw_bar(term, px, lay.bar_y, bar_w, st.player, now)
        _draw_bar(term, ex, lay.bar_y, bar_w, st.foe, now)
    if lay.label_y is not None and lay.label_y >= a.y:
        term.put(px, lay.label_y, "You", DIM, BLACK)
        name = st.title()[: bar_w + 1 + num_w]
        term.put(ex, lay.label_y, name, DIM, BLACK)
    if lay.symbol_y >= a.y:
        term.put(p_sym, lay.symbol_y, "@", st.player.color(now), BLACK, bold=True)
        term.put(e_sym, lay.symbol_y, st.foe.symbol, st.foe.color(now), BLACK, bold=True)
        _draw_floats(term, st.player, p_sym, lay.symbol_y, True, now)
        _draw_floats(term, st.foe, e_sym, lay.symbol_y, False, now)


def draw_combat(term, rect, now: float, st: CombatState | None = None, choosing: bool = False) -> CombatLayout:
    """The whole box: border, arena, buttons and the help line."""
    st = st or _state
    lay = layout_for(rect)
    draw_box(term, rect, title=st.title())
    draw_arena(term, lay, st, now)
    group = st.ensure_group(lay)
    group.draw(term)
    tip = group.hovered_tooltip() if (choosing or group.hover is not None) else None
    if tip:
        draw_tooltip(term, rect, tip, TEXT, lay.tooltip_lines)
    elif choosing:
        draw_tooltip(term, rect, HINT, DIM, lay.tooltip_lines)
    return lay


# ---------------------------------------------------------------------------------------
#                                        Views
# ---------------------------------------------------------------------------------------
class _ArenaView(View):
    """Shows the combat box; mouse movement still updates hover, keys and clicks are dropped."""

    choosing = False

    def __init__(self, st: CombatState) -> None:
        self.st = st
        self.done = False
        self.result = None

    def draw(self, term, rect, now: float) -> None:
        draw_combat(term, rect, now, self.st, self.choosing)

    def on_event(self, ev) -> None:
        if isinstance(ev, Mouse) and ev.kind == "move" and self.st.group is not None:
            self.st.group.on_event(ev)


class TimedView(_ArenaView):
    """Runs `start(now)` on the first frame, then stays for the seconds it returns."""

    def __init__(self, st: CombatState, start) -> None:
        super().__init__(st)
        self.start = start
        self.t0 = None
        self.duration = 0.0

    def tick(self, now: float) -> None:
        if self.t0 is None:
            self.t0 = now
            self.duration = self.start(now) or 0.0
        if now - self.t0 >= self.duration:
            self.done = True


class ChooseView(_ArenaView):
    """Arrow keys use ButtonGroup's own navigation: it prefers buttons in the same row
    or column, so Right from Heal goes to Focus, and Down from either goes to Run."""

    choosing = True

    def on_event(self, ev) -> None:
        group = self.st.group
        if group is None:
            return
        label = group.on_event(ev)
        if label is not None and label in _BY_LABEL:
            self.result = _BY_LABEL[label]
            self.done = True


class _OpenCombat:
    """The combat box as the open overlay: drawn by the UI between combat calls."""

    def __init__(self, st: CombatState) -> None:
        self.st = st

    def draw(self, term, rect, now: float) -> None:
        draw_combat(term, rect, now, self.st, choosing=False)


class EndView(View):
    """win/fled: an empty box with the message, then the box fades out (set_dim steps)."""

    uses_dim = True

    def __init__(self, st: CombatState, message: str) -> None:
        self.st = st
        self.message = message or ""
        self.done = False
        self.result = None
        self.hold = max(END_HOLD, min(END_HOLD_MAX, len(self.message) * END_HOLD_PER_CHAR))
        self.t0 = None
        self.fade_t0 = None
        self.dim_rect = None

    def tick(self, now: float) -> None:
        if self.t0 is None:
            self.t0 = now
        if self.fade_t0 is None and now - self.t0 >= self.hold:
            self.fade_t0 = now
        if self.fade_t0 is not None and now - self.fade_t0 >= FADE_SECONDS:
            self.done = True

    def fade_factor(self, now: float) -> tuple[bool, float]:
        """(box still drawn, dim factor). First half: box fades to black; second: art fades in."""
        if self.fade_t0 is None:
            return True, 1.0
        k = min(FADE_STEPS, int((now - self.fade_t0) / FADE_SECONDS * FADE_STEPS))
        half = FADE_STEPS // 2
        if k < half:
            return True, 1.0 - k / half
        return False, (k - half) / half

    def draw(self, term, rect, now: float) -> None:
        if self.dim_rect is not None and self.dim_rect != rect:
            term.set_dim(self.dim_rect, 1.0)     # window was resized mid-fade
        self.dim_rect = rect
        box, factor = self.fade_factor(now)
        if box:
            draw_box(term, rect, title=self.st.title())
            inner = rect.inset(3, 1)
            lines = wrap_text(self.message, inner.w)[: inner.h]
            top = inner.y + max(0, (inner.h - len(lines)) // 2)
            for i, line in enumerate(lines):
                draw_text_centered(term, inner, top + i, line, TEXT)
        term.set_dim(rect, factor)

    def on_event(self, ev) -> None:
        if self.fade_t0 is not None:
            return
        if (isinstance(ev, Key) and ev.name in ("enter", "space")) or \
                (isinstance(ev, Mouse) and ev.kind == "down"):
            self.hold = 0.0


# ---------------------------------------------------------------------------------------
#                                 Public API (T4 calls these)
# ---------------------------------------------------------------------------------------
def begin(ui, enemy, enemy_hp, enemy_max, player_hp, player_max) -> None:
    from ui import menus

    global _state
    _state = CombatState(enemy, enemy_hp, enemy_max, player_hp, player_max)
    _state.active = True
    _state.scene = getattr(getattr(ui, "scene_pane", None), "scene", None)
    st = _state
    menus.set_open(ui, _OpenCombat(st))      # stays drawn between combat calls

    def start(now):
        for s in (st.player, st.foe):
            s.bar = Tween(0.0, s.hp, BEGIN_SECONDS, now)
        return BEGIN_SECONDS

    ui.run(TimedView(st, start))


def choose(ui, can_run) -> str:
    st = _state
    st.can_run = bool(can_run)
    if st.group is not None:
        st.group.chosen = None
        st.group.pressed = None
    return ui.run(ChooseView(st))


def event(ui, who, kind, amount=0, hp=None) -> None:
    st = _state
    side = st.side(who)
    ui.run(TimedView(st, lambda now: side.apply(kind, amount, hp, now)))


def end(ui, result, message="") -> None:
    """lose: returns at once and leaves the box up; death() blacks out the right half
    and then drops it. win/fled: the message, then the box fades away."""
    from ui import menus

    st = _state
    st.active = False
    if result == "lose":
        return
    view = EndView(st, message)
    try:
        ui.run(view)
    finally:
        if view.dim_rect is not None:
            ui.term.set_dim(view.dim_rect, 1.0)
        if isinstance(menus.open_view(ui), _OpenCombat):
            menus.set_open(ui, None)
