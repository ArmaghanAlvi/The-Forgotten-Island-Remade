# Ticket B3-CC-F — Directed: keep the combat box's top part at normal spacing

## Prompt that produced this ticket

**Dec 10, 13:48 (with a screenshot of a fox fight in Directed at about 140×40):**
> I've already pretty much finished and deployed, but there are two small changes I want to make:
> First, this is what it looks like in the fight screen. I don't want the top portion of the combat screen to be squashed when its dealing with size issues. I'd much rather the buttons be pressed down closer together, and the top part with the icons and health have normal spacing.
>
> Also, I want there to be a small fullscreen icon in the bottom right of the terminal, allowing you to fill the screen with it. You can then hit the icon again to return to the normal screen showing the other info on the page.

**Dec 10, 13:49:** `snapshot-06.zip` attached "for reference".

The second change (the fullscreen icon) is ticket B3-CC-G.

---

## Run mode: **Auto mode**

**Why auto is fine:** this ticket spells out the rules and the expected layout for each box height. The change is one pure function (`compute_layout`) plus its tests. Nothing gets deployed.

**When:** any time. If you run it in the same sitting as ticket G, run them **one after the other, not in parallel**, because both append to `docs/EVIDENCE_LOG.md`. Use a new desktop session in the project root with the worktree toggle **off**.

---

## Before running: fill in the facts

```text
Run ticket docs/tickets/B3-CC-F-combat-spacing.md. Follow its ground rules exactly. Facts:
- Run may become a one-row button to keep the top part at full spacing on the smallest boxes: <yes (recommended) / no>
- Anything odd: <none>
```

---

## What's wrong now (from snapshot-06)

`ui/combat_view.compute_layout` splits the box's height in this order:
1. the help line;
2. the buttons, with up to three one-row gaps (between the grid rows, before Run, and after Run);
3. whatever is left goes to the arena.

The arena only gets its normal layout when it has at least 6 rows: the "You"/enemy name row, the HP bars, a blank row, the `@`/enemy symbols, and the ground. Below 6 rows the bars sit directly on the symbols and the names disappear. The button gaps are taken before the arena reaches 6, so mid-sized boxes get squashed:

| Window | Box | Arena rows now | Names row | Button gaps now (grid / before Run / after Run) |
|---|---|---|---|---|
| 120×34 | 46×16 | 4 | no | 0 / 0 / 0 |
| 130×38 | 46×18 | 4 | no | 1 / 1 / 0 |
| 140×40 (the screenshot) | 46×19 | 4 | no | 1 / 1 / 1 |
| 150×42 | 47×20 | 5 | no | 1 / 1 / 1 |
| 160×45 | 51×22 | 7 | yes | 1 / 1 / 1 |

## Ground rules

1. **No git writes.** The owner commits.
2. Never touch `original-version/`, `bugfix-version/`, `claude-version/`, `site/`, `server/`, `tools/`, `CLAUDE.md` or `.claude/`.
3. Change only these files:
   - `collab-version/ui/combat_view.py`: `compute_layout`, a new constant, and the docstrings that describe the layout.
   - `collab-version/tests/test_combat_view.py`.
   - Another test file **only** if an assertion in it encodes the old priority (arena squashed before the gaps go). Report each such assertion, old → new.
   - `docs/EVIDENCE_LOG.md`: append only.
   - `docs/collab/COLLAB_LOG.md`: append one new section at the end and nothing else.
   - `docs/COMPARISON.md`: append one note at the end and nothing else.
4. Don't change the drawing code, the button widths, the help text, the arena's left/right positions, or anything outside the combat box.
5. Use `python3.12`. `make check-original` → `OK` at the end. Don't deploy, and don't leave processes running.

## Part F1 — Record the old layouts first

Before editing anything, save `compute_layout`'s current output in `scratch/` for:
- every box `Rect(10, 5, 46, h)` with `h` from 14 to 30 and `tip_lines` 1, 2 and 3;
- the overlays of `Layout(c, r)` for (120, 34), (130, 38), (140, 40), (150, 42), (160, 45), (200, 50) and (240, 70), using `layout_for`.

You'll need these for F3's "unchanged when roomy" test and for the report's before/after table.

## Part F2 — New priority in `compute_layout`

Add `ARENA_FULL = 6` next to `ARENA_MIN`, with a comment naming its rows: one blank row, names, bars, a blank row, symbols, ground.

New order for filling the rows above the help line (`avail` is computed as now):
1. The 2×2 grid, which is always 3 rows per button row.
2. The arena, up to `ARENA_FULL`.
3. Run at full height (3 rows). **If the facts say yes**, Run goes to one row (`COMPACT_RUN_H`) whenever full height would push the arena below `ARENA_FULL`: `run_h = BUTTON_H if avail >= 3 * BUTTON_H + ARENA_FULL else COMPACT_RUN_H`. **If no**, keep today's rule for `run_h`.
4. The gaps, from `spare = max(0, avail - need - ARENA_FULL)`, in this order: between the grid rows, then before Run, then after Run.
5. Anything left over is handled as today: `arena_h = max(1, min(avail - buttons_h, max(ARENA_FULL, avail // 2)))`, and the buttons stay centered in the rows between the arena and the help line.

Leave the arena row placement (`roomy`, `lift`, `label_y`) exactly as it is. With 6 or more arena rows it already gives the normal spacing.

**Expected result, with one help line (box width 46):**

| Box height | Arena rows | Names row | Run height (facts = yes) | Gaps (grid / before Run / after Run) |
|---|---|---|---|---|
| 16 | 6 | yes | 1 | 0 / 0 / 0 |
| 17 | 6 | yes | 1 | 1 / 0 / 0 |
| 18 | 6 | yes | 3 | 0 / 0 / 0 |
| 19 | 6 | yes | 3 | 1 / 0 / 0 |
| 20 | 6 | yes | 3 | 1 / 1 / 0 |
| 21 | 6 | yes | 3 | 1 / 1 / 1 |
| 22 | 7 | yes | 3 | 1 / 1 / 1 |
| 23 and up | same as today | yes | 3 | 1 / 1 / 1 |

If the facts say **no**: height 16 gives arena 4 (no names row) and Run 3 rows; height 17 gives arena 5 and Run 3 rows, with no gaps. From 18 up it's the same as the table.

When even the compact layout doesn't fit (2–3 help lines on a 16-row box), the arena shrinks below 6 as it does today. That's expected.

Update the module docstring's layout sentence ("When the box is too short for that (the 46x16 minimum), Run becomes a one-row button") and `compute_layout`'s docstring so they describe the new order.

## Part F3 — Tests (`tests/test_combat_view.py`)

1. In `TestLayout.check`, allow Run's height to be `BUTTON_H` or `COMPACT_RUN_H`. The grid buttons stay at 3.
2. Add a test of the table above: for `h` 16–22, `compute_layout(Rect(10, 5, 46, h), 1)` gives the arena height, the names row (`label_y` not None), Run's height and the three gaps shown. Use the "yes" or "no" table, whichever the facts say.
3. Add a test that for every `h` from 16 to 30 with one help line, `arena.h >= ARENA_FULL`, `label_y` is not None, and `bar_y == symbol_y - 2`.
4. Add a test that layouts which already had 6 or more arena rows before this change are unchanged. Compare against the F1 records for the overlays of (200, 50) and (240, 70), and for any F1 box whose old arena was 6 or more.
5. Run the whole suite: `python3.12 -m unittest discover -s collab-version/tests -t collab-version`. Report the counts. Before this ticket it was 586 run, 586 passed.

## Part F4 — Record it

1. **`docs/collab/COLLAB_LOG.md`:** append at the end:
   - a section `## Changes after wrap-up`;
   - one line: "Made after the Collab record was closed (ticket B3-CC-E v2). Not counted in the Summary above or in the site's labor numbers.";
   - a small table with the same columns as the Changes table. One row for the owner's request: Proposed by "Owner", decision "accept", reason a short quote of the owner's words (the "buttons pressed down closer together" sentence), and the files changed. If the facts say yes, add a second row for "Run becomes one row on the smallest boxes", proposed by "Claude (chat)" (this ticket) and accepted by the owner in the facts.
2. **`docs/COMPARISON.md`:** append one line at the end: "Note (Dec 10, after this table was written): Directed's combat box layout changed (ticket B3-CC-F). Directed's line and test counts above are from before that change."
3. **`docs/EVIDENCE_LOG.md`:** append an entry in the file's format (read only the latest entry to match it), titled "Directed: combat box keeps its top part at normal spacing (after wrap-up)". Include the before/after table for the seven windows in F1, the test counts, and the facts answer. Use "Who did the work: Claude Code (ticket B3-CC-F); request and decision by Owner". Say that it isn't live until `make deploy-terminal`.

## Part F5 — Report

- the files changed and the before/after table for the seven windows (arena rows, names row, Run height, gaps);
- any assertion changed outside `test_combat_view.py`, old → new;
- the test counts and `make check-original`;
- the commit command:
  `git add collab-version/ui/combat_view.py collab-version/tests docs/collab/COLLAB_LOG.md docs/COMPARISON.md docs/EVIDENCE_LOG.md docs/tickets/B3-CC-F-combat-spacing.md && git commit -m "Directed: keep combat box top part at normal spacing"`

---

## Your checks after it runs

1. **`git diff --stat`:** only the files in ground rule 3 are listed. If anything else is, don't commit; bring the report to a chat.
2. **See it**, from inside `collab-version/`: run `python3.12 tools/demo_combat.py` in a Terminal window sized to about 140×40 (the screenshot's size), then shrink it to about 120×34.
   - **Expected:** the names row ("You" / "Fox"), then the bars, a blank row and the symbols, at every size. The buttons sit closer together and the help line follows Run more closely. At 120×34 Run is a one-row button if you said yes.
   - **Bars still sit directly on the symbols at 140×40:** the demo may build its box differently from the game. Check in the game instead (next step) before reporting it.
3. **In the game, locally:** `make serve-terminal`, open http://localhost:7681/?arg=collab, and walk into the forest until a fight starts. Stop the server with Ctrl-C when done.
4. Commit with the command from the report. The change goes live only after `make deploy-terminal`. Netlify isn't affected.
