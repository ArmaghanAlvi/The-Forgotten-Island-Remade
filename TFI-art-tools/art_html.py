"""Render collab-version/extended/art/scenes.py to scratch/art.html, with the menu overlay area marked."""
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "collab-version" / "extended"))
from art.scenes import SCENES  # noqa: E402

overlay = "--overlay" in sys.argv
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
(ROOT / "scratch" / "art.html").write_text("".join(parts))
print("ok")
