# Ticket B4-CC-A — Site: light and dark themes, the new title, and the intro's first half

## Prompts that produced this ticket

**Dec 16, 20:45** (with `snapshot-08.zip` and the live site's address):
> I want to overhaul the landing page UI:
>
> * I want the title to be the art from the directed version (shown in the screenshot), but not ASCII. I want it to be a font that is based on the ASCII. It should fade in from above when you land on the page. It should be filled with color as well, probably some rendering of white with shading and possibly texture (black with shading and texture if in light mode).
> * In the bottom right of the word "Island" there should be a smaller "Remade." This will appear only after the title has descended, flickering into existence in its spot by "Island." It will be in a shade of blue or red depending on dark or light mode.
> * Once the title appears, a small box with rounded corners will appear below it and to its left. It will have an extending animation until its a long box that spans a portion of the page below the title, either as wide as the title itself or wider. Then, one by one, the four game options ("Original," "Repaired," "Directed," and "Autonomous") will appear in their own sections of the box.
> * Then, a selector box, same height but only enough width to cover one of the selections, will appear, tinting the selected option green. It can be clicked and dragged along the selections (sort of like apple's liquid glass selectors). It will grow slightly when clicked and held, and when dropped, it will adjust to land on the selection it was most covering. Alternatively, the user can just click their selection of choice, and the selector box will slide onto that selection.
> * The selector will start on top of the third option, "Directed."
> * When an option is chosen, the description sentence along with some additional info about that version will appear, as will a play button (for "Autonomous," there will be three play buttons, one for each version).
> * The site should have a light mode and a dark mode
> * The color theme for dark mode is subtle blues, soft blacks and grays, and text in shades of white (and some occasional light blues).
> * The color theme for light mode is subtle reds, off-whites and creams, and text in shades of black (and some occasional dark reds).
> * Theme matches the user's system default, and if they have none or an adaptable one, then it defaults to dark mode.
>
> Let me know if you need any clarification before writing a ticket for Claude Code to implement these changes. Also, let me know if I've missed anything.

**Dec 16, 21:05** (with a screenshot of Directed's title, answering Claude (chat)'s questions):
> I like the weathered stone for the black words, light mode one. The white, dark mode one looks less clean. It doesn't contrast well enough against its background. Either the background isn't black enough, or the lettering isn't white enough. I also want "remade" to be in a different font. Still all caps, but a more modern, neon type font. That's why its colored and flickers into existence like a neon sign.
>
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
> I want a light dark switch, yes.
>
> Yes, game pages match the new themes. I think it should be possible to make the terminal match the theme as well.
>
> Its already been graded, so no issue. I'm just editing post-submission.
>
> I also like all your suggestions. Give me new title mocks for the dark mode before writing up tickets.

**Dec 16, 21:13** (choosing from the mocks):
> * I like title C for dark mode and the existing light mode.
> * I like sign 2, thin tube. Note that "Remade" should be smaller so it fits a bit inwards of the outer edge of "Forgotten."
> * I also want directed to have a real light mode, yes.
>
> Write out the tickets if ready.

**"All your suggestions"** are Claude (chat)'s additions from 20:45 that the owner accepted: a short intro that any click or key skips and that doesn't replay after a game; reduced-motion support and a flicker slow enough for photosensitive visitors; arrow keys and touch on the selector, plus an outline so green isn't the only cue; Directed's info showing on load; a stacked title on phones; dropping the old intro line; keeping clear of the Netlify badge; waking the game server during the intro.

This is the first of three tickets: **A** (this one), **B** (`B4-CC-B-selector-and-info.md`: the selector box, spectrum line and info panel) and **C** (`B4-CC-C-terminal-themes.md`: the terminal follows the theme, and Directed's light mode).

---

## Run mode: **Auto mode**

**Why auto is fine:** the design choices are settled, and the code below was already run by Claude (chat) on a copy of `site/` from snapshot 08. Your job is to put it in place and check it. Only static files change.

**When:** first. Use a new desktop session in the project root with the worktree toggle **off**. B and C build on this one, so commit it before starting B.

**Paste:** `Run ticket docs/tickets/B4-CC-A-themes-and-title.md. Follow its ground rules exactly.`

---

## What it does

- **Two themes.** Dark is near-black with subtle blues; light is cream with subtle reds. The page follows the system, and a round switch in the top-right corner overrides it.
  - Browsers report only "light" or "dark", so a system set to switch automatically gets whichever one is active now. Anything that isn't "light" gets dark.
- **The title** becomes shapes traced from Directed's ASCII title, with a stone finish: white with a gray edge in dark, black with a tan edge in light. "REMADE" is a thin neon tube beside "ISLAND", blue in dark and red in light.
- **The intro's first half:** the title fades in from above, then the sign flickers on. Ticket B adds the rest.
- **On the game page** the title shrinks to a small logo, so it doesn't push the terminal down.
- The four version cards stay for now, in the new colors. Ticket B replaces them.

## Ground rules

1. **No git writes.** The owner commits.
2. Change only `site/index.html`, `site/style.css`, `site/app.js` and the top-level `"title"` in `site/versions.json`, plus `docs/EVIDENCE_LOG.md` (append only). Don't touch `site/config.js`, `server/`, any version folder, `CLAUDE.md` or `.claude/`.
3. Keep `app.js`'s rule: no `innerHTML`.
4. Use the code below as it is. If it doesn't fit what's in the files, stop and ask. Don't redraw or "clean up" the path data.
5. Don't add libraries, web fonts or outside requests.
6. Don't deploy or run `make site`. Don't leave servers running. `make check-original` → `OK` at the end.

---

## Part A1 — `index.html`

1. Change `<title>` to `The Forgotten Island, Remade`.
2. In `<head>`, **directly before** the stylesheet link, add the block below. It has to run before the first paint, or visitors see a flash of the wrong theme.

```html
  <script>
    // Before first paint: pick the theme, and hold the page for the intro.
    (function () {
      var root = document.documentElement, theme = null;
      try { theme = localStorage.getItem("fi-theme"); } catch (e) { /* storage blocked: follow the system */ }
      if (theme !== "light" && theme !== "dark") {
        theme = matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
      }
      root.dataset.theme = theme;
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
        root.classList.add("intro-wait");
        // If app.js never starts the intro, show the finished page anyway.
        setTimeout(function () { root.classList.remove("intro-wait"); }, 2000);
      }
    })();
  </script>
```

3. Directly after `<body>`, add the switch:

```html
  <button type="button" id="theme-toggle" class="theme-toggle">
    <svg class="icon-sun" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>
    <svg class="icon-moon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></svg>
  </button>
```

4. Replace `<h1 id="title">The Forgotten Island</h1>` with this. Leave the `.lede` line under it alone (ticket B removes it).

```html
    <h1 id="title" class="title">
      <span class="sr-only">The Forgotten Island, Remade</span>
      <!-- Letters traced from Directed's ASCII title (collab-version/main.py, TITLE_ART).
           "Remade" is Quicksand (SIL Open Font License), converted to outlines. -->
      <svg class="title-defs" width="0" height="0" aria-hidden="true">
        <defs>
          <path id="t-the" fill-rule="evenodd" d="M0 0L9 0L8 2L5.9 2L5.5 2.8L5.5 12.8L5.9 14L3.1 14L3.5 12.8L3.5 2.8L3.1 2L1 2ZM9.9 0L11.9 2.4L11.9 5.4L12.4 6L15.4 6L15.9 5.4L15.9 2.4L17.9 0L17.9 14L15.9 11.8L15.9 8.6L15.4 8L12.4 8L11.9 8.6L11.9 11.8L9.9 14ZM19.3 0.8L20 0L26.8 0L27.8 2L26.8 4L25.8 2L21.8 2L21.3 2.6L21.3 5.4L21.8 6L23.8 6L24.4 7L23.8 8L21.8 8L21.3 8.6L21.3 11.4L21.8 12L25.8 12L26.8 10L27.8 12L26.8 14L20 14L19.3 13.2Z"/>
          <path id="t-forgotten" fill-rule="evenodd" d="M0.5 0.8L1.2 0L8 0L9 2L8 4L7 2L3 2L2.5 2.6L2.5 5.4L3 6L5 6L5.6 7L5 8L3 8L2.5 8.6L2.5 11.8L0.5 14ZM9.9 0.8L10.6 0L17.2 0L17.9 0.8L17.9 13.2L17.2 14L10.6 14L9.9 13.2ZM12.4 2L11.9 2.6L11.9 11.4L12.4 12L15.4 12L15.9 11.4L15.9 2.6L15.4 2ZM19.3 0.8L20 0L26.6 0L27.3 0.8L27.3 7.2L26.6 8L24.2 8L25.8 12L27.8 12L26.8 14L24.8 14L22 8L21.3 8.6L21.3 11.8L19.3 14ZM21.8 2L21.3 2.6L21.3 5.4L21.8 6L24.8 6L25.3 5.4L25.3 2.6L24.8 2ZM28.7 0.8L29.4 0L36.2 0L37.2 2L36.2 4L35.2 2L31.2 2L30.7 2.6L30.7 11.4L31.2 12L34.2 12L34.7 11.4L34.7 10L33.2 10L32.2 8L36 8L36.7 8.8L36.7 13.2L36 14L29.4 14L28.7 13.2ZM38.1 0.8L38.8 0L45.4 0L46.1 0.8L46.1 13.2L45.4 14L38.8 14L38.1 13.2ZM40.6 2L40.1 2.6L40.1 11.4L40.6 12L43.6 12L44.1 11.4L44.1 2.6L43.6 2ZM47 0L56 0L55 2L52.9 2L52.5 2.8L52.5 12.8L52.9 14L50.1 14L50.5 12.8L50.5 2.8L50.1 2L48 2ZM56.4 0L65.4 0L64.4 2L62.3 2L61.9 2.8L61.9 12.8L62.3 14L59.5 14L59.9 12.8L59.9 2.8L59.5 2L57.4 2ZM66.3 0.8L67 0L73.8 0L74.8 2L73.8 4L72.8 2L68.8 2L68.3 2.6L68.3 5.4L68.8 6L70.8 6L71.4 7L70.8 8L68.8 8L68.3 8.6L68.3 11.4L68.8 12L72.8 12L73.8 10L74.8 12L73.8 14L67 14L66.3 13.2ZM75.7 0.8L76.2 0L77.2 0L81.7 8.4L81.7 2.4L83.7 0L83.7 13.2L83.2 14L82.2 14L77.7 5.6L77.7 11.8L75.7 14Z"/>
          <path id="t-island" fill-rule="evenodd" d="M0 0L9 0L8 2L5.9 2L5.5 2.8L5.5 11.2L5.9 12L9 12L8 14L1 14L0 12L3.1 12L3.5 11.2L3.5 2.8L3.1 2L1 2ZM9.9 0.8L10.6 0L17.4 0L18.4 2L17.4 4L16.4 2L12.4 2L11.9 2.6L11.9 5.4L12.4 6L17.2 6L17.9 6.8L17.9 13.2L17.2 14L10.4 14L9.4 12L10.4 10L11.4 12L15.4 12L15.9 11.4L15.9 8.6L15.4 8L10.6 8L9.9 7.2ZM19.3 0.8L19.8 0L20.8 0L21.3 1L21.3 11.4L21.8 12L25.8 12L26.8 10L27.8 12L26.8 14L20 14L19.3 13.2ZM28.7 0.8L29.4 0L36 0L36.7 0.8L36.7 14L34.7 11.8L34.7 8.6L34.2 8L31.2 8L30.7 8.6L30.7 11.8L28.7 14ZM31.2 2L30.7 2.6L30.7 5.4L31.2 6L34.2 6L34.7 5.4L34.7 2.6L34.2 2ZM38.1 0.8L38.6 0L39.6 0L44.1 8.4L44.1 2.4L46.1 0L46.1 13.2L45.6 14L44.6 14L40.1 5.6L40.1 11.8L38.1 14ZM47.5 0.8L48.2 0L54 0L55.5 3L55.5 11L54 14L48.2 14L47.5 13.2ZM50 2L49.5 2.6L49.5 11.4L50 12L52 12L53.5 9.6L53.5 4.4L52 2Z"/>
          <path id="t-remade" d="M0.71 0Q0.63 0 0.58 -0.05Q0.52 -0.1 0.52 -0.17V-3.73Q0.52 -3.8 0.57 -3.85Q0.62 -3.9 0.69 -3.9H2.2Q2.51 -3.9 2.76 -3.76Q3.01 -3.63 3.16 -3.39Q3.3 -3.15 3.3 -2.85Q3.3 -2.6 3.21 -2.4Q3.12 -2.19 2.96 -2.05Q2.8 -1.91 2.6 -1.84L2.4 -1.9Q2.61 -1.88 2.79 -1.77Q2.96 -1.65 3.07 -1.46Q3.18 -1.26 3.19 -0.98Q3.19 -0.74 3.21 -0.61Q3.23 -0.47 3.27 -0.41Q3.31 -0.34 3.37 -0.3Q3.43 -0.27 3.45 -0.21Q3.47 -0.14 3.43 -0.09Q3.41 -0.04 3.37 -0.03Q3.33 -0.01 3.28 -0.01Q3.24 -0.01 3.19 -0.03Q3.11 -0.07 3.03 -0.17Q2.95 -0.26 2.9 -0.45Q2.85 -0.63 2.85 -0.96Q2.85 -1.18 2.78 -1.31Q2.71 -1.45 2.6 -1.53Q2.49 -1.6 2.36 -1.64Q2.23 -1.67 2.11 -1.67H0.81L0.87 -1.74V-0.17Q0.87 -0.1 0.83 -0.05Q0.79 0 0.71 0ZM0.81 -1.97H2.21Q2.4 -1.99 2.57 -2.1Q2.74 -2.21 2.84 -2.4Q2.94 -2.59 2.94 -2.84Q2.94 -3.15 2.73 -3.36Q2.51 -3.57 2.17 -3.57H0.84L0.87 -3.65V-1.89ZM4.74 -3.9H6.79Q6.86 -3.9 6.91 -3.85Q6.96 -3.81 6.96 -3.73Q6.96 -3.66 6.91 -3.62Q6.86 -3.57 6.79 -3.57H4.87L4.93 -3.67V-2.1L4.87 -2.17H6.54Q6.6 -2.17 6.65 -2.12Q6.7 -2.07 6.7 -2.01Q6.7 -1.93 6.65 -1.89Q6.6 -1.84 6.54 -1.84H4.88L4.93 -1.9V-0.3L4.9 -0.33H6.79Q6.86 -0.33 6.91 -0.28Q6.96 -0.23 6.96 -0.16Q6.96 -0.09 6.91 -0.04Q6.86 0 6.79 0H4.74Q4.68 0 4.63 -0.05Q4.58 -0.1 4.58 -0.17V-3.73Q4.58 -3.8 4.63 -3.85Q4.68 -3.9 4.74 -3.9ZM8.23 -3.9Q8.27 -3.9 8.31 -3.88Q8.35 -3.87 8.38 -3.83L9.92 -1.52L9.77 -1.53L11.31 -3.83Q11.37 -3.91 11.46 -3.9Q11.53 -3.9 11.57 -3.85Q11.62 -3.81 11.62 -3.73V-0.17Q11.62 -0.1 11.57 -0.05Q11.52 0 11.45 0Q11.37 0 11.32 -0.05Q11.27 -0.1 11.27 -0.17V-3.39L11.37 -3.38L9.96 -1.25Q9.94 -1.21 9.91 -1.2Q9.88 -1.18 9.83 -1.18Q9.79 -1.18 9.76 -1.2Q9.72 -1.21 9.7 -1.25L8.28 -3.4L8.39 -3.48V-0.17Q8.39 -0.1 8.34 -0.05Q8.3 0 8.22 0Q8.15 0 8.11 -0.05Q8.06 -0.1 8.06 -0.17V-3.73Q8.06 -3.8 8.11 -3.85Q8.16 -3.9 8.23 -3.9ZM14.29 -3.47 12.94 -0.11Q12.92 -0.05 12.88 -0.02Q12.84 0.01 12.79 0.01Q12.71 0.01 12.67 -0.04Q12.63 -0.08 12.63 -0.14Q12.62 -0.17 12.63 -0.21L14.1 -3.81Q14.13 -3.87 14.17 -3.89Q14.21 -3.92 14.27 -3.92Q14.33 -3.92 14.37 -3.89Q14.41 -3.86 14.43 -3.81L15.9 -0.22Q15.91 -0.19 15.91 -0.16Q15.91 -0.08 15.86 -0.04Q15.81 0.01 15.74 0.01Q15.69 0.01 15.64 -0.03Q15.6 -0.06 15.58 -0.11L14.19 -3.49ZM13.26 -1.13 13.4 -1.45H15.13L15.2 -1.13ZM18.5 -3.9Q18.91 -3.9 19.22 -3.74Q19.53 -3.59 19.73 -3.31Q19.93 -3.04 20.03 -2.69Q20.13 -2.33 20.13 -1.95Q20.13 -1.42 19.95 -0.97Q19.78 -0.53 19.42 -0.26Q19.06 0 18.5 0H17.08Q17.01 0 16.96 -0.05Q16.91 -0.1 16.91 -0.17V-3.73Q16.91 -3.8 16.96 -3.85Q17.01 -3.9 17.08 -3.9ZM18.45 -0.33Q18.92 -0.33 19.21 -0.55Q19.5 -0.76 19.64 -1.13Q19.77 -1.5 19.77 -1.95Q19.77 -2.27 19.7 -2.57Q19.62 -2.86 19.46 -3.08Q19.3 -3.31 19.05 -3.44Q18.8 -3.57 18.45 -3.57H17.23L17.26 -3.62V-0.27L17.23 -0.33ZM21.41 -3.9H23.45Q23.52 -3.9 23.57 -3.85Q23.62 -3.81 23.62 -3.73Q23.62 -3.66 23.57 -3.62Q23.52 -3.57 23.45 -3.57H21.53L21.59 -3.67V-2.1L21.53 -2.17H23.2Q23.27 -2.17 23.32 -2.12Q23.37 -2.07 23.37 -2.01Q23.37 -1.93 23.32 -1.89Q23.27 -1.84 23.2 -1.84H21.54L21.59 -1.9V-0.3L21.56 -0.33H23.45Q23.52 -0.33 23.57 -0.28Q23.62 -0.23 23.62 -0.16Q23.62 -0.09 23.57 -0.04Q23.52 0 23.45 0H21.41Q21.34 0 21.29 -0.05Q21.24 -0.1 21.24 -0.17V-3.73Q21.24 -3.8 21.29 -3.85Q21.34 -3.9 21.41 -3.9Z"/>
          <linearGradient id="stone-fill-dark" x1="0" y1="0" x2="0" y2="14" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#e1e9f1"/></linearGradient>
          <linearGradient id="stone-fill-light" x1="0" y1="0" x2="0" y2="14" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#4a4444"/><stop offset="1" stop-color="#151212"/></linearGradient>
          <filter id="stone-dark" x="-5%" y="-10%" width="110%" height="120%" color-interpolation-filters="sRGB">
            <feTurbulence type="fractalNoise" baseFrequency=".32 .5" numOctaves="4" seed="7" result="noise"/>
            <feColorMatrix in="noise" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.1 .9 0 0 -.55" result="grain"/>
            <feGaussianBlur in="SourceAlpha" stdDeviation=".36" result="soft"/>
            <feComposite in="soft" in2="grain" operator="arithmetic" k1=".42" k2=".75" result="bump"/>
            <feDiffuseLighting in="bump" surfaceScale="1.7" diffuseConstant="1.2" lighting-color="#fff" result="light"><feDistantLight azimuth="235" elevation="55"/></feDiffuseLighting>
            <feComposite in="SourceGraphic" in2="light" operator="arithmetic" k1=".5" k2=".52" result="lit"/>
            <feComposite in="lit" in2="SourceAlpha" operator="in"/>
          </filter>
          <filter id="stone-light" x="-5%" y="-10%" width="110%" height="120%" color-interpolation-filters="sRGB">
            <feTurbulence type="fractalNoise" baseFrequency=".32 .5" numOctaves="4" seed="7" result="noise"/>
            <feColorMatrix in="noise" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.1 .9 0 0 -.55" result="grain"/>
            <feGaussianBlur in="SourceAlpha" stdDeviation=".42" result="soft"/>
            <feComposite in="soft" in2="grain" operator="arithmetic" k1=".38" k2=".8" result="bump"/>
            <feDiffuseLighting in="bump" surfaceScale="1.7" diffuseConstant="1.1" lighting-color="#fff" result="light"><feDistantLight azimuth="235" elevation="50"/></feDiffuseLighting>
            <feComposite in="SourceGraphic" in2="light" operator="arithmetic" k1="1" k2=".16" result="lit"/>
            <feComposite in="lit" in2="SourceAlpha" operator="in"/>
          </filter>
          <filter id="glow-wide" x="-40%" y="-200%" width="180%" height="500%"><feGaussianBlur stdDeviation="1.9"/></filter>
          <filter id="glow-near" x="-20%" y="-80%" width="140%" height="260%"><feGaussianBlur stdDeviation=".5"/></filter>
        </defs>
      </svg>
      <span class="title-art">
      <svg class="title-stone wide" viewBox="-2 -2 121.6 37.5" aria-hidden="true">
        <g class="title-edge" transform="translate(.5 .7)"><use href="#t-the" transform="translate(0 0)"/><use href="#t-forgotten" transform="translate(33.2 0)"/><use href="#t-island" transform="translate(30.7 18)"/></g>
        <g class="title-face face-dark" filter="url(#stone-dark)" fill="url(#stone-fill-dark)"><use href="#t-the" transform="translate(0 0)"/><use href="#t-forgotten" transform="translate(33.2 0)"/><use href="#t-island" transform="translate(30.7 18)"/></g>
        <g class="title-face face-light" filter="url(#stone-light)" fill="url(#stone-fill-light)"><use href="#t-the" transform="translate(0 0)"/><use href="#t-forgotten" transform="translate(33.2 0)"/><use href="#t-island" transform="translate(30.7 18)"/></g>
      </svg>
      <svg class="title-sign wide" viewBox="-2 -2 121.6 37.5" aria-hidden="true">
        <g transform="translate(88.6 31.8)"><use href="#t-remade" class="glow-wide" filter="url(#glow-wide)"/><use href="#t-remade" class="glow-near" filter="url(#glow-near)"/><use href="#t-remade" class="tube"/></g>
      </svg>
      <svg class="title-stone stacked" viewBox="-2 -2 88.2 64.5" aria-hidden="true">
        <g class="title-edge" transform="translate(.5 .7)"><use href="#t-the" transform="translate(28.2 0)"/><use href="#t-forgotten" transform="translate(0 18)"/><use href="#t-island" transform="translate(14.1 36)"/></g>
        <g class="title-face face-dark" filter="url(#stone-dark)" fill="url(#stone-fill-dark)"><use href="#t-the" transform="translate(28.2 0)"/><use href="#t-forgotten" transform="translate(0 18)"/><use href="#t-island" transform="translate(14.1 36)"/></g>
        <g class="title-face face-light" filter="url(#stone-light)" fill="url(#stone-fill-light)"><use href="#t-the" transform="translate(28.2 0)"/><use href="#t-forgotten" transform="translate(0 18)"/><use href="#t-island" transform="translate(14.1 36)"/></g>
      </svg>
      <svg class="title-sign stacked" viewBox="-2 -2 88.2 64.5" aria-hidden="true">
        <g transform="translate(44.5 59.5) scale(1.25)"><use href="#t-remade" class="glow-wide" filter="url(#glow-wide)"/><use href="#t-remade" class="glow-near" filter="url(#glow-near)"/><use href="#t-remade" class="tube"/></g>
      </svg>
      </span>
    </h1>
```

**How the title is built, so nothing gets simplified away:**
- Each word is defined once and reused in two layouts: `wide`, and `stacked` for phones.
- Each theme has its own copy of the letters. The unused one is `display: none`, so its filter doesn't run.
- The sign is a separate `<svg>` on top. If it were in the same one, every step of the flicker would redraw the stone texture.

## Part A2 — `style.css`

1. Replace the whole `:root { … }` block at the top with:

```css
/* ---- Themes. The script in <head> sets data-theme before the first paint; dark is the default. ---- */
:root {
  color-scheme: dark;
  --bg: #090b0f;
  --panel: #11161d;
  --raised: #1a222c;
  --line: #2b3744;
  --text: #e9edf2;
  --muted: #a3afbd;
  --accent: #8cc0ee;
  --on-accent: #0b1218;
  --error: #f3978c;
  --select: rgba(72, 190, 122, 0.24);
  --select-edge: #5fd08f;
  --title-edge: #34383e;
  --sign-tube: #d6edff;
  --sign-near: #4aa8ff;
  --sign-wide: #1f86ff;
  --sign-near-opacity: 0.9;
  --sign-wide-opacity: 0.95;
  font-family: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
}
:root[data-theme="light"] {
  color-scheme: light;
  --bg: #f6f0e4;
  --panel: #fcf8f0;
  --raised: #f3e3d9;
  --line: #d9c4b5;
  --text: #1d1917;
  --muted: #5f5450;
  --accent: #8f2a28;
  --on-accent: #fdf7ee;
  --error: #a3231f;
  --select: rgba(46, 125, 78, 0.2);
  --select-edge: #2e7d4e;
  --title-edge: #c9b8a8;
  --sign-tube: #c41d1d;
  --sign-near: #e5322b;
  --sign-wide: #ff4a3d;
  --sign-near-opacity: 0.45;
  --sign-wide-opacity: 0.55;
}
```

2. Delete the `h1 { … }` rule.
3. `.error`: use `color: var(--error);`.
4. `button:hover:not(:disabled)`: use `color: var(--on-accent);` instead of `var(--bg)`.
5. In both `.fullscreen-toggle` rules, replace `rgba(15, 20, 18, 0.75)` with `color-mix(in srgb, var(--panel) 80%, transparent)`.
6. Leave the `#000` terminal backgrounds alone. Ticket C handles them.
7. At the end of the file, add:

```css
/* ---- Title ---- */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}
.title { margin: 0; }
.title-defs { position: absolute; }
.title-art {
  display: block;
  position: relative;
  width: min(100%, 980px);
  margin: 0 auto;
}
.title-art svg { display: block; width: 100%; height: auto; overflow: visible; }
/* The sign is its own layer, so its flicker doesn't redraw the stone texture. */
.title-art .title-sign { position: absolute; inset: 0; }
.title-edge { fill: var(--title-edge); }
.face-light { display: none; }
:root[data-theme="light"] .face-light { display: inline; }
:root[data-theme="light"] .face-dark { display: none; }
.title-sign .tube { fill: var(--sign-tube); }
.title-sign .glow-near { fill: var(--sign-near); opacity: var(--sign-near-opacity); }
.title-sign .glow-wide { fill: var(--sign-wide); opacity: var(--sign-wide-opacity); }
.title-art .stacked { display: none; }
@media (max-width: 640px) {
  .title-art { width: min(100%, 420px); }
  .title-art .wide { display: none; }
  .title-art .stacked { display: block; }
}

/* ---- Intro. The page's normal CSS is the finished state. "intro-wait" hides things until
   versions.json is in; "intro-run" plays the animations; removing both skips to the end. ---- */
.intro-wait .title-art { visibility: hidden; }
.intro-run .title-stone { animation: title-drop 0.8s cubic-bezier(0.2, 0.8, 0.3, 1) both; will-change: transform, opacity; }
.intro-run .title-sign { animation: sign-on 0.7s linear 0.85s both; }
@keyframes title-drop {
  from { opacity: 0; transform: translateY(-70px); }
  to { opacity: 1; transform: none; }
}
/* Two dips, so never more than three flashes in a second. */
@keyframes sign-on {
  0%, 8% { opacity: 0; }
  12%, 26% { opacity: 0.85; }
  30%, 52% { opacity: 0.12; }
  56%, 72% { opacity: 0.9; }
  76%, 84% { opacity: 0.45; }
  90%, 100% { opacity: 1; }
}

.theme-toggle {
  position: absolute;
  top: 14px;
  right: 14px;
  z-index: 2;
  width: 40px;
  height: 40px;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-color: var(--line);
  border-radius: 50%;
}
.theme-toggle svg { display: block; }
.theme-toggle .icon-moon { display: none; }
:root[data-theme="light"] .theme-toggle .icon-moon { display: block; }
:root[data-theme="light"] .theme-toggle .icon-sun { display: none; }

/* While a game is open the title shrinks, so the terminal isn't pushed down the page. */
body.playing .title-art { width: 260px; margin: 0; }
```

## Part A3 — `app.js` and `versions.json`

1. **`els`:** remove the `title` entry and add `themeToggle: document.getElementById("theme-toggle"),`.
2. **`renderModes()`:** delete `els.title.textContent = data.title;`. It would wipe out the drawn title. Keep `document.title = data.title;`.
3. **`versions.json`:** change the top-level `"title"` to `"The Forgotten Island, Remade"`. Nothing else in that file changes.
4. Directly **before** `let data = null;`, add:

```js
// Theme. The script in index.html already set data-theme before the first paint. The page
// follows the system until the switch is used; a choice that differs from the system's is
// remembered, and switching back to the system's theme follows the system again.
const root = document.documentElement;
const systemLight = window.matchMedia("(prefers-color-scheme: light)");

function systemTheme() {
  return systemLight.matches ? "light" : "dark"; // browsers report nothing finer than this
}

function currentTheme() {
  return root.dataset.theme === "light" ? "light" : "dark";
}

function savedTheme() {
  try {
    const theme = localStorage.getItem("fi-theme");
    return theme === "light" || theme === "dark" ? theme : null;
  } catch (err) {
    return null;
  }
}

function applyTheme(theme) {
  root.dataset.theme = theme;
  const label = theme === "light" ? "Switch to dark mode" : "Switch to light mode";
  els.themeToggle.setAttribute("aria-label", label);
  els.themeToggle.title = label;
}

els.themeToggle.addEventListener("click", () => {
  const next = currentTheme() === "light" ? "dark" : "light";
  try {
    if (next === systemTheme()) localStorage.removeItem("fi-theme");
    else localStorage.setItem("fi-theme", next);
  } catch (err) {
    // storage blocked: the choice lasts until the page is reloaded
  }
  applyTheme(next);
});

systemLight.addEventListener("change", () => {
  if (!savedTheme()) applyTheme(systemTheme());
});

applyTheme(currentTheme());

// Intro. Plays once per page load, when versions.json is in (or has failed). Any click, tap or
// key jumps to the end. The finished page is the normal CSS, so ending it is removing a class.
const INTRO_MS = 1600;

function startIntro() {
  if (!root.classList.contains("intro-wait")) return; // reduced motion, or the 2 s fallback ran
  root.classList.replace("intro-wait", "intro-run");
  const end = () => {
    root.classList.remove("intro-run");
    clearTimeout(timer);
    document.removeEventListener("pointerdown", end, true);
    document.removeEventListener("keydown", end, true);
  };
  const timer = setTimeout(end, INTRO_MS);
  document.addEventListener("pointerdown", end, true);
  document.addEventListener("keydown", end, true);
}
```

5. In `play()`, after `els.player.hidden = false;`, add `document.body.classList.add("playing");`. In `backToChooser()`, after `els.chooser.hidden = false;`, add `document.body.classList.remove("playing");`.
6. At the end of the file, add `.finally(startIntro)` to the `fetch("versions.json")` chain, after its `.catch(…)`. The intro must also start when the file fails to load, or the title would stay hidden for 2 seconds.

## Part A4 — Checks

- `node --check site/app.js`, and `python3 -m json.tool site/versions.json > /dev/null`.
- `grep -n "0f1412\|18201c\|2c3a33\|9aaba2\|d9b45a\|f08a7e\|15, 20, 18" site/style.css` finds nothing (no old colors left).
- Serve `site/` and check in your built-in browser, if you have it. Otherwise say so.
  - Both themes at 1280px and 375px wide: the whole title shows, REMADE's right end sits slightly inside FORGOTTEN's, and there's no sideways scrolling.
  - The switch changes the theme, and the choice survives a reload. Switching back to the system's theme removes `fi-theme` from `localStorage`.
  - The intro plays on load, a key press skips it, and it doesn't replay after Play → Back.
  - With reduced motion on, the finished page shows straight away.
  - No console errors. A 404 for `favicon.ico` was there before and doesn't count.
- Stop the server. `make check-original` → `OK`.

**Already tested by Claude (chat)** on a copy of `site/`, in Chrome only: all of the above, plus `versions.json` and `app.js` each failing to load (the title still appears). Every text color is at least 5.9:1 against the backgrounds it's used on.

## Part A5 — Log and report

1. Append to `docs/EVIDENCE_LOG.md` (read only the latest entry, to match the format): **"Site: light and dark themes and a redrawn title (Stage 10b, post-submission)"**. Include:
   - the project had already been submitted and graded, so this isn't part of the graded version;
   - what changed, and that no version's code changed;
   - the title's letters were traced from Directed's ASCII art by Claude (chat); REMADE is set in Quicksand (SIL Open Font License) and converted to outlines;
   - the owner chose the finish and the sign from mocks, after rejecting the first dark version for weak contrast;
   - "Who did the work: Claude Code (ticket B4-CC-A); design and choices by Owner; title drawing and code in the ticket by Claude (chat)";
   - what you checked and what you couldn't. "Live after the next Netlify drop."
2. Report the files changed, the results, and this commit command:
   `git add site/index.html site/style.css site/app.js site/versions.json docs/EVIDENCE_LOG.md docs/tickets/B4-CC-A-themes-and-title.md && git commit -m "Site: light and dark themes, redrawn title"`

---

## Owner checks

Run `make serve-site` and open http://localhost:8000.

1. **Chrome:** reload a few times. The title should come down smoothly and the sign should flicker on after it lands.
2. **Safari:** this matters most, because the stone texture couldn't be tested there.
   - **Looks the same as Chrome:** good.
   - **Blurry, missing texture, or choppy:** don't commit. Bring a screenshot to a chat. The fix is to swap the drawn texture for a ready-made image.
3. **The switch:** flip it, reload, and check that it stuck.
4. **Phone size:** narrow the window until the title stacks onto three lines.
5. Then commit and move on to ticket B. There's no need to deploy yet.
