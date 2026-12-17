# Ticket B4-CC-B — Site: the selector box, spectrum line and info panel

## Prompts that produced this ticket

The full messages are quoted in `B4-CC-A-themes-and-title.md`. The parts for this ticket:

**Dec 16, 20:45:**
> * Once the title appears, a small box with rounded corners will appear below it and to its left. It will have an extending animation until its a long box that spans a portion of the page below the title, either as wide as the title itself or wider. Then, one by one, the four game options ("Original," "Repaired," "Directed," and "Autonomous") will appear in their own sections of the box.
> * Then, a selector box, same height but only enough width to cover one of the selections, will appear, tinting the selected option green. It can be clicked and dragged along the selections (sort of like apple's liquid glass selectors). It will grow slightly when clicked and held, and when dropped, it will adjust to land on the selection it was most covering. Alternatively, the user can just click their selection of choice, and the selector box will slide onto that selection.
> * The selector will start on top of the third option, "Directed."
> * When an option is chosen, the description sentence along with some additional info about that version will appear, as will a play button (for "Autonomous," there will be three play buttons, one for each version).

**Dec 16, 21:05:**
> I still want the order to be kept in the way it is now. the "More human control → More AI control" can appear below the bar. The animation will be:
>
> 1. Box appears, bar extends
> 2. Selection options appear one by one, in quick succession
> 3. "More human control" appears below the left side
> 4. Dot appears to its right and extends all the way to the right
> 5. "More AI control" appears at its end underneath the right side
>
> The description will be a 2-3 sentence, more detailed version of the single sentence descriptor, written by CC based on the files
>
> […] I also like all your suggestions.

**Dec 16, 21:13:**
> Write out the tickets if ready.

**"All your suggestions"** are Claude (chat)'s additions from 20:45 that the owner accepted: a short intro that any click or key skips and that doesn't replay after a game; reduced-motion support and a flicker slow enough for photosensitive visitors; arrow keys and touch on the selector, plus an outline so green isn't the only cue; Directed's info showing on load; a stacked title on phones; dropping the old intro line; keeping clear of the Netlify badge; waking the game server during the intro.

---

## Run mode: **Plan mode first, then auto**

**Why plan first:** you write text that visitors will read about the owner's project, and the dragging has several parts that interact. Bring the plan to a claude.ai chat, send back any revisions, then switch to auto mode.

**When:** after ticket A is committed. New desktop session, project root, worktree toggle **off**.

**Paste (plan mode):** `Run ticket docs/tickets/B4-CC-B-selector-and-info.md in plan mode. Follow its ground rules exactly. The plan must include everything listed under "What the plan must contain".`

### What the plan must contain

1. **The full text** of the four descriptions and four summaries (Part B1), each with the file and line or section every fact comes from.
2. The markup for the box, and how the selector works out its position, the drag, and where it lands.
3. The timeline as a table (what, start, length), if it differs from Part B4.
4. Anything in the files that conflicts with this ticket.

---

## Ground rules

1. **No git writes.** The owner commits.
2. Change only `site/index.html`, `site/style.css`, `site/app.js` and `site/versions.json`, plus `docs/EVIDENCE_LOG.md` (append only). Don't touch `site/config.js`, `server/` or any version folder.
3. In `versions.json`, **don't change** any version's `id`, `folder`, `entry` or `status`: `server/launch.py` reads them. Don't change any number, any `prompt`, or any `changes` list.
4. No `innerHTML`, libraries, or outside requests, apart from the one wake-up request in Part B5.
5. Use ticket A's color variables. `--select` and `--select-edge` are the green.
6. Don't deploy or run `make site`. Don't leave servers running. `make check-original` → `OK` at the end.

---

## Part B1 — The words (`versions.json`)

**Descriptions.** Replace each mode's one-sentence `blurb` with a `description` of **2–3 sentences** that says more about the same thing. The current blurbs, for reference:

| Mode | Current blurb |
|---|---|
| Original | The game as I wrote it in 2022, unchanged. |
| Repaired | Bug fixes only. Claude Code drafted each fix and I approved it. |
| Directed | Remade with Claude Code, with me making the decisions. |
| Autonomous | Claude Code working alone from one message, run three times. |

**Summaries.** The `summary` of Repaired and Runs A, B and C still starts with "[Placeholder, D46]". Replace each with 1–2 sentences for the About panel on the game page. Each run's summary should say something specific to that run. Keep the Original's and Directed's summaries as they are.

**Rules for both:**
- **No "I", "me" or "my".** Claude Code is writing this, so it shouldn't sound like the owner speaking. Say "the author" where a person is needed.
- **Facts only, from the repo.** Good sources: `docs/COMPARISON.md`, `docs/bugfix-tickets/APPLIED.md`, `docs/collab/COLLAB_LOG.md`, `docs/RUN_CONDITIONS.md`, `docs/evidence/runs/RUN_CHECKS.md`, and the versions' own code.
- **Don't rank the versions.** No "better", "improved", "richer", "cleaner" or "polished". The page shows a range of human and AI control, not progress.
- **Don't overstate who did what.** In Directed, the owner decided, but much of the structure was proposed by Claude and accepted (`COLLAB_LOG.md`). In Repaired, Claude Code found and drafted the fixes, and the owner approved all 15.
- **No spoilers:** don't give away endings or hidden paths, including the runs' added ending.
- Plain words, for someone who has never seen the project. Leave out ticket numbers and decision codes.

**Facts to show.** Add a `facts` list to each mode, naming which `labor` rows its info panel shows. The numbers then stay in one place:
- **Original:** it has no `labor`, so add `{"Written": "2022, on repl.it", "Size": "1,818 lines in one file", "Changes": "none"}` (the size is from `docs/COMPARISON.md`) and show all three. This also replaces "Not recorded yet." in its About panel.
- **Repaired:** both of its rows.
- **Directed:** time, messages and lines changed. Rename the key `My messages (claude.ai chat)` to `Author's messages (claude.ai chat)`, to match the voice.
- **Autonomous:** for each run, `Run time` and `Lines changed vs baseline`.

## Part B2 — The selector box

This replaces the four cards and the spectrum line above them. Also remove the `.lede` line ("Every version below starts from the same beach…").

**Layout**
- A rounded box centered under the title, **as wide as the title** (`min(100%, 980px)`), split into four equal sections. Keep the order in `versions.json`: Original, Repaired, Directed, Autonomous.
- Background `var(--panel)`, border `var(--line)`. The sections are at least 56px tall, with centered labels.
- On phones it stays one row with smaller text. "Autonomous" must fit without being cut off at 360px wide.

**Build it from real radio buttons:** a `<fieldset>` with a visually hidden `<legend>`, and four visually hidden `<input type="radio">`s, each in its own `<label>`. *Why:* arrow keys, focus and screen readers then work without extra code. The green box is decoration on top (`aria-hidden="true"`).

**The green selector**
- As tall as the box and one section wide, tinted `var(--select)` with a `var(--select-edge)` outline. It should look like glass: see-through, with a soft highlight along its top edge. The label under it stays sharp and readable, and the selected label is bold, so green isn't the only cue.
- Starts on **Directed**.
- Position it in percentages of the box, not pixels, so it stays in place when the window is resized.

**Clicking** a section slides the selector there (about 250ms, with a soft landing).

**Dragging**
- Press on the selector and hold: it grows slightly (about 1.06×). It follows the pointer from where it was grabbed and can't leave the box.
- On release it shrinks back and slides to **the section it was covering most**, meaning the one whose center is nearest the selector's center.
- Less than 5px of movement counts as a click, not a drag.
- Use pointer events with `setPointerCapture`, so mouse and touch share one path and a drag that leaves the box still ends properly. Treat `pointercancel` as a release.
- Set `touch-action: pan-y` on the selector, so a sideways drag moves it and the page can still scroll up and down.
- No text gets selected while dragging.
- The info panel changes **when the selector lands**, not while it moves.

**Keyboard:** Tab reaches the group, and the left and right arrows move the selector and update the panel. Show a clear focus ring.

## Part B3 — The spectrum line and info panel

**Spectrum line, under the box:** `More human control` at the left end, `More AI control` at the right end, with a thin line between them that starts with a dot. The words come from `data.spectrum`. Use small `var(--muted)` text. It must fit on one line at 360px wide, with a shorter line between the labels if needed. Screen readers should get both labels.

**Info panel, under that:**
- The mode's name, its description and its facts.
- **One Play button** for Original, Repaired and Directed.
- **Three for Autonomous**, one per run. Each sits with its own run's facts and is labeled "Play Run A", "Play Run B" or "Play Run C".
- Keep the current handling for a version whose `status` isn't `ready`: a disabled button with "(not made yet)".
- Changing the selection fades the new content in (about 150ms). Give the panel enough minimum height that the page doesn't jump between options.
- Play buttons still call `play(id)`. Coming back from a game keeps the same option selected.

**Keep clear of the bottom-right corner of the window:** the live site shows a "Powered by Netlify" badge there. Leave enough space at the bottom of the page that a Play button can always scroll clear of it.

## Part B4 — The rest of the intro

Extend ticket A's intro the same way it's built: the finished page is the normal CSS, and everything animated sits under `.intro-run`. `.intro-wait` must hide the new parts too. Skipping still works by removing the class.

| # | What | Starts | Lasts |
|---|---|---|---|
| – | Title comes down *(ticket A)* | 0.00 s | 0.8 s |
| – | REMADE flickers on *(ticket A)* | 0.85 s | 0.7 s |
| 1 | A small rounded box appears at the **left end** of where the bar will be | 1.45 s | 0.15 s |
| 1 | It extends to the right to full width | 1.60 s | 0.45 s |
| 2 | The four labels appear one by one, left to right | 2.05 s | 0.15 s each, 0.1 s apart |
| 3 | "More human control" appears | 2.55 s | 0.2 s |
| 4 | The dot appears to its right, then extends into the line | 2.70 s | 0.45 s |
| 5 | "More AI control" appears at its end | 3.10 s | 0.2 s |
| 6 | The green selector appears on Directed | 3.30 s | 0.25 s |
| 7 | Directed's info and Play button fade in | 3.45 s | 0.25 s |

- Update `INTRO_MS` to match the new total.
- Extend the box without squashing its rounded corners: animate `clip-path` or the width, not `scaleX`.
- Anything not visible yet must not be clickable. The click or key that skips the intro shouldn't press a button that appears under it.
- With reduced motion, nothing moves anywhere: no intro, and the selector jumps instead of sliding.

## Part B5 — Wake the game server

The terminal server sleeps when nobody is using it, so the first Play can show a black box for several seconds. When the page loads, send one request so it's awake by the time someone presses Play:

```js
// The terminal server sleeps when idle. Wake it now, so the first Play doesn't wait for it.
// Nothing reads the answer; if it fails, Play still starts the server itself.
fetch(`${window.TERMINAL_URL}/`, { mode: "no-cors", cache: "no-store" }).catch(() => {});
```

Send it once per page load. It opens no game, so it doesn't use one of the 10 player slots. *Cost, accepted by the owner:* every visit now starts the Fly machine, even if nobody plays.

## Part B6 — Checks

- `node --check site/app.js`, and `python3 -m json.tool site/versions.json > /dev/null`.
- A short Python check that every version's `id`, `folder`, `entry`, `status`, `prompt` and `changes` match `git show HEAD:site/versions.json`.
- `grep -n "Placeholder\|blurb" site/*` finds nothing.
- Search the new text for " I ", " me " and " my ", and for the ranking words in Part B1.
- In your built-in browser, if you have it, in both themes at 1280px and 360px wide. Otherwise say what you couldn't check.
  - Click each option. Drag to each one, including letting go between two sections and dragging past both ends. Use the arrow keys.
  - Resize the window with the selector on Autonomous: it stays lined up.
  - Skip the intro partway through. Reload with reduced motion on.
  - Play → Back keeps the selection and doesn't replay the intro.
  - No console errors (a 404 for `favicon.ico` doesn't count).
- Stop any server. `make check-original` → `OK`.

## Part B7 — Log and report

1. Append to `docs/EVIDENCE_LOG.md` (read only the latest entry, to match the format): **"Site: selector box, spectrum line and info panel (Stage 10b and 10c, post-submission)"**. Include:
   - what changed, and that this came after submission and grading;
   - **who wrote the words:** the four descriptions and four summaries were written by Claude Code at the owner's request, from the repo's files, and reviewed by the owner in the plan. Quote the four old blurbs and say they were Claude's placeholder wording from Dec 6, never the owner's;
   - that the page opens on Directed, the owner's own version, by the owner's choice;
   - the spectrum line and the order of the versions were kept by the owner's decision;
   - "Who did the work: Claude Code (ticket B4-CC-B); design by Owner; details and ticket by Claude (chat)". "Live after the next Netlify drop."
2. Report the files changed, the results, anything you couldn't check, and this commit command:
   `git add site/index.html site/style.css site/app.js site/versions.json docs/EVIDENCE_LOG.md docs/tickets/B4-CC-B-selector-and-info.md && git commit -m "Site: selector box, spectrum line and info panel"`

---

## Owner checks

**When the plan comes back:** read the eight texts closely. They describe your work to strangers, so change anything that isn't how you'd put it. Then bring the plan to a chat.

**After the auto run:** `make serve-terminal` in one Terminal window, `make serve-site` in another, then http://localhost:8000.

1. Watch the intro once without touching anything. The order should match your five steps.
2. Drag the selector slowly, then quickly, then let go halfway between two options. It should always land on the nearer one.
   - **It sticks to the pointer after you let go, or text gets highlighted:** note which browser and bring it to a chat.
3. Play each of the six versions once, and go Back each time.
4. Try it on a phone or a narrow window, and in Safari.
5. Then commit and move on to ticket C.
