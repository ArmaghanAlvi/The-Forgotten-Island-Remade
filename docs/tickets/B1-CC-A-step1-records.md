# B1-CC-A — Step 1 records: scaffolding, inventory, standard playthrough

**Breakdown 1:** Step 1, part 1c · **Run by:** Claude Code · **Commits:** none (the owner commits)

## Prompt that produced this ticket

**Original request for tickets:**
> Note that most of this can be done with Claude Code. There really is no reason for me to spend time manually doing all of this. I want you to write CC tickets for each part of this breakdown, then rewrite the breakdown with the tickets in mind. Of course, some parts like checking the repl, decisions, etc. should be manual, but all the code pasting and stuff is unecessary for me to do.
>
> However, I don't want CC committing anything. All commits will still be done by me (for now; the only time I want CC committing in this project is when we do the Claude versions A, B, and C).

**Follow-up that regrouped them (after Claude suggested three tickets with plan/auto labels):**
> Is having this many tickets necessary (as in, is there a reason for it)? Would reducing them reduce efficiency or output quality?
>
> I want you to rewrite the breakdown and the tickets.

Written by Claude (chat) in the ENGL290 Critical Making project, Dec 6, 2026.

## Run mode: **Auto mode**

**Why auto:** almost everything here is given content plus checks. The ground rules stop it touching the original or git, and nothing leaves your machine. Its mistakes would show up as wrong numbers in docs, which you review before committing.

Start Claude Code in auto mode (Shift+Tab cycles the modes), give the prompt below, and let it run to the end.

## How to run this ticket (for me, the owner)

1. **Before this ticket:** 1a (Replit check) is done, and you've tagged the original: `git tag original-frozen 3d01cdd`. The ticket files are in `docs/tickets/` (uncommitted is fine).
2. Start a **fresh** Claude Code session at the repo root.
3. Prompt: `Do the ticket at docs/tickets/B1-CC-A-step1-records.md. Follow its ground rules exactly.`
   Include in the same message: **which of decisions R1–R6 you accepted** (or changed), and **one or two sentences on what you found in Replit (1a)**.
   *(Optional: add "pause after each part" if you want to review and commit part by part.)*
4. When it reports back: read the report, run `git status` and `git diff`, do "My checks" at the bottom, then commit.

## Ground rules for Claude Code (non-negotiable)

1. **No git writes.** Don't `add`, `commit`, `tag`, `push`, `stash`, `reset`, `checkout`/`restore`/`switch`, `rebase`, `merge`, `rm`, `mv`, `clean`, or change git config, and don't try to get around this with `git -C`, scripts or aliases. Read-only git (`status`, `diff`, `log`, `show`, `rev-parse`, `ls-files`, `check-ignore`) is fine, and so is cloning the repo into a temp dir for a test. The owner makes every commit.
2. **`original-version/` is frozen.** Never modify it, and never run the game from inside it; copy `main.py` to a temp dir first. `make check-original` must print `OK` when you finish (once that target exists).
3. **Stay in scope.** Do what this ticket asks. If it conflicts with what you find in the code or repo, stop and ask instead of improvising.
4. **No installs, accounts or deploys** beyond what this ticket explicitly allows. Ask first.
5. **Throwaway files** go in `scratch/` (gitignored) or the OS temp dir. Stop every server, container and background process you started.
6. **Re-read each part of this ticket before starting it.** The ticket is long; don't work from memory of it.
7. **Log it.** For each part, append one entry to `docs/EVIDENCE_LOG.md` (format at the top of that file) with "Who did the work: Claude Code" and the ticket ID and part. Never edit earlier entries.
8. **Report back** with these headings, per part: *Changed files* · *What I verified* (commands and actual results) · *What I couldn't verify* · *Deviations from the ticket, and why*. End with a *Suggested commit message*.

## Context

ENGL290 (Digital Studies) critical-making project. `original-version/` holds the untouched 2022 text adventure (one file, `main.py`), frozen at the git tag `original-frozen` (commit `3d01cdd`). `bugfix-version/` is an identical copy, untouched until a later stage. This ticket sets up the repo's rules and records, then produces two documents every later stage depends on. Claude (chat) drafted them from a snapshot without being able to run everything. **Checking those drafts against the real code is the point**, and the corrections are evidence. No game code changes.

---

## Part A1 — Scaffolding and evidence log

1. **Check the freeze (read-only):** `git rev-parse --verify original-frozen` and `git show --stat --format='%h %s' original-frozen`. If the tag is missing, stop and report. If the tagged commit contains files outside `original-version/`, continue but list them in your report.
2. **`.gitignore`** at the repo root, with this content (merge if one exists):

```gitignore
# Video and other large evidence files stay out of git (and out of snapshots).
# Link them from docs/EVIDENCE_LOG.md instead.
docs/evidence/media/

# Generated by `make site`
site/downloads/

# Local snapshots (scripts/snapshot.sh also writes its own ignore file there)
snapshots/

# Throwaway scripts written by Claude Code (see CLAUDE.md)
scratch/

# Claude Code's per-machine permission settings
.claude/settings.local.json

# Python and OS junk
__pycache__/
*.pyc
.DS_Store
```

3. **`CLAUDE.md`** at the repo root, with this content. It holds standing rules for future Claude Code sessions here:

```markdown
# Working rules for Claude Code in this repo

This repo is an ENGL290 (Digital Studies) critical-making project: several versions of a
2022 Python text adventure, *The Forgotten Island*, playable side by side on a website.
The process is part of the evidence, so these rules matter as much as the code.

## Git: read-only
- Never run git commands that change repository state: no `add`, `commit`, `tag`, `push`,
  `stash`, `reset`, `checkout`/`switch`/`restore`, `rebase`, `merge`, `rm`, `mv`, `clean`, or
  config changes. Read-only commands (`status`, `diff`, `log`, `show`, `ls-files`,
  `check-ignore`) are fine, and so is cloning the repo into a temp dir for a test.
- When you finish, list the files you changed and suggest a commit message. The owner commits.
- `.claude/settings.json` denies the common git write commands as a backstop. Don't try to get
  around it (e.g. `git -C`, scripts, aliases); the rule above applies regardless.

## Protected folders
- Never modify anything in `original-version/`. Don't run the game from inside it: copy
  `main.py` to a temp dir first, so no `__pycache__` or other files appear there.
- Don't modify `bugfix-version/` unless a ticket explicitly says to.
- `make check-original` must print `OK` when you finish.

## Working style
- Tickets live in `docs/tickets/`. Do what the ticket asks and nothing else. If the ticket
  conflicts with what you find in the code, stop and ask.
- Don't install system packages (brew, apt, global pip/npm), create accounts, or deploy
  anything (`fly deploy`, Netlify, etc.) unless explicitly asked.
- Throwaway scripts go in `scratch/` (gitignored) or the OS temp dir.
- Don't leave servers or background processes running when you finish.
- When a ticket asks, append an entry to `docs/EVIDENCE_LOG.md` describing what you did
  ("Who did the work: Claude Code"). Never edit or delete earlier entries.
- Report honestly what you verified and what you couldn't.
```

4. **`.claude/settings.json`**, a backstop that denies git write commands and edits to `original-version/`. Before writing it, check the current Claude Code permission-rule syntax: run `/permissions`, or read the settings documentation if you can reach it. Adjust the rule format if it has changed, and say in your report what you checked. If `.claude/settings.json` already exists, merge. Intended content:

```json
{
  "permissions": {
    "deny": [
      "Bash(git add:*)",
      "Bash(git commit:*)",
      "Bash(git tag:*)",
      "Bash(git push:*)",
      "Bash(git reset:*)",
      "Bash(git restore:*)",
      "Bash(git checkout:*)",
      "Bash(git switch:*)",
      "Bash(git stash:*)",
      "Bash(git rebase:*)",
      "Bash(git merge:*)",
      "Bash(git rm:*)",
      "Bash(git mv:*)",
      "Bash(git clean:*)",
      "Bash(git config:*)",
      "Edit(original-version/**)",
      "Write(original-version/**)"
    ]
  }
}
```

   These rules take effect from the **next** session, so this ticket's own session relies on the ground rules.
5. **`Makefile`:** add `check-original` to the `.PHONY` line, then append this block (recipe lines indented with **tabs**):

```makefile
# Fail loudly if anything in original-version/ differs from the frozen tag.
check-original:
	@if git diff --quiet original-frozen -- original-version && [ -z "$$(git status --porcelain -- original-version)" ]; then \
		echo "OK: original-version matches the original-frozen tag."; \
	else \
		echo "CHANGED: original-version differs from original-frozen:"; \
		git status --short -- original-version; \
		git diff --stat original-frozen -- original-version; \
		exit 1; \
	fi
```

6. **Folders:** `docs/evidence/replit/`, `docs/evidence/playthroughs/`, `docs/evidence/media/` (gitignored) and `docs/notes/`. Add `.gitkeep` to any of these that are empty and committed.
7. **`docs/EVIDENCE_LOG.md`** from the draft below. Check the facts in the "Original frozen" entry with read-only git and correct them if they're wrong. Then add, in the owner's words from their prompt:
   - a *Replit check (1a)* entry, pointing to any files in `docs/evidence/replit/`;
   - a *Decisions R1–R6* entry. The decisions are: R1 browser terminal = ttyd (real terminal on a server) instead of Pyodide; R2 deployed Python 3.12 with `-W ignore::SyntaxWarning` and `TERM=xterm-256color`; R3 no web-port commit (the original stays byte-identical); R4 terminal server on Fly.io (region iad) plus the start screen on a static host; R5 one manifest `site/versions.json` for site and launcher; R6 collab folder `collab-version/`.
   - If the owner didn't give either fact, ask before writing that entry.

````markdown
# Evidence Log

Entry format: date, title, What / Who did the work / Evidence / Why it matters.

### 2026-12-06 — Repo laid out; snapshot command added
- **What:** I created the folder structure; Claude Code added `make snapshot` (`scripts/snapshot.sh`).
- **Who did the work:** me (structure), Claude Code (script)
- **Evidence:** `snapshot-01.zip`

### 2026-12-06 — Breakdown 1 and inventory drafted by Claude (chat)
- **What:** Claude read all of snapshot-01, drafted ORIGINAL_INVENTORY.md and
  STANDARD_PLAYTHROUGH.md, and recommended ttyd over Pyodide because Pyodide can't
  run the hunt's `threading.Timer`. It found the line-1269 crash on the fight branch.
- **Who did the work:** Claude (chat); I review and verify
- **Evidence:** project doc `claude/ENGL290_Breakdown_1.md`
- **Why it matters:** even the "preservation" stage was AI-assisted; that's part of the labor record.

### 2026-12-06 — Breakdown 1 turned into Claude Code tickets
- **What:** I asked Claude (chat) to turn the code-heavy parts of Breakdown 1 into Claude Code
  tickets. A first draft had eight tickets; I asked whether that many were needed, and we
  regrouped them into three (`docs/tickets/B1-CC-A`, `-B`, `-C`), split only where a manual
  step has to happen in between. Each ticket says whether to run it in auto mode or plan
  mode first. Claude Code does the file and code work; I make the decisions, play the game,
  and do every commit myself. Claude Code may not commit in this repo until the autonomous
  runs (A, B, C).
- **Who did the work:** me (decision), Claude (chat) (tickets)
- **Evidence:** `docs/tickets/`, `CLAUDE.md`
- **Why it matters:** how the labor is divided between me and two AI tools is itself part of the project.

### 2026-12-06 — Original frozen
- **What:** `original-version/` was committed on its own in `3d01cdd` ("Added original game files")
  and hasn't changed since. `bugfix-version/` is identical (`diff -r`). The snapshot tooling was
  committed separately in `d88b1fa`. I tagged `3d01cdd` as `original-frozen`.
- **Who did the work:** me
- **Evidence:** `git show --stat original-frozen`
- **Why it matters:** D2. Every later version is compared against this exact commit.
````

**A1 checks:**
- `make check-original` → `OK: original-version matches the original-frozen tag.`
- It fails when it should, in a **temp clone**: `d=$(mktemp -d) && git clone -q . "$d/r" && cp Makefile "$d/r/" && cd "$d/r" && echo x >> original-version/main.py && make check-original; echo "exit=$?"`. Expect `CHANGED` and a non-zero exit, then `rm -rf "$d"`.
- `git check-ignore -v docs/evidence/media/test.mp4 scratch/x.py .claude/settings.local.json` → all three are ignored.
- `make snapshot-dry-run` → nothing under `docs/evidence/media/` or `scratch/`.

---

## Part A2 — Original inventory, checked against the code

1. **`docs/ORIGINAL_INVENTORY.md`** from Draft A2-1 below. Verify **every factual claim**, working on a copy of `main.py` in a temp dir:
   - line count, SHA-256, and the counts (`storyLine` calls, `safeInput` prompts, `control.clear()` calls, `time.sleep` calls, `random.randint` calls, the total of literal sleep values);
   - every cited line number, and that the code there does what the draft says;
   - the widest ASCII-art blocks and their widths;
   - compiling with the local `python3` shows two `SyntaxWarning`s on 3.12+ and none with `-W ignore::SyntaxWarning`. Record the Python version (the owner is on macOS);
   - with `TERM` unset, clearing prints `TERM environment variable not set.` (pipe in `manual` plus Enters, using a timeout);
   - in a real pseudo-terminal (`pty`), a `threading.Timer` like the hunt's prints while `input()` is still waiting. Put this test in `scratch/`.
   Fix wrong numbers in place, fill in the "checked by Claude Code on" date, and list every correction.
2. **`docs/notes/PARKED_OBSERVATIONS.md`** from Draft A2-2. Confirm each bug by reading the code; don't run or fix anything. Correct or remove any that are wrong. **Don't look for additional bugs**: a later stage must find bugs independently, without this list.

**Draft A2-1: `docs/ORIGINAL_INVENTORY.md`**

````markdown
# Original Inventory — The Forgotten Island (2022)

Drafted by Claude (chat, Dec 6, 2026) from snapshot-01 · checked against the code by Claude Code
(ticket B1-CC-02) on: ____ · verified by me on: ____

## File facts
- Game: `original-version/main.py`, one file, 1,818 lines, UTF-8.
- SHA-256 (snapshot-01): `55da3d85056b0717b8649b3e718fee187260abbeded4a30b3cb66af384857dfa`
- Other files in the folder are Replit artifacts: `pyproject.toml`, `poetry.lock`, `VENV.md` (a Replit
  migration notice), and my `README.md`.

## Structure
- ~25 module-level globals hold all state (stats, time, inventory, endings).
- Five classes are used as namespaces only, never instantiated: `control`, `general`,
  `mechanics`, `story`, `endings`.
- Flow: `titleScreen()` runs at import → `story.intro()` → `story.startStory()` → branches.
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
| `os.system("clear")` | `control.clear()`, line 114 (18 calls) | a shell, the `clear` program and `TERM` | Works when `TERM` is set. Without `TERM` it prints "TERM environment variable not set." (checked) | No subprocesses; would need a shim |
| `time.sleep` pacing | 50 calls (93 s of fixed pauses) + every `storyLine` delay in auto mode | blocking sleep | Works natively | Needs blocking sleep in a worker |
| `threading.Timer` in the hunt | `mechanics.hunt()`, lines 334–356 | a real background thread that prints *while* `input()` is waiting | Works (tested in a pty: the Timer message prints during the blocked `input()`) | **Pyodide can't start threads → `RuntimeError` → hunt crashes** unless the adapter fakes Timer |
| Reaction-time window | lines 330–366 | `time.time()` around `input()`; hit only if Enter lands **0.3–0.5 s** after the prompt | Network round-trip shifts the window (small near the server) | No network delay |
| Type-ahead | hunt | Enter pressed during the wait is buffered → counts as "too early" | Terminal line buffering keeps this behavior | Depends on how stdin is implemented |
| ANSI italic `\x1B[3m…\x1B[0m` | line 1004 (first death's restart text) | a terminal that renders italic | xterm.js: check in the playthrough | Same |
| Combining character U+0333 (176×) | title-screen separator rows, lines 92 and 96 | font/terminal support for combining marks | Check how it renders | Same |
| ASCII-art width | widest: insanity-ending grid 135 cols (lines 1578–1600); title 81; New Beginnings 90 | a terminal at least ~135 columns wide, or the art wraps | Depends on browser width/font size | Same |
| Python 3.12+ warnings | lines 61, 1751 (`\_`, `\|` in art) | nothing; cosmetic | `-W ignore::SyntaxWarning` hides them (tested) | Same |
| Randomness (unseeded) | enemy type, combat AI, path choice, hunt delay, run chance | n/a | A fixed command list can't force one path (see the playthrough doc) | Same |

**Conclusion for Stage 2:** a real terminal on a server runs the file unchanged. Pyodide would need
the adapter to imitate three pieces of game behavior (Timer, clear, blocking I/O).

## Bugs noticed while reading
Kept in a separate file, `docs/notes/PARKED_OBSERVATIONS.md`, so the Stage 4 bug-fix walkthrough
can be told not to open it and find bugs on its own (D11). One of them matters for testing now:
**choosing "fight" crashes the original at line 1269**, so the Escape Ending can't be reached.
````

**Draft A2-2: `docs/notes/PARKED_OBSERVATIONS.md`**

````markdown
# Parked Observations (NOT bug-fix tickets)

Bugs noticed while inventorying the original (Dec 6, 2026). Nothing here is approved or fixed.
**Stage 4 note:** the bug-fix walkthrough session should be told NOT to open this file, so its
ticket list is independent (D11). Compare the two lists afterward; the overlap and the
differences are evidence.

- Line 1269: `control.storyLine("...")` is missing its `delay` argument → `TypeError` every time
  the player chooses **fight** (Branch 1). The Escape Ending is unreachable as written.
- Lines 693/706: the boss is named `"Gaurdian Beast"` but `cantRun` lists `"Guardian Beast"`, so
  running from the final boss can succeed. `combat()` then returns `None`, which isn't `False`,
  so the story continues as if you won.
- Line 1456: `choice == control.safeInput(...)` compares instead of assigning, so the cave/forest
  answer is ignored.
- Line 1523: `if day < 1:` can never be true, so the "It worked!" lines never print.
- Line 466: `("Stone Knife" and "Stone Ax" and "Bow") in inventory` only checks for the Bow.
- Line 317: `... or "Magic Spear"` is always true, so fishing never requires a spear.
````

**A2 checks:** every number in the inventory matches a command you ran (show them). `ls -a original-version` shows no new files.

---

## Part A3 — Standard playthrough, route check, `make play-local`

Context: the owner runs the same standard playthrough by hand on every version (D15). The game is random (enemy type, combat AI, the left/right path, hunt timing), so the playthrough is a **protocol**: fixed inputs plus rules for the random parts.

1. **`docs/STANDARD_PLAYTHROUGH.md`** from the draft below.
2. **Check the routes with a throwaway route runner** in `scratch/` (not committed):
   - Run a temp copy of `main.py` under `pty`. The wrapper may seed `random` and stub `time.sleep` **in the wrapper only**, e.g. `python3 -c "import random,time,runpy,sys; random.seed(int(sys.argv[1])); time.sleep=lambda s: None; runpy.run_path(sys.argv[2], run_name='__main__')" SEED main.py`. Never edit the game.
   - Answer prompts by matching their text, following the protocol. A bot's hunt will be "too early"; that's fine.
   - Run each route with at least 5 seeds. Expected: A reaches the New Beginnings ending art and "1/3 endings"; B ends in the line-1269 `TypeError` traceback; C reaches the day-restart text containing the italic code `\x1b[3m`.
   - If a fixed input sequence fails (for example, crafting says there aren't enough materials), fix the doc and explain the change. If an outcome differs only because of randomness and the rules don't cover it, **propose** a rule change in your report rather than silently editing.
3. **`make play-local`** (add it to `.PHONY` too), for the owner to record human playthroughs:
   - `make play-local ROUTE=A` (or `B`, `C`); prints usage and fails on a missing or invalid `ROUTE`;
   - copies `original-version/main.py` to a fresh temp dir and runs it there;
   - prints `python3 --version` first, then records with `script` to `docs/evidence/playthroughs/original-local-route<ROUTE>.txt`. The owner is on **macOS** (`script -q FILE cmd…`); also support Linux (`script -q -c "cmd" FILE`);
   - refuses to overwrite an existing transcript, and supports a suffix such as `RUN=2`;
   - test it non-interactively as far as possible (usage error, refusal, OS branch), with test output in a temp dir, not `docs/`.
4. **`docs/evidence/playthroughs/TEMPLATE.md`**: just the "What to record for every run" block from the doc.

**Draft: `docs/STANDARD_PLAYTHROUGH.md`**

````markdown
# Standard Playthrough (D15)

Every version gets the same three routes. Inputs in `code` are typed exactly.
"Enter" means press Enter at an (ENTER) / "Hit enter" prompt.
Routes are written against the ORIGINAL; later versions may diverge. When a prompt
doesn't exist, note it and do the closest equivalent.

## Rules for random parts
- **Combat:** `attack` every turn. If your HP is ≤ 8, `heal` instead. Never `run`
  (running from the final boss is a known exploit in the original; see the inventory).
- **Left/right path:** always `left`. If it was wrong, fight (combat rule), then `left` again.
- **Death mid-route:** note where and why, then replay the new day from Event 1
  with the same inputs until you're back on the route.
- **Hunt:** press Enter at a normal reaction speed when "Hit enter to shoot!" appears.
  Two hunts happen in the shared opening and a third in Route A; record each result.

## Shared opening (all routes)
1. Mode prompt: Route A `auto` · Routes B and C `manual`. Then Enter to start.
2. Intro: Enter at each prompt (manual) or wait (auto).
3. Event 1, three actions:
   - `manage resources` → `collect` → `sticks` → `stone` → `collect` → `sticks` → `stone`
   - `manage resources` → `collect` → `sticks` → `vines` → `craft` → `stone spear`
   - `manage resources` → `craft` → `bow` → `craft` → `stone knife`
   - Enter at "Hit enter to continue"
   (End state: Stone Spear (4 dmg), Bow, Stone Knife.)
4. Event 2: `beach` → action `hunt` → `hunt` → shoot (hunt #1) →
   `beach` → `hunt` → `hunt` → shoot (hunt #2) → then `forest`.
5. Forest fight: combat rule.
6. Event 3: path rule (`left`), then action `status` (record what it shows), then Enter.
7. `investigate` (Route C: `run` instead; see below).

## Route A — talk → New Beginnings ending (auto mode)
8. `talk` → Enter through the village → `village` (receive Magic Tunic + Magic Spear).
9. Mysterious-forest fight: combat rule.
10. Cave/forest prompt: `cave`. Then Enter at each "Inspect more closely" (4 times).
11. Action: `hunt` → `hunt` → shoot (hunt #3). Enter.
12. Volcano boss: combat rule.
13. Ending art + "1/3 endings". Prompt: `continue` → watch the restart text
    (the day restart wipes your inventory) → close the terminal at the first action prompt.

## Route B — fight (manual mode)
8. `fight` → Enter through the capture scene.
   **Original expected result:** crash with a Python traceback ending in
   `TypeError: ... storyLine() missing 1 required positional argument: 'delay'`.
   Record exactly what the terminal shows and what happens after (does the
   process exit? what does the page show?).
   If a version does NOT crash: continue with straight/right/left = `right`, then
   action `status`, and record the ending reached.

## Route C — run → death → day restart (manual mode)
7. `run` → Enter through the death text.
8. Day-restart text: check the word "remember" is in *italics*.
9. At the first action prompt: `asdf` (expect "Invalid input"), then `help`
   (expect the help text and a 10 s pause), then `status`.
10. Close the browser tab / terminal while the game is waiting for input.

## What to record for every run
Copy this block into `docs/evidence/playthroughs/<version>-<where>-<route>.md`:

```
Version: original | Where: local terminal / browser (local) / browser (deployed)
Date: | Python: | Browser + OS:
Route: A / B / C | Mode: auto / manual | Outcome:
Hunts: #1 ___ #2 ___ #3 ___ (Route A only)  (hit / too early / got away)
Screen clears work? | "remember" in italics? | Underline row renders? |
Widest art wraps? | Traceback visible (Route B)? | What happens when the game exits? |
Pacing compared with local / Replit:
Anything surprising:
```
````

**A3 checks:** a route × seed → outcome table in your report and log entry; `make play-local` with no `ROUTE` exits non-zero with usage.

---

## Final checks (whole ticket)

- `make check-original` → `OK`.
- `git status --short` shows only files this ticket created or changed (plus `docs/tickets/` if it's uncommitted).

## My checks (owner)

- Read `CLAUDE.md` and `.claude/settings.json` line by line. They're standing instructions, and they must **not** be copied into the isolated vA/vB/vC run folders in Stage 6.
- Read the inventory and fill in "verified by me on". Skim the playthrough inputs, since you'll type them next.
- After committing, test the backstop: start a new Claude Code session and ask it to run `git add CLAUDE.md`. It should be refused by the permission rules. If it isn't, tell Claude (chat).
- Suggested commit (one, or one per part): `Step 1 records: scaffolding, CLAUDE.md, inventory, standard playthrough`
