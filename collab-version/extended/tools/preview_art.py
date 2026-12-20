"""Preview the scene art in a terminal with 24-bit color.

Usage (from inside collab-version/extended/):
    python3.12 tools/preview_art.py            # every scene, with its name
    python3.12 tools/preview_art.py beach      # one scene
    python3.12 tools/preview_art.py --crop beach   # cropped evenly to 60x18

Standalone: prints ANSI escapes directly and does not use ui/.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from art.scenes import SCENES  # noqa: E402

TEXT = (220, 220, 220)
RESET = "\x1b[0m"


def crop(rows, width, height):
    """Crop evenly from both sides to at most width x height."""
    h, w = len(rows), max((len(r) for r in rows), default=0)
    top = max(0, (h - height) // 2)
    left = max(0, (w - width) // 2)
    return [r[left:left + width] for r in rows[top:top + height]]


def render(scene, width=None, height=None):
    rows, colors = scene.rows, scene.colors
    if width and height:
        rows, colors = crop(rows, width, height), crop(colors, width, height)
    out = []
    for line, keys in zip(rows, colors):
        parts = ["\x1b[48;2;0;0;0m"]
        last = None
        for ch, key in zip(line, keys):
            rgb = TEXT if key == " " else scene.palette[key]
            if rgb != last:
                parts.append("\x1b[38;2;%d;%d;%dm" % rgb)
                last = rgb
            parts.append(ch)
        parts.append(RESET)
        out.append("".join(parts))
    return "\n".join(out)


def main(argv):
    cropped = "--crop" in argv
    names = [a for a in argv if not a.startswith("--")]
    for name in names:
        if name not in SCENES:
            print(f"unknown scene {name!r}; choose from: {', '.join(SCENES)}", file=sys.stderr)
            return 2
    size = (60, 18) if cropped else (None, None)
    for name in names or list(SCENES):
        if not names or len(names) > 1:
            print(f"\x1b[1m{name}\x1b[0m")
        print(render(SCENES[name], *size))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
