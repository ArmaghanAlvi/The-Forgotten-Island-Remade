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

### 2026-12-07 — Run environment prep (Step 0)
- **What:** Before the Breakdown 2 runs, the owner upgraded the Claude Code CLI with Homebrew from
  2.1.224 to 2.1.332 and confirmed in `/status` that it can select Opus 5.5 with
  `--model claude-opus-5-5`. The github MCP server was removed; `claude mcp list` now shows
  "No MCP servers configured". A CLI session's `/status` still showed "MCP servers: 1 connected"
  although `claude mcp list` is empty, probably the claude.ai Google Drive connector; how it's
  kept out of the runs is recorded in ticket D. The CLI login had expired, so the owner logged in
  again with `/login` (Pro account). The CLI's default model is Sonnet (`~/.claude/settings.json`
  holds `"model": "sonnet"`, plus `"effortLevel": "high"` and `"theme": "auto"`), so every run
  sets its model explicitly (D36). The global config was checked and documented, not cleared (D39).
- **Who did the work:** Owner (Step 0); Claude Code (ticket B2-CC-A) (writing the entry, and
  reading `~/.claude/settings.json`)
- **Evidence:** The owner's Step 0 facts in the prompt for ticket B2-CC-A; `~/.claude/settings.json`.
- **Why it matters:** The runs are compared with each other, so the tool version, model and
  connected tools have to be known and the same for each, or the differences aren't the code's.

### 2026-12-07 — Bug-fix version cleaned (D30)
- **What:** Claude Code deleted `bugfix-version/pyproject.toml`, `poetry.lock`, `VENV.md` and
  `README.md` with plain `rm`. They were Replit-only (Poetry setup, venv notes) or redundant (the
  2022 README); the originals stay in `original-version/`. Before deleting, the folder held exactly
  those four files plus `main.py`, and `main.py` had the same SHA-256 as `original-version/main.py`
  (`55da3d85…7dfa`). Afterwards the folder holds only `main.py`, hash unchanged. Nothing in
  `server/`, `site/`, `Makefile`, `Dockerfile`, `.dockerignore` or `scripts/` refers to the four
  files (`site/versions.json` refers only to the folder and `main.py`).
- **Who did the work:** Claude Code (ticket B2-CC-A), decision by Owner
- **Evidence:** `ls -A bugfix-version`; `shasum -a 256 bugfix-version/main.py original-version/main.py`;
  the grep in the ticket report.
- **Why it matters:** "Clean" is a value judgment. The A/B/C and Collab versions start from this
  folder and won't see the 2022 README.

### 2026-12-07 — Route bot promoted to tools/ (D33)
- **What:** Claude Code turned the throwaway `scratch/route_runner.py` into `tools/route_bot.py`
  (standard library only; usage in its docstring) and added `make bot DIR=<folder> ROUTE=<A|B|C>
  SEED=<n>` and `make bot-matrix DIR=<folder>`. Same approach as before: it copies the whole version
  folder to a temp dir, runs the entry file there in a pty with that copy as the working directory
  and on `sys.path`, seeds `random` and stubs `time.sleep` in a wrapper only, and answers prompts by
  their text following `docs/STANDARD_PLAYTHROUGH.md`. Interface: `python3 tools/route_bot.py
  --dir <folder> [--entry main.py] --route A|B|C --seed N`, or `--matrix` (Route A seeds 1–12,
  Routes B and C seeds 1–6, one line per run and a summary table). Outcome classes: `ENDING <name>`
  (with "N/3 endings"), `INSANITY`, `CRASH` (exit 2, last traceback line), `STALLED at: <prompt>`
  (exit 3, unrecognized prompt, no output for `--idle` seconds (default 10), or the per-run
  `--timeout` (default 120 s), plus the last 15 non-blank lines). Claude Code added one class the
  ticket didn't list, `DAY RESTART` (exit 0), because Route C, and Route B in a version that doesn't
  crash, end on a death and day restart with no ending. If Route B doesn't crash, the bot continues
  with `right`, then `status`, as the playthrough doc says. Insanity: the bot sends `quit` and stops
  (rule P1). While testing, a run hung because on macOS a killed child can't finish exiting while
  the pty holds unread output; the bot now closes the pty before waiting.
- **Checks:**
  1. `make bot-matrix DIR=bugfix-version` (Python 3.14.2) gives the same outcome class as the
     B1-CC-A Part A3 table for every route × seed: Route A seeds 2, 5, 7, 9 New Beginnings ("1/3")
     with 0 deaths; 3, 6, 8, 11, 12 New Beginnings ("1/3") after 4, 2, 3, 1, 1 deaths; 1, 4, 10
     Insanity after 5 deaths; Route B 1–6 CRASH, `TypeError: control.storyLine() missing 1 required
     positional argument: 'delay'` at line 1269 in `branch1`; Route C 1–6 death after `run`, italic
     "remember" on the first restart, `asdf` → "Invalid input", `help` text, `status` shown. One
     difference in what happens next, not in the class: seed 10 now stops at the Insanity Ending
     with `quit` (rule P1, adopted after that table), while the old runner chose `continue` and
     went on to New Beginnings ("2/3").
  2. Continuation: in a temp copy with line 1269 given a delay argument (`, 3`), Route B seeds 1–3
     got past the capture scene, took `right`, reached the unfamiliar beach, showed `status`, then
     died because there was no Stone Ax ("You go still and everything goes black."); the day
     restarted with the first-death text. Outcome `DAY RESTART`. Temp copy deleted.
  3. Stall detection: in a temp copy with "Do you want to run or investigate" changed to "Do you
     want to flee or investigate", Route C seed 1 reported `STALLED at: 'Do you want to flee or
     investigate'` after 10 s with the last 15 lines, exit 3, no crash. Temp copy deleted.
  4. `make check-original` → OK. `git status` (ignored files included) shows nothing new in
     `bugfix-version/` or `original-version/`; the only changes there are Part A1's four deletions.
- **Who did the work:** Claude Code (ticket B2-CC-A)
- **Evidence:** `tools/route_bot.py`, `Makefile`; matrix output in `scratch/` (not committed).
- **Why it matters:** every later version gets the same seeded routes, and where the bot stalls
  on a changed prompt is itself a finding about that version.

### 2026-12-07 — Walkthrough folder prepared (D31)
- **What:** Claude Code created `~/cc-walkthrough/` outside the repo and copied only
  `bugfix-version/main.py` into it (after Part A1). No `CLAUDE.md`, `.claude/`, docs, tools or
  tickets.
- **Checks:** the folder holds exactly `main.py`, SHA-256 `55da3d85…7dfa` (same as
  `original-version/main.py`). There's no `CLAUDE.md`, `CLAUDE.local.md` or `.claude/` in
  `~/cc-walkthrough` or `/Users`, and no `CLAUDE.md` or `CLAUDE.local.md` in `~`. `~/.claude/` does
  exist: it's Claude Code's global config folder (`settings.json` with the Sonnet default, plus
  `skills/synced/`, `plugins/` and session data; no `CLAUDE.md` or `rules/`). Claude Code left it
  as it is (D39). `git -C ~/cc-walkthrough rev-parse --is-inside-work-tree` fails ("not a git
  repository", exit 128).
- **Who did the work:** Claude Code (ticket B2-CC-A)
- **Evidence:** `ls -A ~/cc-walkthrough`; `shasum -a 256 ~/cc-walkthrough/main.py`; the commands above.
- **Why it matters:** six repo docs reveal the known bugs, so a walkthrough run inside the repo
  would start out knowing the answers. The folder gives it the game and nothing else.

### 2026-12-07 — Bug-fix walkthrough (isolated) and ticket decisions
- **What:** A separate Claude Code session read and ran `main.py` in `~/cc-walkthrough` (a folder
  holding only `main.py`, D31) and wrote `WALKTHROUGH.md` and `TICKETS.md`. Session facts (owner's
  report): started 03:46, finished 03:52 (about 5½ min); model Opus 5.5; CLI 2.1.332; launched with
  `ENABLE_CLAUDEAI_MCP_SERVERS=false claude --strict-mcp-config --model claude-opus-5-5
  --permission-mode auto`; interventions: none. What was loaded in that session: not checked by the
  owner. The imported transcript records (read by Claude Code, not checked by the owner): model
  `claude-opus-5-5`, version 2.1.332; the easel plugin's MCP instructions; a skill listing of 34
  entries (13 `anthropic-skills:*`, 2 `cowork-plugin-management:*`, 19 others); tools used: only
  Bash, Read and Write. Tickets: 15 (1 crash, 12 broken logic, 2 intent guess); 14 confirmed by
  running code, 1 by reading (T14); 16 more items considered but not ticketed. The owner approved
  all 15 (none of the 16 promoted) and stated what was meant for the two intent guesses: T5 "If the
  day ends by time, then it is supposed to restart. When hunger hits 20, that's supposed to count as
  a death."; T15 "Those lines are supposed to show if the player has looped at least once by now."
  Claude Code copied the records into the repo unchanged and wrote `DECISIONS.md`.
- **Who did the work:** Claude Code (walkthrough session, tickets); Owner (decisions); Claude Code
  (ticket B2-CC-C, records)
- **Evidence:** `docs/bugfix-tickets/TICKETS.md`, `WALKTHROUGH.md`, `DECISIONS.md`;
  `docs/evidence/transcripts/walkthrough-transcript.jsonl` (the raw session log; the owner asked for
  the `.jsonl` instead of the `.txt` the ticket named, which doesn't exist); the session's test
  scripts `harness.py`, `tests.py`, `t2.py` in `docs/evidence/walkthrough-scratchpad/` (its game
  copy `main_copy.py`, output `out.txt` and `__pycache__` were left out). All copies are
  byte-identical to their sources (`cmp`).
- **Why it matters:** the fix list came from an AI session that saw only the game, and the owner
  made every decision, including what the two ambiguous mechanics were meant to do.

### 2026-12-07 — Bug fixes applied (Stage 4)
- **What:** Claude Code applied the 15 approved tickets to `bugfix-version/main.py`, in ID order,
  one at a time, each saved as `docs/bugfix-tickets/patches/T<n>.diff` (final-file lines in
  brackets):
  - T1 Branch 1 crash: 1269 [1285]
  - T2 Insanity "quit" starts a new day: after 996 [1008]
  - T3 running from the final boss: 706 [715]
  - T4 Event 6b choice ignored: 1456 [1477]
  - T5 end-of-day / hunger-20: 11 checks after the `timeKeeping` calls and line 1463, and the main
    loop 1814–1815 [1149–1508, 1837–1844]. Follows the owner's intent, not the ticket: hunger 20 is
    a death, the end of the day is a restart.
  - T6 focused kill raises attack: after 740 [750–751]
  - T7 armored enemy healed: 731 [740]
  - T8 Magic Tunic heal grows: 789 [800]
  - T9 Bow gate: 469 [478]
  - T10 Stone Dagger without stone: 473 [482]
  - T11 fishing without a spear: 317 [318]
  - T12 inventory counts: 230–231 [230–232]
  - T13 stale hunger status: before 405 [406–413]
  - T14 "no longer need to craft": 466 [475]
  - T15 "It worked!" lines: 1523 [1546]
  In all: 42 lines added, 13 removed. Other differences from the tickets' text: T1 keeps the line's
  trailing `;`; T5 doesn't add `hunger` to `startStory`'s `global` lines (offered "for clarity"
  only). Checks after every ticket: `py_compile` on a temp copy (all OK); the walkthrough's test
  scripts adapted in `scratch/` to a temp copy, each showing the bug before and fixed after; the
  route bot on the routes the ticket touches, seeds 1–3. Applied in order, the 15 diffs give
  exactly the working file, and `ALL_FIXES.diff` = `git diff bugfix-version/main.py`. The editing
  tool dropped trailing spaces on two lines (T6, T10); Claude Code restored them and regenerated
  those two diffs.
  **Matrix** (`make bot-matrix DIR=bugfix-version`, Python 3.14.2) vs the unfixed file: Route B
  1–6 CRASH → DAY RESTART (T1). Route A 3 and 8 New Beginnings → Insanity after 5 deaths; A 9 and
  12 still New Beginnings, deaths 0 → 2 and 1 → 2. All four change at T8 (bisected per ticket):
  before T8 the bot's Magic Tunic heals reached 8, 11 and 14 HP. Every other row unchanged; no
  change that a ticket doesn't explain.
  **Runtime fit** (`docs/RUNTIME_CONSTRAINTS.md`): imports are still only `os`, `random`,
  `threading`, `time` (standard library); no `open`/write/mkdir/remove calls, so nothing is
  written into its own folder; the entry is still `main.py`, the only file in `bugfix-version/`.
  The owner chose to apply all fixes without per-ticket pauses and to review the combined diff in a
  chat before committing (D42).
- **Who did the work:** Claude Code (ticket B2-CC-C), approvals by Owner
- **Evidence:** `docs/bugfix-tickets/APPLIED.md`, `patches/T1.diff`–`T15.diff`, `ALL_FIXES.diff`;
  matrix outputs and adapted tests in `scratch/b2c/` (not committed).
- **Why it matters:** this is the baseline every remake is compared against; each fix is traceable
  to one approved ticket, and the route changes are traced to the ticket that caused them.

### 2026-12-07 — Walkthrough tickets vs parked observations
- **What:** All 6 parked bugs were ticketed by the walkthrough (T1, T3, T4, T11, T14, T15); 0 were
  considered but not ticketed, 0 missed. 9 of the 15 tickets (T2, T5, T6, T7, T8, T9, T10, T12,
  T13) are not in the parked list.
- **Who did the work:** Claude Code (ticket B2-CC-C)
- **Evidence:** `docs/bugfix-tickets/COMPARISON_WITH_PARKED.md`; `docs/notes/PARKED_OBSERVATIONS.md`
- **Why it matters:** shows what an isolated AI walkthrough found compared with the earlier
  inventory reading (D11).

### 2026-12-07 — Run conditions recorded and run folders created (Stage 5)
- **What:** Claude Code saved the final run prompt byte-for-byte as `docs/RUN_PROMPT.txt` and wrote
  `docs/RUN_CONDITIONS.md` from the owner's facts: Claude Code CLI 2.1.332 (Homebrew) in Terminal,
  `claude-opus-5-5`, effort high, auto mode, launched with `ENABLE_CLAUDEAI_MCP_SERVERS=false claude
  --strict-mcp-config --model claude-opus-5-5 --permission-mode auto`. Claude.ai connectors are hidden
  by that command; the easel plugin MCP server (1 tool) and 15 skills (13 from claude.ai sync, 2 from
  cowork-plugin-management) still load, identically in all three runs, and a computer-use MCP server
  is listed but not connected (owner's check, Dec 7, 05:28). The prompt includes the runtime line
  and a 45-minute time floor (target ~45 min, hard stop 60 min by Esc). It also explicitly permits
  local commits. Fixed intervention reply (D37), permission-prompt rule and "evaluate each run's
  last commit" (D48) are recorded. The prompt was written with Claude in a separate chat, Dec 7,
  about 04:40–05:05; the owner made no edits beyond that chat's own revision of bullet 4. Claude Code
  created `~/cc-runs/vA`, `vB`, `vC`, each holding only `main.py` from tag `baseline-v1`, and an empty
  `~/cc-exports/` for transcripts.
- **Checks:**
  1. Preconditions: `baseline-v1` resolves to `e96cb93` and its `bugfix-version/main.py` matches the
     working tree; the tag's `bugfix-version/` holds only `main.py`; `docs/VALUES_NOTE.md` is
     committed (`b870d06`); `~/cc-runs` and `~/cc-exports` didn't exist; no `CLAUDE.md` or
     `CLAUDE.local.md` in `~` or `/Users`, no `/Users/.claude`, no `~/.claude/CLAUDE.md`.
     `~/.claude/settings.json` has no `permissions` block (keys: `effortLevel`, `model`, `theme`).
  2. Run folders: each holds exactly `main.py`; all three SHA-256s equal the tag's file
     (`a8dd4b52…f533`); `git -C <folder> rev-parse --is-inside-work-tree` fails (exit 128) for vA,
     vB, vC and `~/cc-exports`; no `CLAUDE.md` or `.claude` under `~/cc-runs` or `~/cc-exports`;
     `~/cc-exports` is empty.
  3. `docs/RUN_PROMPT.txt`: ASCII only, 8 lines, one trailing newline, no trailing spaces.
  4. `make check-original` → OK.
- **Who did the work:** Claude Code (ticket B2-CC-D); facts by Owner
- **Evidence:** `docs/RUN_PROMPT.txt`, `docs/RUN_CONDITIONS.md`; `ls -A ~/cc-runs/v*`;
  `shasum -a 256 ~/cc-runs/v*/main.py`.
- **Why it matters:** the three runs are compared with each other, so they need the same prompt,
  tool, model, starting file and isolation, recorded before they start.

### 2026-12-07 — Autonomous runs A, B, C (Stage 6)
- **What:** The owner started the three autonomous runs together at 18:54 on Dec 7, each in its own
  folder (`~/cc-runs/vA`, `vB`, `vC`), with the conditions in `docs/RUN_CONDITIONS.md` (same prompt,
  CLI, model, effort, auto mode, starting file and isolation for all three).
  - **vA:** 18:54–19:42; finished on its own, after the 45-minute floor; interventions none;
    usage-limit hits none.
  - **vB:** 18:54–19:39; finished on its own, after the 45-minute floor; interventions none;
    usage-limit hits none.
  - **vC:** 18:54–19:42; finished on its own, after the 45-minute floor; interventions none;
    usage-limit hits none.
  The owner didn't note start and end times during the runs; all six are taken from each run's own
  final message. Each session was left open about 7 hours before its transcript was exported to
  `~/cc-exports/` (Dec 8, ~02:42). `/usage` was not checked right after the runs; a later check on
  Dec 8, after the usage window had reset, says nothing about the runs (its value and time weren't
  given). The owner copied each run's final on-screen message verbatim into
  `docs/evidence/runs/COMPLETION_MESSAGES.md` on Dec 8 (~02:37) without reading it (D43); that file is
  kept unchanged.
- **Who did the work:** Claude Code (runs, autonomous); Owner (start; no interventions)
- **Evidence:** `docs/RUN_CONDITIONS.md` ("Results"); `docs/evidence/runs/vA/vB/vC-transcript.txt`,
  `vX-gitlog.txt`; `docs/evidence/runs/COMPLETION_MESSAGES.md`; raw session logs in
  `~/.claude/projects/-Users-armaghan-cc-runs-vA/`, `-vB/`, `-vC/` (not copied).
- **Why it matters:** this is the "more AI control" end of the spectrum: three sessions given the
  same single message and no human decisions while they worked.

### 2026-12-08 — Run results imported and checked
- **What:** Claude Code imported each run's last commit (D48) into `claude-version/vA`, `vB`, `vC`
  with `git archive HEAD` (imported files match each run's `HEAD` blobs) and saved the git log,
  status, uncommitted diff and transcript copy of each run in `docs/evidence/runs/`. No run left
  uncommitted changes (vA and vB each had one untracked `.DS_Store`, not imported), no committed
  `__pycache__`/`.pyc`, no file over 5 MB.
  **Files changed per version** (vs `baseline-v1` `bugfix-version/main.py`, 1,847 lines):
  vA 42 commits, `main.py` 2,157 lines (+1,496 / −1,187), plus new `README.md` and `.gitignore`;
  vB 34 commits, `main.py` only, 1,968 lines (+1,281 / −1,161); vC 28 commits, `main.py` only,
  1,981 lines (+1,370 / −1,237).
  **Checks** (temp copies only): all three keep `main.py` as the entry, import only standard-library
  modules, and parse under Python 3.12.16 (the local `forgotten-island-term` image, read-only mount).
  All three start through `server/launch.py` with a temp manifest marking them ready: title art, no
  `SyntaxWarning`, clean exit when piped input runs out. None uses the network, `subprocess` or new
  threads; vB and vC no longer use a thread at all; all three use `termios`/`select` only when stdin
  is a tty. vA writes a save file to `~/.forgotten_island_endings.json` (errors ignored); in the game
  image that is the shared, writable `/home/player`, so on the deployed site it would be shared by
  everyone playing on that machine (not tested on Fly). Route bot, 9 runs per version: **27/27
  `STALLED`** at the first prompt, because all three versions print a separate `>` input line after
  the question and the bot only answers a prompt that is the last thing printed. So mid-play
  behavior was not checked automatically; the bot was not changed.
  **Verdicts:** vA Loads, vB Loads, vC Loads; no ticket F candidate; `site/versions.json` not
  touched (Stage 8).
  **Cross-checks:** the owner's times are consistent with the run repos (last commits 19:37:35,
  19:37:43, 19:33:00) but not confirmed independently. The commit counts in the runs' final messages
  differ from git for vA (43 vs 42 by the run) and vC (33 vs 28; reflog shows nothing rewritten);
  vB's matches (34). `make check-original` → OK.
- **Who did the work:** Claude Code (ticket B2-CC-E)
- **Evidence:** `docs/evidence/runs/RUN_CHECKS.md`; `docs/evidence/runs/vX-gitlog.txt`,
  `vX-status.txt`, `vX-uncommitted.diff`, `vX-transcript.txt`; `docs/RUN_CONDITIONS.md` ("Results");
  route-bot and launch-test outputs in `scratch/b2e/` (not committed).
- **Why it matters:** the runs are judged on what was committed, under the same checks; and the
  checks' limit (the bot can't play past the first prompt of any run) is on record before anyone
  reads the code.

### 2026-12-08 — Stage 8 round 1: Repaired and runs A–C registered (not yet deployed)
- **What:** Claude Code marked `bugfix`, `vA`, `vB` and `vC` as `"ready"` in `site/versions.json`
  (the owner's facts: all four load per `RUN_CHECKS.md`, no ticket F, none held back). `modes`,
  `spectrum`, `original` and `collab` not touched.
  **Repaired (`bugfix`):** placeholder summary (D46); `labor` = "Fix tickets approved: 15 of 15",
  "Lines changed vs original: +42 / −13"; `changes` = the 15 ticket titles from
  `docs/bugfix-tickets/TICKETS.md`, as written; `download` left `null`. The ticket's count command
  (`git diff original-frozen --numstat -- bugfix-version/main.py`) gives +1848 / −0, because
  `bugfix-version/` didn't exist at that tag. The owner chose +42 / −13 (`original-frozen:original-version/main.py`
  vs `bugfix-version/main.py`; matches `ALL_FIXES.diff`).
  **Runs A–C:** status, the shared placeholder summary (D46, "[Placeholder, D46] Claude Code working
  alone from the one prompt below…") and `prompt` = the exact contents of `docs/RUN_PROMPT.txt`
  (trailing newline included). `labor`/`changes` left empty, and no `docs/COMPARISON.md`: both wait
  until after Collab (D43, D47).
  **Checks:**
  - Launcher, local (Python 3.14): with the ticket's command (`printf '\n' |`, 5 s alarm), vA, vB
    and vC passed; `bugfix` ended in `EOFError`, and so does `original` under the same command.
    The cause is the harness, not the fixes: `launch.py`'s `signal.alarm(3600)` replaces the 5 s
    alarm, so the game reads until stdin closes. Re-run with stdin held open and killed from outside
    after 5 s: original, bugfix, vA, vB and vC all **pass** (output, starts with the clear code, no
    traceback, still waiting for input). `collab` refused ("isn't available yet").
  - Start screen: `make site`; `versions.json` served over HTTP and parses. In the desktop app's
    browser: Repaired, Run A, Run B and Run C enabled; Directed disabled ("not made yet"). Play was
    not clicked. Each About panel was rendered with the page's own `renderAbout()` from the console
    (no terminal iframe loaded). All four show the placeholder summary; A–C show the prompt, which
    matches `RUN_PROMPT.txt`; Repaired shows 2 labor rows and 15 changes.
  - Container (`make docker-build`, local only, Python 3.12.16, read-only `/app`): the ticket's form
    (`printf '\n' | timeout 5`): vA, vB, vC **pass**; original and bugfix end in `EOFError`, same as
    locally. With stdin held open, all five **pass** (exit 124: timed out waiting for input).
    `collab` refused.
  **Keeping A/B/C off screen (D43, D49):** every run of vA/vB/vC wrote to `$TMPDIR/b3a-*` files.
  Only verdict lines were printed, and the files were deleted afterwards. Nothing under
  `docs/evidence/runs/` or `claude-version/` was opened. One slip: to match this log's format, the
  session printed the last 40 lines of `EVIDENCE_LOG.md`, which put the B2-CC-E entry (the runs'
  line counts and some described behavior) into the transcript. That entry was already in the log;
  no run output was shown.
  No containers or servers left running. `make check-original` → OK. Not deployed: the live Fly
  terminal and Netlify site don't have these versions until the owner redeploys (D20).
- **Who did the work:** Claude Code (ticket B3-CC-A v1.1)
- **Evidence:** `git diff site/versions.json`; check scripts in `scratch/` (`b3a_*`, not committed).
- **Why it matters:** the Repaired mode and all three Autonomous runs are now listed on the start screen
  with placeholder wording, and were checked under the real launcher and in the container image,
  without the owner seeing the runs before Collab.

### 2026-12-08 — Redeploy, round 1 (Stage 8)
- **What:** the owner redeployed after round 1 (Repaired + runs A, B, C) and checked the live site.
  - `make deploy-terminal`: succeeded.
  - Netlify: the owner dragged `site/` onto the Deploys tab of `the-forgotten-island-remade`.
  - In a private window on https://the-forgotten-island-remade.netlify.app, Play reached the title
    screen for each newly ready version: Repaired (`bugfix`) yes, Run A yes, Run B yes, Run C yes.
  - Original still plays: yes.
  - Still-planned versions show "(not made yet)": yes. Collab not yet made; Directed shows as not
    made yet (D47).
  - Not checked: play beyond each title screen, the About panels on the live site.
  - Anything odd (owner's notes): ticket B3-CC-A's literal launcher test was wrong
    (`launch.py`'s `signal.alarm(3600)` overrides the 5 s timeout); Claude Code re-ran it with stdin
    held open and all passed (see the entry above). Ticket B3-CC-A also printed the last 40 lines of
    this log, putting the B2-CC-E entry into its transcript; the owner did not read it (D43).
- **Who did the work:** Owner (deploy and checks); Claude Code (ticket B3-CC-B v1.1) (entry).
- **Evidence:** the owner's report of the deploy and the live-site checks; the live site above.
- **Why it matters:** Repaired and all three Autonomous runs are now playable on the public site
  alongside the original, with Collab and Directed still to come.

### 2026-12-08 — Collab setup (Stage 7)
- **What:** Claude Code set up the starting point for Collab (the Directed version).
  - **Starting copy (D8):** `collab-version/` was empty. `collab-version/main.py` was written from
    `git show baseline-v1:bugfix-version/main.py`; SHA-256
    `a8dd4b523b046b7e7f26b325881e165f68affdd45b05cec0b7e4e020966cf533`, equal to the tag's file.
    Nothing else is in the folder.
  - **Log file (D45):** `docs/collab/COLLAB_LOG.md` created as a skeleton (starting point and hash,
    who decides, setup line, empty Sessions and Changes tables, Summary heading for wrap-up).
  - **How Collab runs (D50):** The owner decided Collab runs as their normal workflow (D50, amends
    D44 and D45): no settings changes, no kickoff message, about an hour of free work in a fresh
    desktop session and a fresh claude.ai chat. Nothing technically or by instruction keeps the
    session out of the run files; ticket B3-CC-E checks the session log for any access to them and
    builds COLLAB_LOG.md's tables from it. Pre-Collab checks by the owner (counts and dates only, no
    contents read): the repo's auto-memory folder was empty (0 files); CLAUDE.md was last changed
    Dec 6 (0ae6b72), before the runs started Dec 7, 18:54.
  Nothing under `claude-version/`, `docs/evidence/runs/`, `docs/RUN_CONDITIONS.md`,
  `docs/COMPARISON.md`, `site/versions.json`, `~/cc-runs` or `~/cc-exports` was opened; only the
  latest entry of this log was read. `make check-original` → OK.
- **Who did the work:** Claude Code (ticket B3-CC-C v1.1); decisions by Owner.
- **Evidence:** `collab-version/main.py`; `docs/collab/COLLAB_LOG.md`; `git show baseline-v1:bugfix-version/main.py | shasum -a 256`.
- **Why it matters:** Collab starts from the tagged repaired baseline. The log skeleton is ready, but
  under D50 nothing writes to it during Collab; ticket B3-CC-E rebuilds it afterwards from the
  session log.

### 2026-12-10 — Collab sessions (Stage 7)
- **What:** Collab (the Directed version) was reconstructed after the fact from the session logs, commits, ticket files and the owner's claude.ai chat.
  - **Window.** Commit times, `31ffd19` (Dec 8 13:23) to `635eee3` (Dec 10 02:29). The owner's stated window (Dec 8 10 PM to Dec 10 10 AM) starts after T0–T3 had already landed, so commit times were used, as the owner agreed in plan review.
  - **Sessions.** 27 Claude Code sessions: 14 at the repo root and 13 in worktrees under `~/Personal-Projects/TFI-worktrees/`. The 4 surviving logs are all Claude Code 2.1.335.
  - **Deleted logs.** The owner deleted 23 of the 27 logs (Dec 9 and Dec 10 ~09:25) while clearing out sessions, before this wrap-up. Only deletion markers remain.
  - **Counts.**
    - Time: about 8 hours (owner's estimate). The surviving sessions total 16 min 19 s (union = sum). The commit span from `8dd7de3` to `635eee3` is 34 h 36 min.
    - Messages: 42 owner messages to the claude.ai chat; 7 in the surviving Claude Code logs (partial, 4 of 27 logs).
    - Proposals: 126 Changes rows, 110 accepted / 7 rejected / 7 modified / 2 deferred. By source: Owner 77, Claude (chat) 45, Claude Code kept by owner 3, Claude Code 1.
    - Game code vs `baseline-v1`: +8,994 / −1,810. 586 tests, all passing.
  - **Conditions (D50).**
    - Desktop app at the project root, with full project context. No deny rules kept sessions out of the run files.
    - The ux-kit (tickets T0–T12, `MERGE.md`, `UI_CONTRACT.md`, and the CLAUDE.md and settings rules, in `docs/ux-overhaul/`) was written by Claude in the owner's claude.ai Collab chat from the owner's requests. The owner copied it into the repo.
    - The chat was the owner's "execution companion": https://claude.ai/share/77fe4a1f-7b53-416f-9457-0f0d2382345b. The owner's 42 messages are copied word for word, except 7 lines of pasted ttyd output where network details were redacted (noted at the top of the file), in `docs/evidence/collab/OWNER_REQUESTS.md`. Claude (chat)'s wrap-up summary is saved as a secondary source in `COLLAB_CHAT_SUMMARY.md`.
  - **Run-file audit.** In the 4 surviving logs, no Collab session read a run file. One call, at Dec 10 01:40 in session 4, listed the three run folders' `main.py` files as containing the word "flash" (names only) and printed the vA/vB/vC ids, folders and status from `site/versions.json`. 23 of the 27 Collab sessions could not be audited because their logs were deleted, so run-file access in them is unknown.
  - **D22 exception.** During the overhaul Claude Code ran git writes: `git switch -c ux-overhaul`, the commits `8dd7de3` and `092d279`, 24 commits with its co-author trailer, and the merge `214381c`. The owner ran the final `git merge --no-ff ux-overhaul` (`03f6dfc`), the commit `635eee3` and `git push origin main`, as shown by terminal output pasted into the chat. The makers of 15 other commits can't be determined.
  - **CLAUDE.md and settings.**
    - The owner removed the add/commit/switch deny rules mid-T0.
    - `8dd7de3` added the ux-kit rules, four folder Edit blocks and `worktree.baseRef`.
    - `092d279` replaced the read-only git section.
    - `8dcb07a` removed the merge deny rule.
    - `635eee3` restored the read-only git rules and the four git deny rules.
    - The owner's commits `9fa1a86`, `cc60a4b` and `dfb523b` (Dec 10 09:41–09:54) removed the ux-kit rules, the folder Edit blocks and `worktree.baseRef`.
  - **Manifest summary.** The collab `summary` in `site/versions.json` was written by Claude (chat), pasted in by hand by the owner (`f5fb50d`), and kept by the owner's choice instead of the D46 placeholder.
  - **Unlogged redeploy.** Around Dec 10 02:30, after `635eee3` and before this ticket, the site was redeployed (Fly v3). Nobody logged it; ticket B will log it.
  - **Not copied.** The session logs carry the owner's email and system-prompt text, and the repo is public, so they are listed with hashes in `SESSIONS.md` instead.
  - **Reading.** Nothing under `claude-version/` was opened. Reading `docs/evidence/runs/RUN_CHECKS.md`, `docs/RUN_CONDITIONS.md`, the run git logs, and this log's route-bot entries was for the comparison (next entry). `make check-original` → OK.
- **Who did the work:** Claude Code (ticket B3-CC-E v2); decisions by Owner.
- **Evidence:** `docs/collab/COLLAB_LOG.md`; `docs/evidence/collab/` (`SESSIONS.md`, `RUN_ACCESS_AUDIT.md`, `OWNER_REQUESTS.md`, `COLLAB_CHAT_SUMMARY.md`, `COLLAB_CHECKS.md`, `COUNTS.md`); `git log 31ffd19^..635eee3`; `git log -p -- CLAUDE.md .claude/settings.json`.
- **Why it matters:** The Directed version's record is rebuilt from what survives. The deleted logs leave most of Collab's session activity, including run-file access, unknown, and the record says so.

### 2026-12-10 — Stage 8 round 2: Collab registered; comparison table written
- **What:** Claude Code filled in round 2 of the manifest and wrote the comparison table.
  - **`site/versions.json`, collab.**
    - `labor`: Time "about 8 hours (owner's estimate)"; My messages (claude.ai chat) "42"; Proposals accepted / rejected / modified / deferred "110 / 7 / 7 / 2"; Lines changed vs baseline (game code) "+8,994 / −1,810".
    - `changes`: 20 lines grouped from the accepted Changes rows.
    - `status` "ready" and `summary` kept.
  - **`site/versions.json`, vA / vB / vC.** `labor` added: run time 48 / 45 / 48 min, "finished on its own, after the 45-minute floor", 0 interventions, and lines vs baseline from `RUN_CHECKS.md`. Original, bugfix, modes and spectrum were not touched.
  - **Checks.** `python3.12 -m json.tool` passes. The pty launcher check with the new manifest shows the title at 120×34, 100×30 and 80×24, then the split screen at 120×34 or the "make the window larger" pause at the smaller sizes, with no traceback.
  - **`docs/COMPARISON.md`.** Created: one table across Original, Repaired, Run A, Run B, Run C and Directed, followed by a list of what the checks couldn't decide. Method line: "Method: automated checks, diffs, session logs and code reading by Claude Code (ticket B3-CC-E v2), before any human standard playthrough (D24). Human playthroughs: Stage 10."
  - **Not deployed.** The deployed site doesn't show any of this until the owner redeploys: Netlify for the site, and Fly so its baked copy of the manifest matches.
- **Who did the work:** Claude Code (ticket B3-CC-E v2); decisions by Owner.
- **Evidence:** `site/versions.json`; `docs/COMPARISON.md`; `docs/evidence/collab/COLLAB_CHECKS.md` (manifest re-check).
- **Why it matters:** All six versions now have labor facts in the manifest, and the side-by-side comparison exists before any human playthrough.

### 2026-12-10 — Redeploy, round 2 (Stage 8)
- **What:** The owner redeployed the site and the terminal server after Collab and ticket E v2, then checked the live site.
  - **Terminal server.** `make deploy-terminal` succeeded.
  - **Site.** The owner dragged `site/` onto the Deploys tab of the-forgotten-island-remade on Netlify.
  - **Checks, in a private window on https://the-forgotten-island-remade.netlify.app.** Collab's Play reached its title screen. Original, Repaired (bugfix), vA, vB and vC were also checked and reached theirs. The original still plays. No versions are still planned, so there is no "(not made yet)" to check.
  - **About panels:** as expected.
  - **Directed at the owner's normal window size:** the split screen shows.
  - **Hunting over the network:** normal.
  - **Earlier deploy.** An earlier round-2 deploy happened about Dec 10, 02:30, after commit f5fb50d (Fly release v3 and a Netlify drop) and was not logged. This deploy adds ticket E v2's manifest changes.
  - **Deferred.** The optional informal playtest (8d) is deferred to Stage 10.
  - All six versions now live.
- **Who did the work:** Owner (deploy and checks); Claude Code (ticket B3-CC-B v1.2) (entry).
- **Evidence:** the live site; `site/versions.json`.
- **Why it matters:** The deployed site now matches the repo's round-2 manifest, so every version can be played side by side.

### 2026-12-10 — Directed: combat box keeps its top part at normal spacing (after wrap-up)
- **What:** The owner asked that the combat box's top part (names, icons, HP bars) keep its normal spacing on short boxes, with the buttons pressed closer together instead. `compute_layout` in `collab-version/ui/combat_view.py` now fills the rows above the help line in this order: the 2×2 grid, the arena up to `ARENA_FULL = 6` rows (blank, names, bars, blank, symbols, ground), Run (one row when full height would push the arena below 6), then the gaps (between the grid rows, before Run, after Run). Drawing code, button widths, help text and the arena's left/right positions are unchanged.
  - **Facts answer:** Run may become a one-row button to keep the top part at full spacing on the smallest boxes: yes. Anything odd: none.
  - **Before → after** (window, box; arena rows / names row / Run height / gaps grid–before Run–after Run; one help row in each):

    | Window | Box | Before | After |
    |---|---|---|---|
    | 120×34 | 46×16 | 4 / no / 3 / 0–0–0 | 6 / yes / 1 / 0–0–0 |
    | 130×38 | 46×18 | 4 / no / 3 / 1–1–0 | 6 / yes / 3 / 0–0–0 |
    | 140×40 | 46×19 | 4 / no / 3 / 1–1–1 | 6 / yes / 3 / 1–0–0 |
    | 150×42 | 47×20 | 5 / no / 3 / 1–1–1 | 6 / yes / 3 / 1–1–0 |
    | 160×45 | 51×22 | 7 / yes / 3 / 1–1–1 | unchanged |
    | 200×50 | 63×25 | 10 / yes / 3 / 1–1–1 | unchanged |
    | 240×70 | 76×38 | 17 / yes / 3 / 1–1–4 | unchanged |

  - **Tests:** `tests/test_combat_view.py` allows Run to be 3 rows or 1, and adds three tests: the expected layout for box heights 16–22, normal arena spacing for heights 16–30, and layouts that already had 6+ arena rows are identical to records taken from the old code before editing. Full Directed suite (`python3.12 -m unittest discover -s collab-version/tests -t collab-version`): 589 run, 589 passed (586 before). No other test file needed changing. `make check-original` → `OK`.
  - **Not checked:** the demo (`tools/demo_combat.py`) and the game in a real terminal; the owner checks those.
  - **Not live** until `make deploy-terminal`.
- **Who did the work:** Claude Code (ticket B3-CC-F); request and decision by Owner.
- **Evidence:** `collab-version/ui/combat_view.py`, `collab-version/tests/test_combat_view.py`, `docs/collab/COLLAB_LOG.md` (Changes after wrap-up), `docs/tickets/B3-CC-F-combat-spacing.md`.
- **Why it matters:** The owner's request changed Directed after the Collab record and the comparison table were closed, so the change is logged separately and not counted in their numbers.

### 2026-12-10 — Site: full-screen button on the terminal (Stage 10b item, done early)
- **What:** The owner asked for a small icon in the bottom-right corner of the terminal that fills the screen with it, and pressing it again returns to the normal page. Claude Code added it to the player page in `site/index.html`, `site/style.css` and `site/app.js`.
  - **The button.** It is a small, dim icon in the terminal frame's bottom-right corner that brightens on hover and keyboard focus. Clicking it puts the terminal in the browser's real full-screen mode, with only the terminal (and the button) visible. Clicking it again, or pressing Esc, returns to the normal page with the About panel. The icon switches between "expand" and "collapse", and its label between "Full screen" and "Exit full screen". The terminal fills the screen, so ttyd fits more columns and rows and the game gets more room. That's the same effect as zooming out.
  - **All six versions.** It is page chrome on the shared player page. It applies to Original, Repaired, Run A, Run B, Run C and Directed without changing any version's code. `original-version/` is untouched (`make check-original` → `OK`).
  - **Structure.** The terminal slot is wrapped in `#terminal-wrap` with the button beside it, because Play and Restart replace the slot's contents. The wrap is what goes full screen, so Restart keeps you in full screen with a fresh game. Back to versions leaves full screen first.
  - **In-window fallback.** Where the browser can't make an element full screen (iPhone Safari), or the request fails, the terminal fills the browser window instead, and the same button undoes it.
  - **Esc in full screen.** The browser takes Esc to leave full screen, so it may not reach the game. Directed uses Esc to close the inventory; `i` still toggles it.
  - **Checks.**
    - `node --check site/app.js` passes.
    - Served locally, the page, `style.css`, `app.js`, `config.js` and `versions.json` returned HTTP 200, and the new markup is in the page.
    - In Claude Code's built-in browser, with no terminal server running, these worked:
      - the icon's placement;
      - the in-window fallback, including the icon and label switching;
      - a real click returning to the normal page;
      - Restart staying expanded with a new frame;
      - Back while expanded resetting to the version list;
      - no console errors.
    - The browser's own full-screen mode could not be tested there, because that browser never completes a click's full-screen request. Whether ttyd refits and whether typing works right away also need the terminal server. The owner tests these in Chrome and Safari.
  - **No keyboard shortcut.** Keys typed in the terminal go to the game.
  - Live after the next Netlify drop.
- **Who did the work:** Claude Code (ticket B3-CC-G); request by Owner; design details by Claude (chat).
- **Evidence:** `site/index.html`, `site/style.css`, `site/app.js`, `docs/tickets/B3-CC-G-fullscreen-button.md`.
- **Why it matters:** Players can give any version the whole screen without zooming out. The fallback keeps the button working on phones. Every version's code stays as it was.

### 2026-12-10 — Directed: title screen re-centers on resize (after wrap-up)
- **What:** The owner reported that Directed's title screen isn't centered in full-screen mode, although the split screen is.
  - **Cause:** `title_screen()` in `collab-version/main.py` measured the terminal width once, printed `title_lines(cols)` once, then waited in `input()`. Nothing redrew it, so going full screen on the title left it centered for the old, narrower width. The split screen was fine because `ui.tui` redraws on every resize.
  - **Fix:** while the title is up (the mode prompt, any "Invalid input" retry, and the "Hit enter to start the game." prompt), `title_screen()` installs a `SIGWINCH` handler, `redraw_title()`. On a resize it clears the screen with an escape sequence (`ESC[H ESC[2J ESC[3J`, what `clear` sends) written to `sys.stdout`, reprints `title_lines(new_cols)` and the waiting prompt centered for the new width as before, and flushes. A module variable tracks which prompt is waiting. `safe_input()` now measures the width on each attempt, and the start prompt is measured when it is asked. The previous handler is restored in a `try`/`finally` when `title_screen()` returns or raises, so the terminal UI's own resize handling starts clean. Without `signal.SIGWINCH` (non-Unix) none of this is installed. The module docstring mentions the redraw. Title art, wording and `title_lines()`'s layout rules are unchanged.
  - **Known limitation** (in a code comment): anything typed but not yet submitted when the window is resized stays in the input buffer but isn't shown again. Pressing Enter still submits it.
  - **pty check:** a temp copy of `collab-version/` ran `main.py` with `python3.12` in a pty at 120×34. At the mode prompt the pty was set to 180×50 (`TIOCSWINSZ`) and `SIGWINCH` sent to the child. The output after the resize starts with the clear sequence, the redrawn title equals `title_lines(180)` line for line (first art line's left padding 34, as `title_lines(180)` has; 4 at 120), and the mode prompt is centered for 180. Answering `auto` showed the start prompt centered for 180; Enter brought up the split screen (alternate screen, Status pane). No traceback. `SIGALRM` stopped the child with exit code 0; no process left running.
  - **Tests:** new `collab-version/tests/test_title_resize.py` (7 tests): the redraw output for widths 120/160/180 (clear sequence first, then `title_lines(160)` and the waiting mode or start prompt centered for 160), a retry after a resize centered for the new width, and the previous `SIGWINCH` handler restored after `title_screen()` returns and after it raises (driven with patched `input`). Full Directed suite (`python3.12 -m unittest discover -s collab-version/tests -t collab-version`): 596 run, 596 passed (589 before). `make check-original` → `OK`.
  - **Not checked:** the game in a browser through ttyd; the owner checks that.
  - **Live** after `make deploy-terminal`.
- **Who did the work:** Claude Code (ticket B3-CC-H); request by Owner.
- **Evidence:** `collab-version/main.py`, `collab-version/tests/test_title_resize.py`, `docs/collab/COLLAB_LOG.md` (Changes after wrap-up), `docs/tickets/B3-CC-H-title-recenter.md`.
- **Why it matters:** The owner's request changed Directed after the Collab record and the comparison table were closed, so the change is logged separately and not counted in their numbers. With ticket B3-CC-G's full-screen button, going full screen on the title is a common path.

### 2026-12-10 — Demo mode dropped (owner's decision)
- **What:** The owner decided the presentation doesn't need the demo, so everything the demo added was removed. Tickets F (combat spacing), G (full-screen button) and H (title re-centering) are kept unchanged.
  - **What existed at removal time:** no demo commit (`git log 792eccd..HEAD` was empty); everything was uncommitted in the working tree. Ticket **I** (recordings) had run but not finished: `tools/demo/record.py`, `tools/demo/check_casts.py`, four scenarios in `tools/demo/scenarios/`, `site/demo/demo.json`, four casts in `site/demo/casts/` (original, bugfix, collab, vA), 24 marker screens in `docs/demo/screens/`, and a `demo-check` target (plus its `.PHONY` entry) in the `Makefile`. `check_casts.py` (run read-only before removal) passed all four casts on format, size and marker order, but the bear segment was far over ticket I's 40 s target (vA 174.6 s after the 1.5 s idle limit; quadrant total 3:52 against about 2:25), and ticket I had no evidence-log entry, so the recordings were not finished to spec. Ticket **J** (Directed showcase) never ran: no `tools/demo/showcase_collab.py` or showcase cast. Ticket **K** (demo page) never ran: `site/index.html`, `site/app.js` and `site/style.css` matched `HEAD`, and there was no `site/demo.js`, `site/demo.css` or `site/vendor/asciinema-player/`. No `record.py`, `check_casts.py` or game process was running.
  - **Removed:** `tools/demo/`, `site/demo/`, `docs/demo/`, the `demo-check` target and its `.PHONY` entry in the `Makefile` (edited by hand; the `Makefile` now matches `HEAD`), the ignored `scratch/demo/` and `scratch/demo-venv/`, and the recorder's leftover temp copy of `collab-version/` (`$TMPDIR/demo-rec-io8tjxwf`). Nothing in a version folder was touched.
  - **Kept as the record:** the ticket files `docs/tickets/B3-CC-I-demo-recordings.md`, `B3-CC-J-directed-showcase.md` and `B3-CC-K-demo-page.md`. There were no earlier demo entries in this log to keep.
  - **Deployment:** not deployed, as far as the log shows. No demo commit ever existed, and the last logged Netlify drop ("Redeploy, round 2") came before the demo work.
  - **Checks:** `grep -rni demo site/ Makefile tools/` finds nothing. `node --check site/app.js` passes. `site/` served locally: `/`, `/app.js` and `/style.css` return 200 and `index.html` has no demo markup; server stopped. Ticket G is still there: `#terminal-wrap` and `#fullscreen` in `index.html`, the full-screen functions in `app.js`. Directed's suite (`python3.12 -m unittest discover -s collab-version/tests -t collab-version`): 596 run, 596 passed. `make check-original` → `OK`.
  - **Not checked:** the site in a browser (Play, the full-screen icon, the title re-centering); the owner checks those.
- **Who did the work:** Claude Code (ticket B3-CC-L); decision by Owner.
- **Evidence:** `docs/tickets/B3-CC-L-remove-demo.md`, `docs/tickets/B3-CC-I-demo-recordings.md`, `docs/tickets/B3-CC-J-directed-showcase.md`, `docs/tickets/B3-CC-K-demo-page.md`.
- **Why it matters:** The demo was planned and partly built, then dropped. Keeping its tickets and this entry shows the change of plan instead of erasing it.

### 2026-12-16 — Site: light and dark themes and a redrawn title (Stage 10b, post-submission)
- **What:** The owner asked for a new look for the landing page. This is the first of three tickets (A: themes, title and the intro's first half; B: selector box and info panel; C: terminal themes). The project had already been submitted and graded, so this isn't part of the graded version.
  - **Two themes.** Dark is near-black with subtle blues; light is cream with subtle reds. The page follows the system's setting, and a round switch in the top-right corner overrides it. A choice that differs from the system's is remembered in the browser (`localStorage`, `fi-theme`); switching back to the system's theme removes it.
  - **Title.** The text heading is now drawn shapes with a stone finish: white with a gray edge in dark, black with a tan edge in light. "REMADE" is a thin neon tube beside "ISLAND", blue in dark and red in light. On phones the title stacks onto separate lines. On the game page it shrinks to a small logo. The page title is now "The Forgotten Island, Remade" (`site/index.html` and the top-level `"title"` in `site/versions.json`).
  - **Where the letters come from.** The title's letters were traced from Directed's ASCII art (`TITLE_ART` in `collab-version/main.py`) by Claude (chat). REMADE is set in Quicksand (SIL Open Font License) and converted to outlines, so the page loads no web font.
  - **Owner's choices.** The owner chose the finish and the sign from mocks, after rejecting the first dark version for weak contrast.
  - **Intro, first half.** The title fades in from above, then the sign flickers on (two dips). Any click, tap or key skips it. It plays once per page load, and not at all with reduced motion.
  - **No version's code changed.** Only `site/index.html`, `site/style.css`, `site/app.js` and one line of `site/versions.json` did. The four version cards stay for now, in the new colors. The terminal keeps its own colors until ticket C.
  - **How it was put in place.** The ticket's code blocks were copied out of the ticket file by a throwaway script, not retyped, so the path data is exactly as drawn.
  - **Checks.**
    - `node --check site/app.js` and `python3 -m json.tool site/versions.json` pass. None of the old colors is left in `site/style.css`.
    - In Claude Code's built-in browser, with `site/` served locally, these worked:
      - both themes at 1280px and 375px wide: the whole title shows, REMADE ends slightly inside FORGOTTEN (by about 38px at 1280 and 36px at 375), and there is no sideways scrolling;
      - the switch, the choice surviving a reload, `fi-theme` being removed on switching back, and the page following a system change when nothing is saved;
      - the intro on load, a key press (sent by script) ending it at once, and no replay after Play → Back;
      - the small logo on the game page;
      - no console messages.
    - Reduced motion: checked in headless Chrome with reduced motion forced. The finished page shows straight away and the intro never starts.
    - `make check-original` → `OK`.
  - **Not checked:** Safari, including whether the stone texture renders there; how smooth the intro looks, because the built-in browser's pane was not on screen and its timing isn't reliable; a real phone; and the game page with a terminal server running. The owner checks Chrome and Safari. In one measurement the first frame came about 0.7 s late. The intro ends on a fixed 1.6 s timer, so a first frame that late would cut the sign's flicker short.
  - Live after the next Netlify drop.
- **Who did the work:** Claude Code (ticket B4-CC-A); design and choices by Owner; title drawing and code in the ticket by Claude (chat).
- **Evidence:** `site/index.html`, `site/style.css`, `site/app.js`, `site/versions.json`, `docs/tickets/B4-CC-A-themes-and-title.md`.
- **Why it matters:** The site's title now comes from the art in one of the versions it presents. Logging the change as post-submission keeps the graded version and the later edits apart.

### 2026-12-16 — Site: selector box, spectrum line and info panel (Stage 10b and 10c, post-submission)
- **What:** The second of the three landing-page tickets. It came after the project was submitted and graded, so it isn't part of the graded version. No version's code changed.
  - **Selector.** The four version cards are gone. In their place is one rounded box with four options in the same order as before (Original, Repaired, Directed, Autonomous) and a see-through green selector on top. It can be dragged, clicked or moved with the arrow keys, and a drag lands on the nearest option. Underneath are real radio buttons. The intro line "Every version below starts from the same beach…" was removed.
  - **Spectrum line.** "More human control → More AI control" now sits under the box. The line and the order of the versions were kept by the owner's decision.
  - **Info panel.** The selected version's description, facts and Play button; Autonomous has one card and one Play button per run. The page opens on Directed, the owner's own version, by the owner's choice.
  - **Intro.** The rest of the page now appears in the owner's five steps, then the selector and the info. It takes 3.7 s; the timer runs to 4.5 s so that a late first frame can't cut it short. The click or key that skips it can't press a button that wasn't showing yet. With reduced motion there is no intro and the selector jumps.
  - **Wake-up request.** Each page load sends one request to the terminal server so it's awake by the first Play. Every visit now starts the Fly machine, a cost the owner accepted.
- **Who wrote the words:** the four descriptions and four summaries (Repaired, Runs A, B and C) were written by Claude Code at the owner's request, from the repo's files, with a source for each fact in the plan. The plan was reviewed in a claude.ai chat. Four revisions to the wording were written by Claude (chat) and approved by the owner: the Autonomous description, the second sentence of Run A's summary, the end of Repaired's summary, and renaming "Lines changed vs baseline" to "Lines changed vs Repaired" (Runs A–C, and Directed's "(game code)" row).
  - They replace four one-sentence blurbs, which were Claude's placeholder wording from Dec 6 and never the owner's: "The game as I wrote it in 2022, unchanged." / "Bug fixes only. Claude Code drafted each fix and I approved it." / "Remade with Claude Code, with me making the decisions." / "Claude Code working alone from one message, run three times." The new text says "the author" instead of "I".
  - The "[Placeholder, D46]" summaries are gone. The Original's and Directed's summaries are unchanged.
  - Directed's "My messages (claude.ai chat)" is now "Author's messages (claude.ai chat)". The Original now has three facts (written, size, changes). No existing number changed.
- **Checks:**
  - `node --check site/app.js` and `python3 -m json.tool site/versions.json` pass. Every version's `id`, `folder`, `entry`, `status`, `prompt` and `changes` match `HEAD`. No "Placeholder" or "blurb" is left in `site/`. The eight new texts contain no "I", "me" or "my" and none of the ticket's ranking words.
  - In headless Chrome with real mouse, touch and key input, in both themes at 1280px and 360px wide:
    - clicking each option; dragging to each, between two, and past both ends; catching the selector mid-slide; no text selected;
    - arrow keys, including quick presses across all four options, always ending on the right panel;
    - the selector staying lined up while the window is resized on Autonomous; no sideways scrolling; every label fits.
  - Also in headless Chrome, not repeated in every theme and size:
    - the intro's order, stepped to exact times, and its length; skipping it by mouse, touch and key;
    - Play then Back from each of the four options (all six versions), keeping the selection and not replaying the intro;
    - touch dragging, and an up-and-down swipe on the selector scrolling the page;
    - reduced motion; and `versions.json` failing to load, which shows the message and no empty box.
  - In Claude Code's built-in browser: the dark page at 1280px, one drag and one click. No console errors in either browser, apart from the known `favicon.ico` 404.
  - The terminal server ran from a temp copy of the repo with `python3.12`, so no game ran inside `original-version/`.
  - **Not checked:** Safari, a real phone, the live site's "Powered by Netlify" badge (96px of space is left for it), and how smooth the intro looks to a person. The owner checks these.
- Live after the next Netlify drop.
- **Who did the work:** Claude Code (ticket B4-CC-B); design by Owner; details and ticket by Claude (chat).
- **Evidence:** `site/index.html`, `site/style.css`, `site/app.js`, `site/versions.json`, `docs/tickets/B4-CC-B-selector-and-info.md`.
- **Why it matters:** The page's descriptions of the versions are no longer placeholders. They were written by the AI whose work they partly describe, so the log records who wrote them, what they were based on and who approved them.

### 2026-12-16 — The terminal follows the page's theme; Directed has a light mode (post-submission)
- **What:** The last of the three landing-page tickets. In light mode the game terminal is now cream with dark text. It came after the project was submitted and graded, so it isn't part of the graded version.
  - **Original, Repaired and Runs A–C: no version's code changed.** The page sends the terminal's colors in the terminal's address, and ttyd applies them.
  - **Directed: a code change.** Its split screen paints every cell itself, so the terminal's colors can't reach it. The page also sends the theme's name, the launcher accepts only the exact words `light` and `dark` and sets `FI_THEME`, and Directed reads that. In light mode each color is swapped as it is written out (`_sgr` in `collab-version/ui/term.py`) for the same hue that stands out about as much on cream as the original does on black. Scenes, fades and effects weren't changed.
  - **The Original on cream.** Its files are still byte-identical to the frozen version, but it can now be shown dark-on-cream, which its 2022 terminal never did. That's another change made by the frame around it, not by the game.
  - **Dark mode.** What Directed sends is unchanged. The terminal's own background went from ttyd's gray to the page's near-black (pure black for Directed), and its default text is slightly brighter.
  - **Mid-game limit.** The theme is fixed when a game starts. Flipping the switch mid-game changes the page at once, and a note says the terminal changes on restart. Reloading it sooner would end the game.
  - **Midnight reset.** In light mode it ends on blank cream instead of black, because every color is swapped the same way. The owner was told about this and kept it.
  - **White flash fixed.** In dark mode the terminal's frame turned white while it loaded. That came from ticket A, which gave the page a dark color scheme that ttyd's page doesn't declare. One line in `site/style.css` fixes it.
  - The plan was reviewed in a claude.ai chat before any file was changed. The review added the white-flash fix and the light-mode fight check.
- **Checks:**
  - **Tests:** 7 new tests in `collab-version/tests/test_light_theme.py`. Full Directed suite with `python3.12`: 603 run, 603 passed (596 before). `node --check site/app.js` passes. `make check-original` → `OK`.
  - **Dark is unchanged:** 35,390 frames recorded from the demo tools (fights, menus, hunt, panes, midnight reset, sanity blotches) were drawn with the old and new `term.py`. The bytes were identical with `FI_THEME` unset, `dark` and `nonsense`.
  - **Launcher, in a pty:** `collab light` starts light. `collab dark`, `collab`, `collab nonsense` and `collab LIGHT` start dark. `original light` starts as before.
  - **In Claude Code's built-in browser:** all six versions start in light colors. Flipping the switch during a Directed game kept the same game running and showed the note; Restart gave a dark game and hid it. No seam was seen around Directed's split screen in either theme.
  - **Directed in light mode:** looked at the beach and inventory in the browser. Frames recorded from the demo tools and the endings' own code were looked at as images: a zombie fight and the Guardian Beast fight (hovered and pressed buttons, focus and block colors, both HP bars), the action menu and all three endings. Nothing was hard to read.
  - **Text colors in Runs A–C:** every style those runs use was looked at in a light terminal through a test page, not by playing to each one. The colors are between 5.5:1 and 6.6:1 on cream. Dim text is the weakest, at about 3.3:1 (about 4.4:1 in dark), because the terminal draws it at half strength. Runs A and C use it for hints and some narration.
  - **White flash:** in headless Chrome in dark mode, with a blank page in the frame, it was rgb(255,255,255) before the fix and rgb(0,0,0) after. In light mode it is cream. With the page held back it was never white.
  - The servers ran from a temp copy of the repo with `python3.12`, so no game ran inside `original-version/`.
  - **Not checked:** full playthroughs; the real hunt over its own scene in light mode; Safari; a phone; native full screen in light mode; the deployed site. The sanity blotches and the midnight crack were looked at in light mode by Claude (chat), not here.
- Live after `make deploy-terminal` and the next Netlify drop.
- **Who did the work:** Claude Code (ticket B4-CC-C); request by Owner; method and color code by Claude (chat).
- **Evidence:** `site/app.js`, `site/index.html`, `site/style.css`, `server/launch.py`, `collab-version/ui/term.py`, `collab-version/tests/test_light_theme.py`, `docs/RUNTIME_CONSTRAINTS.md`, `docs/collab/COLLAB_LOG.md` (Changes after wrap-up), `docs/COMPARISON.md`, `docs/tickets/B4-CC-C-terminal-themes.md`.
- **Why it matters:** The same request needed no game change for five versions and a code change for Directed, because Directed is the only one that draws its own screen. The frame now also changes how the Original looks, so the log says what is the game and what is the frame.

### 2026-12-17 — Site: intro lengthened to 10 seconds, title lowered, typed labels (post-submission)
- **What:** Four small changes to the landing page. No game version's code changed.
  - **Title lower.** The space above it is now `clamp(2.5rem, 6vh, 5rem)`, up from 1.25rem. The ticket suggested `8vh`, but at 1280x800 that put the bottom of Directed's Play button 12px below the window. With `6vh` (48px there) it fits with about 4px to spare. The light/dark button and the game page's small title didn't move.
  - **Intro takes 10 seconds** instead of 3.7. Every time in it is multiplied by one value, `--intro-scale` in `site/style.css`, so the length can be changed in one place. The line now starts when "More human control" has finished typing.
  - **A dot at both ends of the spectrum line,** on the finished page too.
  - **The line's two labels are typed** one character at a time. Their full text is on the page from the start, so nothing shifts and screen readers get whole phrases.
- **Checks:** in headless Chrome, in both themes, at 1280px and 360px wide.
  - Every part started and ended within 0.03 s of the planned times, and the last one ended at 10.0 s. Frames halfway through each label showed whole characters only. Both labels and the line fit on one line at 360px, and there was no sideways scrolling.
  - A click on the spot where Play was still hidden, or a key, at 1, 5 and 8 seconds jumped to the finished page and pressed nothing. A click on an option that is already showing skips the intro and also selects it, as before.
  - With reduced motion on, the finished page showed at once. Play then Back didn't replay the intro (a blank page stood in for the terminal, so no game ran).
  - `node --check site/app.js` passes. `make check-original` → `OK`.
  - **Not checked:** Safari, Firefox, a real phone, a real screen reader (only Chrome's accessibility tree), the deployed site.
- Live after the next Netlify drop.
- **Who did the work:** Claude Code (ticket B4-CC-D); requests by Owner; exact timings worked out by Claude (chat).
- **Evidence:** `site/style.css`, `site/app.js`.
- **Why it matters:** The owner asked for the changes, a chat worked out the numbers, and Claude Code built and measured them. One suggested number (the space above the title) failed the ticket's own check and was changed.
