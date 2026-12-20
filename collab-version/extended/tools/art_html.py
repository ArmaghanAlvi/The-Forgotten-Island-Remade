"""Render art/scenes.py to an HTML page, to look at the scenes in a browser.

How to use (from inside collab-version/extended/, with python3.12):
    python3.12 tools/art_html.py                 # writes ../../scratch/art.html
    python3.12 tools/art_html.py --overlay       # also marks the minimum-size menu overlay area
    python3.12 tools/art_html.py out.html        # writes to the path given instead

The default output goes to the repo's scratch/ folder (gitignored), never into the game
folder. A tool, never imported by the game.
"""
import html
import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent       # collab-version/extended/
REPO = GAME_DIR.parent.parent                             # the repo root
sys.path.insert(0, str(GAME_DIR))
from art.scenes import SCENES  # noqa: E402


def render(overlay: bool) -> str:
    parts = ["<html><body style='background:#111;color:#ddd;font-family:monospace'>"]
    for name, sc in SCENES.items():
        parts.append(f"<h3>{name}</h3><pre style='background:#000;display:inline-block;padding:6px;"
                     "font-size:13px;line-height:1.15'>")
        for y, (row, cols) in enumerate(zip(sc.rows, sc.colors)):
            for x, (ch, k) in enumerate(zip(row, cols)):
                rgb = (220, 220, 220) if k == " " else sc.palette[k]
                # minimum-size overlay: 46x16 box covering art cols ~13-58, rows 3-19
                cover = overlay and 13 <= x <= 58 and 3 <= y <= 18
                bg = "background:#223;" if cover else ""
                parts.append(f"<span style='{bg}color:rgb{rgb}'>{html.escape(ch)}</span>")
            parts.append("\n")
        parts.append("</pre>")
    parts.append("</body></html>")
    return "".join(parts)


def main(argv):
    overlay = "--overlay" in argv
    paths = [a for a in argv if not a.startswith("--")]
    out = Path(paths[0]) if paths else REPO / "scratch" / "art.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(overlay))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
