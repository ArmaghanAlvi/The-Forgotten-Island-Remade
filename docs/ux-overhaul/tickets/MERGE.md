# MERGE: Bring finished ticket branches into ux-overhaul

Run this in the main checkout at the repo root, on branch `ux-overhaul`. I'll name the branches in my message, for example `worktree-t1-core worktree-t2-engine worktree-t3-art`.

1. Confirm you're on `ux-overhaul` with a clean working tree.
2. Merge each named branch in the order given, using `git merge --no-ff <branch>`.
3. If there's a conflict, resolve it using the "You own" lists in `docs/ux-overhaul/tickets/`: the owning ticket's version wins. For `ui/__init__.py`, keep T2's version. If two tickets changed `UI_CONTRACT.md`, combine both changes and tell me.
4. Run `python3 -m unittest discover -s collab-version/tests -t collab-version` and fix only what is needed to make the merged code import and pass. Mention every fix.
5. Run `git diff --stat $(git merge-base HEAD main) -- original-version bugfix-version claude-version site server` and confirm it's empty. (Use the repo's real default branch name if it isn't `main`.)
6. Commit any fixes as `MERGE: <branches> (+fixes)`.
7. Report the test results and the list of `tools/` demos that now exist.

Don't delete any branches or worktrees; I'll do that.
