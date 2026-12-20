"""Combat view (T7): an animated combat box in the overlay.

Top part of the box: the arena. A ground line with "@" on the left and the
enemy's first letter (uppercase) on the right, each with an HP bar above it.
Bottom part: Attack / Block / Heal / Focus as a 2x2 grid and a smaller Run
button centered below. The box's bottom lines show the hovered button's help
text, wrapped onto up to 3 rows; the rows are kept for the longest help text, so
the buttons don't move while hovering. The arena's normal spacing (names, bars, a
blank row, symbols, ground: ARENA_FULL rows) comes before the gaps between the
buttons: on a short box Run becomes a one-row button and the gaps go first, so
the top part keeps its spacing (B3-CC-F). Only when even that doesn't fit (e.g.
a 46x16 box with 2-3 help rows) does the arena shrink.

Help text and stats (T10): the help text is
game.mechanics.format_combat_help(game.mechanics.combat_stats(state)), exactly
"Attack - deal damage [8]", "Block - block damage [2]", "Heal - recover health
[5]", "Focus - increase damage for one turn [+5]" (HELP_TEMPLATES). While the player
is focused (focus_on until focus_off), Attack includes the pending focus ("[13]"
with a Magic Spear). The bracketed number is drawn in VALUE_COLORS: Attack BAD,
Block BLOCK, Heal GOOD, Focus FOCUS (T10b).
live_stats() gives those numbers; the status box's "Combat stats" panel
(ui.scene_pane) shows the same ones through panel_stats(). Both T9 functions are
imported when used; until T9 is merged, stats come from state.snapshot()
(fallback_stats) and HELP_TEMPLATES are formatted here (both stand-ins).
The ground is "▔" in the scene's ground color (art.scenes.ground_style).

Called by TerminalUI (T4) with the ui object described in T4 requirement 6;
ui.run(view) and ui.term are used here, and ui.scene_pane.scene if present.
Between calls the combat box is the open overlay (ui.menus.set_open), so the
UI keeps drawing it when it redraws in between (e.g. ui.log).

    begin(ui, enemy, enemy_hp, enemy_max, player_hp, player_max, enemy_info=None)
    choose(ui, can_run) -> "attack" | "block" | "heal" | "focus" | "run"
    event(ui, who, kind, amount, hp, info=None)   returns after its animation
    end(ui, result, message)               win/fled: message, then fade out; lose: returns at once
    enemy_panel() -> dict | None           the enemy half of the status box's panel (T12)
    reset()                                forget the fight (TimeUp ended it)

T12 (Step 5):
  - "miss" (who = the target): the attacker slides over as for a hit, and a dim "miss"
    appears by the target instead of a number. No flash, no HP change.
  - "temperament" (who = "enemy", info = the new temperament): the enemy panel shows it,
    highlighted for a moment. No animation in the box.
  - enemy_info = {"temperament", "attack", "armor", "heal"} (T11). Without it the numbers
    come from game.mechanics.ENEMIES[enemy] when that has the enemy.
  - the enemy's focus_on amount is its stacked total; focus_off clears it. block_on's
    amount is its block; Block shows in the panel only while it is up.
  - "streak" (T12b; who = "enemy", info = "attack" | "block" | "heal", amount = the value
    the enemy's next action of that type would have): the panel shows that value in the
    Attack / Heal row (and Block while it is up), with a ▲ while it is above the base
    value: enemy_info's attack / heal (or game.mechanics.ENEMIES'); for Block,
    enemy_info["block"] if given, else the fight's first block_on amount. Only a kind
    that has had a streak event can show a ▲. Back at the base value the ▲ goes. No
    animation in the box.

T12c:
  - The player's HP bar always spans the true max (state.snapshot()["max_hp"], 20, or
    player_max if larger) and its numbers read "17/20". While hunger caps HP
    (snapshot hp_cap below max_hp) the bar's rightmost cells for the capped part are
    CAP_COLOR (dark grey), and HP never shows above the cap. player_panel() gives the
    status box's HP row for the player's half of the combat panel.
  - The boss (enemy_info["boss"] True): its HP bar's color is its temperament's
    (scene_pane.BOSS_PHASE_COLORS: Strong Willed FOCUS, Defensive BLOCK, Serene GOOD,
    Aggressive BAD) instead of the 20% rule, and follows every "temperament" event.
    Other enemies keep the 20% rule.

Extended: the enemy's HP bar is mirrored. It fills from the right and drains toward the
right, while the player's drains toward the left, as before.

All combat state lives in the module-level `_state`, reset by begin(). Every
animation is stored with its start time, so whichever view is running (choose,
event, end) keeps drawing it: a floating "-2" that outlasts its event keeps
fading while the buttons are waiting for the next choice.

Attack slide (T10c): on a "damage" or "blocked" event the attacker (the side other
than `who`) slides toward the opponent, SLIDE_OUT out to where the opponent's HP bar
starts, then SLIDE_BACK back; the flash, the "-X" / "blocked" and the HP change land
on the target when it gets there, so the event still takes about 0.7 s.

Pure helpers (tested without a terminal): fmt_num, bar_color, bar_cells,
enemy_symbol, compute_layout, Side.apply / Side.color, fallback_stats, help_texts,
slide_fraction.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from art.scenes import ground_style
from ui.layout import Rect
from ui.loop import Key, Mouse, Tween, View
from ui.scene_pane import BOSS_PHASE_COLORS, VALUE_COLORS
from ui.term import BAD, BLACK, BLOCK, BOX_BORDER, DIM, FOCUS, GOOD, TEXT
from ui.widgets import (Button, ButtonGroup, draw_box, draw_text_centered, draw_tooltip,
                        tooltip_lines, tooltip_width, wrap_text)

# ---- timings (seconds) -----------------------------------------------------------------
FLASH_SECONDS = 0.4          # damage / heal flash on the symbol
FLOAT_IN, FLOAT_HOLD, FLOAT_OUT = 0.15, 0.35, 0.2   # floating "+X" / "-X" (~0.7 s)
BAR_SECONDS = 0.4            # HP bar animation
EVENT_SECONDS = 0.55         # damage / heal / blocked: event() returns after this
SLIDE_OUT = 0.15             # attack slide (T10c): the attacker's symbol slides toward the
SLIDE_BACK = 0.15            # opponent, the hit lands there, then it slides back
STATE_SECONDS = 0.3          # block_on/off, focus_on/off: just the color change
BEGIN_SECONDS = 0.45         # bars fill up when the fight starts
END_HOLD = 1.2               # win/fled message stays at least this long (or until Enter/click)
END_HOLD_PER_CHAR = 0.025    # ...longer messages stay a little longer (capped at END_HOLD_MAX)
END_HOLD_MAX = 4.0
FADE_SECONDS = 0.6           # box fades to black, then the art fades back in
FADE_STEPS = 8

LOW_HP_FRACTION = 0.2        # bar is BAD at 20% of max or less
CAP_COLOR = (62, 62, 62)     # the capped part of the player's HP bar (T12c), dark grey
RUN_DISABLED = "You can't run from this fight"
BLOCK_DISABLED = "Reckless: you never block"      # Extended: the Reckless perk
HINT = "1-5, arrows + Enter, or click"
GROUND_CHAR = "▔"
MAX_TIP_LINES = 3

MISS_TEXT = "miss"
TEMPERAMENT_SECONDS = 0.3    # a temperament change: just the panel highlight
STREAK_SECONDS = 0.3         # a streak change (T12b): just the panel numbers
STREAK_KINDS = ("attack", "block", "heal")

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


def capped_cells(cap: float | None, max_hp: float, width: int) -> int:
    """How many of the bar's rightmost cells stand for HP above the cap (T12c): none
    without a cap, at least one while the cap is below max."""
    if cap is None or width <= 0 or max_hp <= 0 or cap >= max_hp:
        return 0
    return max(1, min(width, width - round(max(0.0, cap) / max_hp * width)))


def boss_bar_color(temperament):
    """The boss's HP bar color for its temperament (T12c), or None if it has none."""
    return BOSS_PHASE_COLORS.get(temperament) if temperament else None


def cap_of(snap: dict) -> tuple:
    """(hp_cap, cap_reason) from a snapshot; (None, None) before T11 (no hp_cap)."""
    return snap.get("hp_cap"), snap.get("cap_reason")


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
ARENA_FULL = 6                  # normal spacing: blank, names, bars, blank, symbols, ground
BUTTON_H = 3
COMPACT_RUN_H = 1               # Run as a one-row button when the box is short


def tip_lines_for(width: int, texts=None) -> int:
    """Rows the help line needs in a box this wide: the longest help text wrapped (1-3).
    texts: the help texts that can show (default: those of the current fight)."""
    if texts is None:
        texts = all_help_texts(_state)
    return tooltip_lines(list(texts), tooltip_width(width), MAX_TIP_LINES)


def compute_layout(box: Rect, tip_lines: int = 1) -> CombatLayout:
    """Where everything goes inside the combat box (works for the 46x16 minimum and up).

    tip_lines rows at the bottom are kept for the help text. The rows above them are
    filled in this order (B3-CC-F):
      1. the 2x2 grid (3 rows per button row);
      2. the arena, up to ARENA_FULL rows (names row and normal spacing);
      3. Run at full height, or one row when full height would push the arena
         below ARENA_FULL;
      4. one-row gaps: between the grid rows, then before Run, then after Run;
      5. anything left over: the arena grows (up to half the rows), and the buttons
         are centered in the rest.
    When even the compact layout doesn't fit, the arena gets what is left (fewer than
    ARENA_FULL rows, no names row)."""
    x, y, w, h = box.x, box.y, box.w, box.h
    tip_lines = max(1, tip_lines)
    tooltip_y = y + h - 1 - tip_lines
    avail = max(0, h - 2 - tip_lines)           # rows y+1 .. tooltip_y-1
    run_h = BUTTON_H if avail >= 3 * BUTTON_H + ARENA_FULL else COMPACT_RUN_H
    need = 2 * BUTTON_H + run_h
    spare = max(0, avail - need - ARENA_FULL)
    gap_grid = 1 if spare >= 1 else 0           # between the two grid rows
    gap_run = 1 if spare >= 2 else 0            # between the grid and Run
    gap_tail = 1 if spare >= 3 else 0           # between Run and the help line
    buttons_h = need + gap_grid + gap_run + gap_tail
    arena_h = max(1, min(avail - buttons_h, max(ARENA_FULL, avail // 2)))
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


def layout_for(box: Rect, st: "CombatState | None" = None) -> CombatLayout:
    """compute_layout with as many help rows as this box's width needs. The rows are
    counted for every help text the fight can show (focused or not), so the buttons
    never move during a fight."""
    return compute_layout(box, tip_lines_for(box.w, all_help_texts(st or _state)))


# ---------------------------------------------------------------------------------------
#                              Combat stats and help text (T10)
# ---------------------------------------------------------------------------------------
STAT_KEYS = ("attack", "block", "heal", "focus", "armor")
DEFAULT_STATS = {"attack": 0.5, "block": 2, "heal": 2, "focus": 2, "armor": 0,
                 "gear": [{"slot": "Weapon", "name": "None", "effect": "0.5 attack"}]}


def fallback_stats(snap: dict) -> dict:
    """A stand-in for game.mechanics.combat_stats (T9) built from state.snapshot(),
    with the rules fight() used in 2022. Only used while combat_stats is missing."""
    items = tuple(snap.get("items") or ())
    weapon, armor_name = snap.get("weapon"), snap.get("armor_name")
    attack = float(snap.get("attack", 0.5)) if weapon else 0.5
    armor = float(snap.get("armor", 0))
    block = 2 + (3 if "Shield" in items else 0)
    heal = 5 if armor_name == "Magic Tunic" else 2
    focus = 5 if weapon == "Magic Spear" else 2
    w_effect = f"{fmt_num(attack)} attack" + (f", +{fmt_num(focus)} focus" if focus != 2 else "")
    gear = [{"slot": "Weapon", "name": weapon or "None", "effect": w_effect}]
    if armor_name:
        a_effect = f"{fmt_num(armor)} armor" + (f", heal {fmt_num(heal)}" if heal != 2 else "")
        gear.append({"slot": "Armor", "name": armor_name, "effect": a_effect})
    if "Shield" in items:
        gear.append({"slot": "Shield", "name": "Shield", "effect": "+3 block"})
    return {"attack": attack, "block": block, "heal": heal, "focus": focus, "armor": armor,
            "gear": gear}


def stats_for(state) -> dict:
    """game.mechanics.combat_stats(state) (T9), or fallback_stats until it exists."""
    if state is None:
        return dict(DEFAULT_STATS)
    try:
        from game.mechanics import combat_stats
    except ImportError:
        return fallback_stats(state.snapshot())
    return combat_stats(state)


class _Nums(dict):
    """str.format_map helper: numbers shown with fmt_num; unknown keys stay as written."""

    def __missing__(self, key):
        return "{" + key + "}"


# The hover text (T10b): exactly these, with the player's current numbers. T9's
# format_combat_help produces the same strings; these are used until it exists.
HELP_TEMPLATES = {
    "attack": "Attack - deal damage [{attack}]",
    "block": "Block - block damage [{block}]",
    "heal": "Heal - recover health [{heal}]",
    "focus": "Focus - increase damage for one turn [+{focus}]",
    "run": "Run - try to escape the battle",
}
# Colors of the bracketed numbers: VALUE_COLORS (ui.scene_pane), shared with the
# Combat stats panel. Attack BAD, Block BLOCK, Heal GOOD, Focus FOCUS.


def help_texts(stats: dict) -> dict:
    """action -> hover text: game.mechanics.format_combat_help(stats) (T9). Until it
    exists, HELP_TEMPLATES formatted here (numbers without ".0")."""
    try:
        from game.mechanics import format_combat_help
    except ImportError:
        nums = _Nums({k: fmt_num(v) for k, v in stats.items()
                      if isinstance(v, (int, float)) and not isinstance(v, bool)})
        return {k: v.format_map(nums) for k, v in HELP_TEMPLATES.items()}
    return format_combat_help(stats)


def help_segments(action: str, text: str) -> list:
    """A hover text as draw_tooltip segments: the number in the last [...] in its
    VALUE_COLORS color (Focus's "+" included), everything else in the default color."""
    color = VALUE_COLORS.get(action)
    if not text or color is None:
        return [(text or "", None)]
    i, j = text.rfind("["), text.rfind("]")
    if i < 0 or j < i + 1:
        return [(text, None)]
    return [(text[: i + 1], None), (text[i + 1: j], color), (text[j:], None)]


def _hovered_action(group) -> str | None:
    """Which action's help shows (the same button ButtonGroup.hovered_tooltip picks)."""
    for i in (group.hover, group.focus):
        if i is not None and group.buttons[i].tooltip:
            return ACTIONS[i] if i < len(ACTIONS) else None
    return None


def _base_stats(st: "CombatState") -> dict:
    return dict(st.stats_fn()) if st.stats_fn is not None else dict(DEFAULT_STATS)


def is_focused(st: "CombatState | None" = None) -> bool:
    st = st or _state
    return "focus" in st.player.modes


def live_stats(st: "CombatState | None" = None) -> dict:
    """The fight's stats right now: combat_stats, with Attack including the pending
    focus while the player is focused (between focus_on and focus_off)."""
    st = st or _state
    stats = _base_stats(st)
    if is_focused(st):
        extra = st.player.focus_amount or stats.get("focus", 0)
        stats["attack"] = stats.get("attack", 0) + extra
    return stats


def panel_stats(state=None) -> dict:
    """What the status box's Combat stats panel shows: live_stats() plus
    "focused": bool. Before begin() (no fight running) it comes from `state`."""
    if _state.active or state is None:
        stats = live_stats(_state)
        stats["focused"] = is_focused(_state)
    else:
        stats = stats_for(state)
        stats["focused"] = False
    return stats


def all_help_texts(st: "CombatState") -> list:
    """Every help text the fight can show, focused or not (sizes the help rows)."""
    base = _base_stats(st)
    texts = list(help_texts(base).values())
    focused = dict(base)
    focused["attack"] = base.get("attack", 0) + (st.player.focus_amount or base.get("focus", 0))
    texts.append(help_texts(focused).get("attack", ""))
    return texts + [RUN_DISABLED, BLOCK_DISABLED, HINT]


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
    focus_amount: float = 0                     # from the last focus_on event
    block_amount: float = 0                     # from the last block_on event (T12)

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

    def hp_at(self, now: float) -> float:
        """The HP the numbers show: the old value until a delayed hit lands (T10c)."""
        if self.bar is not None and now < self.bar.t0:
            return self.bar.start
        return self.hp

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
        if kind == "miss":                    # T12: no flash, no HP change
            self.floats.append(Float(MISS_TEXT, DIM, now))
            return EVENT_SECONDS
        if kind in ("block_on", "focus_on"):
            mode = kind[:-3]
            if mode == "focus":
                self.focus_amount = amount or 0
            else:
                self.block_amount = amount or 0
            if mode in self.modes:
                self.modes.remove(mode)
            self.modes.append(mode)
            return STATE_SECONDS
        if kind in ("block_off", "focus_off"):
            mode = kind[:-4]
            if mode in self.modes:
                self.modes.remove(mode)
            if mode == "block":
                self.block_amount = 0
            return STATE_SECONDS
        return 0.0


def enemy_numbers(name: str, info: dict | None) -> dict:
    """{"temperament", "attack", "armor", "heal", "block"} for the enemy panel: enemy_info
    (T11) as given, else what game.mechanics.ENEMIES has for this enemy (no temperament).
    "block" is only the base for a Block streak (T12b): enemy_info's if it has one, else
    None (the table's block is the opening block, not what a block action gives)."""
    if info:
        out = {k: info.get(k) for k in ("temperament", "attack", "armor", "heal", "block")}
        out["boss"] = bool(info.get("boss"))       # T12c
        return out
    try:
        from game.mechanics import ENEMIES
        e = ENEMIES.get(name)
    except ImportError:
        e = None
    if e is None:
        return {"temperament": None, "attack": None, "armor": None, "heal": None, "block": None,
                "boss": False}
    return {"temperament": None, "attack": getattr(e, "atk", None),
            "armor": getattr(e, "armor", None), "heal": getattr(e, "heal", None), "block": None,
            "boss": False}


class CombatState:
    def __init__(self, enemy: str = "", enemy_hp: float = 0, enemy_max: float = 0,
                 player_hp: float = 0, player_max: float = 0, enemy_info: dict | None = None) -> None:
        self.enemy = enemy or ""
        self.info = enemy_numbers(self.enemy, enemy_info)   # T12: the enemy panel
        self.temperament_at: float | None = None            # when it last changed
        self.streak: dict = {}                              # T12b: kind -> next action's value
        self.first_block: float | None = None               # the first block_on amount (a base)
        self.player = Side("@", float(player_hp), float(player_max))
        self.foe = Side(enemy_symbol(enemy), float(enemy_hp), float(enemy_max))
        self.group: ButtonGroup | None = None
        self.can_run = True
        self.can_block = True                     # False with the Reckless perk
        self.active = False
        self.scene: str | None = None            # ground color
        self.stats_fn = None                      # () -> combat_stats dict (T10)
        self.cap_fn = None                        # () -> (hp_cap, cap_reason) (T12c)
        self.slide: tuple[str, float] | None = None   # (attacker "player" | "enemy", start)

    def side(self, who: str) -> Side:
        return self.player if who == "player" else self.foe

    def title(self) -> str:
        return self.enemy[:1].upper() + self.enemy[1:] if self.enemy else "???"

    def ensure_group(self, lay: CombatLayout) -> ButtonGroup:
        """One ButtonGroup for the whole fight, so hover and keyboard focus carry over."""
        texts = help_texts(live_stats(self))
        if self.group is None:
            buttons = [Button(LABELS[a], lay.buttons[a]) for a in ACTIONS]
            self.group = ButtonGroup(buttons)
        for a, b in zip(ACTIONS, self.group.buttons):
            b.rect = lay.buttons[a]
            b.tooltip = texts.get(a)
        run = self.group.buttons[ACTIONS.index("run")]
        run.disabled = not self.can_run
        run.tooltip = RUN_DISABLED if run.disabled else texts.get("run")
        if run.disabled and self.group.focus == ACTIONS.index("run"):
            self.group.focus = None
        block = self.group.buttons[ACTIONS.index("block")]
        block.disabled = not self.can_block
        if block.disabled:
            block.tooltip = BLOCK_DISABLED
            if self.group.focus == ACTIONS.index("block"):
                self.group.focus = None
        return self.group


_state = CombatState()


def enemy_panel(st: "CombatState | None" = None, now: float | None = None) -> dict | None:
    """What the enemy half of the status box shows (T12), or None before the first fight
    (after a fight it keeps showing that fight's last numbers, e.g. while end() fades):
    name, temperament (+ temperament_at), hp (the value the numbers show, so it changes
    when the hit lands), max_hp, attack, armor, heal, focus (stacked total, 0 when not
    focused), block (None unless it is up)."""
    st = st or _state
    if not st.enemy:
        return None
    foe = st.foe
    hp = foe.hp_at(now) if now is not None else foe.hp
    out = {
        "name": st.enemy, "boss": bool(st.info.get("boss")),
        "temperament": st.info.get("temperament"),
        "temperament_at": st.temperament_at,
        "hp": hp, "max_hp": foe.max_hp,
        "attack": st.info.get("attack"), "armor": st.info.get("armor"),
        "heal": st.info.get("heal"),
        "focus": foe.focus_amount if "focus" in foe.modes else 0,
        "block": foe.block_amount if "block" in foe.modes else None,
    }
    # T12b: streaks. "<kind>_up" is True while the shown value is above the base.
    for kind in STREAK_KINDS:
        base = st.info.get(kind)
        if kind == "block" and base is None:
            base = st.first_block
        if kind in st.streak and (kind != "block" or out["block"] is not None):
            out[kind] = st.streak[kind]
        value = out.get(kind)
        out[kind + "_up"] = (kind in st.streak and value is not None and base is not None
                             and value > base)
    return out


def player_cap(st: "CombatState | None" = None) -> tuple:
    """(cap, reason) for the player's HP right now (T12c): the state's hp_cap and
    cap_reason, read live (hunger can rise during a fight); cap None when not below max."""
    st = st or _state
    cap, reason = cap_of({}) if st.cap_fn is None else st.cap_fn()
    if cap is not None and cap >= st.player.max_hp:
        cap = None
    return cap, reason


def player_panel(st: "CombatState | None" = None, now: float | None = None) -> dict | None:
    """The player's HP row in the combat panel (T12c): {"hp", "max_hp", "hp_cap",
    "cap_reason"} for scene_pane.hp_pieces ("HP 17/20 -3 [Hungry]"), hp as the numbers
    show it (never above the cap). None before the first fight."""
    st = st or _state
    if not st.enemy:
        return None
    side = st.player
    cap, reason = player_cap(st)
    hp = side.hp_at(now) if now is not None else side.hp
    if cap is not None:
        hp = min(hp, cap)
    return {"hp": hp, "max_hp": side.max_hp,
            "hp_cap": cap if cap is not None else side.max_hp, "cap_reason": reason}


def reset() -> None:
    """Forget the running fight (TerminalUI calls this when TimeUp ends it)."""
    _state.active = False
    _state.slide = None


# ---------------------------------------------------------------------------------------
#                                       Drawing
# ---------------------------------------------------------------------------------------
def _draw_bar(term, x: int, y: int, width: int, side: Side, now: float,
              cap: float | None = None, color=None, mirrored: bool = False) -> None:
    """An HP bar and its "hp/max" numbers. cap (T12c): the rightmost capped_cells are
    CAP_COLOR and HP shows no higher than the cap. color: instead of the 20% rule.
    mirrored (the enemy's bar): filled from the right, so it drains toward the right."""
    hp, shown = side.hp_at(now), side.shown_hp(now)
    capped = capped_cells(cap, side.max_hp, width)
    if capped:
        hp, shown = min(hp, cap), min(shown, cap)
    filled = min(bar_cells(shown, side.max_hp, width), width - capped)
    color = color or bar_color(hp, side.max_hp)
    if mirrored:
        empty = width - filled - capped
        term.put(x, y, "░" * empty, DIM, BLACK)
        term.put(x + empty, y, "█" * filled, color, BLACK)
    else:
        term.put(x, y, "█" * filled, color, BLACK)
        term.put(x + filled, y, "░" * (width - filled - capped), DIM, BLACK)
    if capped:
        term.put(x + width - capped, y, "█" * capped, CAP_COLOR, BLACK)
    term.put(x + width + 1, y, f"{fmt_num(hp)}/{fmt_num(side.max_hp)}", TEXT, BLACK)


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


def slide_fraction(st: "CombatState", who: str, now: float) -> float:
    """How far `who`'s symbol is along its attack slide: 0 at home, 1 at the far point
    (reached SLIDE_OUT after the start, quick at first), back to 0 SLIDE_BACK later."""
    if st.slide is None or st.slide[0] != who:
        return 0.0
    t = now - st.slide[1]
    if t < 0 or t >= SLIDE_OUT + SLIDE_BACK:
        return 0.0
    if t < SLIDE_OUT:
        u = t / SLIDE_OUT
        return 1 - (1 - u) ** 2
    return 1 - (t - SLIDE_OUT) / SLIDE_BACK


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
        _draw_bar(term, px, lay.bar_y, bar_w, st.player, now, cap=player_cap(st)[0])
        foe_color = boss_bar_color(st.info.get("temperament")) if st.info.get("boss") else None
        _draw_bar(term, ex, lay.bar_y, bar_w, st.foe, now, color=foe_color, mirrored=True)
    if lay.label_y is not None and lay.label_y >= a.y:
        term.put(px, lay.label_y, "You", DIM, BLACK)
        name = st.title()[: bar_w + 1 + num_w]
        term.put(ex, lay.label_y, name, DIM, BLACK)
    if lay.symbol_y >= a.y:
        # attack slide (T10c): to where the opponent's HP bar starts (the player to the
        # enemy bar's left end; the enemy the same distance the other way), and back
        reach = max(0, ex - p_sym)
        p_x = p_sym + round(reach * slide_fraction(st, "player", now))
        e_x = e_sym - round(reach * slide_fraction(st, "enemy", now))
        term.put(p_x, lay.symbol_y, "@", st.player.color(now), BLACK, bold=True)
        term.put(e_x, lay.symbol_y, st.foe.symbol, st.foe.color(now), BLACK, bold=True)
        _draw_floats(term, st.player, p_sym, lay.symbol_y, True, now)
        _draw_floats(term, st.foe, e_sym, lay.symbol_y, False, now)


def draw_combat(term, rect, now: float, st: CombatState | None = None, choosing: bool = False) -> CombatLayout:
    """The whole box: border, arena, buttons and the help line."""
    st = st or _state
    lay = layout_for(rect, st)
    draw_box(term, rect, title=st.title())
    draw_arena(term, lay, st, now)
    group = st.ensure_group(lay)
    group.draw(term)
    tip = group.hovered_tooltip() if (choosing or group.hover is not None) else None
    if tip:
        action = _hovered_action(group)
        off = action in ("run", "block") and group.buttons[ACTIONS.index(action)].disabled
        segs = [(tip, None)] if off else help_segments(action, tip)
        draw_tooltip(term, rect, segs, TEXT, lay.tooltip_lines)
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
def begin(ui, enemy, enemy_hp, enemy_max, player_hp, player_max, enemy_info=None) -> None:
    from ui import menus

    global _state
    state = getattr(ui, "state", None)
    snap = {}
    if state is not None and hasattr(state, "snapshot"):
        snap = state.snapshot()
    # T12c: the bar spans the true max (20), whatever cap player_max may carry
    top = max(float(player_max or 0), float(snap.get("max_hp") or 0))
    _state = CombatState(enemy, enemy_hp, enemy_max, player_hp, top, enemy_info)
    _state.active = True
    _state.scene = getattr(getattr(ui, "scene_pane", None), "scene", None)
    if state is not None:
        _state.stats_fn = lambda: stats_for(state)
        if hasattr(state, "snapshot"):
            _state.cap_fn = lambda: cap_of(state.snapshot())
    st = _state
    menus.set_open(ui, _OpenCombat(st))      # stays drawn between combat calls

    def start(now):
        for s in (st.player, st.foe):
            s.bar = Tween(0.0, s.hp, BEGIN_SECONDS, now)
        return BEGIN_SECONDS

    ui.run(TimedView(st, start))


def choose(ui, can_run, can_block=True) -> str:
    st = _state
    st.can_run = bool(can_run)
    st.can_block = bool(can_block)
    if st.group is not None:
        st.group.chosen = None
        st.group.pressed = None
    return ui.run(ChooseView(st))


def event(ui, who, kind, amount=0, hp=None, info=None) -> None:
    """damage / blocked / miss (T10c, T12): the attacker (the other side) slides over
    first; the flash, the "-X", "blocked" or "miss" and the HP change land when it
    gets there. temperament (T12): the enemy panel shows `info`."""
    st = _state
    side = st.side(who)
    if who == "enemy" and kind == "block_on" and st.first_block is None:
        st.first_block = amount or 0             # a base for the Block streak (T12b)
    if kind == "streak":
        def start(now):
            if who == "enemy" and info in STREAK_KINDS:
                st.streak[info] = amount
            return STREAK_SECONDS
        ui.run(TimedView(st, start))
        return
    if kind == "temperament":
        def start(now):
            st.info["temperament"] = info
            st.temperament_at = now
            return TEMPERAMENT_SECONDS
        ui.run(TimedView(st, start))
        return
    if kind in ("damage", "blocked", "miss"):
        attacker = "enemy" if who == "player" else "player"

        def start(now):
            st.slide = (attacker, now)
            return SLIDE_OUT + side.apply(kind, amount, hp, now + SLIDE_OUT)
    else:
        def start(now):
            return side.apply(kind, amount, hp, now)
    ui.run(TimedView(st, start))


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
