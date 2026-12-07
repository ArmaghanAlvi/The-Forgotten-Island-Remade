# Evidence Log

Entry format: date, title, What / Who did the work / Evidence / Why it matters.

### 2026-12-06 — Repo laid out; snapshot command added
- **What:** I created the folder structure; Claude Code added `make snapshot` (`scripts/snapshot.sh`).
- **Who did the work:** me (structure), Claude Code (script)
- **Evidence:** `snapshot-01.zip`

### 2026-12-06 — Breakdown 1 and inventory drafted by Claude (chat)
- **What:** Claude read all of snapshot-01, drafted ORIGINAL_INVENTORY.md and
  STANDARD_PLAYTHROUGH.md, and recommended ttyd over Pyodide because Pyodide can't
  run the hunt's `threading.Timer`. It found the line-1269 crash on the fight branch.
- **Who did the work:** Claude (chat); I review and verify
- **Evidence:** project doc `claude/ENGL290_Breakdown_1.md`
- **Why it matters:** even the "preservation" stage was AI-assisted; that's part of the labor record.

### 2026-12-06 — Breakdown 1 turned into Claude Code tickets
- **What:** I asked Claude (chat) to turn the code-heavy parts of Breakdown 1 into Claude Code
  tickets. A first draft had eight tickets; I asked whether that many were needed, and we
  regrouped them into three (`docs/tickets/B1-CC-A`, `-B`, `-C`), split only where a manual
  step has to happen in between. Each ticket says whether to run it in auto mode or plan
  mode first. Claude Code does the file and code work; I make the decisions, play the game,
  and do every commit myself. Claude Code may not commit in this repo until the autonomous
  runs (A, B, C).
- **Who did the work:** me (decision), Claude (chat) (tickets)
- **Evidence:** `docs/tickets/`, `CLAUDE.md`
- **Why it matters:** how the labor is divided between me and two AI tools is itself part of the project.

### 2026-12-06 — Original frozen
- **What:** `original-version/` was committed in `3d01cdd` ("Added original game files", Dec 3);
  the only other file in that commit is a root-level `.DS_Store` (macOS Finder metadata).
  `original-version/` hasn't changed since. `bugfix-version/` is an identical copy (`diff -r`),
  committed separately in `07db41a`. The snapshot tooling was committed separately in
  `d88b1fa`. I tagged `3d01cdd` as `original-frozen`.
- **Who did the work:** me
- **Evidence:** `git show --stat original-frozen`
- **Why it matters:** D2. Every later version is compared against this exact commit.

### 2026-12-06 — Replit check (1a)
- **What:** I tried to run the original on Replit, where I first wrote it. In my words:
  "I honestly couldn't figure out how to run it. The code files are still there." Replit
  showed: "Upgrade to access your projects. Project access is no longer available on your
  Starter plan. Choose a paid plan to continue working on your projects. To export your
  personal apps, visit Workspace overview."
- **Who did the work:** me
- **Evidence:** none saved; `docs/evidence/replit/` is empty (no screenshots or exports yet).
- **Why it matters:** the original platform has put the game behind a paywall, so the 2022
  "as it ran on Replit" experience can't be re-checked for free. That is part of the
  preservation story, and it means the local terminal is now the reference for "original".

### 2026-12-06 — Decisions R1–R6
- **What:** I accepted all of R1–R6 as proposed:
  - R1: the browser terminal is ttyd (a real terminal on a server) instead of Pyodide.
  - R2: deploy with Python 3.12, `-W ignore::SyntaxWarning` and `TERM=xterm-256color`.
  - R3: no web-port commit; the original stays byte-identical.
  - R4: the terminal server runs on Fly.io (region iad), and the start screen on a static host.
  - R5: one manifest, `site/versions.json`, for both the site and the launcher.
  - R6: the collab folder is `collab-version/`.
- **Who did the work:** me (decisions), Claude (chat) (proposals)
- **Evidence:** this entry; Breakdown 1
- **Why it matters:** these choices fix how every version is preserved and presented.

### 2026-12-06 — B1-CC-A Part A1: scaffolding and evidence log
- **What:** Claude Code checked the freeze tag, wrote `.gitignore`, `CLAUDE.md`,
  `.claude/settings.json` (git-write and `original-version/` edit deny rules) and the
  `make check-original` target, created the evidence folders, and wrote this log from the
  ticket's draft. Corrected one fact in "Original frozen": commit `3d01cdd` also contains a
  root `.DS_Store`, so it isn't strictly `original-version/` on its own. Checked the current
  permission-rule syntax in the Claude Code docs and changed the edit rule to
  `Edit(/original-version/**)` (the docs say `Write(...)` path rules aren't matched; `Edit`
  rules cover all file-writing tools).
- **Who did the work:** Claude Code (ticket B1-CC-A, Part A1)
- **Evidence:** `make check-original` → `OK: original-version matches the original-frozen tag.`;
  in a temp clone with `main.py` modified → `CHANGED`, exit 2; `git check-ignore -v` ignores
  `docs/evidence/media/test.mp4`, `scratch/x.py`, `.claude/settings.local.json`;
  `make snapshot-dry-run` lists nothing under `docs/evidence/media/` or `scratch/`.
- **Why it matters:** the rules and the freeze check are what keep the original untouched
  while AI tools work in the repo.

### 2026-12-06 — B1-CC-A Part A2: original inventory checked against the code
- **What:** Claude Code checked every claim in Claude (chat)'s draft inventory against a temp
  copy of `main.py` and wrote `docs/ORIGINAL_INVENTORY.md` and `docs/notes/PARKED_OBSERVATIONS.md`.
  Confirmed: SHA-256, 229 `storyLine` / 21 `safeInput` / 18 clears / 50 `time.sleep` /
  14 `random.randint` calls, 93.2 s of literal sleeps, all cited line numbers, U+0333 ×176,
  the two SyntaxWarnings (lines 61, 1751) and that `-W ignore::SyntaxWarning` hides them, the
  `TERM` message, and (in a pty) that the hunt's Timer prints during a blocked `input()` and
  that type-ahead counts as "too early". All six parked bugs confirmed by reading only.
  Corrections: 1,819 lines, not 1,818 (no trailing newline; `wc -l` says 1,818); 30 globals,
  not ~25; ticket ID B1-CC-02 → B1-CC-A; the `TERM` message goes to stderr; the widest printed
  art row is 178 columns, not 135 (line 1760 of the New Beginnings art ends in a backslash,
  so it prints joined to line 1761); the randomness list was incomplete. Two parked-bug
  descriptions got one clarifying clause each (run roll; what `choice` holds).
- **Who did the work:** Claude Code (ticket B1-CC-A, Part A2)
- **Evidence:** throwaway scripts in `scratch/` (`inventory_counts.py`, `art_widths.py`,
  `pty_timer_test.py`, `pty_typeahead_test.py`; not committed). Python 3.14.2, macOS 15.8.3.
- **Why it matters:** the chat draft was written without running the code; the corrections
  show what a human-or-AI reading alone got wrong.

### 2026-12-06 — B1-CC-A Part A3: standard playthrough, route check, `make play-local`
- **What:** Claude Code wrote `docs/STANDARD_PLAYTHROUGH.md` (as drafted; no input sequence
  failed) and `docs/evidence/playthroughs/TEMPLATE.md`, checked the three routes with a
  throwaway route runner, and added `make play-local` (`scripts/play-local.sh`). The runner
  plays a temp copy of `main.py` in a pty, with `random` seeded and `time.sleep` stubbed in a
  wrapper only, answering prompts by their text according to the protocol. A bot's hunts are
  always "too early" (all 18 base runs).
- **Route × seed → outcome (Python 3.14.2):**

  | Route | Seeds | Outcome |
  |---|---|---|
  | A (auto) | 2, 5, 7, 9 | New Beginnings art + "1/3 endings", no deaths |
  | A | 3, 6, 8, 11, 12 | New Beginnings + "1/3", after 1–4 deaths (almost all to the Guardian Beast) and replays |
  | A | 10 | 5 deaths → Insanity Ending ("1/3"), `continue`, then New Beginnings ("2/3") |
  | A | 1, 4 | 5 deaths → Insanity Ending ("1/3"); on the next day Event 1's crafting says "You no longer have a need to craft", so the fixed inputs stop working |
  | B (manual) | 1–6 | `TypeError: control.storyLine() missing 1 required positional argument: 'delay'` at line 1269, process exits |
  | C (manual) | 1–6 | death after `run`; restart text contains `\x1b[3m`; `asdf` → "Invalid input"; `help` → help text; `status` works |

  Variants tried on Route A seeds 1–12 to back a proposed rule change (not adopted in the doc):
  heal at HP ≤ 12 → New Beginnings as the first ending in 11/12 (Insanity Ending first only
  in seed 10); using `rest` instead of hunt #3 → 9/12, no better.
- **Who did the work:** Claude Code (ticket B1-CC-A, Part A3)
- **Evidence:** `scratch/route_runner.py`, `scratch/variants.sh` and run logs in `scratch/`
  (not committed). `make play-local` tests: no/invalid `ROUTE` or bad `RUN` → usage, exit 2;
  existing transcript → refused; `DRY_RUN=1` shows the macOS (`script -q FILE python3 main.py`)
  and Linux (`script -q -c "python3 main.py" FILE`) commands; one real macOS recording in a pty
  to a temp dir (transcript written, temp game copy removed afterwards).
- **Why it matters:** the protocol is how every version gets compared; the runs show which
  parts are fixed and where randomness can still push a run off the route.

### 2026-12-06 — B1-CC-A Part A3 follow-up: two playthrough rules added
- **What:** After reading the route-check report, I accepted two of Claude Code's three proposed
  rule changes, and Claude Code added them to `docs/STANDARD_PLAYTHROUGH.md`: (P1) if the
  Insanity Ending appears (5th day restart), record it as the outcome, choose `quit`, and stop;
  (P3) in Route C, check the italic "remember" on the restart after the first death, whichever
  death that is. I left out P2 (heal at HP ≤ 12 in Route A), so the combat rule stays at HP ≤ 8.
- **Who did the work:** me (decision), Claude Code (ticket B1-CC-A, Part A3 follow-up)
- **Evidence:** route-check table in the Part A3 entry above (Route A seeds 1, 4, 10 hit the
  Insanity Ending); `main.py` line 999 (italic text only when `deathCount == 1`).
- **Why it matters:** the protocol now says what to do in the two random cases the bot found.

### 2026-12-06 — B1-CC-B Part B1: launcher, manifest, `make serve-terminal`
- **What:** Claude Code added `server/launch.py` and `site/versions.json` exactly as given in
  the ticket (no changes) and a `make serve-terminal` target that runs ttyd on port 7681.
  Launcher tests (Python 3.14.2, macOS): `bugfix` and `'nonsense; rm -rf /'` → "isn't available
  yet", exit 1. Path escape (temp copy of the layout, never the real manifest): `"folder":
  "../../etc", "entry": "passwd"` → "files are missing", exit 1. From that temp folder the path
  doesn't reach a real file, so a second entry that does resolve to an existing
  `/private/etc/passwd` was also tried: also refused, exit 1. `printf 'manual\n' | python3
  server/launch.py` (3 s `perl alarm` wrapper) → output starts with `ESC[3J ESC[H ESC[2J` and the
  title art, no `SyntaxWarning`; it ended with `EOFError` at "Hit enter to start the game"
  because piped stdin ran out. Session limit (temp copy, `SESSION_LIMIT = 1`, stdin held open) →
  killed by SIGALRM after 1.05 s (shell exit status 142). Through ttyd 1.7.7: every flag,
  including `-W`, accepted; `curl http://localhost:7681/` → 200 `text/html`; ttyd stopped.
- **Who did the work:** Claude Code (ticket B1-CC-B, Part B1)
- **Evidence:** `server/launch.py`, `site/versions.json`, `Makefile`; test commands and output
  in Claude Code's report (temp copies deleted afterwards).
- **Why it matters:** the launcher is the one place the web-only runtime settings live, and it
  only starts versions the manifest marks `"ready"`, so the URL can't run anything else.

### 2026-12-06 — B1-CC-B Part B2: start screen, `make site`, `make serve-site`
- **What:** Claude Code added `site/index.html`, `site/style.css`, `site/app.js` and
  `site/config.js` exactly as given in the ticket (`YOUR-APP-NAME` placeholder left in place) and
  the `make site` / `make serve-site` targets. `node --check` passes for both JS files (Node
  24.14.1). After `make site`, `site/downloads/the-forgotten-island-original.py` has the same
  SHA-256 as `original-version/main.py` (`55da3d85…7dfa`) and is gitignored. No Playwright was
  installed, so the page was checked in the Claude desktop app's built-in browser, with
  `make serve-site` and `make serve-terminal` running: 4 mode cards; only Original's "Play"
  enabled (the other 5 buttons say "(not made yet)" and are disabled); clicking Play creates one
  iframe with `src` = `http://localhost:7681/?arg=original`, and the game's title screen loaded
  in it; the About panel shows the summary and a "Download the original .py file" link
  (`downloads/the-forgotten-island-original.py`, with `download`); Restart replaces the iframe;
  Back removes it and shows the cards again; no console errors (one ttyd warning from inside the
  iframe: "maybe unknown option: arg=original, treating as string"). Game processes seen during
  this: one after Play; after Restart still one, with a new PID; none after Back. Both servers
  stopped.
- **Who did the work:** Claude Code (ticket B1-CC-B, Part B2)
- **Evidence:** `site/`, `Makefile`; test output in Claude Code's report.
- **Why it matters:** the start screen reads the same manifest as the launcher, so adding a
  version later is one edit. The process counts suggest ttyd ends a game when its iframe goes
  away; the owner's two-tab disconnect check is still to do.

### 2026-12-06 — Aborted Route A recording removed
- **What:** The owner started `make play-local ROUTE=A`, stopped it partway with Ctrl-C, and removed the transcript. It isn't playthrough evidence.
- **Who did the work:** Owner.
- **Evidence:** The partial transcript was swept into commit `0ae6b72` ("Add Step 1 records, rules and local playthrough tooling") and removed in `329db1b` ("Remove aborted Route A recording").
- **Why it matters:** Keeps the playthrough folder to complete runs only. `make play-local` refuses to overwrite an existing transcript, so the file would have blocked the real run later.

### 2026-12-06 — Full playthroughs deferred until after submission
- **What:** The owner deferred all human playthroughs (local Routes A–C in 1d, browser Routes A–C in 2c, the hunt latency test in 3d, the deployed Route C in 3f) to the window between the submission deadline and the presentation. In the meantime the baseline is ticket A's seeded bot runs (see the B1-CC-A Part A3 entry), plus the expected outcomes in `docs/STANDARD_PLAYTHROUGH.md`. Owner's words: "I don't really have time to do playthroughs" and "I can go back and do them post submission since there's time between submission deadline and presentation."
- **Who did the work:** Owner (decision). Claude (chat) set out what is lost.
- **Evidence:** Breakdown 1 (v4 onward), "Deferred items" section; roadmap Stage 10.
- **Why it matters:** Before submission, no one has watched the game run at real pace in a local terminal. The bot stubs `time.sleep` and types instantly. Anything the deferred playthroughs find can reach the presentation but not the written submission, and the statement should name that limit.

### 2026-12-06 — Bare ttyd prototype (2a): the original runs unchanged in the browser
- **What:** The owner installed ttyd with Homebrew (`ttyd version 1.7.7-unknown`, libwebsockets 5.1.0, OpenSSL 4.1.1), ran `ttyd -p 7681 -W python3 -W ignore::SyntaxWarning original-version/main.py`, and opened http://localhost:7681. Owner's words: "the game successfully ran in my browser." Ctrl-C stopped ttyd, and ttyd killed the game process.
- **Who did the work:** Owner.
- **Evidence:** The owner's terminal output. ttyd's log shows one websocket client, one game process started, and that process killed on exit.
- **Why it matters:** D2 holds: the untouched original runs in a browser terminal with only launch flags (R1, R3). So far, no web-port commit is needed.

### 2026-12-06 — Permission backstop confirmed active
- **What:** In a **new** Claude Code session in Manual mode, the owner asked Claude Code to run `git add CLAUDE.md` once. Claude Code's permission system blocked it before it ran: "Permission to use Bash with command git add CLAUDE.md has been denied." Nothing was staged. Two related observations:
  - (a) An earlier attempt in the ticket A session didn't count. That session started before `.claude/settings.json` existed, so it declined on the written rule in `CLAUDE.md`, not on the deny rule.
  - (b) In the owner's Claude Code app, `/permissions` opens the permission-mode picker (auto / plan / manual) rather than a list of rules, so the rules couldn't be inspected that way.
- **Who did the work:** Owner ran the test. Claude Code made the single attempt.
- **Evidence:** The quoted denial message. The deny rules are in `.claude/settings.json`, committed in `0ae6b72`.
- **Why it matters:** The "only the owner commits" rule is enforced by the tool, not just stated in instructions. That matters because auto-mode tickets don't ask before running commands. It isn't airtight: some spellings, such as `git -C … commit`, may not match.

### 2026-12-06 — Ticket B owner checks: browser smoke check passed
- **What:** With `make serve-terminal` and `make serve-site` running, the owner played Original from the start screen on localhost (the short 2c check from Breakdown 1 v4). Owner's words: "it seems to work in localhost." Afterward, `pgrep -fl main.py` printed nothing, so no game process was left running.
- **Who did the work:** Owner.
- **Evidence:** The owner's report and the empty `pgrep` output.
- **Why it matters:** Local Stage 2/3 behavior passes at smoke-test level before anything is deployed. The full route comparison is deferred (see "Full playthroughs deferred until after submission").

### 2026-12-06 — Start-screen wording (2d) deferred; placeholder wording ships
- **What:** The owner deferred writing the start-screen wording (mode labels, blurbs, spectrum ends, the Original summary) until after submission. Until then, `site/versions.json` holds the placeholders that Claude (chat) wrote into ticket B, including the "human vs AI control" spectrum framing and the mode order Original → Repaired → Directed → Autonomous.
- **Who did the work:** Owner (decision). The placeholders were written by Claude (chat) and installed by Claude Code (ticket B1-CC-B).
- **Evidence:** `site/versions.json` as committed with ticket B's work.
- **Why it matters:** The page's framing is part of the argument. Anyone who sees the page before the owner rewrites it is reading framing the owner didn't write. If the deployed URL is part of the submission, the submission should say so.

### 2026-12-06 — UI overhaul added; post-submission items moved to the end of the roadmap
- **What:** The owner added a "UI overhaul" of the site to the post-submission list. The owner also asked that all post-submission items (the deferred playthroughs, the start-screen wording, the UI overhaul) be moved to the end of the roadmap. The roadmap now ends with Stage 10, "Post-submission, before the presentation."
- **Who did the work:** Owner (decision). Claude (chat) edited the roadmap and Breakdown 1.
- **Evidence:** `claude/ENGL290_Final_Project_Roadmap.md` (Stage 10, D23) and Breakdown 1 v6 (item P-8), in the claude.ai project.
- **Why it matters:** It separates what the submission rests on from what will be done in time for the presentation.

### 2026-12-06 — Ticket B owner check: `?arg=bugfix` refused on the local terminal
- **What:** With `make serve-terminal` running, the owner opened `http://localhost:7681/?arg=bugfix`
  and saw "isn't available yet", as expected.
- **Who did the work:** Owner.
- **Evidence:** The owner's report.
- **Why it matters:** The launcher refuses versions that aren't ready in a real browser terminal,
  not only when run from the command line.

### 2026-12-06 — B1-CC-C Part C1: `docs/RUNTIME_CONSTRAINTS.md`
- **What:** Claude Code created `docs/RUNTIME_CONSTRAINTS.md` from the ticket's draft and filled
  each Verified cell only from existing log entries and `server/launch.py`. One Detail was changed,
  on the owner's decision: the draft said "~135 columns needed for the widest original art", but
  Part A2 measured one New Beginnings row at 178 columns, so the Width row now reads "~135 columns
  for most of the original art; one New Beginnings row needs 178 columns". Full playthroughs are
  deferred, so the rows that depend on them (threads, width and exit behaviour in the browser,
  latency, tracebacks in the browser) say `pending (deferred playthrough)`. Interpreter, Packages
  and Files in the container are `pending (C2 Docker)`; `/tmp` being wiped on restart is
  `pending (3d deploy)`. Network is recorded as a rule rather than a tested property, multi-file
  imports as not tested yet, and the 10-player cap as set by `-m 10` but not exercised. There are no
  owner playthrough notes in `docs/evidence/playthroughs/` yet, so no rows were added from them.
- **Who did the work:** Claude Code (ticket B1-CC-C, Part C1); owner (Width wording decision)
- **Evidence:** `docs/RUNTIME_CONSTRAINTS.md`
- **Why it matters:** this is the rulebook every later version has to fit, so it only claims what
  has been checked, and it shows what is still waiting on the deferred playthroughs and the deploy.

### 2026-12-06 — B1-CC-C Part C2: Docker image
- **What:** Claude Code added `Dockerfile`, `.dockerignore` and the `make docker-build` /
  `make docker-run` targets, then built and tested the image locally (Docker 29.5.3, Apple Silicon).
  The reference `Dockerfile` failed: `apt-get install ttyd` → "Unable to locate package ttyd",
  because `python:3.12-slim` is now based on Debian 13 (trixie), which has no ttyd package
  (`apt-cache policy ttyd` is empty on both arm64 and amd64). As the ticket's fallback says, the
  apt line was replaced with ttyd's official release binary: version 1.7.7 (the latest release,
  the same as the owner's Homebrew ttyd), `ttyd.x86_64` or `ttyd.aarch64` picked by `TARGETARCH`,
  checked against the SHA-256 in that release's `SHA256SUMS`, and made executable. The rest of
  the `Dockerfile` is as given. Three lines were added to `.dockerignore`: `scratch` (owner's
  decision) and `CLAUDE.md` and `.claude` (owner's optional tidy-up).
  Results: `ttyd --version` → `ttyd version 1.7.7-40e79c7` (new enough for `-W`, which needs
  1.7.0 or later); `python3 --version` → `Python 3.12.16`; `which clear` → `/usr/bin/clear`;
  `/app/site` holds only `versions.json`, and `/app` has no `docs/`, `.git/`, `snapshots/`,
  `scratch/`, `CLAUDE.md` or `.claude/`; `touch /app/original-version/x` → "Permission denied",
  then `whoami` → `player`; `touch /tmp/x` works; `pip list` shows only `pip 25.0.1`. Detached run
  on `-p 7681:8080`: `curl` → 200 `text/html`, `docker ps` showed the container still up, and
  ttyd's log showed `check origin: true`, `allow url arg: true`, `max clients: 10`. Extra check:
  `http://localhost:7681/?arg=original` in the Claude desktop app's built-in browser opened the
  websocket with `-O` set and reached the "Auto, or Manual" prompt (this isn't the owner's
  play-to-the-first-menu check). Extra amd64 check: `docker build --platform linux/amd64` worked
  under emulation, and that image's `ttyd --version` → `1.7.7-40e79c7` (`uname -m` → `x86_64`).
  The test container and the `:amd64` image were removed. No image was pushed anywhere.
- **Who did the work:** Claude Code (ticket B1-CC-C, Part C2); owner (`.dockerignore` decisions)
- **Evidence:** `Dockerfile`, `.dockerignore`, `Makefile`; build logs in `scratch/docker-build.log`
  and `scratch/docker-build-amd64.log` (not committed).
- **Why it matters:** the deployed interpreter, file permissions and installed packages that
  `docs/RUNTIME_CONSTRAINTS.md` claims are now checked in the real image. It also shows the
  reference setup already needed a change: the ttyd package it relied on is gone from Debian 13.

### 2026-12-06 — B1-CC-C Part C3: Fly.io app created and configured (not deployed)
- **What:** Claude Code checked `fly version` (v0.5.27) and `fly auth whoami` (logged in), read
  `fly launch --help`, then ran, with no terminal and no answers fed in:
  `fly launch --no-deploy --name the-forgotten-island --region iad --dockerfile Dockerfile --org
  personal --no-db --no-redis --no-object-storage --no-github-workflow --ha=false`. It didn't
  prompt; it created the app `the-forgotten-island` (the owner's first choice, so the backup name
  wasn't needed) and wrote `fly.toml`. No other file was created or changed (checked by SHA-256
  before and after). `fly.toml` already had the ticket's values except memory, which `fly launch`
  set to `1gb`; Claude Code changed it to `256mb` and kept the rest (`[build] dockerfile`,
  `processes = ['app']`, `cpu_kind = 'shared'`, `cpus = 1`). `fly config validate` (and
  `--strict`) → valid; no secrets, tokens or env values in `fly.toml`. Added `make deploy-terminal`
  as `fly deploy --ha=false` rather than the ticket's `fly deploy`, on the owner's decision: flyctl
  now starts a new app on two machines by default, while the runtime constraints (max 10 players,
  shared `/tmp`) and the cost estimate assume one. It was not run. `site/config.js` now points at
  `https://the-forgotten-island.fly.dev`. `fly status` shows the app with hostname
  `the-forgotten-island.fly.dev` and image `-`; `fly machines list` → "No machines are available";
  `fly ips list` is empty.
- **Who did the work:** Claude Code (ticket B1-CC-C, Part C3); owner (app name, `--ha=false`)
- **Evidence:** `fly.toml`, `Makefile`, `site/config.js`; `scratch/fly-launch.log` (not committed).
- **Why it matters:** the app exists on the owner's account, but nothing runs or costs money until
  the owner deploys it. No image, machine or IP means no deploy happened.

### 2026-12-06 — B1-CC-C Part C2 correction: container serve test repeated on port 7682
- **What:** During the final checks, Claude Code found the owner's own `make serve-terminal` (local
  ttyd, IPv4 `*:7681`, started 22:29 in the owner's terminal) running during the Part C2 detached
  run, which also used host port 7681. So the C2 entry's `curl` 200 and the built-in-browser
  `?arg=original` result can't be credited to the container for certain. (`docker ps` showing it
  up, and the ttyd settings read from `docker logs`, are unaffected.) Claude Code reran the test
  on the free port 7682 (`docker run -d -p 7682:8080 forgotten-island-term`): `curl` to
  `127.0.0.1:7682` and `localhost:7682` → 200 `text/html`, and both requests appear in the
  container's log. In the built-in browser, `http://localhost:7682/?arg=original` reached the
  "Auto, or Manual" prompt with no console errors. The container log shows `check origin: true`,
  `WS /ws … clients: 1` and `started process`, and `/usr/local/bin/python3 -W
  ignore::SyntaxWarning /app/original-version/main.py` was running inside the container. Container
  stopped and removed. The owner's two servers were left running. The `docker run` checks behind
  the Interpreter, Packages and Files rows ran inside the container and aren't affected.
- **Who did the work:** Claude Code (ticket B1-CC-C, Part C2 follow-up)
- **Evidence:** the commands and results above; `docker logs` of the retest container (not kept).
- **Why it matters:** the C2 serve result now rests on a test that could only have reached the
  container, and the record shows the first attempt was ambiguous.

### 2026-12-07 — Docker image checked locally (3c)
- **What:** The owner ran the local container and opened `http://localhost:7681/?arg=original`.
  It reached the first action menu. `-O` did not have to be removed from the Dockerfile's `CMD`.
- **Who did the work:** Owner (checks); Claude Code (ticket B1-CC-E) (writing the entry)
- **Evidence:** The owner's report (the facts block in ticket B1-CC-E, confirmed by the owner).
- **Why it matters:** The image from ticket C runs the original as built, with check-origin on.

### 2026-12-07 — Terminal server deployed to Fly.io (3d)
- **What:** The terminal server is deployed at https://the-forgotten-island.fly.dev/. The title
  screen loaded. Cold start after idle: not checked. Whether `fly status` showed the machine
  stopped after idle: not checked. Hunt latency test deferred to Stage 10 (D23).
- **Who did the work:** Owner (checks); Claude Code (ticket B1-CC-E) (writing the entry)
- **Evidence:** The owner's report (the facts block in ticket B1-CC-E, confirmed by the owner).
- **Why it matters:** The original now runs on the public terminal server. Cold start, idle stop
  and latency are still unmeasured.

### 2026-12-07 — Start screen deployed to Netlify (3e)
- **What:** The start screen is deployed at https://the-forgotten-island-remade.netlify.app. Play
  loaded the game in the frame. No Mixed Content error. Page shows placeholder wording until
  Stage 10c (D23).
- **Who did the work:** Owner (checks); Claude Code (ticket B1-CC-E) (writing the entry)
- **Evidence:** The owner's report (the facts block in ticket B1-CC-E, confirmed by the owner).
- **Why it matters:** The static start screen and the Fly terminal server work together over HTTPS.

### 2026-12-07 — Deployed end-to-end checks (3f)
- **What:** In a private window, on the deployed site: the game reached the first action menu;
  the placeholder versions were disabled; `?arg=bugfix` on the Fly URL was refused; Restart gave
  a fresh opening. Title art on a laptop-sized window: fits. Anything odd: none. Deployed Route C
  to the day restart deferred to Stage 10 (D23).
- **Who did the work:** Owner (checks); Claude Code (ticket B1-CC-E) (writing the entry)
- **Evidence:** The owner's report (the facts block in ticket B1-CC-E, confirmed by the owner).
- **Why it matters:** The deployed site passes the smoke-level checks that end Step 3. The full
  deployed route is deferred.
