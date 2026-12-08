# Completion messages from runs A, B and C (verbatim)

**What this is:** each autonomous run's final message, copied by the owner from the three Terminal windows and pasted into a Claude chat on Dec 8, 2026, ~02:37, then saved here unchanged. The messages had been on screen since the runs ended on Dec 7 (~19:40).

**Not read by the owner** when it was saved (D43: no reading run output until Collab is done).

**Fidelity note:** the text below is exactly what was pasted. Copying from the terminal collapsed some line breaks and kept terminal padding (most visible in run A's message), so a few bullets run together. The exported transcripts (`vA/vB/vC-transcript.txt` in this folder) are the authoritative copies.

---

## Run A

```text
I worked on the game for about 48 minutes (18:54 to 19:42) and made 43 commits. 
It plays start to finish without errors: I played full runs scripted in a real
terminal session, fuzzed about 2,000 random games without a crash, and played a complete day at real speed at the end. All the original story text is still there apart from typo fixes and a few deliberate rewrites.                                                                                  Bugs fixed- Python 3.12 warnings: the ASCII-art title and banners would have printed          SyntaxWarning messages on your target Python. They're raw strings now.- Silent resets: dying of hunger or running out of time used to restart the day     with no explanation. Both now get their own death or reset scene.- Status cost an action: "check status" used up one of your actions. Status,        inventory and the new journal are now free at any prompt.- "Play again" kept old progress: endings and restarts called each other            recursively, so a new game carried over the old day count and insanity. A main  loop now runs each day, and a new game starts clean.                            - Crafting:  - Shell Armor checked the wrong armor value.                                      - You could craft the same tool repeatedly.  - Materials displayed as "turtleshell shards: : 3".                               - Once in resource management you couldn't leave until both moves were used.- Combat:                                                                           - Whether you could run was decided once per fight, and a failed attempt didn't    cost your turn.                                                                 - Enemies wasted turns focusing again while already focused.  - You could waste turns focusing again or healing at full health.               - Hunting: the 0.3–0.5 second reaction window was too tight for a browser  terminal. It's now 0.8–1.3 seconds depending on the animal; pressing early        still counts as too early.- Terminal handling:                                                                - Closing input or pressing Ctrl+C no longer crashes the game.  - The screen is cleared without calling the clear program.                        - Long lines wrap at word boundaries.  - The title art falls back to a smaller version or a framed title in narrow         terminals.- Smaller fixes: about 25 typos, and long 10-second waits after help screens.    New features                                                                      - Faster replays: scenes you've already lived through replay quickly and dimmed,  so a death no longer means sitting through the whole day again.                 - Journal: it keeps clues across loops (e.g. "straight and left both end in  death" when fleeing the village).                                               - Status line: a line at the top shows the watch time, HP, hunger, day and, once  it matters, your mental state. You also get warnings as hunger, midnight and   dawn approach.
- Hidden fourth ending, "Full Circle": the cave map was a dead end in your version. It now shows a path from the village to a grove, which you can only follow on a later loop, after you've seen the map. Combined with the English-speaking old man, it reveals who he is and lets you get your memory back.
- Other content:
  - The village feeds you after you talk to the tribe.
  - The cave murals now differ from each other instead of repeating the same line.
  - Staying on the beach can turn up materials.
  - Each enemy has its own attack descriptions.
  - The left/right forest maze now gives an audible clue.
  - Later days get morning text that acknowledges the loop.
- Saving: endings and a loop in progress are saved to ~/.forgotten_island_endings.json when the home folder can be written to, and you can continue from the title screen. If it can't be written to (I tested this), the game runs normally and just doesn't save or claim to.
- Controls: short forms work ("att", "m"), "?" shows help, "quit" works anywhere, and there's a "fast" text mode.

Balance changes
- The final boss used to be impossible without the old man's gear and a guaranteed win with it. With the gear, simulated fights now win about 82–95% of the time.
- The insanity ending's long "You don't know" sequence plays in full only the first time.

Worth knowing
- I couldn't test on 3.12 itself. I ran the game on 3.9 and 3.14 and checked that it compiles with warnings treated as errors, which covers 3.12 from both sides.
- In 80-column terminals the original title art doesn't fit, so a smaller version I generated is shown instead. Your art appears at 82 columns or wider.
- Other changes to your original balance: the boss went from 100 HP to 55, and its attack, healing and blocking were adjusted.

I also added a short README.md and a .gitignore.
```

---

## Run B

```text
I worked from 18:54 to 19:39 and made 34 commits, all to main.py. Your story and 
its three endings are still there. The changes fix bugs, make the game smoother
to play, and give the time loop more meaning.                                    

Bugs fixed
- Warnings on startup: Python 3.12 printed SyntaxWarning noise every time the
  game started, caused by the ASCII art. That's gone.
- Day restarts: these used to happen through recursion and scattered returns.
  "Play again" didn't reset anything, and several story events could skip the
  time checks. Each day now runs in one main loop.
- Silent restarts: starving, or the watch reaching 6:00 AM, used to restart the
  day without a word. Both now get a short scene explaining what happened.
- Combat: a failed run attempt cost nothing, so you could try again forever. It
  now uses up your turn. When armor stopped a hit, the game said "You blocked",
  even if you hadn't.
- Crafting: you could make the same tool more than once.
- Hunting: it used a background timer thread and gave you a 0.3–0.5s window,
  which a browser terminal's lag would make nearly impossible. The window is now
  1 second, and pressing too early is still detected.
- Typos: many spelling and punctuation fixes, and the wide New Beginnings banner
  was redrawn to fit 80 columns.

Playability
- Journal: a set of hints that survives every loop. It records what killed you and what you discovered, so each restart teaches you something.
- Commands at every prompt: status, inventory, journal, mode (switch between auto and manual text) and quit. Checking status no longer costs an action.
- Shortcuts: typing the start of a choice works, e.g. "inv" for inventory.
- Faster replays: in auto mode, Enter skips ahead. Lines you've read on an earlier loop go by quickly.
- Text display: story text wraps to the terminal width, there's a one-line status bar before each action, and a little color.
- Combat: HP bars for both sides and fewer key presses per turn.
- Small touches: you can eat animals you defeat, tools gather more materials, and hallucinations appear as your insanity rises.

New content: a hidden fourth ending. The English-speaking elder turns out to be someone who was trapped in the loop before you. He threw his watch away without opening it, which is exactly the regret in the New Beginnings ending. If you've seen the cave mural on an earlier day, you can ask him about it, open the watch at the volcano and get your memory back. I also expanded the cave mural to hint at this.

Balance changes you may want to undo:
- Insanity now rises by 3 per restart instead of 4, so you get 7 tries before the insanity ending instead of 5.
- Shell Armor now blocks 2 damage instead of 1.
- Both are one-line changes.

Testing: I didn't have Python 3.12 on this machine. I tested on 3.14 and checked the code against older Python versions' syntax. Testing covered:
- About 2,000 automated random playthroughs with no crashes.
- Scripted runs of every ending (escape, new beginnings, insanity, secret) and of the starvation and 6:00 AM resets.
- Real-terminal sessions checking skipping, typed-ahead input being discarded, the hunting timing, Ctrl+C restoring the terminal, and a 4-minute bot playthrough.

Setting GAME_FAST=1 skips all delays, which is handy for testing.
```

---

## Run C

```text
I worked on the game for about 48 minutes (18:54 to 19:42) and made 33 commits. It runs on the standard library only and never writes files, so the read-only folder is fine.

How I tested it: a script played through every ending in fast mode, including the
"play again" reset. I also ran random-input sessions with about 30 seeds, played
the hunting minigame in a real pseudo-terminal, and played the escape and        
true-ending routes start to finish with real delays. Nothing crashed. One honest
gap: I tested on Python 3.14 and 3.9 here, not on 3.12 or the browser terminal   
itself.
                                                                                 
Bugs fixed
- Silent restarts: starving or running out of time used to restart the day with  
  no explanation. Both now have their own scenes.
- Fragile game loop: deaths, day-ends and endings worked by calling deeper into  
  the code and checking counters afterwards. That's replaced by a clean main
  loop, and "play again" now actually resets everything.                         
- Unwinnable raft: in the fight branch the tribe took your stone ax, so the raft
  ending could never succeed. Now they take everything except a hidden stone     knife, and you get two actions on the beach to prepare.
- Unfair hunting: the reaction window was 0.3–0.5s, too tight for a browser terminal, and an ENTER pressed early was buffered and counted. Early presses are now detected, the window is 1.1–1.7s, and your reaction time is shown.
- Smaller fixes: checking your status no longer uses up an action, help screens no longer freeze for 10 seconds, duplicate crafting is blocked, one ending's ASCII art was misaligned, and there were many typos.
- Two bugs I introduced and fixed along the way: the sleep function called itself forever (only visible with real delays), and the insanity count went up twice per loop.

New features
- Journal: what you learn (the knife, the right way to flee, what a raft needs, the cave mural) survives each restart. It's shown when you learn it and as reminders at the moments you need it.
- Shorter repeats: scenes you've already seen get a short version on later loops.
- A consistent island: the forest fork is the same every loop, so memory beats luck. The cave's unused "map to a grove" now leads to a place to heal and eat before the volcano.
- Secret fourth ending, "Remembrance": it answers the original's hint, "Perhaps you could have regained your memory...". After the New Beginnings ending, the village elder reveals he was trapped by the watch before you, and opening the watch instead of destroying it breaks the loop. I first wrote him as your future self, then changed it so the player's gender stays undefined.
- Easier to play:
  - Typing the first few letters of an option works.
  - status, inventory, journal, help and mode work at any prompt.
  - There's a Fast text mode, and you can switch modes during play with mode.
  - Stray key presses during pauses are hidden, and story text wraps at word boundaries.
  - Narrow terminals get a smaller title.
  - Combat shows health bars and no longer needs an ENTER after every turn.
  - Status shows hunger as a number.
  - Colours can be turned off with NO_COLOR.
- Balance: the final boss has 50 HP instead of 100 so the fight doesn't drag, and shell armour needs 6 shards instead of 8.

Setting ISLAND_FAST=1 skips all delays, which is useful for testing.
```
