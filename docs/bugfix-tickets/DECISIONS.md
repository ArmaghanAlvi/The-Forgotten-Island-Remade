# Decisions on the bug-fix tickets

Rule used: D29 (roadmap). Decisions by the owner. All 15 tickets approved.

Tickets: `TICKETS.md` (written by the isolated walkthrough session, Dec 7, 2026). Decisions given
in the owner's prompt for ticket B2-CC-C. "Considered but not ticketed" items: none promoted.

| ID | Title | Category | Owner's decision | Owner's stated intent (verbatim) |
|---|---|---|---|---|
| T1 | Branch 1 always crashes (`storyLine` missing its delay argument) | Crash | Approve (as written) | |
| T2 | Choosing "quit" at the Insanity ending starts a new day anyway | Broken logic | Approve (as written) | |
| T3 | You can run away from the final boss | Broken logic | Approve (as written) | |
| T4 | The cave/forest choice in Event 6b is ignored | Broken logic | Approve (as written) | |
| T5 | The end-of-day / hunger-20 restart never happens, and `restarts` is never counted | Intent guess | Approve | "If the day ends by time, then it is supposed to restart. When hunger hits 20, that's supposed to count as a death." |
| T6 | A focused killing blow permanently raises your attack | Broken logic | Approve (as written) | |
| T7 | A weak attack on an armored enemy heals it above max HP | Broken logic | Approve (as written) | |
| T8 | Magic Tunic heal grows by +3 every time you heal | Broken logic | Approve (as written) | |
| T9 | Can't craft a Bow from 2 sticks + 2 vines | Broken logic | Approve (as written) | |
| T10 | Stone Dagger can be crafted without stone (materials go negative) | Broken logic | Approve (as written) | |
| T11 | Fishing works without a spear | Broken logic | Approve (as written) | |
| T12 | Inventory shows the wrong material counts | Broken logic | Approve (as written) | |
| T13 | After a successful hunt, "You are:" shows an out-of-date hunger status | Broken logic | Approve (as written) | |
| T14 | "No longer need to craft" check only looks for the Bow | Broken logic | Approve (as written) | |
| T15 | The "It worked! The day didn't restart!" lines can never show | Intent guess | Approve | "Those lines are supposed to show if the player has looped at least once by now. If they've never looped before, obviously, they wouldn't even know about day-restarts." |

How the stated intent differs from the ticket text:
- **T5:** the ticket proposed treating hunger 20 as a loop restart (no `deathCount`). The owner
  said hunger 20 counts as a **death**, and the end of the day (by time) is a **restart**. The fix
  follows the owner (see `APPLIED.md`).
- **T15:** the owner's intent ("looped at least once") matches the ticket's fix, `day > 1`
  (`day = 1 + deathCount + restarts`).
