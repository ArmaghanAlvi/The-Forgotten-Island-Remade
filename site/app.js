// Start screen for The Forgotten Island.
// Reads versions.json, draws the selector and each mode's info, and loads the
// chosen version into an <iframe> that points at the terminal server.
// Adding a version later only means editing versions.json.

const els = {
  left: document.getElementById("spectrum-left"),
  right: document.getElementById("spectrum-right"),
  choices: document.getElementById("choices"),
  pickerBox: document.getElementById("picker-box"),
  glass: document.getElementById("glass"),
  info: document.getElementById("info"),
  loadError: document.getElementById("load-error"),
  chooser: document.getElementById("chooser"),
  player: document.getElementById("player"),
  nowPlaying: document.getElementById("now-playing"),
  wrap: document.getElementById("terminal-wrap"),
  slot: document.getElementById("terminal-slot"),
  about: document.getElementById("about"),
  restart: document.getElementById("restart"),
  back: document.getElementById("back"),
  fullscreen: document.getElementById("fullscreen"),
  themeToggle: document.getElementById("theme-toggle"),
  themeNote: document.getElementById("theme-note"),
};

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

let terminalTheme = null; // the theme the running game was started with; null when none is open

function updateThemeNote() {
  els.themeNote.hidden = terminalTheme === null || terminalTheme === currentTheme();
}

function applyTheme(theme) {
  root.dataset.theme = theme;
  const label = theme === "light" ? "Switch to dark mode" : "Switch to light mode";
  els.themeToggle.setAttribute("aria-label", label);
  els.themeToggle.title = label;
  updateThemeNote();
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
// The last part ends at about 8.5 s. The rest is slack for a late first frame; nothing changes on screen.
// This must stay longer than 3.16 s times --intro-scale in style.css, or the end is cut off.
const INTRO_MS = 9300;

function startIntro() {
  if (!root.classList.contains("intro-wait")) return; // reduced motion, or the 2 s fallback ran
  root.classList.replace("intro-wait", "intro-run");
  const end = (event) => {
    root.classList.remove("intro-run");
    clearTimeout(timer);
    document.removeEventListener("pointerdown", end, true);
    document.removeEventListener("keydown", end, true);
    if (event && event.type === "pointerdown") ignoreClickElsewhere(event.target);
  };
  const timer = setTimeout(end, INTRO_MS);
  document.addEventListener("pointerdown", end, true);
  document.addEventListener("keydown", end, true);
}

// The press that skips the intro makes everything appear at once, and on a touch screen its
// click can land on a button that wasn't there yet. Let that click through only if it's on the
// same control as the press. The next press or key ends the watch.
function ignoreClickElsewhere(target) {
  const control = (node) => node.closest("button, label, .glass");
  const pressed = control(target);
  const watch = new AbortController();
  const listen = { capture: true, signal: watch.signal };
  document.addEventListener("click", (event) => {
    watch.abort();
    if (control(event.target) === pressed) return;
    event.preventDefault();
    event.stopPropagation();
  }, listen);
  for (const name of ["pointerdown", "keydown"]) {
    document.addEventListener(name, () => watch.abort(), listen);
  }
}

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

// The rows of a version's "labor" named in keys, as a <dl>, or null if there are none.
function factList(v, keys) {
  const labor = v.labor || {};
  const rows = keys.filter((key) => labor[key] !== undefined && labor[key] !== null && labor[key] !== "");
  if (rows.length === 0) return null;
  const dl = el("dl", null, "facts");
  for (const key of rows) dl.append(el("dt", key), el("dd", String(labor[key])));
  return dl;
}

function playButton(v, label) {
  const ready = v.status === "ready";
  const button = el("button", ready ? label : `${label} (not made yet)`, "play");
  button.type = "button";
  button.disabled = !ready;
  button.addEventListener("click", () => play(v.id));
  return button;
}

// One mode's name, description, facts and Play button; several versions get a card each.
function infoPanel(mode) {
  const panel = el("article", null, "info-panel");
  panel.append(el("h2", mode.label), el("p", mode.description));
  const versions = mode.versions.map(versionById).filter(Boolean);
  if (versions.length > 1) {
    const runs = el("div", null, "runs");
    for (const v of versions) {
      const run = el("section", null, "run");
      const facts = factList(v, mode.facts);
      run.append(el("h3", v.label), ...(facts ? [facts] : []), playButton(v, `Play ${v.label}`));
      runs.append(run);
    }
    panel.append(runs);
  } else {
    for (const v of versions) {
      const facts = factList(v, mode.facts);
      panel.append(...(facts ? [facts] : []), playButton(v, "Play"));
    }
  }
  return panel;
}

// The selector. The radio buttons are the real control; the green glass on top shows which one
// is checked and can be dragged. select() is the one way to change the selection.
const START_MODE = "directed";
const SLIDE_MS = 250; // the glass's slide, as in style.css
const DRAG_SLOP = 5; // less movement than this is a click
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const options = []; // { input, panel } for each mode, in the order of versions.json
let landing = 0; // timer: the info changes when the glass lands
let drag = null;

function renderModes() {
  document.title = data.title;
  els.left.textContent = data.spectrum.left;
  els.right.textContent = data.spectrum.right;
  for (const label of [els.left, els.right]) {
    label.style.setProperty("--chars", label.textContent.length); // the intro types it in this many steps
  }

  data.modes.forEach((mode, index) => {
    const input = el("input", null, "sr-only");
    input.type = "radio";
    input.name = "mode";
    input.value = mode.id;
    input.addEventListener("change", () => select(index));
    const option = el("label", null, "option");
    option.style.setProperty("--i", index); // its turn in the intro
    option.append(input, el("span", mode.label));
    els.glass.before(option);

    const panel = infoPanel(mode);
    els.info.append(panel);
    options.push({ input, panel });
  });

  els.pickerBox.style.setProperty("--count", options.length);
  const start = Math.max(0, data.modes.findIndex((mode) => mode.id === START_MODE));
  options[start].input.checked = true;
  moveGlass(start);
  showInfo(start);
  els.choices.hidden = false;
}

function moveGlass(position) {
  els.pickerBox.style.setProperty("--pos", position);
}

function showInfo(index) {
  options.forEach(({ panel }, i) => panel.classList.toggle("is-current", i === index));
}

function select(index) {
  clearTimeout(landing); // an earlier selection may still be on its way
  options[index].input.checked = true;
  moveGlass(index);
  if (reducedMotion.matches) showInfo(index);
  else landing = setTimeout(showInfo, SLIDE_MS, index);
}

// Where the glass is on screen right now, in sections from the left; a fraction mid-slide.
function glassPosition() {
  const box = els.pickerBox.getBoundingClientRect();
  const glass = els.glass.getBoundingClientRect();
  const center = glass.left + glass.width / 2 - box.left - els.pickerBox.clientLeft;
  return (center / els.pickerBox.clientWidth) * options.length - 0.5;
}

els.glass.addEventListener("pointerdown", (event) => {
  if (drag || event.button !== 0) return;
  clearTimeout(landing);
  const from = glassPosition();
  drag = { pointer: event.pointerId, x: event.clientX, from, to: from, moved: false };
  els.glass.setPointerCapture(event.pointerId);
  moveGlass(from); // if it was caught mid-slide, it stops here
  els.glass.classList.add("is-held");
});

els.glass.addEventListener("pointermove", (event) => {
  if (!drag || event.pointerId !== drag.pointer) return;
  const dx = event.clientX - drag.x;
  if (!drag.moved && Math.abs(dx) < DRAG_SLOP) return;
  drag.moved = true;
  const to = drag.from + (dx / els.pickerBox.clientWidth) * options.length;
  drag.to = Math.min(Math.max(to, 0), options.length - 1);
  moveGlass(drag.to);
});

// Lands on the section whose center is nearest. Every release also ends in lostpointercapture,
// so the first event to arrive clears drag and the rest do nothing.
function drop(event) {
  if (!drag || event.pointerId !== drag.pointer) return;
  const index = Math.min(Math.max(Math.round(drag.to), 0), options.length - 1);
  drag = null;
  els.glass.classList.remove("is-held");
  select(index);
  options[index].input.focus({ preventScroll: true }); // so the arrow keys carry on from here
}
for (const name of ["pointerup", "pointercancel", "lostpointercapture"]) {
  els.glass.addEventListener(name, drop);
}

// Colors for the terminal itself. ttyd reads them from its address ("theme"). The games set
// few colors of their own, so this covers everything except Directed's split screen, which
// gets the theme's name through the launcher instead (server/launch.py).
const TERMINAL_THEMES = {
  dark: { background: "#090b0f", foreground: "#e1e6ec", cursor: "#8cc0ee" },
  light: {
    background: "#f6f0e4", // must equal PAPER in collab-version/*/ui/term.py, or a seam shows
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

// Directed's versions (Original and Extended) paint their own split screen.
const DIRECTED_IDS = new Set(["collab", "collab-extended"]);

function terminalUrl(id, theme) {
  const colors = { ...TERMINAL_THEMES[theme] };
  // Directed paints its own pure black, so match it or its edges show.
  if (DIRECTED_IDS.has(id) && theme === "dark") colors.background = "#000000";
  const query = new URLSearchParams([["arg", id], ["arg", theme], ["theme", JSON.stringify(colors)]]);
  return `${window.TERMINAL_URL}/?${query}`;
}

// A brand-new iframe each time means a brand-new connection, so the server
// starts a fresh game process and every version opens on the same scene.
function loadTerminal(id) {
  const frame = document.createElement("iframe");
  frame.title = "Game terminal";
  terminalTheme = currentTheme();
  frame.src = terminalUrl(id, terminalTheme);
  els.slot.replaceChildren(frame);
  updateThemeNote();
}

function renderAbout(v) {
  const parts = [el("h3", "About this version")];
  parts.push(el("p", v.summary || "Notes for this version haven't been written yet."));

  if (v.prompt) {
    parts.push(el("h4", "The exact prompt"), el("pre", v.prompt));
  }

  parts.push(el("h4", "Work behind it"));
  parts.push(factList(v, Object.keys(v.labor || {})) || el("p", "Not recorded yet.", "muted"));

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
  els.nowPlaying.textContent = v.fullLabel || v.label; // e.g. "Directed (Extended)", not a bare "Extended"
  renderAbout(v);
  loadTerminal(id);
  els.chooser.hidden = true;
  els.player.hidden = false;
  document.body.classList.add("playing");
}

function backToChooser() {
  exitFullscreen(); // don't leave a full-screen black box behind
  els.slot.replaceChildren(); // removing the iframe closes the connection and ends that game
  els.player.hidden = true;
  els.chooser.hidden = false;
  document.body.classList.remove("playing");
  currentId = null;
  terminalTheme = null;
  updateThemeNote();
}

// Full screen. The element that goes full screen is #terminal-wrap (the
// slot plus the button), so the button stays visible and Restart, which
// swaps the iframe inside the slot, keeps you in full screen. Where an
// element can't go full screen (iPhone Safari), the wrap fills the window.
// No keyboard shortcut: keys typed in the terminal belong to the game.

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
    if (exit) {
      // The standard version returns a promise that rejects if nothing is
      // full screen any more; swallow that so it never reaches the console.
      const result = exit.call(document);
      if (result && typeof result.catch === "function") result.catch(() => {});
    }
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

els.restart.addEventListener("click", () => currentId && loadTerminal(currentId));
els.back.addEventListener("click", backToChooser);

// The terminal server sleeps when idle. Wake it now, so the first Play doesn't wait for it.
// Nothing reads the answer; if it fails, Play still starts the server itself.
fetch(`${window.TERMINAL_URL}/`, { mode: "no-cors", cache: "no-store" }).catch(() => {});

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
  })
  .finally(startIntro);
