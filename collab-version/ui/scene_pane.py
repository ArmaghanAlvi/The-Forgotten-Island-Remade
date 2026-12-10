"""Scene pane: the right half (UX overhaul, T4).

  - the scene art, centered and cropped in layout.art
  - the permanent status box in layout.status, with an [ Inventory ] button
  - the inventory panel, drawn over the art (layout.overlay) while open
  - green/red flashes when a stat changes (contract section 4)
  - freeze()/unfreeze() for combat: while frozen the status box shows the "Combat stats"
    panel (T10; an empty black box if freeze() got no stats source)

Every frame, draw() compares the game's snapshot with the last one it showed and
flashes the cells that changed. While frozen it stops comparing, so the first frame
after unfreeze() diffs against the snapshot from before the freeze.

The flash rules are plain functions (direction, diff_snapshots) so they can be
tested without a terminal. So is the Combat stats panel's text (combat_panel_lines).
"""

from __future__ import annotations

from collections import Counter

from game.mechanics import fmt
from ui.layout import Rect
from ui.loop import Key, Mouse
from ui.term import BAD, BLOCK, DIM, FOCUS, GOOD, TEXT
from ui.widgets import Button, draw_box, draw_tooltip

FLASH_SECONDS = 1.2
INVENTORY_LABEL = "Inventory"
INVENTORY_HINT = "Esc or Inventory to close"

# Numbers where going up is good, and where going up is bad. Contract section 4.
UP_IS_GOOD = ("hp", "attack", "armor")
UP_IS_BAD = ("hunger", "insanity")
MATERIAL_LABELS = {"sticks": "Sticks", "stone": "Stone", "vines": "Vines",
                   "turtle_shell": "Turtle shell"}
COMBAT_PANEL_TITLE = "Combat stats"
# Colors of the combat numbers (T10b), in this panel and in the combat hover text
VALUE_COLORS = {"attack": BAD, "block": BLOCK, "heal": GOOD, "focus": FOCUS}
COMBAT_STAT_LABELS = (("attack", "Attack", ""), ("block", "Block", ""), ("heal", "Heal", ""),
                      ("focus", "Focus", "+"), ("armor", "Armor", ""))


# --------------------------------------------------------------------------
# Flash rules (pure functions)
# --------------------------------------------------------------------------

def direction(key: str, old, new) -> str | None:
    """"good", "bad" or None for one numeric value. key is a snapshot key, or
    "material" for a material count. watch, day and anything unknown never flash."""
    if old == new or old is None or new is None:
        return None
    try:
        up = new > old
    except TypeError:
        return None
    if key in UP_IS_GOOD or key == "material":
        return "good" if up else "bad"
    if key in UP_IS_BAD:
        return "bad" if up else "good"
    return None


def _gear_direction(old_name, new_name, number_dir) -> str | None:
    """Weapon or armor changed: follow the attack/armor direction; if that number
    didn't move, getting something is good and losing it is bad."""
    if old_name == new_name:
        return None
    if number_dir:
        return number_dir
    if new_name is None:
        return "bad"
    return "good"


def diff_snapshots(old: dict | None, new: dict) -> dict[str, str]:
    """Which status cells change and how. Returns {cell: "good" | "bad"}.

    Cells: "hp", "hunger", "insanity", "attack", "armor" (each word cell follows its
    number), "weapon", "armor_name", "material:<name>", "item:<name>" (items gained)
    and "inventory" (the Inventory button).
    """
    if old is None:
        return {}
    out: dict[str, str] = {}
    for key in UP_IS_GOOD + UP_IS_BAD:
        d = direction(key, old.get(key), new.get(key))
        if d:
            out[key] = d

    gained = lost = False
    for key, number in (("weapon", "attack"), ("armor_name", "armor")):
        d = _gear_direction(old.get(key), new.get(key), out.get(number))
        if d:
            out[key] = d
            gained |= d == "good"
            lost |= d == "bad"

    old_m, new_m = old.get("materials") or {}, new.get("materials") or {}
    for name in set(old_m) | set(new_m):
        d = direction("material", old_m.get(name, 0), new_m.get(name, 0))
        if d:
            out["material:" + name] = d
            gained |= d == "good"
            lost |= d == "bad"

    old_i, new_i = Counter(old.get("items") or ()), Counter(new.get("items") or ())
    for name in new_i - old_i:
        out["item:" + name] = "good"
        gained = True
    if old_i - new_i:
        lost = True

    if gained:
        out["inventory"] = "good"
    elif lost:
        out["inventory"] = "bad"
    return out


def _num(n) -> str:
    try:
        return fmt(round(float(n), 2))
    except (TypeError, ValueError):
        return str(n)


def combat_panel_lines(stats: dict) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """The Combat stats panel's text (T10), from a combat_stats dict:
    gear rows [("Weapon:", "Magic Spear - 8 attack, +5 focus"), ...] and the stats row
    [("Attack", "8"), ("Block", "2"), ("Heal", "5"), ("Focus", "+5"), ("Armor", "5")]."""
    gear = []
    for g in stats.get("gear") or ():
        name, effect = str(g.get("name", "")), str(g.get("effect", ""))
        gear.append((f"{g.get('slot', '')}:", f"{name} - {effect}" if effect else name))
    row = [(label, prefix + _num(stats.get(key, 0))) for key, label, prefix in COMBAT_STAT_LABELS]
    return gear, row


def draw_combat_stats(term, rect, stats: dict) -> None:
    """The status box during a fight: one line per gear entry, then the stats row.
    Attack, Block, Heal and Focus are drawn in the hover text's colors
    (VALUE_COLORS, shared with ui.combat_view); Armor in TEXT."""
    draw_box(term, rect, COMBAT_PANEL_TITLE)
    if rect.w < 8 or rect.h < 3:
        return
    gear, row = combat_panel_lines(stats)
    x0, right = rect.x + 2, rect.right - 2
    y, last = rect.y + 1, rect.bottom - 2
    for label, value in gear:
        if y > last - 2:              # keep two rows for the gap and the stats row
            break
        term.put(x0, y, label[: max(0, right - x0)], DIM)
        vx = x0 + len(label) + 1
        term.put(vx, y, value[: max(0, right - vx)], TEXT)
        y += 1
    y = min(y + 1, last)
    x = x0
    for (key, _, _), (label, value) in zip(COMBAT_STAT_LABELS, row):
        if x + len(label) + 1 + len(value) > right:
            break
        term.put(x, y, label, DIM)
        x += len(label) + 1
        term.put(x, y, value, VALUE_COLORS.get(key, TEXT), bold=True)
        x += len(value) + 2


# --------------------------------------------------------------------------
# The pane
# --------------------------------------------------------------------------

class ScenePane:
    def __init__(self, snapshot=None, scenes=None) -> None:
        """snapshot: a zero-argument callable returning state.snapshot() (or None)."""
        self.snapshot = snapshot
        if scenes is None:
            from art.scenes import SCENES
            scenes = SCENES
        self.scenes = scenes
        self.scene: str | None = None
        self.art: Rect | None = None
        self.status: Rect | None = None
        self.panel: Rect | None = None
        self.last: dict | None = None             # the snapshot on screen
        self.flashes: dict[str, tuple[str, float]] = {}   # cell -> (kind, until)
        self.frozen = False
        self.combat_stats = None                  # () -> stats dict while frozen (T10)
        self.inventory_open = False
        self.inv_hover = False
        self.inv_pressed = False

    # ---- setup --------------------------------------------------------------

    def set_rects(self, art: Rect | None, status: Rect | None, panel: Rect | None = None) -> None:
        self.art, self.status, self.panel = art, status, panel or art

    def set_scene(self, key: str | None) -> None:
        if key is not None and key not in self.scenes:
            raise KeyError(f"unknown scene {key!r}")
        self.scene = key

    # ---- snapshot diffing -------------------------------------------------

    def update(self, now: float, snap: dict | None = None) -> dict[str, str]:
        """Compare a snapshot with the one on screen and start flashes. Returns the
        changes. Does nothing while frozen."""
        if self.frozen:
            return {}
        if snap is None:
            snap = self.snapshot() if self.snapshot else None
            if snap is None:
                return {}
        changes = diff_snapshots(self.last, snap)
        for cell, kind in changes.items():
            self.flashes[cell] = (kind, now + FLASH_SECONDS)
        self.last = snap
        return changes

    def flash(self, cell: str, now: float) -> str | None:
        got = self.flashes.get(cell)
        if got is None:
            return None
        kind, until = got
        if now >= until:
            del self.flashes[cell]
            return None
        return kind

    def flash_color(self, cell: str, now: float, normal=TEXT):
        kind = self.flash(cell, now)
        return GOOD if kind == "good" else BAD if kind == "bad" else normal

    def freeze(self, stats=None) -> None:
        """Combat: stop diffing; the status box shows the Combat stats panel, read
        from stats() on every frame (an empty box when stats is None)."""
        self.frozen = True
        self.combat_stats = stats
        self.flashes.clear()
        self.inventory_open = False
        self.inv_pressed = False

    def unfreeze(self) -> None:
        # self.last is still the snapshot from before the freeze, so the next
        # update() flashes everything the fight changed.
        self.frozen = False
        self.combat_stats = None

    # ---- inventory ----------------------------------------------------------

    def inventory_button(self) -> Button | None:
        st = self.status
        if st is None or st.h < 8 or st.w < 20:
            return None
        return Button(INVENTORY_LABEL, Rect(st.x + 2, st.y + 5, len(INVENTORY_LABEL) + 6, 3))

    def toggle_inventory(self) -> None:
        if self.frozen:
            self.inventory_open = False
            return
        self.inventory_open = not self.inventory_open

    def close_inventory(self) -> None:
        self.inventory_open = False

    def on_event(self, ev, allow_inventory: bool = True) -> bool:
        """Inventory button, "i" and Esc. Returns True if the event was used.
        While the panel is open it also swallows other keys and clicks, so they
        don't reach whatever is underneath."""
        btn = self.inventory_button()
        if self.frozen or not allow_inventory or btn is None:
            self.inv_hover = self.inv_pressed = False
            if self.frozen:
                self.inventory_open = False
            return False
        if isinstance(ev, Mouse):
            on_btn = btn.hit(ev.x, ev.y)
            if ev.kind == "move":
                self.inv_hover = on_btn
                return False
            if ev.kind == "down":
                self.inv_hover = on_btn
                if on_btn:
                    self.inv_pressed = True
                    return True
                return self.inventory_open
            if ev.kind == "up":
                was = self.inv_pressed
                self.inv_pressed = False
                if on_btn and was:
                    self.toggle_inventory()
                    return True
                return self.inventory_open or on_btn
            return False
        if isinstance(ev, Key):
            if ev.name == "i":
                self.toggle_inventory()
                return True
            if self.inventory_open:
                if ev.name == "esc":
                    self.inventory_open = False
                return True
        return False

    # ---- drawing ------------------------------------------------------------

    def draw(self, term, now: float, panel: bool = True) -> None:
        """Art and status box; also the inventory panel if open and panel is True.
        (TerminalUI draws the panel itself, last, so it covers any overlay box.)"""
        self.update(now)
        self.draw_art(term)
        self.draw_status(term, now)
        if panel:
            self.draw_panel(term, now)

    def draw_panel(self, term, now: float) -> None:
        if self.inventory_open and not self.frozen:
            self.draw_inventory(term, now)

    def draw_art(self, term) -> None:
        a = self.art
        if a is None or self.scene is None or a.w <= 0 or a.h <= 0:
            return
        sc = self.scenes[self.scene]
        sh = len(sc.rows)
        sw = max((len(r) for r in sc.rows), default=0)
        # center; crop evenly when the area is smaller than the scene
        x0, cx = (a.x + (a.w - sw) // 2, 0) if sw <= a.w else (a.x, (sw - a.w) // 2)
        y0, cy = (a.y + (a.h - sh) // 2, 0) if sh <= a.h else (a.y, (sh - a.h) // 2)
        vw, vh = min(sw, a.w), min(sh, a.h)
        pal = sc.palette
        for j in range(vh):
            row = sc.rows[cy + j][cx: cx + vw]
            keys = sc.colors[cy + j][cx: cx + vw] if cy + j < len(sc.colors) else ""
            keys = keys.ljust(len(row))
            # one put per run of the same color
            start = 0
            for i in range(1, len(row) + 1):
                if i == len(row) or keys[i] != keys[start]:
                    k = keys[start]
                    fg = TEXT if k == " " else pal.get(k, TEXT)
                    term.put(x0 + start, y0 + j, row[start:i], fg)
                    start = i

    def draw_status(self, term, now: float) -> None:
        st = self.status
        if st is None or st.w < 4 or st.h < 3:
            return
        if self.frozen:
            if self.combat_stats is not None:
                draw_combat_stats(term, st, self.combat_stats())
            else:
                draw_box(term, st)
            return
        draw_box(term, st, "Status")
        s = self.last
        if s is None:
            return
        left = st.x + 2
        right = st.x + max(36, st.w - 22)
        lw = right - left - 2           # room for a left-column label + value
        rw = st.right - 1 - right - 1
        lines_left = [
            ("Health", f"{s['health_word']} (HP {fmt(s['hp'])}/{fmt(s['max_hp'])})", "hp"),
            ("Hunger", f"{s['hunger_word']} ({fmt(s['hunger'])})", "hunger"),
            ("Insanity", f"{s['insanity_word']} ({fmt(s['insanity'])})", "insanity"),
        ]
        lines_right = [
            ("Attack", fmt(s["attack"]), "attack"),
            ("Armor", fmt(s["armor"]), "armor"),
            ("Watch", str(s["watch"]), None),
            ("Day", str(s["day"]), None),
        ]
        for i, (label, value, cell) in enumerate(lines_left):
            y = st.y + 1 + i
            if y >= st.bottom - 1:
                break
            term.put(left, y, label, DIM)
            fg = self.flash_color(cell, now)
            term.put(left + 10, y, value[: max(0, lw - 10)], fg, bold=fg is not TEXT)
        for i, (label, value, cell) in enumerate(lines_right):
            y = st.y + 1 + i
            if y >= st.bottom - 1:
                break
            term.put(right, y, label, DIM)
            fg = self.flash_color(cell, now) if cell else TEXT
            term.put(right + 8, y, value[: max(0, rw - 8)], fg, bold=fg is not TEXT)

        btn = self.inventory_button()
        if btn is not None:
            kind = self.flash("inventory", now)
            btn.draw(term, hovered=self.inv_hover or self.inventory_open,
                     pressed=self.inv_pressed and self.inv_hover)
            if kind:
                draw_box(term, btn.rect, border=GOOD if kind == "good" else BAD,
                         bg=term.get(btn.rect.x + 1, btn.rect.y + 1)[2])
                inner = btn.rect.inset(2, 1)
                term.put(inner.x + (inner.w - len(btn.label)) // 2, inner.y, btn.label,
                         GOOD if kind == "good" else BAD, bold=True)
            hint = "(or press i)"
            hx = btn.rect.right + 2
            if hx + len(hint) < st.right - 1:
                term.put(hx, btn.rect.y + 1, hint, DIM)

    def draw_inventory(self, term, now: float) -> None:
        r = self.panel
        if r is None or r.w < 20 or r.h < 8:
            return
        s = self.last or {}
        draw_box(term, r, "Inventory")
        inner = r.inset(3, 0)
        y = r.y + 2
        label_w = 11

        def row(label, value, fg=TEXT):
            nonlocal y
            if y >= r.bottom - 2:
                return
            term.put(inner.x, y, label, DIM)
            term.put(inner.x + label_w, y, value[: max(0, inner.w - label_w)], fg, bold=fg is not TEXT)
            y += 1

        weapon = s.get("weapon")
        armor_name = s.get("armor_name")
        row("Weapon", f"{weapon} (attack {fmt(s.get('attack', 0))})" if weapon
            else f"none (attack {fmt(s.get('attack', 0))})", self.flash_color("weapon", now))
        row("Armor", f"{armor_name} (armor {fmt(s.get('armor', 0))})" if armor_name
            else f"none (armor {fmt(s.get('armor', 0))})", self.flash_color("armor_name", now))
        y += 1

        counts = Counter(s.get("items") or ())
        names = list(dict.fromkeys(s.get("items") or ()))
        if y < r.bottom - 2:
            term.put(inner.x, y, "Items", DIM)
        if not names:
            row("", "none")
        else:
            # flow item names over as many lines as needed, each in its own color
            x = inner.x + label_w
            for k, name in enumerate(names):
                text = name + (f" ×{counts[name]}" if counts[name] > 1 else "")
                text += "," if k < len(names) - 1 else ""
                if x + len(text) > inner.right and x > inner.x + label_w:
                    y += 1
                    x = inner.x + label_w
                if y >= r.bottom - 2:
                    break
                fg = self.flash_color("item:" + name, now)
                term.put(x, y, text[: max(0, inner.right - x)], fg, bold=fg is not TEXT)
                x += len(text) + 1
            y += 1
        y += 1

        mats = s.get("materials") or {}
        if y < r.bottom - 2:
            term.put(inner.x, y, "Materials", DIM)
        col_w = max(1, (inner.w - label_w) // 2)
        for k, (name, label) in enumerate(MATERIAL_LABELS.items()):
            cy = y + k // 2
            if cy >= r.bottom - 2:
                break
            cx = inner.x + label_w + (k % 2) * col_w
            fg = self.flash_color("material:" + name, now)
            term.put(cx, cy, f"{label} {mats.get(name, 0)}"[:col_w], fg, bold=fg is not TEXT)

        draw_tooltip(term, r, INVENTORY_HINT, DIM)

