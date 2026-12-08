"""
-----------------------------------------------------------------------------
                   Setting up modules and global variables
-----------------------------------------------------------------------------
"""
import random
import time
from threading import Timer
import os
import sys
import json
import shutil
import textwrap

#Player stats
deathCount = 0
day = 1
restarts = 0
hp = 20
weaponDMG = 0.5
armor = 0
hunger = 10
insanityLevel = 0
health = "Healthy"
hungerStatus = "Moderately Hungry"
insanityStatus = "Sane"


#Timekeeping and Events
hour = 0
tHour = "6:00 AM"
setting = "beach"

#Endings (a set of keys from ENDING_NAMES, remembered between sessions when possible)
unlockedEndings = set()

#Player Inventory
weapon = None
invArmor = None
inventory = ("Wristwatch",)
sticks = 0
stone = 0
vines = 0
turtleShell = 0

textDisplay = "auto"

#Whether the status line is shown at the top of the screen
hudOn = False

#Clues from the journal that the player has discovered (kept across loops)
knownClues = set()

#Warnings already given today (so each one only appears once)
warned = set()

#Whether the last day ended in starvation
starved = False

#Things you can discover during a loop
metOldMan = False
sawCaveMap = False
visitedGrove = False

"""
-----------------------------------------------------------------------------
                              Title Screen 
-----------------------------------------------------------------------------
"""
TITLE_ART = r"""
_________          _______
\__   __/|\     /|(  ____ \
   ) (   | )   ( || (    \/
   | |   | (___) || (__
   | |   |  ___  ||  __)
   | |   | (   ) || (
   | |   | )   ( || (____/\
   )_(   |/     \|(_______/

 _______  _______  _______  _______  _______ __________________ _______  _
(  ____ \(  ___  )(  ____ )(  ____ \(  ___  )\__   __/\__   __/(  ____ \( (    /|
| (    \/| (   ) || (    )|| (    \/| (   ) |   ) (      ) (   | (    \/|  \  ( |
| (__    | |   | || (____)|| |      | |   | |   | |      | |   | (__    |   \ | |
|  __)   | |   | ||     __)| | ____ | |   | |   | |      | |   |  __)   | (\ \) |
| (      | |   | || (\ (   | | \_  )| |   | |   | |      | |   | (      | | \   |
| )      | (___) || ) \ \__| (___) || (___) |   | |      | |   | (____/\| )  \  |
|/       (_______)|/   \__/(_______)(_______)   )_(      )_(   (_______/|/    )_)

_________ _______  _        _______  _        ______
\__   __/(  ____ \( \      (  ___  )( (    /|(  __  \
   ) (   | (    \/| (      | (   ) ||  \  ( || (  \  )
   | |   | (_____ | |      | (___) ||   \ | || |   ) |
   | |   (_____  )| |      |  ___  || (\ \) || |   | |
   | |         ) || |      | (   ) || | \   || |   ) |
___) (___/\____) || (____/\| )   ( || )  \  || (__/  )
\_______/\_______)(_______/|/     \||/    )_)(______/
"""

#A smaller title for terminals too narrow for the big one
COMPACT_TITLE_ART = r"""                      _____  _   _  _____
                     |_   _|| | | || ____|
                       | |  | |_| ||  _|
                       | |  |  _  || |___
                       |_|  |_| |_||_____|
 _____   ___   ____    ____   ___   _____  _____  _____  _   _
|  ___| / _ \ |  _ \  / ___| / _ \ |_   _||_   _|| ____|| \ | |
| |_   | | | || |_) || |  _ | | | |  | |    | |  |  _|  |  \| |
|  _|  | |_| ||  _ < | |_| || |_| |  | |    | |  | |___ | |\  |
|_|     \___/ |_| \_\ \____| \___/   |_|    |_|  |_____||_| \_|
           ___  ____   _         _     _   _  ____
          |_ _|/ ___| | |       / \   | \ | ||  _ \
           | | \___ \ | |      / _ \  |  \| || | | |
           | |  ___) || |___  / ___ \ | |\  || |_| |
          |___||____/ |_____|/_/   \_\|_| \_||____/"""

ENDING_NAMES = {"insanity": "Insanity Ending", "escape": "Escape Ending", "newBeginnings": "New Beginnings Ending", "fullCircle": "Full Circle Ending"}

def titleScreen():
  global textDisplay
  global hudOn
  hudOn = False
  control.clear()
  control.banner((TITLE_ART, COMPACT_TITLE_ART), BOLD + "T H E   F O R G O T T E N   I S L A N D" + RESET)

  print("\nYou wake up on an island with no memory of how you got there.\nYou need to survive. But remember, things aren't always as they seem...\n")

  line = "=" * min(78, control.width())
  print(line)
  print("""  How to play:
  You make choices depending on the given prompts during story events. However,
  there are a lot of other things you need to do to stay alive. You can gather
  resources and craft tools and weapons to help you. You can also fish and hunt
  for food. Make sure to check your status to check the state of your health.

  - Type the option you want. Short forms work too ("att" for attack).
  - If you are ever confused about the choices you are given, type "help" or "?"
  - Type "status", "inventory", or "journal" at any prompt to check on yourself.
  - Type "quit" at any prompt to leave the game.
  - Scenes you have already lived through replay faster (shown dimmed).

  Tip: Pay attention to everything. There are many ways to lose, and only a
  few to win.""")
  print(line)

  if unlockedEndings:
    print("\n" + CYAN + "Endings unlocked: " + str(len(unlockedEndings)) + "/" + str(len(ENDING_NAMES)) + RESET)
    for key in ENDING_NAMES:
      if key in unlockedEndings:
        print("  [x] " + ENDING_NAMES[key])
      else:
        print(DIM + "  [ ] ???" + RESET)
  print()

  #Offer to pick up a loop the player left in the middle of
  global savedProgress
  resume = False
  if savedProgress:
    print(CYAN + "You have a time loop in progress: Day " + str(1 + int(savedProgress.get("deathCount", 0)) + int(savedProgress.get("restarts", 0))) + "." + RESET)
    choice = control.safeInput("Do you want to continue it, or start a new game?", "continue", "new game")
    if choice == "continue":
      resume = True
    else:
      savedProgress = None
      saveEndings()
    print()

  textDisplay = control.safeInput("What mode do you want text display to be?\n  auto   - text appears on its own\n  fast   - like auto, but quicker\n  manual - press enter after each line", "auto", "fast", "manual")

  #Allows the player to start the game
  control.pause("\nHit enter to start the game.")
  return resume


"""
---------------------------------------------------------------------------------
                                Control Functions 
---------------------------------------------------------------------------------
"""
class QuitGame(Exception):
  #Raised when the player asks to quit from any prompt
  pass

#ANSI styling (disabled if NO_COLOR is set)
if os.environ.get("NO_COLOR"):
  DIM = ITALIC = BOLD = RED = GREEN = YELLOW = CYAN = RESET = ""
else:
  DIM = "\033[2m"
  ITALIC = "\033[3m"
  BOLD = "\033[1m"
  RED = "\033[31m"
  GREEN = "\033[32m"
  YELLOW = "\033[33m"
  CYAN = "\033[36m"
  RESET = "\033[0m"

#Lines of story the player has already lived through (they replay faster on later days)
seenLines = set()
lastLineSeen = False

#Endings are remembered between sessions if possible (the game folder may be read-only, so use the home folder)
SAVE_PATH = os.path.join(os.path.expanduser("~"), ".forgotten_island_endings.json")

#A loop in progress that can be resumed (loaded from the save file), or None
savedProgress = None
#Whether the current loop is safely in the save file
progressSaved = False

def loadEndings():
  #Loads unlocked endings and any loop in progress
  global unlockedEndings
  global savedProgress
  unlockedEndings = set()
  savedProgress = None
  try:
    with open(SAVE_PATH) as f:
      data = json.load(f)
    unlockedEndings = set(k for k in data.get("endings", []) if k in ENDING_NAMES)
  except Exception:
    return
  try:
    progress = data.get("progress")
    if isinstance(progress, dict):
      #Make sure the saved loop is usable before offering it
      int(progress.get("insanityLevel", 0))
      list(progress.get("knownClues", [])) + list(progress.get("seenLines", []))
      if int(progress.get("deathCount", 0)) + int(progress.get("restarts", 0)) > 0:
        savedProgress = progress
  except Exception:
    savedProgress = None

def saveEndings(withProgress=False):
  #Saves endings, and (at the start of each day) the loop in progress so it can be resumed later
  data = {"endings": sorted(unlockedEndings)}
  if withProgress:
    data["progress"] = {"day": day, "deathCount": deathCount, "restarts": restarts, "insanityLevel": insanityLevel,
                        "knownClues": sorted(knownClues), "sawCaveMap": sawCaveMap, "seenLines": sorted(seenLines)}
  global progressSaved
  try:
    with open(SAVE_PATH, "w") as f:
      json.dump(data, f)
    progressSaved = withProgress
  except Exception:
    progressSaved = False #Saving is a bonus; the game works fine without it

def resumeProgress():
  #Puts the player back at the start of the day they left off on
  global deathCount, restarts, day, insanityLevel, knownClues, sawCaveMap, seenLines, savedProgress
  p = savedProgress
  savedProgress = None
  deathCount = int(p.get("deathCount", 0))
  restarts = int(p.get("restarts", 0))
  day = 1 + deathCount + restarts
  insanityLevel = int(p.get("insanityLevel", 0))
  knownClues = set(k for k in p.get("knownClues", []) if k in journal.ENTRIES)
  sawCaveMap = bool(p.get("sawCaveMap", False))
  seenLines = set(p.get("seenLines", []))
  mechanics.resetDay()

class control:
  def clear():
    #Used to clear the console to improve playability (ANSI codes work without needing the 'clear' program)
    print("\033[2J\033[H", end="", flush=True)
    #While a day is being played, the status line stays at the top of the screen
    if hudOn:
      control.hud()
      print()

  def flush():
    #Throws away anything the player typed while text was printing, so it doesn't count as an answer
    try:
      import termios
      if sys.stdin.isatty():
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except Exception:
      pass

  def read(prompt=""):
    #A single place where all input goes through
    try:
      return input(prompt)
    except EOFError:
      raise QuitGame()

  def pause(string="Hit enter to continue"):
    control.flush()
    text = control.read(control.wrap(string.rstrip("\n")) + " ").strip().lower()
    if text in ("quit", "exit"):
      control.confirmQuit()

  def pauseOnce(key, string):
    #A dramatic pause that is skipped when replaying a scene you've already lived through
    if ("PAUSE:" + key) in seenLines:
      return
    seenLines.add("PAUSE:" + key)
    control.pause(string)

  def confirmQuit():
    answer = control.read("Are you sure you want to quit? Anything you've done since this morning will be lost. (y/n) ").strip().lower()
    if answer in ("y", "yes"):
      raise QuitGame()

  #Any number of valid choices can be given. Unique abbreviations are accepted ("att" -> "attack")
  def safeInput(string, *choices):
    choices = [c for c in choices if c is not None]
    control.flush()
    while True:
      safeString = control.read(control.wrap(string.rstrip("\n")) + "\n> ").strip().lower()
      safeString = " ".join(safeString.split())
      if safeString == "?" and "help" in choices:
        return "help"
      if safeString in choices:
        return safeString
      if safeString in ("quit", "exit"):
        control.confirmQuit()
        continue
      #Information commands work at any prompt during the day, without using anything up
      if hudOn and safeString in ("status", "inventory", "journal", "inv"):
        if safeString == "status":
          general.playerStatus()
        elif safeString == "journal":
          journal.show()
        else:
          general.invStatus()
        continue
      if safeString:
        matches = [c for c in choices if c.startswith(safeString)]
        #A short form like "h" means an action (heal, hunt), not "help"; "?" is the shortcut for help
        if len(matches) > 1 and "help" in matches:
          matches.remove("help")
        if len(matches) == 1:
          return matches[0]
        #"collect" and "collect resources" mean the same thing, so that isn't really ambiguous
        shortest = min(matches, key=len) if matches else None
        if matches and all(m.startswith(shortest) for m in matches):
          return shortest
        if len(matches) > 1:
          print(f"{YELLOW}Did you mean: {', '.join(matches)}?{RESET}\n")
          continue
      say(f"{YELLOW}Invalid input. Choose one of: {', '.join(choices)}{RESET}\n")

  def width():
    try:
      return shutil.get_terminal_size((80, 24)).columns
    except Exception:
      return 80

  def banner(arts, fallback):
    #Big ASCII art only if it fits in the terminal; otherwise a simple title so nothing wraps into a mess
    #arts can be one piece of art, or several from biggest to smallest
    if isinstance(arts, str):
      arts = (arts,)
    for art in arts:
      if max(len(l) for l in art.split("\n")) <= control.width():
        print(art)
        return
    plain = fallback.replace(BOLD, "").replace(RESET, "") if BOLD else fallback
    edge = "+" + "-" * (len(plain) + 6) + "+"
    print("\n  " + edge + "\n  |   " + fallback + "   |\n  " + edge + "\n")

  def formatTime(h):
    #hour 0 is 6:00 AM, the moment you wake up on the beach
    clock = (6 + h) % 24
    m = "AM" if clock < 12 else "PM"
    clock12 = clock % 12
    if clock12 == 0:
      clock12 = 12
    return str(clock12) + ":00 " + m

  def timeKeeping():
    global hour
    global tHour
    global hunger

    hour += 2
    hunger += 1
    tHour = control.formatTime(hour)
    if hour >= 24 or hunger >= 20:
      return

    #Warn the player as their body (and the day) begin to fail them; each warning fires once when its line is crossed
    for name in ("hunger15", "hunger18"):
      if hunger < int(name[-2:]):
        warned.discard(name) #Eating re-arms the hunger warnings
    if hunger >= 18 and "hunger18" not in warned:
      warned.update(("hunger15", "hunger18"))
      say(f"\n{RED}Your vision swims and your hands shake. If you don't eat, you won't last much longer.{RESET}")
    elif hunger >= 15 and "hunger15" not in warned:
      warned.add("hunger15")
      say(f"\n{YELLOW}Your stomach twists painfully. You need to eat soon.{RESET}")
    if hour >= 22 and "dawn" not in warned:
      warned.update(("midnight", "dawn"))
      say(f"\n{RED}The sky is beginning to lighten. Your watch ticks louder and louder in your ears.{RESET}")
    elif hour >= 18 and "midnight" not in warned:
      warned.add("midnight")
      say(f"\n{YELLOW}It's midnight. The second hand of your watch seems to stutter for a moment.{RESET}")
    control.hud()

  def passTime():
    #Advances the clock 2 hours; returns True if the day is over (the loop resets or you starved)
    control.timeKeeping()
    return hour >= 24 or hunger >= 20

  def hud():
    #A one-line summary of the player's state
    general.updateStatus()
    #Dangerous values stand out in color
    hpText = f"HP: {fmt(hp)}/20"
    if hp <= 6:
      hpText = RESET + RED + hpText + RESET + DIM
    hungerText = "Hunger: " + hungerStatus
    if hunger >= 15:
      hungerText = RESET + (RED if hunger >= 18 else YELLOW) + hungerText + RESET + DIM
    mindText = ""
    if insanityLevel >= 10:
      mindText = " | " + RESET + (RED if insanityLevel >= 15 else YELLOW) + "Mind: " + insanityStatus + RESET + DIM
    print(f"{DIM}[ Watch: {tHour} | {hpText} | {hungerText} | Day {day}{mindText} ]{RESET}")

  def wrap(string):
    #Breaks long lines at word boundaries so the terminal doesn't split words in half
    width = max(40, min(control.width(), 100) - 2)
    return "\n".join(textwrap.fill(part, width, replace_whitespace=False, drop_whitespace=True) if len(part) > width else part
                     for part in string.split("\n"))

  def storyLine(string, delay):
    global lastLineSeen
    key = string
    string = control.wrap(string)
    #Lines you've already lived through are shown dimmed and fast
    if key in seenLines:
      lastLineSeen = True
      print(DIM + string + RESET)
      time.sleep(0.15)
    else:
      lastLineSeen = False
      seenLines.add(key)
      if textDisplay == "auto":
        print(string)
        time.sleep(delay)
      elif textDisplay == "fast":
        print(string)
        time.sleep(delay * 0.45)
      else:
        #Keep "(ENTER)" on the same line as the text, even if the text starts or ends with blank lines
        body = string.strip("\n")
        if string.startswith("\n"):
          print()
        control.pause(body + DIM + " (ENTER)" + RESET)
        if string.endswith("\n"):
          print()
      control.whisper()

  def dots(n):
    #Dramatic pauses, shortened when replaying a familiar scene
    for i in range(n):
      print(".")
      time.sleep(0.2 if lastLineSeen or textDisplay == "fast" else 1)

  def whisper():
    #As the loops wear on your mind, the island starts talking back
    if not hudOn or insanityLevel < 8 or random.random() > (insanityLevel - 4) / 100:
      return
    whispers = ("...tick... tick... tick...", "You've been here before.", "Again. Again. Again.",
                "Why do you keep coming back?", "The watch is laughing at you.", "3/14/22. 3/14/22. 3/14/22.",
                "Is the sand warmer than last time?", "Someone is watching from the trees.")
    print("    " + ITALIC + DIM + random.choice(whispers) + RESET)
    time.sleep(0.8)

def say(text):
  #print() for prose: long lines are wrapped at word boundaries
  print(control.wrap(text))

def fmt(n):
  #Prints 4.0 as 4 but keeps 0.5 as 0.5
  return str(int(n)) if n == int(n) else str(n)

"""
--------------------------------------------------------------------------------
                    The Journal (what you've learned across loops)
--------------------------------------------------------------------------------
"""
class journal:
  ENTRIES = {
    "weapon": "The forest is full of predators. Craft a weapon before you go in.",
    "starve": "Hunger will kill you before the day is over. A spear lets you fish; a bow lets you hunt.",
    "runHunters": "Running from the hunting party gets you killed. They mistake you for an animal.",
    "fire": "Attack the tribe and they will burn you at the stake. Something sharp they might overlook could cut you free.",
    "fleeRight": "When fleeing the village, straight and left both end in death.",
    "ax": "To build a raft you need a Stone Ax... and the tribe takes the tools you carry.",
    "vines": "A raft's logs must be bound together. You'll need at least 4 vines.",
    "friendly": "The tribe is friendly if you talk to them. They even fed you.",
    "oldMan": "An old man in the village speaks English. He gives powerful gifts to those who wander the village.",
    "volcano": "A cave mural shows your watch burning. It must be thrown into the volcano.",
    "guardian": "A Guardian Beast protects the volcano. Ordinary weapons and armor won't be enough.",
    "guardianTactics": "The Guardian Beast warns you before its strongest blows. Block when it focuses, and heal before you're in real danger.",
    "map": "The cave map shows a path from the village's eastern edge to a grove of pale trees.",
    "grove": "The grove carving: 'Burn it again. Then come and find me. I kept the one thing the sea left me.'",
  }

  def add(key):
    if key not in knownClues:
      knownClues.add(key)
      print(CYAN + "(New journal entry. Type \"journal\" when choosing an action to read it.)" + RESET)

  def show():
    print("\n" + BOLD + "Journal" + RESET + DIM + " - things you've learned, even if the island forgets" + RESET)
    if not knownClues:
      print("  (Nothing yet. Every day you live through, or die in, will teach you something.)")
    for key, text in journal.ENTRIES.items():
      if key in knownClues:
        print(textwrap.fill(text, max(40, min(control.width(), 100) - 2), initial_indent="  - ", subsequent_indent="    "))
    print()

"""
--------------------------------------------------------------------------------
                              General Functions
--------------------------------------------------------------------------------
"""
class general:
  def updateStatus():
    global health
    global hungerStatus
    global insanityStatus

    #Judges the state of the player's health
    if hp >= 15:
      health = "Healthy"
    elif hp >= 10:
      health = "Moderate"
    elif hp > 5:
      health = "Unhealthy"
    else:
      health = "Dying"

    #Judges how hungry the player is
    if hunger >= 15:
      hungerStatus = "Starving"
    elif hunger >= 10:
      hungerStatus = "Hungry"
    elif hunger >= 5:
      hungerStatus = "Moderately Hungry"
    else:
      hungerStatus = "Full"

    #Judges the state of the player's insanity
    if insanityLevel >= 15:
      insanityStatus = "Near-Insane"
    elif insanityLevel >= 10:
      insanityStatus = "Unstable"
    elif insanityLevel >= 5:
      insanityStatus = "Relatively Sane"
    else:
      insanityStatus = "Sane"

  def playerStatus():
    general.updateStatus()

    #Prints a menu to check the player's status
    print("\n" + BOLD + "Status" + RESET)
    print("  Health: " + health)
    print("  Hunger: " + hungerStatus)
    print("  Insanity: " + insanityStatus)
    print("  HP: " + fmt(hp) + "/20")
    print("  Attack Damage: " + fmt(weaponDMG if weapon else 0.5))
    print("  Armor: " + fmt(armor))
    print("\n  Watch display: " + tHour + "   (Day " + str(day) + ")\n")

  def invStatus():
    print("\n" + BOLD + "Inventory" + RESET + "\n  Weapon: " + str(weapon) + "\n  Armor: " + str(invArmor) + "\n\n  Items:")

    #Prints all the items in the inventory
    for item in inventory:
      print("    " + item)

    print("\n  Materials:")
    counts = (("Sticks", sticks), ("Stone", stone), ("Vines", vines), ("Turtleshell shards", turtleShell))
    if not any(n for name, n in counts):
      print("    (none)")
    for name, n in counts:
      if n > 0:
        print("    " + name + ": " + str(n))
    print()

  def hasSpear():
    return weapon in ("Wooden Spear", "Stone Spear", "Bone Spear", "Magic Spear")

  def action():
    #Between events the player can choose to do one of 3 things: rest, hunt, manage resources (one action)
    #Checking status and inventory is free
    global hp
    while True:
      action = control.safeInput("What do you want to do?\nRest, hunt, or manage resources? " + DIM + "(free: status, inventory, journal)" + RESET, "check status", "status", "inventory", "journal", "rest", "hunt", "manage resources", "help")

      if action == "check status" or action == "status":
        general.playerStatus()
        continue

      elif action == "inventory":
        general.invStatus()
        continue

      elif action == "journal":
        journal.show()
        continue

      #If the user decides to rest
      elif action == "rest":
        say("You find a comfortable place to rest, sit down, lean back, and close your eyes.")
        time.sleep(2)

        #Doesn't allow the user to heal to an amount over 20
        gained = min(10, 20 - hp)
        hp += gained
        if gained > 0:
          print("You rested and gained " + fmt(gained) + " hp! (" + fmt(hp) + "/20)")
        else:
          say("You were already at full health, but the rest was nice.")
        break

      #If the user chooses to hunt
      elif action == "hunt":
        #You can only hunt if you have the weapons
        if not general.hasSpear() and "Bow" not in inventory:
          say("You don't have any hunting weapons. A spear lets you fish, and a bow lets you hunt.\n")
          continue
        else:
          mechanics.hunt()
          break

      #If the user chooses to manage resources
      elif action == "manage resources":
        mechanics.manageResources()
        break
      else:
        print("""
You now have to choose an action. These use up an action:
  rest   - Restore up to 10 HP (out of 20).
  hunt   - Hunt with a bow or fish with a spear. Food eases your hunger.
  manage resources - Gather materials and craft tools, weapons, and armor
           (you get 2 moves).

These are free and can be used as often as you like:
  status    - Your health, hunger, insanity, HP, attack, armor, and the time.
  inventory - What you are carrying.
  journal   - What you've learned on previous days. The island resets;
              your memory doesn't.
""")
        continue
"""
---------------------------------------------------------------------------------
                              Core Game Mechanics
---------------------------------------------------------------------------------
"""
class mechanics:
  """
                   ------------The Hunting Mechanic-------------
  """
  def hunt():
    global hunger
    global turtleShell

    canHunt = "Bow" in inventory
    canFish = general.hasSpear()

    #Only ask if the player actually has a choice
    if canHunt and canFish:
      choice = control.safeInput("Do you want to hunt (bow) or fish (spear)?", "hunt", "fish")
    elif canHunt:
      choice = "hunt"
    else:
      choice = "fish"

    #animal: (how much hunger it eases, seconds you have to react)
    if choice == "hunt":
      say("You find an area in the forest that seems like it would be good for hunting.\n")
      animals = {"deer": (3, 1.0), "rabbit": (1, 0.8), "duck": (2, 0.9), "boar": (4, 1.2)}
      hWeapon = "bow"
    else:
      say("You find a nearby stream that looks like it would be good for fishing.\n")
      animals = {"fish": (2, 1.0), "turtle": (2, 1.3)}
      hWeapon = "spear"
    ranimal = random.choice(list(animals))
    food, timeoutMax = animals[ranimal]

    #The delay before the user needs to react
    delay = random.uniform(2, 7)
    #Faster than this means the player pressed enter before the prompt appeared
    timeoutMin = 0.1

    #Prints which animal you found and waits one second
    print("You found a " + ranimal + ".\n")
    time.sleep(1)

    if hWeapon == "bow":
      say("You slowly draw back your bow. Hit enter to shoot " + BOLD + "only when prompted" + RESET + ". Wait for it...\n")
    else:
      say("You slowly raise your spear. Hit enter to throw " + BOLD + "only when prompted" + RESET + ". Wait for it...\n")
    control.flush()

    #Waits as long as the delay (pressing enter during this wait counts as acting too early)
    time.sleep(delay)

    #t prints a message if the player takes too long
    t = Timer(timeoutMax, print, ["\nToo slow! (hit enter)"])
    t.start()
    start = time.time()

    #prompts the user to shoot (not flushed, so early presses are caught)
    try:
      control.read(BOLD + YELLOW + (">>> SHOOT! <<<" if hWeapon == "bow" else ">>> THROW! <<<") + RESET + "\n")
    finally:
      #Ends the timer (even if the player quits here)
      t.cancel()
    reactionTime = time.time() - start

    #Checks if the player reacted fast enough and tell what the player gets out of the hunt
    if reactionTime < timeoutMin:
      print("You " + ("shot" if hWeapon == "bow" else "threw") + " too early!")
      print("The " + ranimal + " got away.")
      return
    if reactionTime > timeoutMax:
      say("You hesitated for " + str(round(reactionTime, 2)) + " seconds. The " + ranimal + " got away.")
      return

    print(GREEN + "You hit the " + ranimal + "! (" + str(round(reactionTime, 2)) + "s)" + RESET)
    if ranimal == "fish":
      food = random.randint(1, 3)
    say("You cook the " + ranimal + " over a small fire and eat it, easing your hunger.")
    hunger = max(0, hunger - food)
    if ranimal == "turtle":
      r = random.randint(2, 4)
      print("You also salvage " + str(r) + " turtleshell shards.")
      turtleShell += r

    #Tells the player how hungry they are
    general.updateStatus()
    print("You are: " + hungerStatus)

  """
              ------------The Resource Management Mechanic-------------
  """
  #name: (kind, sticks, stone, vines, shards, power)
  RECIPES = {
    "wooden spear": ("weapon", 4, 0, 0, 0, 2),
    "stone spear": ("weapon", 3, 3, 0, 0, 4),
    "stone dagger": ("weapon", 1, 1, 0, 0, 1),
    "stone knife": ("tool", 1, 1, 0, 0, 0),
    "stone ax": ("tool", 2, 2, 0, 0, 0),
    "bow": ("tool", 2, 0, 2, 0, 0),
    "shell armor": ("armor", 0, 0, 0, 8, 1),
  }

  def recipeCost(name):
    kind, st, sn, vn, sh, power = mechanics.RECIPES[name]
    parts = []
    for amount, label in ((st, "sticks"), (sn, "stone"), (vn, "vines"), (sh, "turtleshell shards")):
      if amount:
        parts.append(str(amount) + " " + (label.rstrip("s") if amount == 1 and label != "stone" else label))
    return " + ".join(parts)

  def canAfford(name):
    kind, st, sn, vn, sh, power = mechanics.RECIPES[name]
    return sticks >= st and stone >= sn and vines >= vn and turtleShell >= sh

  def isUseless(name):
    #Returns a reason why crafting this would be pointless, or None
    kind, st, sn, vn, sh, power = mechanics.RECIPES[name]
    title = name.title()
    if kind == "weapon" and weapon is not None and weaponDMG >= power:
      return "You already have an equal or better weapon (" + weapon + ")."
    if kind == "armor" and armor >= power:
      return "You already have equal or better armor (" + str(invArmor) + ")."
    if kind == "tool" and title in inventory:
      return "You already have a " + title + "."
    return None

  def craft():
    #Returns True if something was crafted, False if the player backed out
    global weapon, weaponDMG, armor, invArmor, inventory, sticks, stone, vines, turtleShell
    print("\nWhat do you want to craft?")
    for name, (kind, st, sn, vn, sh, power) in mechanics.RECIPES.items():
      label = name.title()
      if kind == "weapon":
        label += " (weapon, " + str(power) + " attack)"
      elif kind == "armor":
        label += " (armor, " + str(power) + " defense)"
      else:
        label += " (tool)"
      if mechanics.isUseless(name):
        mark = DIM + ("  [have]    " if kind == "tool" else "  [no gain] ")
      elif mechanics.canAfford(name):
        mark = GREEN + "  [ready]   "
      else:
        mark = "  [ ]       "
      print(mark + label.ljust(34) + " - " + mechanics.recipeCost(name) + RESET)
    print(ITALIC + "Note: You never know when a tool could come in handy..." + RESET)
    while True:
      craft = control.safeInput("Type the name of an item, or \"back\" to go back.", *mechanics.RECIPES, "back")
      if craft == "back":
        return False
      reason = mechanics.isUseless(craft)
      if reason:
        print(YELLOW + reason + RESET)
        continue
      if not mechanics.canAfford(craft):
        print(YELLOW + "You don't have sufficient materials. You need " + mechanics.recipeCost(craft) + "." + RESET)
        continue

      kind, st, sn, vn, sh, power = mechanics.RECIPES[craft]
      sticks -= st
      stone -= sn
      vines -= vn
      turtleShell -= sh
      title = craft.title()
      if kind == "weapon":
        weapon = title
        weaponDMG = power
      elif kind == "armor":
        invArmor = title
        armor = power
      else:
        inventory += (title,)
      print(GREEN + "You crafted a " + title + "!" + RESET)
      time.sleep(0.5)
      print(DIM + "-" + mechanics.recipeCost(craft).replace(" + ", "\n-") + RESET)
      return True

  def manageResources():
    global sticks, stone, vines

    #Print the player's inventory
    general.invStatus()

    #Allow the user to make 2 moves
    print("You can make 2 moves here.")
    moves = 0
    while moves < 2:
      choice = control.safeInput("\nMove " + str(moves + 1) + " of 2: Collect resources or craft? " + DIM + "(also: inventory, done)" + RESET, "collect resources", "collect", "craft", "inventory", "done", "help")
      if choice == "collect resources" or choice == "collect":
        print("\nYou can collect 2 materials (you can pick the same one twice)")
        for i in range(2):
          collect = control.safeInput("What " + ("do you want" if i == 0 else "else do you want") + " to collect? Sticks, stone, or vines?", "sticks", "stone", "vines")

          #Depending on what you collect, you get 2 of that resource
          if collect == "sticks":
            say("\nYou walk into the forest and gather a bundle of sticks that are littered on the ground.\n" + GREEN + " +2 sticks" + RESET)
            sticks += 2
          elif collect == "stone":
            say("\nYou look around and pick up a few different stones, some smooth, some jagged.\n" + GREEN + " +2 stone" + RESET)
            stone += 2
          else:
            say("\nYou walk into the forest and pull down some hanging vines. They seem fresh and could be used for binding.\n" + GREEN + " +2 vines" + RESET)
            vines += 2
        moves += 1
      elif choice == "craft":
        if mechanics.craft():
          moves += 1
      elif choice == "inventory":
        general.invStatus()
      elif choice == "done":
        print("You put your things away.")
        break
      else:
        print("""
You can make 2 moves here. Each move is one of:
  collect - Gather 2 bundles of materials (sticks, stone, or vines)
  craft   - Use your materials to make tools, weapons, and armor
"inventory" shows what you have and doesn't use a move. "done" leaves early.
""")

  """
                    ------------The Combat Mechanic-------------
  """
  #enemy: (hp, attack, armor, block, heal, focus)  - a 0 means the enemy can't do that action
  ENEMIES = {
    "fox": (5, 1, 0, 0, 0, 0),
    "wolf": (7, 1.5, 0, 0, 0, 0.5),
    "cougar": (12, 2, 0, 0, 0, 1),
    "bear": (16, 4, 0, 0, 1, 1),
    "tribesman": (15, 6, 2, 1, 0, 1),
    "goblin": (10, 2, 1, 1, 1, 1),
    "zombie": (12, 2, 0, 1, 3, 2),
    "beast": (16, 6, 0, 2, 2, 2),
    "armored zombie": (12, 5, 3, 1, 3, 2),
    "armored beast": (16, 7, 4, 3, 2, 2),
    "Guardian Beast": (55, 9, 1, 3, 4, 5),
  }

  #How each enemy attacks (picked at random each time, for variety)
  ATTACK_VERBS = {
    "fox": ("darts in and nips at your ankle", "snaps at your hand"),
    "wolf": ("lunges and sinks its teeth into your arm", "rakes you with its claws"),
    "cougar": ("pounces from the side", "swipes at you with a heavy paw"),
    "bear": ("rears up and brings its claws down on you", "slams into you like a falling tree"),
    "tribesman": ("thrusts his spear at you", "swings the butt of his spear into your ribs"),
    "goblin": ("stabs at you with a rusty blade", "cackles and slashes at your legs"),
    "zombie": ("claws at you with rotting fingers", "bites down on your shoulder"),
    "beast": ("gores you with its twisted horns", "tears at you with jagged teeth"),
    "armored zombie": ("smashes you with an armored fist", "lurches forward and claws at your face"),
    "armored beast": ("charges, its iron plates ringing", "crushes you beneath a spiked forelimb"),
    "Guardian Beast": ("breathes a wave of scorching heat over you", "brings a massive claw crashing down", "sweeps its burning tail across the rocks"),
  }

  def hpBar(current, maximum, width=20):
    filled = int(round(width * max(0, current) / maximum))
    color = GREEN if current > maximum / 2 else (YELLOW if current > maximum / 4 else RED)
    return color + "#" * filled + RESET + DIM + "-" * (width - filled) + RESET

  def combat():
    #Returns True if the player won or escaped, False if the player died
    global hp
    global weaponDMG
    global armor
    global weapon
    global invArmor
    global inventory
    global deathCount

    if weapon == None:
      weaponDMG = 0.5

    #The enemy depends on where you are
    if setting == "forest":
      rEnemy = random.choice(("fox", "wolf", "cougar", "bear"))
    elif setting == "tribe encounter":
      rEnemy = "tribesman"
    elif setting == "mysterious forest":
      rEnemy = random.choice(("goblin", "zombie", "beast", "armored zombie", "armored beast"))
    elif setting == "volcano":
      #Final boss
      rEnemy = "Guardian Beast"
    else:
      rEnemy = "fox"

    eHp, eAtk, eArmor, eBlockAmount, eHeal, eFocusAmount = mechanics.ENEMIES[rEnemy]
    initialHp = 20
    initialeHp = eHp
    eBlock = 0
    eFocus = 0
    block = 0
    focus = 0
    turn = 0

    cantRun = ("tribesman", "Guardian Beast")
    dropEnemies = ("goblin", "armored zombie", "armored beast")

    control.clear()
    article = "the" if rEnemy == "Guardian Beast" else ("an" if rEnemy[0] in "aeiou" else "a")
    print(BOLD + RED + "You encountered " + article + " " + rEnemy + "!" + RESET + "\n")
    print(DIM + f"(The {rEnemy}: {fmt(eHp)} hp, {fmt(eAtk)} attack" + (f", {fmt(eArmor)} armor" if eArmor else "") + ")" + RESET + "\n")
    if "TIP:combat" not in seenLines:
      seenLines.add("TIP:combat")
      say(CYAN + "Tip: Attack deals your weapon's damage. Block softens the next hit, heal restores hp, and focus powers up your next attack. Type \"?\" for details." + RESET + "\n")

    while True:
      #Shows how the fight is going
      w = len(rEnemy) + 2
      print("  " + "You:".ljust(w) + mechanics.hpBar(hp, initialHp) + f" {fmt(hp)}/{initialHp}")
      print("  " + (rEnemy[0].upper() + rEnemy[1:] + ":").ljust(w) + mechanics.hpBar(eHp, initialeHp) + f" {fmt(eHp)}/{initialeHp}\n")
      print("It's your turn")
      block = 0
      turn += 1
      #If the fight is going nowhere, suggest escaping (once per fight)
      if turn == 7 and eHp > initialeHp / 2 and rEnemy not in cantRun:
        say(CYAN + "(You're barely hurting the " + rEnemy + ". Running away might be the smarter choice.)" + RESET)

      while True:
        choice = control.safeInput("What do you want to do? \nAttack, block, heal, focus, or run?", "attack", "heal", "block", "focus", "run", "help")

        #Attack
        if choice == "attack":
          damage = weaponDMG + focus
          focus = 0
          defense = eBlock + eArmor
          if defense >= damage:
            print(f"The {rEnemy} blocked your attack!")
          else:
            eHp = max(0, eHp - (damage - defense))
            if defense == 0:
              say(f"You hit the {rEnemy} for {fmt(damage)} damage. It has {fmt(eHp)}/{initialeHp} hp left.\n")
            else:
              say(f"You hit the {rEnemy} for {fmt(damage - defense)} damage ({fmt(defense)} blocked). It has {fmt(eHp)}/{initialeHp} hp left.\n")

          #Makes you win if eHp is less than or equal to 0
          if eHp <= 0:
            print(GREEN + f"You defeated the {rEnemy}!" + RESET + "\n")
            time.sleep(1.5)
            #There is a 50% chance for an enemy with drops to actually drop their loot
            if rEnemy in dropEnemies and random.randint(1, 2) == 1:
              dropItem = None
              if rEnemy == "goblin":
                #Chooses if the goblin either drops a Steel Sword or a Shield; only works if you don't have a more powerful weapon and/or don't have a shield
                if random.randint(1, 2) == 1 and weaponDMG < 6:
                  dropItem = "Steel Sword"
                  weapon = "Steel Sword"
                  weaponDMG = 6
                elif "Shield" not in inventory:
                  dropItem = "Shield"
                  inventory += ("Shield",)
              #Armored Zombies can drop Chain Mail Armor if you don't already have more powerful armor
              elif rEnemy == "armored zombie" and armor < 2:
                dropItem = "Chain Mail Armor"
                invArmor = "Chain Mail Armor"
                armor = 2
              #Armored Beasts can drop Heavy Armor if you don't already have more powerful armor
              elif rEnemy == "armored beast" and armor < 4:
                dropItem = "Heavy Armor"
                invArmor = "Heavy Armor"
                armor = 4
              if dropItem:
                say(GREEN + f"You search the {rEnemy}'s dead body and find a {dropItem}." + RESET + "\n")

            control.pause()
            control.clear()
            return True
          break

        #Heal
        elif choice == "heal":
          if hp >= initialHp:
            print("You're already at full health.\n")
            continue
          heal = 5 if invArmor == "Magic Tunic" else 2
          printHeal = min(heal, initialHp - hp)
          hp += printHeal
          say(f"You take a moment to catch your breath. You recovered {fmt(printHeal)} hp and have {fmt(hp)}/{initialHp} hp.\n")
          break

        #Block
        elif choice == "block":
          block = 5 if "Shield" in inventory else 2
          print(f"You prepare to defend. (blocking {block} damage)\n")
          break

        #Focus
        elif choice == "focus":
          if focus > 0:
            #Focus doesn't stack, so don't let the player waste a turn
            print(f"You're already focused. Your next attack will deal +{focus} damage.\n")
            continue
          focus = 5 if weapon == "Magic Spear" else 2
          say(f"You focus on your breathing and gain +{focus} attack for your next attack.\n")
          break

        #Run
        elif choice == "run":
          if rEnemy in cantRun:
            say(f"\nThere's no escaping the {rEnemy}! You'll have to fight.\n")
            continue
          elif random.randint(1, 5) <= 2:
            #A failed escape wastes your turn
            say(f"\nYou try to run, but the {rEnemy} cuts you off!\n")
            break
          else:
            say(f"\nYou turn around and run until you can't hear anything following you.\nYou look around and can no longer see the {rEnemy}. You got away safely.")
            control.pause("\nHit enter to continue")
            control.clear()
            return True
        else:
          print("""
Attack - hit the enemy for your weapon's damage (0.5 with no weapon).
         The enemy's armor and blocking reduce it.
Block  - block 2 damage from the enemy's next attack (5 with a Shield)
Heal   - recover 2 hp (5 with a Magic Tunic)
Focus  - +2 damage on your next attack (+5 with a Magic Spear)
Run    - try to escape; it doesn't always work, and failing costs your turn
                """)

      #Moves on to enemy's turn
      time.sleep(0.8)
      print(f"It's the {rEnemy}'s turn.")
      time.sleep(0.8)
      eBlock = 0

      #The enemy picks randomly from what it is able to do
      options = ["attack"]
      if eHeal and eHp < initialeHp:
        options.append("heal")
      if eBlockAmount:
        options.append("block")
      if eFocusAmount and eFocus == 0:
        options.append("focus")
      eChoice = random.choice(options)

      #Enemy Attack
      if eChoice == "attack":
        damage = eAtk + eFocus
        eFocus = 0
        defense = block + armor
        verb = random.choice(mechanics.ATTACK_VERBS.get(rEnemy, ("attacks you",)))
        if defense >= damage:
          say(f"You blocked the {rEnemy}'s attack!\n")
        else:
          hp = max(0, hp - (damage - defense))
          if defense == 0:
            say(RED + f"The {rEnemy} {verb} for {fmt(damage)} damage." + RESET + f" You have {fmt(hp)}/{initialHp} hp left.\n")
          else:
            say(RED + f"The {rEnemy} {verb} for {fmt(damage - defense)} damage ({fmt(defense)} blocked)." + RESET + f" You have {fmt(hp)}/{initialHp} hp left.\n")

        #Makes you lose if your hp is less than or equal to 0
        if hp <= 0:
          print(RED + f"You lost to the {rEnemy}." + RESET)
          control.storyLine("Your legs give out beneath you and the world fades to black.", 2)
          if rEnemy == "Guardian Beast":
            journal.add("guardianTactics" if weapon == "Magic Spear" else "guardian")
          elif setting == "forest":
            journal.add("weapon")
          print(RED + BOLD + "\n   ~ You died ~" + RESET + DIM + "   (Day " + str(day) + ", " + tHour + ")\n" + RESET)
          control.pause()
          deathCount += 1
          control.clear()
          return False

      #Enemy Heal
      elif eChoice == "heal":
        printeHeal = min(eHeal, initialeHp - eHp)
        eHp += printeHeal
        say(f"The {rEnemy} recovered {fmt(printeHeal)} hp and has {fmt(eHp)}/{initialeHp} hp.\n")

      #Enemy Block
      elif eChoice == "block":
        eBlock = 2
        print(f"The {rEnemy} prepared to defend.\n")

      #Enemy Focus
      else:
        eFocus = eFocusAmount
        say(f"The {rEnemy} focused its senses and will deal +{fmt(eFocusAmount)} damage on its next attack.\n")

      time.sleep(0.6)
      print(DIM + "-" * 40 + RESET)

  """
           ------------The Day Restart / Time Loop Mechanic-------------
  """
  def resetDay():
    #Puts the player back on the beach at 6:00 AM with nothing but the watch
    global hp, weaponDMG, armor, hunger, health, hungerStatus, hour, tHour, setting
    global weapon, invArmor, inventory, sticks, stone, vines, turtleShell
    warned.clear()
    hp = 20
    weaponDMG = 0.5
    armor = 0
    hunger = 10
    health = "Healthy"
    hungerStatus = "Hungry"
    hour = 0
    tHour = "6:00 AM"
    setting = "beach"
    weapon = None
    invArmor = None
    inventory = ("Wristwatch",)
    sticks = 0
    stone = 0
    vines = 0
    turtleShell = 0

  def newGame():
    #Wipes everything except the endings you've unlocked
    global deathCount, restarts, day, insanityLevel, seenLines, metOldMan, sawCaveMap, visitedGrove, knownClues
    knownClues = set()
    deathCount = 0
    restarts = 0
    day = 1
    insanityLevel = 0
    seenLines = set()
    metOldMan = False
    sawCaveMap = False
    visitedGrove = False
    mechanics.resetDay()

  def dayRestart():
    #Returns False if the restart was interrupted by the insanity ending
    global day
    global insanityLevel
    global hudOn

    #Resetting Player stats
    day = 1 + deathCount + restarts
    insanityLevel += 4
    mechanics.resetDay()

    #Triggers the Insanity ending if the player's insanity level is too high
    if insanityLevel >= 20:
      endings.insanityEnding()
      return False

    hudOn = False
    control.clear()
    print(DIM + "~ Day " + str(day) + " ~" + RESET + "\n")
    time.sleep(1.5)

    #Prints a different story passage depending on how many deaths they've had
    if deathCount == 1 and restarts == 0:
      control.storyLine("Your eyes fly open and you get up with a startled cry.", 2)
      if starved:
        control.storyLine("You clutch your stomach, waiting for the hollow, dying weakness.", 2)
        control.storyLine("It doesn't come. You feel hungry, but no more than when you first woke up.", 3)
        control.storyLine("You should be dead. You " + ITALIC + "remember" + RESET + " dying.", 3)
      else:
        control.storyLine("You rip off your shirt and feel for your wounds.", 2)
        control.storyLine("They're gone. Vanished. Simply not there. It makes no sense.", 3)
        control.storyLine("You should be dead. You " + ITALIC + "remember" + RESET + " dying.", 3)
        control.storyLine("And yet there isn't even a scar.", 3)
      control.storyLine("You check your watch to see what time it is.", 3.5)
      control.storyLine("What you see in the small box that tells the date makes your heart stop.", 4)
      control.storyLine("It reads 3/14/22.", 4)
      control.dots(3)

    elif restarts == 1 and deathCount == 0:
      control.storyLine("You wake up lying on sand.", 2)
      control.storyLine("You weren't here seconds ago.", 2)
      control.storyLine("Your eyes widen as you realize that seconds ago, you were at a completely different location.", 2.5)
      control.storyLine("You get up and look around. This is where you woke up yesterday.", 2.5)
      control.storyLine("But when you check your watch, you realize that you didn't wake up on this beach yesterday.", 2.5)
      control.storyLine("You woke up here today. Your heart skips a beat as you look at your watch.", 4)
      control.storyLine("The small box on your watch reads 3/14/22.", 4)
      control.dots(3)

    else:
      rString = random.randint(1, 3)
      if rString == 3 and day >= 4:
        control.storyLine("You open your eyes, not surprised by what you see.", 2)
        control.storyLine("Sand.", 2)
        control.storyLine("You already know what your watch will read so you don't even bother checking.", 3)
      elif rString == 1:
        control.storyLine("You open your eyes and find yourself on the beach.", 2)
        control.storyLine("The same one as always. You already knew that that would happen.", 3)
        control.storyLine("The question is, how do you make it stop?", 3)
      else:
        control.storyLine("You slowly crack your eyes open, squinting against the glare of the Sun.", 2)
        control.storyLine("You expected this to happen.", 1.5)
        control.storyLine("You are on the beach again.", 1.5)
        control.storyLine("You check your watch, and the small box reads 3/14/22.", 3)
        control.storyLine("Of course it does.", 3)
      control.dots(3)

    #Remind the player that their knowledge survives the loop
    if knownClues:
      n = len(knownClues)
      say(CYAN + "\nThe island has reset, but you remember " + str(n) + (" lesson" if n == 1 else " lessons") + " from before. (Type \"journal\" when choosing an action.)" + RESET)

    #The loop is wearing on the player's mind
    general.updateStatus()
    if insanityLevel >= 12:
      print(RED + ITALIC + "\nYour thoughts feel thin and frayed, like a rope about to snap. You can't take many more of these days." + RESET + "\n")
    elif insanityLevel >= 8:
      print(YELLOW + ITALIC + "\nEach loop leaves you a little less sure of what is real." + RESET + "\n")
    time.sleep(1)

    #Remember where the player is, in case they leave and come back
    saveEndings(withProgress=True)
    return True



"""
---------------------------------------------------------------------------------
                                  Story Functions
---------------------------------------------------------------------------------
"""
class story:
  def die(clue=None):
    #Ends the day with a death, and remembers what killed you
    global deathCount
    print(RED + BOLD + "\n   ~ You died ~" + RESET + DIM + "   (Day " + str(day) + ", " + tHour + ")\n" + RESET)
    if clue:
      journal.add(clue)
    control.pause()
    deathCount += 1

  
  def intro():    
    control.clear()
    control.storyLine("You wake up lying on sand. You get up and look around, not recognising your surroundings.", 3)
    control.storyLine("You seem to be on the beach of an island.", 3) 
    control.storyLine("There is a forest next to the beach, and on the other side is just ocean.", 3)
    control.storyLine("You look out to sea and strain your eyes, hoping to see something. A boat or ship maybe.", 0)
    control.dots(3)
    control.storyLine("Nothing.", 3)
    control.storyLine("You strain your memory, trying to remember how you got here.", 3)
    control.storyLine("And then you realize that you can't remember anything at all.", 3)
    control.storyLine("Not a single memory.", 4)
    control.storyLine("You take inventory of what you have, and realize that you don't have anything with you other than what you are wearing.", 3)
    control.storyLine("You have your clothes and an old brass, analog wristwatch.", 3)
    control.storyLine("You check the time.", 3)
    control.storyLine("It is 6:00 AM. A small box on the left side says the date. It reads 3/14/22", 5)

  def resumeWake():
    #Picking up a saved loop: back on the beach at the start of the day
    control.clear()
    print(DIM + "~ Day " + str(day) + " ~" + RESET + "\n")
    time.sleep(1)
    control.storyLine("You open your eyes. Sand, sea, and the steady tick of the watch on your wrist.", 2)
    control.storyLine("You check the small box on its face. 3/14/22. Of course it is.", 2)
    if knownClues:
      n = len(knownClues)
      say(CYAN + "\nYou remember " + str(n) + (" lesson" if n == 1 else " lessons") + " from before. (Type \"journal\" when choosing an action.)" + RESET)
    time.sleep(1)

  def beachcomb():
    #Lingering on the beach sometimes turns up something useful
    global sticks, vines, turtleShell
    r = random.randint(1, 4)
    if r == 1:
      say("Walking along the tideline, you find a tangle of driftwood. " + GREEN + "+2 sticks" + RESET)
      sticks += 2
    elif r == 2:
      say("A mat of tough seaweed has washed ashore. It will work as well as vines. " + GREEN + "+2 vines" + RESET)
      vines += 2
    elif r == 3:
      say("Among the rocks you find fragments of an old turtle shell. " + GREEN + "+2 turtleshell shards" + RESET)
      turtleShell += 2
    else:
      say("You walk the length of the beach, but find nothing except your own footprints. Were they there before?")

  def startStory():
    global hour
    global tHour
    global setting
    global deathCount
    global hudOn
    hudOn = True

    while True:
      #Event 1
      if day == 1:
        control.storyLine("A pang of hunger hits your stomach, and you feel like you haven't eaten for days.", 3)
        control.storyLine("You realize that if you want to survive, you need to start moving.", 3)
        control.storyLine("You need food and a way off of this island.", 3)
        control.storyLine("Food is definitely a priority. However, you don't recognise any plants here.", 3)
        control.storyLine("You need to hunt, but you don't have any hunting weapons.", 3)
        control.storyLine("Looks like you'll have to make some.", 4)
      else:
        #You've lived this morning before
        control.storyLine("The same pang of hunger hits your stomach, right on schedule.", 2)
        control.storyLine("Everything you made yesterday is gone. The sticks are back on the forest floor, the stones back on the beach.", 3)
        control.storyLine("But you remember how to make it all again. That has to count for something.", 3)
    
      print("\n\nYou can make 3 actions before moving on.")
      for i in range(3):
        print(CYAN + "\n-- Action " + str(i + 1) + " of 3 --" + RESET)
        general.action()
        time.sleep(0.5)
      print("\nYou have used your 3 actions.")
      control.pause("Hit enter to continue")
      if control.passTime(): return
  
      #Event 2
      control.clear()
      
      control.storyLine("As time passes, you realize that simply surviving isn't enough.", 3)
      control.storyLine("You need to figure out who you are, where you are, how you got here, and how to get back to civilization.", 3)
      control.storyLine("You should probably start by exploring.", 3)
  
      while True:
        choice = control.safeInput("Where do you want to go? \nThe beach or forest? " + DIM + "(staying on the beach gives you another action, but costs 2 hours)" + RESET, "beach", "forest")
        if choice == "beach":
          control.storyLine("\nYou decide to stay on the beach for a little longer.\n", 2)
          story.beachcomb()
          general.action()
          if control.passTime(): return
          
          control.storyLine("\nYou wonder if you should begin exploring.\n", 2)
        else:
          setting = "forest"
          break
      control.storyLine("\nYou decide to explore the forest to see if you can find anything useful.", 3)
      control.storyLine("As you walk between the trees, filtered sunlight occasionally breaking through the canopy and splashing onto your face, you hear the sounds of nature all around you.", 6)
      control.storyLine("You hear small animals skittering through the undergrowth, and larger animals rustling through the forest.", 4)
      control.storyLine("It would probably be best to stay away from those.", 3)
      control.storyLine("You hear something crashing through the undergrowth.", 3)
      control.storyLine("Too late. Looks like one of those larger animals found you.", 3)
      x = mechanics.combat()
      if x == False:
        return
      if control.passTime(): return
  
      #Event 3
      control.clear()
      
      control.storyLine("\nYou look around and are met with unfamiliar surroundings.", 3)
      control.storyLine("\nThat fight had led you pretty far from the beach.", 3)
      control.storyLine("You can't even see it from between the trees anymore.", 3)
      control.storyLine("Nor can you feel the gentle breeze that blew from its direction.", 3)
      control.storyLine("You've lost your sense of direction, and need to choose a path to follow.", 3)
  
      while True:
        #The right way is random, but a careful listener can tell which it is
        correctChoice = random.choice(("left", "right"))
        sounds = ("the faint murmur of voices", "a thin column of smoke rising above the trees", "the distant thud of an axe on wood")
        control.storyLine(ITALIC + "Off to your " + correctChoice + ", you notice " + random.choice(sounds) + "." + RESET, 2)
        choice = control.safeInput("Which way do you want to go?\nLeft or right?", "left", "right")

        if choice == correctChoice:
          break
        else:
          control.storyLine("You turn to the " + choice + " and begin walking.", 3)
          x = mechanics.combat()
          if x == False:
            return
          control.storyLine("You are lost again and need to choose a direction to travel in.", 3)
          continue
      control.storyLine("You turn to the " + choice + " and begin walking.", 3)
      control.storyLine("You walk deeper and deeper into the forest, and have a feeling that you're not going towards the beach.", 3)
  
      control.storyLine("After a while, you decide to take a break, but you want to do something useful", 3)
  
      general.action()
      control.pause("Hit enter to continue")
      control.storyLine("\nAfterwards, you continue to walk", 3)
      control.storyLine("Eventually, you hear something rustling about 10 feet from your current location.", 3)
      control.storyLine("You hear voices coming from that direction. Human voices.", 3)
      control.storyLine("You crouch and look closer.", 3)
  
      choice = control.safeInput("Do you want to run or investigate?", "run", "investigate")
  
      if control.passTime(): return
      
      if choice == "run":
        control.storyLine("\nYou turn around and flee. It's better that you don't get involved.", 3)
        control.storyLine("However, your movement alerts the tribesmen, and thinking that you are an animal, they cast their spears and arrows in your direction.", 3)
        control.storyLine("You are hit in three spots and you fall to the ground.", 3)
        control.storyLine("You hear alarmed voices as the hunting party catches up to you, but your vision is already going black.", 3)
        story.die("runHunters")
        return
        
      else:
        control.storyLine("\nYou slowly creep towards the group of people. They are wearing tribal clothing and are carrying hunting equipment.", 3)
  
        choice = control.safeInput("What do you want to do?\nFight or talk?", "fight", "talk")
        break
        
    if choice == "fight":
      story.branch1()
    else:
      story.branch2()
      

  """
                          ------------Branch 1-------------
  """
  def branch1():
    global hour
    global tHour
    global setting
    global inventory
    global weapon
    global weaponDMG
    global invArmor
    global armor
    global setting
    global sticks
    global stone
    global vines
    global turtleShell
    global deathCount

    #Event 4a
    control.clear()

    while True:
      control.storyLine("You get up and approach the group quickly and aggressively, hoping to steal some of their weapons and supplies", 3)
      control.storyLine("However, you underestimated the group's size", 3)
      control.storyLine("It is a hunting party of around 7-8 people", 3)
      control.storyLine("You try attacking one now that you've already come this far, but someone hits you on the head with something blunt.", 3)
      control.storyLine("You black out immediately.", 3)
      control.dots(7)
  
      hour += 4
      setting = "village"
      control.storyLine("You wake up, tied to a wooden pole, your head pounding.", 3)
      control.storyLine("You are in a small village, with people in tribal clothing bustling about, doing their daily chores. Some cast you curious glances.", 3)
      control.storyLine("You look to the center of the camp. A group of tribesmen seem to be constructing a large fire.", 3)
      control.storyLine("You feel around and you realize that the tribespeople took your weapons and tools. Only the scraps of material stuffed in your pockets are left.", 3)

      if "Stone Knife" in inventory:
        inventory = ("Wristwatch", "Stone Knife")
        control.storyLine("However, they seem to have missed the small stone knife you made", 3)
        control.storyLine("You use your knife to cut yourself free, and you run towards the village entrance.", 3)
        control.storyLine("On the way, you grab a leather tunic and a bone spear", 3)
        weapon = "Bone Spear"
        weaponDMG = 3
        invArmor = "Leather Tunic"
        armor = 1
        
        control.storyLine("You make it out of the village, but you hear shouts and footsteps thundering behind you.", 3)
        setting = "forest"
        if control.passTime(): return
        
      else:
        control.storyLine("You struggle helplessly against your bonds trying to get out. If only you had a way to cut them.", 3 )
        control.storyLine("Eventually you feel the wooden pole being picked up.",3 )
        control.storyLine("Realizing what was about to happen, you struggle and kick, but it's no use.", 3)
        control.storyLine("The pole is hoisted up, and thrown into the fire, taking you along with it", 3)
        control.storyLine("You let out screams of agony as you watch your skin begin to burn and shrivel", 3)
        control.storyLine("This is the end for you. Here is where you die.", 3)
        control.storyLine("The pain overwhelms you and everything goes black", 3)
        story.die("fire")
        return
  
      #Event 5a
      time.sleep(1)
      control.clear()
      control.storyLine("As you run, you realize you need to lose the tribe, at least for a little while.", 3)
      choice = control.safeInput("Which way do you want to go?\nStraight, right, or left?", "straight", "right", "left")
      if choice == "straight":
        control.storyLine("The tribespeople know this forest better than you.", 3)
        control.storyLine("They chase you for a while, gaining on you slowly but surely.", 3)
        control.storyLine("Eventually one of them gets within throwing distance of you.", 3)
        control.storyLine("The tribesman draws back his hand and throws it straight at your back", 3)
        control.storyLine("It burrows itself into your body and you see a tip protruding from the right side of your chest", 3)
        control.storyLine("Seconds later another appears where your heart was supposed to be.", 3)
        control.storyLine("You fall to the ground, blood gurgling from your lips", 3)
        control.storyLine("You curse your idiocy as everything goes black", 3)
        story.die("fleeRight")
        return
      elif choice == "left":
        control.storyLine("You turn left and run straight into a tree.", 3)
        control.storyLine("So much for getting away.", 3)
        control.storyLine("Your head is spinning as you get up, and you wobble a few steps, trying to continue running.", 3)
        control.storyLine("However, the tribesmen had caught up to you while you had been dazed.", 3)
        control.storyLine("One of them threw their spear at your heart while the other shot an arrow at your neck.", 3)
        control.storyLine("You don't even know which one killed you first.", 3)
        story.die("fleeRight")
        return
      else:
        control.storyLine("You look back and see glimpses of the tribesmen through the trees.", 2.5)
        control.storyLine("You realize that they will soon outrun you, so while they are still far enough away that they can't see you properly, you throw yourself to the right.", 4)
        control.storyLine("You land in a patch of bushes, and half a minute later, you hear footsteps thunder past you.", 2.5)
        control.storyLine("You wait until you can no longer hear their footsteps",2)
        control.dots(3)
        control.storyLine("Once you can no longer hear your pursuer's footsteps, you keep running on your new path to the right.", 3)
        control.storyLine("You eventually end up on an unfamiliar beach", 3)
        setting = "beach"
        if control.passTime(): return
  
      #Event 6a
      control.storyLine("You have a little bit of time to make final preparations before you leave this island.", 3)
      general.action()
      control.pause()
  
      if "Stone Ax" in inventory: 
        control.storyLine("You need to find a way to get off of this island.", 3)
        control.storyLine("Suddenly, you have an idea.", 3)
        control.storyLine("You take your stone ax and begin chopping down some trees.", 3)  
        if vines >= 4:
          control.storyLine("You take your vines and use them to bind the logs together, making a raft.", 3)
          control.storyLine("Just as you begin to push off from the shore, the tribesmen catch up.", 3)
          control.storyLine("One of them shouts something in a different language, and they rush to shore and begin shooting arrows at you.", 3)
          control.storyLine("Thankfully, they miss, and soon, you are out of range.", 3)
          break
          
        else:
          control.storyLine("Your heart falters when you realize that you don't have anything to bind your logs with.", 3)
          control.storyLine("You look around wildly, trying to find some good vines, but then you hear a rustling in the trees.", 3)
          control.storyLine("The tribe had tracked you and caught up.", 3)
          control.storyLine("An arrow flies through the forest and fills your vision before everything goes black.", 3)
          story.die("vines")
          return
      else:
        control.storyLine("Your heart beats rapidly as you realize that you need to build a raft to get off of this island", 3)
        control.storyLine("After a few seconds, however, you realize that you don't have an ax.", 3)
        control.storyLine("You mentally kick yourself for not being better prepared", 3)
        control.storyLine("Then, you hear shouting coming through the trees.", 3)
        control.storyLine("The tribesmen had tracked you.", 3)
        control.storyLine("You try running, but a few seconds later, multiple spears and arrows pepper your back.", 3)
        control.storyLine("You fall to the ground, struggling for breath as your life's blood seeps into the sand.", 3)
        control.storyLine("You go still and everything goes black.", 3)
        story.die("ax")
        return
      
    endings.escapeEnding()
      
  """
                         ------------Branch 2-------------
  """
  def branch2():
    global hour
    global tHour
    global setting
    global inventory
    global weapon
    global weaponDMG
    global invArmor
    global armor
    global hunger
    global setting
    global sticks
    global stone
    global vines
    global turtleShell
    global deathCount
    global metOldMan
    global sawCaveMap
    global visitedGrove

    metOldMan = False
    visitedGrove = False
    control.clear()
    while True:
      #Event 4b
      control.storyLine("You approach cautiously, your hands in the air to show that you don't have anything with you.", 3)
      control.storyLine("The moment you appear in the clearing the hunting party was resting in, 4 bows are aimed at your chest", 3)
      control.storyLine("You speak slowly and carefully, saying that you mean no harm", 3)
      control.storyLine("They seem to get the message, and lower their bows.", 3)
  
      setting = "village"
      control.storyLine("They gather around you, and escort you all the way back to their village, bringing along the animals they hunted.", 3)

      control.dots(3)
      
      control.storyLine("You are taken straight to the village leader.", 3) 
      control.storyLine("He explains that he and a few of the elders had met an English-speaking man who had washed up on their island in the past.", 3)
      control.storyLine("He allows you to become part of the tribe, and introduces you to the rest of the village.", 3)
      control.storyLine("You are given a small hut to live in, which is fairly generous seeing that they had just met you.", 3)
      if hunger > 4:
        control.storyLine("The hunting party's catch is roasted over the fire, and the villagers insist you eat your fill.", 3)
        hunger = 3
        print(GREEN + "Your hunger is completely satisfied." + RESET)
        journal.add("friendly")
  
      if day == 1:
        control.storyLine("However, there is something not quite right about this island, and you want to explore to figure out what that thing is.", 3)
      else:
        control.storyLine("However, there is still the issue of the time loop. All of this will be reset by the end of the day.", 3)
        
      if control.passTime(): return
  
      #Event 5b
      choice = control.safeInput("\nWhere do you want to go? Explore the village, or head into the forest?", "village", "forest")
      
      if choice == "village":
        control.storyLine("You wander the village, looking for anything useful to help you.", 3)
        control.storyLine("You realize that this is your home now, and that you should try to help", 3)
        control.storyLine("As you prepare to leave to search for clues, an old man calls out to you, in English.", 3)
        control.storyLine("Could he be the man the leader spoke of, the one who washed up here all those years ago?", 3)
        control.storyLine("His English is perfect, with an accent you can almost place.", 3)
        control.storyLine("The man says that he can tell that you are about to do something to help this island and its people greatly, and that he wants to aid you.", 3)
        if "newBeginnings" in unlockedEndings or "fullCircle" in unlockedEndings:
          control.storyLine("For a strange moment, looking into his eyes feels like looking into a still pool of water.", 3)
        control.storyLine("He gives you a Magic Tunic (+5 armor, +5 heal) and a Magic Spear (+8 attack, +5 focus).", 3)
        weapon = "Magic Spear"
        weaponDMG = 8
        invArmor = "Magic Tunic"
        armor = 5
        metOldMan = True
        journal.add("oldMan")
        control.storyLine("As he hands them over, you notice a band of pale skin around his wrist, as if he wore a watch there for many, many years.", 3)
        control.dots(3)
        control.storyLine("You thank the old man and leave the village.", 3)
        if control.passTime(): return

      #If you saw the cave map on an earlier day, you know a path to the grove
      if sawCaveMap:
        choice = control.safeInput("\nYou remember the map from the cave wall. A path leaves the village's eastern edge...\nDo you follow it to the grove, or head into the forest?", "grove", "forest")
        if choice == "grove":
          story.grove()
          if control.passTime(): return

      control.storyLine("You travel through the forest for a while, and you notice that it is getting a little misty.", 3)
      control.storyLine("The trees begin looking old, black, and gnarled.", 3)
      setting = "mysterious forest"
      control.storyLine("Suddenly, something comes crashing through the forest.", 3)
      x = mechanics.combat()
      if x == False: 
        return
  
      if control.passTime(): return
  
      #Event 6b
      control.storyLine("Your fight brought you deeper into the forest.", 3)
      control.storyLine("You see a small cave entrance in a nearby rock face. There might be something useful in there.", 3)
  
      while True:
        choice = control.safeInput("\nWhere do you want to explore?\nThe cave or the forest?", "cave", "forest")
        if choice == "cave":
          break
        elif choice == "forest":
          control.storyLine("You decide to explore the forest a little more", 3)
          x = mechanics.combat()
          if x == False:
            return
          if control.passTime(): return
          control.storyLine("You wander in circles through the mist, and end up back in front of the cave.", 3)
        break

      control.storyLine("You look inside the cave, and find odd markings on the wall", 3)

      control.pauseOnce("cave1", "Inspect more closely (ENTER)")
      control.storyLine("The first markings show hunters chasing deer and boar through the trees. Ordinary enough.", 3)
      control.pauseOnce("cave2", "Inspect more closely (ENTER)")
      control.storyLine("The next shows a man stepping out of the sea onto the beach. He is drawn with something on his wrist.", 3)
      control.pauseOnce("cave3", "Inspect more closely (ENTER)")
      control.storyLine("Then a map: a path leaving the village's eastern edge, winding through the misty forest to a grove of pale trees.", 3)
      control.storyLine("You don't quite understand how this could help you, but you commit the path to memory.", 3)
      sawCaveMap = True
      journal.add("map")

      control.pauseOnce("cave4", "Inspect more closely (ENTER)")
      control.storyLine("\nAha! You found something different. There is a depiction of an analog wristwatch on fire. The watch looks vaguely familiar...", 3)
      control.storyLine("You look at the watch on your wrist. It is identical to the watch in the image on the wall.", 3)
      journal.add("volcano")
      control.storyLine("You know what you must do. You go outside and look over the trees", 3)
      control.storyLine("You see a tall volcano in the center of the island, and make your way towards it.", 3)
      control.storyLine("On the way, you decide to take a break, but you want to do something useful.\n", 3)

      general.action()

      control.pause("\nHit enter to continue")
      if control.passTime(): return
      control.clear()
      
      #Event 7b
      control.storyLine("Afterwards, you continue up the volcano.", 3)
  
      setting = "volcano"
      control.storyLine("Eventually, you reach the top and when you are about 20 feet from the lip of the volcano, you begin to take off the watch.", 3)
      control.storyLine("The moment you do so, you hear a loud roar boom through the forest, and a massive beast bounds out of the trees.", 3)
      control.storyLine("You need to fight it so that you can get the watch into the volcano", 3)
  
      x = mechanics.combat()
      if x == False:
        return
  
      control.storyLine("Your body dripping with blood, both the beast's and your own, you drop to your knees, exhausted.", 3)
      control.storyLine("You pick that wretched watch up from where you dropped it, and you toss it into the volcano. ", 3)
      control.storyLine("The second the watch touches the bubbling lava, it explodes into a blinding flash of light.", 3)
      control.storyLine("You let out a relieved sigh, and turn around to head back to the village.", 3)
      control.dots(3)
  
      #Event 8b
      control.storyLine("You arrive at the village, injured but alive.", 3)
      control.storyLine("The village healers tend to your wounds.", 3)
      if day > 1:
        control.storyLine("You wait for the end of the day, hoping that it worked.", 3)
        control.storyLine("Hoping that the day doesn't restart.", 3)
        control.storyLine("As you wait you fall asleep.", 3)
      else:
        control.storyLine("Your eyelids slowly droop down over your eyes, and you fall asleep.", 3)
  
      control.dots(3)
  
      control.storyLine("You wake up in the healer's house, covered in bandages.", 3)
      if day > 1:
        control.storyLine("You look at your hand and no longer see the watch.", 3)
        control.storyLine("It worked! The day didn't restart!", 3)
  
      #If you found the grove's message and met the old man, he comes to see you
      if visitedGrove and metOldMan:
        story.fullCircle()
        return

      control.storyLine("You lean back into the bed of furs and cloth, making yourself comfortable.", 3)
      control.storyLine("You fall asleep immediately, content.", 3)

      control.dots(5)
      break
    endings.newBeginningsEnding()
    
  """
                     ------------The Grove (from the cave map)-------------
  """
  def grove():
    global visitedGrove
    control.clear()
    control.storyLine("You slip out of the village's eastern edge and follow the path from the cave wall, counting the turns under your breath.", 3)
    control.storyLine("The mist thins, and you step into a silent grove ringed by pale, white-barked trees.", 3)
    control.storyLine("Even the insects are quiet here.", 2)
    control.storyLine("In the center stands one enormous tree. Something has been carved into its trunk, worn smooth by decades of rain.", 3)
    control.storyLine("Letters. English letters.", 3)
    control.pauseOnce("grove", "Read the carving (ENTER)")
    print()
    control.storyLine(BOLD + "   TO WHOEVER WEARS THE WATCH NEXT:" + RESET, 3)
    control.storyLine(BOLD + "   I THREW IT INTO THE MOUNTAIN'S FIRE, AND THE DAYS FINALLY MOVED ON." + RESET, 3.5)
    control.storyLine(BOLD + "   BUT MY PAST NEVER CAME BACK TO ME." + RESET, 3)
    control.storyLine(BOLD + "   BURN IT AGAIN. THEN COME AND FIND ME." + RESET, 3)
    control.storyLine(BOLD + "   I KEPT THE ONE THING THE SEA LEFT ME." + RESET, 3)
    print()
    control.storyLine("Below it, in a shakier hand, someone has added one more line:", 3)
    control.storyLine(ITALIC + "   I hope you're faster than I was." + RESET, 3.5)
    control.dots(3)
    control.storyLine("You run your fingers over the letters. The handwriting, even carved into wood, looks uncomfortably like your own.", 4)
    control.storyLine("Shaken, you leave the grove and push on into the forest.", 3)
    visitedGrove = True
    journal.add("grove")

  """
                     ------------Full Circle-------------
  """
  def fullCircle():
    control.storyLine("The door of the healer's hut creaks open. It's the old man who gave you the tunic and spear.", 3)
    control.storyLine("His eyes go straight to your bare wrist, and something in his face breaks open.", 3)
    control.storyLine("\"So it's done,\" he says quietly. \"Again.\"", 3)
    control.storyLine("He sits on the edge of your bed and pulls out a small leather pouch, its edges worn soft with handling.", 3)
    control.storyLine("\"The sea gave me two things when I washed up here. That watch, and this.\"", 3)
    control.storyLine("Inside is a water-stained photograph. A family on the porch of a white house, squinting into the sun.", 3.5)
    control.storyLine("\"I looked at it every day for fifty years,\" he says. \"I never once remembered who they were.\"", 3.5)
    control.pause("Look at the photograph (ENTER)")
    control.storyLine("You look.", 2)
    control.storyLine("And you remember.", 3)
    control.dots(3)
    control.storyLine("Your mother's laugh. The creak of that porch step. Your sister arguing over the last slice of birthday cake.", 4)
    control.storyLine("The fishing trip. The storm. Glancing at your new brass watch as the boat rolled over: 3/14/22.", 4)
    control.storyLine("Your name. You remember your name.", 3)
    control.storyLine("You look up at the old man with tears in your eyes, and see them mirrored in his.", 3)
    control.storyLine("\"Then you still have time,\" he whispers. \"I didn't.\"", 3)
    control.storyLine("\"The village built me a canoe, a long time ago. I was always too afraid to use it. Take it. Go home.\"", 3.5)
    control.dots(3)
    endings.fullCircleEnding()

"""
-----------------------------------------------------------------
                          Game Endings
-----------------------------------------------------------------
"""
GRID_ART = r"""+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+"""

INSANITY_ART = r"""@@@  @@@  @@@   @@@@@@    @@@@@@   @@@  @@@  @@@  @@@@@@@  @@@ @@@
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
: :: ::   ::    :   :: :  :   :    ::    :    :: :: :"""

ESCAPE_ART = r"""oooooooooooo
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
                                                      "Y88888P'"""

NEW_BEGINNINGS_ART = r""" _        _______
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
(_______/|/    )_)(______/ \_______/|/    )_)(_______)"""

FULL_CIRCLE_ART = r""" _____ _   _ _     _        ____ ___ ____   ____ _     _____
|  ___| | | | |   | |      / ___|_ _|  _ \ / ___| |   | ____|
| |_  | | | | |   | |     | |    | || |_) | |   | |   |  _|
|  _| | |_| | |___| |___  | |___ | ||  _ <| |___| |___| |___
|_|    \___/|_____|_____|  \____|___|_| \_\\____|_____|_____|"""

#Set by an ending to tell the main loop what the player chose: "continue", "quit" or "play again"
endingChoice = None

class endings:
  def unlock(key, art):
    #Shows the ending's banner and records it
    global hudOn
    global savedProgress
    hudOn = False
    control.clear()
    print("You unlocked the:\n")
    control.banner(art, BOLD + ENDING_NAMES[key].upper() + RESET)
    firstTime = key not in unlockedEndings
    unlockedEndings.add(key)
    savedProgress = None
    saveEndings()
    total = len(ENDING_NAMES)
    print("\n" + CYAN + "You have unlocked " + str(len(unlockedEndings)) + "/" + str(total) + " endings!" + RESET)
    if not firstTime:
      print(DIM + "(You had already found this one.)" + RESET)
    print(DIM + "It took you " + str(day) + (" day." if day == 1 else " days.") + RESET + "\n")
    time.sleep(2)

  def askContinue(lines):
    #Lets the player go back into the loop, or stop here
    global endingChoice
    global insanityLevel
    if len(unlockedEndings) < len(ENDING_NAMES):
      for line in lines:
        control.storyLine(line, 3)
      endings.hint()
      choice = control.safeInput("\nDo you want to quit or continue?", "quit", "continue")
      if choice == "continue":
        control.storyLine("You brace yourself for what's about to happen.", 3)
        insanityLevel = 0
      endingChoice = choice
    else:
      print(GREEN + BOLD + "You have unlocked all of the endings! Thank you for playing." + RESET)
      endingChoice = control.safeInput("\nDo you want to quit or play again?", "quit", "play again")

  def hint():
    #A gentle nudge towards an ending the player hasn't found yet
    if "escape" not in unlockedEndings:
      text = "Some people leave the island the hard way, on a raft. A raft needs logs... and something to bind them."
    elif "newBeginnings" not in unlockedEndings:
      text = "The tribe is not your enemy. Perhaps you should try talking more, and fighting less."
    elif "fullCircle" not in unlockedEndings:
      text = "The old man in the village speaks your language. Where did he learn it? The cave map might lead you to an answer."
    else:
      text = "Not everyone who lives this day forever stays sane."
    print("\n" + DIM + ITALIC + control.wrap("A thought surfaces, unbidden: " + text) + RESET)

  def insanityEnding():
    global hudOn
    hudOn = False
    waitTime = 4
    subAmount = 0.2
    printCount = 0

    control.clear()
    lines = (("You wake up on the sand your head spinning.", 2.5), ("Where were you again?", 2.5),
             ("You see sand and an ocean from your position on the ground.", 2.5), ("Ah yes, you were on an island.", 2.5),
             ("And for some reason the day was restarting.", 3), ("Did it really matter?", 3),
             ("Did anything matter?", 4), ("You lay there, confused.", 4))
    for line, delay in lines:
      print(line)
      time.sleep(delay if "insanity" not in unlockedEndings else delay / 3)
    print("What were you thinking about again?")
    #The full spiral plays the first time; after that it's shortened
    repeats = 100
    if "insanity" in unlockedEndings:
      repeats = 12
      waitTime = 1
    for i in range(repeats):
      printCount += 1
      time.sleep(waitTime)
      print("You don't know")
      waitTime -= subAmount
      subAmount *= 1.3
      if waitTime <= 0 and printCount < 35:
        waitTime = 0.2
      elif waitTime <= 0 and printCount >= 35:
        waitTime = 0.1
    control.clear()
    print(GRID_ART)
    time.sleep(0.2)

    endings.unlock("insanity", INSANITY_ART)
    endings.askContinue(("\n\nA small corner of your mind that is still intact registers that you have been given a choice.",
      "From whom, you don't know.",
      "You need to choose to either let yourself spiral down into oblivion",
      "Or piece yourself back together and re-enter the loop",
      "You realize that things didn't have to go the way they did",
      "You could have broken the loop. You just need to take a different approach.\n"))

  def escapeEnding():
    global hudOn
    hudOn = False #No more whispers; the loop is over
    control.storyLine("You drift in the ocean for a while.", 3)
    if day > 1:
      control.storyLine("You wonder why the day hasn't restarted yet.", 3)
      control.storyLine("Then you decide that you don't care, and that you're just happy to be out of the loop.", 3)
    control.storyLine("Eventually, a medium sized ship, probably a fishing vessel, comes into view.", 3)
    control.storyLine("You stand up, yell, and wave your arms, moving as much as your makeshift raft allows you to without breaking.", 3)
    control.storyLine("The ship turns towards you, comes closer, and picks you up.", 3)
    control.storyLine("The kind crew brings you on board and gives you food, water, and a place to rest.", 3)
    control.dots(3)
    control.storyLine("When you wake up, you are in a hospital bed, with people standing all around you.", 3)
    control.storyLine("You stare at them blankly, before you feel a sharp pain in your head as your memories flood back.", 3)
    control.storyLine("Your eyes fill with tears as you recognise your family", 3)
    control.storyLine("You are home.", 3)
    control.pause()

    endings.unlock("escape", ESCAPE_ART)
    endings.askContinue(("\nHowever, in a small corner of your mind, something gives you a choice.",
      "You don't know what it is, but you know it's real.",
      "It tells you that things could have gone differently if you had taken a different approach.",
      "It gives you the choice to either throw yourself back into the loop, or stay here, in relative safety.",
      "You don't know if it would be worth it to go back, but you need to make a choice."))

  def newBeginningsEnding():
    global hudOn
    hudOn = False #No more whispers; the loop is over
    control.storyLine("You live the rest of your life on the island.", 3)
    control.storyLine("You learn their language, customs, traditions, etc.", 3)
    control.storyLine("You live out your life, getting married and watching your children, your grandchildren, and their children grow up.", 3)
    control.storyLine("When you die, your only regret is that you never learned about your past.", 3)
    control.pause()

    endings.unlock("newBeginnings", NEW_BEGINNINGS_ART)
    endings.askContinue(("\nAs you lay on your deathbed, something in a small corner of your mind, gives you a choice.",
      "You don't know what it is, but you know it's real.",
      "It tells you that things could have gone differently if you had taken a different approach.",
      "Perhaps you could have regained your memory...",
      "It gives you the choice to either throw yourself back into the loop, or stay here, dying peacefully.",
      "You don't know if it would be worth it to go back, but you need to make a choice."))

  def fullCircleEnding():
    global hudOn
    hudOn = False #No more whispers; the loop is over
    control.storyLine("At dawn, the whole village gathers on the beach to see you off.", 3)
    control.storyLine("You push the old canoe into the surf and paddle out past the breakers.", 3)
    control.storyLine("When you look back to wave, the old man is not on the beach.", 3)
    control.storyLine("Nobody seems to notice he's gone. Nobody seems to remember he was ever there.", 3.5)
    control.storyLine("You understand. He was the life you would have lived. And you aren't going to live it.", 4)
    control.dots(3)
    control.storyLine("Two days later, a fishing vessel spots your canoe.", 3)
    control.storyLine("A week after that, you climb the creaking step of a white porch, and the door flies open.", 3.5)
    control.storyLine("Your mother is laughing and crying at the same time.", 3)
    control.storyLine("You hold her tight. On your wrist, there is only a thin band of pale skin.", 4)
    control.storyLine("You never wear a watch again.", 3)
    control.pause()

    endings.unlock("fullCircle", FULL_CIRCLE_ART)
    endings.askContinue(("\nYears later, you still sometimes dream of the island, and of a grove of pale trees.",
      "In the dream, a choice is waiting for you, as patient as the tide.",
      "You could go back. There are other ways that day could have ended."))

"""
-----------------------------------------------------------------
                          Main Game Loop
-----------------------------------------------------------------
"""
def explainDayEnd(oldDeaths):
  #Works out why the day ended, tells the player, and updates the counters
  global deathCount
  global restarts
  global starved
  starved = False
  if deathCount > oldDeaths:
    return
  if hunger >= 20:
    starved = True
    print()
    control.storyLine(RED + "Your stomach has stopped hurting. That's the worst sign of all." + RESET, 3)
    control.storyLine("Your legs fold beneath you, and you lie down, too weak to get back up.", 3)
    control.storyLine("You never did find enough to eat.", 3)
    print(RED + BOLD + "\n   ~ You died ~" + RESET + DIM + "   (Day " + str(day) + ", " + tHour + ")\n" + RESET)
    journal.add("starve")
    deathCount += 1
  else:
    print()
    control.storyLine(YELLOW + "The first light of dawn creeps over the horizon." + RESET, 3)
    control.storyLine("Your watch begins to tick faster. And faster. The hands blur, spinning backwards.", 3)
    control.storyLine("The world tears away like wet paper.", 3)
    print(YELLOW + BOLD + "\n   ~ The day starts over ~" + RESET + DIM + "   (you ran out of time)\n" + RESET)
    restarts += 1
  control.pause()

def startGame():
  #Title screen, then either a fresh start or a resumed loop
  mechanics.newGame()
  if titleScreen():
    resumeProgress()
    story.resumeWake()
  elif unlockedEndings and control.safeInput("You've been to this island before. Skip the opening scene? (yes/no)", "yes", "no") == "yes":
    control.clear()
    say("You wake up on the beach with no memory, an old brass watch on your wrist. It reads 6:00 AM, 3/14/22.")
  else:
    story.intro()

def main():
  global endingChoice
  global restarts
  loadEndings()
  startGame()

  while True:
    endingChoice = None
    oldDeaths = deathCount
    story.startStory()

    if endingChoice is None:
      explainDayEnd(oldDeaths)
    elif endingChoice == "continue":
      #Going back into the loop after an ending counts as a restart
      restarts += 1

    #The insanity ending can interrupt a restart
    while endingChoice in (None, "continue"):
      endingChoice = None
      if mechanics.dayRestart():
        break
      if endingChoice == "continue":
        restarts += 1

    if endingChoice == "quit":
      break
    if endingChoice == "play again":
      startGame()


  farewell()

def farewell():
  #A short summary of the player's time on the island
  print(RESET + "\n" + "-" * 40)
  print("Days lived: " + str(day) + "   Deaths: " + str(deathCount))
  print("Lessons in your journal: " + str(len(knownClues)))
  print("Endings unlocked: " + str(len(unlockedEndings)) + "/" + str(len(ENDING_NAMES)))
  if progressSaved and endingChoice is None:
    print(DIM + "Your loop has been saved. Choose \"continue\" on the title screen to pick it back up." + RESET)
  print("-" * 40)
  print("Thanks for playing The Forgotten Island!")

if __name__ == "__main__":
  try:
    main()
  except (QuitGame, KeyboardInterrupt):
    print(RESET + "\n\nThe island fades away...")
    farewell()
