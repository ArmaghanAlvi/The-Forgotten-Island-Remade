"""GameState: everything that used to be a global variable in the 2022 main.py.

Step 5 (T11): the day is a clock of game minutes (6:00 AM to 12:00 AM), hunger grows with
time and caps the player's HP, and sanity (20 down to 0) replaces insanity.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, fields

AUTO_SPEED = 0.62
# Auto mode (T9): the wait after a story line grows with its length, keeps the authored
# dramatic pauses (delay * AUTO_SPEED) when those are longer, and never passes the cap.
AUTO_BASE_WAIT = 0.9
AUTO_PER_CHAR = 0.045
AUTO_MAX_WAIT = 8.0
LOOP_DATE = "3/14/22"          # the date on the watch, shown by day_reset after the first loop
MAX_HP = 20
MATERIAL_NAMES = ("sticks", "stone", "vines", "turtle_shell", "hide", "bone")

# ---- time (T11) -----------------------------------------------------------------------
DAY_START_HOUR = 6             # minute 0 is 6:00 AM
DAY_MINUTES = 1080             # 12:00 AM: the day resets
MINUTES_PER_HUNGER = 120       # +1 hunger for every 2 game hours, from any source

# ---- hunger (T11) ---------------------------------------------------------------------
HUNGER_START = 12              # every day starts Hungry
STARVED = 20                   # hunger 20 is death
HUNGRY_CAP = 17                # HP cap while Hungry (85%)
STARVING_CAP = 14              # HP cap while Starving (70%)

# ---- sanity (T11) ---------------------------------------------------------------------
SANITY_MAX = 20
DEATH_SANITY_COST = 4          # every death: combat, story deaths, starvation
RESET_SANITY_COST = 3          # the midnight day reset
SANITY_LEVELS = ("Sane", "Fraying", "Unstable", "Fractured", "Gone")

# ---- perks (Extended) -----------------------------------------------------------------
# Perks last through deaths, day resets and the Escape / New Beginnings endings; only the
# Insanity ending takes them away. game.perks has the rules for earning them.
MARTIAL_ARTIST = "Martial artist"
RECKLESS = "Reckless"
METABOLISM = "Improved metabolism"
TOUGH_SKIN = "Tough skin"
HEALTHY = "Healthy"
MINDFUL = "Mindful"
PERK_ORDER = (MARTIAL_ARTIST, RECKLESS, METABOLISM, TOUGH_SKIN, HEALTHY, MINDFUL)
MARTIAL_ATTACK = 2             # Martial artist: +2 attack
TOUGH_ARMOR = 1                # Tough skin: +1 armor
HEALTHY_HEAL = 2               # Healthy: +2 combat heal
# Improved metabolism: 0-6 Full, 7-12 Satiated, 13-17 Hungry, 18-21 Starving, 22 death
# (the normal thresholds are 0-4, 5-9, 10-14, 15-19, 20).
HUNGER_BANDS = (5, 10, 15, 20)            # Satiated, Hungry, Starving, death from here
METABOLISM_BANDS = (7, 13, 18, 22)


class TimeUp(Exception):
    """The day ended in the middle of something: reason is "midnight" or "starved".
    Raised by the game (story time, running, rest) and by TerminalUI (the live clock);
    game.flow catches it anywhere in a day."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def health_word(hp: float) -> str:
    if hp >= 15:
        return "Healthy"
    elif hp >= 10:
        return "Moderate"
    elif hp > 5:
        return "Unhealthy"
    return "Dying"


def hunger_bands(metabolism: bool = False) -> tuple[int, int, int, int]:
    """Where Satiated, Hungry, Starving and death (starved) start."""
    return METABOLISM_BANDS if metabolism else HUNGER_BANDS


def starve_limit(metabolism: bool = False) -> int:
    """The hunger that is death: 20, or 22 with Improved metabolism."""
    return hunger_bands(metabolism)[3]


def hunger_word(hunger: int, metabolism: bool = False) -> str:
    """0-4 Full, 5-9 Satiated, 10-14 Hungry, 15 and up Starving (20 is death).
    With Improved metabolism: 0-6, 7-12, 13-17, 18 and up (22 is death)."""
    satiated, hungry, starving, _dead = hunger_bands(metabolism)
    if hunger >= starving:
        return "Starving"
    elif hunger >= hungry:
        return "Hungry"
    elif hunger >= satiated:
        return "Satiated"
    return "Full"


def hp_cap(hunger: int, metabolism: bool = False) -> int:
    """The HP maximum for this hunger: 20, 17 while Hungry, 14 while Starving."""
    word = hunger_word(hunger, metabolism)
    if word == "Starving":
        return STARVING_CAP
    if word == "Hungry":
        return HUNGRY_CAP
    return MAX_HP


def cap_reason(hunger: int, metabolism: bool = False) -> str | None:
    """"Hungry" or "Starving" while hunger lowers the HP cap, otherwise None."""
    word = hunger_word(hunger, metabolism)
    return word if word in ("Hungry", "Starving") else None


def sanity_word(sanity: int) -> str:
    """16-20 Sane, 11-15 Fraying, 6-10 Unstable, 1-5 Fractured, 0 or less Gone."""
    if sanity >= 16:
        return "Sane"
    elif sanity >= 11:
        return "Fraying"
    elif sanity >= 6:
        return "Unstable"
    elif sanity >= 1:
        return "Fractured"
    return "Gone"


def watch_text(minutes: int) -> str:
    """The watch for this many game minutes since 6:00 AM: 0 -> "6:00 AM", 83 -> "7:23 AM",
    1080 -> "12:00 AM"."""
    total = DAY_START_HOUR * 60 + max(0, int(minutes))
    hour = (total // 60) % 24
    suffix = "AM" if hour < 12 else "PM"
    return f"{hour % 12 or 12}:{total % 60:02d} {suffix}"


_ESCAPE = re.compile(r"\x1B(?:\[[0-?]*[ -/]*[@-~]|[@-Z\\-_])")


def strip_escapes(text: str) -> str:
    """`text` without ANSI escape codes (e.g. the italics in "You \x1B[3mremember\x1B[0m")."""
    return _ESCAPE.sub("", text)


def auto_wait(text: str, delay: float) -> float:
    """How long auto mode waits after a story line (UI_CONTRACT.md section 9).
    Manual mode doesn't use it."""
    visible = strip_escapes(text)
    return min(AUTO_MAX_WAIT, max(AUTO_BASE_WAIT + AUTO_PER_CHAR * len(visible), delay * AUTO_SPEED))


def _fresh_materials() -> dict[str, int]:
    return {name: 0 for name in MATERIAL_NAMES}


@dataclass
class GameState:
    # display
    text_mode: str = "auto"            # "auto" | "manual"

    # counters that survive a day restart
    death_count: int = 0
    restarts: int = 0
    day: int = 1
    sanity: int = SANITY_MAX
    endings: set[str] = field(default_factory=set)   # "escape" | "new_beginnings" | "insanity"
    # T9: the player died after failing the raft escape at the unfamiliar beach (Event 6a).
    # The next restart plays the raft memory, then clears this.
    raft_death: bool = False
    # Extended: how the last day ended ("death" | "starved" | "midnight"; "" before any),
    # set by game.flow. The first restart passages differ for starvation and midnight.
    last_end: str = ""
    # T11: glitch lines. Story lines since the last glitch, and the gap picked for the next
    # one (0: not picked yet) at the level it was picked for.
    glitch_count: int = 0
    glitch_gap: int = 0
    glitch_level: str = ""
    # Extended: perks earned (names from PERK_ORDER). Kept by new_day() and
    # reset_for_new_game(); game.flow clears them at the Insanity ending.
    perks: set[str] = field(default_factory=set)
    perk_news: list[str] = field(default_factory=list)   # unlocks not yet announced

    # what this life has done so far, for the perks (new_day() resets these)
    life_combats: int = 0              # fights started (Reckless)
    life_blocked: bool = False         # blocked in a fight (Reckless)
    life_heals: int = 0                # combat heals used (Healthy)
    life_rested: bool = False          # rested (Healthy)
    life_low_hunger: bool = False      # hunger has been 7 or less (Improved metabolism)
    life_hunger_relapse: bool = False  # ...and then 8 or more again
    rage: int = 0                      # Reckless: +1 attack per attack, this fight only

    # player stats
    hp: float = HUNGRY_CAP             # the day starts Hungry: 17/17
    weapon_dmg: float = 0.5
    armor: int = 0
    hunger: int = HUNGER_START

    # time and place
    minutes: int = 0                   # game minutes since 6:00 AM; 1080 is midnight
    hunger_minutes: int = 0            # minutes not yet turned into hunger (carried over)
    watch: str = "6:00 AM"             # watch_text(minutes), kept in step by advance_minutes
    clock_paused: bool = False         # set by game.flow during endings: no time passes
    setting: str = "beach"             # decides which enemies appear
    scene: str = "beach"               # key of art.scenes.SCENES

    # inventory
    weapon: str | None = None
    armor_name: str | None = None
    inventory: tuple[str, ...] = ("Wristwatch",)
    materials: dict[str, int] = field(default_factory=_fresh_materials)

    @property
    def ending_count(self) -> int:
        return len(self.endings)

    # ---- perks ------------------------------------------------------------------------
    def has_perk(self, name: str) -> bool:
        return name in self.perks

    def perk_list(self) -> tuple[str, ...]:
        """The perks earned, in PERK_ORDER."""
        return tuple(p for p in PERK_ORDER if p in self.perks)

    def attack_bonus(self) -> float:
        """Permanent attack from perks (Martial artist); Reckless's rage is not included."""
        return MARTIAL_ATTACK if self.has_perk(MARTIAL_ARTIST) else 0

    def armor_bonus(self) -> float:
        return TOUGH_ARMOR if self.has_perk(TOUGH_SKIN) else 0

    def heal_bonus(self) -> float:
        return HEALTHY_HEAL if self.has_perk(HEALTHY) else 0

    def _note_hunger(self) -> None:
        """Improved metabolism's tracking: hunger 7 or less, then 8 or more again."""
        if self.hunger <= METABOLISM_BANDS[0]:
            self.life_low_hunger = True
        elif self.life_low_hunger:
            self.life_hunger_relapse = True

    # ---- hunger and HP ----------------------------------------------------------------
    def metabolism(self) -> bool:
        return self.has_perk(METABOLISM)

    def hunger_word(self) -> str:
        return hunger_word(self.hunger, self.metabolism())

    def starve_limit(self) -> int:
        return starve_limit(self.metabolism())

    def hp_cap(self) -> int:
        return hp_cap(self.hunger, self.metabolism())

    def cap_reason(self) -> str | None:
        return cap_reason(self.hunger, self.metabolism())

    def starving(self) -> bool:
        return self.hunger_word() == "Starving"

    def clamp_hp(self) -> None:
        """HP above the current cap drops to the cap at once."""
        if self.hp > self.hp_cap():
            self.hp = self.hp_cap()

    def add_hunger(self, amount: int) -> bool:
        """Raise hunger (at most to 20, or 22 with Improved metabolism) and lower HP to the
        new cap. True when starved."""
        self.hunger = min(self.starve_limit(), self.hunger + amount)
        self._note_hunger()
        self.clamp_hp()
        return self.hunger >= self.starve_limit()

    def eat(self, amount: int) -> float:
        """Lower hunger (not below 0). When that raises the HP cap (Starving -> Hungry,
        Hungry -> Satiated), HP goes up by as much as the cap does: the HP that hunger took
        away comes back. Returns the HP gained."""
        old_cap = self.hp_cap()
        self.hunger = max(0, self.hunger - amount)
        self._note_hunger()
        gained = max(0, self.hp_cap() - old_cap)
        self.hp = min(self.hp_cap(), self.hp + gained)
        return gained

    # ---- the clock --------------------------------------------------------------------
    def advance_minutes(self, n: int) -> str | None:
        """Add `n` game minutes and the hunger that comes with them (+1 for every 120
        minutes, leftover minutes carried over). Returns "starved" when hunger reaches 20,
        "midnight" when the clock reaches 12:00 AM (minute 1080), otherwise None.
        Starvation wins if both happen at once. Does nothing while the clock is paused."""
        if self.clock_paused:
            return None
        n = max(0, int(n))
        self.minutes = min(DAY_MINUTES, self.minutes + n)
        self.watch = watch_text(self.minutes)
        self.hunger_minutes += n
        gained, self.hunger_minutes = divmod(self.hunger_minutes, MINUTES_PER_HUNGER)
        if gained:
            self.add_hunger(gained)
        if self.hunger >= self.starve_limit():
            return "starved"
        if self.minutes >= DAY_MINUTES:
            return "midnight"
        return None

    # ---- sanity -----------------------------------------------------------------------
    def sanity_level(self) -> str:
        """"Sane", "Fraying", "Unstable", "Fractured", or "Gone" at 0."""
        return sanity_word(self.sanity)

    def change_sanity(self, amount: int) -> None:
        """Add (or, negative, take away) sanity; never above 20."""
        self.sanity = min(SANITY_MAX, self.sanity + amount)

    # ---- snapshot ---------------------------------------------------------------------
    def snapshot(self) -> dict:
        return {
            "hp": self.hp,
            "max_hp": MAX_HP,
            "hp_cap": self.hp_cap(),
            "cap_reason": self.cap_reason(),
            "hunger": self.hunger,
            "sanity": self.sanity,
            "attack": self.weapon_dmg + self.attack_bonus(),
            "armor": self.armor + self.armor_bonus(),
            "weapon": self.weapon,
            "armor_name": self.armor_name,
            "items": tuple(self.inventory),
            "materials": {name: self.materials[name] for name in MATERIAL_NAMES},
            "watch": self.watch,
            "minutes": self.minutes,
            "day": self.day,
            "health_word": health_word(self.hp),
            "hunger_word": self.hunger_word(),
            "sanity_word": self.sanity_level(),
            "perks": self.perk_list(),
        }

    def new_day(self) -> None:
        """What dayRestart() reset: stats, time, place and inventory. Sanity is not touched
        here: game.flow takes the cost of each death or reset."""
        self.day = 1 + self.death_count + self.restarts
        self.weapon_dmg = 0.5
        self.armor = 0
        self.hunger = HUNGER_START
        self.hp = self.hp_cap()
        self.minutes = 0
        self.hunger_minutes = 0
        self.watch = watch_text(0)
        self.setting = "beach"
        self.scene = "beach"
        self.weapon = None
        self.armor_name = None
        self.inventory = ("Wristwatch",)
        self.materials = _fresh_materials()
        self.reset_life()

    def reset_life(self) -> None:
        """A new life: the perk trackers start over (the perks themselves stay)."""
        self.life_combats = 0
        self.life_blocked = False
        self.life_heals = 0
        self.life_rested = False
        self.life_low_hunger = False
        self.life_hunger_relapse = False
        self.rage = 0

    def set_clock(self, minutes: int) -> None:
        """Move the watch to `minutes` without the hunger that time would bring (the
        beach secret's quiet last hour). Never past 11:59 PM."""
        self.minutes = max(0, min(DAY_MINUTES - 1, int(minutes)))
        self.watch = watch_text(self.minutes)

    def reset_for_new_game(self) -> None:
        """"Play again": a clean state, keeping the text mode, the endings unlocked and the
        perks. Done in place, so the UI's reference to this object stays valid."""
        fresh = GameState(text_mode=self.text_mode, endings=set(self.endings),
                          perks=set(self.perks))
        for f in fields(self):
            setattr(self, f.name, getattr(fresh, f.name))
