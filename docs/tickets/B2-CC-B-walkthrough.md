# Ticket B2-CC-B — Bug-fix walkthrough and ticket drafting (isolated)

## Prompt that produced this ticket

> Go

(Sent Dec 7, 02:32, after the Dec 7 decisions recorded in roadmap D28–D41.)

---

## Run mode: **Auto mode, in the Claude Code CLI, in `~/cc-walkthrough/`** (not the desktop app, not the main repo)

**Why auto is fine:** the session only reads, runs copies of the game, and writes two Markdown files in its own folder. It never sees the repo.

**Why isolated (D31):** six docs in the repo describe known bugs. This session must find bugs on its own so its list can be compared with `docs/notes/PARKED_OBSERVATIONS.md` afterward.

**Important:** paste **only** the block under "Paste this", not this whole file. Everything above it (D numbers, the reason for isolation) would tell the session things it shouldn't know.

**When:** after ticket A is committed. Write your values note while it runs (Breakdown 2, 1c).

**How to start it:**
```bash
cd ~/cc-walkthrough
claude --model claude-opus-5-5 --permission-mode auto
```
(Use the model flag and any `ENABLE_CLAUDEAI_MCP_SERVERS=false` prefix that worked in Step 0.) Type `/status` and check the Folder is `~/cc-walkthrough` and the model is Opus 5.5. Then paste the block.

**When it finishes:** type `/export` and save the conversation as `~/cc-walkthrough/walkthrough-transcript.txt` (if `/export` only offers the clipboard, paste it into that file in TextEdit). Then `/exit`.

---

## Paste this

```text
This folder contains main.py, a terminal text-adventure game I wrote in Python in 2022. I want a repaired version of it: the same game with the same writing, with the things that are broken fixed. In this session you will NOT change main.py. You'll explain the game and draft fix tickets that I will approve or reject.

Rules:
- Don't edit main.py. To run it, copy it into ./play/ or the OS temp dir and run the copy.
- Standard library only. Don't install anything.
- Work only in this folder and the temp dir. Don't search the rest of the computer for other copies of this game or notes about it.
- You may drive the game with scripted input, a pty, a seeded random module, or a wrapper that stubs time.sleep, but only in copies or wrapper scripts, never in main.py.
- Run `date` now. Aim to finish within about 25 minutes.

What counts as a bug to ticket:
- Crashes and broken logic, including mechanics that clearly don't work the way the code shows they were meant to (for example, a mechanic that is set up in the code but never takes effect).
- Leave writing, wording, spelling, typos, formatting and odd-but-working quirks alone unless they break play.
- Repair vs redesign: if the fix only makes existing code do what it already shows it was meant to do, it's repair and gets a ticket. If the fix would need behavior the code doesn't already imply (deciding what should happen when something reaches zero, adding a consequence, rebalancing), it's redesign: list it under "Considered but not ticketed".
- If a ticket depends on guessing what I intended, mark it "Intent guess" so I decide.
- Out of scope: restructuring, splitting files, renaming, style, performance, new features, and anything about running in a browser.

Write two files in this folder:

1. WALKTHROUGH.md — what the game does, in plain language with line numbers: the overall structure (classes and how the story flows), each mechanic (resources and crafting, hunting, combat, health and any other stats, day restarts and insanity), the endings and how each is reached, and the main paths a player can take.

2. TICKETS.md — one section per ticket, most severe first:
   - ID (T1, T2, ...) and a short title
   - Category: Crash / Broken logic / Intent guess
   - Where: line numbers
   - How to reproduce: inputs or code path
   - Evidence: what you ran and saw, or "found by reading only"
   - What's wrong, in one or two sentences
   - Smallest fix: the exact lines to change and what to change them to; no restructuring
   - Side effects or risks of the fix
   - Confidence: high / medium / low
   Then a section "Considered but not ticketed": anything that looked off but is voice, a quirk, or redesign, one line each with the reason.

When done, report: the number of tickets per category, how many were confirmed by running vs by reading only, the time taken (run `date` again), and the files you wrote. Then stop.
```

---

## Your checks after it finishes

```bash
ls ~/cc-walkthrough      # expect: main.py, WALKTHROUGH.md, TICKETS.md, walkthrough-transcript.txt, maybe play/
shasum -a 256 ~/cc-walkthrough/main.py
```
- **The hash matches the original's** (`55da3d85…7dfa`) → `main.py` untouched. Go to 1d.
- **It doesn't match:** the session edited `main.py` despite the rule. Note it (it's evidence) and bring it here before continuing.
- **No TICKETS.md, or the session asked you a question instead of finishing:** answer in one line ("Make the call yourself and finish the files"), and note that you did.
