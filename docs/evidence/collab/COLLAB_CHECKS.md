# Checks on `collab-version/` (Directed)

Run by Claude Code at wrap-up (ticket B3-CC-E v2, Part E5), Dec 10, 2026, on temp copies in the session scratchpad. Nothing in `collab-version/` was changed. All runs used Python 3.12: local `python3.12` (Homebrew), or Python 3.12.16 in Docker. Times are America/New_York.

## Size (vs `baseline-v1`)

Baseline: `bugfix-version/main.py` at tag `baseline-v1`, 1,847 lines. Method in `COUNTS.md`: `git diff --no-index --numstat` for `main.py`; files with no baseline counterpart counted as added; `__pycache__/` not counted.

| Group | `.py` files | Lines | vs baseline |
|---|---|---|---|
| Game code: `main.py`, `game/`, `ui/`, `art/` | 22 | 9,032 | +8,994 / −1,810 (`main.py` +210 / −1,810; `game/`, `ui/`, `art/` +8,784, all new) |
| `tests/` | 20 | 8,385 | +8,385 (new) |
| `tools/` | 8 | 2,522 | +2,522 (new) |
| All | 50 | 19,939 | — |

Outside `collab-version/`, the Collab commits also changed `tools/route_bot.py` (+7, `c998ddf`) and `site/versions.json` (+2 / −2, `f5fb50d`).

## Tests

Command: `python3.12 -m unittest discover -s collab-version/tests -t collab-version`, run from a temp copy of the repo layout.

- Ran: **586**. Passed: **586**. Failed: **0**. Errors: 0. Skipped: 0.
- Time: 53.5 s (unittest's own figure; 53.7 s wall clock).
- The suite starts the game in a pty for some tests (`FI_TEST_FAST`). No processes were left over.

## Python 3.12 parse

Docker was running, so this ran in the `forgotten-island-term` image (Python 3.12.16), with the temp copy mounted read-only. `ast.parse` was run on every `.py` file with warnings shown.

- 50 files parsed. 0 syntax errors. 0 `SyntaxWarning`s.

## Launcher (`server/launch.py collab`)

Temp layout: copies of `server/`, `site/` (the manifest as it was before E7) and `collab-version/`. A pty was opened with `pty.fork`, the window size set with `TIOCSWINSZ`, and `python3.12 server/launch.py collab` started inside it.

**No input, about 6 s per size.**

| Size | Title screen | "Too small" pause | Traceback |
|---|---|---|---|
| 120×34 | yes: title art, How to play, and the centred prompt "What mode do you want text display to be: Manual, or Auto" | no | no |
| 100×30 | yes (same) | no | no |
| 80×24 | yes (same) | no | no |

The title is printed before the split-screen UI starts, so no size check runs while it is showing.

**Answering "manual", then Enter, about 9 s more.** This was added so the size check could be seen.

| Size | What appears | Traceback |
|---|---|---|
| 120×34 | Switches to the alternate screen: split screen, with story text on the left and the status box ("Health … HP") on the right | no |
| 100×30 | Pause screen: "Please make the window larger (need 120×34, now 100×30)" | no |
| 80×24 | Pause screen: "Please make the window larger (need 120×34, now 80×24)" | no |

**Piped input (`launch.py collab < /dev/null`, no pty).** The title and the mode prompt print. The first `input()` then gets end of file, and the game exits with an `EOFError` traceback from the mode prompt (`safe_input`, `collab-version/main.py` line 193), exit status 1. The game ends before the point where it picks a UI. A piped run with real input lines was not tried.

**Re-run with the round-2 manifest:** see the end of this file.

## Route bot

`make bot` calls `python3` (3.14 on this Mac). To follow the 3.12 rule, the same script was run directly, 9 times:
`python3.12 -B tools/route_bot.py --dir collab-version --route <A|B|C> --seed <1|2|3>`.

| Route | Seed 1 | Seed 2 | Seed 3 |
|---|---|---|---|
| A | STALLED at: "What mode do you want text display to be: Manual, or Auto" | STALLED (same) | STALLED (same) |
| B | STALLED (same) | STALLED (same) | STALLED (same) |
| C | STALLED (same) | STALLED (same) | STALLED (same) |

- Every run printed the title and How to play text. It then stopped with "unrecognized prompt; no output for 10s" after 10.1 s, with 0 path tries.
- **Cause.** The bot's prompt table expects the baseline wording "What mode do you want text display to be: Auto, or Manual" (`tools/route_bot.py` line 91). The Directed version asks "Manual, or Auto" (`collab-version/main.py` line 74). That wording came from the owner's title request in T9b (`ef97ca7`, Dec 9 19:10; COLLAB_LOG row 80).
- **UI the bot got.** The bot runs the game in a pty and, for a folder named `collab-version`, sets `FI_UI=plain` (`tools/route_bot.py` line 406, added in T9 `c998ddf`). So it gets the plain print/input UI, not the split-screen UI that players on the site see. This holds even though the bot input isn't piped: it is the environment variable, not piped stdin, that picks the plain UI here.
- **Python version.** The runs' bot checks in `docs/evidence/runs/RUN_CHECKS.md` ran on `python3` 3.14.2. The original and Repaired bot results in `docs/EVIDENCE_LOG.md` / `docs/bugfix-tickets/APPLIED.md` also ran on 3.14.2. These Directed runs used 3.12.
- The bot reached no route's story, so it says nothing about Routes A, B and C in the Directed version.

## Re-run with the round-2 manifest (Part E7)

The updated `site/versions.json` (new `labor` and `changes` for `collab`; `labor` for vA, vB and vC) was copied into the temp layout, and both pty checks were run again.

| Size | Title and mode prompt, no input | After "manual" + Enter | Traceback |
|---|---|---|---|
| 120×34 | yes | split screen with the status box | no |
| 100×30 | yes | "Please make the window larger (need 120×34, now 100×30)" | no |
| 80×24 | yes | "Please make the window larger (need 120×34, now 80×24)" | no |

The results match the first run. `python3.12 -m json.tool site/versions.json` passes. No launcher or game processes were left running.
