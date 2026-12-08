# T0: Set up the repo for the UX overhaul

Run this in the main checkout at the repo root, not in a worktree.

1. Check that `git status` is clean, apart from the new `ux-kit/` and `docs/ux-overhaul/` folders. If anything else is uncommitted, stop and tell me what it is.
2. Create and switch to a branch called `ux-overhaul` from the current branch.
3. Merge the contents of `ux-kit/CLAUDE-rules.md` into `CLAUDE.md` at the repo root. Create the file if it doesn't exist; if it does, append these rules as a new section and keep everything already there.
4. Merge `ux-kit/settings-rules.json` into `.claude/settings.json`. Create the file if it doesn't exist; if it does, add the deny rules and the `worktree.baseRef` key and keep everything else. If `.claude/` or `.claude/settings.json` is gitignored, tell me. It has to be committed so that worktrees get the rules.
5. Add `.claude/worktrees/` to `.gitignore`.
6. Delete the `ux-kit/` folder.
7. Report:
   - the output of `python3 --version`
   - whether `ttyd` is installed (`ttyd --version`)
   - the list of files currently in `collab-version/`
   - the contents of the repo's `Makefile` target that serves the terminal locally, if there is one
8. Commit everything on `ux-overhaul` with the message `T0: UX overhaul setup (rules, contract, tickets)`.

Don't touch any other file.
