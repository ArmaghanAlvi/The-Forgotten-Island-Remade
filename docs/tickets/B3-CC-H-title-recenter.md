# Ticket B3-CC-H — Directed: re-center the title screen when the window is resized

## Prompt that produced this ticket

**Dec 10, 14:23** (first part; the demo request in the same message is quoted in full in `B3-CC-I-demo-recordings.md`):
> Two things:
> first, in directed, the terminal screen for the title isn't centered in fullscreen mdoe, although the split screen is fine.

---

## Run mode: **Auto mode**

**Why auto is fine:** one function's behavior in `main.py`, with the cause known (below) and a pty check that shows whether it worked.

**When:** after ticket F is committed. Run it **before ticket I** so the demo recordings use the final title screen. Use a new desktop session in the project root with the worktree toggle **off**.

**Paste:** `Run ticket docs/tickets/B3-CC-H-title-recenter.md. Follow its ground rules exactly.`

---

## Cause (from snapshot-06)

`collab-version/main.py`'s `title_screen()` measures the terminal width once (`terminal_cols()`), prints `title_lines(cols)` once, then waits in `input()`. Nothing redraws it afterwards, so going full screen on the title leaves it centered for the old, narrower width. The split screen is fine because `ui.tui` redraws on every resize.

**Workaround until this ships:** press Restart while in full screen (ticket G keeps you in full screen). The new game starts at the full-screen size.

## Ground rules

1. **No git writes.** The owner commits.
2. Change only:
   - `collab-version/main.py`: the title-screen code only;
   - a new test file `collab-version/tests/test_title_resize.py`;
   - `docs/collab/COLLAB_LOG.md`: add a row to the `## Changes after wrap-up` section (create the section as ticket F describes if it isn't there yet);
   - `docs/COMPARISON.md`: append one line at the end;
   - `docs/EVIDENCE_LOG.md`: append only.
3. Don't change the title art, its wording or `title_lines()`'s layout rules. Don't touch `ui/`, the plain UI, the game flow, or anything outside `collab-version/` except the three docs.
4. Use `python3.12`. Run the full test suite. `make check-original` → `OK`. Don't deploy, and don't leave processes running.

## Part H1 — Redraw on resize while the title is up

1. While `title_screen()` is running (the mode prompt, any "Invalid input" retry, and the "press Enter to start" prompt), install a `SIGWINCH` handler. On a resize it should:
   - clear the screen with an escape sequence written to `sys.stdout`, not `os.system`, since it runs inside a signal handler;
   - reprint `title_lines(new_cols)`;
   - reprint the prompt that is currently waiting, centered for the new width, exactly as `centered_prompt()` / `center_line()` draw it now;
   - flush.

   Track which prompt is waiting (mode or start) so the handler knows what to reprint.
2. `safe_input()` should measure the width on each attempt, not once, so a retry after a resize is centered too.
3. Restore the previous `SIGWINCH` handler when `title_screen()` returns or raises (`try`/`finally`), so the terminal UI's own resize handling starts clean. If `signal.SIGWINCH` doesn't exist (non-Unix), skip all of this.
4. Known, acceptable limitation: anything the player had typed but not submitted at the moment of the resize stays in the input buffer but isn't shown again. Pressing Enter still submits it. Mention it in a comment.
5. Update the module docstring's title-screen sentence to mention the redraw.

## Part H2 — Tests and a pty check

1. **`tests/test_title_resize.py`:** call the redraw function directly with a patched `terminal_cols()` and a captured `stdout`. Check:
   - the output starts with the clear sequence;
   - it contains `title_lines(160)` for a width of 160 and the waiting prompt centered for 160;
   - the previous handler is restored after `title_screen()` returns. Drive `title_screen()` with patched `input`.
2. **pty check:**
   - Run `main.py` from a temp copy of `collab-version/` in a pty at 120×34. Wait for the mode prompt, then set the pty to 180×50 (`TIOCSWINSZ`) and send `SIGWINCH` to the child.
   - Confirm the screen is redrawn and the first art line's left padding matches `title_lines(180)`.
   - Then answer `auto`, press Enter, and confirm the split screen still appears with no traceback.
   - Stop the child.
3. Full suite: `python3.12 -m unittest discover -s collab-version/tests -t collab-version`. Report the counts.

## Part H3 — Record it

- **`COLLAB_LOG.md`, `## Changes after wrap-up`:** one row: Proposed by "Owner", decision "accept", reason: the owner's sentence quoted above (shortened if needed), files changed.
- **`COMPARISON.md`:** append "Note (Dec 10, after this table was written): Directed's title screen now redraws on resize (ticket B3-CC-H)."
- **`EVIDENCE_LOG.md`:** an entry "Directed: title screen re-centers on resize (after wrap-up)" with the cause, the fix, the pty check result and the test counts. Use "Who did the work: Claude Code (ticket B3-CC-H); request by Owner". Say it's live after `make deploy-terminal`.

## Part H4 — Report

Files changed, the pty check result, the test counts, `make check-original`, and:
`git add collab-version/main.py collab-version/tests/test_title_resize.py docs/collab/COLLAB_LOG.md docs/COMPARISON.md docs/EVIDENCE_LOG.md docs/tickets/B3-CC-H-title-recenter.md && git commit -m "Directed: re-center title screen on resize"`

---

## Your checks after it runs

1. `git diff --stat`: only the files in ground rule 2.
2. Run `make serve-terminal` and `make serve-site`, open http://localhost:8000 and play Directed. On the title screen, click the full-screen icon.
   - **Title re-centers:** good. Type `auto` and press Enter. The next prompt and the split screen should also be fine.
   - **Title stays left of center:** the resize isn't reaching the title. Note whether Restart in full screen centers it, and bring the report to a chat.
3. Stop the servers, commit, then run `make deploy-terminal` (Fly). This can share one deploy with ticket F.
