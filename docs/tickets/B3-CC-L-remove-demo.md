# Ticket B3-CC-L — Remove the demo mode (keep F, G and H)

## Prompt that produced this ticket

**Dec 10, 17:50:**
> I ended up not needing the demo mode at all, so I'd like to undo all demo related additions while keeping things like the title recentering.

**Context:** ticket I (the demo recordings) was mid-run at about 16:30, recording the four versions in real time, when the laptop had to be closed. Whether it finished, and whether ticket K (the demo page) or ticket J (the Directed showcase) ever ran, isn't known. This ticket finds out first.

---

## Run mode: **Auto mode** (it stops itself if anything is unclear)

**Why auto is fine:** it's mostly deleting files that only the demo created. The risky part is the shared files: `Makefile`, `site/index.html`, `site/app.js`, `site/style.css` and `docs/EVIDENCE_LOG.md`. There, the demo's lines sit next to ticket G's full-screen button and other work. Part L1 takes an inventory first and **stops and reports** if demo and non-demo changes can't be cleanly separated.

**When:** now. Use a new desktop session in the project root with the worktree toggle **off**. Close any old ticket I session first. If it's still running, tell it to stop, so nothing writes while this runs.

**Paste:** `Run ticket docs/tickets/B3-CC-L-remove-demo.md. Follow its ground rules exactly.`

(Copy this file into `docs/tickets/` first.)

---

## Ground rules

1. **No git writes** (no commit, revert, reset, checkout, restore, stash or apply). Reading git is fine: `git log`, `git show`, `git diff`, `git status`. The owner commits.
2. **Keep, untouched:**
   - ticket **F** (combat spacing): `collab-version/ui/combat_view.py` and its tests;
   - ticket **G** (full-screen button): its parts of `site/index.html`, `site/style.css` and `site/app.js`;
   - ticket **H** (title re-centering): `collab-version/main.py` and `collab-version/tests/test_title_resize.py`;
   - their `COLLAB_LOG.md` / `COMPARISON.md` lines and evidence-log entries.

   Never touch any version folder.
3. **The record stays.** Don't delete or edit existing evidence-log entries, including any about the demo, or the ticket files `docs/tickets/B3-CC-I-*`, `B3-CC-J-*` and `B3-CC-K-*`. They record work that happened. Removal is recorded with a **new** entry (L4).
4. `make check-original` → `OK` at the end. Don't deploy. Don't leave processes running.

## Part L1 — Inventory (report it before deleting anything)

1. **Processes and temp files:**
   - `ps` for any `record.py`, `check_casts.py` or game process left from ticket I. Stop any you find, by PID.
   - Find leftover temp copies from the recorder: the `tempfile.mkdtemp` dirs it made, in `$TMPDIR` / `/tmp`, identified by their contents, i.e. a copied version folder.
2. **Commits:** `git log --oneline` since `792eccd` (ticket H). For each commit, list its files. Mark it **demo-only** if every file is one of the demo paths below, **mixed** if it also has non-demo changes, or **non-demo**.
3. **Working tree:** `git status --porcelain` (tracked and untracked). Mark each entry as above.
4. **Demo paths:**
   - `tools/demo/`, `site/demo/`, `docs/demo/`, `site/vendor/asciinema-player/`, `site/demo.js`, `site/demo.css`;
   - the `demo-check` target and its `.PHONY` entry in the `Makefile`;
   - demo hunks in `site/index.html`, `site/app.js` and `site/style.css`: the Start demo button, the `#demo` section, the demo script/stylesheet tags, and the demo hooks;
   - `scratch/demo/` and `scratch/demo-venv/`.
5. **Stop and report, changing nothing,** if:
   - a **mixed** commit's demo and non-demo hunks touch the **same lines**;
   - there are uncommitted non-demo changes you can't attribute to ticket F, G or H;
   - anything else doesn't fit the categories.

   Otherwise print the inventory and carry on.

## Part L2 — Remove

1. Delete the demo-only files and folders from L1.4 that exist. That includes `scratch/demo/` and `scratch/demo-venv/` (scratch is ignored by git; this just frees space) and the leftover temp copies from L1.1.
2. **Shared files:** remove only the demo hunks. Use `git show`/`git diff` of the demo commit(s), or of the working tree, to see exactly which lines the demo added. Then edit those lines out by hand. After this, `git diff <the commit before the first demo commit> -- <file>` should show **no demo lines**, and ticket G's button and styles should still be there.
3. If nothing demo-related was ever committed, the result should be a working tree whose demo paths match `HEAD`.

## Part L3 — Checks

1. `grep -rn -i "demo" site/ Makefile tools/`. The only hits allowed are unrelated ones, e.g. the word inside existing text. List any remaining hit and why it stays.
2. `node --check site/app.js` if `node` is installed. Serve `site/` briefly and `curl` `/`, `/app.js` and `/style.css`: all return 200 and `index.html` has no demo markup. Then stop the server.
3. **Ticket G still works on paper:** `index.html` still has `#terminal-wrap` and `#fullscreen`, and `app.js` still has the full-screen functions.
4. Directed's tests still pass: `python3.12 -m unittest discover -s collab-version/tests -t collab-version`. Give the counts.
5. `make check-original` → `OK`.

## Part L4 — Record and report

1. **Append one evidence-log entry** (read only the latest entry to match the format), titled "Demo mode dropped (owner's decision)". Include:
   - "The owner decided the presentation doesn't need the demo";
   - what existed at removal time: which of tickets I, J and K had run, which files and commits existed, and whether recordings were finished;
   - what was removed;
   - that tickets I–K and any earlier demo entries are kept as the record;
   - whether the demo ever reached the live site (only if a demo commit's date is before a logged Netlify drop; otherwise "not deployed, as far as the log shows");
   - "Who did the work: Claude Code (ticket B3-CC-L); decision by Owner".
2. **Report:** the L1 inventory, what was deleted and edited, the L3 results, and the commit command. Adjust the paths to what actually changed, e.g.:
   `git add -A tools/demo site docs/demo Makefile docs/EVIDENCE_LOG.md docs/tickets/B3-CC-L-remove-demo.md && git commit -m "Remove demo mode (owner's decision)"`
   If nothing demo-related was ever committed, say so. The commit is then just the log entry and this ticket.

---

## Your checks after it runs

1. **Read the L1 inventory.** It tells you how far the demo got. If it stopped at L1.5, bring the report to a chat.
2. `git status` and `git diff --stat`: changes only in demo paths, the shared files' demo lines, `docs/EVIDENCE_LOG.md` and this ticket. **No** changes in `collab-version/`.
3. Run `make serve-site` and open http://localhost:8000:
   - there's no Start demo button;
   - Play still works and the full-screen icon still works (with `make serve-terminal` running too);
   - on Directed's title screen, going full screen re-centers the title (ticket H).

   Stop the servers.
4. Commit with the command from the report.
5. **Deploy, depending on what's live:**
   - **The demo reached Netlify:** run `make site` and drag `site/` onto the Deploys tab, so the button disappears from the live page.
   - **F and H haven't been deployed to Fly yet:** run `make deploy-terminal` (the demo never touched Fly).
   - **Neither:** nothing to deploy.
