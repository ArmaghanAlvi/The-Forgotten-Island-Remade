# Ticket B2-CC-D — Set up the run folders and write RUN_CONDITIONS.md

## Prompts that produced this ticket

**v1:**
> Go

(Sent Dec 7, 02:32, after the Dec 7 decisions recorded in roadmap D28–D41.)

**v1.1 (permission-prompt rule, what's evaluated, commit note; D48):**
> What do you need next for breakdown 2?

(Sent Dec 7, 05:08, with the 2a prompt chat's results.)

**v1.2 (precondition 5 no longer trips on `~/.claude/`; skills, easel and computer-use recorded correctly):**
> Now, write out everything that remains for step 2 from here.

(Sent Dec 7, 05:29, with the `/mcp` and `/skills` output from a session started with the run launch command.)

---

## Run mode: **Auto mode** (desktop app is fine; this runs in the main repo)

**Why auto is fine:** it copies one file from a tag into three new folders and writes two docs from facts you give it. Every isolation property has a check. It does **not** `git init` or commit in the run folders: the repo's deny rules block `git add`/`git commit` for any session started here, and the starting commits should be yours anyway (you do them in Breakdown 2, 2c).

**When:** after `baseline-v1` is tagged, the values note is committed, and the run prompt is final (Breakdown 2, 2a).

---

## Before running: fill in the facts

Paste this as your prompt. Put the **exact** final prompt between the markers, unchanged.

```text
Run ticket docs/tickets/B2-CC-D-run-setup.md. Follow its ground rules exactly. Facts:
- CLI version: <from `claude --version`>
- Model as shown in /status: <e.g. claude-opus-5-5> · launch flag: <--model claude-opus-5-5>
- Effort: high (from ~/.claude/settings.json)
- Claude.ai connectors in CLI sessions: <none / hidden with ENABLE_CLAUDEAI_MCP_SERVERS=false / disabled via /mcp>
- Runtime-constraint line included in the prompt: <yes/no> — why: <one sentence>
- Time floor in the prompt: <how it's phrased, one line>; target ~45 min; hard stop 60 min (owner presses Esc)
- Fixed intervention reply (D37): "<exact text>"
- Permission-prompt rule (D48): approve anything inside that run's folder or the OS temp dir; deny anything outside; log each with the time
- What gets evaluated (D48): each run's last commit (HEAD); uncommitted changes at the end are kept as evidence only
- Commits: the prompt explicitly permits local commits; the repo's no-commit rules (CLAUDE.md, .claude/settings.json) aren't in the run folders, there's no global CLAUDE.md or user deny rule, and the run repos have no remote
- Prompt written with: Claude (separate chat), <date/time>; my edits: <none / what I changed>
- Run prompt (exact text):
<<<PROMPT
<paste the final prompt here>
PROMPT>>>
```

---

## Ground rules

1. **No git writes** anywhere. Read-only git (`git show`, `git rev-parse`) is fine.
2. Never touch `original-version/` or `bugfix-version/`. `make check-original` must print `OK`.
3. Outside the repo, create **only** `~/cc-runs/vA`, `~/cc-runs/vB`, `~/cc-runs/vC` and `~/cc-exports/`, and put **nothing** in them except what Part D2 says.
4. The prompt text must be saved **byte-for-byte** as given (no reformatting, no added heading, one trailing newline at most).
5. **Report back:** each check's result, the files written, and the suggested commit.

---

## Part D1 — Preconditions (stop if any fail)

1. `git rev-parse baseline-v1` works, and `git show baseline-v1:bugfix-version/main.py` matches `bugfix-version/main.py` in the working tree.
2. `git ls-tree -r --name-only baseline-v1 -- bugfix-version` lists only `bugfix-version/main.py`.
3. `docs/VALUES_NOTE.md` exists and is committed (`git log -1 -- docs/VALUES_NOTE.md` shows a commit).
4. `~/cc-runs` and `~/cc-exports` don't exist yet.
5. No `CLAUDE.md` or `CLAUDE.local.md` in `~` or `/Users`, no `.claude/` in `/Users`, and no `~/.claude/CLAUDE.md`. (`~/.claude/` itself is the global config folder and is **expected** to exist; don't stop on it. Do note in the report whether `~/.claude/settings.json` has any `permissions` block.)

## Part D2 — Create the run folders (D7, D30)

1. Create `~/cc-runs/vA`, `~/cc-runs/vB`, `~/cc-runs/vC`. In each, write `main.py` from `git show baseline-v1:bugfix-version/main.py`. Nothing else.
2. Create `~/cc-exports/` (empty). It's where the owner saves transcripts. It's deliberately **outside** `~/cc-runs`, so a running session can't find another run's transcript in a parent folder.
3. Checks: each run folder holds exactly `main.py`; all three SHA-256s match each other and the tag's file; `git -C ~/cc-runs/vA rev-parse --is-inside-work-tree` fails for each (not inside any repo yet); no `CLAUDE.md`/`.claude` anywhere under `~/cc-runs`.

## Part D3 — Write the docs

1. `docs/RUN_PROMPT.txt`: the exact prompt text, nothing else.
2. `docs/RUN_CONDITIONS.md` (D13), with sections:
   - **Prompt:** "Exact text in `docs/RUN_PROMPT.txt`", plus who wrote it and the owner's edits.
   - **Tool and model:** CLI version, model, effort, surface (Claude Code CLI in Terminal, not the desktop app; D35), permission mode (auto), and what loaded into the sessions exactly as the facts' connector line gives it (MCP servers, skills, connectors).
   - **Starting point:** tag `baseline-v1`, the file's SHA-256, folders `~/cc-runs/vA–vC`, each its own git repo with one starting commit made by the owner.
   - **Isolation:** copied files only (no `CLAUDE.md`, `.claude/`, docs, tools, tickets or parked list); no `CLAUDE.md` in any parent folder (checked); global config: no global `CLAUDE.md`; `effortLevel: high`; the skills and plugin MCP listed in the facts **do** load (identical in all three runs; corrects D39); auto memory on, but each run folder is a separate repo, so its memory starts empty; transcripts saved to `~/cc-exports` outside the run tree.
   - **Known limits:** loaded skills (e.g. file-format, docs, browser guidance) could in principle shape what a run builds; they're the same for all three runs. No container (D35), so a run could in principle read files elsewhere on the Mac with shell commands; the three runs start within a few minutes of each other and share one Pro usage pool with each other and with the owner's Collab session.
   - **Timing:** all three started together; ~45 min target; hard stop at 60 min (owner presses Esc). Start/end times are filled in after the runs (ticket E).
   - **Runtime line included:** yes/no and why.
   - **Intervention policy (D37):** the fixed reply, word for word, and when it's used (usage limit hit, permission prompt, a question to the owner, stopping before the time floor). Every use is logged with the time.
   - **Permission prompts (D48):** the owner approves anything inside that run's folder or the OS temp dir, denies anything outside, and logs each with the time.
   - **What's evaluated (D48):** each run's last commit; uncommitted changes at the end are kept as evidence only.
   - **Commits:** permitted in the prompt; the repo's no-commit rules don't reach the run folders (not copied, no global equivalent); no remote, so nothing can be pushed.
   - **Breakage policy (D9, D38):** won't load → smallest fix by Claude Code ticket, manifest-only if possible, logged as an AI-assisted intervention; breaks mid-play → left as is.
3. Append an evidence-log entry **"Run conditions recorded and run folders created (Stage 5)"**: summary of the above and the check results. Who: Claude Code (ticket B2-CC-D); facts by Owner.

---

## Your checks after it runs

```bash
ls -la ~/cc-runs/vA ~/cc-runs/vB ~/cc-runs/vC ~/cc-exports   # one main.py each; exports empty
cat docs/RUN_PROMPT.txt                                      # exactly your prompt
make check-original
```
- **All as expected:** commit:
  `git add docs/RUN_PROMPT.txt docs/RUN_CONDITIONS.md docs/EVIDENCE_LOG.md && git commit -m "Record run conditions and prompt (Stage 5)"`
  Then go on to Breakdown 2, 2c (starting commits in the run folders).
- **Anything else in a run folder, or the prompt text differs:** don't commit; fix it before the runs.
