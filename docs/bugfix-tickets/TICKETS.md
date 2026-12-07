# Fix tickets for `main.py`

Line numbers refer to the unmodified `main.py`. "Ran" evidence came from a wrapper (`harness.py` / `tests.py`, in the session scratchpad, not in this folder). The wrapper loads a **copy** of `main.py` without its final auto-run lines, stubs `time.sleep`/`os.system`, and scripts `input()` and `random.randint`. `main.py` itself was not touched.

---

## T1: Branch 1 always crashes (`storyLine` missing its delay argument)
- **Category:** Crash
- **Where:** 1269
- **How to reproduce:** Play to the tribe, choose *investigate*, then *fight*. Event 4a crashes right after "A group of tribesmen seem to be constructing a large fire."
- **Evidence:** Ran `story.branch1()` in the copy and got `TypeError: control.storyLine() missing 1 required positional argument: 'delay'` at line 1269.
- **What's wrong:** `control.storyLine` requires `(string, delay)`, but this call passes only the string. As a result, the whole fight branch, including the Escape ending, can't be played.
- **Smallest fix:** Line 1269: `control.storyLine("You feel around and you realize that the tribespeople took everything you had.");` → `control.storyLine("You feel around and you realize that the tribespeople took everything you had.", 3)` (3 s matches the lines around it).
- **Side effects / risks:** None; the text is unchanged.
- **Confidence:** high

## T2: Choosing "quit" at the Insanity ending starts a new day anyway
- **Category:** Broken logic
- **Where:** 995–996 (continues on to 999–1080)
- **How to reproduce:** Reach the 5th restart (insanityLevel ≥ 20) and answer *quit*.
- **Evidence:** Ran `mechanics.dayRestart()` with `insanityLevel = 16`, answered `quit`. The ending played, then a wake-up passage printed and `story.startStory()` was called.
- **What's wrong:** `endings.insanityEnding()` returns into `dayRestart`, which keeps going into the wake-up text and `story.startStory()`. *Quit* therefore doesn't quit. *Continue* is also affected: it runs a nested `dayRestart` and then, once that run ends, an extra day.
- **Smallest fix:** Line 996: after `endings.insanityEnding()`, add a line `      return` (same indent as the call, inside the `if`).
- **Side effects / risks:** *Continue* still works, because the ending itself calls `mechanics.dayRestart()` (1647). After that nested run ends, control returns cleanly to the main loop.
- **Confidence:** high

## T3: You can run away from the final boss
- **Category:** Broken logic
- **Where:** 706 (name defined at 693)
- **How to reproduce:** At the volcano fight, type *run* (works whenever `rRun` ≠ 1, a 2/3 chance).
- **Evidence:** Ran `combat()` with `setting = "volcano"` and `rRun = 2`. The output was "You got away safely" and `combat` returned `None`. `branch2` only checks `x == False` (1497), so the story continues to the watch-in-the-volcano scene and the ending without the boss being beaten.
- **What's wrong:** `cantRun` lists `"Guardian Beast"` but the enemy is named `"Gaurdian Beast"`, so the no-run rule never matches.
- **Smallest fix:** Line 706: `cantRun = ("tribesman", "Guardian Beast")` → `cantRun = ("tribesman", "Gaurdian Beast")`. The displayed name at 693 stays as it is.
- **Side effects / risks:** The boss fight can now only end in a win or a death, as intended.
- **Confidence:** high

## T4: The cave/forest choice in Event 6b is ignored
- **Category:** Broken logic
- **Where:** 1456
- **How to reproduce:** Branch 2. At 5b choose *forest*, then at 6b type *cave*. You get the "explore the forest a little more" fight instead. If you chose *village* at 5b, typing *forest* at 6b sends you straight to the cave.
- **Evidence:** Ran `branch2()` with combat stubbed. Inputs `village`, `forest` went straight to the cave. Inputs `forest`, `cave` gave "You decide to explore the forest a little more" and an extra fight.
- **What's wrong:** `choice == control.safeInput(...)` is a comparison, not an assignment. The loop therefore acts on the earlier 5b answer still stored in `choice`.
- **Smallest fix:** Line 1456: `choice == control.safeInput(` → `choice = control.safeInput(`.
- **Side effects / risks:** None.
- **Confidence:** high

## T5: The end-of-day / hunger-20 restart never happens, and `restarts` is never counted
- **Category:** Intent guess
- **Where:** 136–142 (`timeKeeping`), 1814–1815 (main loop), 14 / 967 / 1013 (`restarts`); `timeKeeping` calls at 1136, 1150, 1165, 1208, 1282, 1331, 1417, 1437, 1449, 1485; extra hour/hunger at 1462–1463
- **How to reproduce:** In Event 2, answer *beach* 12 times, then *forest*.
- **Evidence:** Ran `startStory()` (actions and combat stubbed). After 12 beach picks the story went on into the forest with `hour = 26`, `hunger = 22`, `tHour = 8:00 AM`, and no restart. `grep` shows `restarts` is never incremented, so the "You weren't here seconds ago" passage (1013–1024) can never play.
- **What's wrong:** `timeKeeping` returns early at `hour == 24` / `hunger == 20`, and the main loop restarts on those conditions (comment at 1812: "because of death or a day restart"). But no story function ever `return`s when they become true, so the loop never sees them. The values also skip past the exact numbers: `hour += 1` at 1462 makes hours odd, and `hunger += 1` at 1463 isn't checked.
- **Smallest fix:**
  1. After each `control.timeKeeping()` listed above, and after line 1463, add `if hour >= 24 or hunger >= 20: return` at the same indent. In `branch2` (where `hour`/`hunger` are declared global) and `startStory` (add `hunger` to its `global` lines at 1112–1115 for clarity; reading alone works without it).
  2. Line 1814: `while deathCount > deathCountOld or hunger == 20 or hour == 24:` → `while deathCount > deathCountOld or hunger >= 20 or hour >= 24:`
  3. Line 1815: `deathCountOld += 1` → split into `if deathCount > deathCountOld: deathCountOld += 1` / `else: restarts += 1`. Without this, a restart would bump `deathCountOld`, and the next real death would no longer trigger a restart.
- **Side effects / risks:** This turns on a mechanic that has never run. It makes long beach-idling and the branch-2 forest detour able to end the day. Hunger 20 is treated as a loop restart (no `deathCount`), because that is what the main loop implies. **Intent guess:** whether hunger 20 should be a restart or a death, and whether `>=` is wanted (vs. exact 24/20), is yours to decide.
- **Confidence:** medium

## T6: A focused killing blow permanently raises your attack
- **Category:** Broken logic
- **Where:** 723, 740–780, 782–783
- **How to reproduce:** *focus*, then finish the enemy with *attack*.
- **Evidence:** Ran it with a Stone Spear (4 dmg) against a fox: focus, then attack killed it. After the fight `weaponDMG` was **6**.
- **What's wrong:** Focus is added to `weaponDMG` at 723 and only removed at 782. The win branch returns at 780 before reaching 782, so the bonus becomes permanent (and stacks with every focused kill).
- **Smallest fix:** At line 740, as the first lines inside `if eHp <= 0:` (before the `print` at 742), insert `weaponDMG -= focus` and `focus = 0`.
- **Side effects / risks:** The goblin Steel Sword check `weaponDMG < 6` (750) now compares against your real weapon damage, which is correct.
- **Confidence:** high

## T7: A weak attack on an armored enemy heals it above max HP
- **Category:** Broken logic
- **Where:** 726, 731–737
- **How to reproduce:** Unarmed (0.5 dmg) against a goblin (armor 1). After the goblin's first turn (which resets `eBlock` to 0 at 857), *attack*.
- **Evidence:** Ran it and got "You attacked the goblin. The goblin has 10.5/10 hp remaining."
- **What's wrong:** Line 731 only checks `eBlock == 0`, so armor-only enemies take the "hit" branch even when armor ≥ damage. The negative damage then adds HP. The player-side copy of this logic (870) correctly checks `block == 0 and armor == 0`.
- **Smallest fix:** Line 731: `if eBlock == 0:` → `if eBlock + eArmor == 0:`. That routes the case to the existing "blocked your attack" branch, which restores `eHp`.
- **Side effects / risks:** Armored enemies now show "blocked" instead of a misleading hit. The damage dealt in real hits is unchanged.
- **Confidence:** high

## T8: Magic Tunic heal grows by +3 every time you heal
- **Category:** Broken logic
- **Where:** 788–789 (help text at 840)
- **How to reproduce:** Wear the Magic Tunic and *heal* several times in one fight.
- **Evidence:** Ran it and the heals recovered 5, then 8 (the third was capped at full HP).
- **What's wrong:** `heal += 3` changes the fight-long `heal` variable, so it goes 5, 8, 11, … instead of the "5 if you have a Magic Tunic" stated at 840.
- **Smallest fix:** Line 789: `heal += 3` → `heal = 5`.
- **Side effects / risks:** None beyond removing the runaway healing.
- **Confidence:** high

## T9: Can't craft a Bow from 2 sticks + 2 vines
- **Category:** Broken logic
- **Where:** 469
- **How to reproduce:** Manage resources, collect *sticks* + *vines*, then *craft*.
- **Evidence:** Ran it and got "You don't have enough materials to craft anything." even though the menu lists Bow as 2 sticks + 2 vines.
- **What's wrong:** The gate into the craft menu checks sticks+stone, turtle shells or 4 sticks, but never sticks+vines.
- **Smallest fix:** Line 469: append `or (sticks >= 2 and vines >= 2)` inside the `if` condition, before the colon.
- **Side effects / risks:** None; each item's own cost is still checked inside the menu.
- **Confidence:** high

## T10: Stone Dagger can be crafted without stone (materials go negative)
- **Category:** Broken logic
- **Where:** 473
- **How to reproduce:** Have 4 sticks and 0 stone, then craft *stone dagger*.
- **Evidence:** Ran it and got "You crafted a Stone Dagger!" and `stone = -1`.
- **What's wrong:** This is the only recipe whose condition doesn't check its materials; every other recipe has `and sticks >= … and stone >= …`.
- **Smallest fix:** Line 473: `if craft == "stone dagger":` → `if craft == "stone dagger" and sticks >= 1 and stone >= 1:`
- **Side effects / risks:** Without materials you now get the existing "You don't have sufficient materials." message (549).
- **Confidence:** high

## T11: Fishing works without a spear
- **Category:** Broken logic
- **Where:** 317
- **How to reproduce:** Have only a Bow (no spear), then *hunt* → *fish*.
- **Evidence:** Ran it with inventory `("Wristwatch", "Bow")`, weapon `None`. The output was "You found a fish … You slowly draw back your spear …", and the fish was caught.
- **What's wrong:** `... or "Magic Spear"` is a bare non-empty string, so the condition is always true and the "You don't have a spear" branch never runs.
- **Smallest fix:** Line 317: `or "Magic Spear":` → `or weapon == "Magic Spear":`
- **Side effects / risks:** Bow-only players who choose *fish* now get "You don't have a spear to fish with" and are re-asked hunt/fish. They can't get stuck, because they can still *hunt*.
- **Confidence:** high

## T12: Inventory shows the wrong material counts
- **Category:** Broken logic
- **Where:** 230–231 (with 45–46, 397–398, 462)
- **How to reproduce:** Collect *stone* + *vines*, then *vines* + *vines*, then open the inventory.
- **Evidence:** Ran it. The real counts were sticks 0, stone 2, vines 6, but the inventory printed `stone: 0` and `vines: 2`.
- **What's wrong:** `materials` lists names in the order you first collected them, but `materialsNum` is always in the order (sticks, stone, vines, turtleShell), and pairing them by index mismatches. `materialsNum` is also only rebuilt after collecting (462), so counts are stale after crafting or catching turtles.
- **Smallest fix:** In `invStatus`, replace lines 230–231 with:
  ```python
  counts = {"sticks": sticks, "stone": stone, "vines": vines, "turtleshell shards: ": turtleShell}
  for i in range(len(materials)):
    print("    " + materials[i] + ": " + str(counts[materials[i]]))
  ```
- **Side effects / risks:** `materialsNum` becomes unused, but is left in place (no restructuring). The turtleshell line keeps its existing doubled-colon label.
- **Confidence:** high

## T13: After a successful hunt, "You are:" shows an out-of-date hunger status
- **Category:** Broken logic
- **Where:** 405 (labels computed only in `playerStatus`, 188–195)
- **How to reproduce:** With hunger 18, catch a fish (−3).
- **Evidence:** Ran it. Hunger was now 15 ("Starving" by the 188 thresholds), but the game printed "You are: Moderately Hungry". The label is whatever was last computed by *check status*, or the initial value.
- **What's wrong:** `hungerStatus` is never recomputed in `hunt()`, so the message doesn't reflect the meal.
- **Smallest fix:** Insert the four-branch hunger block from lines 188–195 (same thresholds and labels) just before line 405, inside `hunt()` (which already has `global hungerStatus`).
- **Side effects / risks:** Duplicates 8 lines rather than refactoring, as requested.
- **Confidence:** medium (the obvious intent, but it copies code)

## T14: "No longer need to craft" check only looks for the Bow
- **Category:** Broken logic
- **Where:** 466
- **How to reproduce:** Have `weaponDMG >= 4`, `armor >= 2` (e.g. Steel Sword + Chain Mail) and a Bow, but no Stone Knife/Ax, then choose *craft*.
- **Evidence:** Found by reading only. `("Stone Knife" and "Stone Ax" and "Bow")` evaluates to `"Bow"`.
- **What's wrong:** You are told you no longer need to craft even though you lack the knife and ax.
- **Smallest fix:** Line 466: `("Stone Knife" and "Stone Ax" and "Bow") in inventory` → `"Stone Knife" in inventory and "Stone Ax" in inventory and "Bow" in inventory`
- **Side effects / risks:** None; this only matters late in branch 2.
- **Confidence:** high

## T15: The "It worked! The day didn't restart!" lines can never show
- **Category:** Intent guess
- **Where:** 1523
- **How to reproduce:** Reach the end of branch 2 on any day.
- **Evidence:** Ran `branch2()` with `day = 2`. "You wait for the end of the day, hoping that it worked." printed (1511), but "It worked!" did not.
- **What's wrong:** `day < 1` is never true (`day` starts at 1). The matching setup lines at 1511 use `day > 1`, so the payoff was most likely meant for the same condition.
- **Smallest fix:** Line 1523: `if day < 1:` → `if day > 1:`
- **Side effects / risks:** On looped days the player now sees the two payoff lines. **Intent guess:** `day >= 1` (always show) is the other plausible reading.
- **Confidence:** medium

---

## Considered but not ticketed
- **"Play again" (1654, 1731, 1805) calls `titleScreen()` without resetting globals** (inventory, hour, endingCount ≥ 3, deathCount carry over). Redesign: deciding what a fresh game resets isn't stated anywhere in the code.
- **`rRun` is rolled once per fight (707):** in a given fight, *run* either always or never works, and failed runs cost nothing. A quirk; the help text only says "doesn't always work".
- **Enemy `eBlock` stats (1–3) only apply to your first attack,** because 857 resets `eBlock = 0` every enemy turn. They may have been meant as base block, but changing it would be rebalancing.
- **Enemy focus stacks across consecutive focus turns (923); the player's doesn't (814).** A quirk / balance question.
- **The tribesman enemy and `"tribe encounter"` setting (605, 640) are never used,** and neither is `volcanoDeathEnding` (33). Wiring them in would be a new feature.
- **Shell Armor (armor 1) can replace Chain Mail (armor 2)** because the check is `armor > 2` (533), and weapon checks use `>` so you can re-craft the same spear. Rare and harmless; what the right threshold is was never stated.
- **Branch 1 capture keeps only the Stone Knife (1272), so the Stone Ax is lost.** This is story intent ("took everything"); materials are kept, so the ax can be re-crafted at 6a.
- **Hunger and the Starving status have no gameplay effect besides T5's restart.** Adding penalties would be redesign.
- **`timeKeeping`'s early returns (137, 141) skip the hunger++/clock update on that tick.** Harmless; covered by T5's `>=` checks.
- **An ending's "continue" doesn't advance `day`** (967 counts only deaths/restarts), so day-1 text (1412) can show on a looped run. A quirk; changing it means deciding whether endings count as restarts.
- **Insanity "continue" sets insanity to 0, then `dayRestart` adds 4 (1646 → 972).** A quirk.
- **"Check status" uses up an action (240–243); the "You missed!" timer text prints while you're still waiting (334).** Odd-but-working.
- **The Event 3 left/right "correct" side is re-rolled on every attempt (1178).** Intended randomness.
- **`SyntaxWarning: invalid escape sequence` in the ASCII art (61, 1751) on Python 3.12+.** Only a warning today; fixing it means touching the art strings.
- **`try/except SyntaxError` around the title (58–88), `print(input(...))` blank lines, unused `global win`.** Dead or odd code that doesn't affect play.
- **Steel Sword can't be used to hunt or fish (262, 317).** Consistent with the code's spear/bow rule.
