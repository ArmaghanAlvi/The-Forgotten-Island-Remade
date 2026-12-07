# Ticket B2-CC-A — Clean the bug-fix folder, promote the route bot, prepare the walkthrough folder

## Prompt that produced this ticket

> Go

(Sent Dec 7, 02:32, after the Dec 7 decisions recorded in roadmap D28–D41.)

---

## Run mode: **Auto mode** (desktop app is fine; this runs in the main repo)

**Why auto is fine:** the deletions are four named files, the route bot is a promotion of a script that already works, and every part has a check. Nothing is deployed and nothing is committed.

**When:** after Step 0 (prep), before the walkthrough session.

---

## Before running: fill in the facts

Paste this as your prompt, with each `<…>` replaced:

```text
Run ticket docs/tickets/B2-CC-A-clean-and-route-bot.md. Follow its ground rules exactly. Step 0 facts:
- CLI version after brew upgrade: <e.g. 2.1.3xx>
- CLI can select Opus 5.5 with: <--model claude-opus-5-5 / --model opus / no>
- github MCP removed: <yes>. `claude mcp list` now shows: <No MCP servers configured / …>
- Google Drive (claude.ai connector) listed in a CLI session's /status or /mcp: <no / yes, hidden with ENABLE_CLAUDEAI_MCP_SERVERS=false / yes, disabled via /mcp>
```

---

## Ground rules

1. **No git writes.** The owner commits. Read-only git is fine.
2. Never touch `original-version/`. `make check-original` must print `OK` at the end.
3. You may modify `bugfix-version/` **only** as Part A1 says.
4. Throwaway files go in `scratch/` or the OS temp dir. Never run a game from inside a version folder; copy it to a temp dir first.
5. Create nothing outside the repo except `~/cc-walkthrough/` (Part A3).
6. **Report back:** what changed per part, every check's result, anything you couldn't verify, and the two suggested commits at the end of this ticket.

---

## Part A1 — Clean `bugfix-version/` (D30)

1. Confirm `bugfix-version/` holds exactly `main.py`, `README.md`, `VENV.md`, `pyproject.toml`, `poetry.lock`, and that its `main.py` has the same SHA-256 as `original-version/main.py`. If anything differs, **stop and report**.
2. Delete `bugfix-version/pyproject.toml`, `bugfix-version/poetry.lock`, `bugfix-version/VENV.md`, `bugfix-version/README.md` with plain `rm` (not `git rm`).
3. Check nothing in the repo depends on those four files in `bugfix-version/` (grep `server/`, `site/`, `Makefile`, `Dockerfile`, `.dockerignore`, `scripts/`). Report any hit; don't change it.
4. Check: `bugfix-version/` now holds only `main.py`, hash unchanged.

**Why:** the bug-fix version is a clean copy of the original; these files were Replit-only or redundant. The originals stay in `original-version/`.

## Part A2 — Promote the route bot to `tools/route_bot.py` (D33)

Start from `scratch/route_runner.py` (and the options in `scratch/variants.sh` if useful). Keep its approach: play a **temp copy** of a version folder in a pty, seed `random` and stub `time.sleep` **in a wrapper only**, answer prompts by their text according to `docs/STANDARD_PLAYTHROUGH.md`.

Requirements:
- **Interface:** `python3 tools/route_bot.py --dir <version folder> [--entry main.py] --route A|B|C --seed N`, and `--matrix` to run the Part A3 (Breakdown 1) set: Route A seeds 1–12, Routes B and C seeds 1–6. Print a one-line result per run and a summary table at the end.
- **Works on any version folder:** copy the whole folder to a temp dir, run the entry file there with that folder as the working directory and on `sys.path` (so multi-file versions can import their own modules). Never write into the version folder.
- **Route B continuation:** if the fight branch doesn't crash, continue as the playthrough doc says (`right`, then `status`) and record the ending reached.
- **Outcome classes:** `ENDING <name>` (with the "N/3 endings" text if shown), `INSANITY`, `CRASH` (exit code 2; include the last traceback line), `STALLED` (exit code 3).
- **Stall reporting, not crashing:** if the game shows a prompt the bot doesn't recognize, or produces no output for a set time (default 10 s, flag `--idle`), stop that run and report `STALLED at: <the prompt text>` plus the last 15 lines of output. Also an overall per-run timeout (default 120 s). Later versions may change prompts; where the bot stalls is a finding.
- **Usage doc** in the module docstring. Standard library only.
- Add Makefile targets: `make bot DIR=<folder> ROUTE=<A|B|C> SEED=<n>` and `make bot-matrix DIR=<folder>`.

Checks (report each):
1. `make bot-matrix DIR=bugfix-version` reproduces the Breakdown 1 Part A3 table in `docs/EVIDENCE_LOG.md` seed for seed (same outcome class per route × seed). List any difference.
2. **Continuation:** in a temp copy only, patch line 1269 so `storyLine` gets a delay argument; Route B should now continue past the capture scene. Report where it ends. Delete the temp copy.
3. **Stall detection:** in a temp copy only, change the text of one prompt the bot relies on; the bot should report `STALLED` with that prompt, not crash. Delete the temp copy.
4. `make check-original` → `OK`; `git status` shows nothing new inside `bugfix-version/` or `original-version/` from bot runs.

Leave `scratch/route_runner.py` where it is.

## Part A3 — Walkthrough folder outside the repo (D31)

1. If `~/cc-walkthrough` already exists, **stop and report**.
2. Create `~/cc-walkthrough/` and copy **only** `bugfix-version/main.py` into it (after Part A1). Nothing else: no `CLAUDE.md`, `.claude/`, docs, tools or tickets.
3. Checks: the folder holds exactly `main.py` with the expected SHA-256; there's no `CLAUDE.md`, `CLAUDE.local.md` or `.claude/` in `~/cc-walkthrough`, `~` or `/Users`; `git -C ~/cc-walkthrough rev-parse --is-inside-work-tree` fails (it isn't inside any git repo).

## Part A4 — Evidence-log entries (append, in this order)

Use the format at the top of `docs/EVIDENCE_LOG.md`. Date = today.
1. **"Run environment prep (Step 0)":** the Step 0 facts from the owner's prompt. Who: Owner. Also note the CLI's default model is Sonnet (`~/.claude/settings.json`), so runs set the model explicitly (D36), and that the global config was checked and documented, not cleared (D39).
2. **"Bug-fix version cleaned (D30)":** the four files removed and why; `main.py` unchanged. Who: Claude Code (ticket B2-CC-A), decision by Owner. Why it matters: "clean" is a value judgment; A/B/C and Collab won't see the 2022 README.
3. **"Route bot promoted to tools/ (D33)":** interface, outcome classes, and the four check results. Who: Claude Code (ticket B2-CC-A).
4. **"Walkthrough folder prepared (D31)":** location, contents, isolation checks, and why (six repo docs reveal known bugs). Who: Claude Code (ticket B2-CC-A).

---

## Your checks after it runs

```bash
make check-original
ls bugfix-version            # expect: main.py only
git status --short
ls ~/cc-walkthrough          # expect: main.py only
```
- **All as expected:** commit in two steps:
  ```bash
  git add bugfix-version && git commit -m "Clean bugfix version: remove Replit-only files (D30)"
  git add tools Makefile docs/EVIDENCE_LOG.md docs/tickets && git commit -m "Add route bot tool, walkthrough prep and Breakdown 2 tickets"
  ```
- **The matrix check doesn't match the Part A3 table, or anything else changed:** don't commit. Bring the report here.
