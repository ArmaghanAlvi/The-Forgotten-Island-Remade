"""Perks (Extended): hidden rewards for playing in strange ways.

The game never says how to earn a perk; it only announces one when it unlocks. Perks
last through deaths, day resets and the Escape / New Beginnings endings (and "play
again"); the Insanity ending takes them all away (game.flow). Until the first perk the
status box has no Perks row.

  Martial artist       win a fight with no weapon against anything but a fox or a wolf
                       -> +2 attack
  Reckless             go through 3 fights in one life without ever blocking (the 3rd
                       fight counts however it ends: win, run, death or the day ending)
                       -> can never block again; enemy attacks miss 25% of the time;
                          +1 attack after every attack, for the rest of that fight
  Improved metabolism  in one life, bring hunger down to 7 or less and never let it go
                       back to 8 or more before that life ends (death, day reset or an
                       ending) -> hunger bands 0-6 / 7-12 / 13-17 / 18-21, death at 22
  Tough skin           get the Shell Armor -> +1 armor
  Healthy              in one life, heal 15 times in fights and rest at least once
                       -> +2 combat heal
  Mindful              the beach secret (game.story.walk_the_beach): stay on the beach
                       all day, walk it 3 times and still be there after 11 PM
                       -> the live clock slows to 1 game minute per real second

The numbers live in game.state (PERK_ORDER, MARTIAL_ATTACK, ...); the effects are in
game.state (hunger bands, snapshot) and game.mechanics (combat_stats, fight).
"""
from __future__ import annotations

from game.state import (HEALTHY, MARTIAL_ARTIST, METABOLISM, MINDFUL, RECKLESS,
                        TOUGH_SKIN, GameState)

# What each perk does, shown when it unlocks and in the inventory. Never how to get it.
EFFECTS = {
    MARTIAL_ARTIST: "+2 attack",
    RECKLESS: "you can no longer block, but attacks sometimes miss you, "
              "and every attack in a fight makes the next one stronger",
    METABOLISM: "hunger takes longer to wear you down",
    TOUGH_SKIN: "+1 armor",
    HEALTHY: "+2 heal",
    MINDFUL: "time passes more slowly",
}
# The inventory panel's version (narrow): "Name: effect" when it fits, else the name.
SHORT_EFFECTS = {MARTIAL_ARTIST: "+2 attack", RECKLESS: "can't block, dodges",
                 METABOLISM: "slower hunger", TOUGH_SKIN: "+1 armor", HEALTHY: "+2 heal",
                 MINDFUL: "slower clock"}
SHORT_NAMES = {MARTIAL_ARTIST: "Martial", RECKLESS: "Reckless", METABOLISM: "Metabolism",
               TOUGH_SKIN: "Tough", HEALTHY: "Healthy", MINDFUL: "Mindful"}

UNARMED_EXEMPT = ("fox", "wolf")      # Martial artist doesn't count these
RECKLESS_FIGHTS = 3
RECKLESS_DODGE = 0.25
HEALTHY_HEALS = 15
METABOLISM_GOAL = 7


def unlock_text(name: str) -> str:
    return f"Perk unlocked: {name}! ({EFFECTS[name]})"


def unlock(state: GameState, name: str) -> bool:
    """Give a perk (once). The announcement waits in state.perk_news until a screen
    shows it. True if it was new."""
    if name in state.perks:
        return False
    state.perks.add(name)
    state.perk_news.append(unlock_text(name))
    return True


def take_news(state: GameState) -> list[str]:
    """The unlock lines not yet shown, and forget them."""
    news, state.perk_news = list(state.perk_news), []
    return news


def with_news(state: GameState, message: str) -> str:
    """`message` with any unannounced unlocks added on lines of their own."""
    news = take_news(state)
    if not news:
        return message
    return "\n".join(([message] if message else []) + news)


def announce(ui, state: GameState) -> None:
    """Show unannounced unlocks in a notice (between actions, after a rest...)."""
    news = take_news(state)
    if news:
        ui.notice("\n".join(news))


def tell_story(ui, state: GameState) -> None:
    """Show unannounced unlocks as story lines (game.flow, when a life ends). No time
    passes while they show."""
    news = take_news(state)
    if not news:
        return
    paused = state.clock_paused
    state.clock_paused = True
    try:
        for line in news:
            ui.story(line, 2)
    finally:
        state.clock_paused = paused


def clear(state: GameState) -> None:
    """The Insanity ending: every perk is lost."""
    state.perks.clear()
    state.perk_news.clear()


# ---- checks, called by the game where things happen ------------------------------------
def on_fight_won(state: GameState, enemy: str) -> None:
    if state.weapon is None and enemy not in UNARMED_EXEMPT:
        unlock(state, MARTIAL_ARTIST)


def on_fight_over(state: GameState) -> None:
    """Every fight's end, however it ended (also when the day ends mid-fight)."""
    state.rage = 0
    if state.life_combats >= RECKLESS_FIGHTS and not state.life_blocked:
        unlock(state, RECKLESS)


def on_heal(state: GameState) -> None:
    state.life_heals += 1
    _check_healthy(state)


def on_rest(state: GameState) -> None:
    state.life_rested = True
    _check_healthy(state)


def _check_healthy(state: GameState) -> None:
    if state.life_heals >= HEALTHY_HEALS and state.life_rested:
        unlock(state, HEALTHY)


def on_armor(state: GameState, armor_name: str | None) -> None:
    if armor_name == "Shell Armor":
        unlock(state, TOUGH_SKIN)


def on_life_end(state: GameState) -> None:
    """A life ended (a death, the midnight reset or an ending)."""
    if state.life_low_hunger and not state.life_hunger_relapse:
        unlock(state, METABOLISM)
