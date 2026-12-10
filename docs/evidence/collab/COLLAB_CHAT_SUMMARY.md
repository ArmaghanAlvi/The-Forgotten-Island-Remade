> Written by Claude (chat) at wrap-up, at the owner's request; a secondary source

# The Forgotten Island: collab version, every change, idea and decision

Covers the whole planning chat, from the first look at the game to deployment.

How the entries are marked:
- **(You)** means you proposed or decided it.
- **(Claude)** means it was my refinement, finding or suggestion.
- **(Claude → You)** means I raised it or offered options, and you made the call.
- **(Claude Code)** means a ticket session chose it and you kept it.
- **(?)** means I'm not sure from the chat history who proposed it, so check it.
- **Final:** is what we decided.
- ~~Struck-through~~ items were reversed or rejected later.

---

## 0. Starting point
- The collab version started from the Repaired (bugfix) `main.py`, with fixes T1–T15 already in.
- Hosting: Netlify serves the version chooser (`index.html`, `app.js`, `versions.json`). Each version runs in an iframe pointing at a ttyd terminal on Fly.io, where `server/launch.py` checks the version's status in `site/versions.json`, sets TERM, hides SyntaxWarnings, sets a 1-hour alarm, then runs the game.
- **(You)** First deliverables: flowcharts of the two good-ending paths, a list of the game's mechanics, and a whiteboard.

## 1. UX overhaul: your original requests and where they ended up
1. **(You) The start screen stays the same.**
   **Final:** the art and layout are kept, with later text edits (see sections 6 and 7):
   - the title is centered
   - THE and FORGOTTEN sit on one line
   - the How to play text is fixed
   - the prompt reads "Manual, or Auto"
2. **(You) Auto mode at about 60–65% of its old speed.**
   - First version: AUTO_SPEED = 0.62.
   - **(You) Final:** waits are based on line length: 0.9 s + 0.045 s per character, max 8 s, keeping any longer authored pause (old delay × 0.62).
3. **(You) No "(ENTER)" on each line in manual mode.**
   **Final:** done. A dim ▸ marks the line that's waiting, and you kept it.
4. ~~**(You) No blank lines between lines in manual mode.**~~
   **(You) Final:** reversed. A full empty line now follows every story line, in both modes; half-height lines aren't possible in a terminal.
5. **(You) Enter can't be pressed during the "..." before "Nothing."**
   **Final:** input is discarded during every set of dots, and the dots run at their original 1 s each.
6. **(You) Split screen:** the story on the left; scene art, menus and fights on the right.
7. **(You) Status is no longer an action.** A permanent status table sits at the bottom right, with an Inventory button that opens a list.
8. **(You) Status changes flash:** green for good changes, red for bad ones.
   **Final:**
   - flashes last 1.2 s (raised from 0.8 s)
   - hunger going down flashes green and going up red (fixed after a bug)
   - sanity going up flashes green and going down red
9. **(You) Static, colored ASCII art of each scene above the status box.**
10. **(You) A mouse-driven menu over the middle ~40% of the right half,** with the art still showing around it and hover highlighting.
11. **(You) Rest:** the right half fades to black, waits, fades back, and shows the result.
12. **(You) Hunting minigame:**
    - a black box with a ground line and `@` on the left
    - the animal's first letter appears on the right
    - a hit turns it red and fades it; a miss makes it blink and vanish
    - the result text shows at the bottom, then the box closes or returns to the menu
13. **(You) Manage resources as a mouse menu, keeping the same messages.**
14. **(You) Combat box:**
    - the options in the bottom half
    - an arena on top: a ground line with `@` and the enemy's letter
    - symbol colors: red flash for damage, blue while blocking, green flash for healing, orange while focused
    - HP bars: green above 20%, red at 20% or below
    - death: the right half fades to black
    - win: a message, then the box fades
15. **(You) Endings hide the right half.**

### My first round of refinements (Claude)
- A custom standard-library renderer instead of curses:
  - full color, mouse hover and dimming for fades
  - sends only the screen cells that changed, to save bandwidth
  - always restores the terminal on exit and on signals
- Refactor the game state first: move the globals into a GameState and replace the recursion with a loop.
- Track a `scene` separately from `setting` (which decides the enemies).
- Keyboard controls everywhere, alongside the mouse.
- Grey out options you can't use, with the reason on hover; hover text replaces the old "help" options.
- Use the same fade for every death.
- Widen the hunting window, because of network lag on the live site.
- A minimum window of 120×34, with a "make the window larger" message below it.
- Combat actually has 5 options, so Run needs a place.
- Combat messages need somewhere to go.
- Selecting text with the mouse needs Shift-drag while mouse mode is on.

### Your answers to my 6 questions
1. **(You) Final:** combat options are a 2×2 grid plus a small Run button, greyed out against the boss.
2. **(You) Final:** the hunting window is 0.25–0.75 s after the letter appears.
3. **(You) Final:** combat messages go to the story side, with floating green "+X" / red "−X" next to the symbol and the HP bar updating.
4. **(You) Final:** every death fades the right half. The hour-24 restart (later midnight) became its own sequence.
5. **(You) Final:** dots and the insanity ending may follow the speed change, and the insanity ending should speed up gradually. It now starts at 3.0 s per line and gets 10% faster each line, down to 0.05 s, over 100 lines.
6. ~~**(You)** The status box goes black during fights and updates afterwards.~~
   **(You) Final:** replaced by a combat stats panel, later split into player and enemy halves.

## 2. Workflow decisions
- **(You)** Claude Code does as much of the work as possible, through tickets, running in parallel where possible, as fast as possible.
- **(You)** Never touch `original-version`, `bugfix-version` or `claude-version`. Hosting and the frontend stay the same for those three. Work happens in `collab-version`.
- **(Claude)** A shared kit:
  - `UI_CONTRACT.md` (module names, function signatures, colors, timings)
  - ticket files
  - rules for Claude Code
  - settings that block edits to `original-version`, `bugfix-version`, `claude-version`, `site/` and `server/`
- **(Claude)** Python 3.12, standard library only; the game folder is read-only when deployed. Run everything locally with `python3.12`, because the local `python3` is 3.14.
- **(Claude → You)** Temporarily allow Claude to commit: CLAUDE.md's "Git: read-only" section was replaced, and the git add/commit/switch/merge blocks were removed for the overhaul. Restored at the end.
- **(Claude)** The Claude Code desktop app ignores `worktree.baseRef`, so the worktrees were created by hand. The app can't open folders inside `.claude/`, so they moved to `~/Personal-Projects/TFI-worktrees/`.
- **(Claude)** Every ticket session first checks its branch and top commit. Every merge is followed by a diff check of the protected folders and `make check-original`.
- **(Claude)** Test in the browser through ttyd, always with full paths (several tests had accidentally run from the repo root).
- **(You)** Fixed the double line breaks in the title's How to play text (ticket T0b).

## 3. Art
- **(You) Final:** the original procedurally drawn art (T3) is kept for all 9 scenes: beach, forest, mysterious forest, tribe camp, village, cave, volcano, unknown beach, ocean.
- ~~**(You)** Generating art from images with glyphcss.~~ **(Claude)** Dropped: there were no suitable images, the minimum size is 95×38, and the glyphcss plugin only draws charts and diagrams.
- ~~**(Claude)** An alternative set (T3b) of bold, simple silhouettes.~~ **(You)** Rejected, and the branch was discarded.
- **(You)** A hospital scene for the Escape ending. **(You) Final:** it's kept in the art file but unused, since endings no longer show art.
- **(You)** The ground line in the hunting and combat boxes is colored by scene:
  - brown: forest, village, tribe camp
  - grey: mysterious forest, cave
  - sand: both beaches
  - dark red: volcano
  - blue `~`: fishing and the ocean
- **(You)** The art-generation script is kept in `collab-version/tools/`.

## 4. First playtest fixes (Step 2)
All seven were your playtest notes **(You)**:
1. Menus flickered see-through between calls. Fixed: the open box stays drawn.
2. Long combat hover text was cut off with "...". It now wraps onto up to 3 lines; smaller text isn't possible in a terminal.
3. The ground line is colored by scene (see section 3).
4. Status flashes last 1.2 s.
5. Dots back to the original speed, still blocking input.
6. The inventory panel says "Esc or Inventory to close".
7. A raw `[3m` showed in "You remember dying". Fixed: the word now shows in italics, and other escape codes are stripped.
- **(Claude)** Integration fixes: the menu stays visible during waits, fades don't break, closing after a hunt fades the right box, a proper resize hook, and arrow-key navigation between buttons.
- **(Claude)** T8 additions: the new UI is the default (`FI_UI=plain` still works, and is used automatically when input is piped), automated tests play the game in a pseudo-terminal, and `FI_TEST_FAST` speeds up tests.

## 5. Decisions on the 22 open questions
I raised all 22 questions; every answer below was your call **(Claude → You)**.
1. Title: change only the "help" line, the "check your status" line and "You are wake up".
2. The heal message shows the HP actually healed.
3. Shell Armor is refused when you have better armor, like weapons.
4. The art script lives in `collab-version/tools/`.
5. The compact `‹ Run ›` button is good.
6. `tools/route_bot.py` sets `FI_UI=plain` for the collab version.
7. Keep the dim ▸, and add a title line saying Enter, Space or a click continues in manual mode.
8. Story choices stay as clickable buttons.
9. The hour-24 restart gets its own cracking sequence (see section 6).
10. A press within 0.25 s of the letter appearing still counts as too early.
11. Win and run-away messages in combat can stay up to 4 s.
12. Keep the 120×34 minimum, and check it on the live site.
13. No hint about Branch 1's hidden ax requirement. Instead, the raft-death memory (see section 6).
14. The Branch 2 forest trap: left for your own changes.
15. Combat quirks: left for your own changes.
16. Insanity having no effect: left for your own changes, later handled by sanity.
17. Fix spelling everywhere, without rewording.
18. Restore the git rules at the end.
19. Keep the overhaul files as long as they don't interfere.
20. Merge into `main` normally.
21. Hunting over the real network: checked after deploy.
22. The `versions.json` entry: done at deploy.

## 6. Step 4 polish
Your first round of 8 changes **(You)**:
1. A full empty line between story lines.
2. Auto timing by line length (see 1.2).
3. One row of the New Beginnings banner art was broken. **(Claude)** The cause was `\\` printing as a single backslash; fixed, and the other banners checked.
4. An 8-line gap between an ending's title art and the text that follows.
5. The title screen and ending screens are centered, with each art block kept aligned.
6. Combat hover text shows your stats, and a combat stats panel replaces the blank status box during fights.
7. ~~Scene art during the Escape ending story (ocean, then hospital).~~ Then ~~art during the Escape and New Beginnings stories~~. **(You) Final:** no ending shows art during its story, and the right half goes away when the ending starts.
8. Fades when switching between the title or ending mode and the split screen. **(Claude)** The title can only fade in, because it's printed before the new screen starts.

**The midnight restart sequence, as it ended up:**
1. **(Claude → You)** The screen cracks across the right half.
2. **(You)** The scene freezes. ~~**(You)** Random colors and characters~~ **(You) Final:** dark grey and black blotches spread, slowly then faster, until the right half is black (3–5 s).
3. **(Claude → You)** A large clock shows 12:00 AM and steps back one hour at a time, slowly then faster, until it reaches 6:00 AM.
4. **(Claude → You)** It fades, then shows 3/14/22 in large letters, except on the first loop of a playthrough.

**Raft-death memory (You):** only after reaching the unfamiliar beach and failing to escape, the next restart plays:
- dots
- "You look out over the ocean." / "You had been close." / "So close." / "If only you could've chopped and bound some logs, built something to float." / "You might have been able to get off this forsaken island."
- **(Claude → You)** "of" corrected to "off".
- dots, then the normal beach sequence

**Title adjustments (You):**
- "…the state of your health." ends one line, followed by an empty line, then "Hover over any option to see what it does."
- The prompt reads "What mode do you want text display to be: Manual, or Auto".
- THE and FORGOTTEN sit side by side. **(Claude)** It falls back to stacked when the window is too narrow.

**Combat wording and colors (You):**
- "Attack - deal damage [A]"
- "Block - block damage [B]"
- "Heal - recover health [C]"
- "Focus - increase damage for one turn [+D]"
- "Run - try to escape the battle"
- No gear names in the hover text.
- The values are colored in both the hover text and the panel: attack red, block blue, heal green, focus orange.

**Attack slide (You):** the attacker's symbol slides quickly across about half the arena and back, for both sides. The hit lands at the far point. A miss shows the slide, then a dim "miss".

## 7. Mechanics findings (before the mechanics wave)
You asked how hunger, time, enemies, rest and insanity worked **(You)**; this is what I reported **(Claude)**.
- Hunger rose +1 per 2-hour time jump, plus 1 on the Branch 2 forest detour. Nothing else raised it.
- Hunger states: Full 0–4, Moderately Hungry 5–9, Hungry 10–14, Starving 15–19, death at 20.
- Time only moved at story jumps (+2 h each, +6 h for the knockout, +1 h for the detour). Actions, fights and resting were free.
- Enemy stats were fixed per type; only which enemy you met and its actions were random.
- Rest gave +10 HP below 11 HP, otherwise healed to full.
- Insanity rose +4 per restart, with levels Sane, Relatively Sane, Unstable, Near-Insane.
- **(Claude) Found:**
  - the hour-24 restart was practically impossible without hunting, because you'd starve first
  - the watch didn't match the 12:00 AM rewind (resolved when the day was made to end at midnight)
  - rest could give 20.5 HP
  - there was no message when hunger rose or when you starved
  - there was no "satisfied" message anywhere

## 8. Mechanics wave (Step 5)
The mechanics wave was your design **(You)** unless marked otherwise.

**Hunger (You)**
- Starts at 12 each day.
- **(Claude → You)** +1 for every 2 game hours from any source, plus 1 for running.
- 5–9 is renamed "Satiated".
- Effects:
  - Hungry: HP cap 17 (85% of 20).
  - Starving: HP cap 14 (70%), −1 attack and −1 heal.
- HP above the cap drops to it, eating raises the cap but doesn't heal, and rest heals up to the cap.
- **(You) HP display:** "HP 17/20 −3 [Hungry]", with the "−3" and the tag in red. In combat the HP bar is always 20 points wide, with the capped part greyed out.
- **(You) Hunting values:** rabbit −2, duck −3, deer −4, boar −5, fish −1 to −3, turtle −3 (plus 2–4 shell shards).

**Time (You)**
- The day runs from 6:00 AM to 12:00 AM (18 hours).
- Each story jump is +1 h. The knockout is +3 h.
- **(Claude → You)** The jump is added once its story text finishes; time is frozen while text is read.
- Starving doubles story jumps and running, but not the knockout or rest.
- The live clock runs at 1 game minute per real second. **(Claude → You)** It runs only while the player is in control (menus, fights, hunting); otherwise runs would hit midnight before the boss.
- Running costs +30 min (60 when Starving) and 1 hunger.
- **(?)** Midnight interrupts anything, including fights, and cracks reality.
- **(?)** The watch shows minutes and ticks live.

**Sanity (You)** (replaces insanity)
- Starts at 20.
- Death or starvation −4; the midnight reset −3; rest +1 (max 20).
- At 0 the Insanity ending plays. **(Claude → You)** After Continue at an ending, sanity goes back to 20, then the restart's cost applies.
- Levels: Sane 16–20, Fraying 11–15, Unstable 6–10, Fractured 1–5.
- **Misses** (your attacks and hunting hits): Fraying 1 in 8, Unstable 1 in 4, Fractured 1 in 2. They show "You...missed?".
- **Glitched story lines** (story lines only):
  - Unstable: 1 in every 20–30 lines, with 30–50% of the letters replaced
  - Fractured: 1 in every 10–20 lines, with 40–70% replaced
- **Blotches:** dark patches out of sync with each other, able to cover anything, including the hunting box.
  - Unstable: 1–3 blotches, ~~every 4 min~~ **(You) about every 75 s**, 4 s each, covering at most 20%.
  - Fractured: 3–5 blotches, ~~every 2 min~~ **(You) about every 40 s**, 7 s each, covering at most 60%.
- **(You)** The death spiral is intentional: good endings should be hard, and a fourth run very hard.

**Rest (You):** heals to your cap, +1 sanity, +1 hour (never doubled).

**Enemies**
- **(You) Temperaments,** 20% chance each:
  - Aggressive: attack 40%, the other three 20% each
  - Defensive: block 40%, others 20%
  - Serene: heal 40%, others 20%
  - Strong Willed: focus 40%, others 20%
  - Erratic: 25% each
- **(Claude → You)** Options an enemy can't use are dropped, and their chance is shared equally among the rest, so the temperament's own action stays the most likely.
- **(You) Streaks:**
  - Aggressive: +50% attack per repeat in a row (×1.5, ×2, ×2.5), then back to normal; no focus stacking.
  - Defensive: the same for block.
  - Serene: the same for heal.
  - Strong Willed: focus stacks without limit; no buffs.
  - Erratic: no buffs; focus stacks.
  - Only the temperament's own action is ever buffed (after you saw a Defensive goblin get other buffs).
- **(?) Stat changes:** cougar heal 1 (it can now heal); wolf attack 2, focus +1.
- **(You)** The enemy half of the combat panel ("mirror panel"): name, temperament, HP, Attack, Armor, Heal, current Focus, Block while active, and ▲ on buffed values.

**Guardian Beast**
- **(You)** It doesn't roll a temperament. Its phase follows its current HP and can move back up when it heals.
  - ~~**(You)** First order: Strong Willed, Defensive, Aggressive, Serene.~~
  - **(You) Final order:** 70–100% Strong Willed (orange), 40–69% Defensive (blue), 20–39% Serene (green), below 20% Aggressive (red).
- ~~No temperament label.~~ **(You) Final:** its HP bar takes the phase color, and the panel shows "Temperament: …".
- ~~**(Claude)** Focus capped at +16.~~ **(You) Final:** capped at 3 stacks (+15).
- **(You)** +1 attack, block or heal for each repeat of that action in a row, resetting when the run breaks.
- **(You) Rule:** a player at full HP, Full or Satiated, Sane, with the best armor and blocking must never die in one hit, keeping at least 3 HP.
- **(Claude) Based on that rule:**
  - the best possible defense is 5 block (with the Shield) + 5 armor
  - the Shield is a rare drop, so the guarantee is based on players without it
  - added a hard cap: no hit stronger than 24 raw, so a blocking, 5-armor player without a Shield always survives on at least 3 HP
- **(Claude)** Simulated win chances with the elder's gear (careful / simple play), after you asked whether it was still beatable:
  - Full or Satiated: 98% / 27%
  - Hungry: 47% / 10%
  - Starving: 4% / 0%
  - Hungry and Fraying: 35% / 4%
  - Hungry and Unstable: 21% / 2%
  - Hungry and Fractured: 2% / 0%

**Choices the sessions made that were kept (Claude Code):**
- The clock is paused at the ending's Quit/Continue choice.
- At its focus cap, the boss stops choosing Focus.
- Glitches keep spaces and italics codes intact.
- `FI_TEST_FAST` returns "missed" in tests where a sanity miss applies.
- The enemy Block streak starts from a base of 2.
- Separate random-number generators for the visual effects.

**Display fixes (You reported, Claude fixed):**
- Hunger and sanity flash directions (see 1.8).
- T12's combat demo now uses the real game rules; its scripted fights had made the stats and buffs look wrong.

## 9. Wrap-up (Step 6)
- **(You)** The collab entry in `site/versions.json` is set to "ready", with a summary and change list (edited by hand).
- **(Claude → You)** `ux-overhaul` was merged into `main` normally: 586 tests pass, the protected folders and server are unchanged, and only `versions.json` changed in `site/`.
- **(Claude → You)** The read-only git rules are restored in CLAUDE.md and settings. **(Claude Code)** The session changed "commit" to "change" in the contract rule, and you kept that.
- **(Claude)** The folder Edit blocks and `worktree.baseRef` stay in the settings.
- **(Claude)** The site showed "collab isn't available yet" because the Fly.io server hadn't been redeployed. Fix: `fly deploy` (the Dockerfile copies the whole repo).
- **(You)** The whiteboard was fully updated to the final rules: flowcharts, time pills, mechanics column, an enemies-and-boss section, and the day timeline with hunger and sanity tables.

## 10. Still open
- **(Claude)** Check hunting over the real network; widen the window if on-time presses count as late.
- **(Claude)** Check the window size on the live site; if needed, lower the game's minimum, not the site's CSS.
- **(You, for later)** The Branch 2 forest trap at Event 5b, the starting-block quirk, and the unused tribesman.
- **(Claude) Balance points:**
  - a Fractured player with a weak weapon against a Serene healer can only escape the fight by running or by midnight
  - resting restores about 4 sanity a day, which softens the death spiral (option: limit it to the first rest each day)
- **(Claude) Housekeeping:**
  - the folder blocks stop Claude from editing `site/` and `server/` until they're removed
  - the full test run takes about 50 seconds
  - the `ux-overhaul` branch was never pushed to GitHub (all its commits are in `main`)
  - `TFI-worktrees` and `TFI-art-tools` can be deleted
