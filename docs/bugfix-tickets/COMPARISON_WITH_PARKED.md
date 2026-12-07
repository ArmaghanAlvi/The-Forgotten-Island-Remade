# Walkthrough tickets vs parked observations

Compares `docs/notes/PARKED_OBSERVATIONS.md` (six bugs noticed while making the inventory, Dec 6,
2026; the walkthrough session never saw this file, D11/D31) with `TICKETS.md` (15 tickets and 16
"considered but not ticketed" items from the isolated walkthrough, Dec 7, 2026). Written by Claude
Code (ticket B2-CC-C) after all fixes were applied. Facts only.

## The six parked bugs

| # | Parked observation | In the walkthrough | Walkthrough category |
|---|---|---|---|
| 1 | Line 1269: `storyLine` missing its `delay` argument; Branch 1 crashes, Escape Ending unreachable | Ticketed: **T1** | Crash |
| 2 | Lines 693/706: `"Gaurdian Beast"` vs `"Guardian Beast"` in `cantRun`; you can run from the boss, `None` is treated as a win | Ticketed: **T3** | Broken logic |
| 3 | Line 1456: `choice ==` compares instead of assigning; the cave/forest answer is ignored | Ticketed: **T4** | Broken logic |
| 4 | Line 1523: `if day < 1:` never true; "It worked!" never prints | Ticketed: **T15** | Intent guess |
| 5 | Line 466: `("Stone Knife" and "Stone Ax" and "Bow") in inventory` only checks the Bow | Ticketed: **T14** | Broken logic (confirmed by reading only) |
| 6 | Line 317: `or "Magic Spear"` always true; fishing never needs a spear | Ticketed: **T11** | Broken logic |

Ticketed: **6 of 6**. Considered but not ticketed: **0**. Missed: **0**.

## Walkthrough tickets not in the parked list

9 of the 15 tickets:

| ID | Title | Category |
|---|---|---|
| T2 | Choosing "quit" at the Insanity ending starts a new day anyway | Broken logic |
| T5 | The end-of-day / hunger-20 restart never happens, and `restarts` is never counted | Intent guess |
| T6 | A focused killing blow permanently raises your attack | Broken logic |
| T7 | A weak attack on an armored enemy heals it above max HP | Broken logic |
| T8 | Magic Tunic heal grows by +3 every time you heal | Broken logic |
| T9 | Can't craft a Bow from 2 sticks + 2 vines | Broken logic |
| T10 | Stone Dagger can be crafted without stone (materials go negative) | Broken logic |
| T12 | Inventory shows the wrong material counts | Broken logic |
| T13 | After a successful hunt, "You are:" shows an out-of-date hunger status | Broken logic |

The walkthrough also listed 16 "considered but not ticketed" items; none of them is one of the six
parked bugs.

## Counts

- Parked bugs: 6. Ticketed by the walkthrough: 6. Considered but not ticketed: 0. Missed: 0.
- Walkthrough tickets: 15, of which 6 match a parked bug and 9 are not in the parked list.
- The parked list was found by reading (and confirmed by reading only, ticket B1-CC-A Part A2). The
  walkthrough confirmed 14 of its 15 tickets by running code (T14, which is parked bug 5, by reading).
