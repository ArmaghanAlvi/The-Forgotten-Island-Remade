# B1-CC-B — Launcher, manifest and start screen (local)

**Breakdown 1:** Step 2, part 2b · **Run by:** Claude Code · **Commits:** none (the owner commits)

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

## Run mode: **Auto mode**

**Why auto:** the code below was already written and tested by Claude (chat). The task is to place it, wire up `make` targets, and run local tests. Nothing is deployed and no accounts are touched.

Start Claude Code in auto mode (Shift+Tab cycles the modes), give the prompt below, and let it run to the end.

## How to run this ticket (for me, the owner)

1. **Before this ticket:** Step 1 is committed, and part 2a is done: ttyd is installed (`brew install ttyd`) and the bare original worked in your browser.
2. Start a **fresh** Claude Code session at the repo root.
3. Prompt: `Do the ticket at docs/tickets/B1-CC-B-launcher-and-start-screen.md. Follow its ground rules exactly.`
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

The game runs in the browser through **ttyd**, which serves a terminal page (xterm.js) and gives each connection its own real terminal process. The version to run comes from the URL (`?arg=<id>`), which ttyd passes as an argument when started with `-a`. That input is **untrusted**, so a launcher only starts versions marked `"ready"` in a manifest. The launcher is also the one place that lists every web-specific runtime setting.

The **start screen** is a static site that reads the same manifest, shows four modes along a "human control ↔ AI control" spectrum, and loads the chosen version in an iframe pointing at the terminal server. Each Play or Restart creates a new iframe, so each one gets a fresh game process. Claude (chat) tested the launcher with Python 3.13 on Linux and render-tested the site in headless Chromium. The owner is on **macOS**.

---

## Part B1 — Launcher, manifest, `serve-terminal`

1. **`server/launch.py`**: use the reference below as is, unless a check fails (explain any change).
2. **`site/versions.json`**: the reference below. The text fields are the owner's to rewrite later. **Don't edit them.**
3. **`Makefile`:** add `serve-terminal` to `.PHONY` and append:

```makefile
# Run the browser terminal locally. Open http://localhost:7681/?arg=original
serve-terminal:
	ttyd -p 7681 -W -a -m 10 \
		-t disableLeaveAlert=true -t disableReconnect=true -t fontSize=14 \
		-t titleFixed="The Forgotten Island" \
		python3 server/launch.py
```

4. **Test the launcher directly**, in `scratch/` or a temp dir:
   - `python3 server/launch.py bugfix` and `python3 server/launch.py 'nonsense; rm -rf /'` → the "isn't available yet" message, exit 1.
   - Path escape: in a **temp copy** of the repo layout (never the real manifest), an entry with `"folder": "../../etc", "entry": "passwd", "status": "ready"` → the "files are missing" message, exit 1.
   - `printf 'manual\n' | <timeout 3> python3 server/launch.py` → output starts with the screen-clear code and the title art, with no `SyntaxWarning`. macOS has no `timeout` by default; use `gtimeout` if installed, or a Python/`perl -e alarm` wrapper.
   - Session limit: in a temp copy with `SESSION_LIMIT = 1`, the process is killed by SIGALRM after about 1 s (exit status 142 from the shell).
5. **Through ttyd:** start `make serve-terminal` in the background, confirm `curl -s http://localhost:7681/` returns HTML, then stop it. If ttyd is missing or rejects a flag (older versions lack `-W`), report the version and stop. Don't install anything.

**Reference: `server/launch.py`**

```python
#!/usr/bin/env python3
"""Web adapter: starts one version of the game inside the browser terminal.

ttyd runs:  python3 server/launch.py <version-id>
The version id comes from the page URL (?arg=<id>), so it is untrusted.
Only ids listed in site/versions.json with "status": "ready" are accepted.

This file never edits game files. Every runtime setting it applies is
listed here so docs/RUNTIME_CONSTRAINTS.md can cite it:
  - TERM=xterm-256color      so the game's os.system("clear") works
  - -W ignore::SyntaxWarning hides two compile-time warnings that Python
                             3.12+ prints for backslashes in the ASCII art
  - working directory        the version's own folder
  - session limit            the game is ended after SESSION_LIMIT seconds
"""
import json
import os
import signal
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MANIFEST = REPO / "site" / "versions.json"
SESSION_LIMIT = 60 * 60  # one hour; an abandoned tab can't hold a process forever


def fail(message):
    print(message)
    print("\nGo back to the start page and choose another version.")
    sys.exit(1)


def main():
    versions = {v["id"]: v for v in json.loads(MANIFEST.read_text())["versions"]}
    version_id = sys.argv[1] if len(sys.argv) > 1 else "original"
    version = versions.get(version_id)
    if version is None or version.get("status") != "ready":
        fail(f"The version '{version_id}' isn't available yet.")

    folder = (REPO / version["folder"]).resolve()
    entry = (folder / version.get("entry", "main.py")).resolve()
    if REPO not in entry.parents or not entry.is_file():
        fail(f"The version '{version_id}' is listed, but its files are missing.")

    os.chdir(folder)
    os.environ["TERM"] = "xterm-256color"
    signal.alarm(SESSION_LIMIT)  # the pending alarm carries over into the game
    os.execv(sys.executable,
             [sys.executable, "-W", "ignore::SyntaxWarning", str(entry)])


if __name__ == "__main__":
    main()
```

**Reference: `site/versions.json`**

```json
{
  "title": "The Forgotten Island",
  "spectrum": { "left": "More human control", "right": "More AI control" },
  "modes": [
    {
      "id": "original",
      "label": "Original",
      "blurb": "The game as I wrote it in 2022, unchanged.",
      "versions": ["original"]
    },
    {
      "id": "repaired",
      "label": "Repaired",
      "blurb": "Bug fixes only. Claude Code drafted each fix and I approved it.",
      "versions": ["bugfix"]
    },
    {
      "id": "directed",
      "label": "Directed",
      "blurb": "Remade with Claude Code, with me making the decisions.",
      "versions": ["collab"]
    },
    {
      "id": "autonomous",
      "label": "Autonomous",
      "blurb": "Claude Code working alone from one message, run three times.",
      "versions": ["vA", "vB", "vC"]
    }
  ],
  "versions": [
    {
      "id": "original",
      "label": "Original",
      "folder": "original-version",
      "entry": "main.py",
      "status": "ready",
      "summary": "Written on repl.it in 2022. Runs here byte-for-byte unchanged; the only differences are in the web terminal around it.",
      "download": "downloads/the-forgotten-island-original.py",
      "labor": null,
      "prompt": null,
      "changes": []
    },
    {
      "id": "bugfix",
      "label": "Repaired",
      "folder": "bugfix-version",
      "entry": "main.py",
      "status": "planned",
      "summary": null,
      "download": null,
      "labor": null,
      "prompt": null,
      "changes": []
    },
    {
      "id": "collab",
      "label": "Directed",
      "folder": "collab-version",
      "entry": "main.py",
      "status": "planned",
      "summary": null,
      "download": null,
      "labor": null,
      "prompt": null,
      "changes": []
    },
    {
      "id": "vA",
      "label": "Run A",
      "folder": "claude-version/vA",
      "entry": "main.py",
      "status": "planned",
      "summary": null,
      "download": null,
      "labor": null,
      "prompt": null,
      "changes": []
    },
    {
      "id": "vB",
      "label": "Run B",
      "folder": "claude-version/vB",
      "entry": "main.py",
      "status": "planned",
      "summary": null,
      "download": null,
      "labor": null,
      "prompt": null,
      "changes": []
    },
    {
      "id": "vC",
      "label": "Run C",
      "folder": "claude-version/vC",
      "entry": "main.py",
      "status": "planned",
      "summary": null,
      "download": null,
      "labor": null,
      "prompt": null,
      "changes": []
    }
  ]
}
```

---

## Part B2 — Start screen

1. **`site/index.html`, `site/style.css`, `site/app.js`, `site/config.js`** from the references below. Leave the `YOUR-APP-NAME` placeholder in `config.js`; ticket C fills it in. Locally the page automatically uses `http://localhost:7681`.
2. **`Makefile`:** add `site` and `serve-site` to `.PHONY` and append:

```makefile
# Copy in the files the static site needs that live outside site/.
site:
	@mkdir -p site/downloads
	@cp original-version/main.py site/downloads/the-forgotten-island-original.py
	@echo "site/ is ready to serve or deploy."

# Serve the start screen locally. Open http://localhost:8000
serve-site: site
	python3 -m http.server 8000 --directory site
```

3. **Test:**
   - `node --check site/app.js site/config.js`, if Node is available.
   - `make site`, then confirm `site/downloads/the-forgotten-island-original.py` has the same SHA-256 as `original-version/main.py`, and that `git status` doesn't show `site/downloads/` (it's gitignored).
   - Serve `site/` in the background. If Playwright or another headless browser is **already** available (don't install one), check: four mode cards; only Original's button is enabled; clicking it creates an iframe with `src` = `http://localhost:7681/?arg=original`; the About panel shows the summary and a download link; Back removes the iframe; no page errors. Otherwise use `curl` and say what's unchecked. Stop the server.

**Reference: `site/index.html`**

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>The Forgotten Island</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <header>
    <h1 id="title">The Forgotten Island</h1>
    <p class="lede">Every version below starts from the same beach. Choose one to play.</p>
  </header>

  <main>
    <section id="chooser" aria-label="Versions">
      <div class="spectrum" aria-hidden="true">
        <span id="spectrum-left"></span>
        <span class="spectrum-line"></span>
        <span id="spectrum-right"></span>
      </div>
      <div id="modes" class="modes"></div>
      <p id="load-error" class="error" hidden></p>
    </section>

    <section id="player" hidden aria-label="Game">
      <div class="player-bar">
        <h2 id="now-playing"></h2>
        <div class="player-actions">
          <button type="button" id="restart">Restart this version</button>
          <button type="button" id="back">Back to versions</button>
        </div>
      </div>
      <p class="hint">Click inside the terminal before typing.</p>
      <div class="player-body">
        <div id="terminal-slot" class="terminal-slot"></div>
        <aside id="about" class="about" aria-label="About this version"></aside>
      </div>
    </section>
  </main>

  <script src="config.js"></script>
  <script src="app.js"></script>
</body>
</html>
```

**Reference: `site/style.css`**

```css
:root {
  --bg: #0f1412;
  --panel: #18201c;
  --line: #2c3a33;
  --text: #e6ede8;
  --muted: #9aaba2;
  --accent: #d9b45a;
  font-family: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  line-height: 1.5;
}

header, main { max-width: 1400px; margin: 0 auto; padding: 1.25rem 1.5rem; }
h1 { margin: 0 0 0.25rem; color: var(--accent); font-size: 1.8rem; }
.lede, .hint, .muted { color: var(--muted); }
.error { color: #f08a7e; }

.spectrum {
  display: flex;
  align-items: center;
  gap: 1rem;
  color: var(--muted);
  font-size: 0.9rem;
  margin-bottom: 1rem;
}
.spectrum-line {
  flex: 1;
  height: 1px;
  background: linear-gradient(to right, var(--muted), var(--accent));
}

.modes {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1rem;
}
@media (max-width: 900px) { .modes { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 520px) { .modes { grid-template-columns: 1fr; } }

.mode {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 1rem;
  display: flex;
  flex-direction: column;
}
.mode h2 { margin: 0 0 0.5rem; font-size: 1.15rem; }
.blurb { flex: 1; margin: 0 0 1rem; color: var(--muted); }
.mode-buttons { display: flex; flex-wrap: wrap; gap: 0.5rem; }

button {
  font: inherit;
  background: transparent;
  color: var(--accent);
  border: 1px solid var(--accent);
  border-radius: 4px;
  padding: 0.35rem 0.8rem;
  cursor: pointer;
}
button:hover:not(:disabled) { background: var(--accent); color: var(--bg); }
button:disabled { color: var(--muted); border-color: var(--line); cursor: not-allowed; }

.player-bar { display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; }
.player-bar h2 { margin: 0; }
.player-actions { display: flex; gap: 0.5rem; }

/* Terminal gets the full width (the widest ASCII art is ~135 columns);
   the About panel sits underneath it. */
.player-body {
  display: grid;
  gap: 1rem;
}

.terminal-slot iframe {
  width: 100%;
  height: 75vh;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: #000;
}

.about {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 1rem;
  font-size: 0.9rem;
  overflow-wrap: anywhere;
}
.about h3 { margin-top: 0; }
.about h4 { margin: 1rem 0 0.25rem; color: var(--accent); }
.about pre { white-space: pre-wrap; background: var(--bg); padding: 0.5rem; border-radius: 4px; }
.about dl { display: grid; grid-template-columns: auto 1fr; gap: 0.25rem 0.75rem; margin: 0; }
.about dt { color: var(--muted); }
.about dd { margin: 0; }
.about a { color: var(--accent); }
```

**Reference: `site/app.js`**

```javascript
// Start screen for The Forgotten Island.
// Reads versions.json, draws the modes along a spectrum, and loads the
// chosen version into an <iframe> that points at the terminal server.
// Adding a version later only means editing versions.json.

const els = {
  title: document.getElementById("title"),
  left: document.getElementById("spectrum-left"),
  right: document.getElementById("spectrum-right"),
  modes: document.getElementById("modes"),
  loadError: document.getElementById("load-error"),
  chooser: document.getElementById("chooser"),
  player: document.getElementById("player"),
  nowPlaying: document.getElementById("now-playing"),
  slot: document.getElementById("terminal-slot"),
  about: document.getElementById("about"),
  restart: document.getElementById("restart"),
  back: document.getElementById("back"),
};

let data = null;
let currentId = null;

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text; // never innerHTML
  if (className) node.className = className;
  return node;
}

function versionById(id) {
  return data.versions.find((v) => v.id === id);
}

function renderModes() {
  els.title.textContent = data.title;
  document.title = data.title;
  els.left.textContent = data.spectrum.left;
  els.right.textContent = data.spectrum.right;
  els.modes.replaceChildren();

  for (const mode of data.modes) {
    const card = el("article", null, "mode");
    card.append(el("h2", mode.label), el("p", mode.blurb, "blurb"));

    const buttons = el("div", null, "mode-buttons");
    for (const id of mode.versions) {
      const v = versionById(id);
      if (!v) continue;
      const ready = v.status === "ready";
      const label = mode.versions.length > 1 ? v.label : "Play";
      const button = el("button", ready ? label : `${label} (not made yet)`);
      button.type = "button";
      button.disabled = !ready;
      button.addEventListener("click", () => play(id));
      buttons.append(button);
    }
    card.append(buttons);
    els.modes.append(card);
  }
}

// A brand-new iframe each time means a brand-new connection, so the server
// starts a fresh game process and every version opens on the same scene.
function loadTerminal(id) {
  const frame = document.createElement("iframe");
  frame.title = "Game terminal";
  frame.src = `${window.TERMINAL_URL}/?arg=${encodeURIComponent(id)}`;
  els.slot.replaceChildren(frame);
}

function renderAbout(v) {
  const parts = [el("h3", "About this version")];
  parts.push(el("p", v.summary || "Notes for this version haven't been written yet."));

  if (v.prompt) {
    parts.push(el("h4", "The exact prompt"), el("pre", v.prompt));
  }

  parts.push(el("h4", "Work behind it"));
  const rows = v.labor
    ? Object.entries(v.labor).filter(([, value]) => value !== null && value !== "")
    : [];
  if (rows.length === 0) {
    parts.push(el("p", "Not recorded yet.", "muted"));
  } else {
    const dl = el("dl");
    for (const [key, value] of rows) dl.append(el("dt", key), el("dd", String(value)));
    parts.push(dl);
  }

  parts.push(el("h4", "What changed and why"));
  if (!v.changes || v.changes.length === 0) {
    parts.push(el("p", v.id === "original" ? "Nothing. This is the starting point." : "Not recorded yet.", "muted"));
  } else {
    const ul = el("ul");
    for (const change of v.changes) ul.append(el("li", change));
    parts.push(ul);
  }

  if (v.download) {
    const a = el("a", "Download the original .py file");
    a.href = v.download;
    a.setAttribute("download", "");
    parts.push(el("h4", "Source"), a);
  }

  els.about.replaceChildren(...parts);
}

function play(id) {
  const v = versionById(id);
  if (!v || v.status !== "ready") return;
  currentId = id;
  els.nowPlaying.textContent = v.label;
  renderAbout(v);
  loadTerminal(id);
  els.chooser.hidden = true;
  els.player.hidden = false;
}

function backToChooser() {
  els.slot.replaceChildren(); // removing the iframe closes the connection and ends that game
  els.player.hidden = true;
  els.chooser.hidden = false;
  currentId = null;
}

els.restart.addEventListener("click", () => currentId && loadTerminal(currentId));
els.back.addEventListener("click", backToChooser);

fetch("versions.json", { cache: "no-store" })
  .then((res) => {
    if (!res.ok) throw new Error(`versions.json returned ${res.status}`);
    return res.json();
  })
  .then((json) => {
    data = json;
    renderModes();
  })
  .catch((err) => {
    els.loadError.textContent = `Couldn't load the version list (${err.message}).`;
    els.loadError.hidden = false;
  });
```

**Reference: `site/config.js`**

```javascript
// Where the terminal server lives.
// Local: `make serve-terminal` runs it on port 7681.
// Deployed: replace the URL below with your Fly.io (or Render) app URL.
window.TERMINAL_URL =
  location.hostname === "localhost" || location.hostname === "127.0.0.1"
    ? "http://localhost:7681"
    : "https://YOUR-APP-NAME.fly.dev";
```

---

## Final checks (whole ticket)

- No ttyd, http.server or game process left running (`ps aux | grep -E '[t]tyd|[h]ttp.server|[m]ain.py'` prints nothing).
- `make check-original` → `OK`.

## My checks (owner, in a browser)

Run `make serve-terminal` in one terminal and `make serve-site` in another.

| Check | Expected |
|---|---|
| `http://localhost:7681/?arg=original` | Title screen, no warnings, you can type |
| `http://localhost:7681/?arg=bugfix` | "The version 'bugfix' isn't available yet." |
| `http://localhost:8000` | Four cards; only Original's Play works; Restart returns to the mode prompt; Back returns to the cards |
| Title art at your normal window size | Doesn't wrap. If it does, lower `fontSize` to 13 in the Makefile (and later the Dockerfile) |

**Disconnect check:** open Original in two tabs, then `ps aux | grep '[m]ain.py'` (2). Close one tab, wait 5 s, check again. 1 = ttyd ends abandoned games; still 2 = they live until the 1-hour limit. Log it either way.

Suggested commit: `Add web launcher, version manifest and start screen`
