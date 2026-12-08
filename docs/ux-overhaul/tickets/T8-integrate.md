# T8: Integrate, test end to end, polish

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. T1–T7 are merged. For this ticket you may edit any file in `collab-version/` and `docs/ux-overhaul/`.

**Goal:** make the new terminal UI the default and wire every game event to it. Prove it works end to end, and fix whatever doesn't fit together.

## Requirements

1. **Default UI:** `FI_UI` now defaults to `tui`. `FI_UI=plain` still works. The title screen (print-based, unchanged) runs before TerminalUI starts.
2. **Walk the whole game and check each item:**
   - every location sets the right scene
   - every action, menu and story choice uses the overlay
   - Status is gone from the action menu
   - rest, hunt and fish use their views
   - every fight uses the combat view, with the status box blacked out during the fight and flashing afterwards
   - every death and the hour-24 restart fade the right half
   - endings hide the right half and continue/quit/play-again work
   - the insanity ending speeds up smoothly
   - manual mode has no "(ENTER)" and no blank lines
   - auto mode runs at 0.62× the old delays
   - Enter can't skip during the intro's "..." before "Nothing."
   - the inventory button works during story portions
3. **Robustness:**
   - Resizing at any point redraws correctly.
   - A too-small window pauses with the message.
   - Exceptions restore the terminal and print the traceback after restoring.
   - SIGALRM, SIGTERM and SIGHUP exit cleanly.
4. **Smoke tests** (`tests/test_tui_smoke.py`, using the standard-library `pty` module): start `main.py` in a pseudo-terminal sized 160×45 with `FI_SEED` set and `FI_TEST_FAST=1`. `FI_TEST_FAST` is a test-only env var that makes every wait 0. Script keystrokes to:
   - reach the Escape ending
   - reach the New Beginnings ending
   - die once
   
   Each run must exit with code 0, with no "Traceback" in the output, and leave the terminal restored. If the hunt's real-time window makes scripting hard, `FI_TEST_FAST` may also force hunt results.
5. **Performance check:** measure average bytes sent per frame during an idle story screen, a menu hover, and a combat animation. Report the numbers. If any idle screen sends data every frame, fix it so idle screens send nothing.
6. **Write `docs/ux-overhaul/CHANGES.md`:** a short user-facing list of what changed, one line each, for the site's "What changed and why" list.
7. **Run every demo in `tools/`** to make sure nothing broke them.
8. **Check the protected folders:** run `git diff --stat $(git merge-base HEAD main) -- original-version bugfix-version claude-version site server` and confirm it's empty. (Use the repo's real default branch name if it isn't `main`.)

## Done when

- All tests pass, including the smoke tests.
- Commit as `T8: integrate TerminalUI end to end`.
- Report anything you changed in the contract, and anything you think I should look at by hand.
