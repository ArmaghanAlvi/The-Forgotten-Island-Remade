# UX overhaul: shared contract

Every ticket builds against this file, so tickets running in parallel fit together without seeing each other's code. Names and signatures here are binding. Internals are up to each ticket.

## 1. Environment

- Python 3.12, standard library only. Must work on Linux (the Fly.io server) and on macOS (local testing).
- Target terminal: xterm.js inside ttyd (`TERM=xterm-256color`). It supports 24-bit color, SGR mouse reporting (`?1006`) and any-motion tracking (`?1003`, needed for hover).
- The game folder is read-only when deployed. Never write files.
- `server/launch.py` runs `python3 -W ignore::SyntaxWarning main.py` from inside `collab-version/`, with a 1-hour `SIGALRM`.
- Env vars:
  - `FI_UI=tui|plain` picks the UI. The default is `tui` (since T8). Without `FI_UI`, if stdin or stdout is not a terminal (input piped in by a script), the plain UI is used, since the terminal UI needs a real terminal.
  - `FI_SEED=<int>` seeds `random`, so tests are repeatable.
  - `FI_TEST_FAST=1` (tests only, T8): every wait is 0. In TerminalUI the clock jumps ahead on every read, so waits and animations finish at once, and `hunt()` returns `FI_TEST_HUNT` (default `"hit"`) without a real-time round. In PlainUI no call sleeps.

## 2. Files (owner ticket in brackets)

```
collab-version/
  main.py               [T1] title screen (looks exactly as today), then game.flow.run(ui)
  game/__init__.py      [T1]
  game/state.py         [T1] GameState dataclass, snapshot(), status words, new_day()
  game/flow.py          [T1] top-level loop, no recursion: day -> story -> outcome -> restart/ending
  game/story.py         [T1] intro, shared opening, branch 1, branch 2
  game/mechanics.py     [T1] rules: rest, hunt roll, resources/crafting, combat rules. Never prints.
  game/endings.py       [T1]
  game/ui_api.py        [T1] GameUI abstract base class (section 3)
  ui/__init__.py        [T2]
  ui/plain.py           [T1] PlainUI(GameUI): print/input version, plus ScriptedUI for tests
  ui/term.py            [T2] Terminal: raw mode, alt screen, cell buffer, diff flush, colors, input parsing, restore
  ui/loop.py            [T2] Clock, events, run_view(), tweens
  ui/layout.py          [T2] Layout geometry (section 5)
  ui/widgets.py         [T2] Box, Button, ButtonGroup, draw helpers
  ui/tui.py             [T4] TerminalUI(GameUI): panes, frame loop, delegates to the views below
  ui/story_pane.py      [T4]
  ui/scene_pane.py      [T4] art + status box + inventory popup + flashes + freeze
  ui/menus.py           [T5] overlay menus, story choices, notices, rest sequence
  ui/hunt_view.py       [T6]
  ui/combat_view.py     [T7]
  art/__init__.py       [T3]
  art/scenes.py         [T3] SCENES dict (section 8)
  tools/                demos/previews, never imported by the game (each ticket owns its own demo)
  tests/                unittest; each ticket owns tests named after its files
  tests/__init__.py     [T1] empty (any ticket may create it empty if it's missing)
```

- Tests run from the repo root with `python3 -m unittest discover -s collab-version/tests -t collab-version`, so they import `game`, `ui` and `art` as top-level packages.
- Scripts in `tools/` start with `sys.path.insert(0, str(Path(__file__).resolve().parent.parent))`, so `python3 tools/<name>.py` works from inside `collab-version/`.
- Package `__init__.py` files are empty unless the owner says otherwise.

## 3. GameUI: the only way game code talks to the screen

Game code (`game/*`) must never call `print`, `input`, `time.sleep` or `os.system`. It calls only these methods:

Time (T11): the game raises `game.state.TimeUp(reason)` (`.reason` is `"midnight"` or `"starved"`) whenever the day ends, from wherever it happens: story time, running, rest. TerminalUI also runs a **live clock** while the player is in control (menus, story choices, notices, the hunt and combat): `state.advance_minutes(1)` once per real second elapsed while an overlay view is running, never during story lines, dots, wait_continue, fades, rest, death, day_reset or the too-small pause, and never with `FI_TEST_FAST=1`. When `advance_minutes` returns a reason, TerminalUI ends the view cleanly and raises `TimeUp(reason)` out of that UI call. `game/flow.py` catches `TimeUp` anywhere in a day, even mid-fight or mid-menu: `"midnight"` → `day_reset(...)`, `"starved"` → `death()`, then the restart. PlainUI has no live clock. While an ending runs, `state.clock_paused` is True and `advance_minutes` does nothing.

```python
class GameUI(ABC):
    # lifecycle
    def start(self, state: "GameState") -> None: ...   # the UI keeps the state reference and reads state.snapshot()
    def stop(self) -> None: ...

    # story pane (left half)
    def story(self, text: str, delay: float) -> None: ...  # one story line. Auto: wait game.state.auto_wait(text, delay) (T9; section 9). Manual: wait for Enter/Space/click. No "(ENTER)" text. Step 4: one empty line follows each story line (PlainUI prints it; TerminalUI see sections 4-7).
    def timed_line(self, text: str, seconds: float) -> None: ...  # print, then wait exactly `seconds`, in both modes (insanity ending)
    def log(self, text: str) -> None: ...              # print at once, no wait (combat messages)
    def banner(self, block: str) -> None: ...          # multi-line ASCII banner, printed at once
    def clear_story(self) -> None: ...
    def dots(self, count: int = 3, seconds: float = 1.0) -> None: ...  # "." lines; each waits `seconds` (the original 1 s, NOT scaled by AUTO_SPEED, in both modes); keys pressed meanwhile are discarded
    def wait_continue(self, label: str = "Continue") -> None: ...  # waits for Enter/Space/click on a small Continue button

    # right half
    def set_scene(self, scene: str) -> None: ...       # a key of art.scenes.SCENES
    def choose(self, prompt: str, options: list[str], disabled: dict[str, str] | None = None) -> str: ...
        # story choice: the prompt goes to the story pane, the options are buttons in the overlay; the overlay closes after
    def menu(self, title: str, options: list[str], disabled: dict[str, str] | None = None,
             message: str | None = None) -> str: ...  # overlay menu that stays open; disabled maps option -> reason (shown on hover)
    def notice(self, text: str, button: str = "OK") -> None: ...  # message in the overlay with one button
    def close_menu(self, fade: bool = True) -> None: ...  # fade out whatever overlay box is open (menu, notice, hunt box after hunt_result) so only the art shows
    def rest(self, healed: float) -> None: ...         # right half fades to black, ~2 s, fades back, notice with the heal message
    def hunt(self, kind: str, animal: str, delay: float, window: tuple[float, float],
             sanity_miss: bool = False) -> str: ...
        # kind: "hunt" | "fish". Returns "hit" | "early" | "late" | "missed". The UI does the timing.
        # T11: the game rolls the sanity miss before calling (passed positionally). If the player's
        # timing would be a hit but sanity_miss is True, the UI plays the miss animation and returns
        # "missed"; the game then calls hunt_result("You...missed?") and the player doesn't eat.
    def hunt_result(self, text: str) -> None: ...      # result text in the hunt box, then Continue
    def combat_begin(self, enemy: str, enemy_hp: float, enemy_max: float,
                     player_hp: float, player_max: float,
                     enemy_info: dict | None = None) -> None: ...  # also freezes the status box (section 4)
        # T11: player_max is the player's current HP cap (hp_cap). The game always passes enemy_info
        # (positionally): {"temperament": str, "attack": float, "armor": float, "heal": float,
        #                 "block": float, "boss": bool}.
        # T11c: "block" is what the enemy's Block action gives before any streak buff (2): the Block
        # streak's base. "boss" is True only for the Guardian Beast; its "temperament" is its
        # current phase (section 9).
    def combat_choose(self, can_run: bool) -> str: ... # "attack" | "block" | "heal" | "focus" | "run"
    def combat_event(self, who: str, kind: str, amount: float = 0, hp: float | None = None,
                     info: str | None = None) -> None: ...
        # who: "player" | "enemy"; kind: "damage" | "heal" | "blocked" | "block_on" | "block_off" | "focus_on" | "focus_off"
        #   T11: | "miss" (who = the target of the missed attack; no damage, no HP change)
        #        | "temperament" (who="enemy", info= the new temperament; the boss's phase changes,
        #          T11c: in either direction, sent right after the damage or heal event that caused it)
        #   T11b: | "streak" (who="enemy", info= "attack" | "block" | "heal", amount= the value the enemy's
        #           next action of that type would have, its focus not included). Sent after the enemy's
        #           turn whenever that value changes, resets too. Nothing before the first change: the
        #           starting attack, block and heal are enemy_info's (section 9).
        # For who="enemy", focus_on's amount is the enemy's total stacked focus (T11).
        # hp: new HP after the event. Returns after the animation (~0.5 s).
    def combat_end(self, result: str, message: str = "") -> None: ...
        # result: "win" | "fled" | "lose". win/fled: clear the box, show the message, then fade the box out.
        # lose: no message (the game calls death() next). Always unfreezes the status box, which then flashes the changes.
    def death(self) -> None: ...                       # right half fades to black, holds, then returns; used for EVERY death (starvation too)
    def day_reset(self, end_time: str, start_time: str, date_text: str | None) -> None: ...
        # T9: the midnight (12:00 AM) restart only (deaths still use death()). The game always calls
        # day_reset("12:00 AM", "6:00 AM", date): date is "3/14/22", or None on the first loop of a
        # playthrough (no earlier death or restart), because the restart passage that follows
        # reveals the date. NOT abstract: the GameUI default calls self.death().
        # PlainUI prints "*the world cracks*", "12:00 AM ... 6:00 AM", then the date if not None.
        # TerminalUI (T10): the world cracks, the clock counts back hour by hour from end_time to
        # start_time, then the date appears if given.
    def ending_mode(self, on: bool) -> None: ...       # on: right half disappears, story pane goes full width
```

`AUTO_SPEED = 0.62` and `auto_wait()` live in `game/state.py`. Auto vs manual is `state.text_mode` ("auto" or "manual").

## 4. State snapshot and flash colors

`GameState.snapshot()` returns a fresh dict on every call:

```python
{
  "hp": float, "max_hp": 20, "hp_cap": int, "cap_reason": str | None, "hunger": int, "sanity": int,
  "attack": float, "armor": int, "weapon": str | None, "armor_name": str | None,
  "items": tuple[str, ...],
  "materials": {"sticks": int, "stone": int, "vines": int, "turtle_shell": int},
  "watch": str, "minutes": int, "day": int,
  "health_word": str, "hunger_word": str, "sanity_word": str,
}
```

T11 replaced `insanity` / `insanity_word` with `sanity` / `sanity_word` and added:
- `hp_cap`: the current HP maximum (20; 17 while Hungry; 14 while Starving). `max_hp` stays 20.
- `cap_reason`: `"Hungry"`, `"Starving"` or None (when the cap is 20).
- `minutes`: game minutes since 6:00 AM (0 to 1080). `watch` shows minutes, e.g. `"7:23 AM"`.
- `hunger_word`: Full / Satiated / Hungry / Starving. `sanity_word`: Sane / Fraying / Unstable / Fractured / Gone (`GameState.sanity_level()` gives the same word; T12's blotches use it).

When a value changes, its cell flashes for 1.2 s (0.8 s before T8), then goes back to normal:
- GOOD (green) when hp, hp_cap, attack, armor, sanity or a material count goes up, or when hunger goes down.
- BAD (red) when hp, hp_cap, attack, armor, sanity or a material count goes down, or when hunger goes up.
- Each word cell flashes with its number (health_word follows hp, sanity_word follows sanity, and so on).
- The Inventory button flashes green if any item was gained, otherwise red if any was lost. It does the same for weapon and armor changes, matching the attack/armor direction.
- watch, minutes, day and cap_reason are neutral and never flash.

While combat is running, the status box is frozen: it stops diffing and, since T10, shows the "Combat stats" panel instead of an empty black box (section 7). `combat_end` unfreezes it and diffs against the snapshot from before the fight, so the changes flash once.

## 5. Layout (ui/layout.py)

`Layout(cols, rows)` exposes `Rect(x, y, w, h)` attributes:
- `too_small`: True if cols < 120 or rows < 34. TerminalUI then shows only a centered message: "Please make the window larger (need 120×34, now C×R)". When the window is resized back, it continues where it was.
- `story`: left half, x from 1 to C//2 - 2, all rows, 1-col margin.
- `divider`: column C//2.
- `right`: C//2 + 1 to C - 1.
- `status`: the bottom 9 rows of `right`.
- `art`: `right` minus `status`.
- `overlay`: centered in `art`. Width is round(0.64 × art.w) but at least 46; height is round(0.62 × art.h) but at least 16. That covers about 40% of the art area, so the art still shows around it.
- `with_ending_mode(on)`: returns a layout where `story` takes the full width and `right`, `art`, `status` and `overlay` are None. TerminalUI then centers everything in the story pane (T10, section 7).
- Status box columns (T12): labels at `status.x + 2`, values 8 columns further. The right column (Attack, Armor, Watch, Day) starts at `status.x + max(36, status.w - 17)`, so the left column has room for the longest Health row's HP part (`HP 12.5/20 -6 [Starving]`, T12c) with two spaces to spare at 120 columns; the health word is dropped when the whole row doesn't fit (at 120 columns when HP has a decimal, or when Starving).
- Combat panel split (T12): during a fight the status box is two boxes that share their middle border column (`ui.scene_pane.split_rects`): the left is `(status.w + 1) // 2` wide. At 120×34 each half has 26 text columns and 7 rows.

## 6. Engine API (ui/term.py, ui/loop.py, ui/widgets.py)

```python
# ui/term.py
RGB = tuple[int, int, int]
TEXT=(220,220,220); DIM=(110,110,110); BLACK=(0,0,0); GOOD=(80,220,100); BAD=(235,70,70)
BLOCK=(80,150,255); FOCUS=(255,160,40); HOVER_BG=(50,55,80); BOX_BORDER=(170,170,170)
class Terminal:
    cols: int; rows: int
    # T8 extras: put(..., italic=False) draws italic text (SGR 3; xterm.js supports it).
    # put() removes every ANSI escape sequence from text first (ui.term.strip_escapes), so a raw
    # "[3m" can never show. A cell is (char, fg, bg, attrs), attrs = ATTR_BOLD (1) | ATTR_ITALIC (2).
    # requeue_resize(): the next read_events()/poll_resize() reports a Resize again (for code that
    # drains input). dims_snapshot() / restore_dims(d): save and put back the set_dim rects.
    def __enter__(self) / __exit__(...)   # raw mode, alt screen, hidden cursor, mouse on; ALWAYS restored (also on exceptions, SIGTERM, SIGHUP, SIGINT, SIGALRM)
    def clear(self, rect=None, bg=BLACK) -> None
    def put(self, x: int, y: int, text: str, fg: RGB = TEXT, bg: RGB | None = None, bold: bool = False) -> None  # clipped
    def fill(self, rect, ch=" ", fg=TEXT, bg=BLACK) -> None
    def set_dim(self, rect, factor: float) -> None  # 1.0 normal, 0.0 black; applied to fg and bg at flush (used for fades)
    def flush(self) -> None                          # sends only changed cells
    def read_events(self, timeout: float) -> list["Event"]

# ui/loop.py
@dataclass class Key:    name: str            # "enter" "space" "up" "down" "left" "right" "esc" "tab" "backspace" or one printable char
@dataclass class Mouse:  kind: str; x: int; y: int   # kind: "move" | "down" | "up" | "wheel_up" | "wheel_down"
@dataclass class Resize: cols: int; rows: int
class View:                      # every overlay screen (menus, hunt, combat) is a View
    done: bool = False
    result: object = None
    def draw(self, term, rect, now: float) -> None: ...
    def on_event(self, ev) -> None: ...
    def tick(self, now: float) -> None: ...    # optional animation step
def run_view(term, view, rect, background: list[Callable[[Terminal, float], None]],
             discard_input: bool = False, fps: int = 30) -> object
    # frame loop: draw background layers, then view.draw, flush; feed events to the view; return view.result when done
def wait(term, seconds, background, discard_input=True) -> None
class Tween: (start, end, duration, now) -> value(now), done(now)

# ui/widgets.py
def draw_box(term, rect, title=None, bg=BLACK, border=BOX_BORDER) -> None
def draw_tooltip(term, rect, text, fg=TEXT, max_lines=1) -> None   # T8: wraps onto the box's last max_lines inner rows
    # T10b: text may also be [(str, RGB | None), ...] segments; every character keeps its
    # segment's color through the wrapping (None = fg; a "…" is fg). segments_text(text) -> (plain, colors)
def fit_lines(text, width, max_lines) -> list[str]; def tooltip_lines(texts, width, max_lines=3) -> int   # T8
class Button:       label, rect, disabled=False, tooltip=None; draw(term, hovered, pressed); hit(x, y)
                    # every state paints an opaque background; a Button under 3 rows high is drawn compact
                    # on one row as "‹ label ›" (T8, used for Run in a short combat box)
class ButtonGroup:  buttons; keyboard focus (arrows/tab/digits 1-9/Enter) + mouse hover/click; on_event(ev) -> label | None;
                    hovered_tooltip() -> str | None  (shown in the box's bottom lines)
                    # arrows (T8): first the nearest button in the same row (left/right) or column (up/down),
                    # i.e. whose rows/columns overlap the current one; ties within 1.5 columns go to the
                    # earlier button. Only if there is none, the nearest button in that direction.
                    # So Right from Heal goes to Focus, Down from Heal or Focus goes to Run, Up from Run to Heal.

# ui/widgets.py (T10 extras)
def big_text(text) -> list[str]                  # 5 rows: the large clock font (digits : / space A M P)
def draw_big_text(term, rect, text, fg=TEXT)     # centered in rect; plain text if it doesn't fit
def crack_cells(w, h, seed=0) -> list[tuple[int, int, str, float]]   # (x, y, char, t 0..1), own Random

# ui/story_pane.py (T10 extras)
StoryPane.add(text, fg=TEXT, bold=False, gap=False)   # gap=True: one empty row after the line
StoryPane.add_gap(); StoryPane.set_centered(on)
StoryPane.wrapped() / visible_rows() -> list[Row]     # Row(text, fg, bold, flags, x): x = offset in the pane

# ui/scene_pane.py (T10 extras)
ScenePane.freeze(stats=None, enemy=None, player=None)   # T12c: player(now) -> the player's HP row or None   # stats: () -> dict, read every frame; drawn as the Combat stats panel
                                   # T12: enemy: (now) -> dict | None, read every frame; when it gives a dict
                                   # the box is split (player | enemy), see section 7
VALUE_COLORS = {"attack": BAD, "block": BLOCK, "heal": GOOD, "focus": FOCUS}   # T10b: panel + hover numbers
def combat_panel_lines(stats) -> (gear rows, stats row); def draw_combat_stats(term, rect, stats)

# ui/combat_view.py (T10 extras)
def help_texts(stats) -> dict[str, str]   # game.mechanics.format_combat_help(stats) (fallback: HELP_TEMPLATES formatted here)
HELP_TEMPLATES                            # T10b: the exact hover strings (section 7), also the fallback
def help_segments(action, text) -> list   # T10b: draw_tooltip segments, the number in [...] in VALUE_COLORS
SLIDE_OUT = 0.15; SLIDE_BACK = 0.15       # T10c: the attack slide
def slide_fraction(st, who, now) -> float # 0 at home .. 1 at the far point
def stats_for(state) -> dict              # game.mechanics.combat_stats(state) (fallback: fallback_stats(state.snapshot()))
def live_stats(st=None) -> dict           # stats_for, with Attack + the pending focus while the player is focused
def panel_stats(state=None) -> dict       # live_stats + "focused": bool, for the panel

# ui/tui.py (T10 extras)
def auto_wait(text, delay) -> float       # game.state.auto_wait (T9), or delay * AUTO_SPEED until it exists
def hour_steps(end_time, start_time, first=0.7, factor=0.8, floor=0.08) -> (times, durations)
    # ("12:00 AM", "6:00 AM") -> 19 times; durations[i] = how long times[i + 1] stays (0.7, × 0.8 each, floor 0.08)
TerminalUI.day_reset(end_time, start_time, date_text)   # section 7
TerminalUI.run(view, discard_input=False, fps=30)        # T10b: fps (the blotch phase runs at 15)
    # T12: a view that covers the overlay (not keeps_overlay) and doesn't fade (not uses_dim)
    # runs the live clock (section 7); TimeUp from it is raised out of run() after cleanup
BLOTCH_SECONDS = 4.0; BLOTCH_FPS = 15; BLOTCH_CAP = 2400; BLOTCH_SEEDS = 28; BLOTCH_BLACK_BY = 3.4 (T10c)
BLOTCH_STEPS = ((0.0, (58,58,58)), (0.15, (32,32,32)), (0.35, black))   # cell age -> color
def blotch_times(w, h, seed=0) -> list[float]   # when each cell starts to darken; own Random

# ui/tui.py (T12 extras)
def time_up_class()                       # game.state.TimeUp (T11), or a stand-in with .reason until it exists
TerminalUI.hunt(kind, animal, delay, window, sanity_miss=False)        # may return "missed"
TerminalUI.combat_begin(enemy, enemy_hp, enemy_max, player_hp, player_max, enemy_info=None)
TerminalUI.combat_event(who, kind, amount=0, hp=None, info=None)       # + "miss", "temperament"
TerminalUI.blotches: SanityBlotches       # the ambient layer, drawn last in every frame (_layer_top)
@dataclass class BlotchLevel: every, jitter, count, window, cap
SANITY_BLOTCHES = {"Unstable": BlotchLevel(75, 7.5, (1, 3), 4.0, 0.20),     # T12c: +-10%
                   "Fractured": BlotchLevel(40, 4.0, (3, 5), 7.0, 0.60)}
SANITY_STEPS = ((0.0, (58,58,58)), (0.7, (32,32,32)), (1.5, black))   # rows inside a blotch's edge -> color
SANITY_CELL_BUDGET = 260                  # cells changed per frame; SANITY_RESUME = 1.5 s
def sanity_level_of(state) -> str         # state.sanity_level() (T11), or from the snapshot's sanity
def plan_burst(level, w, h, rng, levels=None) -> list[Blotch]   # sizes, places, staggered times; capped
def burst_cover(blotches, t) -> {(y, x): step}; def peak_cover(blotches) -> int
class SanityBlotches(ui, levels=None, seed=SANITY_SEED)   # .step(now, level, rect, allowed); own Random

# ui/scene_pane.py (T12 extras)
def sanity_of(snap) -> (word, number)     # sanity / sanity_word, or 20 - insanity before T11
def hp_pieces(snap) -> [(text, cell)]     # T12c: "HP 17", "/20" (cell "hp_max"), " -3", " [Hungry]" ("tag")
def health_segments(snap, room) -> [(text, cell)]   # the health word, then hp_pieces
def draw_pieces(term, x, y, end, pieces, color_of=None) -> x   # "tag" pieces in TAG_COLOR (BAD, bold)
BOSS_PHASE_COLORS = {"Strong Willed": FOCUS, "Defensive": BLOCK, "Serene": GOOD, "Aggressive": BAD}
def flow_stats(items, width, max_rows) -> [StatRow]   # (key, label, value) rows; short labels if needed
SHORT_LABELS = {"Attack": "Atk", "Block": "Blk", "Heal": "Heal", "Focus": "Foc", "Armor": "Arm"}
def draw_combat_panels(term, rect, stats, enemy, now, player=None); def draw_enemy_stats(term, rect, info, now)
def draw_combat_stats(term, rect, stats, box=True, player=None)   # T12c: player -> the HP row first
def enemy_panel_rows(info) -> (head rows, stat items); def split_rects(rect) -> (left, right)
STREAK_MARK = "▲"                         # T12b: after a value with info["<key>_up"]

# ui/combat_view.py (T12 extras)
begin(ui, ..., enemy_info=None); event(ui, who, kind, amount=0, hp=None, info=None)
def enemy_numbers(name, info) -> dict     # enemy_info, or game.mechanics.ENEMIES[name] (no temperament);
                                          # + "block": enemy_info's (the Block streak's base, T12b) or None
def enemy_panel(st=None, now=None) -> dict | None   # name, temperament, temperament_at, hp, max_hp,
                                          # attack, armor, heal, focus (stacked, 0 if none), block (None if down)
                                          # T12b: streak values replace attack / heal / block; attack_up,
                                          # heal_up, block_up: True while above the base
STREAK_KINDS = ("attack", "block", "heal"); STREAK_SECONDS = 0.3       # T12b
                                          # T12c: enemy_numbers and enemy_panel also give "boss"
                                          # (enemy_info["boss"], default False)
CAP_COLOR = (62, 62, 62)                  # T12c: the capped part of the player's HP bar
def capped_cells(cap, max_hp, width) -> int   # rightmost cells for HP above the cap (>= 1 if capped)
def boss_bar_color(temperament) -> RGB | None # BOSS_PHASE_COLORS[temperament]
def cap_of(snap) -> (hp_cap, cap_reason); def player_cap(st=None) -> (cap or None, reason)
def player_panel(st=None, now=None) -> dict | None   # {"hp", "max_hp", "hp_cap", "cap_reason"}
def reset()                               # forget the fight (TimeUp)

# ui/hunt_view.py (T12 extras)
hunt(ui, kind, animal, delay, window, sanity_miss=False); HuntView(..., sanity_miss=False); MISSED_TEXT

# ui/menus.py (T8 extras): the "open overlay" is the box that stays on screen between calls: the
# last menu or notice, the hunt box after hunt() / hunt_result(), or the combat box during a fight.
def set_open(ui, view) -> None; def open_view(ui); def discard_open(ui) -> None
def draw_open_menu(ui, term, now) -> None   # draws the open overlay; TerminalUI draws it on every
                                            # frame except while an overlay view runs
```

## 7. Visual rules

- Text is TEXT on BLACK. Overlay boxes are BLACK with a BOX_BORDER border, drawn over the art.
- An open overlay box stays solid on every frame until `close_menu` fades it, a new overlay replaces it, or `death()` / `ending_mode(True)` drop it (T8). It never goes see-through between two calls.
- Hover reasons, combat help and other descriptions on a box's bottom line wrap onto up to 3 lines inside the box; "…" only if even 3 lines aren't enough (T8). Menus keep enough bottom rows for their longest reason. The combat box keeps its size: the buttons give up rows, and Run becomes a one-row button when the box is too short (the 46×16 minimum).
- Story text may contain `\x1B[3m ... \x1B[0m`: those words are drawn in italics. Any other escape code is removed (T8).
- Buttons: border box; hover = HOVER_BG background; disabled = DIM text, never clickable, with the reason as tooltip.
- Fades: 6–10 steps of `set_dim` over 0.5–0.8 s. Exception (T10): the mode fades below are 8 steps over 0.4 s each way.
- Story pane spacing (T10): `story`, `timed_line` and `log` put one empty row after their line (a full row; a terminal has no half rows). `dots` keeps its "." lines together and puts the empty row after the last one. Banners get no empty row and are drawn exactly as written: never wrapped, no spaces trimmed, no backslashes removed (only cropped at the pane's edge). The empty first and last line of a triple-quoted banner are dropped; a banner of only line breaks (`"\n" * 8`, the ending gap) gives that many empty rows. Scrolling and history count the empty rows like any other.
- Auto timing (T10): after a story line, auto mode waits `game.state.auto_wait(text, delay)` (section 9). Manual mode is unchanged.
- Ending mode (T10): everything in the story pane is centered horizontally. Text lines wrap at min(100, width - 4) and are centered one by one; dots too. Each banner is centered as a block: one left offset for all its lines (from its widest line), so its letters keep their alignment; a banner wider than the pane starts at the left edge. The manual-mode `▸` stays right after its line, and the Continue button is centered.
- Mode fades (T10): `ending_mode(on)`, when the mode changes, fades the whole screen to black, switches the layout, then fades back in. `start()` begins black and fades in (the title screen is printed before, so it can't fade out). Every dim is gone afterwards.
- `day_reset(end_time, start_time, date_text)` (T10), the hour-24 restart; input is thrown away throughout and the story pane stays visible:
  1. A crack (`/ \ | _ -`, starting from one `*`) spreads from one point across the whole right half over 1.5 s, branching outward, drawn over the art, the status box and any open box; it holds 0.5 s.
  2. Dark blotches (T10c, replacing T10b's random-color corruption): the right half's picture is frozen as it is (art, status box, open box, crack). Patches of dark grey and black then spread over it: blotches start one by one in different places (few and slow at first, then more and faster), each grows outward with a lumpy edge and a grey rim (58 grey, then 32 grey, then black from the middle out), so cells darken in clusters, never as scattered single cells. Only greys and black. About 2% is dark at 1 s, a quarter at 2 s, nearly all at 3 s; every cell starts darkening by 3.4 s and the phase ends, all black, at about 4 s (`blotch_times`, `_BlotchLayer`). It runs at 15 fps and changes at most 2400 cells per frame, in reading order, so changes come in runs of one grey (about a byte per cell): measured at most 4.1 KB per frame at 120×34, 6.4 KB at 160×45, 12.7 KB at 240×70, well under the 25 KB cap. The open box is dropped.
  3. `end_time` in the large 5-row font (`ui.widgets.big_text`), centered in the right half, for 1 s; then one hour back at a time down to `start_time` (`hour_steps`: 0.7 s, then × 0.8 each, at least 0.08 s); `start_time` holds 1 s more.
  4. If `date_text` isn't None: fade to black, then `date_text` in the same font for 1.5 s.
  5. Fade to black and return. The right half stays black, as after `death()`, until the next `set_scene()` fades it in.
- Combat hover text (T10, exact since T10b, T9's wording since T10c): `format_combat_help(combat_stats(state))`, which must give exactly `Attack - deal damage [A]`, `Block - block damage [B]`, `Heal - recover health [C]`, `Focus - increase damage for one turn [+D]` (Run: `Run - try to escape the battle`), A–D the player's current numbers without ".0". No gear names. While the player is focused (focus_on until focus_off), Attack includes the pending focus. Until T9's function exists, `ui.combat_view.HELP_TEMPLATES` gives the same strings. The number inside the brackets is colored: Attack BAD, Block BLOCK, Heal GOOD, Focus FOCUS (the "+" too); the brackets and the rest are TEXT. The help rows are sized for every text the fight can show, so buttons don't move.
- Combat stats panel (T10): during a fight the status box is a box titled "Combat stats": one row per gear entry (`Weapon: Magic Spear - 8 attack, +5 focus`, slot DIM), an empty row, then `Attack 8  Block 2  Heal 5  Focus +5  Armor 5` (labels DIM, numbers bold). The numbers are the hover text's, in the same colors (Attack BAD, Block BLOCK, Heal GOOD, Focus FOCUS; Armor TEXT); while focused, Attack includes the focus. When the fight ends, the normal status comes back and flashes the changes.
- Combat symbols: player `@`, enemy = first letter of its name in uppercase. Normal TEXT; damage = BAD flash for 0.4 s; heal = GOOD flash for 0.4 s; blocking = BLOCK until block_off; focused = FOCUS until focus_off. A flash ends back on the current state color.
- Attack slide (T10c): on every `damage` or `blocked` event the attacker (the side other than `who`; no game changes) slides toward the opponent: out in 0.15 s (quick at first) to where the opponent's HP bar starts (the player to the left end of the enemy's bar; the enemy the same distance the other way), a bit over halfway across, then back in 0.15 s. The hit (the target's BAD flash, "-X" or "blocked", and the HP bar and numbers) lands when the attacker reaches the far point, so the event takes about 0.7 s (`SLIDE_OUT` + `EVENT_SECONDS`). Heal, block and focus events don't slide.
- Floating "+X" (GOOD) or "-X" (BAD) next to the symbol: fades in, holds, fades out (~0.7 s).
- HP bars above each symbol show the numbers. The bar is GOOD when HP > 20% of max, BAD at 20% or less. It animates to the new value.
- Player HP cap (T12c): the player's bar always spans the true max (`state.snapshot()["max_hp"]`, 20, or player_max if larger) and its numbers read `17/20`. While hunger caps HP (snapshot `hp_cap` below max) the bar's rightmost cells for the capped part are CAP_COLOR (dark grey `█`): `capped_cells`, at least one, e.g. 2 of 14 cells when Hungry (17), 4 when Starving (14). The cap is read every frame, so a cap that drops mid-fight shows at once, and the HP shown is never above it.
- Boss phase bar (T12c): when `enemy_info["boss"]` is True, the enemy's bar is colored by its temperament instead of the 20% rule: Strong Willed FOCUS, Defensive BLOCK, Serene GOOD, Aggressive BAD (`BOSS_PHASE_COLORS`), and it follows every `"temperament"` event, including a heal back up into an earlier phase. Other enemies keep the 20% rule.
- Numbers display without a trailing ".0" (show 2, not 2.0; 0.5 stays 0.5).
- Hunt: the animal letter is the first letter in uppercase. Hit = letter turns BAD, then fades. Miss = letter blinks 3 times, then vanishes.
- Live clock (T12): while an overlay view runs (menus, story choices, notices, the hunt and its result, combat choices and animations) TerminalUI calls `state.advance_minutes(1)` once per whole real second of `ui.clock()` (the too-small pause doesn't count), carrying the remainder to the next such view; time between views doesn't count. Never during story lines, dots, wait_continue, fades (any `uses_dim` view: close_menu, the combat end fade), rest (the whole call), death, day_reset or the too-small pause, and never with `FI_TEST_FAST`. When it returns a reason, the view ends and TerminalUI drops the open box, every dim, the fight (`combat_view.reset()`), the frozen status box, the inventory panel and any Continue button, draws one clean frame and raises `TimeUp(reason)` out of the UI call. Without `advance_minutes` (before T11) nothing happens.
- Status box (T12, T12c): `Health  Healthy  HP 17/20 -3 [Hungry]` (Starving: `HP 12/20 -6 [Starving]`): HP against the true max (`max_hp`, 20); then, while the cap (`hp_cap`) is below it, `-N` (max − cap) and the `[Hungry]` / `[Starving]` tag (cap_reason), both BAD and bold. With no cap just `HP 17/20`. The word, the HP number and `/20` follow hp's flash. When the row is too narrow the double space, then the word, are dropped. `Sanity  Unstable (8)` replaces Insanity. Watch shows the snapshot's watch on every frame, so it moves with the live clock. Flashes: sanity and hp_cap up GOOD, down BAD; the `-N` shows hp_cap's flash (GOOD or BAD for 1.2 s, then red again), the `[Hungry]` / `[Starving]` tag stays red; cap_reason and minutes never flash.
- Combat panel (T12): the status box is split (section 5). Left: the player's Combat stats as T10 (same rows, labels, colors), after a first row with the status box's HP format (`HP 17/20 -3 [Hungry]`, T12c, from `combat_view.player_panel`); a gear effect that doesn't fit goes on the next row if there is room (before the empty row before the stats, which goes first), else only the name shows; the stats wrap onto two rows, with short labels (SHORT_LABELS) only if that still doesn't fit. When combat_stats gives `"penalty"` a bold BAD `[Starving]` follows the title in the top border. Right: a box titled with the enemy's name: `Temperament Aggressive` (only the word if the row is narrow; highlighted with HOVER_BG for 1.2 s after a change; for the boss, T12c, `Temperament: Defensive` with the temperament in its BOSS_PHASE_COLORS color), `HP 12/16` (bold; BAD at 20% or less, except for the boss), then Attack, Armor, Heal, Focus (the stacked total, `+0` when none) and Block (only while up), in the same colors (Attack BAD, Block BLOCK, Heal GOOD, Focus FOCUS, Armor TEXT). It updates every frame from the combat events; HP changes when the hit lands. Without enemy_info the numbers come from `game.mechanics.ENEMIES` and there is no temperament row.
- Enemy streaks (T12b): `combat_event("enemy", "streak", amount, info=kind)`, kind `"attack"`, `"block"` or `"heal"`, amount the value the enemy's next action of that kind would have. The enemy panel shows that value in its Attack or Heal row (and in Block while Block is up), followed by a `▲` in the value's color (Attack BAD, Heal GOOD, Block BLOCK) while it is above the base: enemy_info's attack / heal (or `game.mechanics.ENEMIES`'); for Block `enemy_info["block"]` if given, else the fight's first block_on amount. Only a kind that has had a streak event shows a `▲`; a streak event back at the base removes it. The event takes 0.3 s with no animation in the box; for the player, or another kind, it does nothing. With everything raised (Attack, Heal and Block with `▲`, Focus +16) the enemy half still fits at 120×34 (6 of its 7 rows, full labels).
- Combat miss (T12): `combat_event(target, "miss")` slides the attacker over as for a hit; at the far point a DIM "miss" floats by the target (like "blocked"). No flash, no HP change.
- Hunting miss (T12): with `sanity_miss=True`, a press that would be a hit blinks the letter away as on a late shot (3 blinks), shows "You...missed?" (TEXT) where "Too early!" goes, and returns "missed". Early and late stay early and late. `FI_TEST_FAST` returns "missed" for `FI_TEST_HUNT=hit`.
- Sanity blotches (T12): an ambient layer over the whole right half (art, status box, menus, the combat and hunt boxes, the inventory panel), drawn last in every frame, in real time on `ui.clock()`. Every frame it reads `state.sanity_level()`. Unstable: a burst about every 75 s (±10%, T12c), 1–3 blotches, a 4 s window, at most 20% of the right half covered. Fractured: about every 40 s (±10%), 3–5 blotches, 7 s, at most 60%. Getting worse brings the next burst closer. Each blotch grows from nothing and shrinks back with a lumpy, slightly ragged edge: 58 grey at the rim, then 32 grey, black inside (the day_reset look; blank cells). Timing is staggered: one starts at once and the others 8–30% into the window; one lasts the whole window and the others end at 70–92%. Sizes aim for 50–90% of the cap and are shrunk until all blotches at full size together stay under it. At most 260 cells change per frame (in testing a burst's frames stayed under about 1 KB at 120×34 and 2.7 KB at 240×70; the test limit is 15 KB). None while fading, during death, day_reset, ending mode, the too-small pause or while the right half is black; a running burst is dropped then, and the next waits at least 1.5 s. None at Sane or Fraying (a burst ends at once if sanity recovers). The blotches use their own Random, never the game's.
- Glitch lines (T12): story lines arrive already corrupted from the game. The story pane draws them like any line: runs without spaces break at the pane's width, characters are kept as they are (backslashes too), control characters are dropped, and what is left of an escape code a glitch broke (`[3m` once its ESC is replaced, `%3m` / `3m` after a lone ESC) is removed, so no escape code shows.
- Ground line in the hunt and combat boxes (T8): colored by the current scene, from that scene's palette. Brown in forest, village, tribe_camp; grey in mysterious_forest, cave; sand in beach, unknown_beach; dark red on the volcano; always a blue "~" when fishing or in the ocean. The mapping lives in one place: `art.scenes.GROUND_KEYS` / `ground_style()` (section 8).

## 8. Scenes (art/scenes.py)

```python
@dataclass(frozen=True)
class Scene:
    rows: list[str]                      # the characters
    colors: list[str]                    # same shape; each char is a palette key; " " means default TEXT
    palette: dict[str, tuple[int, int, int]]
SCENES: dict[str, Scene]
```

Required keys: `beach`, `forest`, `mysterious_forest`, `tribe_camp`, `village`, `cave`, `volcano`, `unknown_beach`, `ocean`. Each scene is at most 72 wide × 22 tall. Draw it centered in `layout.art`, cropped evenly if the area is smaller.

```python
# T8: the ground line's color in the hunt and combat boxes
GROUND_KEYS: dict[str, str]      # scene -> palette key (t = brown, m / k = grey, s / S = sand, R = dark red, B = water)
def ground_style(scene: str | None, water: bool = False, char: str = "─") -> tuple[str, RGB]
    # (character, color); water=True (fishing) or the ocean scene gives ("~", blue)
```

## 9. Game constants (game/state.py / game/mechanics.py)

- `AUTO_SPEED = 0.62`
- `HUNT_WINDOW = (0.25, 0.75)` seconds after the animal appears
- Insanity ending (when sanity reaches 0, T11): 100 lines of "You don't know". The delay starts at 3.0 s and is multiplied by 0.9 after each line, with a floor of 0.05 s. Uses `timed_line`.
- Action menu options: "Rest", "Hunt", "Manage resources". "Status" is no longer an action. Hunt is disabled with the reason "You need a spear or a bow" when appropriate.
- Combat buttons: Attack, Block, Heal, Focus as a 2×2 grid, plus a small Run button below. Run is disabled with "You can't run from this fight" when `can_run` is False.
- Auto timing (T9): `game.state.auto_wait(text: str, delay: float) -> float` is how long auto mode waits after a story line:
  `min(8.0, max(0.9 + 0.045 * len(visible_text), delay * AUTO_SPEED))`, where `visible_text` is `text` without escape codes (`game.state.strip_escapes`). The second term keeps the authored dramatic pauses. Manual mode doesn't use it; `dots()` and `timed_line()` don't either.
- Combat numbers (T9): `game.mechanics.combat_stats(state) -> dict` gives `{"attack", "block", "heal", "focus", "armor"}` as floats (T11: with the Starving penalties in them, never below 0) plus `"penalty"` (T11: `"Starving"` or None) and `"gear"`: a list of `{"slot", "name", "effect"}` for Weapon (always there; `"None"`, `"0.5 attack"` without a weapon), Armor and Shield (only when you have them), e.g. `{"slot": "Weapon", "name": "Magic Spear", "effect": "8 attack, +5 focus"}`. `fight()` reads its numbers from it (every turn, since T11, as hunger can change mid-fight), so the two always agree. The gear entries keep the gear's own numbers. It never changes the state.
- `COMBAT_HELP` (T9) holds format templates (`"Attack - deal damage [{attack}]"`, …, `"Focus - increase damage for one turn [+{focus}]"`, and `"Run - try to escape the battle"` without a number; wording from T9c). Fill them with `game.mechanics.format_combat_help(stats) -> dict[str, str]`, which shows numbers without a trailing ".0".
- Ending gap (T9): after an ending's ASCII banner the game calls `ui.banner("\n" * 8)` before the next text. Banners are drawn exactly as written.
- Endings (T9b): every ending calls `ending_mode(True)` first, before its first line, and calls no `set_scene` during the ending: no art in any ending.
- Hospital scene (T9): `art.scenes.SCENES` has a 10th key, `hospital` (a hospital room: empty bed with blankets, window, IV stand, heart monitor, door; no people), kept but unused by the game for now (T9b). Same size limits as the other scenes. `tools/compose_art.py` draws every scene; `--check` compares with `art/scenes.py`, `--write` regenerates the scene data and keeps the ground section.
- Midnight restart (T9; T11: at minute 1080, from any source): `flow` calls `ui.day_reset("12:00 AM", "6:00 AM", date)` instead of `death()` (section 3); starvation and every other death still call `death()`.
- Raft memory (T9): dying at the unfamiliar beach because the raft can't be built (Event 6a: no Stone Ax, or too few vines) sets `state.raft_death`. The next restart passage (which ends with `dots()`) is followed by five `story(..., 3)` lines (`game.story.RAFT_MEMORY`) and another `dots()`, then Event 1; the flag is cleared. If the Insanity ending comes instead of that restart, the flag is cleared without playing.
- Time (T11, `game/state.py`): the day runs from 6:00 AM (minute 0) to 12:00 AM (`DAY_MINUTES = 1080`). `GameState.advance_minutes(n) -> str | None` adds minutes and the hunger that comes with them (+1 per `MINUTES_PER_HUNGER = 120`, leftover minutes carried in `hunger_minutes`, so time adds up across sources); it returns `"starved"` when hunger reaches 20 (this wins if both happen at once), `"midnight"` at minute 1080, otherwise None. Every source of time uses it: story time, running, rest and TerminalUI's live clock. `game.mechanics.pass_time(state, minutes, doubled_when_starving=False)` raises `TimeUp` for the game's own sources.
- Story time (T11): every former `timeKeeping` call, and the Event 6b forest detour, is `story_time(state)`: +1 hour, placed once the last story line of its sequence has finished (time is frozen while story text is read). The tribe knockout is `knockout_time(state)`: +3 hours. Starving doubles story jumps and running, never the knockout or rest.
- Hunger (T11): 0–4 Full, 5–9 Satiated, 10–14 Hungry, 15–19 Starving, 20 death (starvation, at any moment). Every day starts at hunger 12 (`HUNGER_START`), so at 17/17 HP. HP cap (`hp_cap`): 20, 17 while Hungry, 14 while Starving; when it drops, HP above it drops at once (`add_hunger`); eating (`eat`) raises it but doesn't heal. All healing stops at the current cap. Starving also takes 1 off attack and 1 off the combat heal (`combat_stats`). Hunting and fishing lower hunger: rabbit 2, duck 3, deer 4, boar 5, fish 1–3 (random), turtle 3 plus 2–4 shell shards (`HUNT_FOOD`, `FISH_FOOD`, `TURTLE_FOOD` in game/mechanics.py; until this fix rabbit 1, duck 2, deer 3, boar 4, turtle 2).
- Running from a fight (T11): +1 hunger and +30 minutes (+60 if Starving when you run), after `combat_end("fled", ...)`; it can end the day.
- Rest (T11): heals to the current HP cap, +1 sanity (max 20), then +1 hour (never doubled). The message is still `rest_message(healed)` with the real amount.
- Sanity (T11, replaces insanity): starts at 20 (`SANITY_MAX`). −4 for each death (combat, story deaths, starvation; `DEATH_SANITY_COST`), −3 for the midnight reset (`RESET_SANITY_COST`), taken by `flow` before the next day. At 0 or below the Insanity ending plays instead of the restart. After Continue at any ending, sanity goes back to 20 and then the cost of the restart that follows applies: for the Insanity ending, the cost of the death or reset that led to it; after Escape or New Beginnings, a death's cost (4), as the old version added 4 insanity on that restart. Levels: 16–20 Sane, 11–15 Fraying, 6–10 Unstable, 1–5 Fractured, 0 Gone.
- Sanity misses (T11): the player's combat attacks miss with probability 1/8 when Fraying, 1/4 when Unstable, 1/2 when Fractured (Gone counts as Fractured), rolled with the game's `random` only when the chance isn't 0. A miss does no damage and still spends the focus: `ui.log("You...missed?")`, then `combat_event("enemy", "miss")`. Hunting rolls the same chance into `sanity_miss` (section 3).
- Glitch lines (T11, `game.mechanics.glitch_line`): only lines the story sends through `ui.story` (story.py, via `story.tell`), never prompts, choices, menus, combat messages, ending text or banners. Unstable: one line in every 20–30 story lines, with 30–50% of its non-space characters replaced; Fractured: one in every 10–20, 40–70%. Replacements are single-width ASCII from `#%&@$?!/\|*=~^`; spaces and escape codes (italics) are kept, so the line wraps as before. The counter (`glitch_count`, `glitch_gap`) lives on the state, and each next gap is picked at random.
- Enemy temperaments (T11): each normal enemy rolls one at the start of a fight, 20% each: Aggressive (attack 40%, the other three 20% each), Defensive (block 40%), Serene (heal 40%), Strong Willed (focus 40%), Erratic (25% each). Every enemy turn drops the options it can't use (no block for fox, wolf, cougar, bear; no heal for fox, wolf, tribesman, nor at full HP; no focus for the fox, nor for the boss at its focus cap), spreading the dropped weight equally over the rest (`enemy_weights`), then rolls once (`roll_enemy_action`). Cougar now heals 1; the wolf has attack 2 and focus +1.
- Guardian Beast (T11, phases replaced in T11c): no rolled temperament. Its phase is a temperament whose weights it rolls with, set by its current HP (share of max) after every change (`boss_temperament`, `BOSS_PHASES`): 70–100% Strong Willed, 40–69% Defensive, 20–39% Serene, below 20% Aggressive. A heal can move it back to an earlier phase, and a big hit can skip one. `enemy_info` carries the starting phase as `"temperament"` and `"boss": True`. On every phase change, in either direction, `combat_event("enemy", "temperament", info=<phase>)` comes right after the `"damage"` or `"heal"` event that caused it (nothing when the hit kills it). T11b: its focus stacks at most 3 times (+15, `BOSS_FOCUS_STACKS`; replaces T11's +16), and its streaks follow its own rules (below), whatever its phase.
- Enemy streaks (T11b, `game.mechanics.Streak`, `enemy_action_value`): a run is the same enemy action several turns in a row (focus included: it breaks an attack, block or heal run). The first action of a run is normal; each further repeat is one buff. Base values: attack = the enemy's attack, block = 2 (`ENEMY_BLOCK`, what an enemy's Block has always added; `enemy_info["block"]` since T11c), heal = the enemy's heal. A normal enemy's temperament buffs only its own action, never the other two (T11c, tested): Aggressive attack, Defensive block, Serene heal, Strong Willed and Erratic nothing; no `"streak"` event is ever sent for an action it doesn't buff. Only the Guardian Beast buffs all three.
  - Aggressive buffs attack, Defensive block, Serene heal: +50% of the base per buff (×1.5, ×2, ×2.5). After the 3rd buffed action the run goes back to normal (the 5th is normal, the 6th ×1.5 again). Their focus doesn't stack: a new focus replaces the old one. A buffed heal still stops at max HP.
  - Strong Willed: focus stacks with no cap; no buffs. Erratic: no buffs; focus stacks as before (no cap).
  - Guardian Beast: +1 attack, +1 block or +1 heal per repeat, uncapped, reset when the run breaks. No single hit's raw strength (base + focus + streak, `enemy_hit`) is ever above 24 (`BOSS_MAX_HIT`), so a full-HP (20) player with 5 armor who blocks without a Shield (2) always keeps at least 3 HP.
  - A hit is the buffed attack plus the focus; the numbers in the combat messages and events are the buffed ones. After every enemy turn, each next attack/block/heal value that changed is sent as `combat_event("enemy", "streak", amount, info=action)` (section 3). PlainUI prints nothing for it.
