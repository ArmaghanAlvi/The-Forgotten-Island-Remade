"""Game rules: time keeping, actions (rest, hunt, resources/crafting) and combat.

Never prints: everything goes through the GameUI passed in.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from game.state import MAX_HP, hunger_word

HUNT_WINDOW = (0.25, 0.75)

ACTIONS = ["Rest", "Hunt", "Manage resources"]
SPEARS = ("Wooden Spear", "Stone Spear", "Bone Spear", "Magic Spear")

# Shown by the combat view as tooltips (T7). Since T9 these are format templates: fill
# them with format_combat_help(combat_stats(state)), so the numbers match the fight.
COMBAT_HELP = {
    "attack": "Attack - damage the enemy [{attack}]",
    "block": "Block - block damage [{block}]",
    "heal": "Heal - recover health [{heal}]",
    "focus": "Focus - increase damage for one turn [+{focus}]",
    "run": "Run - escape the battle; doesn't always work",
}


def fmt(n: float) -> str:
    """Numbers without a trailing ".0" (2, not 2.0; 0.5 stays 0.5)."""
    n = float(n)
    return str(int(n)) if n.is_integer() else str(n)


# ---------------------------------------------------------------------------------------
#                                    Time keeping
# ---------------------------------------------------------------------------------------
def time_keeping(state) -> None:
    state.hour += 2
    if state.hour == 24:
        return

    state.hunger += 1
    if state.hunger == 20:
        return

    if state.hour < 6 or state.hour >= 18:
        m = "AM"
    else:
        m = "PM"

    if state.hour <= 6:
        state.watch = str(6 + state.hour) + ":00 " + m
    elif state.hour <= 18:
        state.watch = str(state.hour - 6) + ":00 " + m
    else:
        state.watch = str(state.hour - 18) + ":00 " + m


def out_of_time(state) -> bool:
    """The check the story makes after time passes: the day ends at hour 24 or hunger 20."""
    return state.hour >= 24 or state.hunger >= 20


# ---------------------------------------------------------------------------------------
#                                       Actions
# ---------------------------------------------------------------------------------------
def can_hunt(state) -> bool:
    return state.weapon in SPEARS or "Bow" in state.inventory


def actions(ui, state, count: int = 1) -> None:
    """Between events the player makes `count` actions: rest, hunt or manage resources."""
    for i in range(count):
        disabled = {} if can_hunt(state) else {"Hunt": "You need a spear or a bow"}
        message = f"Action {i + 1} of {count}" if count > 1 else None
        choice = ui.menu("What do you want to do?", list(ACTIONS), disabled, message)
        if choice == "Rest":
            rest(ui, state)
        elif choice == "Hunt":
            hunt(ui, state)
        else:
            manage_resources(ui, state)
    ui.close_menu()


def rest_message(healed: float) -> str:
    return "You rested and gained " + fmt(healed) + " hp!"


def rest(ui, state) -> None:
    # Doesn't allow the player to heal to an amount over 20
    if 0 < state.hp < 11:
        healed = 10
    else:
        healed = MAX_HP - state.hp
    ui.log("You find a comfortable place to rest, sit down, lean back, and close your eyes.")
    ui.rest(healed)
    state.hp += healed


# ---- hunting ---------------------------------------------------------------------------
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
        animals = ("fish", "turtle")
        animal = animals[random.randint(0, 1)]

    # The delay before the player needs to react
    delay = random.randint(1, 10)
    result = ui.hunt(kind, animal, delay, HUNT_WINDOW)

    if result == "late":
        lines = ["You missed!", "The " + animal + " got away."]
    elif result == "early":
        lines = ["You shot too early!" if kind == "hunt" else "You threw too early!",
                 "The " + animal + " got away."]
    else:
        lines = ["You hit the " + animal + "!", "You ate the " + animal + " and eased your hunger."]
        if animal == "deer":
            state.hunger -= 3
        elif animal == "rabbit":
            state.hunger -= 1
        elif animal == "duck":
            state.hunger -= 2
        elif animal == "boar":
            state.hunger -= 4
        elif animal == "fish":
            state.hunger -= random.randint(1, 3)
        else:
            r = random.randint(2, 4)
            lines.append("You also found " + str(r) + " turtleshell shards.")
            state.hunger -= 2
            state.materials["turtle_shell"] += r
        # Makes sure that hunger can't be less than 0
        if state.hunger < 0:
            state.hunger = 0
        lines.append("You are: " + hunger_word(state.hunger))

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
    kind: str            # "weapon" | "armor" | "item"
    value: float = 0     # weapon damage or armor points
    better_if: float = 0  # "You already have a better ..." / "better armor" when the current
                          # value is above this; equal to `value` for weapons and armor alike
    message: str = ""


RECIPES = [
    Recipe("Wooden Spear: 4 sticks", "Wooden Spear", {"sticks": 4}, "weapon", 2, 2,
           "You crafted a Wooden Spear!\n-4 sticks"),
    Recipe("Stone Spear: 3 sticks, 3 stone", "Stone Spear", {"sticks": 3, "stone": 3}, "weapon", 4, 4,
           "You crafted a Stone Spear!\n-3 stick\n-3 stone"),
    Recipe("Stone Dagger (Weapon): 1 stick, 1 stone", "Stone Dagger", {"sticks": 1, "stone": 1}, "weapon", 1, 1,
           "You crafted a Stone Dagger!\n-1 stick\n-1 stone"),
    Recipe("Stone Knife (Tool): 1 stick, 1 stone", "Stone Knife", {"sticks": 1, "stone": 1}, "item",
           message="You crafted a stone knife!\n-1 stick\n-1 stone"),
    Recipe("Stone Ax: 2 sticks, 2 stone", "Stone Ax", {"sticks": 2, "stone": 2}, "item",
           message="You crafted a stone ax!\n-2 sticks\n-2 stone"),
    Recipe("Bow: 2 sticks, 2 vines", "Bow", {"sticks": 2, "vines": 2}, "item",
           message="You crafted a bow!\n-2 stick\n-2 vines"),
    Recipe("Shell Armor: 8 turtleshell shards", "Shell Armor", {"turtle_shell": 8}, "armor", 1, 1,
           "You crafted a Shell Armor!\n-8 turtleshell shards"),
]
CRAFT_BACK = "Back"
CRAFT_NOTE = "Note: You never know when a tool could come in handy..."


def _no_need_to_craft(state) -> bool:
    return (state.weapon_dmg >= 4 and state.armor >= 2 and "Stone Knife" in state.inventory
            and "Stone Ax" in state.inventory and "Bow" in state.inventory)


def _has_craft_materials(state) -> bool:
    m = state.materials
    return ((m["sticks"] > 0 and m["stone"] > 0) or m["turtle_shell"] > 0 or m["sticks"] >= 4
            or (m["sticks"] >= 2 and m["vines"] >= 2))


def craft_disabled_reason(state, recipe: Recipe) -> str | None:
    if any(state.materials[k] < v for k, v in recipe.cost.items()):
        return "You don't have sufficient materials."
    if recipe.kind == "weapon" and state.weapon_dmg > recipe.better_if:
        return "You already have a better weapon"
    if recipe.kind == "armor" and state.armor > recipe.better_if:
        return "You already have better armor"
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
            craft_disabled = {}
            for recipe in RECIPES:
                reason = craft_disabled_reason(state, recipe)
                if reason:
                    craft_disabled[recipe.label] = reason
            options = [r.label for r in RECIPES] + [CRAFT_BACK]
            craft = ui.menu("What do you want to craft?", options, craft_disabled, CRAFT_NOTE)
            if craft == CRAFT_BACK:
                continue
            recipe = next(r for r in RECIPES if r.label == craft)
            _craft(state, recipe)
            ui.notice(recipe.message)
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
    "wolf": Enemy(7, 1.5, focus=0.5),
    "cougar": Enemy(12, 2, focus=1),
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

CANT_BLOCK = ("fox", "wolf", "cougar", "bear")
CANT_HEAL = ("fox", "wolf", "cougar", "tribesman")
CANT_RUN = ("tribesman", "Guardian Beast")
DROP_ENEMIES = ("goblin", "armored zombie", "armored beast")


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
BASE_HEAL = 2
TUNIC_HEAL = 5            # heal with the Magic Tunic
BASE_FOCUS = 2
SPEAR_FOCUS = 3           # extra focus with the Magic Spear
NO_WEAPON_ATTACK = 0.5


def combat_stats(state) -> dict:
    """The player's combat numbers and gear, by the same rules fight() uses (fight() reads
    its numbers from here). Never changes the state."""
    attack = float(state.weapon_dmg) if state.weapon is not None else NO_WEAPON_ATTACK
    has_shield = "Shield" in state.inventory
    block = BASE_BLOCK + (SHIELD_BLOCK if has_shield else 0)
    heal = TUNIC_HEAL if state.armor_name == "Magic Tunic" else BASE_HEAL
    focus = BASE_FOCUS + (SPEAR_FOCUS if state.weapon == "Magic Spear" else 0)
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

    return {"attack": float(attack), "block": float(block), "heal": float(heal),
            "focus": float(focus), "armor": armor, "gear": gear}


def format_combat_help(stats: dict) -> dict[str, str]:
    """COMBAT_HELP filled in with the numbers from combat_stats(), without a trailing ".0"."""
    numbers = {k: fmt(v) for k, v in stats.items() if isinstance(v, (int, float))}
    return {action: text.format(**numbers) for action, text in COMBAT_HELP.items()}


def fight(ui, state, name: str) -> str:
    """Returns "win" | "fled" | "lose". A loss adds 1 to state.death_count."""
    enemy = ENEMIES[name]
    if state.weapon is None:
        state.weapon_dmg = NO_WEAPON_ATTACK
    stats = combat_stats(state)      # the same numbers the combat view shows

    block = 0
    heal = stats["heal"]
    focus = 0

    e_hp = enemy.hp
    e_max = enemy.hp
    e_atk = enemy.atk
    e_armor = enemy.armor
    e_block = enemy.block
    e_heal = enemy.heal
    e_focus_amount = enemy.focus
    e_focus = 0

    initial_hp = MAX_HP
    r_run = random.randint(1, 3)

    ui.combat_begin(name, e_hp, e_max, state.hp, initial_hp)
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

            choice = ui.combat_choose(name not in CANT_RUN)

            if choice == "attack":
                dmg = stats["attack"] + focus
                stopped = e_block + e_armor
                store_e_hp = e_hp
                e_hp -= dmg - stopped
                if e_hp <= 0:
                    e_hp = 0

                if stopped == 0:
                    ui.log(f"You attacked the {name}. The {name} has {fmt(e_hp)}/{fmt(e_max)} hp remaining.")
                    ui.combat_event("enemy", "damage", store_e_hp - e_hp, e_hp)
                elif stopped < dmg:
                    ui.log(f"You attacked the {name}. The {name} blocked {fmt(stopped)} damage, and has {fmt(e_hp)}/{fmt(e_max)} hp remaining.")
                    ui.combat_event("enemy", "damage", store_e_hp - e_hp, e_hp)
                else:
                    ui.log(f"The {name} blocked your attack")
                    e_hp = store_e_hp
                    ui.combat_event("enemy", "blocked", 0, e_hp)

                if focus:
                    focus = 0
                    ui.combat_event("player", "focus_off")

                if e_hp <= 0:
                    _win(ui, state, name)
                    return "win"
                break

            elif choice == "heal":
                before = state.hp
                state.hp += heal
                # Makes it so that hp can't be more than the initial hp
                if state.hp > initial_hp:
                    state.hp = initial_hp
                print_heal = state.hp - before      # the HP actually healed (T9)
                ui.log(f"You take a moment to catch your breath. You recovered {fmt(print_heal)} hp and have {fmt(state.hp)}/{initial_hp} hp.")
                ui.combat_event("player", "heal", state.hp - before, state.hp)
                break

            elif choice == "block":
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
                ui.combat_end("fled", "You turn around and run until you can't hear anything following you.\n"
                                      f"You look around and can no longer see the {name}. You got away safely.")
                return "fled"

        # ---- enemy's turn ----
        ui.log(f"It's the {name}'s turn.")
        if e_block:
            ui.combat_event("enemy", "block_off")
        e_block = 0

        while True:
            e_choice = random.randint(1, 4)

            if e_choice == 1:
                atk = e_atk + e_focus
                stopped = block + stats["armor"]
                store_hp = state.hp
                state.hp -= atk - stopped
                if state.hp <= 0:
                    state.hp = 0

                if block == 0 and stats["armor"] == 0:
                    ui.log(f"The {name} attacked you. You have {fmt(state.hp)}/{initial_hp} hp remaining.")
                    ui.combat_event("player", "damage", store_hp - state.hp, state.hp)
                elif stopped < atk:
                    ui.log(f"The {name} attacked you. You blocked {fmt(stopped)} damage and have {fmt(state.hp)}/{initial_hp} hp remaining.")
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
                break

            elif e_choice == 2:
                # If an enemy can't heal, it chooses another action
                if name in CANT_HEAL or e_hp == e_max:
                    continue
                before = e_hp
                e_hp += e_heal
                print_e_heal = e_heal
                if e_hp > e_max:
                    print_e_heal = e_hp - e_max
                    e_hp = e_max
                ui.log(f"The {name} recovered {fmt(print_e_heal)} hp and has {fmt(e_hp)}/{fmt(e_max)} hp.")
                ui.combat_event("enemy", "heal", e_hp - before, e_hp)
                break

            elif e_choice == 3:
                # If an enemy can't block, it chooses another action
                if name in CANT_BLOCK:
                    continue
                e_block += 2
                ui.log(f"The {name} prepared to defend.")
                ui.combat_event("enemy", "block_on", e_block)
                break

            else:
                # If an enemy can't focus, it chooses another action; this only applies to fox
                if name == "fox":
                    continue
                e_focus += e_focus_amount
                ui.log(f"The {name} focused its senses and gained +{fmt(e_focus_amount)} attack for one turn.")
                ui.combat_event("enemy", "focus_on", e_focus_amount)
                break


def _win(ui, state, name: str) -> None:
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
    ui.combat_end("win", message)
