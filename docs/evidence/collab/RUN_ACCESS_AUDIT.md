# Run-file access audit (D43 under D50)

Done by Claude Code at wrap-up (ticket B3-CC-E v2), Dec 10, 2026. Times are America/New_York. Under D50 nothing kept the Collab sessions out of the run files, so this audit is the only evidence of whether D43 held.

**Coverage.** The audit covers the 4 Collab session logs that survive (#1–#4 in `SESSIONS.md`). **23 of the 27 Collab sessions could not be audited because their logs were deleted, so whether they accessed run files is unknown.** The deleted sessions include every worktree session (T1–T12, T3b) and the MERGE runs.

## Method

1. **Inputs.** Every `tool_use` in each surviving log (Read, Grep, Glob, Bash, Edit, Write, WebFetch, Task/Agent; 106 tool calls across the four logs) was matched against `claude-version|docs/evidence/runs|RUN_CONDITIONS|RUN_CHECKS|COMPLETION_MESSAGES|RUN_PROMPT|cc-runs|cc-exports|EVIDENCE_LOG|site/versions.json`. Any path prefix counts, so a worktree's own `claude-version/` would match too.
2. **Results.** Every `tool_result` was also searched for the same names and for run material that an input might not name: `claude-version/v[ABC]`, `"id": "v[ABC]"`, `cc-exports`, the run-import commits `c328559` and `f506f2d`, and their subjects.
3. **What came back.** Each hit was paired with its result by `tool_use_id` and put in one category:
   - *content of a run file*: text from inside a file under `claude-version/` or `docs/evidence/runs/`, or from `RUN_*`.
   - *run facts from a doc*: text from another file that describes the runs (for example `versions.json` entries for vA/vB/vC).
   - *paths or names only*: file or folder names with no file content, such as `grep -l` output, `ls`, or rule text that only names the folder.
   - *nothing*: the call was denied, errored, or found no match.
4. **Auto memory.** `~/.claude/projects/-Users-armaghan-Personal-Projects-The-Forgotten-Island-Remade/memory/` was listed.
5. **Git.** `git log 31ffd19..635eee3` was checked for any commit that touched `claude-version/`, `docs/evidence/runs/`, `docs/RUN_CONDITIONS.md`, `docs/RUN_PROMPT.txt` or `docs/EVIDENCE_LOG.md`.

## Hits

| # | Session | Time | Tool | Input (command or path) | What came back | Description |
|---|---|---|---|---|---|---|
| 1 | 4 (`27bbc8f1`) | Dec 10 01:40:36 | Bash | `grep -rln "UP_IS_BAD\|flash" --include=*.py claude-version bugfix-version`, then a one-line Python read of `site/versions.json` printing each version's id, folder and status | paths or names only (grep) + run facts from a doc (`versions.json`) | Looking for how other versions handle stat flashes, the grep listed `claude-version/vA/main.py`, `vB/main.py` and `vC/main.py` as files containing "flash" (file names only, no lines). The `versions.json` read listed the vA, vB and vC ids, folders and their `ready` status. No run file was opened |
| 2 | 1 and 2 (`1a8f2e56`, `ea03a9b1`; same record) | Dec 8 15:45:38 | Bash | `cat docs/ux-overhaul/tickets/T0-setup.md && … && ls` | paths or names only | Root `ls` listing includes the folder name `claude-version` |
| 3 | 1 and 2 (same record) | Dec 8 15:47:07 | Bash | `cat ux-kit/CLAUDE-rules.md; cat ux-kit/settings-rules.json; cat .gitignore; …` | paths or names only | The ux-kit rules name `claude-version/` as a folder never to modify, and mention `docs/EVIDENCE_LOG.md`. This is rule text, not run material |
| 4 | 1 and 2 (same record) | Dec 8 15:47:16 | Bash | appends `ux-kit/CLAUDE-rules.md` to `CLAUDE.md`, then `tail` | paths or names only | Same rule text echoed back |
| 5 | 2 (`ea03a9b1`) | Dec 8 15:52:52 | Bash | `git status --short && … && cat .claude/settings.json …` | paths or names only | The settings file's `Edit(/claude-version/**)` deny rule |
| 6 | 2 (`ea03a9b1`) | Dec 8 15:53:05 | Bash | `git diff CLAUDE.md .gitignore …` | paths or names only | The rule text again, in the diff |
| 7 | 3 (`2a774141`) | Dec 8 16:06:41 | Bash | `grep -n "How to play\|Tip:\|def titleScreen" collab-version/main.py bugfix-version/main.py; cat .claude/settings.json` | paths or names only | The `Edit(/claude-version/**)` deny rule |
| 8 | 3 (`2a774141`) | Dec 8 16:07:54 | Read | `CLAUDE.md` | paths or names only | CLAUDE.md names `claude-version/` and `docs/EVIDENCE_LOG.md` in its rules |
| 9 | 4 (`27bbc8f1`) | Dec 10 01:39:43 | Bash | `ls server; grep -rn "collab" server …; ls; git worktree list` | paths or names only | Root `ls` listing includes `claude-version` |
| 10 | 4 (`27bbc8f1`) | Dec 10 01:39:46 | Bash | `grep -n "version\|collab\|main.py\|argv" server/launch.py …` | paths or names only | Two lines of `server/launch.py` that name `site/versions.json` |

**Counts by what came back:**

| Category | Calls |
|---|---|
| content of a run file | 0 |
| run facts from a doc | 1 (hit 1, the `versions.json` read; the same call's grep is counted under paths) |
| paths or names only | 10 (hit 1's grep, plus hits 2–10) |
| nothing (denied / no match) | 0 |

None of the four logs wrote to any run file.

## Other evidence (not from the logs)

- **Auto memory.** The memory folder holds 0 files and was last modified Dec 6 15:28, before the window. Nothing about the runs could have been saved to or loaded from auto memory.
- **Git.** No commit in the window touched `claude-version/`, `docs/evidence/runs/`, `docs/RUN_CONDITIONS.md`, `docs/RUN_PROMPT.txt` or `docs/EVIDENCE_LOG.md`. One commit, `f5fb50d` "Mark collab version ready", touched `site/versions.json`. It only changed the collab entry's `status` and `summary` (+2 / −2).
- **Owner's pasted output in the Collab chat (`OWNER_REQUESTS.md`).** This is partial and indirect: it shows only what the owner chose to paste. Sessions whose logs are deleted ran `git diff --stat … -- original-version bugfix-version claude-version site server`, a check that protected folders were unchanged, which printed nothing (messages 19, 23–25). One session's report says it "didn't add an EVIDENCE_LOG.md entry" (message 36), which names the file but doesn't show it being read. This says nothing about other calls those sessions made.

## Finding

In the 4 surviving logs, no Collab session read a run file. One call, at Dec 10 01:40 in session 4, listed the three run folders' `main.py` files as containing the word "flash" (names only) and printed the vA/vB/vC ids, folders and status from `site/versions.json`. 23 of the 27 Collab sessions could not be audited because their logs were deleted, so run-file access in them is unknown.
