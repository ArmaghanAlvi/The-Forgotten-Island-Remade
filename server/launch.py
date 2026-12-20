#!/usr/bin/env python3
"""Web adapter: starts one version of the game inside the browser terminal.

ttyd runs:  python3 server/launch.py <version-id> [theme]
Both come from the page URL (?arg=<id>&arg=<theme>), so they are untrusted.
Only ids listed in site/versions.json with "status": "ready" are accepted, and
only the exact themes in THEMES; any other theme is ignored.

This file never edits game files. Every runtime setting it applies is
listed here so docs/RUNTIME_CONSTRAINTS.md can cite it:
  - TERM=xterm-256color      so the game's os.system("clear") works
  - -W ignore::SyntaxWarning hides two compile-time warnings that Python
                             3.12+ prints for backslashes in the ASCII art
  - working directory        the version's own folder
  - FI_THEME=light|dark      the page's theme, from the second ?arg=; read only
                             by Directed (collab-version/*/ui/term.py)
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

THEMES = ("light", "dark")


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
    if len(sys.argv) > 2 and sys.argv[2] in THEMES:
        os.environ["FI_THEME"] = sys.argv[2]
    signal.alarm(SESSION_LIMIT)  # the pending alarm carries over into the game
    os.execv(sys.executable,
             [sys.executable, "-W", "ignore::SyntaxWarning", str(entry)])


if __name__ == "__main__":
    main()
