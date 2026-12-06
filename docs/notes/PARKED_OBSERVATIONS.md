# Parked Observations (NOT bug-fix tickets)

Bugs noticed while inventorying the original (Dec 6, 2026). Nothing here is approved or fixed.
**Stage 4 note:** the bug-fix walkthrough session should be told NOT to open this file, so its
ticket list is independent (D11). Compare the two lists afterward; the overlap and the
differences are evidence.

- Line 1269: `control.storyLine("...")` is missing its `delay` argument → `TypeError` every time
  the player chooses **fight** (Branch 1). The Escape Ending is unreachable as written.
- Lines 693/706: the boss is named `"Gaurdian Beast"` but `cantRun` lists `"Guardian Beast"`, so
  running from the final boss can succeed (when that fight's one run roll, line 707, isn't 1).
  `combat()` then returns `None`, which isn't `False`, so the story continues as if you won.
- Line 1456: `choice == control.safeInput(...)` compares instead of assigning, so the cave/forest
  answer is ignored. `choice` still holds the earlier village/forest answer, so the loop always
  exits to the cave.
- Line 1523: `if day < 1:` can never be true (`day` starts at 1 and is only ever set to
  `1 + deathCount + restarts`), so the "It worked!" lines never print.
- Line 466: `("Stone Knife" and "Stone Ax" and "Bow") in inventory` only checks for the Bow.
- Line 317: `... or "Magic Spear"` is always true, so fishing never requires a spear.

*Checked against the code by Claude Code (ticket B1-CC-A, Part A2) on 2026-12-06: all six
confirmed by reading; none run or fixed. No new bugs were looked for.*
