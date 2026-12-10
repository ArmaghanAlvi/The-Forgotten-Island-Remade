# Ticket B3-CC-J — Demo: full-screen Directed showcase recording

## Prompt that produced this ticket

The owner's Dec 10 demo request and design are quoted in full in `B3-CC-I-demo-recordings.md`. The part this ticket covers:
> * I hit enter again, and it switches to a full screen version of the directed version and lets me show off different visual features, hitting enter between each one. For example, I hit enter, it cycles through each artwork background with a 3 second pause. I hit enter, and it shows the effects of insanity with corrupted text and the blotches. I hit enter, and it shows a day restart sequence. If there are any more visual things I've forgotten, mention them
> * Then I hit enter again, it ends the demo and returns me to the start page.

The extra features in the facts block are the ones Claude (chat) found in `docs/ux-overhaul/CHANGES.md` in answer to "mention them".

---

## Run mode: **Plan mode first, then auto**

**Why plan first:** most of these effects only happen deep in a real game (low sanity needs several deaths; the midnight sequence needs a full day). So the showcase is either a long scripted game or a script that sets the game state directly and calls Directed's own drawing code. That choice, and how each effect is staged, should be reviewed first.

**When:** after ticket I is committed. It reuses I's recorder and `demo.json`. Use a new desktop session in the project root with the worktree toggle **off**.

---

## Before running: fill in the facts

```text
Run ticket docs/tickets/B3-CC-J-directed-showcase.md (plan mode). Follow its ground rules exactly. Facts:
- Features, in this order (delete any you don't want; reorder freely):
  1. art      — every scene background, 3 s each
  2. insanity — garbled story lines and the dark blotches
  3. restart  — the day restart: <midnight version (the picture cracks, the watch runs back 12:00 AM → 6:00 AM, the date) / death version (fade to black, "You remember dying" in italics) / both>
  4. hunting  — the hunting reaction game with a land animal (the quadrants only show fishing)  [optional]
  5. boss     — the Guardian Beast fight: its HP bar and stance change color as it's hurt  [optional]
  6. streak   — an enemy's streak (▲ in the stats box) and a sanity "miss" in combat  [optional]
  7. ui       — inventory panel (i), a greyed-out choice with its hover reason, the stat flashes  [optional]
  8. ending   — an ending: the screen fades, the picture hides, and the ending art takes the whole screen  [optional]
- Time budget for the whole showcase: <about 60–75 s>
- Size: <160x45 (default) / other>
- Anything odd: <none>
```

---

## Ground rules

1. **No git writes.** The owner commits.
2. **Never modify `collab-version/`** or any other version folder. The showcase code lives in `tools/demo/`. It may import Directed's modules from a **temp copy** of `collab-version/` (put it first on `sys.path`), the way Directed's own `tools/demo_*.py` import them.
3. Change only these: new files under `tools/demo/`, the new recording `site/demo/casts/collab-showcase.cast`, the `showcase` key in `site/demo/demo.json`, a new section in `docs/demo/DEMO_SCRIPT.md`, and an append to `docs/EVIDENCE_LOG.md`.
4. **Use Directed's own code for everything on screen:** its renderer, art, panes, combat and hunt views, fades, blotches and garble functions. Don't redraw or imitate any effect in the showcase script. If an effect can't be reached through Directed's code without changing that code, leave it out and say so.
5. **Labeling:** if the plan sets game state directly instead of reaching it by play, `demo.json`'s `showcase.note` must say so (e.g. "Directed's own drawing code, with the game state set by a script").
6. Use `python3.12` and the I recorder's terminal setup. `make check-original` → `OK`. Don't deploy, and don't leave processes running.

## What the plan must show

1. **For each feature in the facts:** how it's reached (scripted play with a seed, or state set directly), which Directed functions draw it, its expected length, and what's on screen when it ends.
2. **The driver:**
   - Either a scripted game through I's recorder and scenario format, or a showcase script (e.g. `tools/demo/showcase_collab.py`) that runs inside the recorder's pty.
   - Whether one recording with markers works for all features, or whether a feature needs a fresh process. The marker contract needs **one recording**.
   - Look at Directed's `tools/demo_*.py` (combat, hunt, panes, menus, engine) for setups to reuse.
3. **The art segment:** the order of the scenes (`art.scenes.SCENES` order unless there's a reason not to), and what the story pane shows meanwhile. The default is the scene's name only, e.g. "beach", which is a fact rather than a caption.
4. **The total length** against the facts' budget, and what to cut if it's over.

## Part J1 — Build and record

- **Size:** the facts' size (default **160×45**, a 16:9 shape at full screen).
- **Markers, in this order:** `ready` (the first screen is up, before any feature), then **one marker per feature at its end**, named as in the facts (`art`, `insanity`, `restart`, …). The recording ends shortly after the last marker.
- **Art:** each scene stays on screen 3 s, as the owner asked. The art segment's wall time is about 3 s × the number of scenes, plus transitions.
- **Shortened waits:** the same `idleTimeLimit` as the quadrants, unless that would shorten the 3-second art holds. In that case, set `showcase.idleTimeLimit` to `null` and keep the waits inside the recording short instead. Say which in the plan.

## Part J2 — Contract additions

Add to `site/demo/demo.json`:

```json
"showcase": {
  "id": "collab-showcase",
  "label": "Directed",
  "cast": "casts/collab-showcase.cast",
  "size": [160, 45],
  "idleTimeLimit": null,
  "markers": ["ready", "art", "insanity", "restart"],
  "note": "Directed's own drawing code, with the game state set by a script."
}
```

The markers list is the facts' features in order. Fill the rest as decided.

## Part J3 — Checks, record, report

1. Extend `tools/demo/check_casts.py` (`make demo-check`) to check the showcase too: size, markers in order and per-segment durations.
2. If I's terminal emulator is available, save each showcase segment's final screen to `docs/demo/screens/collab-showcase-<marker>.txt`.
3. **`DEMO_SCRIPT.md`:** add a "Showcase" section. Per feature: how it's reached, which Directed functions draw it, its length, and anything left out and why.
4. **`EVIDENCE_LOG.md`:** an entry "Demo recordings (Directed showcase)". Include the features chosen (by the owner; the optional ones were suggested by Claude (chat)), the method, the label, and "Who did the work: Claude Code (ticket B3-CC-J)".
5. **Report:** files, the check output, the showcase length, the quadrant + showcase total, and:
   `git add tools/demo site/demo docs/demo docs/EVIDENCE_LOG.md docs/tickets/B3-CC-J-directed-showcase.md && git commit -m "Demo: Directed showcase recording"`

---

## Your checks after it runs

1. `git status`: `collab-version/` is untouched.
2. `make demo-check`: the showcase markers match your facts, and quadrants + showcase are about 3:30 or less.
3. Watch it on the demo page (ticket K, or reload the page if K is already in). Check each feature looks the way it does in the real game.
   - **Something looks different from the game:** don't commit; bring it to a chat. The rule is that the showcase uses Directed's own drawing code.
