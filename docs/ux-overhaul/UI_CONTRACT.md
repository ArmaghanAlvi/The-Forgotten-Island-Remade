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
    def hunt(self, kind: str, animal: str, delay: float, window: tuple[float, float]) -> str: ...
        # kind: "hunt" | "fish". Returns "hit" | "early" | "late". The UI does the timing.
    def hunt_result(self, text: str) -> None: ...      # result text in the hunt box, then Continue
    def combat_begin(self, enemy: str, enemy_hp: float, enemy_max: float,
                     player_hp: float, player_max: float) -> None: ...  # also freezes the status box (blacked out)
    def combat_choose(self, can_run: bool) -> str: ... # "attack" | "block" | "heal" | "focus" | "run"
    def combat_event(self, who: str, kind: str, amount: float = 0, hp: float | None = None) -> None: ...
        # who: "player" | "enemy"; kind: "damage" | "heal" | "blocked" | "block_on" | "block_off" | "focus_on" | "focus_off"
        # hp: new HP after the event. Returns after the animation (~0.5 s).
    def combat_end(self, result: str, message: str = "") -> None: ...
        # result: "win" | "fled" | "lose". win/fled: clear the box, show the message, then fade the box out.
        # lose: no message (the game calls death() next). Always unfreezes the status box, which then flashes the changes.
    def death(self) -> None: ...                       # right half fades to black, holds, then returns; used for EVERY death (starvation too)
    def day_reset(self, end_time: str, start_time: str, date_text: str | None) -> None: ...
        # T9: the hour-24 restart only (deaths still use death()). The game always calls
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
  "hp": float, "max_hp": 20, "hunger": int, "insanity": int,
  "attack": float, "armor": int, "weapon": str | None, "armor_name": str | None,
  "items": tuple[str, ...],
  "materials": {"sticks": int, "stone": int, "vines": int, "turtle_shell": int},
  "watch": str, "day": int,
  "health_word": str, "hunger_word": str, "insanity_word": str,
}
```

When a value changes, its cell flashes for 1.2 s (0.8 s before T8), then goes back to normal:
- GOOD (green) when hp, attack, armor or a material count goes up, or when hunger or insanity goes down.
- BAD (red) when hp, attack, armor or a material count goes down, or when hunger or insanity goes up.
- Each word cell flashes with its number (health_word follows hp, and so on).
- The Inventory button flashes green if any item was gained, otherwise red if any was lost. It does the same for weapon and armor changes, matching the attack/armor direction.
- watch and day are neutral and never flash.

While combat is running, the status box is frozen: drawn as an empty black box. `combat_end` unfreezes it and diffs against the snapshot from before the fight, so the changes flash once.

## 5. Layout (ui/layout.py)

`Layout(cols, rows)` exposes `Rect(x, y, w, h)` attributes:
- `too_small`: True if cols < 120 or rows < 34. TerminalUI then shows only a centered message: "Please make the window larger (need 120×34, now C×R)". When the window is resized back, it continues where it was.
- `story`: left half, x from 1 to C//2 - 2, all rows, 1-col margin.
- `divider`: column C//2.
- `right`: C//2 + 1 to C - 1.
- `status`: the bottom 9 rows of `right`.
- `art`: `right` minus `status`.
- `overlay`: centered in `art`. Width is round(0.64 × art.w) but at least 46; height is round(0.62 × art.h) but at least 16. That covers about 40% of the art area, so the art still shows around it.
- `with_ending_mode(on)`: returns a layout where `story` takes the full width and `right`, `art`, `status` and `overlay` are None.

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
- Fades: 6–10 steps of `set_dim` over 0.5–0.8 s.
- Combat symbols: player `@`, enemy = first letter of its name in uppercase. Normal TEXT; damage = BAD flash for 0.4 s; heal = GOOD flash for 0.4 s; blocking = BLOCK until block_off; focused = FOCUS until focus_off. A flash ends back on the current state color.
- Floating "+X" (GOOD) or "-X" (BAD) next to the symbol: fades in, holds, fades out (~0.7 s).
- HP bars above each symbol show the numbers. The bar is GOOD when HP > 20% of max, BAD at 20% or less. It animates to the new value.
- Numbers display without a trailing ".0" (show 2, not 2.0; 0.5 stays 0.5).
- Hunt: the animal letter is the first letter in uppercase. Hit = letter turns BAD, then fades. Miss = letter blinks 3 times, then vanishes.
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
- Insanity ending: 100 lines of "You don't know". The delay starts at 3.0 s and is multiplied by 0.9 after each line, with a floor of 0.05 s. Uses `timed_line`.
- Action menu options: "Rest", "Hunt", "Manage resources". "Status" is no longer an action. Hunt is disabled with the reason "You need a spear or a bow" when appropriate.
- Combat buttons: Attack, Block, Heal, Focus as a 2×2 grid, plus a small Run button below. Run is disabled with "You can't run from this fight" when `can_run` is False.
- Auto timing (T9): `game.state.auto_wait(text: str, delay: float) -> float` is how long auto mode waits after a story line:
  `min(8.0, max(0.9 + 0.045 * len(visible_text), delay * AUTO_SPEED))`, where `visible_text` is `text` without escape codes (`game.state.strip_escapes`). The second term keeps the authored dramatic pauses. Manual mode doesn't use it; `dots()` and `timed_line()` don't either.
- Combat numbers (T9): `game.mechanics.combat_stats(state) -> dict` gives `{"attack", "block", "heal", "focus", "armor"}` as floats plus `"gear"`: a list of `{"slot", "name", "effect"}` for Weapon (always there; `"None"`, `"0.5 attack"` without a weapon), Armor and Shield (only when you have them), e.g. `{"slot": "Weapon", "name": "Magic Spear", "effect": "8 attack, +5 focus"}`. `fight()` reads its numbers from it, so the two always agree. It never changes the state.
- `COMBAT_HELP` (T9) holds format templates (`"Attack - damage the enemy [{attack}]"`, …, `"Focus - increase damage for one turn [+{focus}]"`, and Run without a number). Fill them with `game.mechanics.format_combat_help(stats) -> dict[str, str]`, which shows numbers without a trailing ".0".
- Ending gap (T9): after an ending's ASCII banner the game calls `ui.banner("\n" * 8)` before the next text. Banners are drawn exactly as written.
- Endings and scenes (T9): Escape tells its story with the art showing (`set_scene("ocean")` while drifting, `set_scene("hospital")` on waking in the hospital); New Beginnings with `set_scene("village")`. Both call `ending_mode(True)` right before the unlock screen (`clear_story`, "You (have) unlocked the:", banner). Insanity calls `ending_mode(True)` first and shows no art.
- Hospital scene (T9): `art.scenes.SCENES` has a 10th key, `hospital` (a hospital room: empty bed with blankets, window, IV stand, heart monitor, door; no people). Same size limits as the other scenes. `tools/compose_art.py` draws every scene; `--check` compares with `art/scenes.py`, `--write` regenerates the scene data and keeps the ground section.
- Hour-24 restart (T9): `flow` calls `ui.day_reset("12:00 AM", "6:00 AM", date)` instead of `death()` (section 3); starvation and every other death still call `death()`.
- Raft memory (T9): dying at the unfamiliar beach because the raft can't be built (Event 6a: no Stone Ax, or too few vines) sets `state.raft_death`. The next restart passage (which ends with `dots()`) is followed by five `story(..., 3)` lines (`game.story.RAFT_MEMORY`) and another `dots()`, then Event 1; the flag is cleared. If the Insanity ending comes instead of that restart, the flag is cleared without playing.
