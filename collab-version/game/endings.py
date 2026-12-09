"""The three endings. Each returns the player's decision: "continue" | "quit" | "play_again"."""
from __future__ import annotations


def _art(block: str) -> str:
    return block.strip("\n")


INSANITY_ART = _art(r"""
  @@@  @@@  @@@   @@@@@@    @@@@@@   @@@  @@@  @@@  @@@@@@@  @@@ @@@
  @@@  @@@@ @@@  @@@@@@@   @@@@@@@@  @@@@ @@@  @@@  @@@@@@@  @@@ @@@
  @@!  @@!@!@@@  !@@       @@!  @@@  @@!@!@@@  @@!    @@!    @@! !@@
  !@!  !@!!@!@!  !@!       !@!  @!@  !@!!@!@!  !@!    !@!    !@! @!!
  !!@  @!@ !!@!  !!@@!!    @!@!@!@!  @!@ !!@!  !!@    @!!     !@!@!
  !!!  !@!  !!!   !!@!!!   !!!@!!!!  !@!  !!!  !!!    !!!      @!!!
  !!:  !!:  !!!       !:!  !!:  !!!  !!:  !!!  !!:    !!:      !!:
  :!:  :!:  !:!      !:!   :!:  !:!  :!:  !:!  :!:    :!:      :!:
   ::   ::   ::  :::: ::   ::   :::   ::   ::   ::     ::       ::
  :    ::    :   :: : :     :   : :  ::    :   :       :        :

  @@@@@@@@  @@@  @@@  @@@@@@@   @@@  @@@  @@@   @@@@@@@@
  @@@@@@@@  @@@@ @@@  @@@@@@@@  @@@  @@@@ @@@  @@@@@@@@@
  @@!       @@!@!@@@  @@!  @@@  @@!  @@!@!@@@  !@@
  !@!       !@!!@!@!  !@!  @!@  !@!  !@!!@!@!  !@!
  @!!!:!    @!@ !!@!  @!@  !@!  !!@  @!@ !!@!  !@! @!@!@
  !!!!!:    !@!  !!!  !@!  !!!  !!!  !@!  !!!  !!! !!@!!
  !!:       !!:  !!!  !!:  !!!  !!:  !!:  !!!  :!!   !!:
  :!:       :!:  !:!  :!:  !:!  :!:  :!:  !:!  :!:   !::
   :: ::::   ::   ::   :::: ::   ::   ::   ::   ::: ::::
  : :: ::   ::    :   :: :  :   :    ::    :    :: :: :
""")

ESCAPE_ART = _art(r"""
oooooooooooo
`888'     `8
 888          .oooo.o  .ooooo.   .oooo.   oo.ooooo.   .ooooo.
 888oooo8    d88(  "8 d88' `"Y8 `P  )88b   888' `88b d88' `88b
 888    "    `"Y88b.  888        .oP"888   888   888 888ooo888
 888       o o.  )88b 888   .o8 d8(  888   888   888 888    .o
o888ooooood8 8""888P' `Y8bod8P' `Y888""8o  888bod8P' `Y8bod8P'
                                           888
                                          o888o

oooooooooooo                   .o8   o8o
`888'     `8                  "888   `"'
 888         ooo. .oo.    .oooo888  oooo  ooo. .oo.    .oooooooo
 888oooo8    `888P"Y88b  d88' `888  `888  `888P"Y88b  888' `88b
 888    "     888   888  888   888   888   888   888  888   888
 888       o  888   888  888   888   888   888   888  `88bod8P'
o888ooooood8 o888o o888o `Y8bod88P" o888o o888o o888o `8oooooo.
                                                      d"     YD
                                                      "Y88888P'
""")

NEW_BEGINNINGS_ART = _art(r"""
 _        _______
( (    /|(  ____ \|\     /|
|  \  ( || (    \/| )   ( |
|   \ | || (__    | | _ | |
| (\ \) ||  __)   | |( )| |
| | \   || (      | || || |
| )  \  || (____/\| () () |
|/    )_)(_______/(_______)

 ______   _______  _______ _________ _        _       _________ _        _______  _______
(  ___ \ (  ____ \(  ____ \\__   __/( (    /|( (    /|\__   __/( (    /|(  ____ \(  ____ \
| (   ) )| (    \/| (    \/   ) (   |  \  ( ||  \  ( |   ) (   |  \  ( || (    \/| (    \/
| (__/ / | (__    | |         | |   |   \ | ||   \ | |   | |   |   \ | || |      | (_____
|  __ (  |  __)   | | ____    | |   | (\ \) || (\ \) |   | |   | (\ \) || | ____ (_____  )
| (  \ \ | (      | | \_  )   | |   | | \   || | \   |   | |   | | \   || | \_  )      ) |
| )___) )| (____/\| (___) |___) (___| )  \  || )  \  |___) (___| )  \  || (___) |/\____) |
|/ \___/ (_______/(_______)\_______/|/    )_)|/    )_)\_______/|/    )_)(_______)\_______)

 _______  _        ______  _________ _        _______
(  ____ \( (    /|(  __  \ \__   __/( (    /|(  ____ \
| (    \/|  \  ( || (  \  )   ) (   |  \  ( || (    \/
| (__    |   \ | || |   ) |   | |   |   \ | || |
|  __)   | (\ \) || |   | |   | |   | (\ \) || | ____
| (      | | \   || |   ) |   | |   | | \   || | \_  )
| (____/\| )  \  || (__/  )___) (___| )  \  || (___) |
(_______/|/    )_)(______/ \_______/|/    )_)(_______)
""")

GRID = _art(r"""
          +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
""")

ENDING_NAMES = ("escape", "new_beginnings", "insanity")
ENDING_GAP = "\n" * 8          # drawn after an ending's banner, before the next text (T9)

# Insanity ending curve (UI_CONTRACT.md section 9)
INSANITY_LINES = 100
INSANITY_START_DELAY = 3.0
INSANITY_FACTOR = 0.9
INSANITY_MIN_DELAY = 0.05


def insanity_delays() -> list[float]:
    """The wait after each "You don't know" line."""
    delays = []
    delay = INSANITY_START_DELAY
    for _ in range(INSANITY_LINES):
        delays.append(delay)
        delay = max(INSANITY_MIN_DELAY, delay * INSANITY_FACTOR)
    return delays


def run_ending(ui, state, name: str) -> str:
    """Escape and New Beginnings tell their story with the art still showing and switch to
    ending mode right before the unlock screen; Insanity is in ending mode from the start."""
    if name == "escape":
        return _escape(ui, state)
    if name == "new_beginnings":
        return _new_beginnings(ui, state)
    return _insanity(ui, state)


def _unlock(ui, state, name: str) -> None:
    state.endings.add(name)       # each ending is counted once
    ui.log("You have unlocked " + str(state.ending_count) + "/3 endings!")


def _all_endings_choice(ui) -> str:
    ui.log("You have unlocked all of the endings!")
    choice = ui.choose("Do you want to quit or play again?", ["Quit", "Play again"])
    return "play_again" if choice == "Play again" else "quit"


def _continue_choice(ui, state) -> str:
    choice = ui.choose("Do you want to quit or continue?", ["Quit", "Continue"])
    if choice == "Continue":
        ui.story("You brace yourself for what's about to happen.", 3)
        state.insanity = 0
        return "continue"
    return "quit"


def _unlock_screen(ui, header: str, art: str) -> None:
    """The ending's banner on a cleared, full-width story pane, then the gap."""
    ui.clear_story()
    ui.log(header)
    ui.banner(art)
    ui.banner(ENDING_GAP)


def _insanity(ui, state) -> str:
    ui.ending_mode(True)                 # no art at all in this ending
    t = ui.timed_line
    t("You wake up on the sand your head spinning.", 2.5)
    t("Where were you again?", 2.5)
    t("You see sand and an ocean from your position on the ground.", 2.5)
    t("Ah yes, you were on an island.", 2.5)
    t("And for some reason the day was restarting.", 3)
    t("Did it really matter?", 3)
    t("Did anything matter?", 4)
    t("You lay there, confused.", 4)
    t("What were you thinking about again?", INSANITY_START_DELAY)
    for delay in insanity_delays():
        t("You don't know", delay)
    ui.clear_story()
    ui.banner(GRID)
    t("", 0.2)
    _unlock_screen(ui, "You unlocked the:", INSANITY_ART)

    state.endings.add("insanity")
    t("You have unlocked " + str(state.ending_count) + "/3 endings!", 3)
    if state.ending_count < 3:
        s = ui.story
        s("A small corner of your mind that is still intact registers that you have been given a choice.", 3)
        s("From whom, you don't know.", 3)
        s("You need to choose to either let yourself spiral down into oblivion", 3)
        s("Or piece yourself back together and re-enter the loop", 3)
        s("You realize that things didn't have to go the way they did", 3)
        s("You could have broken the loop. You just need to take a different approach.", 3)
        return _continue_choice(ui, state)
    return _all_endings_choice(ui)


def _escape(ui, state) -> str:
    s = ui.story
    ui.set_scene("ocean")
    s("You drift in the ocean for a while.", 3)
    if state.day > 1:
        s("You wonder why the day hasn't restarted yet.", 3)
        s("Then you decide that you don't care, and that you're just happy to be out of the loop.", 3)
    s("Eventually, a medium sized ship, probably a fishing vessel, comes into view.", 3)
    s("You stand up, yell, and wave your arms, moving as much as your makeshift raft allows you to without breaking.", 3)
    s("The ship turns towards you, comes closer, and picks you up.", 3)
    s("The kind crew brings you on board and gives you food, water, and a place to rest.", 3)
    ui.dots(3)
    ui.set_scene("hospital")
    s("When you wake up, you are in a hospital bed, with people standing all around you.", 3)
    s("You stare at them blankly, before you feel a sharp pain in your head as your memories flood back.", 3)
    s("Your eyes fill with tears as you recognise your family", 3)
    s("You are home.", 3)

    ui.ending_mode(True)
    _unlock_screen(ui, "You have unlocked the:", ESCAPE_ART)
    _unlock(ui, state, "escape")

    if state.ending_count < 3:
        s("However, in a small corner of your mind, something gives you a choice.", 3)
        s("You don't know what it is, but you know it's real.", 3)
        s("It tells you that things could have gone differently if you had taken a different approach.", 3)
        s("It gives you the choice to either throw yourself back into the loop, or stay here, in relative safety.", 3)
        s("You don't know if it would be worth it to go back, but you need to make a choice.", 3)
        return _continue_choice(ui, state)
    return _all_endings_choice(ui)


def _new_beginnings(ui, state) -> str:
    s = ui.story
    ui.set_scene("village")
    s("You live the rest of your life on the island.", 3)
    s("You learn their language, customs, traditions, etc.", 3)
    s("You live out your life, getting married and watching your children, your grandchildren, and their children grow up.", 3)
    s("When you die, your only regret is that you never learned about your past.", 3)

    ui.ending_mode(True)
    _unlock_screen(ui, "You unlocked the:", NEW_BEGINNINGS_ART)
    _unlock(ui, state, "new_beginnings")

    if state.ending_count < 3:
        s("As you lay on your deathbed, something in a small corner of your mind, gives you a choice.", 3)
        s("You don't know what it is, but you know it's real.", 3)
        s("It tells you that things could have gone differently if you had taken a different approach.", 3)
        s("Perhaps you could have regained your memory...", 3)
        s("It gives you the choice to either throw yourself back into the loop, or stay here, dying peacefully.", 3)
        s("You don't know if it would be worth it to go back, but you need to make a choice.", 3)
        return _continue_choice(ui, state)
    return _all_endings_choice(ui)
