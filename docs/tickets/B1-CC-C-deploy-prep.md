# B1-CC-C — Runtime constraints, Docker image and Fly.io config (no deploy)

**Breakdown 1:** Step 3, part 3b · **Run by:** Claude Code · **Commits:** none (the owner commits)

## Prompt that produced this ticket

**Original request for tickets:**
> Note that most of this can be done with Claude Code. There really is no reason for me to spend time manually doing all of this. I want you to write CC tickets for each part of this breakdown, then rewrite the breakdown with the tickets in mind. Of course, some parts like checking the repl, decisions, etc. should be manual, but all the code pasting and stuff is unecessary for me to do.
>
> However, I don't want CC committing anything. All commits will still be done by me (for now; the only time I want CC committing in this project is when we do the Claude versions A, B, and C).

**Follow-up that regrouped them (after Claude suggested three tickets with plan/auto labels):**
> Is having this many tickets necessary (as in, is there a reason for it)? Would reducing them reduce efficiency or output quality?
>
> I want you to rewrite the breakdown and the tickets.

Written by Claude (chat) in the ENGL290 Critical Making project, Dec 6, 2026.

## Run mode: **Plan mode first, then auto mode**

**Why plan mode first:** the Dockerfile has never been built (Claude (chat) had no Docker daemon), it may need a fallback design, and this ticket creates a real app on your Fly.io account. It also writes a doc that must only claim what's actually verified. All of that is worth a reviewed plan before it runs.

1. Start Claude Code in **plan mode** (Shift+Tab cycles the modes) and give the prompt below.
2. Copy its plan into a chat in the ENGL290 Critical Making project and ask Claude to check it against this ticket.
3. Send the agreed revisions back to Claude Code. When the plan is right, switch to **auto mode** and approve it.

## How to run this ticket (for me, the owner)

1. **Before this ticket:** Step 2 is committed, including your browser playthrough notes in `docs/evidence/playthroughs/`. Docker Desktop is running; `flyctl` is installed (`brew install flyctl`); you've run `fly auth login`; and you've picked an app name.
2. Start a **fresh** Claude Code session at the repo root.
3. Prompt: `Do the ticket at docs/tickets/B1-CC-C-deploy-prep.md. Follow its ground rules exactly.`
   Include in the same message: **your Fly app name** (it becomes `https://<name>.fly.dev`).
   *(Optional: add "pause after each part" if you want to review and commit part by part.)*
4. When it reports back: read the report, run `git status` and `git diff`, do "My checks" at the bottom, then commit.

## Ground rules for Claude Code (non-negotiable)

1. **No git writes.** Don't `add`, `commit`, `tag`, `push`, `stash`, `reset`, `checkout`/`restore`/`switch`, `rebase`, `merge`, `rm`, `mv`, `clean`, or change git config, and don't try to get around this with `git -C`, scripts or aliases. Read-only git (`status`, `diff`, `log`, `show`, `rev-parse`, `ls-files`, `check-ignore`) is fine, and so is cloning the repo into a temp dir for a test. The owner makes every commit.
2. **`original-version/` is frozen.** Never modify it, and never run the game from inside it; copy `main.py` to a temp dir first. `make check-original` must print `OK` when you finish (once that target exists).
3. **Stay in scope.** Do what this ticket asks. If it conflicts with what you find in the code or repo, stop and ask instead of improvising.
4. **No installs, accounts or deploys** beyond what this ticket explicitly allows. Ask first.
5. **Throwaway files** go in `scratch/` (gitignored) or the OS temp dir. Stop every server, container and background process you started.
6. **Re-read each part of this ticket before starting it.** The ticket is long; don't work from memory of it.
7. **Log it.** For each part, append one entry to `docs/EVIDENCE_LOG.md` (format at the top of that file) with "Who did the work: Claude Code" and the ticket ID and part. Never edit earlier entries.
8. **Report back** with these headings, per part: *Changed files* · *What I verified* (commands and actual results) · *What I couldn't verify* · *Deviations from the ticket, and why*. End with a *Suggested commit message*.

## Context

The terminal server will run as a Docker image (Python 3.12 + ttyd, running `server/launch.py` as an unprivileged user) on Fly.io, region `iad` (Ashburn, VA, near the University of Maryland), with machines that stop when idle. **Claude Code prepares and tests everything locally; the owner runs the deploy.** Deploying is external and billable. The runtime-constraints doc is the rulebook every later version must fit, so it must reflect only what has actually been verified.

---

## Part C1 — `docs/RUNTIME_CONSTRAINTS.md`

1. Create it from the draft below.
2. Fill in each Verified cell from evidence that exists now: `docs/EVIDENCE_LOG.md`, the notes in `docs/evidence/playthroughs/`, and `server/launch.py`. Cite the entry date and title, or the file. Where nothing confirms a row yet, write `pending (C2 Docker)`, `pending (3d deploy)` or `pending (3f end-to-end)`. **Never mark a row verified without evidence.**
3. If the owner's notes reveal a constraint the draft lacks (observed terminal width, how the separator row renders, what the page shows when the game exits), add a row citing the note.

````markdown
# Runtime Constraints

Every version shown on the site runs under these conditions. The Verified column names the
evidence-log entry or test that confirmed each row, or says what is still pending.

| Constraint | Detail | Verified |
|---|---|---|
| Interpreter | CPython 3.12 (deployed container); your local Python for local tests | (fill in) |
| Packages | Standard library only. Nothing is pip-installed in the container. | (fill in) |
| How it starts | `python3 -W ignore::SyntaxWarning <entry>` with the working directory set to the version's folder (`server/launch.py`). The folder is on `sys.path`, so multi-file versions can import their own modules. | (fill in) |
| Entry point | The `entry` file listed for that version in `site/versions.json` (default `main.py`) | (fill in) |
| Terminal | A real pseudo-terminal, `TERM=xterm-256color`, rendered by xterm.js. `input()`, `print`, ANSI codes, `os.system("clear")` and threads work. | (fill in) |
| Width | Whatever the browser gives; ~135 columns needed for the widest original art | (fill in) |
| Files | The game runs as an unprivileged user who **can't write to its own folder**. `/tmp` is writable but wiped on restart and shared by all players on that machine. No save files persist. | (fill in) |
| Network | Not intended or guaranteed. Versions must not depend on it. | (fill in) |
| Session | One process per browser connection; killed after 1 hour; max 10 players at once | (fill in) |
| Latency | Keypresses cross the network. Real-time mechanics lose the round-trip time from their windows. | (fill in) |
| Exit | When the program exits, the terminal stops; the player restarts from the start page | (fill in) |
| Errors | Uncaught exceptions print a Python traceback in the terminal | (fill in) |
````

---

## Part C2 — Docker image

1. **`Dockerfile`** and **`.dockerignore`** from the references below.
2. **`Makefile`:** add `docker-build` and `docker-run` to `.PHONY` and append:

```makefile
# Build the terminal-server image and run it locally on http://localhost:7681
docker-build:
	docker build -t forgotten-island-term .

docker-run: docker-build
	docker run --rm -p 7681:8080 forgotten-island-term
```

3. **Build and test:**
   - `make docker-build`
   - `docker run --rm forgotten-island-term ttyd --version` (record it) and `… python3 --version` → 3.12.x
   - `… which clear` → a path. If it's empty, add `ncurses-bin` to the apt line and rebuild.
   - `… ls -a /app /app/site` → `/app/site` contains only `versions.json`, and there's no `docs/`, `.git/` or `snapshots/`
   - `… sh -c 'touch /app/original-version/x 2>&1; whoami'` → `Permission denied`, then `player`
   - Run it detached with `-p 7681:8080` and confirm `curl -s http://localhost:7681/` returns HTML. Then stop and remove the container.
4. **If `apt-get install ttyd` fails**, switch to ttyd's official release binary from `github.com/tsl0922/ttyd/releases`: pin a version, pick the binary by `TARGETARCH` (amd64 → `ttyd.x86_64`, arm64 → `ttyd.aarch64`; the owner's Mac may be Apple Silicon, while Fly runs amd64) and make it executable. Explain the change.
5. Update the Interpreter, Packages and Files rows in `RUNTIME_CONSTRAINTS.md` to cite your C2 log entry.
6. Don't push the image anywhere.

**Reference: `Dockerfile`**

```dockerfile
# Terminal server for The Forgotten Island.
# ttyd serves a browser terminal (xterm.js) and gives every browser
# connection its own real terminal running server/launch.py.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends ttyd \
 && rm -rf /var/lib/apt/lists/*

# Game processes run as an unprivileged user who can't write to /app.
RUN useradd --create-home player
WORKDIR /app
COPY . /app
USER player

EXPOSE 8080
CMD ["ttyd", "-p", "8080", "-W", "-a", "-O", "-m", "10", \
     "-t", "disableLeaveAlert=true", "-t", "disableReconnect=true", \
     "-t", "fontSize=14", "-t", "titleFixed=The Forgotten Island", \
     "python3", "/app/server/launch.py"]
```

**Reference: `.dockerignore`**

```
.git
snapshots
docs
site/*
!site/versions.json
**/__pycache__
*.zip
.DS_Store
```

---

## Part C3 — Fly.io config (no deploy) and site URL

1. Read-only first: `fly version`, `fly auth whoami`. If you're not logged in, stop.
2. Check `fly launch --help` for the current non-interactive flags. Then run `fly launch --no-deploy` with the owner's app name, region `iad` and the existing Dockerfile, skipping databases and extras. **This creates the app on the owner's account; that's allowed. Deploying is not.** If it insists on prompts you can't answer safely, stop and give the owner the exact command.
3. Make sure `fly.toml` has these values (keep anything else unless it contradicts them):

```toml
primary_region = 'iad'

[http_service]
  internal_port = 8080
  force_https = true
  auto_stop_machines = 'stop'
  auto_start_machines = true
  min_machines_running = 0

[[vm]]
  memory = '256mb'
```

4. Validate with `fly config validate` (or the current equivalent). Confirm there are no secrets or tokens in `fly.toml`.
5. **`Makefile`:** add `deploy-terminal` to `.PHONY` and append the block below. **Don't run it.**

```makefile
# Deploy the terminal server to Fly.io (the owner runs this, not Claude Code).
deploy-terminal:
	fly deploy
```

6. In `site/config.js`, replace `https://YOUR-APP-NAME.fly.dev` with `https://<owner's app name>.fly.dev`.

---

## Final checks (whole ticket)

- No containers or servers left running (`docker ps` doesn't show the image).
- `fly status` output for the new app is in your report. Nothing was deployed.
- `make check-original` → `OK`.

## My checks (owner)

- `make docker-run`, then open `http://localhost:7681/?arg=original` and play to the first action menu. If the page shows a connection error, remove `"-O",` from the Dockerfile's `CMD` and retry. Note the result.
- Make sure the Verified column in `RUNTIME_CONSTRAINTS.md` doesn't claim more than you saw.
- Hosting facts checked Dec 6, 2026 (re-check them): Fly's Free plan requires a credit card and includes $5/month of usage. A `shared-cpu-1x` 256 MB machine running all month is listed at about $2.19.
- Suggested commit: `Add runtime constraints, Docker image and Fly.io config`
