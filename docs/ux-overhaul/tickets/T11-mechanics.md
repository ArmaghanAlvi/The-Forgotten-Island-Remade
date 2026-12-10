# T11: Mechanics wave, game side (hunger, time, sanity, rest, combat AI)

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. T12 is running at the same time on the screen side. The interfaces between you are fixed in "Shared with T12" below; build exactly to them.

**You own:**
- `collab-version/main.py`, `collab-version/game/**`, `collab-version/ui/plain.py`
- tests: `test_game_*.py`, `test_t9_*.py`, `test_tui_smoke.py`, and new tests named `test_t11_*.py`
- in `UI_CONTRACT.md`: sections 3, 4 and 9
- in `docs/ux-overhaul/CHANGES.md`: a new section "Step 5: mechanics"

## Shared with T12 (fixed interfaces)

1. **`GameState.snapshot()`.**
   - Remove `insanity` and `insanity_word`.
   - Add:
     - `sanity: int`, `sanity_word: str`
     - `hp_cap: int`, the current HP maximum
     - `cap_reason: str | None`: `"Hungry"`, `"Starving"` or `None`
     - `minutes: int`, game minutes since 6:00 AM
   - `watch` now shows minutes, e.g. `"7:23 AM"`.
   - `hunger_word` uses the new names (requirement 1).
   - Flash directions: sanity up is GOOD and down is BAD; `hp_cap` up is GOOD and down is BAD; `cap_reason` and `minutes` never flash.
2. **`GameState.sanity_level() -> str`** returns `"Sane"`, `"Fraying"`, `"Unstable"`, `"Fractured"` or `"Gone"` (at 0). T12 uses it for the blotches.
3. **The live clock: `GameState.advance_minutes(n: int) -> str | None`.**
   - It adds game minutes and the hunger that comes with them (requirement 2).
   - It returns `"midnight"` when the clock reaches 12:00 AM (minute 1080), `"starved"` when hunger reaches 20, otherwise `None`.
   - Every source of time uses it: story time, running, rest, and the live clock.
4. **`game.state.TimeUp(Exception)`** with a `.reason` attribute (`"midnight"` or `"starved"`).
   - When `advance_minutes` returns a reason during a UI call, TerminalUI raises `TimeUp(reason)` out of that call.
   - `game/flow.py` catches `TimeUp` anywhere in a day:
     - `"midnight"` → `ui.day_reset(…)`, then the restart
     - `"starved"` → `ui.death()`, then the restart
   
   It interrupts whatever is happening, including fights and menus.
5. **When the live clock runs.** It runs only while the player is in control: menus, story choices, notices, the hunting minigame and combat. TerminalUI calls `state.advance_minutes(1)` once per real second elapsed while an overlay view is running.
   - Never during story lines, dots, wait_continue, fades, rest, death, day_reset, or the too-small pause.
   - With `FI_TEST_FAST=1` the live clock never runs, so the smoke tests stay deterministic.
6. **Hunting:** the signature becomes `ui.hunt(kind, animal, delay, window, sanity_miss: bool = False) -> "hit" | "early" | "late" | "missed"`.
   - The game rolls the sanity miss before calling.
   - If the player's timing would be a hit but `sanity_miss` is True, the UI plays the miss animation and returns `"missed"`.
7. **Combat:** `combat_begin(enemy, enemy_hp, enemy_max, player_hp, player_max, enemy_info: dict | None = None)`.
   - `enemy_info = {"temperament": str, "attack": float, "armor": float, "heal": float}`.
   - `combat_event` gains a last optional parameter `info: str | None = None`.
   - New event kinds:
     - `"miss"`, where `who` is the target of the missed attack
     - `"temperament"`, with `who="enemy"` and `info=` the new temperament, used when the boss changes phase
   - For `who="enemy"`, `focus_on` events carry `amount=` the enemy's total stacked focus.
8. **`combat_stats(state)`** includes the hunger penalties, and gains `"penalty": "Starving" | None`.

## Requirements

1. **Hunger states:**

   | Hunger | State |
   |---|---|
   | 0–4 | Full |
   | 5–9 | Satiated (was "Moderately Hungry") |
   | 10–14 | Hungry |
   | 15–19 | Starving |
   | 20 | death |

   Each day starts at hunger **12**.
2. **Hunger from time:**
   - +1 hunger for every 2 game hours that pass, from any source. Track leftover minutes, so time adds up across sources.
   - Running from a fight also adds +1 directly.
   - Hunting and fishing lower hunger as now.
   - Reaching 20 at any moment is starvation.
3. **Hunger effects** (HP max is 20):
   - **Hungry:** HP cap 17 (85%).
   - **Starving:** HP cap 14 (70%), attack −1 and combat heal −1.
   
   When the cap drops, HP above it drops to the cap at once. Eating raises the cap but doesn't heal. The day starts Hungry, so the player starts at 17/17. All healing (rest, combat heal) stops at the current cap.
4. **The day:**
   - It runs from 6:00 AM (minute 0) to **12:00 AM (minute 1080)**.
   - Reaching 1080 from any source triggers the day reset immediately (`TimeUp("midnight")`), even mid-fight or mid-menu.
   - `day_reset` is still called as `day_reset("12:00 AM", "6:00 AM", date)`, with the date rule from T9.
5. **Story time:**
   - Every existing story time jump (every former `timeKeeping` call, and the Event 6b forest detour) is now **+1 hour**.
   - The tribe knockout is **+3 hours**.
   - Apply each jump once the last story line of its sequence has finished, where the old call sits. Time is frozen while story text is read.
   - **Starving doubles** story jumps and running. It doesn't double the knockout (you're being carried) or rest.
6. **Running from a fight** costs +30 minutes (+60 if Starving) and +1 hunger.
7. **Rest:** heals to the current HP cap, +1 sanity (max 20), +1 hour (never doubled). Keep the T9 message wording with the real amount healed.
8. **Sanity** replaces insanity everywhere, including the status data and the ending trigger:
   - Starts at **20**.
   - **−4** for each death (combat, story deaths, starvation). **−3** for the midnight day reset.
   - At **0** or below, the Insanity ending plays instead of the restart.
   - After Continue at any ending, sanity goes back to 20 and then the cost of that restart applies.
   - Levels: 16–20 **Sane**, 11–15 **Fraying**, 6–10 **Unstable**, 1–5 **Fractured**.
9. **Sanity misses:**
   - The player's combat attacks miss with probability 1/8 when Fraying, 1/4 when Unstable and 1/2 when Fractured.
   - A miss does no damage. Send `combat_event(target, "miss")` and `ui.log("You...missed?")`.
   - Hunting uses the same chances through `sanity_miss` (Shared 6). On `"missed"`, call `ui.hunt_result("You...missed?")` and don't reduce hunger.
   - Use the game's `random`, so `FI_SEED` keeps it repeatable.
10. **Glitch lines.** Glitches are applied in the game, so both UIs show them.
    - Only `ui.story` lines are affected: never prompts, choices, menus, combat messages, ending text or banners.
    - When **Unstable**, one line in every 20–30 story lines is corrupted, with 30–50% of its characters replaced.
    - When **Fractured**, one in every 10–20 lines, with 40–70% replaced.
    - Replacement characters are single-width printable ASCII, such as `#%&@$?!/\|*=~^`.
    - Keep a counter on the state and pick each next gap at random.
11. **Enemy temperaments:**
    - Each normal enemy gets one at the start of a fight, 20% each:
      - **Aggressive:** attack 40%, the other three 20% each
      - **Defensive:** block 40%, others 20%
      - **Serene:** heal 40%, others 20%
      - **Strong Willed:** focus 40%, others 20%
      - **Erratic:** 25% each
    - On every enemy turn, drop the options that enemy can't use: no block or heal or focus for the enemies that can't, and no heal at full HP. Spread the dropped weight equally across the options that remain, so the temperament's own action keeps the highest weight whenever it's still available.
12. **Enemy changes:**
    - Cougar: heal 1, so it can now heal.
    - Wolf: attack 2, focus +1.
13. **Guardian Beast:**
    - It doesn't roll a temperament. It uses weights by its current HP:
      - 70–100%: Strong Willed
      - 40–69%: Defensive
      - 20–39%: Aggressive
      - below 20%: Serene
    - When the phase changes, send `combat_event("enemy", "temperament", info=…)`.
    - **Its stacked focus is capped at +16**, so its strongest hit is 24 raw. That leaves a full-health Full or Satiated player with the Magic Tunic who blocks, even without a Shield, at 3 HP.
    - Pass `enemy_info` for every fight (Shared 7).
14. **Make the code match.** Update `combat_stats`, the hover data, PlainUI's text versions of the new things, and every place that used insanity, hunger words or 2-hour time.
15. **Contract:** update sections 3, 4 and 9 to match.
16. **Tests,** using seeds and ScriptedUI:
    - hunger names and caps; HP drops to the cap; eating doesn't heal
    - hunger from time, with leftover minutes counted across sources
    - the Starving penalties in `combat_stats`
    - story jumps of +1 h, the knockout +3 h, starving doubling, run and rest costs
    - midnight and starvation raising `TimeUp` and the flow handling both
    - sanity costs of −4, −4 and −3; the Insanity ending at 0; the Continue reset; rest +1 with the cap
    - miss rates by level (statistically, with a seed), in combat and in hunting
    - glitch frequency and percentage by level; glitches only touch `story()` lines
    - temperament weights, including dropped options for the fox, wolf, bear and cougar, and at full HP
    - boss phases at the boundary HPs; the boss focus cap
    - **the one-hit guarantee:** with the boss at +16 focus, a blocking 20 HP player with 5 armor and no Shield survives on 3 HP
    
    Update `test_tui_smoke.py`: regenerate its keystroke scripts for the new rules, with `FI_TEST_FAST` keeping the live clock off.

## Done when

- All tests pass.
- `FI_UI=plain python3.12 main.py` plays with the new rules.
- Commit as `T11: mechanics wave (hunger, time, sanity, combat AI)`.
- Report anything T12 or the merge needs to know.
