#!/usr/bin/env python3
"""T7 combat view demo: python3.12 tools/demo_combat.py (from inside collab-version/extended/).

Runs ui/combat_view.py against a minimal stand-in ui built from T2's engine
(story log on the left, forest art and a frozen status box on the right).

The fights follow the game's rules (T12c), so the demo doesn't show anything the game
can't do: enemy numbers from game.mechanics.ENEMIES, which enemies can't block, heal
or run (CANT_BLOCK, CANT_HEAL, CANT_RUN), the player's numbers from
game.mechanics.combat_stats() for the gear the demo gives, and the same damage, block,
heal and focus arithmetic as game.mechanics.fight. What T11 adds and this branch's
game.mechanics doesn't have yet is written out below from the T11 ticket: the HP cap
from hunger (the player is Hungry, 17 of 20), sanity misses (the player is Fraying),
enemy temperaments and the streak stand-in. The boss's phases and its +15 focus cap
come from T11's game.mechanics (BOSS_PHASES, BOSS_FOCUS_STACKS).
Each fight's actions are scripted, but every one of them is checked against those
rules (an enemy that can't heal never heals, nobody heals at full HP, and so on).

  1. zombie (Erratic): a full fight (damage, heal, block on/off, focus on/off for both
     sides, an attack you block completely, a sanity miss), ending in a win
  2. fox (Erratic): the player runs away (end "fled")
  3. goblin (Defensive): its repeated blocks build a block streak (T12b), shown with a
     ▲ in the enemy panel (one of them blocks your attack completely); an attack ends
     the streak and the ▲ goes
  4. Guardian Beast: Run is disabled. Its HP bar and "Temperament:" row take its phase's
     color (T12c): Strong Willed orange, Defensive blue, Serene green, Aggressive red,
     and a heal takes it back up from Aggressive (18/100) to Serene (23/100). The
     choices are clicked faster here: by the real numbers this fight takes 28 rounds.
     It ends in a loss (end "lose" returns at once; the demo then fades the right half
     like death()).

While a fight runs, the status box shows the Combat stats panel (T10): the
player's HP ("HP 17/20 -3 [Hungry]", T12c), gear and Attack / Block / Heal / Focus /
Armor, the same numbers the hover text shows; Attack includes the focus while
focused. The player's HP bar spans all 20 HP; the 3 HP hunger takes away are dark grey.

Every attack (T10c): the attacker's symbol slides quickly toward the other side,
to where the opponent's HP bar starts; the hit (red flash, "-X" or "blocked")
lands when it gets there, then it slides back. Both the player and the enemy do it.

Step 5 (T12): the status box is split: the player's Combat stats on the left, the
enemy's name, temperament, HP, Attack, Armor, Heal, Focus (its stacked total) and
Block (only while up) on the right, updating live.

By default the player's choices are scripted too: the demo moves the mouse
over the button (so its help text shows) and clicks it. Pass --play to choose
yourself (mouse, arrows, 1-5, Enter): the enemies then still follow their scripts.
Ctrl-C quits and leaves the terminal clean. A summary of each fight is printed when
it exits.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from art.scenes import SCENES  # noqa: E402
from game import mechanics  # noqa: E402
from game.mechanics import CANT_BLOCK, CANT_HEAL, CANT_RUN, ENEMIES, combat_stats  # noqa: E402
from game.state import MAX_HP, GameState  # noqa: E402
from ui import combat_view  # noqa: E402
from ui.layout import Layout  # noqa: E402
from ui.loop import Mouse, View, fade, run_view, wait  # noqa: E402
from ui.scene_pane import draw_combat_panels  # noqa: E402
from ui.term import DIM, TEXT, Terminal  # noqa: E402
from ui.widgets import draw_box, draw_too_small, wrap_text  # noqa: E402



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
        self.state = DemoState()   # gear for the Combat stats panel and the hover text
        self.click_at = 1.1        # seconds from hovering a button to clicking it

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
            view = ScriptedClicks(view, self.choices, self.click_at)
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
                               combat_view.enemy_panel(now=now), now,
                               combat_view.player_panel(now=now))
        else:
            draw_box(term, st, "Status")
            term.put(st.x + 2, st.y + 2, "(stand-in status box: the Combat stats panel during a fight)", DIM)


class ScriptedClicks(View):
    """Wraps a ChooseView: hovers the next scripted button (its help text shows), then
    clicks it. If the click does nothing (a disabled button), the next choice is used."""

    def __init__(self, inner, choices, click_at=1.1):
        self.inner = inner
        self.choices = choices
        self.click_at = click_at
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
        if self.step == 2 and not self.inner.done and self.choices and now - self.t0 > self.click_at + 0.5:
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
        elif self.step == 1 and t > self.click_at:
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
#                               The game's rules (T12c)
# ---------------------------------------------------------------------------------------
# From game.mechanics: ENEMIES, CANT_BLOCK, CANT_HEAL, CANT_RUN, combat_stats, and the
# arithmetic of game.mechanics.fight (copied below). From the T11 ticket, until T11's
# game.mechanics is merged:
ENEMY_BLOCK = 2             # an enemy's block action (fight(): e_block = 0; e_block += 2)
BOSS = mechanics.BOSS
BOSS_FOCUS_CAP = mechanics.BOSS_FOCUS_STACKS * ENEMIES[BOSS].focus   # T11: 3 stacks, +15
BOSS_PHASES = mechanics.BOSS_PHASES   # T11, by the boss's HP share: 70%+ Strong Willed,
                                      # 40-69% Defensive, 20-39% Serene, below 20% Aggressive
HUNGER_CAPS = ((15, 14, "Starving"), (10, 17, "Hungry"))   # T11: hunger -> (HP cap, reason)
DAY_START_HUNGER = 12       # T11: each day starts Hungry
MISS_ODDS = {"Fraying": "1 in 8", "Unstable": "1 in 4", "Fractured": "1 in 2"}   # T11
DEMO_SANITY = (14, "Fraying")   # the demo's player: some of their attacks may miss
STREAK_STEP = 1             # stand-in: each repeated block makes the next one 1 stronger


def boss_phase(hp, max_hp):
    share = hp / max_hp
    return next(name for low, name in BOSS_PHASES if share >= low)


class DemoState(GameState):
    """The game's state; until T11 is merged, its snapshot gets T11's hp_cap and
    cap_reason worked out from hunger here (after the merge, T11's own are used)."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.hunger = DAY_START_HUNGER
        self.hp = self.hp_cap()

    def snapshot(self):
        s = super().snapshot()
        if "hp_cap" not in s:
            cap, reason = MAX_HP, None
            for low, c, r in HUNGER_CAPS:
                if self.hunger >= low:
                    cap, reason = c, r
                    break
            s.update(hp_cap=cap, cap_reason=reason)
        return s

    def hp_cap(self):
        if hasattr(GameState, "hp_cap"):   # T11 merged: its snapshot calls this, so use its own
            return super().hp_cap()
        return self.snapshot()["hp_cap"]


class RuleBroken(Exception):
    """A scripted action the game's rules don't allow (a bug in this demo)."""


def check_enemy_action(name, act, e_hp, e_max):
    if act == "heal" and (name in CANT_HEAL or e_hp >= e_max):
        raise RuleBroken(f"the {name} can't heal now")
    if act == "block" and name in CANT_BLOCK:
        raise RuleBroken(f"the {name} can't block")
    if act == "focus" and name == "fox":
        raise RuleBroken("the fox can't focus")
    if act not in ("attack", "heal", "block", "focus"):
        raise RuleBroken(f"unknown action {act!r}")


def fight(ui, name, temperament, enemy_script, misses=(), streak=False):
    """One fight by game.mechanics.fight's rules, sending the same events. The player's
    choices come from ui.choices (or the keyboard with --play); the enemy's actions from
    enemy_script, in order (each checked against the rules). misses: the player's
    attack numbers (1 = their first attack) that a sanity miss turns into "miss".
    streak: the enemy's repeated blocks get stronger ("streak" events, T12b)."""
    fmt = mechanics.fmt
    enemy = ENEMIES[name]
    state = ui.state
    stats = combat_stats(state)          # the same numbers the panel and the hover text show
    boss = name == BOSS
    can_run = name not in CANT_RUN
    e_hp = e_max = enemy.hp
    e_block, e_focus = enemy.block, 0
    hp = state.hp = min(state.hp, state.hp_cap())
    block = focus = 0
    phase = boss_phase(e_hp, e_max) if boss else temperament
    info = {"temperament": phase, "attack": enemy.atk, "armor": enemy.armor, "heal": enemy.heal,
            "boss": boss}
    if name not in CANT_BLOCK:
        info["block"] = ENEMY_BLOCK          # the Block streak's base (T12b)
    script = list(enemy_script)
    attacks = 0
    run_len = 0                              # blocks in a row (streak)

    def next_block():
        return ENEMY_BLOCK + (STREAK_STEP * run_len if streak else 0)

    def enemy_hp_changed():
        nonlocal phase
        if boss and boss_phase(e_hp, e_max) != phase:
            phase = boss_phase(e_hp, e_max)
            ui.log(f"The {name} changes. It seems {phase.lower()} now.")
            combat_view.event(ui, "enemy", "temperament", info=phase)

    ui.frozen = True
    combat_view.begin(ui, name, e_hp, e_max, hp, MAX_HP, info)
    if e_block:
        combat_view.event(ui, "enemy", "block_on", e_block)
    ui.log(f"You encountered a(n) {name}!")
    try:
        while True:
            ui.log("It's your turn")
            if block:
                block = 0
                combat_view.event(ui, "player", "block_off")
            choice = combat_view.choose(ui, can_run)
            if choice == "run":
                ui.log("You turn around and run until you can't hear anything following you.")
                combat_view.end(ui, "fled", "You look around and can no longer see the "
                                            f"{name}. You got away safely.")
                return "fled"
            if choice == "attack":
                attacks += 1
                if attacks in misses:
                    if DEMO_SANITY[1] not in MISS_ODDS:
                        raise RuleBroken("a Sane player never misses")
                    ui.log("You...missed?")
                    combat_view.event(ui, "enemy", "miss")
                else:
                    dmg = stats["attack"] + focus
                    stopped = e_block + enemy.armor
                    if stopped >= dmg:
                        ui.log(f"The {name} blocked your attack")
                        combat_view.event(ui, "enemy", "blocked", 0, e_hp)
                    else:
                        before = e_hp
                        e_hp = max(0, e_hp - (dmg - stopped))
                        text = f"You attacked the {name}."
                        if stopped:
                            text += f" The {name} blocked {fmt(stopped)} damage, and"
                        else:
                            text += f" The {name}"
                        ui.log(f"{text} has {fmt(e_hp)}/{fmt(e_max)} hp remaining.")
                        combat_view.event(ui, "enemy", "damage", before - e_hp, e_hp)
                        if e_hp > 0:
                            enemy_hp_changed()
                if focus:
                    focus = 0
                    combat_view.event(ui, "player", "focus_off")
                if e_hp <= 0:
                    combat_view.end(ui, "win", f"You defeated the {name}!")
                    return "win"
            elif choice == "heal":
                before = hp
                hp = state.hp = min(state.hp_cap(), hp + stats["heal"])   # never above the cap
                ui.log(f"You take a moment to catch your breath. You recovered {fmt(hp - before)} "
                       f"hp and have {fmt(hp)}/{MAX_HP} hp.")
                combat_view.event(ui, "player", "heal", hp - before, hp)
            elif choice == "block":
                block = stats["block"]
                ui.log("You prepare to defend.")
                combat_view.event(ui, "player", "block_on", block)
            elif choice == "focus":
                focus = stats["focus"]
                ui.log(f"You focus on your breathing and gain +{fmt(focus)} attack for one turn.")
                combat_view.event(ui, "player", "focus_on", focus)

            # ---- the enemy's turn ----
            ui.log(f"It's the {name}'s turn.")
            if e_block:
                e_block = 0
                combat_view.event(ui, "enemy", "block_off")
            if not script:
                raise RuleBroken(f"the {name}'s script ran out")
            act = script.pop(0)
            check_enemy_action(name, act, e_hp, e_max)
            if act == "attack":
                atk = enemy.atk + e_focus
                stopped = block + stats["armor"]
                if stopped >= atk:
                    ui.log(f"You blocked the {name}'s attack.")
                    combat_view.event(ui, "player", "blocked", 0, hp)
                else:
                    before = hp
                    hp = state.hp = max(0, hp - (atk - stopped))
                    ui.log(f"The {name} attacked you. You have {fmt(hp)}/{MAX_HP} hp remaining.")
                    combat_view.event(ui, "player", "damage", before - hp, hp)
                if hp <= 0:
                    ui.log(f"You lost to the {name}.")
                    combat_view.end(ui, "lose")
                    return "lose"
                if e_focus:
                    e_focus = 0
                    combat_view.event(ui, "enemy", "focus_off")
            elif act == "heal":
                before = e_hp
                e_hp = min(e_max, e_hp + enemy.heal)
                ui.log(f"The {name} recovered {fmt(e_hp - before)} hp and has "
                       f"{fmt(e_hp)}/{fmt(e_max)} hp.")
                combat_view.event(ui, "enemy", "heal", e_hp - before, e_hp)
                enemy_hp_changed()
            elif act == "block":
                e_block = next_block()
                ui.log(f"The {name} prepared to defend.")
                combat_view.event(ui, "enemy", "block_on", e_block)
            else:
                total = e_focus + enemy.focus
                if boss:
                    total = min(total, BOSS_FOCUS_CAP)
                gained, e_focus = total - e_focus, total
                ui.log(f"The {name} focused its senses and gained +{fmt(gained)} attack "
                       f"(+{fmt(e_focus)} in all).")
                combat_view.event(ui, "enemy", "focus_on", e_focus)   # the stacked total
            if streak:
                old = next_block()
                run_len = run_len + 1 if act == "block" else 0
                if next_block() != old:
                    if next_block() > ENEMY_BLOCK:
                        ui.log(f"The {name} is on a streak: its next block is {fmt(next_block())}.")
                    else:
                        ui.log(f"The {name}'s streak ends: its next block is {fmt(ENEMY_BLOCK)} again.")
                    combat_view.event(ui, "enemy", "streak", next_block(), info="block")
    finally:
        ui.frozen = False


# The fights. Player choices, then the enemy's actions (each is checked by fight()).
FIGHTS = [
    # 1. zombie: hp 12, attack 2, opening block 1, heal 3, focus +2; Erratic: 25% each
    dict(name="zombie", temperament="Erratic", weapon=("Stone Spear", 4), armor=None,
         intro="Fight 1: an Erratic zombie: damage, heals, blocks, focus and a miss on both "
               "sides.",
         choices=["focus", "attack", "attack", "block", "heal", "block", "attack", "attack",
                  "attack", "attack", "attack"],
         enemy=["attack", "block", "focus", "attack", "attack", "attack", "heal", "attack",
                "attack", "attack", "attack"],
         misses={3}),
    # 2. fox: can't block, heal or focus; it can be run from
    dict(name="fox", temperament="Erratic", intro="Fight 2: a fox. You run away.",
         choices=["run"], enemy=["attack"]),
    # 3. goblin: hp 10, attack 2, armor 1, opening block 1, heal 1; Defensive: block 40%
    dict(name="goblin", temperament="Defensive", streak=True,
         intro="Fight 3: a Defensive goblin. Its blocks build a streak: watch Block in its panel.",
         choices=["attack", "focus", "attack", "attack", "attack", "attack", "attack", "attack",
                  "attack", "attack"],
         enemy=["block", "block", "block", "attack", "heal", "block", "attack", "attack",
                "attack", "attack"]),
    # 4. Guardian Beast: hp 100, attack 8, armor 1, opening block 3, heal 5, focus +5;
    #    its phase by HP share. Mostly what each phase favors (40%), sometimes not (20%).
    dict(name=BOSS, temperament=None, weapon=("Magic Spear", 8), armor=("Magic Tunic", 5),
         intro="Fight 4: the Guardian Beast, with the Magic Spear and the Magic Tunic. Run is "
               "disabled (hover it to see why). Watch its bar change color with its phase.",
         click_at=0.6,
         choices=["run", "attack", "block", "attack", "attack", "attack", "focus", "attack",
                  "heal", "attack", "attack", "attack", "attack", "attack", "heal", "attack",
                  "attack", "heal", "attack", "attack", "focus", "attack", "attack", "heal",
                  "attack", "attack", "block", "attack"],
         enemy=["focus", "attack", "block", "attack", "block", "attack",            # Strong Willed
                "block", "block", "block", "attack", "block", "heal", "attack", "block",   # Defensive
                "attack", "heal", "heal", "attack", "heal", "block", "heal",        # Serene
                "attack",                                                           # Aggressive
                "heal",                     # Aggressive at 18: the heal takes it back to Serene
                "attack", "attack", "focus", "attack", "attack"]),                  # Aggressive
]


def death(ui):
    layers = [ui.draw_left, ui.draw_right]
    right = ui.layout.right
    fade(ui.term, right, 1.0, 0.0, layers, duration=0.8, steps=8)
    wait(ui.term, 0.6, layers)
    fade(ui.term, right, 0.0, 1.0, layers, duration=0.8, steps=8)
    ui.term.clear_dims()


def run_fight(ui, spec):
    """Gives the fight's gear, rests the player to their HP cap (the game's Rest), and
    runs the fight."""
    state = ui.state
    if spec.get("weapon"):
        state.weapon, state.weapon_dmg = spec["weapon"]
    if spec.get("armor"):
        state.armor_name, state.armor = spec["armor"]
    if state.hp < state.hp_cap():
        state.hp = state.hp_cap()
        ui.log(f"(You rest first: HP {mechanics.fmt(state.hp)}/{MAX_HP}, the most a Hungry "
               "player can have.)")
    ui.log(spec["intro"])
    ui.choices = list(spec["choices"])
    ui.click_at = spec.get("click_at", 1.1)
    return fight(ui, spec["name"], spec["temperament"], spec["enemy"],
                 misses=spec.get("misses", ()), streak=spec.get("streak", False))


def main():
    scripted = "--play" not in sys.argv[1:]
    results = []
    with Terminal() as term:
        ui = StandInUI(term, scripted)
        sanity, level = DEMO_SANITY
        ui.log(f"You are Hungry (HP 17/20 at most) and {level} (sanity {sanity}): "
               f"{MISS_ODDS[level]} of your attacks miss.")
        for i, spec in enumerate(FIGHTS):
            if i:
                ui.log("")
            result = run_fight(ui, spec)
            results.append((spec["name"], result))
            if result == "lose":
                death(ui)
            ui.wait(0.8)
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
