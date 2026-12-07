# Ticket B1-CC-D — Evidence-log catch-up (Dec 6, 2026)

## Prompt that produced this ticket

> Here's what things look like:
> `grep -n -i -E "2a|backstop|D2 holds|has been denied" docs/EVIDENCE_LOG.md` → *(no output)*
> `pgrep -fl main.py` → *(no output)*
>
> Write me all the logging that needs to be done and where.
>
> I also want to add a "UI overhaul" to the post-submission list of things to do. Also, all the "post-submission" items should be pushed all the way to the end of the roadmap.

---

## Run mode: **Auto mode**

**Why auto is fine:** it appends fixed, pre-written text to one file. There's nothing to design, and nothing runs.

**Before running:** ticket B's work should already be committed, so this ticket's diff is only the log.

**Where:** every entry goes at the **end** of `docs/EVIDENCE_LOG.md`, in this order. Nothing else changes.

---

## Prompt to paste into Claude Code

```text
Run ticket docs/tickets/B1-CC-D-log-catchup.md. Follow its ground rules exactly.
```

---

## Ground rules

1. **No git writes** (add, commit, tag, push, restore, etc.). Read-only git is fine. The owner commits.
2. Change **only** `docs/EVIDENCE_LOG.md`, and only by **appending** to the end. Never edit or reorder earlier entries.
3. Use the entry format stated at the top of `docs/EVIDENCE_LOG.md`. If the headings differ from the ones below (e.g. a different date style or heading level), adapt the headings to match the file, but **keep the wording of each field as given**. Don't add claims.
4. Before writing, check the two facts below with read-only git. If either is wrong, write the entry with the correct value and say so in your report:
   - `git show --stat 0ae6b72` lists `docs/evidence/playthroughs/original-local-routeA.txt` and `.claude/settings.json`.
   - `git show --stat 329db1b` deletes `docs/evidence/playthroughs/original-local-routeA.txt`.
5. If an entry with the same title already exists, skip it and say so in the report.
6. **Report back:** the entry titles appended, any facts corrected, any entries skipped. Then the output of `make check-original`, plus a suggested commit message.

---

## Entries to append (in this order)

### 2026-12-06 — Aborted Route A recording removed

- **What:** The owner started `make play-local ROUTE=A`, stopped it partway with Ctrl-C, and removed the transcript. It isn't playthrough evidence.
- **Who did the work:** Owner.
- **Evidence:** The partial transcript was swept into commit `0ae6b72` ("Add Step 1 records, rules and local playthrough tooling") and removed in `329db1b` ("Remove aborted Route A recording").
- **Why it matters:** Keeps the playthrough folder to complete runs only. `make play-local` refuses to overwrite an existing transcript, so the file would have blocked the real run later.

### 2026-12-06 — Full playthroughs deferred until after submission

- **What:** The owner deferred all human playthroughs (local Routes A–C in 1d, browser Routes A–C in 2c, the hunt latency test in 3d, the deployed Route C in 3f) to the window between the submission deadline and the presentation. In the meantime the baseline is ticket A's seeded bot runs (see the B1-CC-A Part A3 entry), plus the expected outcomes in `docs/STANDARD_PLAYTHROUGH.md`. Owner's words: "I don't really have time to do playthroughs" and "I can go back and do them post submission since there's time between submission deadline and presentation."
- **Who did the work:** Owner (decision). Claude (chat) set out what is lost.
- **Evidence:** Breakdown 1 (v4 onward), "Deferred items" section; roadmap Stage 10.
- **Why it matters:** Before submission, no one has watched the game run at real pace in a local terminal. The bot stubs `time.sleep` and types instantly. Anything the deferred playthroughs find can reach the presentation but not the written submission, and the statement should name that limit.

### 2026-12-06 — Bare ttyd prototype (2a): the original runs unchanged in the browser

- **What:** The owner installed ttyd with Homebrew (`ttyd version 1.7.7-unknown`, libwebsockets 5.1.0, OpenSSL 4.1.1), ran `ttyd -p 7681 -W python3 -W ignore::SyntaxWarning original-version/main.py`, and opened http://localhost:7681. Owner's words: "the game successfully ran in my browser." Ctrl-C stopped ttyd, and ttyd killed the game process.
- **Who did the work:** Owner.
- **Evidence:** The owner's terminal output. ttyd's log shows one websocket client, one game process started, and that process killed on exit.
- **Why it matters:** D2 holds: the untouched original runs in a browser terminal with only launch flags (R1, R3). So far, no web-port commit is needed.

### 2026-12-06 — Permission backstop confirmed active

- **What:** In a **new** Claude Code session in Manual mode, the owner asked Claude Code to run `git add CLAUDE.md` once. Claude Code's permission system blocked it before it ran: "Permission to use Bash with command git add CLAUDE.md has been denied." Nothing was staged. Two related observations:
  - (a) An earlier attempt in the ticket A session didn't count. That session started before `.claude/settings.json` existed, so it declined on the written rule in `CLAUDE.md`, not on the deny rule.
  - (b) In the owner's Claude Code app, `/permissions` opens the permission-mode picker (auto / plan / manual) rather than a list of rules, so the rules couldn't be inspected that way.
- **Who did the work:** Owner ran the test. Claude Code made the single attempt.
- **Evidence:** The quoted denial message. The deny rules are in `.claude/settings.json`, committed in `0ae6b72`.
- **Why it matters:** The "only the owner commits" rule is enforced by the tool, not just stated in instructions. That matters because auto-mode tickets don't ask before running commands. It isn't airtight: some spellings, such as `git -C … commit`, may not match.

### 2026-12-06 — Ticket B owner checks: browser smoke check passed

- **What:** With `make serve-terminal` and `make serve-site` running, the owner played Original from the start screen on localhost (the short 2c check from Breakdown 1 v4). Owner's words: "it seems to work in localhost." Afterward, `pgrep -fl main.py` printed nothing, so no game process was left running.
- **Who did the work:** Owner.
- **Evidence:** The owner's report and the empty `pgrep` output.
- **Why it matters:** Local Stage 2/3 behavior passes at smoke-test level before anything is deployed. The full route comparison is deferred (see "Full playthroughs deferred until after submission").

### 2026-12-06 — Start-screen wording (2d) deferred; placeholder wording ships

- **What:** The owner deferred writing the start-screen wording (mode labels, blurbs, spectrum ends, the Original summary) until after submission. Until then, `site/versions.json` holds the placeholders that Claude (chat) wrote into ticket B, including the "human vs AI control" spectrum framing and the mode order Original → Repaired → Directed → Autonomous.
- **Who did the work:** Owner (decision). The placeholders were written by Claude (chat) and installed by Claude Code (ticket B1-CC-B).
- **Evidence:** `site/versions.json` as committed with ticket B's work.
- **Why it matters:** The page's framing is part of the argument. Anyone who sees the page before the owner rewrites it is reading framing the owner didn't write. If the deployed URL is part of the submission, the submission should say so.

### 2026-12-06 — UI overhaul added; post-submission items moved to the end of the roadmap

- **What:** The owner added a "UI overhaul" of the site to the post-submission list. The owner also asked that all post-submission items (the deferred playthroughs, the start-screen wording, the UI overhaul) be moved to the end of the roadmap. The roadmap now ends with Stage 10, "Post-submission, before the presentation."
- **Who did the work:** Owner (decision). Claude (chat) edited the roadmap and Breakdown 1.
- **Evidence:** `claude/ENGL290_Final_Project_Roadmap.md` (Stage 10, D23) and Breakdown 1 v6 (item P-8), in the claude.ai project.
- **Why it matters:** It separates what the submission rests on from what will be done in time for the presentation.

---

## Your checks after it runs

```bash
git diff --stat
tail -60 docs/EVIDENCE_LOG.md
```
- `git diff --stat` shows **only** `docs/EVIDENCE_LOG.md` (plus your pre-existing ` M .DS_Store` if you run `git status`) → good. Commit with `git add docs/EVIDENCE_LOG.md`.
- Any other file is changed → don't commit; bring the report here.
- An earlier entry changed (the diff shows `-` lines inside the log) → run `git restore docs/EVIDENCE_LOG.md` and rerun the ticket.
