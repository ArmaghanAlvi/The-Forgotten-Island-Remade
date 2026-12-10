# Ticket B3-CC-G — Site: a full-screen button on the terminal

## Prompt that produced this ticket

**Dec 10, 13:48:**
> I've already pretty much finished and deployed, but there are two small changes I want to make:
> First, this is what it looks like in the fight screen. I don't want the top portion of the combat screen to be squashed when its dealing with size issues. I'd much rather the buttons be pressed down closer together, and the top part with the icons and health have normal spacing.
>
> Also, I want there to be a small fullscreen icon in the bottom right of the terminal, allowing you to fill the screen with it. You can then hit the icon again to return to the normal screen showing the other info on the page.

**Dec 10, 13:49:** `snapshot-06.zip` attached "for reference".

The first change (combat spacing) is ticket B3-CC-F.

---

## Run mode: **Auto mode**

**Why auto is fine:** three small static files, with the behavior and the structure spelled out below. No game code changes and nothing gets deployed. You test it in a browser afterwards.

**When:** any time. If you run it in the same sitting as ticket F, run it **after F, not in parallel**, because both append to `docs/EVIDENCE_LOG.md`. Use a new desktop session in the project root with the worktree toggle **off**.

**Paste:** `Run ticket docs/tickets/B3-CC-G-fullscreen-button.md. Follow its ground rules exactly.`

---

## What it does

- A small icon button sits in the **bottom-right corner of the terminal frame**, on the player page, for **every** version. It's page chrome only: no version's code changes, and the Original stays byte-identical (D2).
- Clicking it puts the terminal in **full screen**: the browser's real full-screen mode, with only the terminal visible. Clicking it again, or pressing Esc, returns to the normal page with the About panel. The icon changes between "expand" and "collapse".
- If the browser can't make an element full screen (iPhone Safari), the terminal instead fills the browser window, and the same button undoes it.
- The terminal resizes to fill the screen. ttyd fits its columns and rows to the frame, so the game gets more room. That's the same thing zooming out does, which Breakdown 3b used for Directed's 120×34 minimum.

## Ground rules

1. **No git writes.** The owner commits.
2. Change only `site/index.html`, `site/style.css` and `site/app.js`, plus `docs/EVIDENCE_LOG.md` (append only). Don't touch `site/versions.json`, `site/config.js`, `server/`, any version folder, `CLAUDE.md` or `.claude/`.
3. Keep `app.js`'s rule: no `innerHTML`. The icons are static SVG in `index.html`.
4. Don't deploy or run `make site`. Don't leave servers running. `make check-original` → `OK` at the end.

## Part G1 — Structure (`index.html`)

`loadTerminal()` does `els.slot.replaceChildren(frame)`, so anything placed inside `#terminal-slot` would be wiped on every Play and Restart. Wrap the slot instead, and put the button next to it:

```html
<div id="terminal-wrap" class="terminal-wrap">
  <div id="terminal-slot" class="terminal-slot"></div>
  <button type="button" id="fullscreen" class="fullscreen-toggle" aria-label="Full screen" title="Full screen">
    <svg class="icon-enter" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9V3h6M21 9V3h-6M3 15v6h6M21 15v6h-6"/></svg>
    <svg class="icon-exit" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3v6H3M15 3v6h6M9 21v-6H3M15 21v-6h6"/></svg>
  </button>
</div>
```

This replaces the current `<div id="terminal-slot" …></div>` inside `.player-body`. The About panel stays where it is. The full-screen element is `#terminal-wrap`, so the button stays visible in full screen, and Restart (which swaps the iframe) keeps you in full screen.

## Part G2 — Styles (`style.css`)

- `.terminal-wrap { position: relative; }`. Give the iframe `display: block` so no gap appears under it.
- `.fullscreen-toggle`: `position: absolute`, about 10px from the right and bottom of the frame, about 26×26px, centered icon, a dark translucent background (e.g. `rgba(15, 20, 18, 0.75)`), `var(--line)` border, `var(--muted)` color and opacity around 0.6. On hover and `:focus-visible`: opacity 1 and `var(--accent)` color. Override the global `button:hover` fill so it doesn't turn into a solid gold square.
- Icons: `.icon-exit` hidden by default. When the button has the class `is-on`, hide `.icon-enter` and show `.icon-exit`. Use classes, not the `hidden` attribute, since `hidden` on SVG elements isn't reliable.
- Full screen, native:
  - `.terminal-wrap:fullscreen` gets `background: #000`. Its `.terminal-slot` and `iframe` get `width: 100%; height: 100%; border: 0; border-radius: 0`.
  - Repeat the same rules with `:-webkit-full-screen` in **separate** rule blocks. A selector a browser doesn't know invalidates its whole rule list.
- Full screen, fallback: `.terminal-wrap.is-expanded { position: fixed; inset: 0; z-index: 1000; background: #000; }`, with the same slot/iframe rules, plus `body.no-scroll { overflow: hidden; }`.

## Part G3 — Behavior (`app.js`)

Add `wrap` and `fullscreen` to `els`, then add the following (adapt names to the file's style):

```js
function nativeFullscreenElement() {
  return document.fullscreenElement || document.webkitFullscreenElement || null;
}

function isExpanded() {
  return nativeFullscreenElement() === els.wrap || els.wrap.classList.contains("is-expanded");
}

function updateFullscreenButton() {
  const on = isExpanded();
  const label = on ? "Exit full screen" : "Full screen";
  els.fullscreen.classList.toggle("is-on", on);
  els.fullscreen.setAttribute("aria-label", label);
  els.fullscreen.title = label;
}

// Give the keyboard back to the game after the button took focus.
function focusTerminal() {
  const frame = els.slot.querySelector("iframe");
  if (frame) frame.focus();
}

function setFallback(on) {
  els.wrap.classList.toggle("is-expanded", on);
  document.body.classList.toggle("no-scroll", on);
  updateFullscreenButton();
}

async function enterFullscreen() {
  const request = els.wrap.requestFullscreen || els.wrap.webkitRequestFullscreen;
  if (request) {
    try {
      await request.call(els.wrap);
      return;
    } catch (err) {
      // fall through to the in-page version
    }
  }
  setFallback(true);
}

function exitFullscreen() {
  if (nativeFullscreenElement()) {
    const exit = document.exitFullscreen || document.webkitExitFullscreen;
    if (exit) exit.call(document);
  }
  setFallback(false);
}

els.fullscreen.addEventListener("click", async () => {
  if (isExpanded()) exitFullscreen();
  else await enterFullscreen();
  focusTerminal();
});

for (const name of ["fullscreenchange", "webkitfullscreenchange"]) {
  document.addEventListener(name, () => {
    updateFullscreenButton();
    focusTerminal();
  });
}
```

- In `backToChooser()`, call `exitFullscreen()` first. Leaving the player shouldn't leave a full-screen black box behind.
- `exitFullscreen()` may return a rejected promise if nothing is full screen. Make sure no unhandled rejection reaches the console.
- Don't add a keyboard shortcut. Keys typed in the terminal go to the game.

## Part G4 — Checks you can run

- `node --check site/app.js` if `node` is installed. Otherwise say so.
- Serve the site (`python3 -m http.server` on `site/` in the background, or `make serve-site`) and `curl` the page. Confirm the new markup is there and `style.css` and `app.js` load (HTTP 200). Then stop the server.
- You can't click through full screen without a browser. Say so in the report; the owner tests it.
- `make check-original` → `OK`.

## Part G5 — Log and report

1. Append an evidence-log entry (read only the latest entry to match the format), titled "Site: full-screen button on the terminal (Stage 10b item, done early)". Include:
   - what the button does, and that it applies to all six versions' player page without changing any version's code;
   - the in-window fallback;
   - that in full screen, **Esc is taken by the browser to leave full screen**, so it may not reach the game. Directed uses Esc to close the inventory; `i` still toggles it.
   - "Who did the work: Claude Code (ticket B3-CC-G); request by Owner; design details by Claude (chat)";
   - "Live after the next Netlify drop."
2. Report: files changed, the check results, and the commit command:
   `git add site/index.html site/style.css site/app.js docs/EVIDENCE_LOG.md docs/tickets/B3-CC-G-fullscreen-button.md && git commit -m "Site: full-screen button on the terminal"`

---

## Your checks after it runs (local, before deploying)

Start both servers in two Terminal windows: `make serve-terminal`, then `make serve-site`. Open http://localhost:8000 in Chrome. Then repeat steps 1–6 in Safari if you have time.

1. **Play Directed.** The icon shows in the frame's bottom-right corner, small and dim, and brightens on hover.
   - **It covers something you need to read:** note what. The fix is to move it just below the frame, at the right end; that's a one-line follow-up request.
2. **Click it.** The terminal fills the screen and the game redraws to the bigger size. The icon becomes "collapse".
   - **The terminal fills the screen but the game stays small, or the bottom is cut off:** ttyd didn't refit. Press Restart (it should stay full screen), and bring what you saw to a chat.
3. **Type something right away** without clicking the terminal first.
   - **The game gets it:** good.
   - **Nothing happens until you click the terminal:** the focus hand-off doesn't reach ttyd's terminal inside the frame. That's acceptable; the existing hint ("Click inside the terminal before typing") covers it.
4. **Click the icon again,** then go full screen once more and press **Esc**. Both should return to the normal page with the About panel, and the icon flips back.
5. **Restart while full screen:** you stay full screen with a fresh game. **Back to versions while full screen:** the page leaves full screen and shows the version list.
6. **Play Original** and go full screen. Its title art should no longer wrap at a laptop size. That's worth one line in your notes, since it's the same art Breakdown 1 checked for wrapping.

Stop both servers (Ctrl-C in each). Then:
- **All fine:** commit with the command from the report, run `make site`, and drag `site/` onto the **Deploys** tab of the-forgotten-island-remade on Netlify. No Fly deploy is needed for this ticket. Check it once on https://the-forgotten-island-remade.netlify.app in a private window.
- **Anything broke:** don't commit. Bring the report and what you saw to a chat.
