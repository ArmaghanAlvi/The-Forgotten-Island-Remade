# T1: Restructure the game core and add the plain UI

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first.

**Goal:** split `collab-version/main.py` into the `game/` package from the contract. Replace the global variables with a `GameState` and the recursion with a loop, and send every bit of output and input through `GameUI`. Then implement `PlainUI` so the game still plays in an ordinary terminal, with the quick text fixes below. Gameplay rules and story text must stay the same apart from what this ticket lists.

**You own:** `collab-version/main.py`, `collab-version/game/**`, `collab-version/ui/plain.py`, and `collab-version/tests/test_game_*.py`. Don't create `ui/__init__.py`; T2 owns it. If you need it to import, create it empty, and the merge will keep T2's version.

## Requirements

1. **GameState.** A dataclass holding everything that is global today: stats, time, endings, inventory, materials, text mode, plus a new `scene`. Add `snapshot()` exactly as in contract section 4, and `new_day()`, which does what `dayRestart()` resets. The status words (Healthy/Hungry/Sane, ...) come from functions in `state.py`.
2. **Flow loop.** Replace the recursion (`dayRestart` → `startStory` → ending → `dayRestart`, and the module-level `while` loop) with one loop in `game/flow.py`. Keep exactly the current rules for counting deaths, restarts, hunger 20, hour 24, insanity +4 per restart, the 5th restart ending in Insanity, endings counted once, "continue" resetting insanity to 0, and "play again" after all 3 endings. "Play again" now starts from a clean `GameState`, but keeps the endings already unlocked.
3. **All I/O through GameUI.** No `print`, `input`, `time.sleep` or `os.system` anywhere in `game/`. Mapping:
   - `control.storyLine` → `ui.story`
   - the `.` loops → `ui.dots`
   - "Hit enter to continue" → `ui.wait_continue`
   - typed choices → `ui.choose`
   - the action menu and resource menus → `ui.menu`, `ui.notice`, `ui.close_menu`
   - ending art → `ui.banner`
   - `clear` → `ui.clear_story`
4. **Remove "help" options.** Their text becomes hover reasons for disabled options in the `disabled` dicts where that makes sense. The combat help text is kept as a constant `COMBAT_HELP` in `mechanics.py`, which T7 shows as tooltips.
5. **Status is no longer an action.** The action menu is Rest / Hunt / Manage resources. Hunt is disabled with "You need a spear or a bow" when you have neither. Manage resources keeps its 2 sub-actions and all its current messages, using `ui.menu` and `ui.notice` inside the overlay.
6. **Rest** calls `ui.rest(healed)` with the amount healed.
7. **Hunt.** `mechanics` picks the animal and the 1–10 s delay. It calls `ui.hunt(kind, animal, delay, HUNT_WINDOW)` with `HUNT_WINDOW = (0.25, 0.75)`, applies the result, then calls `ui.hunt_result(text)` with the same messages as today. "Hunt" vs "fish" is chosen with `ui.menu`, and options you can't use are disabled with a reason.
8. **Combat.** Rules stay the same, including the bug fixes already in the file. Call `ui.combat_begin`, `ui.combat_choose(can_run)` and `ui.combat_end`. Call `ui.combat_event` at the right moments:
   - damage, with the new HP; "blocked" when a hit is fully blocked
   - heal
   - block_on when someone blocks, block_off when their block expires
   - focus_on, and focus_off when the focus is used up
   
   Send the combat messages to `ui.log`, with the same wording as today. Rename "Gaurdian Beast" to "Guardian Beast" everywhere, keeping the can't-run rule working.
9. **Scenes.** Call `ui.set_scene` whenever the location changes. Use the contract keys: beach, forest, mysterious_forest, tribe_camp (waking up tied to the pole), village, cave, volcano, unknown_beach (Event 6a), ocean (the escape raft). This is separate from `setting`, which still decides which enemies appear.
10. **Deaths.** Call `ui.death()` for every death (combat, story deaths, starvation) and for the hour-24 restart, before the restart text. Call `ui.ending_mode(True)` before any ending's text, and `ui.ending_mode(False)` when the player continues.
11. **Quick fixes:**
    - `AUTO_SPEED = 0.62`, applied by the UI to story delays and dots
    - Insanity ending curve exactly as in contract section 9, using `timed_line`
12. **main.py.** The title screen looks exactly as today: same ASCII art, same text, same typed Auto/Manual choice, same "Hit enter to start the game". After that, pick the UI with `FI_UI` (default `plain`) and run `game.flow.run(ui)`. `FI_SEED` seeds `random`.
13. **PlainUI** (`ui/plain.py`). It's the print/input version of every GameUI method.
    - Manual mode: print the line, wait for Enter, and don't print "(ENTER)" or a blank line. Use `termios`/`tty` when stdin is a TTY so the Enter doesn't echo a newline; otherwise fall back to `input()`.
    - `dots` throws away keys typed while the dots appear (`termios.tcflush` when stdin is a TTY).
    - Menus become numbered text choices.
    - Combat events and animations print short text, or nothing.
    - Add `ScriptedUI(PlainUI)` for tests: it takes a list of answers and returns them in order, never sleeps, and records everything it would print.
14. **Tests** (`tests/test_game_flow.py` and others, using unittest + ScriptedUI + fixed seeds). Each of these must work:
    - reach the Escape ending
    - reach the New Beginnings ending
    - reach the Insanity ending through 5 restarts
    - starvation counts as a death
    - the hour-24 restart increments `restarts`
    - combat sends the expected event sequence for a simple fight
    - Status is gone from the action menu

## Done when

- The tests pass.
- `cd collab-version && FI_UI=plain python3 main.py` plays like before, with the text fixes.
- Commit as `T1: game core refactor + PlainUI`.
