# Ticket B3-CC-C — Collab setup: starting copy, log file, evidence entry (v1.1)

## Prompts that produced this ticket

**v1:**
> If there's nothing blocking it, draft the full Breakdown 3. Note that I'll move to a fresh chat for it while this one will continue for Breakdown 2, so include any important context with that in mind.

(Full prompt quoted in `B3-CC-A-integrate-round1.md`.)

**v1.1 (read only the latest log entry; auto memory parked for Collab; D43):**
> If there's nothing left for step 1, walk me through step 2.

(Sent Dec 8, 12:46, in the Breakdown 3 chat, after ticket A had printed earlier evidence-log entries about the runs into its transcript.)

**What changed in v1.1 and why:**
- **Only the latest log entry gets read.** Ticket A showed that a session matching the log's format will print earlier entries, and those describe the runs (D43). Ground rule 5 limits this ticket to the latest entry, which is the round 1 redeploy entry and has no run details.
- **The log and the evidence entry mention the auto-memory step.** Claude Code's auto memory (`~/.claude/projects/<project>/memory/`) loads at the start of every session in this repo. Sessions that handled the runs may have written notes there, so it gets parked for Collab (ticket D v1.1, pre-flight). The skeleton's Setup line and the evidence entry now say so.

---

## Run mode: **Auto mode** (desktop app, project root)

**Why auto is fine:** it copies one file from a tag and creates one Markdown skeleton. No game code is changed.

**When:** at the start of Collab (Breakdown 3, Step 2), **before** the pre-flight in ticket D v1.1 (the deny rules block the evidence log this ticket appends to).

---

## Prompt to paste

```text
Run ticket docs/tickets/B3-CC-C-collab-setup.md. Follow its ground rules exactly.
```

---

## Ground rules

1. **No git writes.** The owner commits.
2. Create only `collab-version/main.py`, `docs/collab/COLLAB_LOG.md`, and one evidence-log entry. Touch nothing else.
3. **Don't open** `claude-version/`, `docs/evidence/runs/`, `docs/RUN_CONDITIONS.md`, `docs/COMPARISON.md`, `site/versions.json`, `~/cc-runs` or `~/cc-exports` (D43: Collab must stay independent of the runs).
4. `make check-original` must print `OK`.
5. **Read only the most recent evidence-log entry** (to match the format): `grep -n '^### ' docs/EVIDENCE_LOG.md | tail -1`, print only that heading line to confirm it's the latest entry, then read from that line to the end. Don't print, `tail` or quote any earlier entry.

## Part C1 — Starting copy (D8)

1. `collab-version/` must not exist yet, or be empty. If it has files, **stop and report**.
2. Write `collab-version/main.py` from `git show baseline-v1:bugfix-version/main.py`. Check its SHA-256 equals the tag's file. Nothing else goes in the folder.

## Part C2 — `docs/collab/COLLAB_LOG.md` skeleton (D45)

```markdown
# Collab log — Directed version

Starting point: tag `baseline-v1` (`bugfix-version/main.py`, SHA-256 <hash>), copied to `collab-version/`.
Who decides: the owner. Claude Code proposes and builds. Ideas from a claude.ai chat are marked "Claude (chat)".
Setup: Claude Code desktop app, project root, Opus 5.5, full project context except the run output (D43, D44). Local deny rules block the run files; Claude Code's auto memory for this repo is parked and turned off for the Collab sessions, because earlier sessions may have saved notes about the runs.

## Sessions

| # | Started | Ended | Claude Code version | Notes |
|---|---|---|---|---|

## Changes

| # | Time | Proposed by | Proposal | Owner's decision | Owner's reason | Files changed |
|---|---|---|---|---|---|---|

## Summary (filled in at wrap-up)
```

## Part C3 — Evidence-log entry and report

1. Append **"Collab setup (Stage 7)"**: starting copy and hash, the log file, where Collab runs (desktop app, project root, full context except run output; D44), and that the owner next adds local deny rules for the run files and parks and turns off Claude Code's auto memory for this repo, because sessions that handled the runs may have written notes there that would load into Collab (D43). Who: Claude Code (ticket B3-CC-C v1.1); decisions by Owner.
2. Report the files created and:
   `git add collab-version docs/collab docs/EVIDENCE_LOG.md docs/tickets && git commit -m "Set up Collab starting copy and log (Stage 7)"`
