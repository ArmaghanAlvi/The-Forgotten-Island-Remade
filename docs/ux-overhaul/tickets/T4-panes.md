# T4: TerminalUI, story pane, scene pane and status box

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. T1, T2 and T3 are already merged, so use their code.

**Goal:** build `TerminalUI(GameUI)` with the split screen. The story is on the left; the art and a permanent status box are on the right. The status box has an Inventory button and green/red flashes. Overlay screens are delegated to `ui/menus.py`, `ui/hunt_view.py` and `ui/combat_view.py`, which T5, T6 and T7 are writing at the same time.

**You own:** `collab-version/ui/tui.py`, `ui/story_pane.py`, `ui/scene_pane.py`, `collab-version/tools/demo_panes.py`, and `collab-version/tests/test_panes.py`, `test_tui.py`.

## Requirements

1. **TerminalUI lifecycle.** `start` opens `Terminal` and builds the panes; `stop` restores the terminal. It keeps a reference to `state`. Provide `self.run(view)`, which calls `run_view` with the story pane and scene pane as background layers and `layout.overlay` as the rect. The other UI modules use it.
2. **Story pane:**
   - Word-wrapped, scrolling, keeps its history. The mouse wheel scrolls back, and new text scrolls to the bottom.
   - `story`: auto mode waits `delay * AUTO_SPEED`; manual mode waits for Enter, Space or a click on the story pane. No "(ENTER)" text and no blank line.
   - `timed_line`, `log`, `banner` and `clear_story` as in the contract.
   - `dots` discards input while the dots appear.
   - `wait_continue` shows a small Continue button under the last line.
3. **Scene pane:**
   - `set_scene` draws the scene centered and cropped in `layout.art`.
   - The status box in `layout.status` shows Health (word + HP x/20), Hunger (word + number), Insanity (word + number), Attack, Armor, Watch and Day, plus an `[ Inventory ]` button.
   - Clicking Inventory (or pressing "i") opens a panel over the art listing weapon, armor, items and materials. Clicking again, or Esc, closes it. It works whenever the game is waiting for input in a story portion.
4. **Flashes:** each frame, compare `state.snapshot()` with the last one and flash the changed cells for 0.8 s using the colors in contract section 4.
5. **Freeze:** `freeze()` / `unfreeze()` on the scene pane. While frozen, the status box is drawn as an empty black box. Unfreezing diffs against the snapshot from before freezing, so the changes flash.
6. **Delegation.** Implement these TerminalUI methods by calling the functions below, written against these exact names. Don't put stubs in those files; T5–T7 own them.
   - `choose`, `menu`, `notice`, `close_menu`, `rest` → `menus.choose(ui, ...)`, `menus.menu(ui, ...)`, `menus.notice(ui, ...)`, `menus.close_menu(ui, fade)`, `menus.rest(ui, healed)`
   - `hunt`, `hunt_result` → `hunt_view.hunt(ui, kind, animal, delay, window)`, `hunt_view.hunt_result(ui, text)`
   - `combat_begin` → freeze the status box, then `combat_view.begin(ui, ...)`. `combat_choose` → `combat_view.choose(ui, can_run)`. `combat_event` → `combat_view.event(ui, who, kind, amount, hp)`. `combat_end` → `combat_view.end(ui, result, message)`, then unfreeze.
   
   The ui object passed in exposes `ui.term`, `ui.layout`, `ui.run(view)`, `ui.wait(seconds)`, `ui.story_pane`, `ui.scene_pane` and `ui.state`.

   Import `menus`, `hunt_view` and `combat_view` inside the methods that use them, not at the top of `tui.py`. They won't exist in your worktree, and lazy imports let your tests and demo run without them.
7. **death():** the whole right half fades to black over about 0.8 s, holds 0.6 s, then fades back in on whatever scene the game sets next. The story pane stays visible.
8. **ending_mode(on):** on removes the right half and makes the story pane full width; off restores it.
9. **Too small and resize:** when `layout.too_small`, show only the centered message and pause the game until the window is big enough. Rebuild the layout on every Resize event.
10. **Demo:** `tools/demo_panes.py` runs a fake 60-second sequence using your parts only:
    - story lines in auto, then manual mode
    - scene switches through all 9 scenes
    - stat changes that cause green and red flashes
    - opening the inventory
    - a freeze/unfreeze
    - a death fade
    - ending mode on and off
11. **Tests:** status-direction logic (which change is green or red), snapshot diffing, freeze/unfreeze diff, wrapping, and layout use. No TTY needed.

## Done when

- The tests pass and the demo runs cleanly.
- Commit as `T4: TerminalUI panes + status box`.
