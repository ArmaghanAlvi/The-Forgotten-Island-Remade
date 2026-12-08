# Ticket B3-CC-A — Stage 8, round 1: register Repaired + A/B/C, check them locally and in the container (v1.1)

## Prompts that produced this ticket

**v1:**
> 1: I'd argue the collab should run here, in the project root with everything else. This entire project is a human-AI collaboration. The collab could reflect that. Let me know if you think otherwise, and give me your reasons.
> 2: Desktop app for collab. Its what I always use for human-AI collaboration, and thats part of how I as a person tend to work.
> 3: I agree with your recommendation, although I might not do it today, maybe putting it off for another time. I will be running the 3 CLI sessions today though.
> 4: I won't be reading the runs until the collab is done, so I agree.
> 5: I agree, the session should maintain some sort of COLLAB_LOG.md or something to the effect
> 6: I agree with your recommendation. The more specific edits to the panels, summaries, and about sections on the site can be done later. They can be pushed to post submission.
>
> I will be using a fresh chat session along with a fresh CC session when I start the collab.
>
> If there's nothing blocking it, draft the full Breakdown 3. Note that I'll move to a fresh chat for it while this one will continue for Breakdown 2, so include any important context with that in mind.

**v1.1 (keeps run output out of the transcript; COMPLETION_MESSAGES.md off limits; refusal tested with `collab`; D49):**
> Breakdown 2 is complete (c328559): runs A/B/C imported, all three load, no ticket F. I haven't read any run output (D43 holds; see D49 in the roadmap). Let's start Breakdown 3, Step 1.

(Sent Dec 8, 12:14, in the Breakdown 3 chat.)

**What changed in v1.1 and why:**
- **Run output stays out of the transcript.** The desktop app shows every command's output, so v1 would have put A/B/C's opening text on your screen even though the report left it out. Launcher and container output now goes to temp files, and only the verdicts get printed.
- **`docs/evidence/runs/COMPLETION_MESSAGES.md` is off limits** (D49). It holds each run's own summary of what it changed. The session doesn't need anything under `docs/evidence/runs/` or `claude-version/` beyond what the launcher loads, because your facts say which versions are ready.
- **Refusal check uses `collab`.** All four versions are now ready, so `collab` is the only `planned` entry left to test refusal against.
- **No Play clicks in the browser check.** Play opens the Fly terminal, which doesn't have the new versions until you redeploy.

---

## Run mode: **Auto mode** (desktop app, project root)

**Why auto is fine:** it edits one JSON file with fields the start screen already renders, and runs tests that don't deploy anything. The Docker image is built locally only. Deploying is yours.

**When:** after Breakdown 2 is done (`baseline-v1` tagged, runs imported and committed: `c328559`, no ticket F). **Before** Collab setup (Breakdown 3, Step 2), because Collab's deny rules would block this session from reading the run folders.

**Keep the owner's view minimal (D43, D49):** the owner won't read the runs until Collab is done, and sees everything in this session's transcript, including command output. Nothing about A/B/C's content should appear on screen: no opening text, file names, features, code or summaries.

---

## Before running: fill in the facts

```text
Run ticket docs/tickets/B3-CC-A-integrate-round1.md. Follow its ground rules exactly. Facts:
- Versions to mark ready: bugfix, vA, vB, vC (all four load per RUN_CHECKS.md; no ticket F) — except: none
- Docker Desktop running: <yes/no>
```

---

## Ground rules

1. **No git writes.** The owner commits.
2. Never touch `original-version/`, `bugfix-version/`, `claude-version/` or `collab-version/`. `make check-original` must print `OK`.
3. Change only `site/versions.json` and `docs/EVIDENCE_LOG.md` (append only), and in the manifest only the fields named in Part A1. Don't touch `modes`, `spectrum`, the `original` entry, or the `collab` entry.
4. Don't write `docs/COMPARISON.md` or any description of the runs (it waits until after Collab; D43). Don't fill A/B/C `labor` yet (it's added after Collab).
5. Don't deploy (`fly deploy`, Netlify). Build and run the Docker image locally only.
6. **Don't open anything under `docs/evidence/runs/`** (especially `COMPLETION_MESSAGES.md`, D49) **and don't read files under `claude-version/`.** Running the launcher on them is fine. The owner's facts tell you which versions are ready.
7. **Keep A/B/C output off the screen.** Every command that runs vA, vB or vC must send its output to a temp file outside the repo (e.g. `$TMPDIR/b3a-<id>.txt`) and print only verdicts (see Part A2). Never `cat`, `head` or otherwise print those files, and don't quote them in the log or the report. Delete them when you're done. Bugfix output can be shown normally.
8. **Report back** as in Part A4.

---

## Part A1 — Manifest (`site/versions.json`)

For **bugfix** (`id: "bugfix"`):
- `status`: `"ready"`
- `summary`: `"[Placeholder, D46] Bug fixes only: Claude Code walked through the game in an isolated folder and drafted fix tickets; I approved each one. Final wording comes later."`
- `labor`: `{"Fix tickets approved": "<n> of <n>", "Lines changed vs original": "+<added> / −<removed>"}` (count from `git diff original-frozen -- bugfix-version/main.py --numstat`; tickets from `docs/bugfix-tickets/DECISIONS.md`)
- `changes`: the ticket titles from `docs/bugfix-tickets/TICKETS.md`, one string each, `"T1: …"` (titles only, as written)
- `download`: leave `null`

For **vA, vB, vC**:
- `status`: `"ready"`
- `summary`: `"[Placeholder, D46] Claude Code working alone from the one prompt below, in its own folder, with no other messages from me except a fixed reply if it stopped. Final wording comes later."` (the same text for all three; don't describe what the run did)
- `prompt`: the exact contents of `docs/RUN_PROMPT.txt` (same for all three)
- `labor`, `changes`: leave as they are (`null` / `[]`)

A version the owner says to show as not playable stays `"planned"`; set its `summary` to `"[Placeholder, D46] This run's result doesn't start in the site's terminal; see the project evidence."` and report that the start screen will show it as "(not made yet)" (a Stage 10 wording issue).

Validate the JSON (`python3 -m json.tool site/versions.json > /dev/null`).

## Part A2 — Local checks

1. **Launcher:** for each ready version, from the repo root, run `printf '\n' | timeout 5 python3 server/launch.py <id> > "$TMPDIR/b3a-<id>.txt" 2>&1` (on macOS without `timeout`, use the Breakdown 1 ticket B `perl -e 'alarm 5; exec @ARGV'` method). Then print only verdicts, for example:
   ```bash
   f="$TMPDIR/b3a-<id>.txt"
   echo "<id>: bytes=$(wc -c < "$f") traceback=$(grep -c Traceback "$f") clear_codes=$(grep -c $'\x1b\[' "$f")"
   ```
   **Pass** = output not empty, no `Traceback`, clear codes present at the start (a timeout exit while waiting for input is expected and fine). If something fails for A/B/C, report the **last line of the exception only** (e.g. `ModuleNotFoundError: …`), nothing else.
   Then check that a `planned` version is refused: `printf '\n' | timeout 5 python3 server/launch.py collab` must refuse (this one's output can be shown).
2. **Start screen:** `make site`, then check `site/versions.json` is served and parses (`python3 -m http.server` in the background + `curl -s … | python3 -m json.tool > /dev/null`, then stop the server). If the Claude desktop app's built-in browser is available, check that each ready version's card has an enabled Play button and its About panel shows the placeholder summary (and the prompt for A/B/C). **Don't click Play** on any card: it opens the Fly terminal, which won't have the new versions until the owner redeploys.

## Part A3 — Container check (if Docker is running)

1. `make docker-build`.
2. For each ready version: `docker run --rm forgotten-island-term sh -c 'printf "\n" | timeout 5 python3 /app/server/launch.py <id>' > "$TMPDIR/b3a-docker-<id>.txt" 2>&1`, then the same verdict line as A2. This tests Python 3.12, the read-only `/app` and multi-file imports under the real launcher.
3. Remove any containers you started, and delete all `$TMPDIR/b3a-*` files. If Docker isn't running, say "container check not done"; the owner can run `make docker-run` and open `localhost:7681/?arg=<id>` for each (title screen only for A/B/C).

## Part A4 — Log and report

1. Append an evidence-log entry **"Stage 8 round 1: Repaired and runs A–C registered (not yet deployed)"**: which versions were marked ready, the placeholder wording (D46), that COMPARISON.md and A/B/C labor wait until after Collab (D43, D47), that this session kept A/B/C output off screen and didn't open the run evidence (D49), and the check results (pass/fail only for A/B/C). Who: Claude Code (ticket B3-CC-A v1.1).
2. Report: the manifest fields changed (for bugfix, the labor numbers and number of `changes`; for A/B/C, just "status, summary, prompt set"), the check results as pass/fail, anything that failed, `make check-original` output, and:
   `git add site/versions.json docs/EVIDENCE_LOG.md docs/tickets && git commit -m "Register Repaired and runs A–C in the manifest (Stage 8, round 1)"`
   Then remind the owner that the next step is the redeploy (both Fly and Netlify; D20).

---

## Your checks after it runs

```bash
git diff --stat            # site/versions.json, docs/EVIDENCE_LOG.md (and docs/tickets if you just added the B3 tickets)
make check-original        # OK
```
- **All pass:** commit, then redeploy (Breakdown 3, 1b).
- **A version fails in the container but passed locally:** don't deploy it. Bring the report (it only has the exception's last line) to the chat; it's probably a Python 3.12 difference or a multi-file import under read-only `/app`.
- **The transcript shows A/B/C text anyway** (CC printed a temp file): don't scroll through it. Note it for the evidence log; seeing an opening screen is roughly what 1b already allows.
