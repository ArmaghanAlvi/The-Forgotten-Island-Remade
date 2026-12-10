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
  wrap: document.getElementById("terminal-wrap"),
  slot: document.getElementById("terminal-slot"),
  about: document.getElementById("about"),
  restart: document.getElementById("restart"),
  back: document.getElementById("back"),
  fullscreen: document.getElementById("fullscreen"),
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
  exitFullscreen(); // don't leave a full-screen black box behind
  els.slot.replaceChildren(); // removing the iframe closes the connection and ends that game
  els.player.hidden = true;
  els.chooser.hidden = false;
  currentId = null;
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
