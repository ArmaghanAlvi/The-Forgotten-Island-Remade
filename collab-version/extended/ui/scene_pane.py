"""Scene pane: the right half (UX overhaul, T4).

  - the scene art, centered and cropped in layout.art
  - the permanent status box in layout.status, with an [ Inventory ] button
  - the inventory panel, drawn over the art (layout.overlay) while open
  - green/red flashes when a stat changes (contract section 4)
  - freeze()/unfreeze() for combat: while frozen the status box shows the "Combat stats"
    panel (T10; an empty black box if freeze() got no stats source). Since T12 the box
    is split in two when freeze() also gets an enemy source: the player on the left,
    the enemy (name, temperament, HP, Attack, Armor, Heal, Focus, Block) on the right.

Status box (T12, T12c): Health shows "HP 17/20 -3 [Hungry]": HP against the true max
(max_hp, 20), then how far hunger lowers the cap (max_hp - hp_cap) and cap_reason, both
red; with no cap just "HP 17/20". The player's half of the combat panel has the same
HP row. Sanity replaces Insanity (word and
number); Watch shows minutes and changes live with the game clock.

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
from ui.term import BAD, BLOCK, BOX_BORDER, DIM, FOCUS, GOOD, HOVER_BG, TEXT
from ui.widgets import Button, draw_box, draw_tooltip

FLASH_SECONDS = 1.2
LEFT_LABEL_W = 8          # "Health", "Hunger", "Sanity" + 2 (T12; was 10 for "Insanity")
RIGHT_LABEL_W = 7         # "Attack " ...
RIGHT_COL_W = 16          # label + the longest value ("11:59 PM") + the border
INVENTORY_LABEL = "Inventory"
INVENTORY_HINT = "Esc or Inventory to close"

# Numbers where going up is good, and where going up is bad. Contract section 4.
# T12: sanity replaces insanity (up is good); hp_cap up is good. cap_reason and
# minutes never flash.
UP_IS_GOOD = ("hp", "hp_cap", "attack", "armor", "sanity")
UP_IS_BAD = ("hunger",)
MATERIAL_LABELS = {"sticks": "Sticks", "stone": "Stone", "vines": "Vines",
                   "turtle_shell": "Turtle shell", "hide": "Hide", "bone": "Bone"}
COMBAT_PANEL_TITLE = "Combat stats"
# Colors of the combat numbers (T10b), in this panel and in the combat hover text
VALUE_COLORS = {"attack": BAD, "block": BLOCK, "heal": GOOD, "focus": FOCUS}
COMBAT_STAT_LABELS = (("attack", "Attack", ""), ("block", "Block", ""), ("heal", "Heal", ""),
                      ("focus", "Focus", "+"), ("armor", "Armor", ""))
SHORT_LABELS = {"Attack": "Atk", "Block": "Blk", "Heal": "Heal", "Focus": "Foc", "Armor": "Arm"}
ENEMY_STAT_LABELS = (("attack", "Attack", ""), ("armor", "Armor", ""), ("heal", "Heal", ""),
                     ("focus", "Focus", "+"), ("block", "Block", ""))
TAG_COLOR = BAD          # the [Hungry] / [Starving] tags and the "-3" (T12, T12c)
STREAK_MARK = "▲"        # after an enemy number that a streak has raised (T12b), in its color
# T12c: the boss (enemy_info["boss"]) shows its phase, a temperament, in these colors (its
# HP bar in ui.combat_view, and the temperament in the panel)
BOSS_PHASE_COLORS = {"Strong Willed": FOCUS, "Defensive": BLOCK, "Serene": GOOD,
                     "Aggressive": BAD}
MAX_SANITY = 20


def sanity_word(n) -> str:
    """The level word for a sanity number (T11's levels), used only when the
    snapshot has no sanity_word (before T11 is merged)."""
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "?"
    if n >= 16:
        return "Sane"
    if n >= 11:
        return "Fraying"
    if n >= 6:
        return "Unstable"
    if n >= 1:
        return "Fractured"
    return "Gone"


def sanity_of(s: dict) -> tuple[str, object]:
    """(word, number) for the Sanity row. Before T11 the snapshot only has insanity
    (0 and up, +4 a death); sanity is then MAX_SANITY - insanity."""
    if "sanity" in s:
        n = s["sanity"]
        return str(s.get("sanity_word") or sanity_word(n)), n
    n = max(0, MAX_SANITY - (s.get("insanity") or 0))
    return sanity_word(n), n


def perks_text(names, room: int) -> str:
    """The Perks row's value (Extended): the perk names if they fit in `room` columns,
    else their short names, else how many there are."""
    names = list(names or ())
    if not names:
        return ""
    from game.perks import SHORT_NAMES
    for text in (", ".join(names), ", ".join(SHORT_NAMES.get(n, n) for n in names)):
        if len(text) <= room:
            return text
    return f"{len(names)} (see Inventory)"


def hp_pieces(s: dict) -> list[tuple[str, str]]:
    """"HP 17/20 -3 [Hungry]" as (text, cell) pieces (T12c): HP against the true max
    (max_hp), then the cap's reduction (max_hp - hp_cap) and cap_reason. The reduction
    is cell "hp_cap": red, but it follows hp_cap's flash (green when the cap goes up);
    the reason is "tag" (always red: cap_reason never flashes). With no cap (hp_cap
    missing or not below max_hp) and no reason, just "HP 17/20". cell "hp" follows HP's
    flash; "hp_max" ("/20") too."""
    top = s.get("max_hp")
    cap = s.get("hp_cap")
    if top is None:
        top = cap if cap is not None else 0
    pieces = [("HP " + fmt(s.get("hp", 0)), "hp"), ("/" + fmt(top), "hp_max")]
    if cap is not None and cap < top:
        pieces.append((" -" + fmt(top - cap), "hp_cap"))
    reason = s.get("cap_reason")
    if reason:
        pieces.append((" [" + str(reason) + "]", "tag"))
    return pieces


def health_segments(s: dict, room: int) -> list[tuple[str, str]]:
    """The Health row's value as (text, cell) pieces that fit in `room` columns:
    "Healthy  HP 17/20 -3 [Hungry]" (hp_pieces after the health word). The double space,
    then the word are dropped when the row is too narrow."""
    word = str(s.get("health_word", ""))
    hp = hp_pieces(s)
    for sep in ("  ", " ", None):
        head = [(word + sep, "hp")] if sep is not None and word else []
        pieces = head + hp
        if sum(len(t) for t, _ in pieces) <= room:
            return pieces
    return hp


def draw_pieces(term, x: int, y: int, end: int, pieces, color_of=None) -> int:
    """Draws (text, cell) pieces from x, cut at `end`: "tag" in TAG_COLOR (bold),
    "hp_cap" in TAG_COLOR (bold) unless color_of gives it a flash color, the rest in
    color_of(cell) (default TEXT). Returns the x after the last piece."""
    for text, cell in pieces:
        text = text[: max(0, end - x)]
        if not text:
            break
        if cell == "tag":
            term.put(x, y, text, TAG_COLOR, bold=True)
        elif cell == "hp_cap":
            fg = color_of(cell) if color_of is not None else TEXT
            term.put(x, y, text, TAG_COLOR if fg is TEXT else fg, bold=True)
        else:
            fg = color_of(cell) if color_of is not None else TEXT
            term.put(x, y, text, fg, bold=fg is not TEXT)
        x += len(text)
    return x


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

    Cells: "hp", "hp_cap", "hunger", "sanity", "attack", "armor" (each word cell follows
    its number), "weapon", "armor_name", "material:<name>", "item:<name>" (items gained)
    and "inventory" (the Inventory button).
    """
    if old is None:
        return {}
    out: dict[str, str] = {}
    for key in UP_IS_GOOD + UP_IS_BAD:
        d = direction(key, old.get(key), new.get(key))
        if d:
            out[key] = d

    if set(new.get("perks") or ()) - set(old.get("perks") or ()):
        out["perks"] = "good"            # Extended: a new perk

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


class StatRow(list):
    """A row of flow_stats() items (key, label, value); .sep is the gap between them."""

    def __init__(self, items=(), sep: int = 2) -> None:
        super().__init__(items)
        self.sep = sep


def flow_stats(items, width: int, max_rows: int) -> list[StatRow]:
    """Lay (key, label, value) items out in rows `width` columns wide: full labels two
    spaces apart if that fits in max_rows rows, else the short labels (SHORT_LABELS),
    else short labels one space apart (which may still take more rows)."""
    rows: list[StatRow] = []
    for short, sep in ((False, 2), (True, 2), (True, 1)):
        rows, cur, used = [], StatRow(sep=sep), 0
        for key, label, value in items:
            if short:
                label = SHORT_LABELS.get(label, label)
            w = len(label) + 1 + len(value)
            if cur and used + sep + w > width:
                rows.append(cur)
                cur, used = StatRow(sep=sep), 0
            used += (sep if cur else 0) + w
            cur.append((key, label, value))
        if cur:
            rows.append(cur)
        if len(rows) <= max(1, max_rows):
            break
    return rows


def draw_flow_row(term, x: int, y: int, right: int, row, colors=None, dim_zero=()) -> None:
    """One flow_stats row: labels DIM, values bold in `colors` (default VALUE_COLORS)."""
    colors = VALUE_COLORS if colors is None else colors
    sep = getattr(row, "sep", 2)
    for key, label, value in row:
        if x + len(label) + 1 + len(value) > right:
            break
        term.put(x, y, label, DIM)
        x += len(label) + 1
        term.put(x, y, value, colors.get(key, TEXT), bold=True)
        x += len(value) + sep


def _box_title_tag(term, rect, title: str | None, tag: str | None) -> None:
    """A red tag ("[Starving]") right after a box's title in its top border."""
    if not tag or rect.w < 8:
        return
    x = rect.x + 2 + (len(" " + title[: rect.w - 6] + " ") if title else 0)
    room = rect.right - 2 - x
    if room >= len(tag):
        term.put(x, rect.y, tag, TAG_COLOR, bold=True)


def draw_combat_stats(term, rect, stats: dict, box: bool = True, player: dict | None = None) -> None:
    """The player's Combat stats panel (T10): one line per gear entry, then the stats
    row. Attack, Block, Heal and Focus are drawn in the hover text's colors
    (VALUE_COLORS, shared with ui.combat_view); Armor in TEXT. T12: in a narrow box
    (half the status box) a gear effect that doesn't fit goes on the next row when
    there is room (else only the name shows), and the stats wrap onto more rows with
    short labels if needed (flow_stats). stats["penalty"] ("Starving") adds a red tag
    after the title; the penalties are already in the numbers. T12c: with `player`
    ({"hp", "max_hp", "hp_cap", "cap_reason"}, ui.combat_view.player_panel()) the first
    row is the status box's HP format, "HP 17/20 -3 [Hungry]"."""
    if box:
        draw_box(term, rect, COMBAT_PANEL_TITLE)
    penalty = stats.get("penalty")
    tag = f"[{penalty}]" if penalty else None
    if box:
        _box_title_tag(term, rect, COMBAT_PANEL_TITLE, tag)
    if rect.w < 8 or rect.h < 3:
        return
    gear, row = combat_panel_lines(stats)
    x0, right = rect.x + 2, rect.right - 2
    width = right - x0
    y, last = rect.y + 1, rect.bottom - 2
    if player is not None:
        draw_pieces(term, x0, y, right, hp_pieces(player))
        y += 1
    inner_h = last - y + 1
    items = [(key, label, value) for (key, _, _), (label, value) in zip(COMBAT_STAT_LABELS, row)]
    flow = flow_stats(items, width, max(1, inner_h - len(gear) - 1))
    spare = inner_h - len(gear) - len(flow)    # for wrapped effects, then the gap (T12c)
    for label, value in gear:
        if y > last - len(flow):      # keep rows for the stats
            break
        term.put(x0, y, label[: max(0, width)], DIM)
        vx = x0 + len(label) + 1
        room = max(0, right - vx)
        if len(value) > room and " - " in value:
            name, effect = value.split(" - ", 1)
            if spare > 0 and y + 1 <= last - len(flow):
                term.put(vx, y, _cut(name, room), TEXT)
                y += 1
                spare -= 1
                term.put(vx, y, _cut(effect, room), TEXT)
            else:
                term.put(vx, y, _cut(name, room), TEXT)
        else:
            term.put(vx, y, _cut(value, room), TEXT)
        y += 1
    y = min(y + 1, last - len(flow) + 1)
    for r in flow:
        if y > last:
            break
        draw_flow_row(term, x0, y, right, r)
        y += 1


def _cut(text: str, room: int) -> str:
    if len(text) <= room:
        return text
    return text[: max(0, room - 1)] + "…" if room > 0 else ""


def enemy_panel_rows(info: dict) -> tuple[list[tuple[str, str]], list]:
    """The enemy half's text (T12), from ui.combat_view.enemy_panel():
    head rows [("Temperament", "Aggressive"), ("HP", "12/16")] (Temperament only when
    known) and the stats items [(key, label, value)]: Attack, Armor, Heal (those that
    are known), Focus (the stacked total, "+0" when none) and Block (only while it is
    up). T12b: a value a streak has raised above its base (info["<key>_up"]) ends in
    STREAK_MARK, drawn in the value's color."""
    head = []
    if info.get("temperament"):
        # T12c: the boss's temperament is its phase: "Temperament: Defensive"
        label = "Temperament:" if info.get("boss") else "Temperament"
        head.append((label, str(info["temperament"])))
    head.append(("HP", f"{_num(info.get('hp', 0))}/{_num(info.get('max_hp', 0))}"))
    items = []
    for key, label, prefix in ENEMY_STAT_LABELS:
        value = info.get(key)
        if key == "focus":
            value = value or 0
        if value is None:
            continue
        mark = STREAK_MARK if info.get(key + "_up") else ""
        items.append((key, label, prefix + _num(value) + mark))
    return head, items


def draw_enemy_stats(term, rect, info: dict, now: float = 0.0) -> None:
    """The enemy half of the combat panel (T12): the name in the border, then the
    temperament (highlighted for FLASH_SECONDS after it changes), HP (red at 20% or
    less) and the stats in the same colors as the player's. Updates every frame.
    T12c: for the boss (info["boss"]) the row reads "Temperament: Defensive", the
    temperament in its BOSS_PHASE_COLORS color, and HP has no 20% rule (its bar's color
    is the phase's)."""
    name = str(info.get("name") or "")
    draw_box(term, rect, name[:1].upper() + name[1:] if name else "Enemy")
    if rect.w < 8 or rect.h < 3:
        return
    head, items = enemy_panel_rows(info)
    x0, right = rect.x + 2, rect.right - 2
    width = right - x0
    y, last = rect.y + 1, rect.bottom - 2
    inner_h = last - y + 1
    flow = flow_stats(items, width, max(1, inner_h - len(head) - 1))
    changed_at = info.get("temperament_at")
    for label, value in head:
        if y > last:
            break
        is_temp = label.startswith("Temperament")
        hot = is_temp and changed_at is not None and 0 <= now - changed_at < FLASH_SECONDS
        bg = HOVER_BG if hot else None
        fg = TEXT
        if is_temp and info.get("boss"):
            fg = BOSS_PHASE_COLORS.get(value, TEXT)
        elif label == "HP" and not info.get("boss"):
            low = float(info.get("hp", 0) or 0) <= 0.2 * float(info.get("max_hp", 0) or 0)
            fg = BAD if low else TEXT
        if len(label) + 1 + len(value) <= width:
            term.put(x0, y, label, DIM)
            term.put(x0 + len(label) + 1, y, value, fg, bg, bold=True)
        else:
            term.put(x0, y, _cut(value, width), fg, bg, bold=True)
        y += 1
    if inner_h - len(head) - len(flow) >= 1:
        y += 1
    for r in flow:
        if y > last:
            break
        draw_flow_row(term, x0, y, right, r)
        y += 1


def split_rects(rect) -> tuple:
    """The status box split in two boxes that share their middle border column."""
    lw = (rect.w + 1) // 2
    left = Rect(rect.x, rect.y, lw, rect.h)
    right = Rect(rect.x + lw - 1, rect.y, rect.w - lw + 1, rect.h)
    return left, right


def draw_combat_panels(term, rect, stats: dict, enemy: dict | None, now: float = 0.0,
                       player: dict | None = None) -> None:
    """The status box during a fight (T12): the player's Combat stats on the left half,
    the enemy's on the right. Without enemy info, the player's panel takes the whole box.
    player: the player's HP row (T12c, see draw_combat_stats), or None for none."""
    if not enemy:
        draw_combat_stats(term, rect, stats, player=player)
        return
    left, right = split_rects(rect)
    draw_combat_stats(term, left, stats, player=player)
    draw_enemy_stats(term, right, enemy, now)
    term.put(right.x, right.y, "┬", BOX_BORDER)
    term.put(right.x, right.bottom - 1, "┴", BOX_BORDER)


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
        self.enemy_stats = None                   # (now) -> enemy dict or None while frozen (T12)
        self.player_stats = None                  # (now) -> the player's HP row or None (T12c)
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

    def freeze(self, stats=None, enemy=None, player=None) -> None:
        """Combat: stop diffing; the status box shows the Combat stats panel, read
        from stats() on every frame (an empty box when stats is None). T12: enemy()
        (read every frame too) gives the enemy's half of the panel; while it returns
        None the player's panel takes the whole box. Called as enemy(now). T12c:
        player(now) gives the player's HP row ({"hp", "max_hp", "hp_cap",
        "cap_reason"}, or None for no row)."""
        self.frozen = True
        self.combat_stats = stats
        self.enemy_stats = enemy
        self.player_stats = player
        self.flashes.clear()
        self.inventory_open = False
        self.inv_pressed = False

    def unfreeze(self) -> None:
        # self.last is still the snapshot from before the freeze, so the next
        # update() flashes everything the fight changed.
        self.frozen = False
        self.combat_stats = None
        self.enemy_stats = None
        self.player_stats = None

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
                enemy = self.enemy_stats(now) if self.enemy_stats is not None else None
                player = self.player_stats(now) if self.player_stats is not None else None
                draw_combat_panels(term, st, self.combat_stats(), enemy, now, player)
            else:
                draw_box(term, st)
            return
        draw_box(term, st, "Status")
        s = self.last
        if s is None:
            return
        # T12: the right column holds short values ("11:59 PM"), so it sits near the
        # right edge and the left column gets the room for "Moderate  HP 12.5/14 [Starving]"
        left = st.x + 2
        right = st.x + max(36, st.w - RIGHT_COL_W - 1)
        value_x = left + LEFT_LABEL_W
        room = max(0, right - 2 - value_x)     # two spaces before the right column
        rw = st.right - 1 - right - 1
        sanity_w, sanity_n = sanity_of(s)
        rows_left = [
            ("Health", health_segments(s, room)),
            ("Hunger", [(f"{s.get('hunger_word', '')} ({fmt(s.get('hunger', 0))})", "hunger")]),
            ("Sanity", [(f"{sanity_w} ({fmt(sanity_n)})", "sanity")]),
        ]
        if s.get("perks"):        # Extended: no Perks row until the first perk
            rows_left.append(("Perks", [(perks_text(s["perks"], room), "perks")]))
        lines_right = [
            ("Attack", fmt(s["attack"]), "attack"),
            ("Armor", fmt(s["armor"]), "armor"),
            ("Watch", str(s["watch"]), None),
            ("Day", str(s["day"]), None),
        ]
        for i, (label, pieces) in enumerate(rows_left):
            y = st.y + 1 + i
            if y >= st.bottom - 1:
                break
            term.put(left, y, label, DIM)

            def color_of(cell):
                fg = self.flash_color(cell, now)
                if cell == "hp_max" and fg is TEXT:
                    fg = self.flash_color("hp", now)    # "/20" moves with HP's flash
                return fg
            draw_pieces(term, value_x, y, value_x + room, pieces, color_of)
        for i, (label, value, cell) in enumerate(lines_right):
            y = st.y + 1 + i
            if y >= st.bottom - 1:
                break
            term.put(right, y, label, DIM)
            fg = self.flash_color(cell, now) if cell else TEXT
            term.put(right + RIGHT_LABEL_W, y, value[: max(0, rw - RIGHT_LABEL_W)], fg, bold=fg is not TEXT)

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
        y += (len(MATERIAL_LABELS) + 1) // 2

        # Extended: the perks and what they do (no section until the first perk)
        perk_names = list(s.get("perks") or ())
        if perk_names:
            from game.perks import SHORT_EFFECTS
            if y < r.bottom - 2:
                term.put(inner.x, y, "Perks", DIM)
            fg = self.flash_color("perks", now)
            for name in perk_names:
                if y >= r.bottom - 2:
                    break
                room = max(0, inner.w - label_w)
                text = f"{name}: {SHORT_EFFECTS.get(name, '')}"
                if len(text) > room:
                    text = name
                term.put(inner.x + label_w, y, text[: max(0, inner.w - label_w)], fg,
                         bold=fg is not TEXT)
                y += 1

        draw_tooltip(term, r, INVENTORY_HINT, DIM)

