# T6: Hunting and fishing minigame view

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. T1, T2 and T3 are already merged. T4 is being written at the same time: write against the ui object described in T4's requirement 6.

**Goal:** an animated hunting/fishing minigame inside the overlay box.

**You own:** `collab-version/ui/hunt_view.py`, `collab-version/tools/demo_hunt.py`, and `collab-version/tests/test_hunt.py`.

## Requirements

1. **Functions:**
   - `hunt(ui, kind, animal, delay, window) -> "hit" | "early" | "late"`
   - `hunt_result(ui, text)`
2. **Look:** a BLACK box in `layout.overlay`.
   - Top half: a ground line across the box, with `@` near the left end standing on it.
   - Bottom half: instructions. For kind "hunt": "You slowly draw back your bow. Press Enter, Space or click when it appears." For "fish", use "spear" and "throw" instead.
3. **Timing:**
   - After `delay` seconds, the animal's first letter (uppercase) appears on the ground near the right end.
   - Measure reaction time from the moment the frame containing the letter is flushed.
   - A press inside `window` (0.25–0.75 s) is a hit.
   - A press before the letter appears is "early" straight away: show "Too early!" and the letter never appears.
   - No press by the end of the window is "late".
   - Enter, Space and a mouse click inside the box all count. Input buffered before the box opened is discarded.
4. **Animations:**
   - Hit: the letter turns BAD red, then fades out (~0.6 s).
   - Late: the letter blinks 3 times, then vanishes.
   - Early: a small text flash, no letter.
5. **hunt_result:** writes the result text (passed in by the game) into the bottom half, with a Continue button and Enter. After that, the game calls `close_menu` or opens another menu.
6. **Demo:** `tools/demo_hunt.py` runs several rounds (hunt and fish, different animals) against a minimal stand-in ui built from T2's engine, and prints each result and reaction time when it exits.
7. **Tests:** the timing classification, using an injectable clock (early / hit at window edges / late), and that pre-buffered input is discarded.

## Done when

- The tests pass and the demo runs cleanly.
- Commit as `T6: hunt/fish minigame view`.
