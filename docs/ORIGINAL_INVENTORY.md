# Original Inventory — The Forgotten Island (2022)

Drafted by Claude (chat, Dec 6, 2026) from snapshot-01 · checked against the code by Claude Code
(ticket B1-CC-A) on: 2026-12-06 · verified by me on: ____

## File facts
- Game: `original-version/main.py`, one file, 1,819 lines, UTF-8. (The last line, `""" END """`,
  has no trailing newline, so `wc -l` reports 1,818.)
- SHA-256 (snapshot-01): `55da3d85056b0717b8649b3e718fee187260abbeded4a30b3cb66af384857dfa`
- Other files in the folder are Replit artifacts: `pyproject.toml`, `poetry.lock`, `VENV.md` (a Replit
  migration notice), and my `README.md`.

## Structure
- 30 module-level globals hold all state (stats, time, inventory, endings).
- Five classes are used as namespaces only, never instantiated: `control`, `general`,
  `mechanics`, `story`, `endings`.
- Flow: `titleScreen()` runs at import (line 1810) → `story.intro()` → `story.startStory()` → branches.
  Death = the story function `return`s up the stack; the loop at the bottom of the file
  calls `mechanics.dayRestart()`, which calls `story.startStory()` again (recursion grows
  by a few frames per restart; fine for normal play).
- 229 `storyLine` calls, 21 `safeInput` prompts, 18 screen clears, 50 `time.sleep` calls,
  14 random rolls.

## Dependencies
- Imports: `random`, `time`, `threading.Timer`, `os`. Standard library only.
- `pyproject.toml` lists `numpy` and `replit` and pins Python `>=3.8.0,<3.9`; the game
  imports neither package. `poetry.lock` pins 24 packages (replit's own dependencies,
  e.g. flask, aiohttp); none are needed.
- No file reads/writes, no network, no command-line arguments, no environment variables,
  no `sys.exit`.

## Runtime behaviors that matter in a browser

| Behavior | Where | What it needs | Real terminal on a server | Pyodide in the browser |
|---|---|---|---|---|
| Blocking line input: `input()`, `safeInput`, `print(input(...))` | throughout | stdin that blocks until Enter | Works natively | Needs a web worker + SharedArrayBuffer/Atomics + COOP/COEP headers |
| `os.system("clear")` | `control.clear()`, line 114 (18 calls) | a shell, the `clear` program and `TERM` | Works when `TERM` is set. Without `TERM` it prints "TERM environment variable not set." to stderr at every clear (checked) | No subprocesses; would need a shim |
| `time.sleep` pacing | 50 calls (47 with literal values, totalling 93.2 s of fixed pauses) + every `storyLine` delay in auto mode | blocking sleep | Works natively | Needs blocking sleep in a worker |
| `threading.Timer` in the hunt | `mechanics.hunt()`, lines 334–356 | a real background thread that prints *while* `input()` is waiting | Works (tested in a pty: the Timer message prints during the blocked `input()`) | **Pyodide can't start threads → `RuntimeError` → hunt crashes** unless the adapter fakes Timer |
| Reaction-time window | lines 330–366 | `time.time()` around `input()`; hit only if Enter lands **0.3–0.5 s** after the prompt | Network round-trip shifts the window (small near the server) | No network delay |
| Type-ahead | hunt | Enter pressed during the wait is buffered → counts as "too early" | Terminal line buffering keeps this behavior (tested in a pty: reaction time 0.000 s) | Depends on how stdin is implemented |
| ANSI italic `\x1B[3m…\x1B[0m` | line 1004 (first death's restart text) | a terminal that renders italic | xterm.js: check in the playthrough | Same |
| Combining character U+0333 (176×) | title-screen separator rows, lines 92 and 96 | font/terminal support for combining marks | Check how it renders | Same |
| ASCII-art width | widest printed row: New Beginnings, 178 cols (line 1760 ends in `\`, which joins it to line 1761 when printed; the block's other rows are 90 cols, lines 1749–1777); insanity-ending grid 135 cols (lines 1578–1600); title 81 | a terminal at least ~135 columns wide, or the art wraps (the 178-col row wraps at any normal width) | Depends on browser width/font size | Same |
| Python 3.12+ warnings | lines 61, 1751 (`\_`, `\|` in art) | nothing; cosmetic | `-W ignore::SyntaxWarning` hides them (tested on Python 3.14.2, macOS 15.8.3) | Same |
| Randomness (unseeded) | enemy type, combat AI, path choice, hunt animal and delay, run chance, gathered amounts, drops, restart text | n/a | A fixed command list can't force one path (see the playthrough doc) | Same |

**Conclusion for Stage 2:** a real terminal on a server runs the file unchanged. Pyodide would need
the adapter to imitate three pieces of game behavior (Timer, clear, blocking I/O).

## Bugs noticed while reading
Kept in a separate file, `docs/notes/PARKED_OBSERVATIONS.md`, so the Stage 4 bug-fix walkthrough
can be told not to open it and find bugs on its own (D11). One of them matters for testing now:
**choosing "fight" crashes the original at line 1269**, so the Escape Ending can't be reached.
