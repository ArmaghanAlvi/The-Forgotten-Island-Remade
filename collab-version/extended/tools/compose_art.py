"""Composer for the scene art in art/scenes.py (T3; hospital scene added in T9).

How to use (from inside collab-version/extended/, with python3.12):
    python3.12 tools/compose_art.py            # same as --check
    python3.12 tools/compose_art.py --check    # compose every scene and compare it with art/scenes.py
    python3.12 tools/compose_art.py --write    # rewrite the scene data in art/scenes.py

Each scene is drawn on a 72x22 canvas from hand-drawn sprites plus seeded texture, then
written to art/scenes.py as plain literal data. --write replaces only the part it
generates (header, palette, scene blocks and the SCENES dict) and keeps everything after
the SCENES dict (the T8 ground-line section) as it is.

T9 check: re-running this reproduces the 9 original scenes exactly (same rows, colors
and palettes, and the same source text), so --write only adds the hospital scene.
A tool, never imported by the game.
"""
import math
import random
import sys
import textwrap
from pathlib import Path

W, H = 72, 22
GAME_DIR = Path(__file__).resolve().parent.parent      # collab-version/extended/
OUT = GAME_DIR / "art" / "scenes.py"

PALETTE = {
    "W": (235, 238, 242),  # white: foam, cloud, sail
    "w": (165, 170, 182),  # pale grey: cloud shade, gulls
    "y": (255, 222, 90),   # sun yellow, flame tips
    "Y": (255, 244, 175),  # pale light
    "o": (245, 150, 45),   # orange
    "f": (255, 190, 60),   # flame
    "r": (225, 65, 35),    # lava / fire red
    "R": (140, 32, 22),    # dark red
    "b": (28, 72, 150),    # deep sea
    "B": (58, 122, 200),   # sea
    "c": (135, 198, 232),  # light sea, foam
    "s": (226, 196, 128),  # sand
    "S": (168, 138, 86),   # dark sand, dirt
    "a": (205, 165, 85),   # thatch
    "g": (52, 142, 62),    # green
    "G": (112, 196, 82),   # light green
    "d": (28, 88, 42),     # dark green
    "t": (145, 94, 48),    # wood
    "T": (98, 62, 32),     # dark wood
    "k": (128, 128, 134),  # rock
    "K": (74, 74, 82),     # dark rock
    "m": (150, 160, 182),  # mist
    "n": (62, 76, 112),    # night blue
    "p": (100, 88, 140),   # cold purple
    "e": (176, 118, 66),   # ochre (cave markings)
    "h": (105, 105, 108),  # smoke
    "l": (196, 180, 108),  # light shaft
    "q": (225, 110, 150),  # pink flower
}

MIRROR = str.maketrans("/\\()[]{}<>`'", "\\/)(][}{><'`")


def S(block):
    lines = textwrap.dedent(block).split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def mirror(lines):
    w = max(len(l) for l in lines)
    return [l.ljust(w)[::-1].translate(MIRROR) for l in lines]


class Canvas:
    def __init__(self):
        self.ch = [[" "] * W for _ in range(H)]
        self.co = [[" "] * W for _ in range(H)]

    def set(self, x, y, ch, key):
        if 0 <= x < W and 0 <= y < H:
            if ch == " ":
                key = " "
            self.ch[y][x] = ch
            self.co[y][x] = key

    def get(self, x, y):
        if 0 <= x < W and 0 <= y < H:
            return self.ch[y][x]
        return None

    def sprite(self, x, y, lines, color, opaque=False):
        """Spaces are transparent ('¤' paints a blank). opaque: blank between a line's ends."""
        for r, line in enumerate(lines):
            if opaque and line.strip():
                a = len(line) - len(line.lstrip())
                b = len(line.rstrip())
                line = line[:a] + line[a:b].replace(" ", "¤") + line[b:]
            for c, ch in enumerate(line):
                if ch == " ":
                    continue
                k = color if isinstance(color, str) else color(r, c, ch)
                if ch == "¤":
                    ch = " "
                self.set(x + c, y + r, ch, k)

    def result(self):
        return ["".join(r) for r in self.ch], ["".join(r) for r in self.co]


def scatter(cv, rng, y0, y1, x0, x1, density, chars, keys):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if cv.get(x, y) == " " and rng.random() < density:
                cv.set(x, y, rng.choice(chars), rng.choice(keys))


def waves(cv, rng, y, density, chars="~", keys="b", minlen=2, maxlen=5, x0=0, x1=W - 1):
    """Short wave strokes with gaps, which read calmer than single random chars."""
    x = x0 + rng.randrange(0, 4)
    while x <= x1:
        if rng.random() < density:
            n = rng.randint(minlen, maxlen)
            k = rng.choice(keys)
            for i in range(n):
                if x + i <= x1 and cv.get(x + i, y) == " ":
                    cv.set(x + i, y, rng.choice(chars), k)
            x += n + rng.randint(2, 4)
        else:
            x += rng.randint(2, 5)


def dune(cv, y, x0, x1, key, phase=0.0):
    """A gentle contour line: _.-~-._ repeated."""
    pat = "_.-~-._  "
    for x in range(x0, x1 + 1):
        ch = pat[(x + int(phase)) % len(pat)]
        if ch != " " and cv.get(x, y) == " ":
            cv.set(x, y, ch, key)


def value_noise(rng, sx, sy):
    gw, gh = W // sx + 3, H // sy + 3
    g = [[rng.random() for _ in range(gw)] for _ in range(gh)]

    def n(x, y):
        fx, fy = x / sx, y / sy
        ix, iy = int(fx), int(fy)
        tx, ty = fx - ix, fy - iy
        a = g[iy][ix] * (1 - tx) + g[iy][ix + 1] * tx
        b = g[iy + 1][ix] * (1 - tx) + g[iy + 1][ix + 1] * tx
        return a * (1 - ty) + b * ty
    return n


def line(cv, x0, y0, x1, y1, key):
    """Draw a line choosing / \\ | _ by direction (cells are about twice as tall as wide)."""
    dx, dy = x1 - x0, y1 - y0
    if abs(dy) < 0.01 or abs(dx) / max(abs(dy), 0.01) > 3.0:
        ch = "_"
    elif abs(dx) / abs(dy) < 0.45:
        ch = "|"
    else:
        ch = "/" if dx * dy < 0 else "\\"
    steps = int(max(abs(dx), abs(dy))) + 1
    last = None
    for i in range(steps + 1):
        t = i / steps
        x, y = round(x0 + dx * t), round(y0 + dy * t)
        if (x, y) != last:
            cv.set(x, y, ch, key)
            last = (x, y)


def branch(cv, rng, x, y, ang, length, depth, key, spread=(25, 50)):
    """Crooked branch: two kinked segments, then children. ang 90 = up."""
    for _ in range(2):
        a = math.radians(ang + rng.uniform(-22, 22))
        x1 = x + math.cos(a) * length * 1.9
        y1 = y - math.sin(a) * length
        line(cv, x, y, x1, y1, key)
        x, y = x1, y1
    if depth > 0:
        for side in (-1, 1):
            if depth == 1 and rng.random() < 0.3:
                continue
            branch(cv, rng, x, y, ang + side * rng.uniform(*spread), length * 0.62,
                   depth - 1, key, spread)


def gnarled_trunk(cv, rng, base, top, phase, wide, edge_key, fill_key):
    prev = None
    for y in range(top, H):
        cx = base + 1.6 * math.sin(y * 0.55 + phase)
        hw = wide + (max(0, y - 16) ** 1.5) * 0.55
        lx, rx = round(cx - hw), round(cx + hw)
        for x in range(lx + 1, rx):
            cv.set(x, y, rng.choice("::. ;"), fill_key)
        if prev is None:
            lc, rc = "|", "|"
        else:
            plx, prx = prev
            lc = "/" if lx < plx else ("\\" if lx > plx else rng.choice("|("))
            rc = "\\" if rx > prx else ("/" if rx < prx else rng.choice("|)"))
        cv.set(lx, y, lc, edge_key)
        cv.set(rx, y, rc, edge_key)
        prev = (lx, rx)
    return prev


# ---------------------------------------------------------------- sprites

PALM = S(r"""
      _.--._    _.--._
    .'  _.-.`..'.-._  `.
   /  .'    `\||/'    `. \
  '  /    _.-'||'-._    \ '
    '   .'    ||    `.   '
       '      ||      '
              ||
              ))
             ((
              ))
             ((
              ))
             ((
             _))_
""")


def palm_color(r, c, ch):
    if r <= 5 and ch != "|":
        return "G" if (r + c) % 3 else "g"
    return "t" if r % 2 else "T"


HUT = S(r"""
          /\
         /,,\
        /,/\,\
       /,/,,\,\
      /,/,/\,\,\
     /,/,/,,\,\,\
    /____________\
     |  ______  |
     | |      | |
     | |      | |
     | |      | |
   __|_|______|_|__
""")


def hut_color(r, c, ch):
    if r <= 6:
        return "a" if (r + c) % 2 else "S"
    if ch in "_" and r == 11:
        return "S"
    return "t" if ch == "|" else "T"


SMALL_HUT = S(r"""
       /\
      /,,\
     /,/\,\
    /,/,,\,\
   /________\
    | .--. |
    | |  | |
  __|_|__|_|__
""")


def small_hut_color(r, c, ch):
    if r <= 4:
        return "a" if (r + c) % 2 else "S"
    if r == 7 and ch == "_":
        return "S"
    return "t" if ch == "|" else "T"


# ---------------------------------------------------------------- scenes

def beach():
    cv = Canvas()
    rng = random.Random(11)

    sun = S(r"""
        \   |   /
      '.  .---.  .'
     --  (     )  --
      .'  '---'  '.
        /   |   \
    """)
    cv.sprite(27, 0, sun, lambda r, c, ch: "y" if 1 <= r <= 3 and 6 <= c <= 12 else "o")
    cloud = S(r"""
         .--.
      .-(    )-.
     (___.__)___)
    """)
    cv.sprite(13, 0, cloud, lambda r, c, ch: "W" if r < 2 else "w")
    cloud2 = S(r"""
       .-.
    .-(   ).
   (__.__)__)
    """)
    cv.sprite(44, 1, cloud2, lambda r, c, ch: "W" if r < 2 else "w")
    for x, y in ((24, 4), (22, 5), (49, 5)):
        cv.set(x, y, "v", "w")

    # sea: horizon at row 7, foam line at 12
    for x in range(W):
        cv.set(x, 7, "~" if x % 4 else "-", "b")
    for i, y in enumerate(range(8, 12)):
        waves(cv, rng, y, 0.45 + 0.1 * i, "~", "b" if i < 1 else ("bB" if i < 3 else "B"),
              2, 3 + i)
    foam = ".-~-._.-~~-._"
    for x in range(W):
        cv.set(x, 12, foam[x % len(foam)], "W" if x % 3 == 0 else "c")
    # sand: dune contours and sparse grains
    dune(cv, 15, 0, W - 1, "S", 0)
    dune(cv, 18, 0, W - 1, "S", 4)
    dune(cv, 21, 0, W - 1, "S", 2)
    scatter(cv, rng, 13, 21, 0, W - 1, 0.13, ".,'`.", "ss")
    # palms on both edges
    cv.sprite(-2, 1, PALM, palm_color, opaque=True)
    cv.sprite(52, 1, mirror(PALM), palm_color, opaque=True)
    # shells, a starfish, pebbles near the edges
    for x, y, ch, k in ((17, 20, "*", "o"), (57, 19, "@", "W"), (3, 17, "o", "k"),
                        (66, 16, "*", "q"), (24, 14, "@", "W"), (48, 20, "o", "k")):
        cv.set(x, y, ch, k)
    return cv


def forest():
    cv = Canvas()
    rng = random.Random(22)
    gaps = (21, 36, 49)

    # light shafts falling through the gaps
    for gx in gaps:
        for y in range(3, 19):
            x = gx + (y - 3) // 2
            for dx in (0, 1, 2):
                if rng.random() < 0.38:
                    cv.set(x + dx, y, "\\" if rng.random() < 0.75 else ".", "l")
    trunks = ((2, 7, "t", True), (63, 7, "t", True), (15, 4, "t", True), (55, 4, "t", True),
              (28, 2, "T", False), (43, 2, "T", False), (33, 1, "T", False), (24, 1, "T", False))
    for tx, tw, key, root in trunks:
        for y in range(3, 20):
            if tw == 1:
                cv.set(tx, y, "|", key)
                continue
            cv.set(tx, y, "|", key)
            cv.set(tx + tw - 1, y, "|", key)
            for x in range(tx + 1, tx + tw - 1):
                cv.set(x, y, rng.choice("  :)(:  ") if tw > 2 else " ", "T")
        if root:
            cv.sprite(tx - 2, 19, ["_/" + " " * tw + "\\_"], key)
    cv.sprite(4, 9, ["(@)"], "T")
    cv.sprite(65, 13, ["(@)"], "T")
    cv.sprite(9, 6, ["\\__", "   `--"], "t")
    cv.sprite(57, 6, ["  __/", "--'"], "t")

    # canopy across the top
    for x in range(W):
        depth = 4 + int(1.6 * math.sin(x * 0.33) + rng.random() * 1.6)
        if any(abs(x - gx) <= 1 for gx in gaps):
            depth = 1
        elif any(abs(x - gx) <= 3 for gx in gaps):
            depth = max(2, depth - 2)
        for y in range(depth):
            k = rng.choice("GGgd") if y == 0 else rng.choice("Ggdd" if y < 3 else "gddd")
            cv.set(x, y, rng.choice("@@&&%8*"), k)
        if rng.random() < 0.4:
            cv.set(x, depth, rng.choice(",'`"), "g")

    # forest floor
    fern = S(r"""
     \ | /
    \\\|///
    """)
    for fx in (9, 19, 46, 57):
        cv.sprite(fx, 19, fern, lambda r, c, ch: "G" if r == 0 else "g")
    mush = S(r"""
     .-.
    (o.o)
      |
    """)

    def mush_color(r, c, ch):
        return "W" if ch == "o" else ("r" if r < 2 else "w")
    cv.sprite(12, 19, mush, mush_color)
    cv.sprite(66, 19, mush, mush_color)
    for x, y, k in ((26, 20, "y"), (40, 21, "q"), (52, 20, "y"), (7, 21, "q")):
        cv.set(x, y, "*", k)
    scatter(cv, rng, 20, 21, 0, W - 1, 0.45, ",.'`;", "gdG")
    return cv


def mysterious_forest():
    cv = Canvas()
    rng = random.Random(33)

    moon = S(r"""
       _.._
     .' .-'`
    /  /
    |  |
    \  \
     '._'-._
    """)
    cv.sprite(33, 0, moon, "Y", opaque=False)
    for x, y in ((25, 1), (44, 2), (29, 4), (47, 0), (20, 3), (51, 4)):
        cv.set(x, y, ".", "m")

    # thin dead trees far away
    for tx, top in ((24, 7), (31, 9), (41, 8), (48, 7)):
        for y in range(top, 19):
            cv.set(tx, y, "|", "n")
        branch(cv, rng, tx, top, 90, 1.6, 1, "n", (30, 45))

    # two gnarled trees, black with cold edges, branches reaching over the top
    for base, phase, wide, angs in ((7, 0.3, 2.2, (125, 70, 30)), (64, 2.1, 2.2, (55, 110, 150))):
        gnarled_trunk(cv, rng, base, 8, phase, wide, "p", "K")
        tx, ty = base + 1.6 * math.sin(8 * 0.55 + phase), 8
        for a in angs:
            branch(cv, rng, tx, ty, a, 2.4, 2, "p", (25, 45))
    cv.sprite(5, 12, ["(@)"], "n")
    cv.sprite(63, 14, ["(o)"], "n")
    # a smaller crooked tree between them on each side
    for base, phase, angs in ((17, 1.0, (120, 60)), (55, 2.6, (60, 115))):
        gnarled_trunk(cv, rng, base, 11, phase, 0.9, "n", "K")
        for a in angs:
            branch(cv, rng, base, 11, a, 1.8, 1, "n", (25, 40))

    # mist bands over the trunks
    for y, dens, keys in ((13, 0.25, "n"), (14, 0.4, "mn"), (15, 0.6, "m"), (16, 0.65, "mm"),
                          (17, 0.5, "mn"), (18, 0.3, "n")):
        waves(cv, rng, y, dens, "~-", keys, 3, 7)
    # cold ground and roots
    scatter(cv, rng, 20, 21, 0, W - 1, 0.35, ",.`'_", "pnK")
    return cv


def tribe_camp():
    cv = Canvas()
    rng = random.Random(44)

    # huts on both sides
    cv.sprite(46, 5, SMALL_HUT, small_hut_color, opaque=True)
    cv.sprite(0, 8, HUT, hut_color, opaque=True)
    cv.sprite(55, 9, HUT, hut_color, opaque=True)

    # the wooden pole, tall, left of centre
    px = 20
    for y in range(3, 21):
        band = (y - 3) % 4
        cv.set(px, y, "|", "t")
        cv.set(px + 2, y, "|", "t")
        cv.set(px + 1, y, ":=v:"[band], "o" if band == 2 else "T")
    cv.sprite(px - 1, 0, S(r"""
      /^\
     |o-o|
     |___|
    """), lambda r, c, ch: "o" if ch in "o^" else "t")
    cv.sprite(px + 3, 4, S(r"""
    |\
    | `'-._
    |  _.-'
    |-'
    """), lambda r, c, ch: "t" if c == 0 else "r")
    cv.sprite(px - 2, 20, ["_/   \\_"], "T")

    # smoke column and a few sparks above the fire
    smoke = S(r"""
         (   )
       (   )   (
         )   (
        (   )
          )
         (
    """)
    cv.sprite(32, 0, smoke, lambda r, c, ch: "w" if r < 2 else "h")
    for x, y in ((33, 7), (38, 6), (35, 9), (40, 8), (31, 5), (37, 3), (42, 4), (34, 10)):
        cv.set(x, y, rng.choice(".'*"), rng.choice("oyf"))

    fire = S(r"""
            .
        .   (    .
          (  )  (
         ) (  ) )
        ( ) )( ( )
       ( (  )( )  )
        \ \(  )/ /
      ___\_\/\/_/___
    (o)  \/\/\/\/  (o)
     (o)==XXXXXX==(o)
    """)

    def fire_color(r, c, ch):
        if r >= 7:
            if ch in "o()":
                return "k"
            if ch in "X=_":
                return "T" if (c % 2) else "t"
            return "r"
        if r <= 2:
            return "y"
        if r <= 4:
            return "f"
        return "o" if (r + c) % 2 else "r"
    cv.sprite(29, 11, fire, fire_color)
    # sitting logs on either side of the fire
    cv.sprite(23, 19, ["(@)===="], lambda r, c, ch: "e" if ch == "@" else "t")
    cv.sprite(44, 19, ["====(@)"], lambda r, c, ch: "e" if ch == "@" else "t")
    # dirt
    dune(cv, 21, 0, W - 1, "S", 3)
    scatter(cv, rng, 18, 21, 0, W - 1, 0.12, ".,'", "S")
    return cv


def village():
    cv = Canvas()
    rng = random.Random(55)

    sun = S(r"""
      \ | /
    -- (_) --
      / | \
    """)
    cv.sprite(31, 0, sun, lambda r, c, ch: "y" if ch in "()_" else "o")
    for x, y in ((23, 1), (26, 2), (44, 1)):
        cv.set(x, y, "v", "w")
    tree = S(r"""
      .@@@@.
     @@&@@&@@
    @&@@@@&@@@
     @@@&@@@@
       `||'
        ||
    """)

    def tree_color(r, c, ch):
        if r >= 4:
            return "t"
        return "G" if (r + c) % 3 == 0 else "g"
    cv.sprite(-1, 0, tree, tree_color, opaque=True)
    cv.sprite(63, 0, tree, tree_color, opaque=True)

    # huts: two big ones at the sides, two small ones behind
    cv.sprite(21, 7, SMALL_HUT, small_hut_color, opaque=True)
    cv.sprite(39, 7, SMALL_HUT, small_hut_color, opaque=True)
    cv.sprite(2, 6, HUT, hut_color, opaque=True)
    cv.sprite(52, 6, HUT, hut_color, opaque=True)
    # smoke from the roofs
    wisp = ["  )", " (", "  )", " ("]

    def wisp_color(r, c, ch):
        return "w" if r < 2 else "h"
    for wx, wy in ((11, 2), (59, 2), (26, 3), (44, 3)):
        cv.sprite(wx, wy, wisp, wisp_color)

    # paths from each door to the bottom middle
    def path(x0, y0, x1, y1):
        steps = 30
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * (t ** 0.6)
            for dx in (-1, 0, 1):
                if rng.random() < 0.8:
                    cv.set(round(x) + dx, round(y), rng.choice(".:"), "s")
    path(10, 18, 34, 21)
    path(62, 18, 38, 21)
    path(27, 15, 33, 21)
    path(45, 15, 39, 21)
    # fences, flowers, grass
    cv.sprite(13, 16, ["|-|-|-|"], "t")
    cv.sprite(52, 16, ["|-|-|-|"], "t")
    for x, y, k in ((17, 19, "q"), (22, 20, "y"), (50, 20, "y"), (55, 19, "q"),
                    (4, 19, "y"), (67, 20, "q"), (13, 21, "W"), (60, 21, "W")):
        cv.set(x, y, "*", k)
    scatter(cv, rng, 15, 21, 0, W - 1, 0.16, ",'`", "gGd")
    return cv


def cave():
    cv = Canvas()
    rng = random.Random(66)
    noise = value_noise(rng, 5, 2)
    cx = 35.5

    def half_width(y):
        if y < 4:
            return -1
        return min(22.0, 22.0 * math.sqrt(min(1.0, (y - 3) / 7.0)))

    for y in range(H):
        hw = half_width(y)
        for x in range(W):
            if hw >= 0 and abs(x + 0.5 - cx) <= hw:
                continue
            v = noise(x, y)
            ch = " .:;%#"[min(5, int(v * 6.5))]
            cv.set(x, y, ch, "k" if v > 0.62 else "K")
        if hw >= 0:
            lx, rx = int(cx - hw), int(cx + hw)
            prev = half_width(y - 1)
            steep = (hw - prev) > 1.5 if prev >= 0 else True
            cv.set(lx - 1, y, "/" if steep else "(", "k")
            cv.set(rx + 1, y, "\\" if steep else ")", "k")
    # moss along the top edge
    for x in range(W):
        if rng.random() < 0.55:
            cv.set(x, 0, rng.choice(",'`^"), rng.choice("gd"))
    # stalactites under the arch
    for x in range(15, 57):
        top = next((y for y in range(4, 12) if abs(x + 0.5 - cx) <= half_width(y)), None)
        if top is not None and rng.random() < 0.3:
            ln = rng.choice((1, 1, 2, 3))
            for i in range(ln - 1):
                cv.set(x, top + i, "|", "k")
            cv.set(x, top + ln - 1, "V" if ln > 1 else "v", "k")
    # faint markings on the walls, each on a cleared patch
    marks = ((3, 6, "@"), (6, 8, "/\\/\\"), (2, 11, "|||"), (7, 13, "o-o"), (3, 16, "\\o/"),
             (61, 7, "(@)"), (66, 9, "><"), (62, 12, "/\\/\\"), (67, 15, "|.|"), (62, 17, "@"))
    for mx, my, text in marks:
        for x in range(mx - 1, mx + len(text) + 1):
            cv.set(x, my, " ", " ")
        cv.sprite(mx, my, [text], "e")
    # rubble floor and a dark puddle
    scatter(cv, rng, 19, 21, 13, 58, 0.3, ".,o_.", "kKK")
    cv.sprite(43, 20, ["~~~~~"], "n")
    for x, y in ((30, 8), (41, 12), (25, 15)):
        cv.set(x, y, "'", "n")
    return cv


def volcano():
    cv = Canvas()
    rng = random.Random(77)
    top_l, top_r, top_y = 30, 41, 5  # crater rim

    scatter(cv, rng, 0, 10, 0, W - 1, 0.025, ".'`", "hK")
    # cone
    for y in range(top_y, H):
        lx = top_l - (y - top_y) * 2
        rx = top_r + (y - top_y) * 2
        mid = (lx + rx) // 2
        for x in range(max(0, lx + 1), min(W, rx)):
            cv.set(x, y, " ", " ")
            if rng.random() < 0.11:
                cv.set(x, y, rng.choice("/.:" if x < mid else "\\.:"), rng.choice("KKk"))
        cv.set(lx, y, "/", "k")
        cv.set(rx, y, "\\", "k")
    # crater rim glowing
    cv.sprite(top_l, top_y, ["/^~^~^~^~^~\\"],
              lambda r, c, ch: "k" if c in (0, 11) else ("y" if ch == "^" else "r"))
    cv.sprite(top_l - 1, top_y - 1, [". ` . ' ` . ` ."], "o")
    # smoke plume
    plume = S(r"""
           (   )   (    )
       (    (    )    (    )
     (   (    )    (    )    )
         (   (   )   (    )
    """)
    cv.sprite(21, 0, plume, lambda r, c, ch: "w" if r < 2 else "h")
    for x, y in ((34, 3), (38, 2), (31, 1), (42, 3), (36, 0)):
        cv.set(x, y, "*", rng.choice("oyr"))

    # lava running down both flanks
    def flow(x, drift, rng):
        fx = float(x)
        for y in range(top_y + 1, H):
            ix = round(fx)
            step = drift + rng.uniform(-0.5, 0.5)
            ch = "/" if step < -0.5 else ("\\" if step > 0.5 else rng.choice(")("))
            k = "y" if y < top_y + 3 else ("f" if y < top_y + 6 else ("o" if y < top_y + 11 else "r"))
            cv.set(ix, y, ch, k)
            side = 1 if drift < 0 else -1
            cv.set(ix + side, y, ".", "R" if y > top_y + 5 else "r")
            fx += step
    flow(32, -1.55, rng)
    flow(39, 1.55, rng)
    flow(36, 0.3, rng)
    # dark ground with lava pools at the edges
    scatter(cv, rng, 21, 21, 0, W - 1, 0.4, "_.,", "K")
    cv.sprite(0, 20, ["~~~~"], "r")
    cv.sprite(67, 20, ["~~~~"], "r")
    cv.sprite(0, 21, ["~~~~~~"], "o")
    cv.sprite(65, 21, ["~~~~~~~"], "o")
    return cv


def unknown_beach():
    cv = Canvas()
    rng = random.Random(88)

    # jungle overhang across the top with vines hanging down
    for x in range(W):
        depth = 2 + (1 if math.sin(x * 0.4) > 0.3 else 0)
        for y in range(depth):
            cv.set(x, y, rng.choice("@&%@"), rng.choice("dgdG"))
    vines = ((4, 14), (10, 9), (18, 5), (30, 3), (42, 4), (54, 6), (61, 12), (67, 15))
    for vx, ln in vines:
        for y in range(2, 2 + ln):
            cv.set(vx, y, ")" if (y + vx) % 2 else "(", "g")
            if (y + vx) % 4 == 0:
                cv.set(vx + (1 if y % 2 else -1), y, "&", "G")
        cv.set(vx, 2 + ln, "'", "G")
    for x, y in ((24, 4), (36, 3), (47, 5)):
        cv.set(x, y, ".", "m")

    # grey-green sea, rougher, with a broken foam line
    for x in range(W):
        if cv.get(x, 7) == " ":
            cv.set(x, 7, "^" if x % 4 == 0 else "-", "n")
    for i, y in enumerate(range(8, 12)):
        waves(cv, rng, y, 0.45 + 0.08 * i, "^~", "bBn" if i < 2 else "bB", 2, 4)
    for x in range(W):
        if cv.get(x, 12) == " ":
            cv.set(x, 12, rng.choice("~-.,"), "c" if rng.random() < 0.6 else "w")
    # rocks at the waterline
    rock = S(r"""
       ___
     _/   \_
    /  .    \__
    """)
    cv.sprite(15, 10, rock, "k", opaque=True)
    cv.sprite(46, 10, mirror(rock), "k", opaque=True)
    # dark sand
    dune(cv, 16, 0, W - 1, "S", 1)
    scatter(cv, rng, 13, 21, 0, W - 1, 0.1, ".,o.", "Sk")
    # drifted logs, low on both sides
    log1 = S(r"""
       .____________________.
      (@)___________________/@)
       \__)    \_/
    """)

    def log_color(r, c, ch):
        return "e" if ch == "@" else ("t" if r < 2 else "T")
    cv.sprite(0, 17, log1, log_color, opaque=True)
    log2 = S(r"""
        _______________
     .-(@)_____________)--.
            \_/       `'
    """)
    cv.sprite(47, 18, log2, log_color, opaque=True)
    cv.sprite(26, 20, ["(@)____)"], log_color)
    cv.sprite(6, 16, ["~&~"], "g")
    cv.sprite(56, 17, ["&~&"], "g")
    return cv


def ocean():
    cv = Canvas()
    rng = random.Random(99)

    # sunset: half a sun on the horizon at the right
    sun = S(r"""
       .-'''-.
     .'       '.
    /           \
    """)
    cv.sprite(52, 4, sun, lambda r, c, ch: "y" if r == 0 else ("f" if r == 1 else "o"))
    clouds = S(r"""
          ___.---.__              .--.
     .--''          ''--.      .-'    '-.__
    """)
    cv.sprite(4, 0, clouds, lambda r, c, ch: "p" if c < 25 else "q")
    for x, y in ((40, 3), (43, 2), (46, 3), (14, 4)):
        cv.set(x, y, "v", "w")
    for x in range(W):
        cv.set(x, 7, "_" if x % 5 else "~", "b")
    # sun reflection: centred strokes narrowing towards the viewer
    for i, y in enumerate(range(8, 15)):
        half = 6 - i * 0.7
        x = int(58 - half)
        while x <= int(58 + half):
            n = rng.randint(2, 4)
            for j in range(n):
                if x + j <= 58 + half:
                    cv.set(x + j, y, "=" if i % 2 == 0 else "-", "y" if i < 2 else ("f" if i < 4 else "o"))
            x += n + 1
    # the raft
    raft = S(r"""
             |\
             | \
             |  \
             |   \
             |    \
             |_____\
             |
      _______|_______
     |_|_|_|_|_|_|_|_|
      ~~ ~~~ ~~ ~~~ ~
    """)

    def raft_color(r, c, ch):
        if r <= 5 and c > 13:
            return "W" if r < 5 else "w"
        if ch == "|" and c == 13 and r <= 7:
            return "t"
        if r == 9:
            return "c"
        return "t" if (c % 2) else "T"
    cv.sprite(29, 9, raft, raft_color, opaque=True)
    # waves, bigger towards the bottom
    for i, y in enumerate(range(8, H)):
        if y > 16:
            chars, keys = "~^", "BBc"
        elif y > 12:
            chars, keys = "~", "bB"
        else:
            chars, keys = "~", "b"
        waves(cv, rng, y, 0.35 + 0.02 * i, chars, keys, 2, 3 + i // 4)
    return cv


def hospital():
    """T9: the hospital room at the end of the Escape ending. An empty bed (no people),
    blankets, a window onto the sea, an IV stand, a heart monitor and a door."""
    cv = Canvas()

    # ceiling strip and a wall rail
    for x in range(W):
        cv.set(x, 0, "_", "w")
    for x in range(14, W):
        if cv.get(x, 10) == " ":
            cv.set(x, 10, "-" if x % 6 else "+", "w")

    # the door on the left, with a small window and a handle
    door = S(r"""
     .----------.
     |  ______  |
     | |  ||  | |
     | |__||__| |
     | |  ||  | |
     | |__||__| |
     |          |
     |       o==|
     |          |
     |  ______  |
     | |      | |
     | |      | |
     | |______| |
     |          |
    _|__________|_
    """)

    def door_color(r, c, ch):
        if 2 <= r <= 5 and 3 <= c <= 8 and ch not in "|_":
            return "c"
        if ch in "o=":
            return "k"
        return "t" if ch in "|" and c in (1, 12) else "T"
    cv.sprite(0, 3, door, door_color, opaque=True)

    # the window: sky, a cloud and the sea outside
    window = S(r"""
    .----------------------.
    |    .--.    |         |
    |  .(    ).  |   \ | / |
    | (___.__)_) |  -- O --|
    |------------+---------|
    |  ~~   ~~~  |   ~~  ~ |
    | ~~~  ~~ ~~ |  ~ ~~~  |
    '----------------------'
     [____________________]
    """)

    def window_color(r, c, ch):
        if r == 8:
            return "k"                       # sill
        if r in (0, 4, 7) or c in (0, 13, 23):
            return "W"                       # frame and cross bars
        if r <= 3:
            if 13 <= c <= 22:
                return "y" if ch == "O" else "o"
            return "W" if r < 3 else "w"
        return "B" if (r + c) % 3 else "b"
    cv.sprite(18, 1, window, window_color, opaque=True)

    # the heart monitor on a wall mount, with a green trace
    monitor = S(r"""
    .--------------.
    | __/\_   __/\_|
    |/     \_/     |
    |  72     98%  |
    '--[o]----[o]--'
         \____/
    """)

    def monitor_color(r, c, ch):
        if r in (1, 2) and 0 < c < 15:
            return "G"
        if r == 3 and 0 < c < 15:
            return "y"
        if r == 4 and ch == "o":
            return "r"
        return "k"
    cv.sprite(46, 2, monitor, monitor_color, opaque=True)

    # the IV stand: crossbar, a bag on the left hook, drip line, pole and wheeled base
    iv = S(r"""
    \___+__/
    .-. |
    | | |
    |~| |
    '-' |
     :  |
     :  |
     )  |
        |
        |
        |
        |
        |
      _/|\_
     o     o
    """)

    def iv_color(r, c, ch):
        if 1 <= r <= 4 and c <= 2:
            return "c" if ch == "~" else "W"
        if 5 <= r <= 7 and c == 1:
            return "c"
        if ch == "o":
            return "K"
        return "k"
    cv.sprite(64, 4, iv, iv_color)

    # the bed: footboard on the left, headboard on the right, pillow and blankets
    bed = S(r"""
                                                  .----.
     __                                           |    |
    |  |   .-~~~~~~~~~~~~~~~~~~~~~~~~~~~~-.       |    |
    |  | .'  ~    ~    ~    ~    ~    ~   `.(``````)   |
    |  |(  ~    ~    ~    ~    ~    ~    ~  )(______)  |
    |  |==========================================|    |
    |  |__________________________________________|    |
    |__|  ||                                  ||  |____|
          ()                                  ()
    """)

    def bed_color(r, c, ch):
        if r == 8:
            return "K"
        if 3 <= r <= 4 and 40 <= c <= 47:
            return "W"
        if 2 <= r <= 4 and 4 <= c <= 39:
            return "c" if ch == "~" else "B"
        if ch == "=":
            return "w"
        return "k"
    cv.sprite(14, 10, bed, bed_color, opaque=True)

    # floor: a skirting line and staggered tile joints
    for x in range(W):
        cv.set(x, 19, "_", "K")
        for y in (20, 21):
            if (x + 4 * (y - 20)) % 8 == 0:
                cv.set(x, y, "|", "K")
    return cv


SCENE_FUNCS = [
    ("beach", beach), ("forest", forest), ("mysterious_forest", mysterious_forest),
    ("tribe_camp", tribe_camp), ("village", village), ("cave", cave),
    ("volcano", volcano), ("unknown_beach", unknown_beach), ("ocean", ocean),
    ("hospital", hospital),
]

# per-scene palette tweaks
OVERRIDES = {
    "unknown_beach": {"b": (44, 92, 98), "B": (78, 132, 128), "c": (150, 190, 180),
                      "S": (140, 118, 84), "k": (112, 116, 110)},
    "ocean": {"p": (150, 110, 160), "q": (230, 150, 120)},
    "mysterious_forest": {"K": (52, 54, 66), "Y": (205, 215, 230)},
}


def emit():
    """The generated part of art/scenes.py, as text."""
    out = [
        '"""Colored ASCII scene art for The Forgotten Island (UX overhaul, T3).',
        "",
        "Plain data: each scene is a block of characters and a block of color keys",
        "of the same shape. Each key is looked up in the scene's palette; a space",
        "means the default text color. Contract: docs/ux-overhaul/UI_CONTRACT.md section 8.",
        "Original art made for this project.",
        '"""',
        "from dataclasses import dataclass",
        "",
        "WIDTH = 72",
        "HEIGHT = 22",
        "",
        "",
        "@dataclass(frozen=True)",
        "class Scene:",
        "    rows: list[str]",
        "    colors: list[str]",
        "    palette: dict[str, tuple[int, int, int]]",
        "",
        "",
        "PALETTE = {",
    ]
    for k, v in PALETTE.items():
        out.append(f'    "{k}": {v},')
    out += [
        "}",
        "",
        "",
        "def _block(text):",
        '    """Split a drawn block into rows padded to WIDTH (trailing spaces are trimmed in the source)."""',
        '    lines = text.split("\\n")[1:-1]',
        "    return [line.ljust(WIDTH) for line in lines]",
        "",
        "",
        "def _scene(rows, colors, overrides=None):",
        "    rows, colors = _block(rows), _block(colors)",
        '    used = {k for line in colors for k in line if k != " "}',
        "    palette = {k: v for k, v in PALETTE.items() if k in used}",
        "    for k, v in (overrides or {}).items():",
        "        if k in used:",
        "            palette[k] = v",
        "    return Scene(rows=rows, colors=colors, palette=palette)",
        "",
    ]
    for name, fn in SCENE_FUNCS:
        rows, cols = fn().result()
        for r in rows:
            assert '"""' not in r
        up = name.upper()
        out.append("")
        out.append(f'{up}_ROWS = r"""')
        out += [r.rstrip() for r in rows]
        out.append('"""')
        out.append("")
        out.append(f'{up}_COLORS = """')
        out += [c.rstrip() for c in cols]
        out.append('"""')
        out.append("")
    out.append("")
    out.append("SCENES: dict[str, Scene] = {")
    for name, _ in SCENE_FUNCS:
        ov = OVERRIDES.get(name)
        extra = f", {ov!r}" if ov else ""
        out.append(f'    "{name}": _scene({name.upper()}_ROWS, {name.upper()}_COLORS{extra}),')
    out.append("}")
    return "\n".join(out) + "\n"


def _tail(text):
    """Everything after the SCENES dict in the current scenes.py (kept as it is)."""
    lines = text.split("\n")
    start = lines.index("SCENES: dict[str, Scene] = {")
    end = lines.index("}", start)
    return "\n".join(lines[end + 1:])


def write():
    current = OUT.read_text() if OUT.exists() else ""
    tail = _tail(current) if "SCENES: dict[str, Scene] = {" in current else ""
    OUT.write_text(emit() + tail)
    print("wrote", OUT)


def check():
    """Compare every composed scene with the one in art/scenes.py. Returns 0 if all match."""
    sys.path.insert(0, str(GAME_DIR))
    from art.scenes import SCENES, _scene
    bad = 0
    for name, fn in SCENE_FUNCS:
        rows, cols = fn().result()
        rows_src = "\n" + "\n".join(r.rstrip() for r in rows) + "\n"
        cols_src = "\n" + "\n".join(c.rstrip() for c in cols) + "\n"
        composed = _scene(rows_src, cols_src, OVERRIDES.get(name))
        have = SCENES.get(name)
        if have is None:
            print(f"{name}: not in art/scenes.py yet")
            bad += 1
        elif have != composed:
            print(f"{name}: DIFFERENT from art/scenes.py")
            bad += 1
        else:
            print(f"{name}: identical")
    return 1 if bad else 0


if __name__ == "__main__":
    if "--write" in sys.argv[1:]:
        write()
    else:
        sys.exit(check())
