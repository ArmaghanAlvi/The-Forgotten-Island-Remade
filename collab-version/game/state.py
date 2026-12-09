"""GameState: everything that used to be a global variable in the 2022 main.py."""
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
MATERIAL_NAMES = ("sticks", "stone", "vines", "turtle_shell")


def health_word(hp: float) -> str:
    if hp >= 15:
        return "Healthy"
    elif hp >= 10:
        return "Moderate"
    elif hp > 5:
        return "Unhealthy"
    return "Dying"


def hunger_word(hunger: int) -> str:
    if hunger >= 15:
        return "Starving"
    elif hunger >= 10:
        return "Hungry"
    elif hunger >= 5:
        return "Moderately Hungry"
    return "Full"


def insanity_word(insanity: int) -> str:
    if insanity >= 15:
        return "Near-Insane"
    elif insanity >= 10:
        return "Unstable"
    elif insanity >= 5:
        return "Relatively Sane"
    return "Sane"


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
    insanity: int = 0
    endings: set[str] = field(default_factory=set)   # "escape" | "new_beginnings" | "insanity"
    # T9: the player died after failing the raft escape at the unfamiliar beach (Event 6a).
    # The next restart plays the raft memory, then clears this.
    raft_death: bool = False

    # player stats
    hp: float = MAX_HP
    weapon_dmg: float = 0.5
    armor: int = 0
    hunger: int = 10

    # time and place
    hour: int = 0
    watch: str = "6:00 AM"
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

    def snapshot(self) -> dict:
        return {
            "hp": self.hp,
            "max_hp": MAX_HP,
            "hunger": self.hunger,
            "insanity": self.insanity,
            "attack": self.weapon_dmg,
            "armor": self.armor,
            "weapon": self.weapon,
            "armor_name": self.armor_name,
            "items": tuple(self.inventory),
            "materials": {name: self.materials[name] for name in MATERIAL_NAMES},
            "watch": self.watch,
            "day": self.day,
            "health_word": health_word(self.hp),
            "hunger_word": hunger_word(self.hunger),
            "insanity_word": insanity_word(self.insanity),
        }

    def new_day(self) -> None:
        """What dayRestart() reset: stats, time, place and inventory. Insanity goes up by 4."""
        self.day = 1 + self.death_count + self.restarts
        self.hp = MAX_HP
        self.weapon_dmg = 0.5
        self.armor = 0
        self.hunger = 10
        self.insanity += 4
        self.hour = 0
        self.watch = "6:00 AM"
        self.setting = "beach"
        self.scene = "beach"
        self.weapon = None
        self.armor_name = None
        self.inventory = ("Wristwatch",)
        self.materials = _fresh_materials()

    def reset_for_new_game(self) -> None:
        """"Play again": a clean state, keeping the text mode and the endings unlocked.
        Done in place, so the UI's reference to this object stays valid."""
        fresh = GameState(text_mode=self.text_mode, endings=set(self.endings))
        for f in fields(self):
            setattr(self, f.name, getattr(fresh, f.name))
