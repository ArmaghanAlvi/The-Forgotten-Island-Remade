# Ticket B3-CC-B — Log a redeploy (used twice: after round 1 and after Collab) (v1.2)

## Prompts that produced this ticket

**v1:**
> If there's nothing blocking it, draft the full Breakdown 3. Note that I'll move to a fresh chat for it while this one will continue for Breakdown 2, so include any important context with that in mind.

(Full prompt quoted in `B3-CC-A-integrate-round1.md`.)

**v1.1 (round 1 must not print earlier log entries; D43):**
> Here's how CC went: [ticket A v1.1 report: all checks pass; one slip, it printed the last 40 lines of EVIDENCE_LOG.md to match the format, which put the B2-CC-E entry (run line counts and some described behaviour) into the transcript] … In the actual app, nothing has changes since the last time. Nothing is playable except the original.

(Sent Dec 8, 12:38, in the Breakdown 3 chat. Abridged: the full message was ticket A's report plus the `make deploy-terminal` output.)

**v1.2 (heading search fixed):**
> If there's nothing left for step 1, walk me through step 2.

(Sent Dec 8, 12:46, with the round 1 run's report: the log's entries use `###` headings, so v1.1's `grep -n '^## '` found nothing and CC used `'^### '` instead.)

**What changed in v1.1 and why:** ticket A printed earlier evidence-log entries just to copy the format, and the earlier entries describe the runs. Ground rule 4 limits this ticket to reading the latest entry only. That rule matters for round 1; by round 2 Collab is over and D43 no longer applies, but following it costs nothing.

---

## Run mode: **Auto mode** (desktop app, project root)

**Why auto is fine:** it only appends one log entry from facts you give it.

**When:** right after each redeploy (Breakdown 3, 1c and 3c). **Not during Collab:** the Collab deny rules block the evidence log.

---

## Before running: fill in the facts

```text
Run ticket docs/tickets/B3-CC-B-deploy-log.md. Follow its ground rules exactly. Facts:
- Round: <1 (Repaired + A/B/C) / 2 (Collab)>
- make deploy-terminal: <succeeded / error: …>
- Netlify: dragged site/ onto the Deploys tab of the-forgotten-island-remade: <yes>
- In a private window on https://the-forgotten-island-remade.netlify.app, each newly ready version's Play reached its title screen: <bugfix yes, vA yes, vB yes, vC yes / collab yes>
- Original still plays: <yes>
- Still-planned versions show "(not made yet)": <yes / n/a>
- Anything odd: <none>
```

---

## Ground rules

1. **No git writes.** Change only `docs/EVIDENCE_LOG.md` (append only).
2. Use only the owner's facts; anything not given stays "not checked".
3. Report the entry and a suggested commit: `git add docs/EVIDENCE_LOG.md && git commit -m "Log redeploy (round <n>)"`.
4. **Read only the most recent log entry** (to match the format): find where it starts with `grep -n '^### ' docs/EVIDENCE_LOG.md | tail -1` (entries use `###` headings), print only that heading line to confirm it's the latest entry, then read from that line to the end. Don't print, `tail` or quote any earlier entry: they describe the A/B/C runs, which the owner hasn't read yet (D43). Don't open anything under `docs/evidence/runs/` or `claude-version/`.

## Part B1 — Entry

Append **"Redeploy, round <n> (Stage 8)"** with the facts, in the log's format. Who: Owner (deploy and checks); Claude Code (ticket B3-CC-B v1.2) (entry). For round 1 add: "Collab not yet made; Directed shows as not made yet (D47)." For round 2 add: "All seven versions now live."
