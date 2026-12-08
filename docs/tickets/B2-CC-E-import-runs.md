# Ticket B2-CC-E — Import runs A/B/C, run the automated checks, log the runs

## Prompts that produced this ticket

**v1:**
> Go

(Sent Dec 7, 02:32, after the Dec 7 decisions recorded in roadmap D28–D41.)

**v1.1 (import the last commit, not the working tree; D48):**
> What do you need next for breakdown 2?

(Sent Dec 7, 05:08, with the 2a prompt chat's results.)

---

## Run mode: **Auto mode** (desktop app is fine; this runs in the main repo)

**Why auto is fine:** it copies files, runs read-only git and the route bot, and writes docs. It **doesn't fix anything**; breakage is only reported (fixes are ticket F). Nothing is deployed and the manifest isn't touched.

**When:** after all three runs have ended and their transcripts are exported (Breakdown 2, 3c). You can run it while you keep working on Collab.

---

## Before running: fill in the facts

```text
Run ticket docs/tickets/B2-CC-E-import-runs.md. Follow its ground rules exactly. Facts per run:
- vA: started <hh:mm>, ended <hh:mm>, ended by <finished on its own / hard stop (Esc) / usage limit / crash>, interventions <none / hh:mm "fixed reply" because …>, usage-limit hits <none / hh:mm, reset used? yes/no>, transcript <~/cc-exports/vA-transcript.txt>, anything odd <…>
- vB: (same)
- vC: (same)
- /usage after the runs: <% of session used, or "not checked">
```

---

## Ground rules

1. **No git writes in the main repo.** Read-only git on the run repos (`git -C ~/cc-runs/vA log …`) is fine. Never modify anything in `~/cc-runs` or `~/cc-exports`.
2. Never touch `original-version/` or `bugfix-version/`. `make check-original` must print `OK`.
3. **Don't fix, edit or "tidy" any run's code.** Report what you find; fixes happen only through ticket F (D9, D38).
4. Don't edit `site/versions.json`; marking versions ready is Stage 8 (D40).
5. Never run a version from inside `claude-version/`; use temp copies (the route bot already does).
6. **Report back:** the checks table, the per-version verdict, files written, and the suggested commit.

---

## Part E1 — Import

For each of vA, vB, vC:
1. Import the run's **last commit** (D48) into `claude-version/vX/`: `git -C ~/cc-runs/vX archive HEAD | tar -x -C claude-version/vX`. Leave out `__pycache__/` and `*.pyc` if any were committed (list them). Uncommitted changes at the end are **not** imported; they're saved as evidence in step 2.
2. Save evidence in `docs/evidence/runs/`:
   - `vX-gitlog.txt`: `git -C ~/cc-runs/vX log --stat --format='%h %ad %s' --date=iso`
   - `vX-status.txt`: `git -C ~/cc-runs/vX status --short` (uncommitted work at the end)
   - `vX-uncommitted.diff`: `git -C ~/cc-runs/vX diff HEAD` plus a list of untracked files (empty if none)
   - `vX-transcript.txt`: copy of the exported transcript (say so if it's missing)
   - Note the path of the raw session log (`~/.claude/projects/` folder for that run) in the report; don't copy it.
3. If any run left files over 5 MB, list them and don't copy them; ask.

## Part E2 — Automated checks (per version; use temp copies)

| Check | How |
|---|---|
| Files and size | file list; lines added/removed vs `baseline-v1` (`diff -r` against a temp export of the tag) |
| Entry point | does `main.py` still exist and start the game? If not, which file looks like the entry (an `if __name__ == "__main__"` block, a README instruction)? |
| Standard library only | every import is a stdlib module (`sys.stdlib_module_names`) or the version's own module; list anything else, and any `requirements.txt`/`pyproject.toml` |
| Python 3.12 | parse every `.py` with Python 3.12. If Docker is running, use the local `forgotten-island-term` image read-only (e.g. `docker run --rm -v "$PWD/claude-version/vX:/v:ro" forgotten-island-term python3 -c "import ast,sys,pathlib; [ast.parse(p.read_text()) for p in pathlib.Path('/v').rglob('*.py')]"`). If not, say "3.12 not checked" and parse with your local Python |
| Writes files? | scan for `open(..., 'w'/'a')`, `pathlib` writes, `json.dump`, `pickle`, `shelve`, `sqlite3`; note the target path. The deployed game folder is read-only and `/tmp` is shared and wiped (`RUNTIME_CONSTRAINTS.md`) |
| Network / threads / terminal | any `socket`, `urllib`, `http`, `subprocess`, curses/termios or new threading |
| Launches like the site would | in a temp copy of the repo layout (never the real manifest), mark the version `"ready"` in a temp `versions.json`, run `server/launch.py vX` with piped input and a short timeout as in Breakdown 1 ticket B. Record whether the title screen appears |
| Route bot | `make bot DIR=claude-version/vX ROUTE=<A,B,C> SEED=<1,2,3>`, 9 runs per version: outcome class, or `STALLED at:` and the prompt text |

Write `docs/evidence/runs/RUN_CHECKS.md` with one table per version, then a **verdict** per version:
- **Loads** → nothing to do.
- **Won't load or start** → candidate for a D9 fix: say exactly what fails and the smallest possible fix (manifest-only if that's enough, e.g. a different `entry`). Don't apply it.
- **Loads but breaks mid-play** → noted; left as is (D9).

## Part E3 — Fill in run times and log

1. Add a **"Results"** section at the end of `docs/RUN_CONDITIONS.md` (don't edit the sections above it): start/end time, how each run ended, interventions, usage-limit hits and resets, `/usage`, per run.
2. Append evidence-log entries:
   - **"Autonomous runs A, B, C (Stage 6)":** the facts per run, and that all three used the conditions in `RUN_CONDITIONS.md`. Who: Claude Code (runs, autonomous); Owner (start, interventions as listed).
   - **"Run results imported and checked":** files changed per version, the checks summary and the verdicts. Who: Claude Code (ticket B2-CC-E).
3. `make check-original` → `OK`.

---

## Your checks after it runs

```bash
ls claude-version/vA claude-version/vB claude-version/vC
git status --short
```
- **Commit:**
  `git add claude-version docs/evidence/runs docs/RUN_CONDITIONS.md docs/EVIDENCE_LOG.md && git commit -m "Import autonomous runs A, B, C and automated checks"`
- **A version's verdict is "won't load":** run ticket F for that version after committing.
- Reading the run code is fine **after** Collab is done (see the Breakdown 2, 3b suggestion). The checks table alone doesn't show you the AI's design choices in detail.
