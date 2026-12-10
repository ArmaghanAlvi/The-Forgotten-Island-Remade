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

## The Forgotten Island Remade: rules for every session

- Work only in `collab-version/` and `docs/ux-overhaul/`. Never modify `original-version/`, `bugfix-version/`, `claude-version/`, `site/` or `server/`. They host the other versions, and the frontend must not change.
- Runtime is Python 3.12, standard library only. No pip packages, not even for tests. Don't use features newer than 3.12.
- Run the game, tests and demos with python3.12, not python3. This machine's python3 is 3.14, but the server runs 3.12. Treat any instruction in the tickets that says python3 as python3.12.
- When deployed, the game folder is read-only, so the game must never write files.
- Before writing code, read `docs/ux-overhaul/UI_CONTRACT.md`. Keep to its module names, signatures and visual rules. If you really have to change one, update the contract in the same change and say so in your final message.
- Only edit the files your ticket says you own. If you need a change in someone else's file, describe it in your final message instead.
- Run `python3 -m unittest discover -s collab-version/tests -t collab-version` before you finish. It must pass.
- End with a short report: what you built, what you couldn't do, and anything the next ticket needs to know.
