# Applied bug-fix tickets (Stage 4)

Applied by Claude Code (ticket B2-CC-C), Dec 7, 2026, in ID order, with no pauses between tickets
(D42). Only `bugfix-version/main.py` was changed. Each ticket's own change is in
`patches/T<n>.diff` (from just before that ticket to just after it); applied in order to the
committed file they give exactly the working file, and `ALL_FIXES.diff` is `git diff
bugfix-version/main.py` (42 lines added, 13 removed).

"Orig. line" = line in the unmodified file (as in `TICKETS.md`). "Final line" = line in the fixed
file. Checks after every ticket: `py_compile` on a temp copy (Python 3.14.2, `-W
ignore::SyntaxWarning`): **OK for all 15**; the walkthrough's test scripts, adapted in `scratch/b2c/`
to load a temp copy (not committed), each showing the ticket's bug before and fixed after; the route
bot (`tools/route_bot.py`, temp copy) on the routes the ticket touches, seeds 1–3.

| ID | Title | Orig. line(s) | Final line(s) | +/− | Behavior check (adapted walkthrough test) | Route bot, seeds 1–3 | Difference from the ticket's proposed fix |
|---|---|---|---|---|---|---|---|
| T1 | Branch 1 always crashes | 1269 | 1285 | +1 −1 | `branch1()` with a Stone Knife: no `TypeError`, reaches "missed the small stone knife" | B: CRASH → DAY RESTART (all 3; took `right`, `status`, died without a Stone Ax, day restarted) | Kept the line's trailing `;` (the ticket's replacement text omits it). Only `, 3` was added. |
| T2 | "quit" at the Insanity ending starts a new day | 996 (insert after) | 1008 | +1 −0 | `dayRestart()` at insanity 16, `quit`: `startStory()` no longer called | A: unchanged (1 Insanity, 2–3 New Beginnings) | None |
| T3 | You can run away from the final boss | 706 | 715 | +1 −1 | volcano fight, `rRun = 2`, `run`: no "You got away safely" | A: unchanged | None |
| T4 | Event 6b cave/forest choice ignored | 1456 | 1477 | +1 −1 | 5b forest + 6b cave: no detour; 5b village + 6b forest: detour fight | A: unchanged | None |
| T5 | End-of-day / hunger-20 never happens; `restarts` never counted | after 1136, 1150, 1165, 1208, 1282, 1331, 1417, 1437, 1449, 1463, 1485; 1814–1815 | 1149, 1164, 1180, 1224, 1299, 1349, 1436, 1457, 1470, 1485, 1508; 1837–1844 | +19 −2 | First day with 9 `beach` picks: story returns at hunger 20 → main loop counts a **death** (`deathCount` 1, `restarts` 0, day 2, first-death passage plays). Starting hunger 0, 11 `beach` picks: returns at hour 24 → **restart** (`restarts` 1, `deathCount` 0, day 2, "You weren't here seconds ago" plays). | A, B, C: unchanged | **Follows the owner's intent, not the ticket:** hunger 20 counts as a death (`deathCount += 1` and `deathCountOld += 1` in the main loop), the end of the day by time is a restart (`restarts += 1`). The ticket treated both as restarts. The 11 checks are the ticket's one-line `if hour >= 24 or hunger >= 20: return` at the ticket's sites. Did not add `hunger` to `startStory`'s `global` lines: the ticket offered it "for clarity" only (reading works without it), so it was left out as a non-functional change. |
| T6 | Focused killing blow permanently raises attack | 740 (insert after) | 750–751 | +2 −0 | focus then killing attack with a 4-dmg spear: `weaponDMG` back to 4 (was 6) | A, B, C: unchanged | None (inserted right after `if eHp <= 0:`, above the existing whitespace-only line). |
| T7 | Weak attack heals an armored enemy above max | 731 | 740 | +1 −1 | unarmed vs goblin: no "10.5/10"; shows "blocked your attack" | A, B, C: unchanged | None |
| T8 | Magic Tunic heal grows by +3 each time | 789 | 800 | +1 −1 | three heals in one fight: 5, 5, 5 (was 5, 8, 5-capped) | A: seed 3 changed, New Beginnings after 4 deaths → Insanity after 5 deaths (explained below); seeds 1–2 unchanged | None |
| T9 | Can't craft a Bow from 2 sticks + 2 vines | 469 | 478 | +1 −1 | collect sticks + vines, craft `bow`: "You crafted a bow!" | A: same as after T8 | None |
| T10 | Stone Dagger craftable without stone | 473 | 482 | +1 −1 | 4 sticks, 0 stone, craft `stone dagger`: "You don't have sufficient materials.", stone stays 0 (was −1) | A: same as after T8 | None |
| T11 | Fishing works without a spear | 317 | 318 | +1 −1 | Bow only, `fish`: "You don't have a spear to fish with" | A: same as after T8 | None |
| T12 | Inventory shows wrong material counts | 230–231 | 230–232 | +2 −1 | collect stone+vines, vines+vines: inventory prints stone 2, vines 6 (was 0, 2) | A: same as after T8 | None |
| T13 | "You are:" shows stale hunger status after a hunt | 405 (insert before) | 406–413 | +8 −0 | hunger 18, catch a 3-point fish: "You are: Starving" at hunger 15 (was "Moderately Hungry") | A: same as after T8 | None (the 188–195 block, re-indented to sit inside `hunt()`, placed between the existing comment and the `print`). |
| T14 | "No longer need to craft" only checks the Bow | 466 | 475 | +1 −1 | `weaponDMG` 6, armor 2, only a Bow: crafting is offered | A: same as after T8 | None |
| T15 | "It worked!" lines never show | 1523 | 1546 | +1 −1 | `branch2()` end: shown on day 2, not on day 1 | A: same as after T8 | None: the owner's intent ("looped at least once") is `day > 1`, the ticket's fix. |

**Route A seed 3 after T8.** Not a break, and explained by T8 itself. In seed 3's day-5 boss fight
before T8, one heal recovered 8 HP (the runaway `heal += 3`); after T8 every Magic Tunic heal is 5,
the bot loses that fight, and the 5th death triggers the Insanity Ending (rule P1: `quit`, stop).
Logs of both runs: `scratch/b2c/bot/A3-afterT7.log`, `A3-afterT8.log` (not committed).

**Whitespace corrections during the run.** The editing tool dropped trailing spaces twice: the
whitespace-only line under T6's insertion (14 spaces) and the trailing space on T10's line. Both
were restored so the diffs contain only the ticket changes, and `T6.diff` / `T10.diff` were
regenerated. `ALL_FIXES.diff` has no whitespace-only changes.

## Full matrix after all fixes (Part C3.1)

`make bot-matrix DIR=bugfix-version`, Python 3.14.2, compared row by row with the same matrix run on
the unfixed file just before T1 (which matched the Breakdown 1 Part A3 table plus rule P1):

| Route × seed | Before | After | Explained by |
|---|---|---|---|
| A 3 | New Beginnings ("1/3") after 4 deaths | Insanity after 5 deaths (`quit`, P1) | T8 (bisected: changes at T8) |
| A 8 | New Beginnings ("1/3") after 3 deaths | Insanity after 5 deaths (`quit`, P1) | T8 (bisected; before T8 the bot's Magic Tunic heals reached 8, 11 and 14 HP) |
| A 9 | New Beginnings after 0 deaths | New Beginnings after 2 deaths | T8 (bisected) |
| A 12 | New Beginnings after 1 death | New Beginnings after 2 deaths | T8 (bisected) |
| B 1–6 | CRASH, line 1269 `TypeError` | DAY RESTART: took `right`, `status`, died ("You go still and everything goes black."), day restarted | T1 |

Unchanged: A 1, 4, 10 (Insanity after 5 deaths), A 2, 5, 7 (New Beginnings, 0 deaths), A 6 (2
deaths), A 11 (1 death), C 1–6 (death after `run`, italic "remember", `asdf`, `help`, `status`).
**No change that a ticket doesn't explain.** T2, T3 and T5 changed no bot outcome: the bot stops
after `quit` at the Insanity Ending, never types `run` in combat, and never idles long enough to
reach hour 24 or hunger 20. The matrix was run twice (before and after the whitespace corrections
above) with identical rows.
