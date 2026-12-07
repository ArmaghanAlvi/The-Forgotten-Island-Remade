# Ticket B1-CC-E — Log the deploy and update the constraints doc (end of Step 3)

## Prompt that produced this ticket

> I want to know, briefly, why we're using netlify specifically instead of something like vercel. Not saying its a bad decision, I just want to know the reasoning.
>
> Also, I didn't take any action from the previous message, and I want you to write up everything that needs to be done to complete this Breakdown from here.

---

## Run mode: **Auto mode**

**Why auto is fine:** it only appends log entries and edits a few table cells, using facts you supply. Nothing gets built or deployed.

**When:** after 3f (the deployed end-to-end checks), once ticket C's work and the deploy are committed.

---

## Before running: fill in the facts

Copy the block below into your prompt and replace each `<…>`. If you didn't observe something, write `not checked` and Claude Code will leave that part pending.

```text
Run ticket docs/tickets/B1-CC-E-deploy-log.md. Follow its ground rules exactly. Facts:
- 3c local container: reached first action menu at localhost:7681/?arg=original? <yes>. Had to remove -O? <no>
- Fly URL: https://the-forgotten-island.fly.dev/
- 3d deployed terminal: title screen loaded? <yes>. Cold start after idle (seconds, rough): <not checked>. fly status showed stopped after idle? <not checked>
- Netlify URL: https://the-forgotten-island-remade.netlify.app
- 3e start screen: Play loaded the game in the frame? <yes>. Any Mixed Content error? <no>
- 3f end-to-end (private window): reached first action menu? <yes>. Placeholders disabled? <yes>. ?arg=bugfix on the Fly URL refused? <yes>. Restart gave a fresh opening? <yes>
- Title art on a laptop-sized window: <fits>
- Anything odd: <none>
```

---

## Ground rules

1. **No git writes.** The owner commits.
2. Change only `docs/EVIDENCE_LOG.md` (append only, using the format at the top of that file) and `docs/RUNTIME_CONSTRAINTS.md` (edit only the cells named in Part E2).
3. Use **only** the facts in the owner's prompt. Anything marked `not checked` stays pending, and you don't infer it.
4. **Report back:** the entries appended, the cells changed (old → new), anything left pending, the output of `make check-original`, and a suggested commit message.

---

## Part E1 — Evidence-log entries (append in this order)

All entries: date = today's date, "Who did the work: Owner" (checks) and "Claude Code (ticket B1-CC-E)" (writing the entry).

1. **"Docker image checked locally (3c)":** the 3c facts, and whether `-O` had to be removed.
2. **"Terminal server deployed to Fly.io (3d)":** the Fly URL, whether the title screen loaded, the rough cold-start time, and the idle-stop observation. Add: "Hunt latency test deferred to Stage 10 (D23)."
3. **"Start screen deployed to Netlify (3e)":** the Netlify URL, whether Play loaded the game, and any Mixed Content error. Add: "Page shows placeholder wording until Stage 10c (D23)."
4. **"Deployed end-to-end checks (3f)":** each 3f fact, the title-art observation, and "anything odd". Add: "Deployed Route C to the day restart deferred to Stage 10 (D23)."

## Part E2 — `docs/RUNTIME_CONSTRAINTS.md` cells

- **Width row** (the one about art width / terminal columns): if the owner gave a title-art observation, set its Verified cell to that observation, citing the 3f log entry. Otherwise leave it as is.
- **Rows about the deployed setup** (hosting, cold start, session limit, max clients, or whatever names the file uses for them): fill in the Verified cell only with facts the owner gave, citing the 3d or 3f entry.
- **Latency row:** leave it `pending (deferred playthrough)`.
- Don't add or remove rows. If no row fits a fact, say so in the report rather than adding one.

---

## Your checks after it runs

```bash
git diff --stat
git diff docs/RUNTIME_CONSTRAINTS.md
```
- **Only `docs/EVIDENCE_LOG.md` and `docs/RUNTIME_CONSTRAINTS.md` changed, and the constraints diff touches only the cells listed:** commit with `git add docs/EVIDENCE_LOG.md docs/RUNTIME_CONSTRAINTS.md docs/tickets/B1-CC-E-deploy-log.md` and `git commit -m "Log deploy and update runtime constraints"`.
- **Any other file changed, or a row was added or removed:** don't commit. Bring the report here.
