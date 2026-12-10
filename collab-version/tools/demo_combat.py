#!/usr/bin/env python3
"""T7 combat view demo: python3.12 tools/demo_combat.py (from inside collab-version/).

Runs ui/combat_view.py against a minimal stand-in ui built from T2's engine
(story log on the left, forest art and a frozen status box on the right).
Uses its own scripted rules, not game.mechanics, so every event type shows up:

  1. wolf: a full fight (damage, heal, blocked, block on/off, focus on/off for
     both sides), ending in a win
  2. fox: the player runs away (end "fled")
  3. goblin: its attacks, heals and blocks build streaks (T12b), shown with a ▲
  4. Guardian Beast: a boss fight with Run disabled, ending in a loss
     (end "lose" returns at once; the demo then fades the right half like death())

While a fight runs, the status box shows the Combat stats panel (T10): the
player's gear and Attack / Block / Heal / Focus / Armor, the same numbers the
hover text shows; Attack includes the focus while focused. The hover text is
exactly "Attack - deal damage [8]", "Block - block damage [5]", "Heal -
recover health [5]", "Focus - increase damage for one turn [+5]" and "Run - try
to escape the battle" (T10b/T10c), with the number in red, blue, green and
orange; the panel uses the same colors.

Every attack (T10c): the attacker's symbol slides quickly toward the other side,
to where the opponent's HP bar starts; the hit (red flash, "-X" or "blocked")
lands when it gets there, then it slides back. Both the player and the enemy do it.

Step 5 (T12): the status box is split: the player's Combat stats on the left, the
enemy's name, temperament, HP, Attack, Armor, Heal, Focus (its stacked total) and
Block (only while up) on the right, updating live. Some attacks miss ("miss" event:
the attacker still slides over, a dim "miss" shows by the target, nothing else
changes). The enemy's focus stacks. In the boss fight its temperament changes once
("temperament" event), highlighted in the panel for a moment.

Streaks (T12b): in the goblin fight, each time the goblin repeats an attack, heal or
block, its next one of that kind gets stronger. The demo sends "streak" events with
the next action's value; the enemy panel shows it with a small ▲ in the value's color
while it is above the base, and the ▲ goes when the streak breaks.

By default the player's choices are scripted too: the demo moves the mouse
over the button (so its help text shows) and clicks it. Pass --play to choose
yourself (mouse, arrows, 1-5, Enter). Ctrl-C quits and leaves the terminal clean.
A summary of each fight is printed when it exits.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from art.scenes import SCENES  # noqa: E402
from game.state import GameState  # noqa: E402
from ui import combat_view  # noqa: E402
from ui.layout import Layout  # noqa: E402
from ui.loop import Mouse, View, fade, run_view, wait  # noqa: E402
from ui.scene_pane import draw_combat_panels  # noqa: E402
from ui.term import DIM, TEXT, Terminal  # noqa: E402
from ui.widgets import draw_box, draw_too_small, wrap_text  # noqa: E402

PLAYER_MAX = 20


class StandInUI:
    """The parts of TerminalUI (T4 requirement 6) that combat_view uses, plus a story log."""

    def __init__(self, term, scripted=True):
        self.term = term
        self.layout = Layout(term.cols, term.rows)
        self.lines = []
        self.frozen = False
        self.scripted = scripted
        self.choices = []          # scripted choices for the next combat_choose calls
        self.scene = SCENES["forest"]
        self.state = GameState()   # gear for the Combat stats panel and the hover text

    # ---- the ui object ----------------------------------------------------------------
    def relayout(self):
        t = self.term
        if (self.layout.cols, self.layout.rows) != (t.cols, t.rows):
            self.layout = Layout(t.cols, t.rows)

    def overlay(self):
        self.relayout()
        return None if self.layout.too_small else self.layout.overlay

    def run(self, view):
        if self.scripted and isinstance(view, combat_view.ChooseView) and self.choices:
            view = ScriptedClicks(view, self.choices)
        return run_view(self.term, view, self.overlay, [self.draw_left, self.draw_right])

    def wait(self, seconds):
        wait(self.term, seconds, [self.draw_left, self.draw_right])

    def log(self, text):
        self.lines.append(text)
        del self.lines[:-300]

    # ---- background layers ------------------------------------------------------------
    def draw_left(self, term, now):
        self.relayout()
        lay = self.layout
        if lay.too_small:
            draw_too_small(term, lay)
            return
        s = lay.story
        term.put(s.x, 0, "Combat demo: story pane stand-in", TEXT, bold=True)
        wrapped = []
        for line in self.lines:
            wrapped.extend(wrap_text(line, s.w) or [""])
        for i, line in enumerate(wrapped[-(s.h - 2):]):
            term.put(s.x, 2 + i, line, TEXT)
        for y in range(lay.rows):
            term.put(lay.divider.x, y, "│", DIM)

    def draw_right(self, term, now):
        lay = self.layout
        if lay.too_small:
            return
        a, sc = lay.art, self.scene
        h, w = len(sc.rows), max(len(r) for r in sc.rows)
        top, left = max(0, (h - a.h) // 2), max(0, (w - a.w) // 2)
        oy, ox = a.y + max(0, (a.h - h) // 2), a.x + max(0, (a.w - w) // 2)
        for j, (row, keys) in enumerate(zip(sc.rows[top:top + a.h], sc.colors[top:top + a.h])):
            for i, (ch, key) in enumerate(zip(row[left:left + a.w], keys[left:left + a.w])):
                if ch != " ":
                    term.put(ox + i, oy + j, ch, TEXT if key == " " else sc.palette[key])
        st = lay.status
        if self.frozen:
            draw_combat_panels(term, st, combat_view.panel_stats(self.state),
                               combat_view.enemy_panel(now=now), now)
        else:
            draw_box(term, st, "Status")
            term.put(st.x + 2, st.y + 2, "(stand-in status box: the Combat stats panel during a fight)", DIM)


class ScriptedClicks(View):
    """Wraps a ChooseView: hovers the next scripted button (its help text shows), then
    clicks it. If the click does nothing (a disabled button), the next choice is used."""

    def __init__(self, inner, choices):
        self.inner = inner
        self.choices = choices
        self.action = choices.pop(0)
        self.t0 = None
        self.step = 0

    @property
    def done(self):
        return self.inner.done

    @property
    def result(self):
        return self.inner.result

    def tick(self, now):
        if self.t0 is None:
            self.t0 = now
        self.inner.tick(now)
        if self.step == 2 and not self.inner.done and self.choices and now - self.t0 > 1.6:
            self.action = self.choices.pop(0)
            self.t0, self.step = now, 0
        group = combat_view._state.group
        if group is None:
            return
        b = group.buttons[combat_view.ACTIONS.index(self.action)]
        x, y = b.rect.x + b.rect.w // 2, b.rect.y + 1
        t = now - self.t0
        if self.step == 0 and t > 0.25:
            self.inner.on_event(Mouse("move", x, y))
            self.step = 1
        elif self.step == 1 and t > 1.1:
            self.inner.on_event(Mouse("down", x, y))
            self.inner.on_event(Mouse("up", x, y))
            self.step = 2
            if not self.inner.done:          # a disabled button: move away and stop clicking
                self.inner.on_event(Mouse("move", 0, 0))

    def draw(self, term, rect, now):
        self.inner.draw(term, rect, now)

    def on_event(self, ev):
        self.inner.on_event(ev)


# ---------------------------------------------------------------------------------------
#                                 Scripted fight rules
# ---------------------------------------------------------------------------------------
E_HEAL = 2          # the scripted enemies heal 2 and block 2 (their base values)
E_BLOCK = 2


def fight(ui, name, e_hp, e_atk, player_hp, enemy_script, can_run=True, p_atk=2,
          info=None, misses=(), enemy_misses=(), phase=None, streak=0):
    """A simplified fight that sends the same events as game.mechanics.fight.
    misses / enemy_misses: turn numbers on which that side's attack misses (T12).
    phase: (turn, temperament) for a temperament change (T12).
    streak: each repeat of an attack, heal or block makes the next one of that kind this
    much stronger; any other action ends the streak (T12b, "streak" events)."""
    base = {"attack": e_atk, "heal": E_HEAL, "block": E_BLOCK}
    nxt = dict(base)                    # what the enemy's next action of each kind does
    run_kind, run_len = None, 0

    def after_enemy_action(act):
        nonlocal run_kind, run_len
        if not streak:
            return
        if act == run_kind:
            run_len += 1
        else:
            run_kind, run_len = act, (1 if act in base else 0)
        for kind in base:
            value = base[kind] + (streak * run_len if kind == run_kind else 0)
            if value != nxt[kind]:
                nxt[kind] = value
                if value > base[kind]:
                    ui.log(f"The {name} is on a streak: its next {kind} is {fmt(value)}.")
                combat_view.event(ui, "enemy", "streak", value, info=kind)

    fmt = combat_view.fmt_num
    e_max = e_hp
    hp = player_hp
    block = focus = e_block = e_focus = 0
    turn = 0
    ui.frozen = True
    combat_view.begin(ui, name, e_hp, e_max, hp, PLAYER_MAX, info)
    ui.log(f"You encountered a(n) {name}!")
    try:
        while True:
            ui.log("It's your turn")
            if block:
                block = 0
                combat_view.event(ui, "player", "block_off")
            choice = combat_view.choose(ui, can_run)
            while choice == "run" and not can_run:     # can't happen: Run is disabled
                choice = combat_view.choose(ui, can_run)
            if choice == "attack" and turn in misses:
                ui.log("You...missed?")
                combat_view.event(ui, "enemy", "miss")
                if focus:
                    focus = 0
                    combat_view.event(ui, "player", "focus_off")
            elif choice == "attack":
                dmg = p_atk + focus
                if e_block >= dmg:
                    ui.log(f"The {name} blocked your attack")
                    combat_view.event(ui, "enemy", "blocked", 0, e_hp)
                else:
                    done = min(e_hp, dmg - e_block)
                    e_hp -= done
                    ui.log(f"You attacked the {name}. It has {fmt(e_hp)}/{fmt(e_max)} hp remaining.")
                    combat_view.event(ui, "enemy", "damage", done, e_hp)
                if focus:
                    focus = 0
                    combat_view.event(ui, "player", "focus_off")
                if e_hp <= 0:
                    combat_view.end(ui, "win", f"You defeated the {name}!")
                    return "win"
            elif choice == "block":
                block = 2
                ui.log("You prepare to defend.")
                combat_view.event(ui, "player", "block_on", block)
            elif choice == "heal":
                before = hp
                hp = min(PLAYER_MAX, hp + 2)
                ui.log(f"You catch your breath. You have {fmt(hp)}/{PLAYER_MAX} hp.")
                combat_view.event(ui, "player", "heal", hp - before, hp)
            elif choice == "focus":
                focus = 2
                ui.log("You focus on your breathing and gain +2 attack for one turn.")
                combat_view.event(ui, "player", "focus_on", focus)
            elif choice == "run":
                combat_view.end(ui, "fled", "You turn around and run until you can't hear anything "
                                            f"following you.\nYou look around and can no longer see the {name}. "
                                            "You got away safely.")
                return "fled"

            # enemy's turn
            ui.log(f"It's the {name}'s turn.")
            if e_block:
                e_block = 0
                combat_view.event(ui, "enemy", "block_off")
            act = enemy_script[turn % len(enemy_script)]
            if phase is not None and turn == phase[0]:
                ui.log(f"The {name} changes. It seems {phase[1].lower()} now.")
                combat_view.event(ui, "enemy", "temperament", info=phase[1])
            missed = turn in enemy_misses
            turn += 1
            if act == "attack" and missed:
                ui.log(f"The {name} attacked you, and missed.")
                combat_view.event(ui, "player", "miss")
                if e_focus:
                    e_focus = 0
                    combat_view.event(ui, "enemy", "focus_off")
            elif act == "attack":
                atk = nxt["attack"] + e_focus
                if block >= atk:
                    ui.log(f"You blocked the {name}'s attack.")
                    combat_view.event(ui, "player", "blocked", 0, hp)
                else:
                    done = min(hp, atk - block)
                    hp -= done
                    ui.log(f"The {name} attacked you. You have {fmt(hp)}/{PLAYER_MAX} hp remaining.")
                    combat_view.event(ui, "player", "damage", done, hp)
                if hp <= 0:
                    ui.log(f"You lost to the {name}.")
                    combat_view.end(ui, "lose")
                    return "lose"
                if e_focus:
                    e_focus = 0
                    combat_view.event(ui, "enemy", "focus_off")
            elif act == "heal":
                before = e_hp
                e_hp = min(e_max, e_hp + nxt["heal"])
                ui.log(f"The {name} recovered {fmt(e_hp - before)} hp.")
                combat_view.event(ui, "enemy", "heal", e_hp - before, e_hp)
            elif act == "block":
                e_block = nxt["block"]
                ui.log(f"The {name} prepared to defend.")
                combat_view.event(ui, "enemy", "block_on", e_block)
            elif act == "focus":
                e_focus += 1                    # it stacks; the event carries the total (T12)
                ui.log(f"The {name} focused its senses and gained +1 attack for one turn.")
                combat_view.event(ui, "enemy", "focus_on", e_focus)
            after_enemy_action(act)
    finally:
        ui.frozen = False


def death(ui):
    layers = [ui.draw_left, ui.draw_right]
    right = ui.layout.right
    fade(ui.term, right, 1.0, 0.0, layers, duration=0.8, steps=8)
    wait(ui.term, 0.6, layers)
    fade(ui.term, right, 0.0, 1.0, layers, duration=0.8, steps=8)
    ui.term.clear_dims()


def main():
    scripted = "--play" not in sys.argv[1:]
    results = []
    with Terminal() as term:
        ui = StandInUI(term, scripted)
        ui.state.weapon, ui.state.weapon_dmg = "Wooden Spear", 2
        ui.log("Fight 1: a wolf. Every event type shows up in this one.")
        ui.choices = ["focus", "attack", "block", "heal", "attack", "attack", "attack",
                      "attack", "attack", "attack", "attack", "attack"]
        results.append(("wolf", fight(ui, "wolf", 9, 2, 14,
                                      ["block", "attack", "attack", "focus", "focus", "attack", "heal",
                                       "attack"],
                                      info={"temperament": "Aggressive", "attack": 2, "armor": 0,
                                            "heal": 2},
                                      misses={4}, enemy_misses={2})))
        ui.wait(0.8)

        ui.log("")
        ui.log("Fight 2: a fox. You run away.")
        ui.choices = ["run"]
        results.append(("fox", fight(ui, "fox", 5, 1, 20, ["attack"],
                                     info={"temperament": "Erratic", "attack": 1, "armor": 0,
                                           "heal": 0})))
        ui.wait(0.8)

        ui.log("")
        ui.log("Fight 3: a goblin on streaks. Watch its Attack, Heal and Block in the panel.")
        ui.choices = ["attack"] * 20
        results.append(("goblin", fight(ui, "goblin", 10, 2, 20,
                                        ["attack", "attack", "attack", "heal", "heal", "block",
                                         "block", "attack"],
                                        info={"temperament": "Defensive", "attack": 2, "armor": 0,
                                              "heal": E_HEAL, "block": E_BLOCK},
                                        streak=1)))
        ui.wait(0.8)

        ui.log("")
        ui.state.weapon, ui.state.weapon_dmg = "Magic Spear", 6
        ui.state.armor_name, ui.state.armor = "Magic Tunic", 5
        ui.state.inventory = ui.state.inventory + ("Shield",)
        ui.log("Fight 4: the Guardian Beast. Run is disabled (hover it to see why).")
        ui.choices = ["run", "attack", "focus", "attack", "attack", "attack", "attack", "attack"]
        result = fight(ui, "Guardian Beast", 100, 8, 20, ["focus", "attack", "attack"], can_run=False,
                       p_atk=6, info={"temperament": "Strong Willed", "attack": 8, "armor": 1,
                                      "heal": 5}, phase=(1, "Defensive"))
        results.append(("Guardian Beast", result))
        if result == "lose":
            death(ui)
        ui.log("")
        ui.log("Demo over.")
        ui.wait(1.0)
    for name, result in results:
        print(f"{name}: {result}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
