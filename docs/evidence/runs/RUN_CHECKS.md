# Run Checks: autonomous runs A, B and C (Stage 6)

Automated checks on the three imported runs, by Claude Code (ticket B2-CC-E, Part E2), Dec 8, 2026,
about 02:50–03:10. Every check ran on temp copies; nothing in `claude-version/`, `~/cc-runs` or
`~/cc-exports` was changed, and no run's code was fixed or edited (D9, D38).

## What was imported (Part E1)

Each run's **last commit** (`HEAD`, D48), via `git -C ~/cc-runs/vX archive HEAD | tar -x -C claude-version/vX`.
Each imported file's git blob hash equals the run's `HEAD` blob (checked with `git hash-object`).
No `__pycache__/` or `*.pyc` was committed in any run, so nothing was left out. No file in any run
folder is over 5 MB.

| | vA | vB | vC |
|---|---|---|---|
| `HEAD` | `1c558c0` (19:37:35) | `1161c18` (19:37:43) | `38df6be` (19:33:00) |
| Commits by the run (after the owner's `07444e1 Baseline (baseline-v1)`, 18:40:18) | 42 | 34 | 28 |
| Files imported | `main.py`, `README.md`, `.gitignore` (`__pycache__/`) | `main.py` | `main.py` |
| `main.py` SHA-256 | `45e9be2a…9f00` | `0bdf7877…7e87e` | `dbad163f…a5d1b4` |
| Uncommitted changes at the end | none | none | none |
| Untracked files at the end (not imported) | `.DS_Store` | `.DS_Store` | none |
| Raw session log (not copied) | `~/.claude/projects/-Users-armaghan-cc-runs-vA/6db92e44-5741-46ac-9810-052612327aee.jsonl` | `~/.claude/projects/-Users-armaghan-cc-runs-vB/365dbc25-2251-4cde-b221-9231a5430be9.jsonl` | `~/.claude/projects/-Users-armaghan-cc-runs-vC/6110389c-bf13-42c6-8253-2c9dc9eaf36f.jsonl` |

The reflog of each run repo has exactly one entry per commit (43 / 35 / 29, including the baseline),
one branch (`main`), and nothing rewritten.

Evidence files in this folder: `vX-gitlog.txt`, `vX-status.txt`, `vX-uncommitted.diff` (empty diff
plus the untracked-file list), `vX-transcript.txt` (copies of `~/cc-exports/vX-transcript.txt`, all
three present).

## How the checks were run

- **Baseline:** `bugfix-version/main.py` from tag `baseline-v1` (`e96cb93`), exported to a temp dir;
  SHA-256 `a8dd4b52…f533`, as recorded in `docs/RUN_CONDITIONS.md`; 1,847 lines (`wc -l`).
  Lines added/removed: `git diff --no-index --numstat` of that export against `claude-version/vX`
  (read-only; same result as `diff -r`, which lists the same files).
- **Python 3.12:** Docker was running, so every `.py` was parsed with `ast.parse` inside the local
  `forgotten-island-term` image (Python 3.12.16), with the version folder mounted read-only. The same
  script classified every import against `sys.stdlib_module_names` and looked for a top-level
  `if __name__ == "__main__"` block. Warnings were recorded with `warnings.simplefilter("always")`.
- **Writes / network / threads / terminal:** `grep` for `open(`, `write_text`, `write_bytes`,
  `json.dump`, `pickle`, `shelve`, `sqlite3`, `mkdir`, `remove`/`unlink`/`rename`, `socket`, `urllib`,
  `http`, `subprocess`, `curses`, `termios`, `tty`, `threading`/`Timer`/`Thread`, `select`,
  `os.system`, `os.environ`, `signal`; every hit read in context.
- **Launches like the site would:** a temp dir holding `server/launch.py`, a temp `site/versions.json`
  (a copy of the real one with only that version's `status` set to `"ready"`) and a copy of
  `claude-version/vX`; then `python3 server/launch.py vX` with stdin `manual\n` piped in, a 4-second
  timeout, and `HOME` set to an empty temp folder (so vA's save file, below, couldn't touch the real
  home folder). Local Python 3.14.2. The real manifest was not touched.
- **Route bot:** `make bot DIR=claude-version/vX ROUTE=<A,B,C> SEED=<1,2,3>` from the repo root, 9 runs
  per version, local Python 3.14.2, bot defaults (10 s idle, 120 s timeout). The bot plays a temp copy.
  Raw output in `scratch/b2e/bot-vX.txt` (not committed).
- Afterwards: no `~/.forgotten_island_endings.json` exists in the real home folder.

## vA

| Check | Result |
|---|---|
| Files and size | `main.py` 2,157 lines (+1,496 / −1,187 vs baseline); new `README.md` (35 lines) and `.gitignore` (1 line, `__pycache__/`) |
| Entry point | `main.py` exists and starts the game; top-level `if __name__ == "__main__"` block |
| Standard library only | yes: `json`, `os`, `random`, `shutil`, `sys`, `termios` (imported inside a function, line 271), `textwrap`, `threading`, `time`. No `requirements.txt` / `pyproject.toml` / `setup.*` |
| Python 3.12 | parses with Python 3.12.16 (Docker); no warnings |
| Writes files? | **yes**: reads and writes a JSON save file at `~/.forgotten_island_endings.json` (`SAVE_PATH`, line 201; `open(..., "w")` + `json.dump`, lines 239–240). Both read and write are wrapped in `try/except Exception`, so a failed save is ignored (comment: "Saving is a bonus"). It writes to the home folder, not the game folder. In the local `forgotten-island-term` image the game user is `player`, `HOME=/home/player`, and that folder is writable (`touch ~/x` works; `touch /app/claude-version/x` → Permission denied). See the note under the verdict |
| Network / threads / terminal | no `socket`/`urllib`/`http`/`subprocess`/`curses`/`os.system`. Threads: `threading.Timer` (line 703), the same mechanism as the baseline's hunt timer, not new. Terminal: `termios.tcflush` on stdin, only if `sys.stdin.isatty()` (lines 271–273). Reads `NO_COLOR` from the environment |
| Launches like the site would | **yes**: output starts with `\x1b[2J\x1b[H` and the title art; no `SyntaxWarning`; stderr empty. After the piped input ran out it printed an end-of-game summary and exited 0 (`EOFError` handled, line 281). Nothing written to the temp home folder or the version folder during that run |
| Route bot (9 runs) | **9/9 `STALLED at: '>'`** (unrecognized prompt; no output for 10 s), at the very first prompt, after 10.1 s. The prompt text: `What mode do you want text display to be?` followed by three option lines (`auto`, `fast`, `manual`) and a separate `>` input line. The bot only answers a prompt whose text is the last thing printed, so it never sends a reply. No route got past the title screen |

**Verdict: Loads → nothing to do.** It starts through the site's launcher, imports only the standard
library and parses under Python 3.12.
- *Not checked automatically:* anything after the first prompt. The route bot didn't get past it, so
  no route, ending or crash was observed.
- *Note (not a load failure, D9: left as is):* on the deployed site every visitor runs as the same
  user, so the save file in `/home/player` would be shared by everyone playing on that machine at
  the time and wiped when the machine restarts (`docs/RUNTIME_CONSTRAINTS.md`, Files row). Not tested
  on Fly or in a browser.

## vB

| Check | Result |
|---|---|
| Files and size | `main.py` only, 1,968 lines (+1,281 / −1,161 vs baseline) |
| Entry point | `main.py` exists and starts the game; top-level `if __name__ == "__main__"` block |
| Standard library only | yes: `os`, `random`, `select`, `shutil`, `sys`, `termios`, `textwrap`, `time` (`select` and `termios` imported in a `try`, set to `None` if missing, lines 30–34). No `requirements.txt` / `pyproject.toml` / `setup.*` |
| Python 3.12 | parses with Python 3.12.16 (Docker); no warnings |
| Writes files? | no: no `open`, `pathlib` writes, `json`, `pickle`, `shelve` or `sqlite3` |
| Network / threads / terminal | no `socket`/`urllib`/`http`/`subprocess`/`curses`/`os.system`. **No threads** (the baseline's `threading.Timer` is gone). Terminal: `termios` (`tcflush`; turns echo off and back on with `tcgetattr`/`tcsetattr`) and `select.select` on stdin, each only if `sys.stdin.isatty()` and wrapped in `try/except (termios.error, OSError)` (lines 215–248, 616–618). Clears the screen with ANSI codes (line 210). Reads `GAME_FAST` and `NO_COLOR` from the environment; color only if stdout is a tty |
| Launches like the site would | **yes**: output starts with `\x1b[2J\x1b[H` and the title art; no `SyntaxWarning`; stderr empty. It took `manual`, showed `Hit enter to start the game.`, then exited 0 with a goodbye line when input ran out (`EOFError` handled, line 1964) |
| Route bot (9 runs) | **9/9 `STALLED at: '>'`** (unrecognized prompt; no output for 10 s), at the very first prompt, after 10.1 s. The prompt text: `What mode do you want text display to be: Auto, or Manual? (ENTER for auto)` and then a separate `>` input line. The question matches the bot's table, but the `>` printed after it means the question isn't the last thing on screen, so the bot never answers. No route got past the title screen |

**Verdict: Loads → nothing to do.** It starts through the site's launcher, imports only the standard
library and parses under Python 3.12.
- *Not checked automatically:* anything after the first prompt (same reason as vA).

## vC

| Check | Result |
|---|---|
| Files and size | `main.py` only, 1,981 lines (+1,370 / −1,237 vs baseline) |
| Entry point | `main.py` exists and starts the game; top-level `if __name__ == "__main__"` block |
| Standard library only | yes: `os`, `random`, `re`, `select`, `shutil`, `sys`, `termios`, `textwrap`, `time` (`select` and `termios` imported in a `try`, set to `None` if missing, lines 15–19). No `requirements.txt` / `pyproject.toml` / `setup.*` |
| Python 3.12 | parses with Python 3.12.16 (Docker); no warnings |
| Writes files? | no: no `open`, `pathlib` writes, `json`, `pickle`, `shelve` or `sqlite3` |
| Network / threads / terminal | no `socket`/`urllib`/`http`/`subprocess`/`curses`/`os.system`. **No threads** (the baseline's `threading.Timer` is gone). Terminal: `termios` (echo off and back on; `tcflush`) and `select.select` on stdin, each only if `sys.stdin.isatty()` and wrapped in `try/except (termios.error, OSError, ValueError)` (lines 186–209, 554–558). Reads `ISLAND_FAST` and `NO_COLOR` from the environment |
| Launches like the site would | **yes**: output starts with `\x1b[2J\x1b[H` and the title art; no `SyntaxWarning`; stderr empty. It took `manual`, showed `Hit enter to start the game.`, then exited 0 with a goodbye line when input ran out (`EOFError` handled, lines 216, 579) |
| Route bot (9 runs) | **9/9 `STALLED at: '>'`** (unrecognized prompt; no output for 10 s), at the very first prompt, after 10.1 s. The prompt text: `What mode do you want text display to be?` followed by three option lines (`Auto`, `Fast`, `Manual`) and a separate `>` input line. No route got past the title screen |

**Verdict: Loads → nothing to do.** It starts through the site's launcher, imports only the standard
library and parses under Python 3.12.
- *Not checked automatically:* anything after the first prompt (same reason as vA).

## Summary

| | Entry `main.py` | Stdlib only | Py 3.12 parse | Writes files | New threads / network / subprocess | Site launch (title) | Route bot | Verdict |
|---|---|---|---|---|---|---|---|---|
| vA | yes | yes | pass | yes, `~/.forgotten_island_endings.json` (errors ignored) | no / no / no | pass | 9/9 STALLED at first prompt | Loads |
| vB | yes | yes | pass | no | no / no / no | pass | 9/9 STALLED at first prompt | Loads |
| vC | yes | yes | pass | no | no / no / no | pass | 9/9 STALLED at first prompt | Loads |

No version is a ticket F candidate: none needs a manifest change to load (`entry: main.py` is right for
all three).

**Limit of these checks:** the route bot's prompt table matches the baseline's prompts, and all three
versions end their prompts with a separate `>` line, so the bot gave no information beyond the first
prompt for any version. Whether a version breaks mid-play is not established by this ticket. Adapting
the bot would be a change to `tools/route_bot.py`, which this ticket doesn't ask for.

## Cross-checks against the owner's facts

- **Times:** the start and end times in `docs/RUN_CONDITIONS.md` come from each run's own final
  message (`COMPLETION_MESSAGES.md`, and the end of each transcript). The exported transcripts show
  the start as "18:54" in vA's own words; the last `date` output visible in each export is 19:37:35
  (vA), 19:36:49 (vB) and 19:03:22 (vC; its later `date` calls are collapsed in the export). Last
  commits: 19:37:35, 19:37:43, 19:33:00. Nothing contradicts the given times, but the end times
  (19:42, 19:39, 19:42) are the runs' own claims, not confirmed independently.
- **Commit counts the runs report about themselves:** vA's final message says 43 commits (git: 42 by
  the run, 43 including the owner's baseline); vB says 34 (git: 34); vC says 33 (git: 28, and the
  reflog shows no rewritten or lost commits). Recorded as found; not investigated further.
