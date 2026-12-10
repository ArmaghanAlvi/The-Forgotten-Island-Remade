# T10: Screen side of the Step 4 polish (spacing, centering, fades, day reset, combat stats)

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. T9 is running at the same time on the game side. Read the "Shared with T10" section in `docs/ux-overhaul/tickets/T9-game-text.md`. Those interfaces are fixed, and your code must use them.

T9's code isn't in your worktree. So import `game.state.auto_wait`, `game.mechanics.combat_stats`, `COMBAT_HELP` and `format_combat_help` inside the methods that use them, with a small fallback if they're missing:
- `delay * AUTO_SPEED` instead of `auto_wait`
- a simple stats dict built from `state.snapshot()` instead of `combat_stats`

Write your tests against fakes. After the merge, the real functions are used.

**You own:**
- `collab-version/ui/tui.py`, `ui/story_pane.py`, `ui/scene_pane.py`, `ui/combat_view.py`, `ui/menus.py`, `ui/hunt_view.py`, `ui/widgets.py`, `ui/term.py`, `ui/loop.py`, `ui/layout.py`
- the `tools/demo_*.py` files
- the tests for those files, plus new tests named `test_t10_*.py`
- in `UI_CONTRACT.md`: sections 4–7
- in `docs/ux-overhaul/CHANGES.md`: a new section "Step 4: screen"

## Requirements

1. **Gap between story lines.** Put one empty line after every story line: `story`, `timed_line` and `log`.
   - No gap inside `dots` (the "." lines stay together) and none after banners, which are drawn exactly as written.
   - A terminal can't show a half-height line, so this is a full empty line.
   - Scrolling and history must handle the gaps.
2. **Auto timing:** `TerminalUI.story` waits `auto_wait(text, delay)` in auto mode (with the fallback described above). Manual mode is unchanged.
3. **Centered endings.** In ending mode, center everything in the story pane horizontally.
   - Each banner is centered as a block: one left offset for the whole banner, keeping its internal alignment.
   - Text lines wrap at `min(100, width - 4)` and are centered line by line.
   - Dots are centered.
   - The manual-mode `▸` stays right after its line.
   - Banners must never be wrapped or altered: no stripping of backslashes and no trimming of spaces.
4. **Fades between modes:**
   - `ending_mode(on/off)`: fade the whole screen to black (about 0.4 s), switch the layout, then fade in (about 0.4 s).
   - `TerminalUI.start()`: begin black and fade in, so going from the title into the game is a fade, not a snap. The title is printed before TerminalUI starts, so it can't fade out; a fade-in is the part that can be done.
5. **`day_reset(end_time, start_time, date_text)`.** This is the hour-24 restart. The game calls it as `day_reset("12:00 AM", "6:00 AM", "3/14/22")`, or with `None` as the date on the first loop of a playthrough.
   - **Cracking:** an animated crack spreads across the entire right half, drawn on top of everything there (art, status box and any open box). Use `/ \ | _ -` and similar characters, starting from one point, branching outward, and growing over about 1.5 s. Hold for 0.5 s.
   - **Clock running back:**
     - Fade the right half to black, then show `end_time` in large letters centered in the right half. Use an original block font about 5 rows tall (digits, colon, slash, space, A, M, P only). Hold for about 1 s.
     - Then step the time back one hour at a time: 11:00 PM, 10:00 PM, … down to `start_time`. Start slowly and speed up: the first step takes about 0.7 s, each next step is 0.8 times as long, with a floor of 0.08 s.
     - Hold on `start_time` for about 1 s.
   - **Date:** if `date_text` isn't `None`, fade to black, then show `date_text` in the same large font, centered, and hold for about 1.5 s. If it is `None`, skip this phase.
   - **End:** fade to black, then return. The game sets the beach scene next, which fades in as it does after `death()`.
   - Input is discarded throughout, and the story pane stays visible the whole time.
   - Put the hour-stepping in a small function that can be tested on its own: given the two times, it returns the list of times shown and each step's duration.
   - Add both versions to `tools/demo_panes.py`: with a date and without.
6. **Combat descriptions:** the hover text for each combat button comes from `format_combat_help(combat_stats(state))`.
   - Example: `Attack - damage the enemy [8]`, `Focus - increase damage for one turn [+5]`.
   - While the player is focused (between focus_on and focus_off), show Attack including the pending focus.
   - Keep T8's wrapping to up to 3 lines.
7. **Combat stats panel.** During a fight, the status box shows a "Combat stats" panel instead of an empty black box:
   - one line per gear entry: `Weapon: Magic Spear - 8 attack, +5 focus`
   - a stats row: `Attack 8  Block 2  Heal 5  Focus +5  Armor 5`, with the same numbers as the hover text, updated live when focus changes
   
   When the fight ends, the normal status comes back and flashes the changes since before the fight, as now. Update `tools/demo_combat.py` to show the panel.
8. **Spelling:** fix spelling in any player-facing strings in your files, without rewording.
9. **Contract:** update sections 4–7 for the line gap, centering, mode fades, `day_reset` visuals, the combat stats panel and the hover text format.
10. **Tests:**
    - gap placement (story, log, dots, banners)
    - `auto_wait` being used, with the fallback
    - centering of banners as blocks and of text lines, at two widths
    - mode-switch fades run and restore the dims
    - `day_reset` runs its phases (with and without a date), discards input and leaves no dim behind
    - the hour sequence from 12:00 AM to 6:00 AM has 19 entries, and its step durations shrink and stop at the floor
    - combat hover text and panel numbers from a fake stats function, including during focus
    - the panel switching back to status, with flashes, at combat end
    
    All demos still run.

## Done when

- All tests pass and every demo runs.
- Commit as `T10: Step 4 screen polish`.
- In your report, list anything T9 or the merge needs to know.
