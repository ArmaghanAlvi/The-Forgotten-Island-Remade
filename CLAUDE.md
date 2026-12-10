# Working rules for Claude Code in this repo

This repo is an ENGL290 (Digital Studies) critical-making project: several versions of a
2022 Python text adventure, *The Forgotten Island*, playable side by side on a website.
The process is part of the evidence, so these rules matter as much as the code.

## Git: read-only
- Never run git commands that change repository state: no `add`, `commit`, `tag`, `push`,
  `stash`, `reset`, `checkout`/`switch`/`restore`, `rebase`, `merge`, `rm`, `mv`, `clean`, or
  config changes. Read-only commands (`status`, `diff`, `log`, `show`, `ls-files`,
  `check-ignore`) are fine, and so is cloning the repo into a temp dir for a test.
- When you finish, list the files you changed and suggest a commit message. The owner commits.
- `.claude/settings.json` denies the common git write commands as a backstop. Don't try to get
  around it (e.g. `git -C`, scripts, aliases); the rule above applies regardless.

## Protected folders
- Never modify anything in `original-version/`. Don't run the game from inside it: copy
  `main.py` to a temp dir first, so no `__pycache__` or other files appear there.
- Don't modify `bugfix-version/` unless a ticket explicitly says to.
- `make check-original` must print `OK` when you finish.

## Working style
- Tickets live in `docs/tickets/`. Do what the ticket asks and nothing else. If the ticket
  conflicts with what you find in the code, stop and ask.
- Don't install system packages (brew, apt, global pip/npm), create accounts, or deploy
  anything (`fly deploy`, Netlify, etc.) unless explicitly asked.
- Throwaway scripts go in `scratch/` (gitignored) or the OS temp dir.
- Don't leave servers or background processes running when you finish.
- When a ticket asks, append an entry to `docs/EVIDENCE_LOG.md` describing what you did
  ("Who did the work: Claude Code"). Never edit or delete earlier entries.
- Report honestly what you verified and what you couldn't.
- This Mac's `python3` is 3.14; the server runs 3.12. Use `python3.12` to run or check any game version.