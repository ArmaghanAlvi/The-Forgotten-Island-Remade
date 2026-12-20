"""Game rules: time, sanity, actions (rest, hunt, resources/crafting) and combat.

Never prints: everything goes through the GameUI passed in.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from game import perks
from game.state import _ESCAPE, RECKLESS, TimeUp

HUNT_WINDOW = (0.25, 0.75)

ACTIONS = ["Rest", "Hunt", "Manage resources"]
SPEARS = ("Wooden Spear", "Stone Spear", "Bone Spear", "Magic Spear")

# ---- torches (Extended) ---------------------------------------------------------------
# Each Torch in the inventory counts. 1 or more: only one "Inspect more closely" in the
# cave, sanity misses half as likely, sanity blotches half as often. 2 or more: +1 focus.
# 3: the Guardian Beast's focus is +4 (not +5); 4 or more: +3.
TORCH = "Torch"
TORCH_FOCUS = 1
BOSS_TORCH_FOCUS = {3: 4, 4: 3}       # torches -> the boss's focus per stack


def torches(state) -> int:
    inventory = getattr(state, "inventory", ())
    return inventory.count(TORCH) if isinstance(inventory, (tuple, list)) else 0


def boss_focus(state) -> float:
    """What one focus gives the Guardian Beast: 5, 4 with 3 torches, 3 with 4 or more."""
    n = min(torches(state), max(BOSS_TORCH_FOCUS))
    return BOSS_TORCH_FOCUS.get(n, ENEMIES[BOSS].focus)


def blotch_scale(state) -> float:
    """How much longer the wait between sanity blotch bursts is: 2 with a torch."""
    return 2.0 if state is not None and torches(state) else 1.0

# Shown by the combat view as tooltips (T7). Since T9 these are format templates: fill
# them with format_combat_help(combat_stats(state)), so the numbers match the fight.
COMBAT_HELP = {
    "attack": "Attack - deal damage [{attack}]",
    "block": "Block - block damage [{block}]",
    "heal": "Heal - recover health [{heal}]",
    "focus": "Focus - increase damage for one turn [+{focus}]",
    "run": "Run - try to escape the battle",
}


def fmt(n: float) -> str:
    """Numbers without a trailing ".0" (2, not 2.0; 0.5 stays 0.5)."""
    n = float(n)
    return str(int(n)) if n.is_integer() else str(n)


# ---------------------------------------------------------------------------------------
#                                        Time (T11)
# ---------------------------------------------------------------------------------------
STORY_JUMP_MINUTES = 60      # every former timeKeeping() call, and the Event 6b detour
KNOCKOUT_MINUTES = 180       # the tribe knocks you out (branch 1); never doubled
RUN_MINUTES = 30             # running from a fight (+1 hunger too)
REST_MINUTES = 60            # never doubled


def pass_time(state, minutes: int, doubled_when_starving: bool = False) -> None:
    """Advance the clock. Raises TimeUp("midnight" | "starved") when the day ends."""
    if doubled_when_starving and state.starving():
        minutes *= 2
    reason = state.advance_minutes(minutes)
    if reason:
        raise TimeUp(reason)


def story_time(state) -> None:
    """A story time jump: +1 hour, +2 while Starving. Called once the sequence's last story
    line has finished."""
    pass_time(state, STORY_JUMP_MINUTES, doubled_when_starving=True)


def knockout_time(state) -> None:
    """The tribe's knockout: +3 hours. Not doubled (you're being carried)."""
    pass_time(state, KNOCKOUT_MINUTES)


def run_away_time(state) -> None:
    """Running from a fight: +1 hunger and +30 minutes (+60 if Starving when you run)."""
    doubled = state.starving()
    if state.add_hunger(1):
        raise TimeUp("starved")
    pass_time(state, RUN_MINUTES * (2 if doubled else 1))


# ---------------------------------------------------------------------------------------
#                                   Sanity (T11)
# ---------------------------------------------------------------------------------------
# The chance that the player's attack or shot misses, by sanity level.
MISS_CHANCE = {"Sane": 0.0, "Fraying": 1 / 8, "Unstable": 1 / 4, "Fractured": 1 / 2, "Gone": 1 / 2}
MISS_TEXT = "You...missed?"


def miss_chance(state) -> float:
    """Extended: halved while carrying a torch."""
    chance = MISS_CHANCE[state.sanity_level()]
    return chance / 2 if torches(state) else chance


def roll_miss(state) -> bool:
    """A sanity miss? Rolls the game's random only when the chance isn't 0, so a Sane
    player's FI_SEED games play out as before."""
    chance = miss_chance(state)
    return chance > 0 and random.random() < chance


# Glitch lines: when Unstable, one story line in every 20-30 has 30-50% of its characters
# replaced; when Fractured, one in every 10-20 with 40-70%.
GLITCH_GAPS = {"Unstable": (20, 30), "Fractured": (10, 20)}
GLITCH_SHARE = {"Unstable": (0.30, 0.50), "Fractured": (0.40, 0.70)}
GLITCH_CHARS = "#%&@$?!/\\|*=~^"


def corrupt(text: str, share: float) -> str:
    """`text` with `share` of its visible non-space characters replaced by GLITCH_CHARS.
    Escape codes (italics) and spaces are kept, so the line wraps as before."""
    parts = []
    pos = 0
    for m in _ESCAPE.finditer(text):
        parts.append([text[pos:m.start()], False])
        parts.append([m.group(), True])
        pos = m.end()
    parts.append([text[pos:], False])
    slots = [(i, j) for i, (seg, esc) in enumerate(parts) if not esc
             for j, ch in enumerate(seg) if not ch.isspace()]
    if not slots:
        return text
    count = max(1, round(share * len(slots)))
    chars = [list(seg) for seg, _esc in parts]
    for k in random.sample(range(len(slots)), count):
        i, j = slots[k]
        chars[i][j] = random.choice([c for c in GLITCH_CHARS if c != chars[i][j]])
    return "".join("".join(c) for c in chars)


def glitch_line(state, text: str) -> str:
    """Count one story line; return it corrupted when its turn comes (Unstable or
    Fractured only). The gap to the next glitch is picked at random each time."""
    level = state.sanity_level()
    if level == "Gone":
        level = "Fractured"
    if level not in GLITCH_GAPS:
        return text
    if state.glitch_gap == 0 or state.glitch_level != level:
        state.glitch_gap = random.randint(*GLITCH_GAPS[level])
        state.glitch_level = level
    state.glitch_count += 1
    if state.glitch_count < state.glitch_gap:
        return text
    state.glitch_count = 0
    state.glitch_gap = 0
    return corrupt(text, random.uniform(*GLITCH_SHARE[level]))


# ---------------------------------------------------------------------------------------
#                                       Actions
# ---------------------------------------------------------------------------------------
def can_hunt(state) -> bool:
    return state.weapon in SPEARS or "Bow" in state.inventory


def actions(ui, state, count: int = 1, extra=None) -> str | None:
    """Between events the player makes `count` actions: rest, hunt or manage resources.
    Extended: `extra` adds options after those three, {label: handler(ui, state)}
    (the beach's "Walk the beach"). Returns the last choice."""
    choice = None
    for i in range(count):
        disabled = {} if can_hunt(state) else {"Hunt": "You need a spear or a bow"}
        message = f"Action {i + 1} of {count}" if count > 1 else None
        options = list(ACTIONS) + list(extra or {})
        choice = ui.menu("What do you want to do?", options, disabled, message)
        if extra and choice in extra:
            extra[choice](ui, state)
        elif choice == "Rest":
            rest(ui, state)
        elif choice == "Hunt":
            hunt(ui, state)
        else:
            manage_resources(ui, state)
    ui.close_menu()
    return choice


def rest_message(healed: float) -> str:
    return "You rested and gained " + fmt(healed) + " hp!"


def rest(ui, state) -> None:
    """Heal to the current HP cap, +1 sanity (max 20), then +1 hour (never doubled)."""
    healed = max(0, state.hp_cap() - state.hp)
    ui.log("You find a comfortable place to rest, sit down, lean back, and close your eyes.")
    ui.rest(healed)
    state.hp += healed
    state.change_sanity(1)
    perks.on_rest(state)
    perks.announce(ui, state)
    pass_time(state, REST_MINUTES)


# ---- hunting ---------------------------------------------------------------------------
HUNT_FOOD = {"rabbit": 2, "duck": 3, "deer": 4, "boar": 5}   # hunger each one takes off
FISH_FOOD = (1, 3)           # a fish: random, inclusive
TURTLE_FOOD = 3              # plus 2-4 turtle shell shards
# Extended: hide and bone. Each animal that has them gives 2-3 hide 50% of the time and
# 1-2 bone 50% of the time (two separate rolls), when hunted or beaten in a fight.
HIDE_DROP = (2, 3)
BONE_DROP = (1, 2)
HUNT_PARTS = {"deer": ("hide", "bone"), "rabbit": ("hide", "bone"), "boar": ("hide", "bone"),
              "duck": ("bone",)}
FIGHT_PARTS = {"fox": ("hide", "bone"), "wolf": ("hide", "bone"), "cougar": ("hide", "bone"),
               "bear": ("hide", "bone"), "beast": ("hide", "bone"),
               "armored beast": ("hide", "bone")}


def animal_parts(state, parts) -> list[str]:
    """Roll the hide and bone drops for an animal with these `parts`; add them to the
    materials and return what was got, e.g. ["3 hide", "1 bone"]."""
    got = []
    for part, (lo, hi) in (("hide", HIDE_DROP), ("bone", BONE_DROP)):
        if part in parts and random.randint(1, 2) == 1:
            n = random.randint(lo, hi)
            state.materials[part] += n
            got.append(f"{n} {part}")
    return got
FISH_ROLLS = 6               # Extended: fishing gives a fish on 1-6 of a 1-10 roll (60/40)


def hunt_intro(kind: str, animal: str) -> list[str]:
    """The lines the old game printed before "Hit enter to shoot!" (for the hunt views)."""
    if kind == "hunt":
        place = "You find an area in the forest that seems like it would be good for hunting."
        draw = "You slowly draw back your bow. Hit enter to shoot when prompted."
    else:
        place = "You find a nearby stream that looks like it would be good for fishing."
        draw = "You slowly draw back your spear. Hit enter to throw when prompted."
    return [place, "You found a " + animal + ".", draw]


def hunt(ui, state) -> None:
    disabled = {}
    if "Bow" not in state.inventory:
        disabled["Hunt"] = "You don't have a bow to hunt with"
    if state.weapon not in SPEARS:
        disabled["Fish"] = "You don't have a spear to fish with"
    choice = ui.menu("Do you want to hunt or fish?", ["Hunt", "Fish"], disabled)

    if choice == "Hunt":
        kind = "hunt"
        animals = ("deer", "rabbit", "duck", "boar")
        animal = animals[random.randint(0, 3)]
    else:
        kind = "fish"
        # Extended: a fish 60% of the time, a turtle 40% (rolls 1-6 of 10 are a fish)
        animal = "fish" if random.randint(1, 10) <= FISH_ROLLS else "turtle"

    # The delay before the player needs to react
    delay = random.randint(1, 10)
    sanity_miss = roll_miss(state)        # rolled here; the UI shows it on a would-be hit
    result = ui.hunt(kind, animal, delay, HUNT_WINDOW, sanity_miss)

    if result == "missed":
        ui.hunt_result(MISS_TEXT)          # no food
        return
    if result == "late":
        lines = ["You missed!", "The " + animal + " got away."]
    elif result == "early":
        lines = ["You shot too early!" if kind == "hunt" else "You threw too early!",
                 "The " + animal + " got away."]
    else:
        lines = ["You hit the " + animal + "!", "You ate the " + animal + " and eased your hunger."]
        # Eating lowers hunger (never below 0). If that raises the HP cap, the HP hunger
        # took away comes back (state.eat).
        # rabbit -2, duck -3, deer -4, boar -5, fish -1 to -3, turtle -3 (+2-4 shards)
        if animal in HUNT_FOOD:
            healed = state.eat(HUNT_FOOD[animal])
        elif animal == "fish":
            healed = state.eat(random.randint(FISH_FOOD[0], FISH_FOOD[1]))
        else:
            r = random.randint(2, 4)
            lines.append("You also found " + str(r) + " turtleshell shards.")
            healed = state.eat(TURTLE_FOOD)
            state.materials["turtle_shell"] += r
        got = animal_parts(state, HUNT_PARTS.get(animal, ()))
        if got:
            lines.append("You also got " + " and ".join(got) + ".")
        lines.append("You are: " + state.hunger_word())
        if healed:
            lines.append("You regained " + fmt(healed) + " hp!")

    ui.hunt_result("\n".join(lines))


# ---- resources and crafting ------------------------------------------------------------
COLLECT_TEXT = {
    "Sticks": ("sticks", "You walk into the forest and gather a bundle of sticks that are littered on the ground.\n+2 sticks"),
    "Stone": ("stone", "You look around and pick a up a few different stones, some smooth, some jagged.\n+2 stone"),
    "Vines": ("vines", "You walk into the forest and pull down some hanging vines. They seem fresh and could be used for binding.\n+2 vines"),
}


@dataclass(frozen=True)
class Recipe:
    label: str           # menu option
    name: str            # item name
    cost: dict           # material -> amount
    kind: str            # "weapon" | "armor" | "item" | "shield" (Extended)
    value: float = 0     # weapon damage or armor points
    better_if: float = 0  # "You already have a better ..." / "better armor" when the current
                          # value is above this; equal to `value` for weapons and armor alike
    message: str = ""


RECIPES = [
    Recipe("Wooden Spear: 4 sticks", "Wooden Spear", {"sticks": 4}, "weapon", 2, 2,
           "You crafted a Wooden Spear!\n-4 sticks"),
    Recipe("Stone Spear: 3 sticks, 3 stone", "Stone Spear", {"sticks": 3, "stone": 3}, "weapon", 4, 4,
           "You crafted a Stone Spear!\n-3 stick\n-3 stone"),
    Recipe("Bone Spear: 2 sticks, 2 bone", "Bone Spear", {"sticks": 2, "bone": 2}, "weapon", 6, 6,
           "You crafted a Bone Spear!\n-2 sticks\n-2 bone"),
    Recipe("Stone Dagger (Weapon): 1 stick, 1 stone", "Stone Dagger", {"sticks": 1, "stone": 1}, "weapon", 1, 1,
           "You crafted a Stone Dagger!\n-1 stick\n-1 stone"),
    Recipe("Stone Knife (Tool): 1 stick, 1 stone", "Stone Knife", {"sticks": 1, "stone": 1}, "item",
           message="You crafted a stone knife!\n-1 stick\n-1 stone"),
    Recipe("Stone Ax: 2 sticks, 2 stone", "Stone Ax", {"sticks": 2, "stone": 2}, "item",
           message="You crafted a stone ax!\n-2 sticks\n-2 stone"),
    Recipe("Bow: 2 sticks, 2 vines", "Bow", {"sticks": 2, "vines": 2}, "item",
           message="You crafted a bow!\n-2 stick\n-2 vines"),
    Recipe("Wooden Shield: 5 sticks", "Wooden Shield", {"sticks": 5}, "shield",
           message="You crafted a Wooden Shield!\n-5 sticks"),
    Recipe("Torch: 1 stick, 1 hide", TORCH, {"sticks": 1, "hide": 1}, "item",
           message="You crafted a torch!\n-1 stick\n-1 hide"),
    Recipe("Shell Armor: 6 turtleshell shards", "Shell Armor", {"turtle_shell": 6}, "armor", 1, 1,
           "You crafted a Shell Armor!\n-6 turtleshell shards"),   # Extended: was 8
    Recipe("Hide Armor: 6 hide", "Hide Armor", {"hide": 6}, "armor", 3, 3,
           "You crafted a Hide Armor!\n-6 hide"),
]
CRAFT_BACK = "Back"
CRAFT_NOTE = "Note: You never know when a tool could come in handy..."


def _no_need_to_craft(state) -> bool:
    # Extended: the new recipes raise the bar (Bone Spear 6, Hide Armor 3, a shield, and
    # up to 4 torches still help)
    return (state.weapon_dmg >= 6 and state.armor >= 3 and "Stone Knife" in state.inventory
            and "Stone Ax" in state.inventory and "Bow" in state.inventory
            and _has_shield(state) and torches(state) >= max(BOSS_TORCH_FOCUS))


def _has_shield(state) -> bool:
    return "Shield" in state.inventory or "Wooden Shield" in state.inventory


def _has_craft_materials(state) -> bool:
    m = state.materials
    return ((m["sticks"] > 0 and m["stone"] > 0) or m["turtle_shell"] > 0 or m["sticks"] >= 4
            or (m["sticks"] >= 2 and m["vines"] >= 2)
            or (m["sticks"] > 0 and m["hide"] > 0) or (m["sticks"] >= 2 and m["bone"] >= 2)
            or m["hide"] >= 6)


def craft_disabled_reason(state, recipe: Recipe) -> str | None:
    if any(state.materials[k] < v for k, v in recipe.cost.items()):
        return "You don't have sufficient materials."
    if recipe.kind == "weapon" and state.weapon_dmg > recipe.better_if:
        return "You already have a better weapon"
    if recipe.kind == "armor" and state.armor > recipe.better_if:
        return "You already have better armor"
    if recipe.kind == "shield" and "Shield" in state.inventory:
        return "You already have a better shield"
    if recipe.kind == "shield" and recipe.name in state.inventory:
        return "You already have a shield"
    return None


def _craft(state, recipe: Recipe) -> None:
    if recipe.kind == "weapon":
        state.weapon = recipe.name
        state.weapon_dmg = recipe.value
    elif recipe.kind == "armor":
        state.armor_name = recipe.name
        state.armor = recipe.value
    else:
        state.inventory += (recipe.name,)
    for k, v in recipe.cost.items():
        state.materials[k] -= v
    if recipe.kind == "armor":
        perks.on_armor(state, recipe.name)


# Extended: with the new recipes the list no longer fits the smallest window, so Craft
# first asks for a kind of item, then shows that kind's recipes.
CRAFT_KINDS = {"Weapons": ("weapon",), "Armor and shields": ("armor", "shield"),
               "Tools": ("item",)}
CRAFT_KIND_PROMPT = "What kind of item do you want to craft?"
CRAFT_KIND_NONE = "You can't craft any of these right now."


def recipes_of(kind: str) -> list[Recipe]:
    return [r for r in RECIPES if r.kind in CRAFT_KINDS[kind]]


def choose_recipe(ui, state) -> Recipe | None:
    """The kind menu, then that kind's recipes. None when the player goes back."""
    while True:
        kind_disabled = {k: CRAFT_KIND_NONE for k in CRAFT_KINDS
                         if all(craft_disabled_reason(state, r) for r in recipes_of(k))}
        kind = ui.menu(CRAFT_KIND_PROMPT, list(CRAFT_KINDS) + [CRAFT_BACK], kind_disabled, CRAFT_NOTE)
        if kind == CRAFT_BACK:
            return None
        recipes = recipes_of(kind)
        craft_disabled = {}
        for recipe in recipes:
            reason = craft_disabled_reason(state, recipe)
            if reason:
                craft_disabled[recipe.label] = reason
        options = [r.label for r in recipes] + [CRAFT_BACK]
        craft = ui.menu("What do you want to craft?", options, craft_disabled, CRAFT_NOTE)
        if craft != CRAFT_BACK:
            return next(r for r in recipes if r.label == craft)


def manage_resources(ui, state) -> None:
    """Two actions; each is "collect" (2 material types) or "craft" (one item)."""
    for i in range(2):
        while True:
            disabled = {}
            if _no_need_to_craft(state):
                disabled["Craft"] = "You no longer have a need to craft."
            elif not _has_craft_materials(state):
                disabled["Craft"] = "You don't have enough materials to craft anything."
            message = "You can make 2 actions" if i == 0 else "You have 1 action left"
            choice = ui.menu("What do you want to do?", ["Collect resources", "Craft"], disabled, message)

            if choice == "Collect resources":
                for j in range(2):
                    if j == 0:
                        collect = ui.menu("What do you want to collect?", ["Sticks", "Stone", "Vines"],
                                          message="You can collect 2 different material types (one action)")
                    else:
                        collect = ui.menu("What else do you want to collect?", ["Sticks", "Stone", "Vines"])
                    key, text = COLLECT_TEXT[collect]
                    state.materials[key] += 2
                    ui.notice(text)
                break

            # Craft
            recipe = choose_recipe(ui, state)
            if recipe is None:
                continue
            _craft(state, recipe)
            ui.notice(perks.with_news(state, recipe.message))
            break


# ---------------------------------------------------------------------------------------
#                                       Combat
# ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Enemy:
    hp: float
    atk: float
    armor: float = 0
    block: float = 0
    heal: float = 0
    focus: float = 0


ENEMIES = {
    "": Enemy(0, 0),
    "fox": Enemy(5, 1),
    "wolf": Enemy(7, 2, focus=1),                # T11: attack 2, focus +1
    "cougar": Enemy(12, 2, heal=1, focus=1),     # T11: heal 1, so it can heal
    "bear": Enemy(16, 4, heal=1, focus=1),
    "tribesman": Enemy(15, 6, armor=2, block=1, focus=1),
    "goblin": Enemy(10, 2, armor=1, block=1, heal=1, focus=1),
    "zombie": Enemy(12, 2, block=1, heal=3, focus=2),
    "beast": Enemy(16, 6, block=2, heal=2, focus=2),
    "armored zombie": Enemy(12, 5, armor=3, block=1, heal=3, focus=2),
    "armored beast": Enemy(16, 7, armor=4, block=3, heal=2, focus=2),
    "Guardian Beast": Enemy(100, 8, armor=1, block=3, heal=5, focus=5),   # final boss
}
ENEMY_BY_ROLL = {1: "fox", 2: "wolf", 3: "cougar", 4: "bear", 5: "tribesman", 6: "goblin",
                 7: "zombie", 8: "beast", 9: "armored zombie", 10: "armored beast",
                 11: "Guardian Beast"}

BOSS = "Guardian Beast"
CANT_BLOCK = ("fox", "wolf", "cougar", "bear")
CANT_HEAL = ("fox", "wolf", "tribesman")
CANT_FOCUS = ("fox",)
CANT_RUN = ("tribesman", BOSS)
DROP_ENEMIES = ("goblin", "armored zombie", "armored beast")
ENEMY_BLOCK = 2               # what an enemy's Block action adds (as in 2022)

# ---- enemy temperaments (T11) ---------------------------------------------------------
ENEMY_ACTIONS = ("attack", "block", "heal", "focus")
TEMPERAMENTS = ("Aggressive", "Defensive", "Serene", "Strong Willed", "Erratic")
TEMPERAMENT_FAVORS = {"Aggressive": "attack", "Defensive": "block", "Serene": "heal",
                      "Strong Willed": "focus"}           # Erratic favors nothing
FAVORED_WEIGHT = 0.4
OTHER_WEIGHT = 0.2
# The Guardian Beast's temperament (its phase) follows its current HP (share of max),
# checked after every change, so a heal can move it back to an earlier phase (T11c):
# 70-100% Strong Willed, 40-69% Defensive, 20-39% Serene, below 20% Aggressive.
BOSS_PHASES = ((0.70, "Strong Willed"), (0.40, "Defensive"), (0.20, "Serene"), (0.0, "Aggressive"))
# ---- streaks and focus stacking (T11b) ----------------------------------------------
# A run is the same enemy action several turns in a row. Its first action is normal; each
# further repeat is one buff. Aggressive buffs attack, Defensive block, Serene heal: +50% of
# the base value per buff, at most 3 buffs, then the run goes back to normal. Strong Willed
# and Erratic get no buffs.
STREAK_ACTIONS = {"Aggressive": "attack", "Defensive": "block", "Serene": "heal"}
STREAK_STEP = 0.5             # +50% of the base value per buff
STREAK_MAX_BUFFS = 3          # after the 3rd buffed action, back to normal
NO_FOCUS_STACKING = ("Aggressive", "Defensive", "Serene")   # a new focus replaces the old
# The Guardian Beast (its own rules, whatever its phase): +1 attack, block or heal per
# repeat, uncapped; focus at most 3 stacks (+15); and no single hit (base + focus + streak)
# is ever stronger than 24 raw, so a full-HP player with 5 armor who blocks without a
# Shield (2) always keeps at least 3 HP.
BOSS_STREAK_STEP = 1
BOSS_FOCUS_STACKS = 3
BOSS_MAX_HIT = 24


def temperament_weights(temperament: str) -> dict[str, float]:
    """The base weights: the favored action 40%, the other three 20% each; Erratic 25% each."""
    favored = TEMPERAMENT_FAVORS.get(temperament)
    if favored is None:
        return {a: 1 / len(ENEMY_ACTIONS) for a in ENEMY_ACTIONS}
    return {a: FAVORED_WEIGHT if a == favored else OTHER_WEIGHT for a in ENEMY_ACTIONS}


def focus_cap(name: str, amount: float | None = None) -> float | None:
    """The most stacked focus an enemy can have: 3 stacks (+15) for the boss, else no cap.
    Extended: `amount` is the boss's focus per stack when torches lower it."""
    if name != BOSS:
        return None
    return BOSS_FOCUS_STACKS * (ENEMIES[name].focus if amount is None else amount)


class Streak:
    """An enemy's run: its last action and how many times in a row it has used it."""

    def __init__(self) -> None:
        self.action: str | None = None
        self.run = 0

    def record(self, action: str) -> None:
        if action == self.action:
            self.run += 1
        else:
            self.action, self.run = action, 1

    def next_run(self, action: str) -> int:
        """The place in the run that this action would have if the enemy used it next."""
        return self.run + 1 if action == self.action else 1


def streak_buffs(name: str, temperament: str, action: str, run: int) -> int:
    """How many buffs the `run`-th action of a run has (1 = the first, normal one)."""
    if run <= 1:
        return 0
    if name == BOSS:
        return run - 1 if action in ("attack", "block", "heal") else 0
    if STREAK_ACTIONS.get(temperament) != action:
        return 0
    return (run - 1) % (STREAK_MAX_BUFFS + 1)


def enemy_action_value(name: str, temperament: str, action: str, run: int = 1) -> float:
    """The attack (without focus), block or heal of the `run`-th action of a run."""
    enemy = ENEMIES[name]
    base = {"attack": enemy.atk, "block": ENEMY_BLOCK, "heal": enemy.heal}[action]
    buffs = streak_buffs(name, temperament, action, run)
    if name == BOSS:
        value = base + BOSS_STREAK_STEP * buffs
        return min(value, BOSS_MAX_HIT) if action == "attack" else value
    return base * (1 + STREAK_STEP * buffs)


def enemy_hit(name: str, attack: float, e_focus: float) -> float:
    """An enemy hit's raw strength: attack + focus (the boss's never above 24)."""
    raw = attack + e_focus
    return min(raw, BOSS_MAX_HIT) if name == BOSS else raw


def focus_after(name: str, temperament: str, e_focus: float,
                amount: float | None = None) -> float:
    """The enemy's focus after it focuses: the boss stacks up to 3 times; Aggressive,
    Defensive and Serene enemies replace the old focus; Strong Willed and Erratic stack.
    Extended: `amount` replaces the enemy's own focus (the boss, with torches)."""
    if amount is None:
        amount = ENEMIES[name].focus
    if name == BOSS:
        return min(e_focus + amount, focus_cap(name, amount))
    if temperament in NO_FOCUS_STACKING:
        return amount
    return e_focus + amount


def enemy_can(name: str, action: str, e_hp: float, e_max: float, e_focus: float = 0,
              focus_amount: float | None = None) -> bool:
    """Can this enemy use this action now? No block, heal or focus for the enemies that
    can't, no heal at full HP, and no focus once the boss's focus is at its cap."""
    if action == "block":
        return name not in CANT_BLOCK
    if action == "heal":
        return name not in CANT_HEAL and e_hp < e_max
    if action == "focus":
        cap = focus_cap(name, focus_amount)
        return name not in CANT_FOCUS and (cap is None or e_focus < cap)
    return True


def enemy_weights(name: str, temperament: str, e_hp: float, e_max: float,
                  e_focus: float = 0, focus_amount: float | None = None) -> dict[str, float]:
    """This turn's weights: the temperament's, minus the actions the enemy can't use now,
    whose weight is spread equally over the rest (so the favored action, while usable,
    keeps the highest weight)."""
    base = temperament_weights(temperament)
    usable = [a for a in ENEMY_ACTIONS if enemy_can(name, a, e_hp, e_max, e_focus, focus_amount)]
    dropped = sum(w for a, w in base.items() if a not in usable)
    return {a: base[a] + dropped / len(usable) for a in usable}


def roll_enemy_action(weights: dict[str, float]) -> str:
    """One weighted roll of the game's random."""
    r = random.random() * sum(weights.values())
    action = None
    for action, weight in weights.items():
        r -= weight
        if r < 0:
            return action
    return action


def boss_temperament(e_hp: float, e_max: float) -> str:
    share = e_hp / e_max if e_max else 0
    for limit, temperament in BOSS_PHASES:
        if share >= limit:
            return temperament
    return BOSS_PHASES[-1][1]


def pick_enemy(setting: str) -> str:
    if setting == "forest":
        r = random.randint(1, 4)
    elif setting == "tribe encounter":
        r = 5
    elif setting == "mysterious forest":
        r = random.randint(6, 10)
    elif setting == "volcano":
        r = 11
    else:
        r = 0
    return ENEMY_BY_ROLL.get(r, "")


def combat(ui, state) -> str:
    """A fight against an enemy that fits state.setting. Returns "win" | "fled" | "lose"."""
    return fight(ui, state, pick_enemy(state.setting))


# ---- the player's combat numbers (T9) ---------------------------------------------------
BASE_BLOCK = 2
SHIELD_BLOCK = 3          # extra block with a Shield
WOODEN_SHIELD_BLOCK = 1   # Extended: extra block with a Wooden Shield (a Shield wins)
BASE_HEAL = 2
TUNIC_HEAL = 5            # heal with the Magic Tunic
BASE_FOCUS = 2
SPEAR_FOCUS = 3           # extra focus with the Magic Spear
NO_WEAPON_ATTACK = 0.5
STARVING_ATTACK = 1       # T11: Starving takes 1 off attack...
STARVING_HEAL = 1         # ...and 1 off the combat heal


def combat_stats(state) -> dict:
    """The player's combat numbers and gear, by the same rules fight() uses (fight() reads
    its numbers from here). The Starving penalties are in the numbers (never below 0),
    and "penalty" is "Starving" or None. The gear entries keep the gear's own numbers.
    Never changes the state."""
    attack = float(state.weapon_dmg) if state.weapon is not None else NO_WEAPON_ATTACK
    has_shield = "Shield" in state.inventory
    wooden = not has_shield and "Wooden Shield" in state.inventory
    block = BASE_BLOCK + (SHIELD_BLOCK if has_shield else WOODEN_SHIELD_BLOCK if wooden else 0)
    heal = TUNIC_HEAL if state.armor_name == "Magic Tunic" else BASE_HEAL
    focus = BASE_FOCUS + (SPEAR_FOCUS if state.weapon == "Magic Spear" else 0)
    if torches(state) >= 2:
        focus += TORCH_FOCUS              # Extended: 2 or more torches
    armor = float(state.armor)

    if state.weapon is None:
        gear = [{"slot": "Weapon", "name": "None", "effect": fmt(attack) + " attack"}]
    else:
        effect = fmt(attack) + " attack"
        if state.weapon == "Magic Spear":
            effect += ", +" + fmt(focus) + " focus"
        gear = [{"slot": "Weapon", "name": state.weapon, "effect": effect}]
    if state.armor_name is not None:
        effect = fmt(armor) + " armor"
        if state.armor_name == "Magic Tunic":
            effect += ", heal " + fmt(heal)
        gear.append({"slot": "Armor", "name": state.armor_name, "effect": effect})
    if has_shield:
        gear.append({"slot": "Shield", "name": "Shield", "effect": "+" + fmt(SHIELD_BLOCK) + " block"})
    elif wooden:
        gear.append({"slot": "Shield", "name": "Wooden Shield",
                     "effect": "+" + fmt(WOODEN_SHIELD_BLOCK) + " block"})

    # Extended: perks (after the gear lines, which keep the gear's own numbers)
    attack += state.attack_bonus() + state.rage
    armor += state.armor_bonus()
    heal += state.heal_bonus()

    penalty = "Starving" if state.starving() else None
    if penalty:
        attack = max(0.0, attack - STARVING_ATTACK)
        heal = max(0, heal - STARVING_HEAL)

    return {"attack": float(attack), "block": float(block), "heal": float(heal),
            "focus": float(focus), "armor": armor, "gear": gear, "penalty": penalty}


def format_combat_help(stats: dict) -> dict[str, str]:
    """COMBAT_HELP filled in with the numbers from combat_stats(), without a trailing ".0"."""
    numbers = {k: fmt(v) for k, v in stats.items()
               if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return {action: text.format(**numbers) for action, text in COMBAT_HELP.items()}


def enemy_info(name: str, temperament: str) -> dict:
    """What combat_begin shows about the enemy (UI_CONTRACT.md section 3). "block" is what
    a Block action gives before any streak buff (T11c); "boss" is True for the Guardian
    Beast, whose "temperament" is its current phase."""
    enemy = ENEMIES[name]
    return {"temperament": temperament, "attack": float(enemy.atk),
            "armor": float(enemy.armor), "heal": float(enemy.heal),
            "block": float(ENEMY_BLOCK), "boss": name == BOSS}


RECKLESS_NO_BLOCK = "Reckless: you never block"


def fight(ui, state, name: str) -> str:
    """Returns "win" | "fled" | "lose". A loss adds 1 to state.death_count.
    Running may raise TimeUp (the time and hunger it costs can end the day).
    Extended: counts the fight for the perks, and checks them however it ends."""
    state.life_combats += 1
    state.rage = 0
    try:
        return _fight(ui, state, name)
    finally:
        perks.on_fight_over(state)


def _fight(ui, state, name: str) -> str:
    enemy = ENEMIES[name]
    reckless = state.has_perk(RECKLESS)
    if state.weapon is None:
        state.weapon_dmg = NO_WEAPON_ATTACK
    boss = name == BOSS

    block = 0
    focus = 0

    e_hp = enemy.hp
    e_max = enemy.hp
    e_armor = enemy.armor
    e_block = enemy.block
    e_focus = 0
    e_focus_amount = boss_focus(state) if boss else None    # Extended: torches
    temperament = boss_temperament(e_hp, e_max) if boss else random.choice(TEMPERAMENTS)
    streak = Streak()
    # the value each action's next use would have, as last told to the UI
    shown = {a: enemy_action_value(name, temperament, a) for a in ("attack", "block", "heal")}

    r_run = random.randint(1, 3)

    def new_phase(hp: float) -> None:
        """The boss's phase follows its HP: tell the UI when it changes, either way."""
        nonlocal temperament
        if boss and hp > 0:
            now = boss_temperament(hp, e_max)
            if now != temperament:
                temperament = now
                ui.combat_event("enemy", "temperament", info=now)

    ui.combat_begin(name, e_hp, e_max, state.hp, state.hp_cap(), enemy_info(name, temperament))
    if e_block:
        ui.combat_event("enemy", "block_on", e_block)
    ui.log("You encountered a(n) " + name + "!")

    while True:
        ui.log("It's your turn")

        # ---- player's turn ----
        while True:
            if block:
                ui.combat_event("player", "block_off")
            block = 0

            if reckless:
                choice = ui.combat_choose(name not in CANT_RUN, can_block=False)
            else:
                choice = ui.combat_choose(name not in CANT_RUN)
            stats = combat_stats(state)      # read every turn: hunger can change mid-fight

            if choice == "attack":
                if roll_miss(state):
                    ui.log(MISS_TEXT)
                    ui.combat_event("enemy", "miss")
                else:
                    dmg = stats["attack"] + focus
                    stopped = e_block + e_armor
                    store_e_hp = e_hp
                    e_hp -= dmg - stopped
                    if e_hp <= 0:
                        e_hp = 0

                    if stopped == 0:
                        ui.log(f"You attacked the {name}. The {name} has {fmt(e_hp)}/{fmt(e_max)} hp remaining.")
                        ui.combat_event("enemy", "damage", store_e_hp - e_hp, e_hp)
                        new_phase(e_hp)
                    elif stopped < dmg:
                        ui.log(f"You attacked the {name}. The {name} blocked {fmt(stopped)} damage, and has {fmt(e_hp)}/{fmt(e_max)} hp remaining.")
                        ui.combat_event("enemy", "damage", store_e_hp - e_hp, e_hp)
                        new_phase(e_hp)
                    else:
                        ui.log(f"The {name} blocked your attack")
                        e_hp = store_e_hp
                        ui.combat_event("enemy", "blocked", 0, e_hp)

                if focus:
                    focus = 0
                    ui.combat_event("player", "focus_off")
                if reckless:
                    state.rage += 1              # Reckless: +1 attack for the rest of the fight

                if e_hp <= 0:
                    _win(ui, state, name)
                    return "win"
                break

            elif choice == "heal":
                before = state.hp
                cap = state.hp_cap()
                # Healing stops at the current HP cap
                state.hp = max(before, min(cap, state.hp + stats["heal"]))
                print_heal = state.hp - before      # the HP actually healed (T9)
                ui.log(f"You take a moment to catch your breath. You recovered {fmt(print_heal)} hp and have {fmt(state.hp)}/{cap} hp.")
                ui.combat_event("player", "heal", state.hp - before, state.hp)
                perks.on_heal(state)
                break

            elif choice == "block":
                if reckless:
                    ui.log(RECKLESS_NO_BLOCK)
                    continue
                state.life_blocked = True
                block += stats["block"]
                ui.log("You prepare to defend.")
                ui.combat_event("player", "block_on", block)
                break

            elif choice == "focus":
                focus = stats["focus"]
                ui.log(f"You focus on your breathing and gain +{fmt(focus)} attack for one turn.")
                ui.combat_event("player", "focus_on", focus)
                break

            elif choice == "run":
                # If you can't get away, it continues your turn
                if name in CANT_RUN or r_run == 1:
                    ui.log("You couldn't get away!")
                    continue
                perks.on_fight_over(state)
                ui.combat_end("fled", perks.with_news(
                    state, "You turn around and run until you can't hear anything following you.\n"
                           f"You look around and can no longer see the {name}. You got away safely."))
                run_away_time(state)         # +1 hunger, +30 min (+60 Starving): may end the day
                return "fled"

        # ---- enemy's turn ----
        ui.log(f"It's the {name}'s turn.")
        if e_block:
            ui.combat_event("enemy", "block_off")
        e_block = 0

        e_choice = roll_enemy_action(enemy_weights(name, temperament, e_hp, e_max, e_focus,
                                                 e_focus_amount))

        streak.record(e_choice)
        value = (enemy_action_value(name, temperament, e_choice, streak.run)
                 if e_choice != "focus" else 0)

        if e_choice == "attack" and reckless and random.random() < perks.RECKLESS_DODGE:
            ui.log(f"The {name} attacked you, but you dodged!")
            ui.combat_event("player", "miss", 0, state.hp)
            if e_focus:
                e_focus = 0
                ui.combat_event("enemy", "focus_off")

        elif e_choice == "attack":
            armor = combat_stats(state)["armor"]
            cap = state.hp_cap()
            atk = enemy_hit(name, value, e_focus)
            stopped = block + armor
            store_hp = state.hp
            state.hp -= atk - stopped
            if state.hp <= 0:
                state.hp = 0

            if block == 0 and armor == 0:
                ui.log(f"The {name} attacked you. You have {fmt(state.hp)}/{cap} hp remaining.")
                ui.combat_event("player", "damage", store_hp - state.hp, state.hp)
            elif stopped < atk:
                ui.log(f"The {name} attacked you. You blocked {fmt(stopped)} damage and have {fmt(state.hp)}/{cap} hp remaining.")
                ui.combat_event("player", "damage", store_hp - state.hp, state.hp)
            else:
                ui.log(f"You blocked the {name}'s attack.")
                state.hp = store_hp
                ui.combat_event("player", "blocked", 0, state.hp)

            # Makes you lose if your hp is less than or equal to 0
            if state.hp <= 0:
                ui.log(f"You lost to the {name}.")
                ui.combat_end("lose")
                state.death_count += 1
                return "lose"

            if e_focus:
                e_focus = 0
                ui.combat_event("enemy", "focus_off")

        elif e_choice == "heal":
            before = e_hp
            e_hp = min(e_max, e_hp + value)           # heal still stops at max HP
            ui.log(f"The {name} recovered {fmt(e_hp - before)} hp and has {fmt(e_hp)}/{fmt(e_max)} hp.")
            ui.combat_event("enemy", "heal", e_hp - before, e_hp)
            new_phase(e_hp)

        elif e_choice == "block":
            e_block = value
            ui.log(f"The {name} prepared to defend.")
            ui.combat_event("enemy", "block_on", e_block)

        else:
            before = e_focus
            e_focus = focus_after(name, temperament, e_focus, e_focus_amount)
            gained = e_focus if name != BOSS and temperament in NO_FOCUS_STACKING else e_focus - before
            ui.log(f"The {name} focused its senses and gained +{fmt(gained)} attack for one turn.")
            ui.combat_event("enemy", "focus_on", e_focus)     # the total stacked focus

        # T11b: tell the UI when the value of a next attack, block or heal changes
        for action in ("attack", "block", "heal"):
            nxt = enemy_action_value(name, temperament, action, streak.next_run(action))
            if nxt != shown[action]:
                shown[action] = nxt
                ui.combat_event("enemy", "streak", nxt, info=action)


def _win(ui, state, name: str) -> None:
    perks.on_fight_won(state, name)       # before any drop: was it won unarmed?
    message = f"You defeated the {name}!"
    # There is a 50% chance for an enemy with drops to actually drop their loot
    drop = random.randint(1, 2)
    item = None
    if name in DROP_ENEMIES and drop == 1:
        if name == "goblin":
            # Either a Steel Sword or a Shield, only if you don't already have something better
            gob_drop = random.randint(1, 2)
            if gob_drop == 1 and state.weapon_dmg < 6:
                item = "Steel Sword"
                state.weapon = "Steel Sword"
                state.weapon_dmg = 6
            elif gob_drop == 2 and "Shield" not in state.inventory:
                item = "Shield"
                state.inventory += ("Shield",)
        elif name == "armored zombie" and state.armor < 2:
            item = "Chain Mail Armor"
            state.armor_name = "Chain Mail Armor"
            state.armor = 2
        elif name == "armored beast" and state.armor < 4:
            item = "Heavy Armor"
            state.armor_name = "Heavy Armor"
            state.armor = 4
    if item:
        message += f"\nYou search the {name}'s dead body and find a {item}."
    got = animal_parts(state, FIGHT_PARTS.get(name, ()))      # Extended: hide and bone
    if got:
        message += f"\nYou take " + " and ".join(got) + f" from the {name}."
    perks.on_fight_over(state)
    ui.combat_end("win", perks.with_news(state, message))
