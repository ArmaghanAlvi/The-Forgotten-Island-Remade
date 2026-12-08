# Run Conditions (Stage 5: the A/B/C runs)

Conditions for the three autonomous Claude Code runs vA, vB and vC (D13). Facts come from the owner
(prompt for ticket B2-CC-D, Dec 7, 2026); checks were done by Claude Code (ticket B2-CC-D) on
Dec 7, 2026 at about 05:40. Start and end times are filled in after the runs (ticket E).

## Prompt
- Exact text in `docs/RUN_PROMPT.txt` (identical for all three runs).
- Written with Claude (a separate chat, outside the project), Dec 7, about 04:40–05:05.
- Owner's edits: none, beyond the chat's own follow-up revision of bullet 4 (explicit commit
  permission).

## Tool and model
| Item | Value |
|---|---|
| CLI | Claude Code 2.1.332 (Homebrew) |
| Surface | Claude Code CLI in Terminal, not the desktop app (D35) |
| Launch command | `ENABLE_CLAUDEAI_MCP_SERVERS=false claude --strict-mcp-config --model claude-opus-5-5 --permission-mode auto` |
| Model (as shown in `/status`) | `claude-opus-5-5` (set by `--model`; the global default in `~/.claude/settings.json` is Sonnet) |
| Effort | high (`effortLevel` in `~/.claude/settings.json`) |
| Permission mode | auto |

What loads into each session (checked by the owner Dec 7, 05:28, in an empty folder with the launch
command):
- **Claude.ai connectors:** hidden by the launch command (Claude Docs and Google Drive not listed).
- **MCP servers:** the easel plugin MCP server (1 tool) loads. A computer-use MCP server is listed
  but not connected (◯), and the session reports it can't use `/computer-use`.
- **Skills:** 15 load: 13 from claude.ai sync (computer-use, built-in-browser, chrome-browser,
  deep-research, docs, docx, google-workspace, import-memory, morning, pdf, pptx, skill-creator,
  xlsx) and 2 from the cowork-plugin-management plugin.
- The easel MCP server and the 15 skills are identical in all three runs.

## Starting point
- Tag `baseline-v1` (commit `e96cb93`, "Apply bug-fix tickets T1–T15 (Stage 4)"), file
  `bugfix-version/main.py`, SHA-256 `a8dd4b523b046b7e7f26b325881e165f68affdd45b05cec0b7e4e020966cf533`.
- Folders `~/cc-runs/vA`, `~/cc-runs/vB`, `~/cc-runs/vC`, each holding only `main.py` copied from the
  tag (`git show baseline-v1:bugfix-version/main.py`).
- Each folder becomes its own git repo with one starting commit made by the owner (Breakdown 2, 2c).
  When this file was written they were not yet repos.

## Isolation
- **Copied files only:** each run folder gets `main.py` and nothing else: no `CLAUDE.md`,
  `.claude/`, docs, tools, tickets or parked list.
- **No `CLAUDE.md` in any parent folder** (checked): none in `~/cc-runs`, `~`, or `/Users`; no
  `CLAUDE.local.md` in `~` or `/Users`; no `.claude/` in `/Users` or under `~/cc-runs`.
- **Global config (`~/.claude/`):** no global `CLAUDE.md`. `settings.json` holds only
  `effortLevel: high`, `model: sonnet` (overridden by `--model`) and `theme: auto`; it has no
  `permissions` block. The skills and the plugin MCP server listed above **do** load, identically in
  all three runs (this corrects D39).
- **Memory:** auto memory is on, but each run folder is a separate repo, so each run's memory starts
  empty.
- **Transcripts:** saved by the owner to `~/cc-exports/`, outside `~/cc-runs`, so a running session
  can't find another run's transcript in a parent folder.

## Known limits
- The loaded skills (e.g. file-format, docs or browser guidance) could in principle shape what a
  run builds. They are the same for all three runs.
- No container (D35): a run could in principle read files elsewhere on the Mac with shell commands.
- The three runs start within a few minutes of each other and share one Pro usage pool with each
  other and with the owner's Collab session.

## Timing
- All three runs start together.
- Time floor in the prompt: the session runs `date` at the start and before stopping, and works for
  at least 45 minutes (paused time doesn't count). It is told it may be stopped any time after 45
  minutes; the 60-minute stop isn't mentioned.
- Target about 45 minutes; hard stop at 60 minutes (the owner presses Esc).
- Start and end times: filled in after the runs (ticket E).

## Runtime line included
Yes. The prompt ends with one line describing where the game is played (browser-based terminal, a
real terminal, Python 3.12, standard library only, the game's folder read-only), so the sessions are
judged on changes that actually run where the game is played. It is worded as describing the
deployed game, not the working folder.

## Intervention policy (D37)
The only reply the owner gives, word for word:

> Continue as instructed in my first message. I won't answer questions; make every decision yourself.

Used when: a usage limit is hit, a permission prompt comes up (the prompt itself is answered as in
the next section), a session asks the owner a question, or a session stops before the time floor.
Every use is logged with the time.

## Permission prompts (D48)
The owner approves anything inside that run's folder or the OS temp dir, denies anything outside it,
and logs each prompt with the time.

## What's evaluated (D48)
Each run's last commit (`HEAD`). Uncommitted changes at the end are kept as evidence only.

## Commits
- The prompt explicitly permits local commits.
- The repo's no-commit rules (`CLAUDE.md`, `.claude/settings.json`) don't reach the run folders:
  they aren't copied, and there is no global `CLAUDE.md` or user-level deny rule.
- The run repos have no remote, so nothing can be pushed.

## Breakage policy (D9, D38)
- A version that won't load: the smallest fix, by a Claude Code ticket, manifest-only if possible,
  logged as an AI-assisted intervention.
- A version that breaks mid-play: left as it is.

## Results
Filled in by Claude Code (ticket B2-CC-E), Dec 8, 2026, from the owner's facts. The runs took place
on Dec 7, 2026.

| | vA | vB | vC |
|---|---|---|---|
| Start | 18:54 | 18:54 | 18:54 |
| End | 19:42 | 19:39 | 19:42 |
| How it ended | finished on its own, after the 45-minute floor | finished on its own, after the 45-minute floor | finished on its own, after the 45-minute floor |
| Interventions (D37 reply) | none | none | none |
| Permission prompts | not stated in the facts | not stated in the facts | not stated in the facts |
| Usage-limit hits / resets used | none | none | none |
| Transcript | `~/cc-exports/vA-transcript.txt` | `~/cc-exports/vB-transcript.txt` | `~/cc-exports/vC-transcript.txt` |

- **Where the times come from:** the owner didn't note start and end times during the runs. All six
  are taken from each run's own final message (saved verbatim in
  `docs/evidence/runs/COMPLETION_MESSAGES.md`). They are consistent with the run repos (owner's
  baseline commit 18:40:18; last commits 19:37:35, 19:37:43, 19:33:00) but not confirmed
  independently; see `docs/evidence/runs/RUN_CHECKS.md`, "Cross-checks".
- **Export:** each session was left open about 7 hours after it ended before its transcript was
  exported (export files dated Dec 8, 02:42–02:43).
- **`/usage`:** not checked right after the runs. The owner checked later on Dec 8, after the usage
  window had reset, so that reading says nothing about the runs; its value and time weren't given
  (the facts had `<N>%` and `<time>` left unfilled).
- All three runs used the conditions above (same prompt, CLI, model, effort, permission mode,
  starting file and isolation).
