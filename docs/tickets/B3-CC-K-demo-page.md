# Ticket B3-CC-K — Demo: "Start demo" button and the quadrant / showcase player

## Prompt that produced this ticket

The owner's Dec 10 demo request and design are quoted in full in `B3-CC-I-demo-recordings.md`. The parts this ticket covers:
> I start on the main page, and do a verbal intro.
> Then I hit a "start demo" button that will be on the project's main page.
> It will show the 4 versions on the screen. It will then have autonomous, scripted playthroughs broken by me hitting enter.
> […]
> * Then I hit enter again, it ends the demo and returns me to the start page.

**v1.1 (Dec 10, 15:52):** while planning ticket I, the owner asked for two more keys:
- **Backspace** goes back one segment and plays it.
- **Shift** replays the current segment.

The owner pasted ticket I's plan into the chat, and Claude (chat) added these keys here, so the plan doesn't edit this file. v1.1 also adds the seek offset rule in Part K3.

---

## Run mode: **Auto mode**

**Why auto is fine:** the behavior is fully specified below, the recordings already exist (ticket I), and the page is static files you check in a browser.

**When:** after ticket I is committed. Ticket J can come before or after: without a `showcase` entry in `demo.json`, the page skips the showcase. Use a new desktop session in the project root with the worktree toggle **off**.

**Paste:** `Run ticket docs/tickets/B3-CC-K-demo-page.md. Follow its ground rules exactly.`

---

## Ground rules

1. **No git writes.** The owner commits.
2. Change only:
   - `site/index.html`: the button, a demo section, and the script and stylesheet tags;
   - new files `site/demo.js` and `site/demo.css`;
   - new files under `site/vendor/asciinema-player/`;
   - `site/app.js`: only the hooks named in Part K3;
   - `docs/EVIDENCE_LOG.md`: append only.

   Don't touch `site/demo/` (the recordings and `demo.json`), `site/versions.json`, `site/config.js`, the server or any version folder.
3. No `innerHTML` (the site's rule). No CDN at run time: the demo must work from a local `make serve-site` with no internet, as a backup for venue Wi-Fi.
4. Don't deploy or run `make site`. Don't leave servers running. `make check-original` → `OK`.

## Part K1 — Vendor the player

- Download **asciinema-player 3.x** (latest 3.x on npm; 3.19.0 was current on Dec 10): `asciinema-player.min.js` and `asciinema-player.css` from the package's `dist/`, plus its `LICENSE` (Apache-2.0).
- Put them in `site/vendor/asciinema-player/`, with a `VERSION.txt` giving the version, the source URL and each file's SHA-256.
- Use a local `npm pack` in `scratch/`, or `curl` from jsdelivr. Nothing global.
- **Confirm in that version's docs or README** that it supports:
  - `"m"` marker events from asciicast files;
  - `pauseOnMarkers`;
  - `seek({marker: 'next'})`;
  - the `marker`, `pause` and `ended` events;
  - `controls: false`, `fit: 'both'`, `preload: true`, `idleTimeLimit`.

  If any of these is missing, stop and report.

## Part K2 — The demo view

- **Button:** "Start demo" in the home page's header, next to the intro line. It's disabled, with a tooltip, until `site/demo/demo.json` loads and lists four quadrants.
- **Click:**
  1. Request browser full screen on `document.documentElement` (the click allows it; if it's refused, carry on in the window).
  2. Hide the chooser and the player.
  3. Show a `#demo` section that fills the viewport on black.

  Use a section in `index.html`, **not a separate page**: navigating to another page would leave full screen.
- **Quadrant layout:** a 2×2 grid, in `demo.json`'s order (left to right, top to bottom). Each cell has:
  - a thin label strip with the version's `label` in the site's accent color;
  - the player, mounted with `AsciinemaPlayer.create(cast, el, {controls: false, preload: true, fit: 'both', pauseOnMarkers: true, idleTimeLimit: <demo.json value>})`. Pass `idleTimeLimit` only if it isn't null.

  One line of `demo.json`'s `note` sits small and dim, centered along the bottom.
- **Showcase layout:** one player filling the view, with its `label` strip and its own `note`. It uses `showcase.idleTimeLimit`, not the quadrants' value; `null` means none.
- **Ready dot:** a small dot in the bottom-right corner. It's dim while anything is playing and lights in the accent color when every visible player is paused at its marker (or ended). This tells the presenter "Enter is safe now."
- **Look:** no player chrome (`controls: false`), black background, and the site's existing CSS variables and font. Small cell gaps, so the four terminals are as large as possible.

## Part K3 — Controls and flow

**Keys** (listen on `document`):
- **Next:** Enter, Space, ArrowRight and PageDown. Presentation clickers usually send PageDown or ArrowRight.
- **Replay segment:** Shift, ArrowLeft and PageUp. Shift counts only as a bare Shift press: `e.key === "Shift"`, ignoring `e.repeat`.
- **Back one segment:** Backspace.
- **Leave the demo:** Escape, when not in browser full screen. In full screen the browser takes Esc to leave full screen; the demo stays up, and a second Esc leaves it.

Prevent the default for these keys (Backspace and Shift too) so the page doesn't scroll, and make sure the players never take keyboard focus.

**Stages:**

| Stage | On entering | Next while playing | Next while ready |
|---|---|---|---|
| 0 | All four `play()` to marker 1 (`title`) | skip (below) | → stage 1 |
| 1–5 | All four `play()` to the next marker (`intro`, `rest`, `craft`, `fish`, `bear`) | skip | → next stage |
| after `bear` | — | — | Showcase, if `demo.json` has one: hide the grid with a short fade, show the showcase player, `play()` to its first marker (`ready`) |
| showcase stages | `play()` to the next marker | skip | → next marker, or after the last marker → **end** |
| end | Exit browser full screen, hide `#demo`, show the chooser, reset all players | — | — |

- **Skip:** a Next while any player is still playing seeks every unfinished player to the end of the current segment (`seek({marker: 'next'})`) and pauses it there. When short on time, one press finishes the segment and a second press moves on.
- **Replay segment:** seek every visible player to the start of the current segment (the previous marker, or 0) and `play()` again.
- **Back one segment:**
  1. The stage index goes down by one.
  2. Every visible player seeks to the start of that earlier segment and plays to its marker.
  3. Enter then carries on normally. For example, stopped after `craft`, Backspace plays `rest` again, and Enter then plays `craft`.
  4. At stage 0, Back replays `title`.
  5. From the first showcase segment, Back returns to the quadrant grid and plays `bear` again.
- **Seek offset (avoids an instant re-pause):** a segment starts **at** the previous marker. With `pauseOnMarkers`, playing from exactly a marker's time can pause again at once on that marker. So seek to the marker's time **plus about 0.05 s** (read the times from the player's markers, or from `demo.json` + the recording), not `seek({marker: i})` and then `play()`. Check this in the browser. If the vendored version doesn't re-pause, either way is fine; say which you used.
- If the showcase is missing, the Next after `bear` goes straight to **end**.
- **Track per player** the index of the last marker reached, from the `marker` event or by checking the time on `pause`. "Ready" means every visible player has reached the current stage's marker or `ended`.
- Debounce Next by about 300 ms so a double-press doesn't skip a whole segment.

**Hooks in `app.js`:** only what's needed to (a) enable the Start demo button after `demo.json` loads, or let `demo.js` fetch it, and (b) show the chooser again at the end. Keep the rest of `app.js` as it is.

## Part K4 — Checks you can run

- `node --check site/demo.js site/app.js` if `node` is installed.
- Serve `site/` in the background (`make serve-site`) and `curl` `/`, `/demo.js`, `/demo.css`, `/vendor/asciinema-player/asciinema-player.min.js`, `/demo/demo.json` and each recording listed in it. All should return 200. Then stop the server.
- Report the total size of `site/demo/casts/`. If it's over 25 MB, flag it: it's fine for Netlify but slow on bad Wi-Fi, so preload before the talk.
- `make check-original` → `OK`.
- You can't watch it play without a browser. Say so; the owner tests it.

## Part K5 — Log and report

1. **Evidence-log entry:** "Demo page: Start demo button, quadrants and showcase". Include:
   - the controls;
   - that the player is vendored (version and license);
   - that it works offline from a local serve;
   - "Who did the work: Claude Code (ticket B3-CC-K); design by Owner; controls and layout details by Claude (chat)";
   - "Live after the next Netlify drop."
2. **Report:** files, check results, the recordings' total size, and:
   `git add site/index.html site/app.js site/demo.js site/demo.css site/vendor docs/EVIDENCE_LOG.md docs/tickets/B3-CC-K-demo-page.md && git commit -m "Demo page: Start demo button with quadrant and showcase player"`

---

## Your checks after it runs (rehearse it once)

Run `make serve-site` and open http://localhost:8000 in Chrome. The demo doesn't use the terminal server, so `serve-terminal` isn't needed.

1. **Start demo:** the screen goes full screen, four labeled quadrants appear, and each plays to its title screen. The ready dot lights.
   - **Button stays disabled:** `demo.json` didn't load or has fewer than four quadrants. Check the console (F12).
   - **Quadrants blank:** a recording path is wrong; the console shows a 404.
2. **Press Enter through all six segments.** Each time, all four play and then stop together on their result, and the dot lights. Try one **early Enter** mid-segment: everything should jump to the segment's end, then wait.
3. **Press ← once, then Shift once:** the segment replays each time and stops at the same place. Then press **Backspace:** the previous segment plays. Press Enter: the segment you were on plays again, and the demo carries on from there.
   - **A replay stops at once without playing:** the seek offset in K3 isn't working. Bring it to a chat.
4. **Enter after `bear`:** the showcase fills the screen (if ticket J is in). Step through its features. The last Enter returns you to the start page and leaves full screen.
5. **Esc test:** start again and press Esc. Full screen ends but the demo stays. Press Esc again to leave it.
6. **Clicker:** if you'll use one, check that it sends one of the Next keys.
7. **Time it** with your narration. If it runs long, cut segments (ticket I scenarios) rather than speeding the player up.

**All fine:** commit, run `make site`, and drag `site/` onto the Netlify Deploys tab. Check once on the live site in a private window. On the day, open the page before you start talking so everything is preloaded. If the venue Wi-Fi is bad, `make serve-site` on your laptop works offline.
