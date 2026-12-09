# T9: Game side of the Step 4 polish (text, story flow, title, plain UI, art)

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. T10 is running at the same time on the screen side (TerminalUI and views). The interfaces between you are fixed in the "Shared with T10" section; build exactly to them.

**You own:**
- `collab-version/main.py`
- `collab-version/game/**`
- `collab-version/ui/plain.py`
- `collab-version/art/**`
- `collab-version/tools/preview_art.py`
- `collab-version/tools/compose_art.py` and `collab-version/tools/art_html.py`, which I've copied into `tools/`
- tests: `test_game_*.py`, `test_art*.py`, and new tests named `test_t9_*.py`
- in `UI_CONTRACT.md`: sections 3 and 9
- in `docs/ux-overhaul/CHANGES.md`: a new section "Step 4: game and text"

Exception to the CLAUDE.md folder rule: you may edit the repo-root `tools/route_bot.py`, for requirement 5 only.

## Shared with T10 (fixed interfaces)

1. **Auto-mode timing:** `game.state.auto_wait(text: str, delay: float) -> float` returns how long auto mode waits after a story line. Use exactly:
   `min(8.0, max(0.9 + 0.045 * len(visible_text), delay * AUTO_SPEED))`
   - `visible_text` is `text` with escape codes removed.
   - The second term keeps the authored dramatic pauses.
   - Manual mode doesn't use it.
2. **New GameUI method:** `day_reset(self, end_time: str, start_time: str, date_text: str | None) -> None`, used only for the hour-24 restart. Deaths still use `death()`.
   - The game always calls it as `day_reset("12:00 AM", "6:00 AM", date)`, where `date` is `"3/14/22"` or `None` (see requirement 8).
   - The `GameUI` base class gets a default implementation that calls `self.death()`.
   - PlainUI prints one short line, for example `*the world cracks*`, then `12:00 AM ... 6:00 AM`, then the date when it isn't `None`.
   - T10 implements the real animation in TerminalUI: the clock counts back hour by hour from `end_time` to `start_time`, then the date appears if one is given.
3. **Combat stats:** `game.mechanics.combat_stats(state) -> dict`:
   ```python
   {"attack": float, "block": float, "heal": float, "focus": float, "armor": float,
    "gear": [{"slot": "Weapon", "name": "Magic Spear", "effect": "8 attack, +5 focus"},
             {"slot": "Armor",  "name": "Magic Tunic", "effect": "5 armor, heal 5"},
             {"slot": "Shield", "name": "Shield",      "effect": "+3 block"}]}
   ```
   - Use exactly the rules `fight()` uses. Change `fight()` to read its numbers from `combat_stats`, so the two can never disagree.
   - With no weapon, the Weapon entry is `{"slot": "Weapon", "name": "None", "effect": "0.5 attack"}`.
   - Leave out a slot with nothing in it, except Weapon.
4. **`COMBAT_HELP`** becomes format templates, used with `str.format(**stats)`:
   ```python
   COMBAT_HELP = {
     "attack": "Attack - damage the enemy [{attack}]",
     "block":  "Block - block damage [{block}]",
     "heal":   "Heal - recover health [{heal}]",
     "focus":  "Focus - increase damage for one turn [+{focus}]",
     "run":    "Run - escape the battle; doesn't always work",
   }
   ```
   - Numbers display without a trailing ".0".
   - Add a helper `format_combat_help(stats) -> dict[str, str]` that applies that formatting.
5. **Ending gap:** after an ending's ASCII banner, call `ui.banner("\n" * 8)` before the next text. Banners are drawn exactly as written.
6. **New scene key `hospital`** in `art.scenes.SCENES`.

## Requirements

1. **Title screen** (`main.py`):
   - Keep the art and layout. Change only these phrases:
     - "You are wake up" → "You wake up"
     - "Make sure to check your status to check the state of your health." → "Keep an eye on the status box to see the state of your health."
     - 'If you are ever confused about choices that you are given, type "help".' → "Hover over any option to see what it does."
   - Add one line in the How to play block, before "Good Luck!": "In Manual mode, press Enter, Space or click to continue."
   - **Center everything** horizontally using `shutil.get_terminal_size()` (fall back to 80 columns): the art, the text and separator lines, and the prompts.
   - Center each ASCII-art block as a whole, with one left offset for all its lines, so the letters don't skew. Center plain text lines one by one.
   - The typed Auto/Manual prompt keeps working.
2. **Heal message:** combat messages show the HP actually healed, not the overflow.
3. **Shell Armor:** refuse crafting it when your current armor is better, with "You already have better armor". Use the same comparison rule the weapons use.
4. **Art:**
   - Make `tools/compose_art.py` and `tools/art_html.py` run from inside `collab-version/` (fix paths and imports; they must never be imported by the game). Add a short comment at the top of each explaining how to use them.
   - Check that re-running `compose_art.py` reproduces the current 9 scenes exactly. If it doesn't, document that in the file and don't change the existing scenes.
   - Add a **`hospital`** scene in the same style, at most 72×22: a hospital bed with blankets, a window, an IV stand, a heart monitor and a door. No people, even in the bed.
   - Update `test_art.py` for 10 keys. Make sure `preview_art.py` shows the new scene.
5. **`tools/route_bot.py`** (repo root): when it runs the collab version, set `FI_UI=plain` in that game's environment. Behavior for every other version must stay the same.
6. **Spelling:** fix spelling mistakes in all game text: story, endings, mechanics messages and the title text.
   - Don't reword anything, and don't touch the ASCII-art banners.
   - Examples: recongnising, remmeber, definately, enterance, immidiately, momement, "hald a minute", tradititons, granchildren, aggresively, preperations, straght, unfamilar, langauge, ocassionally.
   - List every change in your report.
7. **Auto timing:** add `auto_wait` (Shared item 1) and use it in PlainUI auto mode. Update contract section 9.
8. **Hour-24 restart:** `flow` calls `ui.day_reset("12:00 AM", "6:00 AM", date)` for the hour-24 restart, instead of `death()`, then continues as before.
   - `date` is `None` when this is the first time the day loops in this playthrough, meaning no earlier death or restart. The restart passage that follows reveals the date on the watch, and the screen mustn't spoil it.
   - Otherwise `date` is `"3/14/22"`.
9. **Raft death memory.** This plays only when the player reaches the unfamiliar beach (Event 6a) and fails the escape there, because of a missing Stone Ax or too few vines. No other death triggers it. When that death happens, record it on the state. On the next restart, right after the usual restart passage, play:
   - `ui.dots()`
   - then these lines with `ui.story` (delay 3 each):
     - "You look out over the ocean."
     - "You had been close."
     - "So close."
     - "If only you could've chopped and bound some logs, built something to float."
     - "You might have been able to get off this forsaken island."
   - then `ui.dots()` again, then the normal Event 1 beach sequence.
   
   Clear the flag afterwards. It plays once per such death, every time that death happens.
10. **Ending scenes:**
    - **Escape:** the story part keeps the right half with art. Call `ui.set_scene("ocean")` for the drifting and ship part and `ui.set_scene("hospital")` when you wake in the hospital. Call `ui.ending_mode(True)` right before the ending's ASCII banner.
    - **New Beginnings:** the story part ("You live the rest of your life on the island…") keeps the right half with `ui.set_scene("village")`. Call `ui.ending_mode(True)` right before the ending's ASCII banner.
    - **Insanity:** no art at all. Call `ui.ending_mode(True)` at the start of the ending, as now.
11. **Ending gap:** add Shared item 5 to all three endings.
12. **New Beginnings banner.** One row of the "BEGINNINGS" art displays wrong. The original printed it from a normal string, so `\\` turned into a single backslash; check the copy too.
    - Compare every row with the letter shapes in the rows around it. Each letter's columns must line up from the top row to the bottom row; the likely spot is where the G meets the I in the first row of "BEGINNINGS".
    - Fix the banner source so it displays as the font intends, and check the other two ending banners and the title the same way.
    - Add a test that the banner rows have consistent widths where they should.
13. **PlainUI spacing:** print one empty line after each story line. This gap is intentional now, matching T10's story pane.
14. **Contract:** update sections 3 (`day_reset`) and 9 (`auto_wait`, the ending gap, the hospital scene).
15. **Tests:**
    - the title phrases and centering at 80 and 160 columns
    - the heal message
    - the Shell Armor refusal
    - `combat_stats` for no gear, Magic Spear, Magic Tunic and Shield, and that it matches `fight()`'s numbers
    - `format_combat_help` output
    - `auto_wait` for short and long lines, including the cap
    - hour-24 calls `day_reset("12:00 AM", "6:00 AM", …)` and deaths call `death()`
    - `date` is `None` on the first loop of a playthrough and `"3/14/22"` afterwards
    - the raft-death lines appear exactly once after a failed escape at Event 6a, and never after other deaths
    - scene calls and `ending_mode` placement for all three endings
    - the banner check
    - spelling: each listed misspelling is gone from `game/`

## Done when

- All tests pass.
- `FI_UI=plain python3.12 main.py` shows the centered, updated title.
- `python3.12 tools/preview_art.py hospital` shows the new scene.
- Commit as `T9: Step 4 game, text and art`.
- In your report, list every spelling change and anything T10 needs to know.
