# Collab log — Directed version

Starting point: tag `baseline-v1` (`bugfix-version/main.py`, SHA-256 a8dd4b523b046b7e7f26b325881e165f68affdd45b05cec0b7e4e020966cf533), copied to `collab-version/`.
Who decides: the owner. Claude Code proposes and builds. Ideas from a claude.ai chat are marked "Claude (chat)".
Setup: Claude Code desktop app, project root, Opus 5.5, my usual settings, no kickoff message: about an hour of free work in a fresh Claude Code session and a fresh claude.ai chat (D50). Nothing kept the session out of the run files. The tables below are filled in afterwards from the session log (ticket B3-CC-E), which also checks it for any access to the run files. Auto memory before Collab: the folder for this repo existed but was empty (0 files), so no notes about the runs could load; CLAUDE.md was last changed Dec 6 (0ae6b72), before the runs started.

Tables rebuilt at wrap-up from the session logs (ticket B3-CC-E v2, D50); not written during Collab.
23 of the 27 Collab session logs were deleted before wrap-up (by the owner, Dec 9 and Dec 10 ~09:25, while clearing out sessions). Rows that depend on them come from the commits, the ticket files, `docs/ux-overhaul/CHANGES.md`, the owner's messages to the claude.ai Collab chat (`docs/evidence/collab/OWNER_REQUESTS.md`, "OR n" below) and, as a secondary source, Claude (chat)'s wrap-up summary (`docs/evidence/collab/COLLAB_CHAT_SUMMARY.md`, "CS §n" below). "Log #n" is a surviving session log (`docs/evidence/collab/SESSIONS.md`). All times are America/New_York.

## Sessions

Collab window (commit times): `31ffd19` Dec 8 13:23 to `635eee3` Dec 10 02:29. Full list, with session IDs, hashes and deletion times, in `docs/evidence/collab/SESSIONS.md`.

| # | Started | Ended | Claude Code version | cwd / worktree | Notes |
|---|---|---|---|---|---|
| 1 | Dec 8 15:45:32 | Dec 8 15:50:55 | 2.1.335 | repo root, branch `main` | T0 up to its git steps; no git writes (owner: "I'll commit after you complete the ticket") |
| 2 | Dec 8 15:52:42 (forked from #1) | Dec 8 15:53:22 | 2.1.335 | repo root, `main` → `ux-overhaul` | T0 finished after the owner removed the add/commit/switch deny rules; ran `git switch -c ux-overhaul` and made `8dd7de3` |
| 3 | Dec 8 16:06:26 | Dec 8 16:10:33 | 2.1.335 | repo root, `ux-overhaul` | T0b (pasted steps from Claude (chat)); made `092d279` |
| 4 | Dec 10 01:38:06 | Dec 10 01:44:15 | 2.1.335 | repo root, `ux-overhaul` | Status-flash directions and hunting values (pasted from Claude (chat)); made `8ad6c80` |
| 5–8, 12 | not available (log deleted) | not available | not available | repo root | ticket not determinable; deleted Dec 9 10:21–11:07 |
| 9–11 | not available (log deleted) | not available | not available | worktrees `t1-core`, `t3-art`, `t2-engine` | T1, T3, T2; deleted Dec 9 11:03 |
| 13 | not available (log deleted) | not available | not available | worktree `t3b-art` | T3b alternative art; branch deleted unmerged |
| 14–22 | not available (log deleted) | not available | not available | worktrees `t4-panes` … `t12-screen` | T4–T12 and their b/c rounds; deleted Dec 10 09:25 |
| 23–27 | not available (log deleted) | not available | not available | repo root | not determinable; root-folder work without a surviving log includes the MERGE runs and the rules restore committed as `635eee3`; deleted Dec 10 09:26 |

## Changes

How rows are attributed (owner's rules from plan review):
- **Proposed by.**
  - "Owner" for anything in the owner's own messages, even when Claude (chat) or Claude Code worked out the details.
  - "Claude (chat)" when the owner's words answer a question or suggestion from Claude (chat). The decision is read from that answer.
  - "Claude Code, kept by owner" for choices a ticket session made that the owner kept.
  - "Claude Code" only where a surviving log shows Claude Code suggesting it and the owner replying.
  - Structural or workflow proposals from Claude (chat) that went into a ticket get their own row. Smaller refinements are noted as "details refined by Claude (chat)".
- **Decision.**
  - "Keep" / "good to keep" = accept. An answer that picks an offered option = accept.
  - "No …, instead …" = reject, with the alternative as its own Owner row.
  - An answer that changes the suggestion before it was built = modify.
  - "Addressed in my own changes later" / "a decision for later" = deferred.
  - A later round (b/c, MERGE fixes) is its own row and doesn't turn the earlier row into "modify". A reversed item keeps its original decision, and the reversal is a new row.
- **Reason.** The owner's own words (one sentence at most), otherwise "not stated".
- **Time.** When the change landed (commit time), or "chat" when it was a planning decision with no commit of its own. The shared chat shows no message times.
- **Ticket write-ups.** "written up as a ticket by Claude (chat)" marks proposals that reached Claude Code through a ticket file in `docs/ux-overhaul/tickets/`.

| # | Time | Proposed by | Proposal | Owner's decision | Owner's reason | Files changed |
|---|---|---|---|---|---|---|
| 1 | chat | Owner | Start with flowcharts of the paths to the two good endings, a list of the game's mechanics, and a whiteboard (OR 1–2; CS §0) | accept | not stated | none (made in the chat) |
| 2 | chat | Owner | Do the overhaul through Claude Code tickets with small manual steps, running tickets in parallel where possible (OR 4; CS §2) | accept | "I want this done as fast as possible." | `docs/ux-overhaul/tickets/` (via `d25c16e`, `8dd7de3`, `22a45d1`, `17706bc`) |
| 3 | chat | Owner | Never touch `original-version`, `bugfix-version` or `claude-version`, and keep hosting and the frontend unchanged for them (OR 4; CS §2) | accept | "I don't want that system to change for hosting any of those three version." | `CLAUDE.md`, `.claude/settings.json` (`8dd7de3`) |
| 4 | Dec 8 15:53 | Claude (chat) | The shared kit: `UI_CONTRACT.md`, ticket files, rules for Claude Code, and folder Edit deny rules for the protected folders, `site/` and `server/` (CS §2) | accept | not stated | `CLAUDE.md`, `.claude/settings.json`, `.gitignore`, `docs/ux-overhaul/` (`d25c16e`, `8dd7de3`) |
| 5 | Dec 8 16:10 | Claude (chat) | Python 3.12, standard library only; run everything with `python3.12` because this Mac's `python3` is 3.14 (CS §2) | accept | not stated | `CLAUDE.md` (`092d279`) |
| 6 | Dec 8 15:46 | Claude Code | (log #1) The owner creates the branch and commits; Claude Code does the file work only | reject (owner first agreed, then lifted the git deny rules for the session) | not stated | none |
| 7 | Dec 8 15:52 | Owner | (log #2) Allow Claude Code `git add`, `commit` and `switch` in the session: the owner removed those deny rules from `.claude/settings.json` | accept | "I want you to be allowed those in this session." | `.claude/settings.json` (committed in `8dd7de3`) |
| 8 | Dec 8 16:10 – Dec 9 10:22 | Claude (chat) | Temporarily lift the read-only git rules for the overhaul: replace CLAUDE.md's "Git: read-only" section, remove the `git merge` deny rule (CS §2) | accept | not stated | `CLAUDE.md` (`092d279`), `.claude/settings.json` (`8dcb07a`) |
| 9 | Dec 8–9 | Claude (chat) | Parallel worktrees, created by hand (the desktop app ignores `worktree.baseRef`), moved to `~/Personal-Projects/TFI-worktrees/` (the app can't open folders inside `.claude/`) (CS §2) | accept | not stated | none in the repo (`git worktree add`, run by the owner, OR 9, 19) |
| 10 | Dec 8–10 | Claude (chat) | Every ticket session first checks its branch and top commit; every merge is followed by a protected-folder diff check and `make check-original` (CS §2) | accept | not stated | ticket prompts; `docs/ux-overhaul/tickets/MERGE.md` |
| 11 | Dec 9 | Claude (chat) | Test in the browser through ttyd, always with full paths (CS §2) | accept | not stated | none (testing steps) |
| 12 | Dec 8 16:10 | Owner | T0b: remove the double line breaks in the title's How to play text (OR 8; CS §2) | accept | not stated | `collab-version/main.py` (`092d279`) |
| 13 | Dec 8 17:19 | Claude (chat) | Refactor the game state first: globals into a `GameState`, the recursion replaced by a loop; track `scene` apart from `setting`. Written up as a ticket by Claude (chat) (T1) (CS §1) | accept | not stated | `collab-version/main.py`, `game/`, `ui/`, `tests/` (`7631667`) |
| 14 | Dec 8 17:13 | Claude (chat) | A custom standard-library renderer instead of curses: full colour, mouse hover, dimming, sending only changed cells, always restoring the terminal. Written up as a ticket by Claude (chat) (T2) (CS §1) | accept | not stated | `collab-version/ui/`, `tests/`, `tools/` (`011bc13`) |
| 15 | Dec 8 17:19 | Owner | The start screen stays the same. Written up as a ticket by Claude (chat) (T1) (OR 3; CS §1.1) | accept | not stated | kept; later title edits are rows 47, 54, 74, 80, 83 |
| 16 | Dec 8 17:19 | Owner | Auto mode at about 60–65% of its old speed (first version: 0.62×). Written up as a ticket by Claude (chat) (T1, T4) (OR 3; CS §1.2) | accept | not stated | `collab-version/game/`, `ui/` (`7631667`, `b1b2a1b`) |
| 17 | Dec 8 17:19 – Dec 9 12:26 | Owner | No "(ENTER)" on each line in manual mode; a dim ▸ marks the waiting line. Written up as a ticket by Claude (chat) (OR 3; CS §1.3) | accept | not stated | `collab-version/ui/` (`7631667`, `b1b2a1b`) |
| 18 | Dec 8 17:19 – Dec 9 12:26 | Owner | No blank lines between lines in manual mode. Written up as a ticket by Claude (chat) (OR 3; CS §1.4). Reversed later by row 56 | accept | not stated | `collab-version/ui/` (`7631667`, `b1b2a1b`) |
| 19 | Dec 8 17:19 | Owner | Enter can't be pressed during the "..." before "Nothing.". Written up as a ticket by Claude (chat) (T1) (OR 3; CS §1.5) | accept | not stated | `collab-version/game/`, `ui/` (`7631667`) |
| 20 | Dec 9 12:26 | Owner | Split screen: story on the left, scene art, menus and fights on the right; minimum window 120×34 with a "make the window larger" pause (details refined by Claude (chat)). Written up as a ticket by Claude (chat) (T2, T4) (OR 3; CS §1.6) | accept | not stated | `collab-version/ui/` (`011bc13`, `b1b2a1b`) |
| 21 | Dec 9 12:26 | Owner | Status is no longer an action: a permanent status table at the bottom right, with an Inventory button. Written up as a ticket by Claude (chat) (T4) (OR 3; CS §1.7) | accept | not stated | `collab-version/ui/` (`b1b2a1b`) |
| 22 | Dec 9 12:26 | Owner | Status changes flash green for good and red for bad. Written up as a ticket by Claude (chat) (T4) (OR 3; CS §1.8) | accept | not stated | `collab-version/ui/` (`b1b2a1b`) |
| 23 | Dec 8 17:13 | Owner | Static, coloured ASCII art of each scene above the status box (9 scenes, drawn procedurally). Written up as a ticket by Claude (chat) (T3) (OR 3; CS §1.9, §3) | accept | not stated | `collab-version/art/`, `tools/`, `tests/` (`44e03f9`) |
| 24 | Dec 9 12:24 | Owner | A mouse menu over the middle ~40% of the right half, with hover highlighting; keyboard controls too, and greyed-out options with the reason on hover in place of "help" (details refined by Claude (chat)). Written up as a ticket by Claude (chat) (T5) (OR 3; CS §1.10) | accept | not stated | `collab-version/ui/` (`f41a77d`) |
| 25 | Dec 9 12:24 | Owner | Rest: the right half fades to black, waits, fades back and shows the result. Written up as a ticket by Claude (chat) (T5) (OR 3; CS §1.11) | accept | not stated | `collab-version/ui/` (`f41a77d`) |
| 26 | Dec 9 12:23 | Owner | Hunting minigame: ground line, `@`, the animal's letter, red fade on a hit, blink on a miss. Written up as a ticket by Claude (chat) (T6) (OR 3; CS §1.12) | accept | not stated | `collab-version/ui/` (`a728fdf`) |
| 27 | Dec 9 12:24 | Owner | Manage resources as a mouse menu with the same messages. Written up as a ticket by Claude (chat) (T5) (OR 3; CS §1.13) | accept | not stated | `collab-version/ui/` (`f41a77d`) |
| 28 | Dec 9 12:25 | Owner | Combat box: options below, an arena above, symbol colours for damage, block, heal and focus, HP bars, a fade on death. Written up as a ticket by Claude (chat) (T7) (OR 3; CS §1.14) | accept | not stated | `collab-version/ui/` (`2f8a010`) |
| 29 | Dec 9 15:45 | Owner | Endings hide the right half. Written up as a ticket by Claude (chat) (T8) (OR 3; CS §1.15) | accept | not stated | `collab-version/ui/` (`a8d7277`) |
| 30 | Dec 9 12:25 | Claude (chat) | Combat has 5 options, so Run needs a place (question 1 of 6) | accept: "2×2 grid plus a small Run button" | not stated | `collab-version/ui/` (`2f8a010`) |
| 31 | Dec 9 12:23 | Claude (chat) | Widen the hunting window because of network lag on the live site (question 2 of 6) | accept: "OK to widen it to about 0.25–0.75 s" | not stated | `collab-version/ui/` (`a728fdf`) |
| 32 | Dec 9 12:25 | Claude (chat) | Where combat messages go (question 3 of 6) | modify: story side, plus floating green "+X" / red "−X" by the symbol and the HP bar updating | not stated | `collab-version/ui/` (`2f8a010`) |
| 33 | Dec 9 | Claude (chat) | Use the same fade for every death (question 4 of 6) | accept: "Fade on all deaths" | not stated | `collab-version/ui/` (T5–T8) |
| 34 | Dec 8 17:19 | Claude (chat) | The dots and the Insanity ending may follow the speed change (question 5 of 6) | accept: "That's fine." | not stated | `collab-version/game/` (`7631667`) |
| 35 | Dec 8 17:19 | Owner | The Insanity ending speeds up gradually (3.0 s per line, 10% faster each line, down to 0.05 s; details refined by Claude (chat)) (OR 4; CS §1 Q5) | accept | not stated | `collab-version/game/` (`7631667`) |
| 36 | Dec 9 | Claude (chat) | What the status box does during fights (question 6 of 6) | accept: "Status box stays but goes black and only updates once the fight is over." Reversed later by row 61 | not stated | `collab-version/ui/` (T7/T8) |
| 37 | Dec 9 15:45 | Claude (chat) | T8 additions: the new UI is the default, `FI_UI=plain` still works and is used when input is piped, pty tests, `FI_TEST_FAST` (CS §4) | accept | not stated | `collab-version/main.py`, `ui/`, `tests/` (`a8d7277`) |
| 38 | chat | Owner | Generate the scene art from images with glyphcss (OR 16) | reject (dropped by the owner) | "I can't really find good images to use at this scale, and glyphcss only lets me do 95 × 38 cells at a minimum." | none |
| 39 | Dec 9 (branch `ux/t3b-art`) | Owner | Have Claude Code make 9 new scene images to compare with the old ones (bold, simple silhouettes; details refined by Claude (chat)) (OR 17). CS §3 marks this "(Claude)" | reject: "I prefer the original arts (NOT the alternatives)." | not stated | none on `main`; branch `ux/t3b-art` deleted unmerged (OR 20) |
| 40 | Dec 9 15:45 | Owner | Playtest: menus flickered see-through between calls (OR 23; CS §4.1). The integration fixes in this round were refined by Claude (chat) | accept | not stated | `collab-version/ui/` (`a8d7277`) |
| 41 | Dec 9 15:45 | Owner | Playtest: long combat hover text cut off with "..." should wrap (now up to 3 lines) (OR 23; CS §4.2) | accept | not stated | `collab-version/ui/` (`a8d7277`) |
| 42 | Dec 9 15:45 | Owner | The ground line in the hunting and combat boxes is coloured by scene (OR 23; CS §3, §4.3) | accept | not stated | `collab-version/ui/`, `art/` (`a8d7277`) |
| 43 | Dec 9 15:45 | Owner | Status flashes last a little longer (1.2 s) (OR 23; CS §4.4) | accept | not stated | `collab-version/ui/` (`a8d7277`) |
| 44 | Dec 9 15:45 | Owner | The "..." dots back to their original speed, still blocking input (OR 23; CS §4.5) | accept | not stated | `collab-version/ui/` (`a8d7277`) |
| 45 | Dec 9 15:45 | Owner | The inventory panel says "Esc or Inventory to close" (OR 23; CS §4.6) | accept | not stated | `collab-version/ui/` (`a8d7277`) |
| 46 | Dec 9 15:45 | Owner | A raw `[3m` / `[0m` showed in "You remember dying" (OR 23; CS §4.7) | accept | not stated | `collab-version/ui/` (`a8d7277`) |
| 47 | Dec 9 18:41 | Claude (chat) | Title text: what to change (22 questions, no. 1) | modify: "Change only the "help," "Check your status," and "you are wake up" parts." | not stated | `collab-version/main.py` (`c998ddf`) |
| 48 | Dec 9 18:41 | Claude (chat) | Heal message shows the HP actually healed (no. 2) | accept | not stated | `collab-version/game/` (`c998ddf`) |
| 49 | Dec 9 18:41 | Claude (chat) | Refuse Shell Armor when better armor is worn, like weapons (no. 3) | accept | not stated | `collab-version/game/` (`c998ddf`) |
| 50 | Dec 9 18:41 | Claude (chat) | Where the art-generation script lives (no. 4) | accept: "Keep it under collab-version/tools/" | not stated | `collab-version/tools/` (`c998ddf`) |
| 51 | Dec 9 15:45 | Claude (chat) | The compact `‹ Run ›` button (no. 5) | accept: "Compact run works and is good to keep" | not stated | `collab-version/ui/` (`a8d7277`) |
| 52 | Dec 9 18:41 | Claude (chat) | The route bot and the new UI (no. 6) | accept: "Make it set FI_UI=plain for the collab version" | not stated | `tools/route_bot.py` (+7, outside `collab-version/`) (`c998ddf`) |
| 53 | Dec 9 | Claude (chat) | Keep the dim ▸ in manual mode (no. 7) | accept: "Keep the dim." | not stated | `collab-version/ui/` |
| 54 | Dec 9 18:41 | Owner | A title line saying Enter, Space or a click continues in manual mode (OR 28) | accept | not stated | `collab-version/main.py` (`c998ddf`) |
| 55 | Dec 9 | Claude (chat) | Story choices stay clickable buttons (no. 8) | accept: "Keep" | not stated | `collab-version/ui/` |
| 56 | Dec 9 18:45 | Owner | An empty line between story lines again, half-height if possible (a full line; half-height isn't possible in a terminal). Reverses row 18 (OR 28; CS §1.4, §6.1) | accept | not stated | `collab-version/ui/` (`6566386`) |
| 57 | Dec 9 18:45 | Claude (chat) | How the hour-24 (later midnight) restart looks (no. 9) | modify: the owner described a crack over the right half, ideally animated, a fade, the time in large type, another fade, then the restart | not stated | `collab-version/ui/` (`6566386`) |
| 58 | Dec 9 | Claude (chat) | Press within 0.25 s counts as too early; win/run-away messages up to 4 s; keep the 120×34 minimum (nos. 10–12) | accept: "Keep" (×3) | not stated | `collab-version/ui/` |
| 59 | Dec 9 18:41 | Claude (chat) | A hint about Branch 1's hidden ax requirement (no. 13) | reject: "No hint." | not stated | none |
| 60 | Dec 9 18:41 | Owner | Instead of a hint: after failing at the unfamiliar beach, a memory plays (". . .", five lines, ". . .") before the beach (OR 28; CS §6) | accept | not stated | `collab-version/game/` (`c998ddf`) |
| 61 | Dec 9 18:45 | Owner | Combat hover text shows the player's numbers, and a combat stats panel replaces the blank status box during fights. Reverses row 36 (OR 28; CS §6.6) | accept | not stated | `collab-version/ui/`, `game/` (`c998ddf`, `6566386`) |
| 62 | chat | Claude (chat) | Branch 2 forest trap; combat quirks; insanity having no effect (nos. 14–16) | deferred: "This will be addressed in my own changes later" (×3) | not stated | none |
| 63 | Dec 9 18:41 | Claude (chat) | Spelling (no. 17) | accept: "Fix spelling everywhere, without rewording" | not stated | `collab-version/game/`, `main.py` (`c998ddf`) |
| 64 | Dec 10 02:29 | Claude (chat) | What happens to the git rules after the overhaul (no. 18) | accept: "I want them restored afterwards" | not stated | `CLAUDE.md`, `.claude/settings.json` (`635eee3`) |
| 65 | Dec 9–10 | Claude (chat) | The overhaul files (no. 19) | accept: "Keep them as long as they don't mess with anything" | not stated | `docs/ux-overhaul/` kept |
| 66 | Dec 10 02:09 | Claude (chat) | How to merge into `main` (no. 20) | accept: "normal merge" | not stated | merge commit `03f6dfc` (run by the owner, OR 41) |
| 67 | chat | Claude (chat) | Hunting over the real network; the `versions.json` entry (nos. 21–22) | deferred: "This is a decision for later" (×2) | not stated | none (the entry was later set by hand, row 123) |
| 68 | Dec 9 18:45 | Owner | Auto mode waits based on line length (0.9 s + 0.045 s per character, at most 8 s; formula by Claude (chat), confirmed by the owner as call 4: "Good, keep this") (OR 28, 29; CS §1.2) | accept | not stated | `collab-version/ui/`, `game/` (`c998ddf`, `6566386`) |
| 69 | Dec 9 18:41 | Owner | A line of the New Beginnings ending art is corrupted (cause found by Claude (chat): `\\` prints as one backslash; its fix confirmed as call 7: "Good, keep this.") (OR 28, 29; CS §6.3) | accept | not stated | `collab-version/game/` (`c998ddf`) |
| 70 | Dec 9 18:45 | Owner | A 7–10 line gap after an ending's title art (8 lines) (OR 28; CS §6.4) | accept | not stated | `collab-version/ui/`, `game/` (`c998ddf`, `6566386`) |
| 71 | Dec 9 18:45 | Owner | Centre the title and all ending screens (OR 28; CS §6.5) | accept | not stated | `collab-version/ui/` (`6566386`) |
| 72 | Dec 9 18:41 | Owner | Scene art during the Escape ending's story, including a new hospital room (OR 28; CS §3, §6.7). Reversed by row 79 | accept | not stated | `collab-version/art/` (`c998ddf`) |
| 73 | Dec 9 18:45 | Owner | Fade between title/ending mode and the split screen (the title can only fade in; found by Claude (chat)) (OR 28; CS §6.8) | accept | not stated | `collab-version/ui/` (`6566386`) |
| 74 | Dec 9 18:41 | Claude (chat) | New title wording ("Keep an eye on the status box…", "Hover over any option…") (call 6) | accept: "Good, keep this." | not stated | `collab-version/main.py` (`c998ddf`) |
| 75 | Dec 9 18:45 | Claude (chat) | Hour-24 restart shows "6:00 AM" with the date underneath (call 1) | modify: 12:00 AM stepping back an hour at a time, slowly then faster, to 6:00 AM, a fade, then 3/14/22, with no date on the first restart | not stated | `collab-version/ui/` (`6566386`, `ca64d6e`) |
| 76 | Dec 9 18:41 | Claude (chat) | Spell the raft-memory line "get off" (call 2) | accept: "Good, that was a typo" | not stated | `collab-version/game/` (`c998ddf`) |
| 77 | Dec 9 18:41 | Claude (chat) | The raft memory plays after every death at the unfamiliar beach caused by a missing ax or vines (call 3) | modify: only after reaching the unfamiliar beach and actively failing the escape | not stated | `collab-version/game/` (`c998ddf`) |
| 78 | Dec 9 18:41 | Claude (chat) | Only the Escape ending shows art during its story; New Beginnings and Insanity hide the right half (call 5) | modify: New Beginnings also shows art during its story; Insanity gets none | not stated | `collab-version/game/`, `ui/` (`c998ddf`) |
| 79 | Dec 9 19:10 | Owner | No art during the story part of any ending (OR 30; CS §6.7). Reverses rows 72 and 78 | accept | "I've changed my mind." | `collab-version/game/`, `main.py` (`ef97ca7`) |
| 80 | Dec 9 19:10 | Owner | Title: "state of your health" on one line, an empty line, then "Hover…"; the prompt reads "Manual, or Auto" (OR 30; CS §6) | accept | not stated | `collab-version/main.py` (`ef97ca7`) |
| 81 | Dec 9 19:21 | Owner | After the crack, the frozen scene discolours randomly, faster and faster, then fades to black (3–5 s) (OR 30; CS §6). Reversed by row 84 | accept | not stated | `collab-version/ui/` (`ca64d6e`) |
| 82 | Dec 9 19:21 | Owner | Re-request: not done in the earlier round. Combat hover messages with the player's numbers, the numbers coloured in the hover and the panel, no gear names (OR 30; CS §6) | accept | not stated | `collab-version/ui/`, `game/` (`ca64d6e`, `a73ebe5`) |
| 83 | Dec 9 19:50 | Owner | "THE" and "FORGOTTEN" on one line in the title (falls back to stacked in narrow windows; refined by Claude (chat)) (OR 31; CS §6) | accept | not stated | `collab-version/main.py` (`a73ebe5`) |
| 84 | Dec 9 19:57 | Owner | Replace the random colours with grey and black blotches that spread until the screen is black. Reverses row 81 (OR 31; CS §6) | accept | not stated | `collab-version/ui/` (`990793c`) |
| 85 | Dec 9 19:50 | Owner | Hover wording "Attack - deal damage [A]" and "Run - try to escape the battle" (OR 31; CS §6) | accept | not stated | `collab-version/game/`, `ui/` (`a73ebe5`, `990793c`) |
| 86 | Dec 9 19:57 | Owner | The attacker's symbol slides about halfway across and back, for both sides (OR 31; CS §6) | accept | not stated | `collab-version/ui/` (`990793c`) |
| 87 | chat | Owner | Add hunger, time and insanity to the paths whiteboard (OR 32) | accept | not stated | none (made in the chat) |
| 88 | Dec 9 22:47 | Owner | During combat, split the status panel: the player's side and an enemy "mirror" side (fields: name, temperament, HP, Attack, Armor, Heal, current Focus, Block when active) (OR 34, 35; CS §8) | accept | not stated | `collab-version/ui/` (`4506e25`) |
| 89 | Dec 9 22:26 | Owner | Hunger starts at 12 each day; 5–9 is renamed "Satiated" (OR 34; CS §8) | accept | not stated | `collab-version/game/` (`4e0a683`) |
| 90 | Dec 9 22:26 | Owner | Hunger affects combat: Hungry caps HP at 85%, Starving at 70% with −1 attack and −1 heal (OR 34; CS §8) | accept | not stated | `collab-version/game/` (`4e0a683`) |
| 91 | Dec 9 22:26 | Owner | The day runs 6:00 AM to 12:00 AM; story jumps take 1 h, the knockout 3 h; Starving doubles jumps (not the knockout) (OR 34; CS §8) | accept | not stated | `collab-version/game/` (`4e0a683`) |
| 92 | Dec 9 22:47 | Owner | The watch shows minutes and ticks live: one game minute per real second (OR 34; CS §8, marked "(?)" there, confirmed by the owner) | accept | not stated | `collab-version/ui/`, `game/` (`4e0a683`, `4506e25`) |
| 93 | Dec 9 22:26 | Owner | Running from a fight: +30 minutes and +1 hunger (OR 34; CS §8) | accept | not stated | `collab-version/game/` (`4e0a683`) |
| 94 | Dec 9 22:26 | Owner | Insanity becomes Sanity: starts at 20, −4 per death, 0 = Insanity ending, levels Sane / Fraying / Unstable / Fractured (OR 34; CS §8) | accept | not stated | `collab-version/game/` (`4e0a683`) |
| 95 | Dec 9 22:47 | Owner | Low sanity makes attacks and hunting hits miss (1/8, 1/4, 1/2) with "You...missed?" (OR 34; CS §8) | accept | not stated | `collab-version/game/`, `ui/` (`4e0a683`, `4506e25`) |
| 96 | Dec 9 22:47 | Owner | Sanity blotches over the right half: Unstable 1–3 about every 4 min for 4 s, Fractured 3–5 about every 2 min for 7 s, out of sync (OR 34; CS §8). Timings changed by row 108 | accept | not stated | `collab-version/ui/` (`4506e25`) |
| 97 | Dec 9 22:47 | Owner | Glitched story lines: Unstable once every 20–30 lines, Fractured every 10–20 (OR 34; CS §8) | accept | not stated | `collab-version/game/`, `ui/` (`4e0a683`, `4506e25`) |
| 98 | Dec 9 22:26 | Owner | Rest heals fully (to the hunger cap), +1 sanity, +1 hour (OR 34; CS §8) | accept | not stated | `collab-version/game/` (`4e0a683`) |
| 99 | Dec 9 22:26 | Owner | Enemy temperaments, 20% each: Aggressive, Defensive, Serene, Strong Willed (40% for their action) and Erratic (equal) (OR 34; CS §8) | accept | not stated | `collab-version/game/` (`4e0a683`) |
| 100 | Dec 9 22:26 | Owner | Guardian Beast phases by HP: Strong Willed, Defensive, Aggressive, Serene (OR 34; CS §8). Order changed by row 110 | accept | not stated | `collab-version/game/` (`4e0a683`) |
| 101 | Dec 9 22:26 | Owner | Guardian rule: a player at full HP, Full or Satiated, Sane, with max armor and blocking is never killed in one hit and keeps 3 HP (hard cap of 24 raw damage worked out by Claude (chat)) (OR 35; CS §8) | accept | "That isn't a skill issue and is impossible to avoid." | `collab-version/game/` (`4e0a683`) |
| 102 | Dec 9 22:26 | Claude (chat) | The clock stops during story text; each jump's hour is added when its text finishes (OR 35) | accept | "That +1 hours for each jump is meant to represent the story time." | `collab-version/game/`, `ui/` (`4e0a683`, `4506e25`) |
| 103 | Dec 9 22:26 | Claude (chat) | Clock and hunger questions: the clock runs only while the player is in control; +1 hunger per 2 game hours; HP drops to the new cap, eating raises the cap but doesn't heal, rest heals to the cap; after Continue, sanity resets to 20 before the restart's cost; rest's +1 sanity capped at 20; a miss still slides then shows "miss"; the enemy panel fields (Step 5 decisions 1, 2, 5, 8, 9, 13, 15) | accept: "While the player controls", "+1 per 2 game hours", "Yes to all three", "Yes" | not stated | `collab-version/game/`, `ui/` (`4e0a683`, `4506e25`) |
| 104 | Dec 9 22:26 | Claude (chat) | Midnight mid-fight or mid-action: finish it, then reset (decision 3) | reject: "day resets mid action or mid fight." | "It doesn't matter what the player is doing, if it hits 12, the "reality" cracks and it sends them back." | none |
| 105 | Dec 9 22:47 | Owner | Midnight interrupts anything, including fights and menus (OR 35; CS §8, marked "(?)" there, confirmed by the owner) | accept | (as row 104) | `collab-version/game/`, `ui/` (`4e0a683`, `4506e25`) |
| 106 | Dec 9 22:26 | Claude (chat) | Doubling while Starving, which restarts cost sanity, showing the HP cap, glitch strength, blotch timing and the hunting box (decisions 4, 6, 7, 10, 11) | modify: running doubles but rest doesn't; deaths and starvation −4, the day reset −3; a red [Starving] reason next to the cap; story lines only, 30–50% / 40–70% replaced; blotches may cover any part, the hunting box included, at most 20% / 60% | "…they could technically cover the hunting box and that's just bad luck." | `collab-version/game/`, `ui/` (`4e0a683`, `4506e25`) |
| 107 | Dec 9 22:26 | Owner | Cougar gets heal 1; wolf gets attack 2 and focus +1; enemies without an option have it dropped and its chance spread equally so their type stays the most likely (OR 35; CS §8, cougar/wolf marked "(?)" there, confirmed by the owner) | accept | not stated | `collab-version/game/` (`4e0a683`) |
| 108 | Dec 10 01:00 | Owner | Blotch timing in real seconds: Unstable about every 75 s, Fractured about every 40 s (OR 37; CS §8) | accept | not stated | `collab-version/ui/` (`c56c2ca`) |
| 109 | chat | Claude (chat) | Soften the death spiral with a sanity refill on reaching a branch (OR 35 replies to it) | reject | "A fourth run should be very difficult." | none |
| 110 | Dec 10 00:46 – 01:00 | Owner | Guardian Beast: HP bar in the phase colour, new order 70–100% Strong Willed, 40–69% Defensive, 20–39% Serene, below 20% Aggressive, "Temperament:" shown, and healing can return it to an earlier phase. Reverses row 100's order and row 112's "no temperament label" (OR 38; CS §8) | accept | "I think having phases is a good idea." | `collab-version/game/`, `ui/` (`521f9c9`, `c56c2ca`) |
| 111 | Dec 9 23:19 – 23:24 | Owner | Enemy streaks: Aggressive/Defensive/Serene +50% for each repeat of their action, up to 3, then back to normal, no focus stacking; Strong Willed stacks focus with no cap; Guardian +1 per repeated attack, block or heal (OR 36; CS §8) | accept | not stated | `collab-version/game/`, `ui/` (`cd4aa85`, `38ea271`) |
| 112 | Dec 9 23:19 | Owner | Guardian Beast focus capped at 3 stacks (+15); no temperament label (OR 36, 37) | accept | not stated | `collab-version/game/` (`cd4aa85`) |
| 113 | Dec 9 23:19 | Claude (chat) | Guardian Beast focus capped at +16 (CS §8) | reject (owner set 3 stacks, +15, row 112) | not stated | none |
| 114 | Dec 9 23:19 – 23:24 | Owner | Re-request: not done in the earlier round. The panel is still labelled "Insanity" in T11 (OR 36) | accept | "Its supposed to be called "Sanity"" | `collab-version/game/`, `ui/` (`cd4aa85`, `38ea271`) |
| 115 | Dec 10 00:46 | Owner | Only the temperament's own action is ever buffed; a Defensive goblin was buffing everything (OR 37; CS §8) | accept | "Its defensive, it should only get block buffs." | `collab-version/game/` (`521f9c9`) |
| 116 | Dec 10 00:46 – 01:19 | Owner | The player's combat stats didn't match their gear (heal +2 with magic armor); T12's demo used scripted rules (OR 36, 37; CS §8) | accept | not stated | `collab-version/game/`, `tools/` (`521f9c9`, `c56c2ca`, `f5b1fac`) |
| 117 | Dec 10 01:00 | Owner | HP display "HP 17/20 −3 [Hungry]" with the −3 in red, and a 20-point combat HP bar with the capped part greyed (OR 37; CS §8) | accept | not stated | `collab-version/ui/` (`c56c2ca`) |
| 118 | Dec 9 22:26 – Dec 10 00:46 | Claude Code, kept by owner | Choices the ticket sessions made: clock paused at the ending's Quit/Continue; the boss stops choosing Focus at its cap; glitches keep spaces and italics codes; `FI_TEST_FAST` returns "missed"; the enemy Block streak starts from a base of 2; separate random generators for the visual effects (CS §8) | accept | not stated | `collab-version/game/`, `ui/`, `tests/` (`4e0a683`, `4506e25`, `521f9c9`) |
| 119 | Dec 10 01:14 – 01:19 | Claude Code, kept by owner | MERGE of T11/T12 with fixes, including `demo_combat` boss phases | accept | not stated | `collab-version/tests/`, `tools/` (`c7b8839`, `f5b1fac`) |
| 120 | Dec 10 01:44 | Owner | Hunger going down flashes green; sanity going up flashes green and down red (log #4; OR 39) | accept | "It should be green since its a good thing that it goes down." | `collab-version/ui/`, `game/`, `tests/`, `docs/ux-overhaul/CHANGES.md` (`8ad6c80`) |
| 121 | Dec 10 01:44 | Owner | Hunting food values: rabbit −2, duck −3, deer −4, boar −5, fish −1 to −3, turtle −3 (+2–4 shell shards) (log #4; OR 39) | accept | not stated | `collab-version/game/` (`8ad6c80`) |
| 122 | chat | Owner | Fully update the whiteboard to the final rules (OR 40; CS §9) | accept | not stated | none (made in the chat) |
| 123 | Dec 10 02:07 | Owner | Set the collab entry in `site/versions.json` to "ready", with a summary written by Claude (chat) and pasted in by hand (CS §9) | accept | not stated | `site/versions.json` (`f5fb50d`) |
| 124 | Dec 10 02:29 | Claude Code, kept by owner | In the restored rules, change "commit" to "change" in the UI-contract bullet instead of deleting it (OR 41; CS §9) | accept | not stated | `CLAUDE.md` (`635eee3`) |
| 125 | Dec 10 02:29 | Claude (chat) | Keep the folder Edit deny rules and `worktree.baseRef` in the settings after the restore (CS §9) | accept (kept in `635eee3`; removed Dec 10 09:41–09:54 by the owner's restore commits, see Process notes) | not stated | `.claude/settings.json` (`635eee3`) |
| 126 | Dec 10 ~02:30 | Claude (chat) | The site said "collab isn't available yet" because Fly hadn't been redeployed: run `fly deploy` (OR 41; CS §9) | accept (Fly v3 deployed around 02:30; not logged) | not stated | none (deploy) |

Open at the end of the chat, with no owner decision recorded (CS §10), so not in the table: check hunting over the real network; check the window size on the live site; the Fractured-vs-Serene-healer stalemate; limiting rest's sanity to the first rest each day; housekeeping (folder blocks, test time, the unpushed `ux-overhaul` branch, deleting `TFI-worktrees` and `TFI-art-tools`). The owner's own "for later" list (Branch 2 forest trap, the starting-block quirk, the unused tribesman) is covered by row 62.

## Process notes (computed at wrap-up)

**Git writes during Collab (an exception to D22).** D22 says the owner commits. During the overhaul the git deny rules were lifted, and Claude Code ran git writes:

| When | Who | What | Evidence |
|---|---|---|---|
| Dec 8 15:52:58 | Claude Code (log #2) | `git switch -c ux-overhaul` | log #2 |
| Dec 8 15:53:09 | Claude Code (log #2) | `git add` + `git commit` → `8dd7de3` T0 | log #2 |
| Dec 8 16:08:29 | Claude Code (log #3) | `git add` + `git commit` → `092d279` T0b | log #3 |
| Dec 8 17:13 – Dec 10 01:00 | Claude Code (worktree sessions, logs deleted) | 20 commits carrying `Co-Authored-By: Claude Opus 5.5`: `011bc13` T2, `44e03f9` T3, `7631667` T1, `a728fdf` T6, `f41a77d` T5, `2f8a010` T7, `b1b2a1b` T4, `a8d7277` T8, `c998ddf` T9, `6566386` T10, `ef97ca7` T9b, `ca64d6e` T10b, `a73ebe5` T9c, `990793c` T10c, `4e0a683` T11, `4506e25` T12, `cd4aa85` T11b, `38ea271` T12b, `521f9c9` T11c, `c56c2ca` T12c | commit trailers |
| Dec 9 15:57 | Claude Code (MERGE session, log deleted) | `git merge --no-ff ux/t8-integrate` → `214381c` | Claude Code's report pasted in OR 25 |
| Dec 10 01:14, 01:19 | Claude Code (MERGE session, log deleted) | `c7b8839`, `f5b1fac` MERGE (+fixes), with the trailer | commit trailers |
| Dec 10 01:44:00 | Claude Code (log #4) | `git add` + `git commit` → `8ad6c80` | log #4 |
| Dec 9 11:00:53, 13:51:24, 22:04; Dec 10 01:04 | not determinable (logs deleted; no trailer) | branch merges `e7fd265`, `11f80df`, `a9ffe0f`, `12e0f30`, `c85bd27`, `64447dc`, `5ad8876`, `9f55913`, `7dc2fec`, `f465d97`, `a38365c` | — |
| Dec 9 10:22, 18:11, 22:09; Dec 10 02:07 | not determinable (no trailer) | `8dcb07a` CC rules update, `22a45d1` Step 4 tickets, `17706bc` Step 5 tickets, `f5fb50d` Mark collab version ready (the owner doesn't remember who made `f5fb50d`) | — |
| Dec 10 02:09, 02:29 | the owner, in the terminal | `git switch main`, `git merge --no-ff ux-overhaul` → `03f6dfc`; `git commit -am` → `635eee3`; `git push origin main` | owner's terminal output pasted in OR 41 |

The owner also created and removed all worktrees and branches by hand (`git worktree add/remove`, `git branch -d/-D`, OR 9, 19, 20, 24). In total, 24 commits in the window carry Claude Code's co-author trailer (`8dd7de3` was also made by Claude Code but has no trailer), and the evidence shows Claude Code running one branch switch and one merge.

**Rule changes and restore** (`git log -p` on `CLAUDE.md` and `.claude/settings.json`):
- `8dd7de3` (T0, Claude Code, Dec 8 15:53):
  - adds the ux-kit rules section to CLAUDE.md;
  - adds four folder Edit deny rules (`bugfix-version`, `claude-version`, `site`, `server`) and `"worktree": {"baseRef": "head"}`;
  - commits the owner's removal of the `git add`, `git commit` and `git switch` deny rules.
- `092d279` (T0b, Claude Code, Dec 8 16:10): replaces CLAUDE.md's "Git: read-only" section with the owner's text and adds the `python3.12` rule.
- `8dcb07a` "CC rules update" (Dec 9 10:22): removes the `git merge` deny rule.
- `635eee3` (Dec 10 02:29):
  - restores the read-only git section and the four git deny rules (add, commit, switch, merge);
  - removes the "commit on your branch" bullet and changes "commit" to "change" in the UI-contract bullet (row 124);
  - keeps the folder Edit blocks and `worktree.baseRef`. Claude (chat)'s summary says these were to stay (CS §9).
- After the window, the owner's restore commits removed the ux-kit rules from CLAUDE.md, the four folder Edit deny rules and `worktree.baseRef`. Only `Edit(/original-version/**)` and the git deny rules remain:
  - `9fa1a86` "Restore general CLAUDE.md and settings after Collab" (Dec 10 09:41);
  - `cc60a4b` "Lingering settings.json change" (09:43);
  - `dfb523b` "Restore general CLAUDE.md and settings after Collab; add ticket E v2" (09:54).

**Worktrees.**
- Created by the owner from `ux-overhaul`, first in `.claude/worktrees/` (t1-core, t2-engine, t3-art), then in `~/Personal-Projects/TFI-worktrees/`: `t3b-art`, `t4-panes`, `t5-menus`, `t6-hunt`, `t7-combat`, `t8-integrate`, `t9-game`, `t10-screen`, `t11-mechanics`, `t12-screen`.
- Up to four sessions ran in parallel (T4–T7, Dec 9 morning). The branches were merged into `ux-overhaul` and deleted. `ux/t3b-art` was deleted unmerged.
- The `TFI-worktrees` folder no longer exists.

**Outside `collab-version/`.** T9 (`c998ddf`) changed `tools/route_bot.py` (+7) so the bot sets `FI_UI=plain` for `collab-version` (row 52). `f5fb50d` changed the collab entry in `site/versions.json`. The summary in that entry was written by Claude (chat) and pasted in by the owner. It is kept by the owner's choice instead of the D46 placeholder.

**Session logs.** 23 of 27 were deleted by the owner (Dec 9 10:21–11:07 and Dec 10 09:25–09:26), before this wrap-up. See `docs/evidence/collab/SESSIONS.md`.

**Unlogged redeploy.** Fly (v3) and Netlify were redeployed around Dec 10 02:30, after `635eee3`, with no evidence-log entry (row 126).

## Summary (filled in at wrap-up)

**Time.**
- Owner's estimate: **about 8 hours**.
- Time per session, from the 4 surviving logs: #1 5 min 23 s; #2 40 s (its own records; it also repeats #1's first minutes); #3 4 min 7 s; #4 6 min 9 s. They don't overlap, so the union and the sum are the same: **16 min 19 s**.
- The other 23 sessions' times are not available (logs deleted), so total Claude Code session time can't be computed, either as a union or as a sum.
- Commit span, a fact and not a measure of labor: first T0 commit `8dd7de3` (Dec 8 15:53:11) to `635eee3` (Dec 10 02:29:16) is 34 h 36 min.

**Owner's messages.**
- **42** typed messages to the claude.ai Collab chat (the shared copy; `OWNER_REQUESTS.md`). The share was made before the owner's last two requests in that chat, so those aren't counted.
- **7** typed messages in the surviving Claude Code logs. This count is **partial (4 of 27 logs)**. The two messages that #1 and #2 share are counted once. Pastes are counted, but tool results, hook output, interrupts and automatic messages are not.

**Proposals by source (Changes rows).** 126 rows. Some rows group several answers to one question list (rows 58, 62, 67, 103, 106).

| Proposed by | Rows |
|---|---|
| Owner | 77 |
| Claude (chat) | 45 |
| Claude Code, kept by owner | 3 |
| Claude Code (surviving log only) | 1 |

**Decisions by type.**

| Decision | All | Owner | Claude (chat) | Claude Code, kept by owner | Claude Code |
|---|---|---|---|---|---|
| accept | 110 | 75 | 32 | 3 | 0 |
| reject | 7 | 2 | 4 | 0 | 1 |
| modify | 7 | 0 | 7 | 0 | 0 |
| deferred | 2 | 0 | 2 | 0 | 0 |

Rows 18, 36, 72, 81, 96 and 100 were accepted and later reversed or changed by a new Owner row (56, 61, 79, 84, 108, 110). Under the owner's rules they stay "accept".

**Run-file audit** (`docs/evidence/collab/RUN_ACCESS_AUDIT.md`): In the 4 surviving logs, no Collab session read a run file. One call, at Dec 10 01:40 in session 4, listed the three run folders' `main.py` files as containing the word "flash" (names only) and printed the vA/vB/vC ids, folders and status from `site/versions.json`. 23 of the 27 Collab sessions could not be audited because their logs were deleted, so run-file access in them is unknown.

## Changes after wrap-up

Made after the Collab record was closed (ticket B3-CC-E v2). Not counted in the Summary above or in the site's labor numbers.

| # | Time | Proposed by | Proposal | Owner's decision | Owner's reason | Files changed |
|---|---|---|---|---|---|---|
| A1 | Dec 10 | Owner | In the combat box, keep the top part (names, icons, health bars) at normal spacing when the box is short, and squeeze the buttons together instead (ticket B3-CC-F) | accept | "I'd much rather the buttons be pressed down closer together, and the top part with the icons and health have normal spacing." | `collab-version/ui/combat_view.py`, `collab-version/tests/test_combat_view.py` |
| A2 | Dec 10 | Claude (chat) | Run becomes one row on the smallest boxes, so the top part keeps full spacing there too (ticket B3-CC-F) | accept | not stated | `collab-version/ui/combat_view.py`, `collab-version/tests/test_combat_view.py` |
| A3 | Dec 10 | Owner | Re-center Directed's title screen when the window is resized, e.g. on going full screen (ticket B3-CC-H) | accept | "in directed, the terminal screen for the title isn't centered in fullscreen mdoe, although the split screen is fine." | `collab-version/main.py`, `collab-version/tests/test_title_resize.py` |
| A4 | Dec 16 | Owner | A real light mode for Directed (ticket B4-CC-C) | accept | "I also want directed to have a real light mode, yes." | `collab-version/ui/term.py`, `collab-version/tests/test_light_theme.py` |
| A5 | Dec 16 | Claude (chat) | Swap colors at the output step by matching contrast, instead of choosing new colors for each scene (ticket B4-CC-C) | accept, as part of this ticket | not stated | `collab-version/ui/term.py`, `collab-version/tests/test_light_theme.py` |
