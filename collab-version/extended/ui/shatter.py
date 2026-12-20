"""The shatter step of day_reset (between the crack and the blotches).

  Shards(w, h, seed)                       the right half cut into shards
  SlipLayer(picture, rect, seed)           the shatter itself, drawn as ui._right_layer

Shards: the crack lines (ui.widgets.crack_cells, same seed as the crack on screen)
split the right half into regions, and each region is cut further by a Voronoi
pattern whose seeds crowd around the crack's starting point, so shards are small
near the impact and large far from it. Crack cells go with a neighboring shard, so
the white lines become the shards' edges.

SlipLayer: fine cracks run along the new shard edges, outward from the impact
(SPLINTER seconds), then every shard slips 1-3 cells away from the impact
(SLIP_MOVE seconds, slowing down) and stops; done SLIP_DONE seconds after the
splinter step. Its last frame is what the blotch phase then freezes and darkens.
Uses its own Random, never the game's.
"""

from __future__ import annotations

import math
import random

from ui.widgets import crack_cells

BLACK = (0, 0, 0)
SPLINTER_COLOR = (165, 170, 180)   # the fine cracks: dimmer than the main crack
SPLINTER = 0.45          # the fine cracks spread over this long
SLIP_MOVE = 0.3          # the shards slip apart over this long...
SLIP_DONE = 0.75         # ...and the layer is done this long after the splinter step
SHARD_SEEDS = 16         # Voronoi seeds (more shards near the impact)


def impact_point(w: int, h: int):
    """Where crack_cells starts (its default origin)."""
    return int(w * 0.42), int(h * 0.38)


def _ease_out(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


class Shards:
    """The w x h right half cut into shards.

    shard[i]   the shard of cell i (row by row)
    cells[s]   the cells of shard s
    dir[s]     unit vector from the impact to shard s's middle (columns count half)
    dist[s]    that distance
    edges      [(t 0..1, i, char)]: the new fine cracks, nearest the impact first
    """

    def __init__(self, w: int, h: int, seed: int) -> None:
        self.w, self.h = w, h
        rng = random.Random(seed * 7919 + 17)
        ox, oy = impact_point(w, h)
        self.origin = (ox, oy)
        crack = {(x, y) for x, y, _ch, _t in crack_cells(w, h, seed)}
        n = w * h
        # 1. regions between the crack lines (4-connected flood fill)
        region = [-1] * n
        rid = 0
        for start in range(n):
            if region[start] != -1 or (start % w, start // w) in crack:
                continue
            stack = [start]
            region[start] = rid
            while stack:
                i = stack.pop()
                y, x = divmod(i, w)
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h:
                        j = ny * w + nx
                        if region[j] == -1 and (nx, ny) not in crack:
                            region[j] = rid
                            stack.append(j)
            rid += 1
        # 2. Voronoi seeds, crowded around the impact point
        reach = math.hypot(w / 2, h)
        seeds = []
        for _ in range(SHARD_SEEDS):
            r = reach * rng.random() ** 1.7
            a = rng.uniform(0, 2 * math.pi)
            seeds.append((ox + 2 * r * math.cos(a), oy + r * math.sin(a)))
        # 3. shard = (region, nearest seed); crack cells join a neighbor's shard
        ids: dict = {}
        shard = [-1] * n
        for i in range(n):
            if region[i] == -1:
                continue
            y, x = divmod(i, w)
            near = min(range(len(seeds)),
                       key=lambda k: ((x - seeds[k][0]) / 2) ** 2 + (y - seeds[k][1]) ** 2)
            shard[i] = ids.setdefault((region[i], near), len(ids))
        for _ in range(3):
            for i in range(n):
                if shard[i] != -1:
                    continue
                y, x = divmod(i, w)
                for nx, ny in ((x, y + 1), (x + 1, y), (x - 1, y), (x, y - 1),
                               (x + 1, y + 1), (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and shard[ny * w + nx] != -1:
                        shard[i] = shard[ny * w + nx]
                        break
        for i in range(n):
            if shard[i] == -1:
                shard[i] = ids.setdefault(("lone", i), len(ids))
        self.shard = shard
        self.count = len(ids)
        self.cells = [[] for _ in range(self.count)]
        for i, s in enumerate(shard):
            self.cells[s].append(i)
        self.dir, self.dist = [], []
        for cs in self.cells:
            cx = sum(i % w for i in cs) / len(cs)
            cy = sum(i // w for i in cs) / len(cs)
            dx, dy = (cx - ox) / 2, cy - oy
            d = math.hypot(dx, dy)
            self.dist.append(d)
            self.dir.append((dx / d, dy / d) if d > 1e-6 else (0.0, -1.0))
        # 4. the new fine cracks: shard edges that are not already crack cells
        self.edges = []
        for i in range(n):
            y, x = divmod(i, w)
            if (x, y) in crack:
                continue
            s = shard[i]
            right = x + 1 < w and shard[i + 1] != s
            down = y + 1 < h and shard[i + w] != s
            if not (right or down):
                continue
            if right and down:
                ch = "/" if rng.random() < 0.5 else "\\"
            elif right:
                ch = "|"
            else:
                ch = "_" if rng.random() < 0.5 else "-"
            self.edges.append((math.hypot((x - ox) / 2, y - oy), i, ch))
        far = max((d for d, _i, _ch in self.edges), default=0.0) or 1.0
        self.edges = sorted((d / far, i, ch) for d, i, ch in self.edges)


class SlipLayer:
    """day_reset's shatter: drawn as ui._right_layer(term, rect, now); .done when
    finished. picture is the right half as captured (row by row, with the crack)."""

    def __init__(self, picture, rect, seed: int = 0) -> None:
        self.t0 = None
        self.done = False
        self.rect = rect
        self.picture = list(picture)
        self.shards = sh = Shards(rect.w, rect.h, seed)
        rng = random.Random(seed * 31 + 4)
        far = max(sh.dist) or 1.0
        # nearer the impact slips further
        self.mag = [0.5 + 0.9 * (1 - sh.dist[s] / far) + rng.uniform(0, 0.4) for s in range(sh.count)]
        self.order = sorted(range(sh.count), key=lambda s: sh.dist[s], reverse=True)
        self.edge = {i: ch for _t, i, ch in sh.edges}

    def offset(self, s: int, t: float):
        """(dx, dy) of shard s, t seconds after the splinter step."""
        dx, dy = self.shards.dir[s]
        m = self.mag[s] * _ease_out(t / SLIP_MOVE) if SLIP_MOVE > 0 else self.mag[s]
        return round(2 * dx * m), round(dy * m)

    def __call__(self, term, rect, now: float) -> None:
        if self.t0 is None:
            self.t0 = now
        if rect != self.rect:            # resized: skip to the blotches (over what's there)
            self.done = True
            return
        t = now - self.t0
        r, w, h = self.rect, self.rect.w, self.rect.h
        pic, sh = self.picture, self.shards
        if t < SPLINTER:
            for i, (ch, fg, bg, at) in enumerate(pic):
                y, x = divmod(i, w)
                term.put(r.x + x, r.y + y, ch, fg, bg, bold=bool(at & 1), italic=bool(at & 2))
            grown = t / SPLINTER
            for tt, i, ch in sh.edges:
                if tt > grown:
                    break
                y, x = divmod(i, w)
                term.put(r.x + x, r.y + y, ch, SPLINTER_COLOR, BLACK)
            return
        t -= SPLINTER
        for s in self.order:             # far shards first, near ones on top
            ox, oy = self.offset(s, t)
            for i in sh.cells[s]:
                y, x = divmod(i, w)
                X, Y = x + ox, y + oy
                if 0 <= X < w and 0 <= Y < h:
                    if i in self.edge:
                        term.put(r.x + X, r.y + Y, self.edge[i], SPLINTER_COLOR, BLACK)
                    else:
                        ch, fg, bg, at = pic[i]
                        term.put(r.x + X, r.y + Y, ch, fg, bg, bold=bool(at & 1), italic=bool(at & 2))
        if t >= SLIP_DONE:
            self.done = True
