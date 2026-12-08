# T7: Combat view

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. T1, T2 and T3 are already merged; read T1's combat code in `game/mechanics.py` to see how events are sent. T4 is being written at the same time: write against the ui object described in T4's requirement 6.

**Goal:** an animated combat box in the overlay: an arena on top, mouse-driven option buttons below.

**You own:** `collab-version/ui/combat_view.py`, `collab-version/tools/demo_combat.py`, and `collab-version/tests/test_combat_view.py`.

## Requirements

1. **Functions:**
   - `begin(ui, enemy, enemy_hp, enemy_max, player_hp, player_max)`
   - `choose(ui, can_run) -> str`
   - `event(ui, who, kind, amount, hp)`
   - `end(ui, result, message)`
   
   Keep the combat state in a module-level object, reset by `begin`.
2. **Arena (top half of `layout.overlay`):**
   - A ground line, with `@` near the left and the enemy's first letter (uppercase) near the right, both standing on it.
   - Above each symbol, an HP bar with "current/max" numbers. GOOD green when HP > 20% of max, BAD red at 20% or less. It animates to the new value.
3. **Buttons (bottom half):**
   - Attack, Block, Heal and Focus as a 2×2 grid, with a smaller Run button centered below them.
   - When `can_run` is False, Run is disabled with "You can't run from this fight".
   - Hovering a button shows its description in the box's bottom line, taken from `COMBAT_HELP` in `game/mechanics.py`.
   - Mouse and keyboard both work (arrows, digits 1–5, Enter).
4. **Event animations:** follow contract section 7.
   - damage: symbol flashes red for 0.4 s; floating red "-X" next to it fades in and out; bar animates.
   - heal: green flash; "+X".
   - blocked: a small blue "0" or "blocked".
   - block_on / block_off: symbol turns BLOCK blue and stays blue until block_off.
   - focus_on / focus_off: symbol turns FOCUS orange and stays orange until focus_off.
   
   A flash ends back on the symbol's current state color (blue or orange if still blocking or focused). `event` returns only after its animation (~0.5 s), so the pacing reads well.
5. **end:**
   - win or fled: clear the box, show the message centered, wait ~1.2 s or for a click/Enter, then fade the box out so only the art remains.
   - lose: return straight away; TerminalUI then calls `death()`.
6. **Numbers:** no trailing ".0".
7. **Demo:** `tools/demo_combat.py` simulates a full fight against a minimal stand-in ui built from T2's engine, using scripted rules so you see every event type. Then it runs a boss fight with Run disabled.
8. **Tests:** bar color threshold (exactly 20% is red), number formatting, state-color return after a flash, and button layout math.

## Done when

- The tests pass and the demo runs cleanly.
- Commit as `T7: combat view`.
