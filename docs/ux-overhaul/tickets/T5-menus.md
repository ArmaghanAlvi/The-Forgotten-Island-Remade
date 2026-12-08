# T5: Overlay menus, story choices, notices and the rest sequence

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. T1, T2 and T3 are already merged. T4 (TerminalUI) is being written at the same time: write against the ui object it passes, as described in T4's requirement 6 (`ui.term`, `ui.layout`, `ui.run(view)`, `ui.wait(seconds)`, `ui.story_pane`, `ui.scene_pane`, `ui.state`).

**Goal:** mouse-driven menus that appear as a box over the middle of the art (`layout.overlay`), with hover highlighting and keyboard support. Also the rest sequence: fade to black, wait, fade back, message.

**You own:** `collab-version/ui/menus.py`, `collab-version/tools/demo_menus.py`, and `collab-version/tests/test_menus.py`.

## Requirements

1. **Functions,** all taking the ui object first:
   - `choose(ui, prompt, options, disabled)`: logs the prompt to the story pane, shows the options as buttons in the overlay, closes the overlay after a pick, returns the label
   - `menu(ui, title, options, disabled, message)`: box with a title, an optional message above the buttons, and buttons; stays open; returns the label
   - `notice(ui, text, button)`
   - `close_menu(ui, fade)`
   - `rest(ui, healed)`
2. **Look:** follow contract section 7. The box is `layout.overlay`, BLACK with a border, and the art stays visible around it. Lay buttons out vertically when there are up to 4; use 2 columns when there are more. Hovering a disabled option shows its reason in the bottom line of the box. Long messages (the resource-gathering text) wrap inside the box.
3. **Input:** use T2's `ButtonGroup`, so mouse hover/click and keyboard (arrows, digits, Enter) both work.
4. **Transitions:**
   - Opening a menu when none is open: the box appears at once (a short fade-in is fine).
   - Changing menus while the box is open: the contents swap in place.
   - `close_menu(fade=True)`: the box fades out over about 0.4 s so only the art remains.
5. **rest(ui, healed):** the right half fades to black (~0.7 s), stays black ~2 s, fades back (~0.7 s) with the box showing "You rested and gained X hp!" (use the game's wording if you can see it in T1's code) and an OK button.
6. **Demo:** `tools/demo_menus.py` runs these against a minimal stand-in ui object built from T2's engine, with a colored pattern as the background art:
   - an action menu with Hunt disabled
   - the Manage resources flow (collect → pick 2 materials → notice; craft list with unaffordable options disabled)
   - a story choice
   - rest
   - close with fade
   
   Use the real T4 ui object if it's available when you run it; don't depend on it.
7. **Tests:** button layout math, disabled options not selectable by mouse or keyboard, and wrapping of messages.

## Done when

- The tests pass and the demo runs cleanly.
- Commit as `T5: overlay menus + rest sequence`.
