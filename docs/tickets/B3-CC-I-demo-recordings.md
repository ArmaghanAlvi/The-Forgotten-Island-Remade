# Ticket B3-CC-I — Demo: scripted recordings of four versions (quadrant part)

## Prompt that produced this ticket

**Dec 10, 14:23:**
> Two things:
> first, in directed, the terminal screen for the title isn't centered in fullscreen mdoe, although the split screen is fine.
>
> I also want to create a demo mode. In around 3min 30sec, I want it to be able to run autonomously, and demonstrate the major differences between the 4 different modes. I will explain the premise of the game before hand, then run the demo while explaining it as it goes. I don't have time to do playthroughs, so I want to have a sort of quick way to show the evolution of the game. Is this possible?
> If so, I want there to be a demo button on the home page that I can hit to show the major differences and evolution, maybe even side by side (like four quadrants of the screen running the same game or something like that.) or in sequences, from least AI to most AI, or etc.

**Claude (chat) then asked four questions:** recorded vs live, layout, order, captions. The owner answered only the last one, with this design (Dec 10, ~15:25):
> Here's the thing:
> I want to do it like the test demos that claude code made for me during my work on the directed/collab version when I was testing things.
> I will be projecting onto a big screen, so I can have it split into 4 quadrants.
>
> Here's how I want it to go:
> I start on the main page, and do a verbal intro.
> Then I hit a "start demo" button that will be on the project's main page.
> It will show the 4 versions on the screen. It will then have autonomous, scripted playthroughs broken by me hitting enter. Here's what I mean
>
> * All show title screen. I hit enter, and it shows them progressing through the first text portion, autonomously.
> * I hit enter, and all four choose to rest, and it shows how it looks for all.
> * I hit enter, and it shows all four going through the sequence of collecting resources and crafting a wooden spear.
> * Once all four finish, I hit enter, and it shows all four going through a scripted fishing sequence.
> * Once all four finish, I hit enter and it shows all four autonomously go through to the beach forest choice and choose forest, and then they all autonomously go to and play through a scripted fighting sequence against a bear.
> * I hit enter again, and it switches to a full screen version of the directed version and lets me show off different visual features, hitting enter between each one. For example, I hit enter, it cycles through each artwork background with a 3 second pause. I hit enter, and it shows the effects of insanity with corrupted text and the blotches. I hit enter, and it shows a day restart sequence. If there are any more visual things I've forgotten, mention them
> * Then I hit enter again, it ends the demo and returns me to the start page.

**Assumptions Claude (chat) made for the unanswered questions** (the owner can override them in the facts block):
- **Recorded playback**, not live games. One Enter has to advance four terminals at once, and a key can only reach one live terminal frame, so live play would need a server-side coordinator. Recording also gives exact timing and works offline.
- **Quadrant order follows the home page** (more human control → more AI control), read left to right, top to bottom: Original, Repaired / Directed, Autonomous.
- **On-screen text:** version names, plus one line saying it's a recorded demo with scripted inputs.

The demo is split into three tickets: **I** (this one: recorder plus the four quadrant recordings), **J** (the full-screen Directed showcase) and **K** (the demo page and the Start demo button). They share the file contract in Part I3.

---

## Run mode: **Plan mode first, then auto**

**Why plan first:** Claude Code has to explore each version (including the run you choose, which you haven't seen in detail), work out the inputs for every segment, and pick seeds. Which run appears, how the waits are shortened, and what to do where a version can't do a segment are framing choices. Bring the plan to a chat, send back revisions, then switch to auto mode.

**When:** after tickets F and H are committed, so the recordings show Directed as it will be deployed. Use a new desktop session in the project root with the worktree toggle **off**.

---

## Before running: fill in the facts

```text
Run ticket docs/tickets/B3-CC-I-demo-recordings.md (plan mode). Follow its ground rules exactly. Facts:
- Autonomous run in the fourth quadrant: <A / B / C / "show me all three's feasibility in the plan and I'll pick">
- Screen I'll project on: <e.g. 1920×1080 / unknown>
- Assumptions: <keep all three / change: …>
- Anything odd: <none>
```

---

## Ground rules

1. **No git writes.** The owner commits.
2. **Never modify any version folder** (`original-version/`, `bugfix-version/`, `claude-version/`, `collab-version/`). Run versions only from **temp copies**, the way `tools/route_bot.py` does: copy the whole folder, run the entry file there, delete the copy afterwards.
3. New files go only under `tools/demo/` (the recorder and scenarios), `site/demo/` (recordings and `demo.json`) and `docs/demo/` (the script record). Also append to `docs/EVIDENCE_LOG.md` and add `demo-check` to the `Makefile` (Part I5). Nothing else changes.
4. **Honesty rules for the recordings:**
   - Same inputs for every version wherever the game allows it. Where a version needs different inputs (other prompts or menus), use the closest equivalent and record the difference in `DEMO_SCRIPT.md`.
   - Seeds are chosen **only** so the scripted events happen: enough sticks, a fish bite, a bear in the forest. **Never** to pick a fight's outcome or make one version look better. Record each seed and what it guarantees.
   - The output bytes are never edited. The only things added are markers. Shortened waits follow **one rule for all four versions**, and `demo.json` says so.
   - If a version can't do a segment at all (no crafting, no fishing, a crash), record what that version actually does with the same inputs, and say so in `DEMO_SCRIPT.md`. A crash is a result, not something to work around.
5. Run versions with `python3.12`, `TERM=xterm-256color` and `-W ignore::SyntaxWarning`, as the server does. Directed gets its terminal UI (no `FI_UI`), so it needs a real pty.
6. The recorder must work with the standard library only, or with dev-only packages installed in a **venv under `scratch/`**. Nothing global. The plan says which.
7. `make check-original` → `OK`. Don't deploy, and don't leave processes running.

## What the plan must show

1. **Feasibility table:** versions × segments (title, intro, rest, craft, fish, bear). Each cell gives the prompt text the recorder waits for, the inputs it sends, and anything that differs from the owner's description. If the facts say "show me", include all three runs.
2. **Seeds** per version and what each one guarantees.
3. **How waits are shortened:** in the recording (e.g. the wrapper scales `time.sleep`) or at playback (the player's `idleTimeLimit`), the one rule for all four, and the expected length of each segment per version. Target per segment, **for the longest of the four**: title ≤ 8 s, intro ≤ 35 s, rest ≤ 12 s, craft ≤ 30 s, fish ≤ 20 s, bear ≤ 40 s. That's about 2 min 25 s, leaving about 1 min for ticket J's showcase within roughly 3 min 30 s.
4. **How the recorder reads the screen** for Directed's terminal UI, e.g. to press Enter when the fish's letter appears. Options are stripped raw output, or a dev-only terminal emulator such as `pyte` in a `scratch/` venv.
5. **Terminal size:** default **140×40** for all four. It fits Original's ~135-column title art and Directed's 120×34 minimum, and it's close to a 16:9 quadrant.
6. **Typing style:** typed commands appear character by character (about 60–80 ms per character). For Directed, the menu choice is moved to or pressed so the highlight is visible for a moment.
7. Any conflict between the owner's description and what a game allows, with a proposed handling.

## Part I1 — Explore (temp copies only)

For each version in the quadrants, find the path from the title to each segment: the mode prompt, the first story choice, where "rest" is offered (the between-events action menu, or staying on the beach, whichever comes first), "manage resources" → collect → craft, "hunt" → fish and the timed throw, the beach/forest choice, and forest encounters (bear). Use code reading plus short scripted runs.

## Part I2 — The recorder (`tools/demo/record.py`)

- Runs one version in a pty at a given size, with a seeding wrapper like `route_bot`'s. It must **not** turn `time.sleep` into a no-op; at most it scales it, if that's the plan's rule.
- Follows a **scenario file** (`tools/demo/scenarios/<id>.json`): a list of steps such as `{"wait_for": "<regex>"}`, `{"type": "auto"}` (visible typing), `{"keys": ["2"]}`, `{"enter": true}`, `{"pause": 0.8}`, `{"marker": "rest"}`.
- Writes **asciicast v2** (`.cast`): a header with `width`, `height` and `env.TERM`, `"o"` output events with timestamps, and `"m"` marker events.
- Exits with an error if a `wait_for` times out, so a broken scenario never produces a silently wrong recording.
- Usage: `python3 tools/demo/record.py --dir <version folder> --scenario tools/demo/scenarios/<id>.json --seed N --size 140x40 --out site/demo/casts/<id>.cast`.

## Part I3 — Contract with tickets J and K

- **Recordings:** `site/demo/casts/<id>.cast` for the four quadrant versions.
- **Markers:** each quadrant recording has **exactly six markers, in this order**: `title`, `intro`, `rest`, `craft`, `fish`, `bear`. A marker goes at the moment its segment's last important line is on screen, after a short beat (about 1 s) so the result is visible.
  - `title`: the whole title screen is up, waiting at the mode prompt.
  - `intro`: the first choice after the opening text.
  - `rest`: the rest's result is shown.
  - `craft`: "You crafted a Wooden Spear!", or the version's equivalent.
  - `fish`: the catch result.
  - `bear`: the fight's last result line (win, death or flee).
  - The recording may end a second or two after `bear`.
- **`site/demo/demo.json`** (ticket J adds `showcase`; ticket K reads the whole file):

```json
{
  "note": "Recorded demo with scripted inputs. Waits shortened the same way for every version.",
  "idleTimeLimit": 1.5,
  "size": [140, 40],
  "quadrants": [
    {"id": "original", "label": "Original", "cast": "casts/original.cast"},
    {"id": "bugfix", "label": "Repaired", "cast": "casts/bugfix.cast"},
    {"id": "collab", "label": "Directed", "cast": "casts/collab.cast"},
    {"id": "vA", "label": "Autonomous (Run A)", "cast": "casts/vA.cast"}
  ],
  "markers": ["title", "intro", "rest", "craft", "fish", "bear"]
}
```

Fill `idleTimeLimit` (or `null`), the size and the run as the plan decided. Labels come from `site/versions.json`. The run label names which of the three it is.

## Part I4 — Record

Record the four versions. Re-record until every `wait_for` passes and the markers are all present, without changing seeds to change outcomes (rule 4).

## Part I5 — Checks

1. **`tools/demo/check_casts.py`** checks each recording:
   - it parses as asciicast v2;
   - its size matches `demo.json`;
   - it has the six markers in order;
   - it reports each segment's duration, raw and after `idleTimeLimit`, and the total.
   - Add a `make demo-check` target that runs it.
2. **Final screen of each segment:** if the plan uses a terminal emulator, save each segment's final screen as text to `docs/demo/screens/<id>-<marker>.txt` so the owner can read what each quadrant shows without the page. If not, say so.

## Part I6 — Record it and report

1. **`docs/demo/DEMO_SCRIPT.md`:** per segment, the inputs sent to each version, the seed, what happened in each version (facts only, no ranking), the durations, and every place where the inputs differ from the owner's description.
2. **`docs/EVIDENCE_LOG.md`:** an entry "Demo recordings (quadrant part)". Include:
   - the owner's design, and the three assumptions and whether the owner kept them;
   - the recorder's method and the honesty rules;
   - the seeds and the run shown;
   - "Who did the work: Claude Code (ticket B3-CC-I); design by Owner; assumptions and ticket by Claude (chat)";
   - the fact that this is a new framing layer: Claude Code chose the inputs within the owner's segment list.
3. **Report:** files created, the `check_casts` output, the total quadrant time, and anything that differed from the plan. Then:
   `git add tools/demo site/demo docs/demo Makefile docs/EVIDENCE_LOG.md docs/tickets/B3-CC-I-demo-recordings.md && git commit -m "Demo: scripted recordings of four versions"`

---

## Your checks after it runs

1. `git diff --stat` and `git status`: new files only under `tools/demo/`, `site/demo/`, `docs/demo/`, plus the `Makefile` and evidence log. **No version folder** is touched.
2. `make demo-check`: six markers per recording, and a total of roughly 2:00–2:30.
   - **Much longer:** bring the durations to a chat. The fix is a lower `idleTimeLimit` or shorter scenarios, not faster game code.
3. Read `docs/demo/DEMO_SCRIPT.md`. Every difference from your description should be listed, and you should agree with how each one is handled.
4. If `docs/demo/screens/` exists, skim the `bear` screens. They show what each version ends on.
5. To watch the recordings, run ticket K (the page). This ticket doesn't make a viewer.
