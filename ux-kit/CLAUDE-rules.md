## The Forgotten Island Remade: rules for every session

- Work only in `collab-version/` and `docs/ux-overhaul/`. Never modify `original-version/`, `bugfix-version/`, `claude-version/`, `site/` or `server/`. They host the other versions, and the frontend must not change.
- Runtime is Python 3.12, standard library only. No pip packages, not even for tests. Don't use features newer than 3.12.
- When deployed, the game folder is read-only, so the game must never write files.
- Before writing code, read `docs/ux-overhaul/UI_CONTRACT.md`. Keep to its module names, signatures and visual rules. If you really have to change one, update the contract in the same commit and say so in your final message.
- Only edit the files your ticket says you own. If you need a change in someone else's file, describe it in your final message instead.
- Run `python3 -m unittest discover -s collab-version/tests -t collab-version` before you finish. It must pass.
- When done, commit on your current branch with the message `T<n>: <short summary>`. Don't push, don't deploy, don't merge other branches unless the ticket says to.
- End with a short report: what you built, what you couldn't do, and anything the next ticket needs to know.
