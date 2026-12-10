# Structure and size counts, all versions (for `docs/COMPARISON.md`)

Counted by Claude Code at wrap-up (ticket B3-CC-E v2), Dec 10, 2026, with Python 3.12.16 `ast`. `original-version/` was only read (parsed, never run). Nothing was changed in any version folder.

## Method

- **Files:** `.py` files under the version folder, not counting `__pycache__/`.
- **Functions:** every `def` / `async def` at any level, including methods and nested functions (`ast.FunctionDef` / `ast.AsyncFunctionDef` nodes).
- **Classes:** every `class` at any level (`ast.ClassDef` nodes).
- **Top-level modules / packages:** `.py` files and folders directly inside the version folder.
- **Lines:** newline count of each `.py` file (same as `wc -l`).
- **Lines vs baseline:** the baseline is `bugfix-version/main.py` at tag `baseline-v1` (1,847 lines). Repaired is measured against the original instead.
  - Runs: from `docs/evidence/runs/RUN_CHECKS.md` (`git diff --no-index --numstat` against the baseline).
  - Repaired vs original: from the manifest's labor field (+42 / −13).
  - Directed game code: `git diff --no-index --numstat` of the baseline against `collab-version/main.py` (+210 / −1,810). Every line in the other game-code files (`game/`, `ui/`, `art/`, 8,784 lines) is counted as added, because those files have no counterpart in the baseline. So code moved out of `main.py` into `game/` counts as removed from `main.py` and added in `game/`.
  - Directed tests and tools: new files only, counted as added lines (+n).

## Counts

| Version | `.py` files | Functions | Classes | Top-level modules / packages | Lines (`.py`) | Lines vs baseline |
|---|---|---|---|---|---|---|
| Original (`original-version`) | 1 | 19 | 5 | 1: `main.py` (folder also holds `README.md`, `VENV.md`, `poetry.lock`, `pyproject.toml`) | 1,818 | baseline is +42 / −13 against it (Repaired) |
| Repaired (`bugfix-version`) | 1 | 19 | 5 | 1: `main.py` | 1,847 | is the baseline; +42 / −13 vs original |
| Run A (`claude-version/vA`) | 1 | 61 | 7 | 1: `main.py` (+ `README.md`, `.gitignore`) | 2,157 | +1,496 / −1,187 |
| Run B (`claude-version/vB`) | 1 | 50 | 7 | 1: `main.py` | 1,968 | +1,281 / −1,161 |
| Run C (`claude-version/vC`) | 1 | 51 | 6 | 1: `main.py` | 1,981 | +1,370 / −1,237 |
| Directed (`collab-version`), all | 50 | 1,543 | 218 | 6: `main.py`, `game/`, `ui/`, `art/`, `tests/`, `tools/` | 19,939 | see the split below |
| Directed: game code (`main.py`, `game/`, `ui/`, `art/`) | 22 | 562 | 58 | 4: `main.py` + packages `game/` (6 modules), `ui/` (11 modules), `art/` (1 module) | 9,032 | +8,994 / −1,810 (`main.py` +210 / −1,810; other game files +8,784) |
| Directed: `tests/` | 20 | 857 | 150 | 1 package (19 test modules + `__init__.py`) | 8,385 | +8,385 (new) |
| Directed: `tools/` | 8 | 124 | 10 | 1 folder (8 scripts, no `__init__.py`) | 2,522 | +2,522 (new) |

Structure, baseline → version (functions / classes / `.py` files): baseline 19 / 5 / 1. Original 19 / 5 / 1. Run A 61 / 7 / 1. Run B 50 / 7 / 1. Run C 51 / 6 / 1. Directed game code 562 / 58 / 22.

**Directed modules.**
- `game/`: `endings`, `flow`, `mechanics`, `state`, `story`, `ui_api`.
- `ui/`: `combat_view`, `hunt_view`, `layout`, `loop`, `menus`, `plain`, `scene_pane`, `story_pane`, `term`, `tui`, `widgets`.
- `art/`: `scenes`.
- `tools/`: `art_html`, `compose_art`, `demo_combat`, `demo_engine`, `demo_hunt`, `demo_menus`, `demo_panes`, `preview_art`.

Parsing original and Repaired prints the two `SyntaxWarning: invalid escape sequence` lines already recorded for the 2022 ASCII art. Directed's 50 files parse with no warnings (`COLLAB_CHECKS.md`).
