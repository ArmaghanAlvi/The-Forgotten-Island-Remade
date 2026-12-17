# Ticket B4-CC-C — The terminal follows the theme, and Directed gets a light mode

## Prompts that produced this ticket

The full messages are quoted in `B4-CC-A-themes-and-title.md`. The parts for this ticket:

**Dec 16, 21:05:**
> Yes, game pages match the new themes. I think it should be possible to make the terminal match the theme as well.

**Dec 16, 21:13:**
> * I also want directed to have a real light mode, yes.
>
> Write out the tickets if ready.

Between the two, Claude (chat) tested the idea and showed the owner a trial picture of Directed's beach scene in light colors.

---

## Run mode: **Plan mode first, then auto**

**Why plan first:** it changes Directed's game code and the launcher that starts every version. The plan should confirm that the theme is one switch at the very end of drawing, and that dark stays exactly as it is now. Bring the plan to a claude.ai chat, then switch to auto mode.

**When:** after tickets A and B are committed. New desktop session, project root, worktree toggle **off**.

**Paste (plan mode):** `Run ticket docs/tickets/B4-CC-C-terminal-themes.md in plan mode. Follow its ground rules exactly.`

---

## How it works

1. **The page tells the terminal its colors.** ttyd 1.7.7 reads options from its own address, including `theme`. That covers everything the games don't color themselves, which is all of Original, Repaired and Runs A–C, plus Directed's title screen. No server setting changes.
2. **The page also tells the launcher.** Directed's split screen paints every cell itself, background included, so the terminal's colors can't reach it. The page sends the theme as a second `arg`, the launcher checks it and sets `FI_THEME`, and Directed reads that.
3. **Directed swaps colors at the last step.** All of its colors go out through one function (`_sgr` in `ui/term.py`). In the light theme, each is swapped there for the same hue that stands out about as much on cream as the original does on black. Scenes, fades, fights, blotches and the midnight crack need no changes.

**A limit to keep, not work around:** the theme is fixed when a game starts. If someone flips the switch mid-game, the page changes at once and the terminal changes at the next Restart or Play. Reloading the terminal sooner would end their game.

## Ground rules

1. **No git writes.** The owner commits.
2. Change only:
   - `site/app.js`, `site/style.css`, `site/index.html`
   - `server/launch.py`
   - `collab-version/ui/term.py`, and one new test file, `collab-version/tests/test_light_theme.py`
   - `docs/RUNTIME_CONSTRAINTS.md` (the "How it starts" row only)
   - `docs/collab/COLLAB_LOG.md`, `docs/COMPARISON.md` and `docs/EVIDENCE_LOG.md` (add only)
3. **Never modify** `original-version/`, `bugfix-version/` or `claude-version/`. Don't change the `Dockerfile` or the ttyd flags.
4. **Dark must not change.** Without `FI_THEME=light`, Directed sends exactly the same bytes as before.
5. The theme comes from the address, so treat it as untrusted: the launcher accepts only the exact words `light` and `dark` and ignores anything else.
6. Use `python3.12` for anything that runs a game version. Don't deploy. Don't leave servers running. `make check-original` → `OK` at the end.

---

## Part C1 — The page

**`app.js`.** Add this near `loadTerminal()`:

```js
// Colors for the terminal itself. ttyd reads them from its address ("theme"). The games set
// few colors of their own, so this covers everything except Directed's split screen, which
// gets the theme's name through the launcher instead (server/launch.py).
const TERMINAL_THEMES = {
  dark: { background: "#090b0f", foreground: "#e1e6ec", cursor: "#8cc0ee" },
  light: {
    background: "#f6f0e4",
    foreground: "#1d1917",
    cursor: "#8f2a28",
    cursorAccent: "#f6f0e4",
    selectionBackground: "#e3c9bd",
    black: "#1d1917",
    red: "#a3231f",
    green: "#3d6b1f",
    yellow: "#7d5a00",
    blue: "#2a5a94",
    magenta: "#7a3f78",
    cyan: "#0f6a6e",
    white: "#5f5750",
    brightBlack: "#6f665e",
    brightRed: "#b52a24",
    brightGreen: "#386a18",
    brightYellow: "#7a5600",
    brightBlue: "#24588f",
    brightMagenta: "#823f80",
    brightCyan: "#0b666a",
    brightWhite: "#1d1917",
  },
};

function terminalUrl(id, theme) {
  const colors = { ...TERMINAL_THEMES[theme] };
  // Directed paints its own pure black, so match it or its edges show.
  if (id === "collab" && theme === "dark") colors.background = "#000000";
  const query = new URLSearchParams([["arg", id], ["arg", theme], ["theme", JSON.stringify(colors)]]);
  return `${window.TERMINAL_URL}/?${query}`;
}
```

`URLSearchParams` writes spaces as `+`. These values contain none, so that's safe. If you add any, use `encodeURIComponent` instead.

- In `loadTerminal(id)`, set `terminalTheme = currentTheme();` and `frame.src = terminalUrl(id, terminalTheme);`, then call `updateThemeNote();`.
- **A note for mid-game switching.** Add `<p id="theme-note" class="hint" hidden>The terminal changes color when you restart.</p>` after the existing hint in `index.html`, and `themeNote` to `els`. Then add this **directly above `function applyTheme`**:

```js
let terminalTheme = null; // the theme the running game was started with; null when none is open

function updateThemeNote() {
  els.themeNote.hidden = terminalTheme === null || terminalTheme === currentTheme();
}
```

  It has to sit there, not next to `loadTerminal()`: `applyTheme()` runs once while the file is loading, and a `let` further down doesn't exist yet at that point, so the page would stop with an error.
- Call `updateThemeNote();` at the end of `applyTheme()`. In `backToChooser()`, set `terminalTheme = null;` and call it there too.

**`style.css`.** Add `--terminal-bg` to both themes (`#000000` dark, `#f6f0e4` light). Use it for the iframe's background and for the three full-screen `#000` backgrounds, so there's no black flash before a light terminal loads.

## Part C2 — The launcher (`server/launch.py`)

- Above `fail()`, add `THEMES = ("light", "dark")`.
- In `main()`, just before `signal.alarm(…)`, add:

```python
    if len(sys.argv) > 2 and sys.argv[2] in THEMES:
        os.environ["FI_THEME"] = sys.argv[2]
```

- Add `FI_THEME` to the list of runtime settings in the docstring: the page's theme, from the second `?arg=`, read only by Directed.
- In `docs/RUNTIME_CONSTRAINTS.md`, mention it in the "How it starts" row the same way.

A missing or unknown theme leaves `FI_THEME` unset, and the game runs dark as it does today. So the page and the server can be deployed in either order.

## Part C3 — Directed's light mode (`collab-version/ui/term.py`)

1. Add `import colorsys`, `import functools` and `import math` to the imports, in order.
2. After `BOX_BORDER`, before `ATTR_BOLD`, add:

```python
# Light theme (FI_THEME=light, set by server/launch.py). Every color in the game was picked
# for a black screen. In the light theme each one is swapped at the last step, when it is
# written out, for the same hue that stands out about as much on PAPER as the original does
# on black. Drawing code, fades and effects don't change. Any other value changes nothing.
LIGHT_THEME = os.environ.get("FI_THEME") == "light"
PAPER: RGB = (246, 240, 228)    # what BLACK becomes; the same as the web terminal's light background
INK: RGB = (29, 25, 23)         # what white becomes


def _luminance(color: RGB) -> float:
    parts = [v / 255 for v in color]
    r, g, b = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in parts]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a: RGB, b: RGB) -> float:
    """WCAG contrast ratio, 1 (the same) to 21 (black on white)."""
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@functools.lru_cache(maxsize=4096)
def light_color(color: RGB, background: bool = False) -> RGB:
    """The light theme's version of `color`. Backgrounds come out paler, so text on them reads."""
    strength = math.log(_contrast(color, BLACK)) / math.log(21)         # 0 for black, 1 for white
    target = _contrast(INK, PAPER) ** (strength ** (1.2 if background else 0.85))
    if target > 5:                                                      # 5:1 reads well; going darker
        vivid = (max(color) - min(color)) / 255                         # turns bright colors to black
        target = 5 + (target - 5) * (1 - vivid) ** 2
    hue, _, sat = colorsys.rgb_to_hls(*(v / 255 for v in color))
    lo, hi, best = 0.0, 1.0, PAPER
    for _ in range(12):                                                 # 12 halvings: finer than 1/255
        mid = (lo + hi) / 2
        rgb = colorsys.hls_to_rgb(hue, mid, sat)
        best = tuple(round(i + (p - i) * v) for i, p, v in zip(INK, PAPER, rgb))
        if _contrast(best, PAPER) > target:
            lo = mid
        else:
            hi = mid
    return best
```

3. In `_sgr()`, change only the two lines that write a color:

```python
            codes.append("38;2;%d;%d;%d" % (light_color(fg) if LIGHT_THEME else fg))
```
```python
            codes.append("48;2;%d;%d;%d" % (light_color(bg, background=True) if LIGHT_THEME else bg))
```

`_pen` keeps holding the **original** colors, so the "did it change?" comparisons work as before.

`PAPER` must stay equal to the light terminal background in Part C1 (`#f6f0e4`). If they differ, a seam shows around the split screen. Say so in a comment next to both.

**In the plan, confirm:** no other code in `ui/`, `game/` or `art/` writes color codes straight to the terminal. Claude (chat) found none (`story_pane.py` only parses them), but check again.

## Part C4 — Tests (`tests/test_light_theme.py`)

Follow the style of the existing tests. Patch `term.LIGHT_THEME` rather than the environment, since it's read once on import.

- **Dark is untouched:** with the theme off, `_sgr()` returns the plain colors.
- **The ends:** `light_color(BLACK)` is `PAPER`, with and without `background=True`, and white becomes `INK`.
- **Fades stay smooth:** for grays from 0 to 255, the result never gets lighter as the input gets lighter.
- **It stays readable on `PAPER`:** `TEXT` is at least 7:1; `GOOD`, `BAD`, `BLOCK` and `FOCUS` are at least 4.5:1; `DIM` is at least 4:1.
- **Text on highlighted buttons is readable:** converted `TEXT` on converted `HOVER_BG` and on the (85, 95, 140) highlight in `widgets.py` is at least 4.5:1.
- **`_pen` holds the original colors** after a light `_sgr()` call.

## Part C5 — Checks

- The whole Directed suite: `python3.12 -m unittest discover -s collab-version/tests -t collab-version`. Expect the 596 existing tests plus the new ones to pass.
  - On Claude (chat)'s Linux machine, `TestTimeUp.test_from_the_hunt` failed, and it failed the same way on the **untouched** code. If it fails here too, run it on a temp copy of `git show HEAD:collab-version/…` before deciding the change caused it.
- **Launcher, in a pty or through ttyd:** `collab light`, `collab dark`, `collab` alone, `collab nonsense` and `original light`. The first starts light and the others start as they do today.
- `node --check site/app.js`.
- With `make serve-terminal` and `make serve-site` running, in your built-in browser if you have it: start all six versions in light mode, then flip the switch mid-game and confirm that the game keeps running and the note appears. Stop both servers.
- `make check-original` → `OK`.

**Already tested by Claude (chat)** with ttyd 1.7.7 and the code above on a scratch copy:
- all six versions start in light colors through the launcher, and an unknown theme starts dark;
- Directed's beach, fight, hunt, menu, sanity blotches and midnight crack were looked at in light mode, using the demo tools in `collab-version/tools/`;
- **not looked at:** full playthroughs, the endings, the Guardian Beast fight, the inventory, or the colored text in Runs A and C.

## Part C6 — Log and report

1. **`COLLAB_LOG.md`, "Changes after wrap-up":** two new rows after the last one.
   - Proposed by Owner: a real light mode for Directed. Decision: accept. Reason: "I also want directed to have a real light mode, yes."
   - Proposed by Claude (chat): swap colors at the output step by matching contrast, instead of choosing new colors for each scene. Decision: accept, as part of this ticket. Reason: not stated.
2. **`COMPARISON.md`:** one more "Note (Dec …, after this table was written)" line at the end. Directed now also reads `FI_THEME`, and its line and test counts above are from before this change.
3. **`EVIDENCE_LOG.md`** (read only the latest entry, to match the format): **"The terminal follows the page's theme; Directed has a light mode (post-submission)"**. Include:
   - how it works for the five other versions (colors sent to the terminal, no version's code changed) and for Directed (a code change);
   - that the Original's files are still byte-identical, but it can now be shown dark-on-cream, which its 2022 terminal never did. That's another change made by the frame around it, not by the game;
   - the mid-game limit, the test counts, and what wasn't checked;
   - "Who did the work: Claude Code (ticket B4-CC-C); request by Owner; method and color code by Claude (chat)". "Live after `make deploy-terminal` and the next Netlify drop."
4. Report the files changed, the results, and this commit command:
   `git add site server/launch.py collab-version/ui/term.py collab-version/tests/test_light_theme.py docs/RUNTIME_CONSTRAINTS.md docs/collab/COLLAB_LOG.md docs/COMPARISON.md docs/EVIDENCE_LOG.md docs/tickets/B4-CC-C-terminal-themes.md && git commit -m "Terminal follows the theme; Directed light mode"`

---

## Owner checks

`make serve-terminal` in one Terminal window, `make serve-site` in another, then http://localhost:8000 in light mode.

1. **Directed:** play until you've seen a fight, the inventory, a hunt and a rest.
   - **Something is hard to read:** screenshot it and note the scene. It's usually one color, and a small fix.
   - **A dark strip around the edges:** the two cream values don't match (Part C3).
2. **Directed in dark mode:** it should look exactly as it did before.
3. **Runs A and C:** they use colored text, so check that it reads well on cream.
4. **Flip the switch mid-game:** the game keeps going and the note appears. Restart changes the colors.

**Then commit and deploy everything from A, B and C together:**

```bash
make site
make deploy-terminal
```

Then drag `site/` onto the **Deploys** tab of the-forgotten-island-remade on Netlify, and check https://the-forgotten-island-remade.netlify.app in a private window:
- **The new page shows and all six versions start:** done. Ask Claude Code to log the redeploy, as in `B3-CC-B-deploy-log.md`.
- **The page is new but Directed stays black in light mode:** the terminal server didn't update. Check the output of `make deploy-terminal`.
- **The old page shows:** the Netlify drop didn't take, or the browser has it cached. Hard-refresh first.
