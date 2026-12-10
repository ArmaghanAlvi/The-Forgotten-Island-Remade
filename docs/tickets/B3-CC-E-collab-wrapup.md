# Ticket B3-CC-E — Collab wrap-up: evidence, run-file audit, checks, manifest round 2, comparison table (v2)

## Prompts that produced this ticket

**v1 (Dec 7):**
> If there's nothing blocking it, draft the full Breakdown 3. Note that I'll move to a fresh chat for it while this one will continue for Breakdown 2, so include any important context with that in mind.

(Full prompt quoted in `B3-CC-A-integrate-round1.md`.)

**v2 (Dec 10, 09:43, in a new chat, after a status check of `snapshot-05.zip`):**
> Alright here is the current settings.json: [the git deny rules only, with a trailing comma after the last rule, and the `worktree.baseRef` block]
> And the local one: [three `allow` entries: a scratchpad Python script, `make check-original *`, the collab-version unittest command]
> Give me everything that needs to be done from here to the end of step 8.

**What changed in v2 and why:** v1 assumed the D44/D45 setup: deny rules keeping the session out of the run files, a kickoff message, and `COLLAB_LOG.md` filled in during the session. Collab actually ran under **D50**: the owner's normal workflow, with no deny rules and no kickoff message. A UX overhaul kit (`ux-kit/`: CLAUDE.md rules, settings rules, tickets T0–T12, `MERGE.md`, `docs/ux-overhaul/UI_CONTRACT.md`) was run as parallel Claude Code sessions in worktrees on a `ux-overhaul` branch. The branch was merged into `main` (`03f6dfc`) and the repo rules were restored (`635eee3`). Collab was then marked ready (`f5fb50d`), and Fly (v3) and Netlify were redeployed around Dec 10, 02:30, without a log entry. The git deny rules were lifted during the overhaul, so some commits were made by Claude Code. As a result, v2:
- finds the Collab sessions itself instead of being given a list;
- adds a **run-file access audit** of every Collab session log, the only evidence of whether D43 held under D50;
- **rebuilds** `COLLAB_LOG.md` from the logs, with "not stated" wherever the owner gave no reason;
- records the process facts: who ran git writes, and the CLAUDE.md/settings changes and their restore;
- splits line counts into game code, tests and tools, and launches Collab in a real pty (its terminal UI needs one; piped input gets the plain UI).

---

## Run mode: **Plan mode first, then auto**

**Why plan first:** this ticket decides how the Collab record is reconstructed (which sessions count, who gets credited with each proposal, how coarse the Changes table is) and writes the comparison the statement leans on. All of those are framing choices. Bring the plan to a chat, send back revisions, then switch to auto mode.

**When:** after Breakdown 3b Step 1 (rules restored and committed). Start a **new** desktop session in the project root so the restored settings load. Worktree toggle **off**.

---

## Before running: fill in the facts

```text
Run ticket docs/tickets/B3-CC-E-collab-wrapup.md (v2). Follow its ground rules exactly. Facts:
- Collab period: from <date/time, e.g. Dec 8 after the Collab setup commit> to <date/time of commit 635eee3, or "use the commit times">
- Collab session IDs, if I have them: <ids / "find them">
- Where the ux-kit (UX tickets T0–T12, MERGE.md, UI_CONTRACT.md, the CLAUDE.md and settings rules) came from: <e.g. "written by Claude in my claude.ai Collab chat from my requests; I copied it into the repo">
- The claude.ai Collab chat: <link, or "not saved">; what it contributed: <one or two sentences>
- Time spent (my estimate): <…>
- The collab summary in versions.json ("A split-screen remake…") was written by: <me / Claude Code / Claude (chat)>. Do with it: <keep as is / keep with "[Placeholder, D46]" in front / replace with the ticket's placeholder>
- Docker running: <yes / no>
- Anything odd: <none>
```

---

## Ground rules

1. **No git writes.** The owner commits.
2. Never touch `original-version/`. Don't change any version's code, tests or tools (`bugfix-version/`, `claude-version/`, `collab-version/`, `TFI-art-tools/`). Don't edit `CLAUDE.md` or `.claude/`.
3. Change only these: `site/versions.json` (the fields in Part E7), `docs/COMPARISON.md` (new), `docs/collab/COLLAB_LOG.md` (fill the Sessions, Changes and Summary sections and add "Process notes"; keep the header lines above "## Sessions" exactly as they are), files under `docs/evidence/collab/` (new), and `docs/EVIDENCE_LOG.md` (append only).
4. **Facts, not verdicts.** Never rank versions or call one "better". Never invent a reason for a decision: if the log doesn't show the owner's reason, write "not stated".
5. Quote the owner's words briefly (at most one sentence per row). Don't paste run code or run output into any report or doc; describe it in one line instead.
6. Run Python with `python3.12` (the server runs 3.12; this Mac's `python3` is 3.14). Work on temp copies for anything that runs a version. `make check-original` → `OK` at the end. Don't deploy, and don't leave processes running.

## What the plan must show (plan mode)

1. The **candidate session table** from E1 and which sessions you propose to include, with the reason for each.
2. The **attribution rules** and the **granularity** of the Changes table (E4). Suggest one row per ticket (T0–T12, MERGE) plus one row per later request, and give 3 sample rows.
3. The **audit patterns** (E3) and how you'll tell a tool result that returned *content* apart from one that returned *paths only*.
4. The **summary choice** for `collab` (per the facts) and the `changes` list's length and wording rule (E7).
5. The **COMPARISON.md** row list (E8) and how each number is computed.
6. Anything in the facts that conflicts with what you find.

## Part E1 — Find the Collab sessions

1. List every `.jsonl` under `~/.claude/projects/` in any folder whose name contains `The-Forgotten-Island-Remade`, including subagent logs in subfolders. Record for each: session ID, size, first and last timestamp, the `cwd` value(s) (repo root or `.claude/worktrees/<name>`), the `gitBranch` value(s) if present, and the first 100 characters of the first owner message.
2. Get the Collab window: the end of the Collab setup session (ticket B3-CC-C, Dec 8) to `git show -s --format=%ci 635eee3`, unless the facts say otherwise. Include the session that made `f5fb50d` (Mark collab version ready) if a Claude Code session made it.
3. **Exclude:** sessions that ran other tickets (B3-CC-A/B/C), sessions outside the window, and this wrap-up session.
4. Write the table to `docs/evidence/collab/SESSIONS.md` with an Included column (yes / no + reason).

## Part E2 — Copy the session logs

1. **Secret scan first.** Search each included log for tokens and keys (e.g. `FLY_API_TOKEN`, `fly auth token`, `sk-`, `ghp_`, `github_pat_`, `Authorization:`, `api_key`, `password`). If a log has a match, **don't copy it**: report the session and the line count only, never the value.
2. Copy each clean log of 10 MB or less to `docs/evidence/collab/sessions/<n>-<first 8 chars of id>.jsonl`. For a larger log, don't copy it: record its path, size and SHA-256 in `SESSIONS.md`. Number the sessions in start order.

## Part E3 — Run-file access audit (D43 under D50)

Under D50 nothing kept Collab out of the run files, so this audit is the evidence of whether D43 held.

1. In every included log, subagents too, find each tool call (Read, Grep, Glob, Bash, Edit, Write, WebFetch, Task/Agent) whose input mentions any of: `claude-version`, `docs/evidence/runs`, `RUN_CONDITIONS`, `RUN_CHECKS`, `COMPLETION_MESSAGES`, `RUN_PROMPT`, `cc-runs`, `cc-exports`, `EVIDENCE_LOG`, `site/versions.json`. Match any path prefix, since worktrees contain their own `claude-version/`.
2. Also find tool **results** that contain run material without the input naming it: repo-wide `grep`/`find`/`ls -R`/`tree`, `git log --stat`/`git show` of the run-import commits, a `versions.json` read that shows the A/B/C entries, or `EVIDENCE_LOG.md` entries about the runs.
3. For each hit, record: session, timestamp, tool, input (command or path), **what came back** (content of a run file / run facts from a doc / paths or names only / nothing, e.g. denied or no match), and a one-line description **without quoting run content**.
4. Auto memory: list `~/.claude/projects/<folder>/memory/` with modification times, and say whether any file written during the window mentions the runs (describe in one line).
5. Write `docs/evidence/collab/RUN_ACCESS_AUDIT.md`: the hit table, then counts per "what came back" category, then one factual sentence (e.g. "No Collab session read a run file or a doc describing the runs" or "Session 3 read X at 14:02"). Don't judge whether it influenced Collab.

## Part E4 — Rebuild `COLLAB_LOG.md`

Above the tables add one line: "Tables rebuilt at wrap-up from the session logs (ticket B3-CC-E v2, D50); not written during Collab."

- **Sessions:** one row per included session: #, started, ended, Claude Code version (from the log), `cwd`/worktree, notes (which ticket it ran, if any).
- **Changes:** at the granularity agreed in plan review. **Proposed by:** "Owner" when the owner asked for it in Claude Code; "Claude Code" when Claude Code suggested it and the owner replied; "Claude (chat)" for anything from the ux-kit or a chat, as the facts describe. **Owner's decision:** accept / reject / modify, from the owner's reply or from what happened next. **Owner's reason:** the owner's words if any, else "not stated". **Files changed:** from the tool calls or the commit.
- **Process notes (computed at wrap-up):** list as facts:
  - every git write Claude Code ran (`commit`, `merge`, `checkout`/`switch`, branch or worktree changes), with session, time and resulting commit. Write it as an exception to D22.
  - the changes to `CLAUDE.md` and `.claude/settings.json` during Collab and their restore (`git log -p` on those files between the window's ends, plus Breakdown 3b Step 1's restore commit if it's already in).
  - the parallel worktrees used.
- **Summary (computed at wrap-up):** time per session, total time as the union of intervals (overlapping parallel sessions counted once) and as the sum, owner message count (typed messages only: not tool results, hook output, interrupts or automatic messages), proposals by source, decisions by type, and the run-file audit's one sentence.

## Part E5 — Checks on `collab-version/` (temp copies only)

The checks from ticket B2-CC-E Part E2, with these changes. Write the results to `docs/evidence/collab/COLLAB_CHECKS.md`:
- **Size:** files and lines vs `baseline-v1`, split into game code (`main.py`, `game/`, `ui/`, `art/`), `tests/` and `tools/`.
- **Tests:** `python3.12 -m unittest discover -s collab-version/tests -t collab-version`: count run, passed, failed.
- **Python 3.12 parse:** in the `forgotten-island-term` image if Docker is running, else local `python3.12`.
- **Launcher:** in a temp copy of the repo layout, run `server/launch.py collab` in a **pty** at 120×34, 100×30 and 80×24 for about 6 s each. Record per size whether the title screen appears, a "too small" pause appears, or there's a traceback. Also run it once with piped input, which gets the plain UI by design, and record what appears.
- **Route bot:** `make bot DIR=collab-version ROUTE=<A,B,C> SEED=<1,2,3>`, 9 runs: outcome, or `STALLED at:` with the prompt. Note which UI the bot got.

## Part E6 — Counts for all versions (for E8)

For original, bugfix, vA, vB, vC and collab: number of `.py` files, functions (`def` at any level), classes, and top-level modules/packages, counted with `ast`. Lines vs `baseline-v1` (vs original for Repaired) as in `RUN_CHECKS.md`. Write them to `docs/evidence/collab/COUNTS.md`.

## Part E7 — Manifest round 2 (`site/versions.json`)

- **collab:** keep `status: "ready"`. Set `summary` as the facts say; the placeholder text is `"[Placeholder, D46] Remade with Claude Code in the desktop app, with me deciding every change. Final wording comes later."`. Set `labor` to `{"Time": "<union> (<sum> across parallel sessions)", "My messages": "<n>", "Proposals accepted / rejected / modified": "<a> / <r> / <m>", "Lines changed vs baseline (game code)": "+<x> / −<y>"}`. Set `changes` to the accepted Changes rows, one line each, worded as in the log, at most 20 lines (group as agreed in plan review).
- **vA, vB, vC:** add `labor`: `{"Run time": "<from RUN_CONDITIONS Results, e.g. 48 min (18:54–19:42)>", "Ended by": "finished on its own, after the 45-minute floor", "Interventions": "0", "Lines changed vs baseline": "<from RUN_CHECKS.md>"}`. Don't change their summaries.
- **original, bugfix, modes, spectrum:** don't touch.
- Validate the JSON (`python3.12 -m json.tool`). Repeat the pty launcher check for `collab` with the new manifest in the temp layout.

## Part E8 — `docs/COMPARISON.md` (8b)

One table with a column per version (Original, Repaired, Run A, Run B, Run C, Directed) and these rows:
- how it was made / who decided (one line each, from the docs; Directed under D50: desktop app, project root with full project context, ux-kit tickets run as parallel worktree sessions, no deny rules, git rules lifted during the overhaul)
- files; lines vs `baseline-v1` (vs original for Repaired), with Directed split into code / tests / tools; entry file
- imports outside the standard library; file writes; threads / terminal handling
- tests included (count; most versions: none)
- route bot: Route A / B / C outcomes for seeds 1–3, or where it stalls
- run time and interventions (runs); time, messages and decisions (Directed)
- run-file access during making (Directed: the audit's sentence; runs: "isolated folder, D7")
- structure: modules, functions, classes, baseline → version (counts only)
- "what changed": up to five factual items per version, each pointing at its evidence (commit, log row, diff hunk, `CHANGES.md` line). No adjectives like "better", "cleaner" or "richer".

Under the table: "Method: automated checks, diffs, session logs and code reading by Claude Code (ticket B3-CC-E v2), before any human standard playthrough (D24). Human playthroughs: Stage 10." Then list everything a check couldn't decide.

## Part E9 — Log and report

1. Append evidence-log entries (read only the latest entry to match the format):
   - **"Collab sessions (Stage 7)":** the window, sessions and versions, the computed counts, the conditions under D50 (full project context, no deny rules, ux-kit from where the facts say), the run-file audit sentence, the D22 exception, the CLAUDE.md/settings changes and restore, and the Dec 10 ~02:30 redeploy (Fly v3) that happened before this ticket and was logged by nobody (ticket B will log it).
   - **"Stage 8 round 2: Collab registered; comparison table written":** the manifest changes, that `COMPARISON.md` exists, its method line, and that the deployed site doesn't show these changes until the owner redeploys.
2. Report: files changed; the audit's sentence; anything that conflicted with the facts or that you couldn't check. Then give:
   `git add site/versions.json docs/COMPARISON.md docs/collab docs/evidence/collab docs/EVIDENCE_LOG.md docs/tickets && git commit -m "Wrap up Collab, register it, add comparison table (Stage 8, round 2)"`
   Remind the owner to redeploy (Netlify required; Fly recommended so its baked copy of the manifest matches) and then run ticket B3-CC-B for round 2.
