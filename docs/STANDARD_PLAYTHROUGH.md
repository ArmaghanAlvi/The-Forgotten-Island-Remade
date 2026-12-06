# Standard Playthrough (D15)

Every version gets the same three routes. Inputs in `code` are typed exactly.
"Enter" means press Enter at an (ENTER) / "Hit enter" prompt.
Routes are written against the ORIGINAL; later versions may diverge. When a prompt
doesn't exist, note it and do the closest equivalent.

## Rules for random parts
- **Combat:** `attack` every turn. If your HP is ≤ 8, `heal` instead. Never `run`
  (running from the final boss is a known exploit in the original; see the inventory).
- **Left/right path:** always `left`. If it was wrong, fight (combat rule), then `left` again.
- **Death mid-route:** note where and why, then replay the new day from Event 1
  with the same inputs until you're back on the route.
- **Insanity Ending:** every day restart raises insanity, and the 5th restart triggers the
  Insanity Ending instead of a normal new day. If it appears, record it as the run's outcome
  ("Insanity Ending after N deaths"), choose `quit`, and stop. The fixed inputs don't work
  on the day after it (crafting says "You no longer have a need to craft"). Start a fresh
  run if you still need the route's own ending.
- **Hunt:** press Enter at a normal reaction speed when "Hit enter to shoot!" appears.
  Two hunts happen in the shared opening and a third in Route A; record each result.

## Shared opening (all routes)
1. Mode prompt: Route A `auto` · Routes B and C `manual`. Then Enter to start.
2. Intro: Enter at each prompt (manual) or wait (auto).
3. Event 1, three actions:
   - `manage resources` → `collect` → `sticks` → `stone` → `collect` → `sticks` → `stone`
   - `manage resources` → `collect` → `sticks` → `vines` → `craft` → `stone spear`
   - `manage resources` → `craft` → `bow` → `craft` → `stone knife`
   - Enter at "Hit enter to continue"
   (End state: Stone Spear (4 dmg), Bow, Stone Knife.)
4. Event 2: `beach` → action `hunt` → `hunt` → shoot (hunt #1) →
   `beach` → `hunt` → `hunt` → shoot (hunt #2) → then `forest`.
5. Forest fight: combat rule.
6. Event 3: path rule (`left`), then action `status` (record what it shows), then Enter.
7. `investigate` (Route C: `run` instead; see below).

## Route A — talk → New Beginnings ending (auto mode)
8. `talk` → Enter through the village → `village` (receive Magic Tunic + Magic Spear).
9. Mysterious-forest fight: combat rule.
10. Cave/forest prompt: `cave`. Then Enter at each "Inspect more closely" (4 times).
11. Action: `hunt` → `hunt` → shoot (hunt #3). Enter.
12. Volcano boss: combat rule.
13. Ending art + "1/3 endings". Prompt: `continue` → watch the restart text
    (the day restart wipes your inventory) → close the terminal at the first action prompt.

## Route B — fight (manual mode)
8. `fight` → Enter through the capture scene.
   **Original expected result:** crash with a Python traceback ending in
   `TypeError: ... storyLine() missing 1 required positional argument: 'delay'`.
   Record exactly what the terminal shows and what happens after (does the
   process exit? what does the page show?).
   If a version does NOT crash: continue with straight/right/left = `right`, then
   action `status`, and record the ending reached.

## Route C — run → death → day restart (manual mode)
7. `run` → Enter through the death text.
8. Day-restart text: check the word "remember" is in *italics*. The italic text belongs
   to the restart after your **first** death, whichever death that is: if you died earlier
   in the route (e.g. in the forest fight), check it on that restart instead, record that,
   then carry on with the route as usual.
9. At the first action prompt: `asdf` (expect "Invalid input"), then `help`
   (expect the help text and a 10 s pause), then `status`.
10. Close the browser tab / terminal while the game is waiting for input.

## What to record for every run
Copy this block into `docs/evidence/playthroughs/<version>-<where>-<route>.md`:

```
Version: original | Where: local terminal / browser (local) / browser (deployed)
Date: | Python: | Browser + OS:
Route: A / B / C | Mode: auto / manual | Outcome:
Hunts: #1 ___ #2 ___ #3 ___ (Route A only)  (hit / too early / got away)
Screen clears work? | "remember" in italics? | Underline row renders? |
Widest art wraps? | Traceback visible (Route B)? | What happens when the game exits? |
Pacing compared with local / Replit:
Anything surprising:
```
