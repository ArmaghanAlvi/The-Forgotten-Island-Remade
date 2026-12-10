# T12: Mechanics wave, screen side (live clock, status box, enemy panel, misses, blotches)

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. T11 is running at the same time on the game side. Read "Shared with T12" in `docs/ux-overhaul/tickets/T11-mechanics.md`; those interfaces are fixed, and your code must use them.

T11's code isn't in your worktree. Import the new game functions inside the methods that use them, with small fallbacks so your tests and demos run, and write your tests against fakes. After the merge, the real functions are used.

**You own:**
- `collab-version/ui/` (every file except `plain.py`)
- the `tools/demo_*.py` files
- tests for those files, plus new tests named `test_t12_*.py`
- in `UI_CONTRACT.md`: sections 5–7
- in `docs/ux-overhaul/CHANGES.md`: a new section "Step 5: screen"

## Requirements

1. **Live clock** (Shared 4 and 5):
   - While an overlay view is running, call `state.advance_minutes(1)` once per real second elapsed. Count whole seconds and carry the remainder.
   - Never advance it during story lines, dots, wait_continue, fades, rest, death, day_reset or the too-small pause.
   - When it returns a reason, end the current view cleanly (no leftover dims or overlays) and raise `TimeUp(reason)` out of the UI call.
   - With `FI_TEST_FAST=1` the clock never runs.
2. **Status box:**
   - **Watch:** shows minutes and updates live as the clock runs.
   - **Hunger:** shows the new words.
   - **HP:** shows `HP 15/17`, with the cap. When `cap_reason` is set, a red `[Hungry]` or `[Starving]` tag follows it.
   - **Sanity:** replaces Insanity, showing the word and the number.
   - **Flashes** follow the updated contract section 4.
3. **Combat panel split in two:**
   - **Left half:** the player panel exactly as now. Starving penalties show in the numbers, with a small red `[Starving]` tag.
   - **Right half:** the enemy's name and temperament, then HP, Attack, Armor, Heal, current Focus (its stacked total), and Block only while active.
   - Use the same value colors: Attack red, Block blue, Heal green, Focus orange.
   - The enemy side updates live from combat events, including temperament changes during the boss fight.
   - It has to fit at 120×34; abbreviate the labels if needed.
4. **Combat miss** (event `"miss"`, where `who` is the target): the attacker still slides across, then a dim `miss` appears by the target instead of a damage number. No flash and no HP change.
5. **Hunting miss** (`sanity_miss=True` and the player's timing is a hit):
   - The letter blinks and vanishes, like a late shot.
   - Show "You...missed?" in the box and return `"missed"`.
6. **Sanity blotches.** These are ambient: they run whenever the right half is showing, in real time, and read `state.sanity_level()` every frame.
   - **Unstable:**
     - about once every 4 minutes (randomize ±30 s), 1–3 blotches appear
     - each grows and shrinks within a 4-second window
     - together they never cover more than **20%** of the right half
   - **Fractured:**
     - about once every 2 minutes (randomize ±20 s), 3–5 blotches
     - a 7-second window
     - never more than **60%** coverage
   - **Look:** dark grey and black clusters in the same style as the day-reset blotches. They're drawn over everything in the right half: art, status box, menus, the combat box and the hunting box.
   - **Timing within a burst:** the blotches are slightly out of sync. Some start a little later in the window, and some vanish before it ends.
   - **Never:** blotches during fades, death or day_reset. Not when Sane or Fraying.
   - Keep each frame under about 15 KB.
   - Add a demo mode, `tools/demo_panes.py --blotches`, that shows both levels on a shortened timer.
7. **Glitch lines** arrive already corrupted from the game. Make sure the story pane draws them safely: no wrapping glitches and no escape-code leaks.
8. **Contract:** update sections 5–7.
9. **Tests:**
   - the clock advances only inside overlay views, and the remainder carries over
   - `TimeUp` raised from inside a menu, the hunt and combat leaves no dims and no open box
   - the HP cap tag and the sanity row render
   - enemy panel content and live updates, including a temperament change
   - miss rendering in combat and hunting
   - blotch scheduling per level, the coverage caps, staggered timing, and no blotches during fades or when Sane
   - frame size during a blotch burst
   
   All demos still run.

## Done when

- All tests pass and every demo runs.
- Commit as `T12: mechanics wave screen side`.
- Report anything T11 or the merge needs to know.
