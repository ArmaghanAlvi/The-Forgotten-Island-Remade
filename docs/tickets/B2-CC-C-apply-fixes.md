# Ticket B2-CC-C (v2) — Import the walkthrough, apply all approved fixes, verify, prepare for review

## Prompts that produced this ticket

**v1:**
> Go

(Sent Dec 7, 02:32, after the Dec 7 decisions recorded in roadmap D28–D41.)

**v2 (this version):**
> I am a bit over halfway through writing the values note.
> I also read through the ~/cc-walkthrough/TICKETS.md and agree with all the tickets.
>
> I think it would be better to just run all the tickets without pause, then bring an overall diff back here, maybe as a before-snapshot and after-snapshot, and have you check them over.
>
> I want you to write out everything I need to do to complete Step 1 from here.

**What changed from v1:** no pause after each fix (amends D32; roadmap D42). Each ticket's change is still saved as its own diff file, so the record stays per ticket. The fixes are reviewed in a chat before you commit them.

---

## Run mode: **Auto mode, no pauses** (desktop app is fine; this runs in the main repo)

**Why auto is fine:** every fix comes from a ticket you approved, the edits go to one file, each one is checked as it's applied, and **nothing is committed until the whole diff has been reviewed in a chat**. Plan mode would only repeat what the tickets already spell out.

**When:** after the walkthrough transcript is saved and the values note is committed (Breakdown 2, Step 1 checklist).

---

## Before running: fill in your decisions

Paste this as your prompt. For the two intent-guess tickets, say in a few words what you meant the game to do.

```text
Run ticket docs/tickets/B2-CC-C-apply-fixes.md. Follow its ground rules exactly. My decisions:
- T1–T4, T6–T14: approve (all as written in TICKETS.md)
- T5 (intent guess): approve — what I meant: <e.g. "the day was supposed to end and restart when hunger hits 20 / at the end of the day, and that should count as a restart">
- T15 (intent guess): approve — what I meant: <e.g. "the 'It worked!' lines should show when …">
- Considered but not ticketed: <none promoted / "promote: <item>, approve">
Walkthrough session facts: started 03:46, finished 03:52 (about 5½ min), model Opus 5.5, CLI 2.1.332, launch: ENABLE_CLAUDEAI_MCP_SERVERS=false claude --strict-mcp-config --model claude-opus-5-5 --permission-mode auto, interventions: none. Loaded in that session: <easel plugin + 15 skills (13 claude.ai sync, 2 cowork-plugin-management) / what you disabled>. Its test scripts are in: /private/tmp/claude-502/-Users-armaghan-cc-walkthrough/9d893557-5198-4806-8a14-1f7ef5ffa6e2/scratchpad/play/
```

---

## Ground rules

1. **No git writes.** The owner commits.
2. Never touch `original-version/`. `make check-original` must print `OK` at the end.
3. In `bugfix-version/`, change **only `main.py`**, and only to apply the approved tickets. **No restructuring, renaming, reformatting, comment or dead-code tidying, wording or typo changes** (D4, D29, D30). For T5 and T15, follow the owner's stated intent; if the ticket's fix and the owner's intent disagree, follow the owner's intent with the fewest lines and say so in the report.
4. Apply tickets **in ID order**, one at a time, with the checks in Part C2 after each. **Don't pause between tickets.** Stop only if: a ticket doesn't match the code; the fix would need restructuring; or a fix breaks a route that worked before and the ticket doesn't explain it. In those cases, finish the records for what's done and report.
5. Never run a game from inside a version folder; use temp copies (the route bot already does).
6. **Report back** as in Part C4.

---

## Part C1 — Import the walkthrough records

1. Copy into the repo (don't move; leave `~/cc-walkthrough` as it is):
   - `~/cc-walkthrough/TICKETS.md` → `docs/bugfix-tickets/TICKETS.md` (unchanged)
   - `~/cc-walkthrough/WALKTHROUGH.md` → `docs/bugfix-tickets/WALKTHROUGH.md` (unchanged)
   - `~/cc-walkthrough/walkthrough-transcript.txt` → `docs/evidence/transcripts/walkthrough-transcript.txt` (if it's missing, say so)
   - The walkthrough session's test scripts (path in the prompt; e.g. `harness.py`, `tests.py`) → `docs/evidence/walkthrough-scratchpad/` (scripts only; no game copies, no `__pycache__`). If the folder is gone, say so.
2. Write `docs/bugfix-tickets/DECISIONS.md`: a table of ticket ID, title, category, owner's decision, and the owner's stated intent for T5 and T15 (verbatim). One line at the top: "Rule used: D29 (roadmap). Decisions by the owner. All 15 tickets approved."

## Part C2 — Apply each approved ticket (in ID order, no pauses)

For each ticket T*n*:
1. Make the smallest edit to `bugfix-version/main.py` that does what the ticket says (T5/T15: the owner's intent).
2. Save **that ticket's change on its own** as `docs/bugfix-tickets/patches/T<n>.diff` (the diff from just before this ticket to just after it; unified format, against `bugfix-version/main.py`).
3. Checks:
   - `python3 -W ignore::SyntaxWarning -m py_compile` on a **temp copy**;
   - if the walkthrough's test scripts were imported and cover this ticket, adapt them **in `scratch/`** to run against a temp copy of the fixed file, and show the behavior is fixed;
   - the route bot on the route(s) the ticket touches (at least seeds 1–3).
4. Add a row to `docs/bugfix-tickets/APPLIED.md`: ID, title, lines touched, lines added/removed, check results, and any difference from the ticket's proposed fix (and why).

Note: the combined diff of all fixes, in order, must equal `git diff bugfix-version/main.py` at the end. Check that.

## Part C3 — Verify the finished bug-fix version

1. `make bot-matrix DIR=bugfix-version`. Compare with the original's table (Breakdown 1 Part A3 entry, plus the P1 rule): list every route × seed whose outcome changed and which ticket explains it. Expected changes include Route B no longer crashing (T1) and anything T2/T3/T5 alter. Flag any change **no** ticket explains.
2. **Runtime fit** (`docs/RUNTIME_CONSTRAINTS.md`): imports are standard library only; no file writes into its own folder; entry is still `main.py`. Report each.
3. **Now** open `docs/notes/PARKED_OBSERVATIONS.md` and write `docs/bugfix-tickets/COMPARISON_WITH_PARKED.md`: for each of the six parked bugs, was it ticketed (which ID), considered-but-not-ticketed, or missed? List the walkthrough tickets that aren't in the parked list. Facts only.
4. Write `docs/bugfix-tickets/ALL_FIXES.diff` = `git diff bugfix-version/main.py`.
5. Append evidence-log entries (format at the top of the log):
   - **"Bug-fix walkthrough (isolated) and ticket decisions":** walkthrough facts from the prompt, ticket counts per category (1 crash, 12 broken logic, 2 intent guess; 14 confirmed by running, 1 by reading), 16 considered-but-not-ticketed, all 15 approved, what was loaded in that session, and that it ran in `~/cc-walkthrough` with only `main.py` (D31). Who: Claude Code (walkthrough session, tickets); Owner (decisions); Claude Code (ticket B2-CC-C, records).
   - **"Bug fixes applied (Stage 4)":** one line per ticket (ID, title, lines touched), the matrix comparison, runtime fit, and that the owner chose to apply all fixes without per-ticket pauses and review the combined diff in a chat before committing (D42). Who: Claude Code (ticket B2-CC-C), approvals by Owner.
   - **"Walkthrough tickets vs parked observations":** the counts from the comparison file. Why it matters: shows what an isolated AI walkthrough found compared with the earlier inventory reading (D11).
6. `make check-original` → `OK`.

## Part C4 — Report

- Per ticket: applied / skipped (why), lines changed, checks.
- The matrix comparison, flagging anything no ticket explains.
- Runtime fit, the parked-list comparison counts.
- Confirmation that the per-ticket diffs add up to `ALL_FIXES.diff`.
- `make check-original` output.
- **Two suggested commits, in this order** (the owner makes the second only after the chat review):
  1. `git add docs/bugfix-tickets docs/evidence docs/EVIDENCE_LOG.md docs/tickets && git commit -m "Add bug-fix walkthrough records, decisions and fix diffs"`
  2. `git add bugfix-version/main.py && git commit -m "Apply bug-fix tickets T1–T15 (Stage 4)"`
- Then say: "Run `make snapshot` and take the snapshot to the chat for review before commit 2."

---

## Your checks after it runs

```bash
git status --short             # bugfix-version/main.py modified; new files in docs/
git diff --stat bugfix-version # only main.py
make check-original
make snapshot                  # take the new snapshot zip to the chat
```
- **All as expected:** make commit 1 (records). Bring the snapshot to the chat. Make commit 2 only after the review, then `git tag baseline-v1`.
- **It stopped early, or the matrix shows a change no ticket explains:** don't commit anything. Bring the report and the snapshot to the chat.
