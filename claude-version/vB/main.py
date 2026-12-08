"""
The Forgotten Island - a terminal text adventure about a day that won't end.

Run it with:  python3 main.py      (Python 3.8+, standard library only)

How the code is organised:
  - control   : input, timing, text display and the clock
  - general   : status screens, the journal, and the between-event action menu
  - mechanics : hunting, crafting, combat, and resetting the day
  - story     : the events of the day and its two branches
  - endings   : the three endings (plus a secret one)
A day ends by raising LoopReset (death, starvation, or the watch reaching 6:00 AM
again); endings raise RunOver. main() catches both and starts the next day.

Set the environment variable GAME_FAST=1 to skip every delay (useful for testing).
"""
"""
-----------------------------------------------------------------------------
                   Setting up modules and global variables
-----------------------------------------------------------------------------
"""
import random
import time
import os
import sys
import shutil
import textwrap

try:
  import select
  import termios
except ImportError:  # Not available on every platform; the game still works without them
  select = None
  termios = None

#Set GAME_FAST=1 to skip all delays (handy for testing)
FAST = os.environ.get("GAME_FAST") == "1"

#A little color, only in a real terminal (and never if NO_COLOR is set)
USE_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ

def color(text, code):
  #code: "bold", "dim", "red", "yellow", "cyan"
  codes = {"bold": "1", "dim": "2", "red": "31", "yellow": "1;33", "cyan": "36"}
  if not USE_COLOR:
    return text
  return "\033[" + codes[code] + "m" + text + "\033[0m"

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

#Endings
endingCount = 0
insanityEnding = False
newBeginningsEnding = False
escapeEnding = False
secretEnding = False
askedElder = False

#Player Inventory
weapon = None
invArmor = None
inventory = ("Wristwatch",)
sticks = 0
stone = 0
vines = 0
turtleShell = 0

textDisplay = ""

#Things that survive the time loop: lines you've already read, and what you've learned
seenLines = set()
journal = {}


"""
-----------------------------------------------------------------------------
                      Loop control (how a day ends)
-----------------------------------------------------------------------------
"""
class LoopReset(Exception):
  #Raised whenever the current day ends: death, starvation or the next dawn
  def __init__(self, reason, cause = None):
    super().__init__(reason)
    self.reason = reason
    self.cause = cause

class RunOver(Exception):
  #Raised when an ending has been reached; choice is "continue", "quit" or "replay"
  def __init__(self, choice):
    super().__init__(choice)
    self.choice = choice


#Hints that are written into the journal as you learn things across loops
JOURNAL_ENTRIES = {
  "starved": "You starved. Hunger grows every couple of hours - hunt with a bow, fish with a spear, or eat the animals you defeat.",
  "dawn": "When your watch comes back around to 6:00 AM, the day resets, no matter what.",
  "fled_hunters": "Fleeing from the voices in the forest got you speared. Perhaps they aren't hostile...",
  "burned": "Attack the tribe and they burn you on a pyre. A small hidden blade could cut the ropes.",
  "ran_straight": "Escaping the village: running straight is hopeless. They know the forest.",
  "ran_left": "Escaping the village: going left ends face-first in a tree.",
  "no_ax": "To escape by sea you'll need to cut down trees with an ax - and the tribe takes any ax you carry in, so make one after you escape.",
  "no_vines": "A raft needs something to bind the logs: at least 4 vines.",
  "killed": "Wild things killed you. Better weapons, armor and the block/heal moves help.",
  "elder": "An English-speaking elder in the village gives gifts to those who linger there.",
  "mural": "A cave mural shows your wristwatch burning. The volcano at the island's heart...",
  "guardian": "A huge beast guards the volcano. It hits hard and heals - only the strongest gear will do.",
  "knife": "The tribe never searches you for a tiny Stone Knife.",
  "misty": "The things in the misty forest are far deadlier than the beach animals. Don't go in without better gear - maybe someone in the village can help.",
  "guardian_lost": "When the Guardian Beast focuses, its next blow can hit for 8 even through the Magic Tunic. Heal before you drop that low.",
  "secret": "The elder once wore a watch like yours. \"Look inside it before the fire takes it.\"",
}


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

RULE = "-" * 78

def titleScreen():
  global textDisplay
  control.clear()
  print(TITLE_ART)

  print("\nYou wake up on an island with no memory of how you got there.\nYou need to survive. But remember, things aren't always as they seem...\n")

  print(RULE)
  print("""  How to play:
You make choices depending on the given prompts during story events. However,
there are a lot of other things you need to do to stay alive. You can gather
resources and craft tools and weapons to help you. You can also fish and hunt
for food. Make sure to check your status to keep track of your health.

If you are ever confused about the choices you are given, type "help".
At any prompt you can also type "status", "inventory" or "journal",
"mode" to switch between auto and manual text, or "quit" to stop playing.
You can also type just the start of a choice (e.g. "inv" for inventory).

Tip: Pay attention to everything. There are many ways to lose, and only a few
to win. Your journal remembers what you learn, even when you don't.""")
  print(RULE + "\n")
  print("Text display modes:")
  print("  auto   - story text plays by itself (press ENTER to skip ahead)")
  print("  manual - press ENTER after every line\n")
  textDisplay = control.safeInput("What mode do you want text display to be: Auto, or Manual? (ENTER for auto)", "auto", "manual", default = "auto")

  #Allows the player to start the game
  control.pause("Hit enter to start the game.")


"""
---------------------------------------------------------------------------------
                                Control Functions
---------------------------------------------------------------------------------
"""
class control:
  def clear():
    #Used to clear the console to improve playability (ANSI codes work in any real terminal)
    if FAST:
      print("\n" + "=" * 20)
      return
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()

  def flushInput():
    #Throws away anything typed ahead of time (so a stray ENTER doesn't skip a choice)
    if termios is not None and sys.stdin.isatty():
      try:
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
      except (termios.error, OSError):
        pass

  def wait(seconds, skippable = True):
    #Waits a number of seconds; in a terminal, pressing ENTER cuts the wait short
    if FAST or seconds <= 0:
      return
    sys.stdout.flush()
    if skippable and select is not None and sys.stdin.isatty():
      #Hide the ENTER key's echo so skipping doesn't leave blank lines behind
      oldAttrs = None
      try:
        if termios is not None:
          oldAttrs = termios.tcgetattr(sys.stdin)
          newAttrs = termios.tcgetattr(sys.stdin)
          newAttrs[3] &= ~termios.ECHO
          termios.tcsetattr(sys.stdin, termios.TCSANOW, newAttrs)
      except (termios.error, OSError):
        oldAttrs = None
      try:
        ready, _, _ = select.select([sys.stdin], [], [], seconds)
        if ready:
          sys.stdin.readline()
        return
      except (OSError, ValueError):
        pass
      finally:
        if oldAttrs is not None:
          try:
            termios.tcsetattr(sys.stdin, termios.TCSANOW, oldAttrs)
          except (termios.error, OSError):
            pass
    time.sleep(seconds)

  def wrap(text, indent = ""):
    #Word-wraps text to the terminal's width (keeping any blank lines it starts or ends with)
    width = max(40, min(shutil.get_terminal_size((80, 24)).columns - 1, 100))
    return "\n".join(textwrap.fill(line, width, initial_indent = indent, subsequent_indent = (indent + "  ") if indent else "") if line.strip() else line for line in text.split("\n"))

  def dots(n = 3, delay = 1):
    for i in range(n):
      print(".")
      control.wait(delay)

  def pause(string = "Hit enter to continue"):
    control.flushInput()
    input(string + "\n")

  #Any number of valid inputs can be given; the first is required
  def safeInput(string, *choices, default = None):
    choices = tuple(c for c in choices if c is not None)
    control.flushInput()
    prompt = string + "\n> "
    while True:
      #Makes any input lowercase and trims spaces
      safeString = input(prompt).lower().strip()
      prompt = string + "\n> "
      safeString = " ".join(safeString.split())
      if safeString in choices:
        return safeString
      if not safeString and default:
        return default
      if not safeString:
        prompt = "> "
        continue
      #These work at any prompt, even when they aren't one of the listed choices
      if safeString in ("status", "journal", "inventory", "inv"):
        if safeString == "status":
          general.playerStatus()
        elif safeString == "journal":
          general.showJournal()
        else:
          general.invStatus()
        continue
      if safeString == "mode":
        global textDisplay
        textDisplay = "manual" if textDisplay == "auto" else "auto"
        print("Text display is now: " + textDisplay + "\n")
        continue
      if safeString in ("quit", "exit"):
        if input("Are you sure you want to quit? Your progress will be lost. (yes/no)\n> ").strip().lower() in ("y", "yes"):
          raise RunOver("quit")
        continue
      #Accept an unambiguous start of a choice ("inv" -> "inventory")
      if safeString:
        matches = sorted((c for c in choices if c.startswith(safeString)), key = len)
        #"co" matches both "collect" and "collect resources", which mean the same thing
        if matches and all(m.startswith(matches[0]) for m in matches):
          return matches[0]
        if len(matches) > 1:
          print("Did you mean: " + ", ".join(matches) + "?\n")
          continue
      print("Invalid input. Choose one of: " + ", ".join(choices) + "\n")

  def setClock():
    global tHour
    clock = (6 + hour) % 24
    m = "AM" if clock < 12 else "PM"
    shown = clock % 12
    if shown == 0:
      shown = 12
    tHour = str(shown) + ":00 " + m

  def advanceTime(hours = 2, food = 1):
    #Moves the clock forward and makes you hungrier. Ends the day at 6:00 AM (24 hours later) or if you starve.
    global hour
    global hunger

    hour += hours
    hunger += food
    control.setClock()

    if hunger >= 20:
      raise LoopReset("starved")
    if hour >= 24:
      raise LoopReset("dawn")
    if hunger == 15 or hunger == 16:
      print("\n(Your stomach cramps painfully. You are starving - you need to eat soon.)")
    if hour >= 20:
      print("\n(Your watch reads " + tHour + ". Soon it will be 6:00 AM again...)")

  def timeKeeping():
    control.advanceTime(2, 1)

  def die(cause):
    #Ends the current day with a death. cause is a journal key describing what went wrong.
    global deathCount
    deathCount += 1
    raise LoopReset("death", cause)

  def storyLine(string, delay):
    #Lines you have already read on an earlier loop go by much faster (even in manual mode)
    seen = string in seenLines
    seenLines.add(string)
    string = control.wrap(string)
    if seen:
      print(string)
      control.wait(min(delay, 0.8))
    elif textDisplay == "auto":
      print(string)
      control.wait(delay)
    else:
      control.flushInput()
      input(string + " (ENTER)")


"""
--------------------------------------------------------------------------------
                              General Functions
--------------------------------------------------------------------------------
"""
class general:
  def learn(key):
    #Writes an entry into the journal (only the first time)
    if key in JOURNAL_ENTRIES and key not in journal:
      journal[key] = JOURNAL_ENTRIES[key]
      print("\n" + color(control.wrap("[Journal updated: " + JOURNAL_ENTRIES[key] + "]", "  "), "cyan"))

  def showJournal():
    print("\n  ~~ Journal ~~  (what you remember, no matter how many times the day restarts)")
    if not journal:
      print("    The pages are empty.")
    for i, entry in enumerate(journal.values()):
      number = str(i + 1) + ". "
      width = max(40, min(shutil.get_terminal_size((80, 24)).columns - 1, 100))
      print(textwrap.fill(entry, width, initial_indent = "    " + number, subsequent_indent = "    " + " " * len(number)))
    print("\n    Endings found: " + str(endingCount) + "/3" + ("  (+ the secret ending)" if secretEnding else ""))
    print()

  def fmt(n):
    #Shows 20.0 as 20 and 17.5 as 17.5
    return str(int(n)) if float(n).is_integer() else str(round(n, 1))

  def bar(value, maximum, width = 20):
    value = max(0, min(value, maximum))
    filled = int(round(width * value / maximum))
    return "[" + "#" * filled + "." * (width - filled) + "]"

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

  def hud():
    #A one-line summary shown before each action
    general.updateStatus()
    print(color("Day " + str(day) + " | " + tHour + " | HP " + general.fmt(hp) + "/20 | " + hungerStatus + " | " + insanityStatus, "bold"))

  def playerStatus():
    general.updateStatus()

    #Prints a menu to check the player's status
    print("\nHealth:  " + health.ljust(18) + general.bar(hp, 20) + " " + general.fmt(hp) + "/20 HP")
    print("Hunger:  " + hungerStatus.ljust(18) + general.bar(20 - hunger, 20) + "  (starve at empty)")
    print("Insanity: " + insanityStatus)
    print("Attack Damage: " + general.fmt(weaponDMG))
    print("Armor: " + general.fmt(armor))
    print("\nWatch display: " + tHour + "   (the day resets when it comes back around to 6:00 AM)")
    print("Day: " + str(day) + "\n")

  def invStatus():
    print("\nInventory: \n  Weapon: " + str(weapon) + "\n  Armor: " + str(invArmor) + "\n\n  Items:")

    #Prints all the items in the inventory
    for item in inventory:
      print("    " + item)

    print("\n  Materials:")
    counts = (("sticks", sticks), ("stone", stone), ("vines", vines), ("turtleshell shards", turtleShell))
    shown = False
    for name, count in counts:
      if count > 0:
        print("    " + name + ": " + str(count))
        shown = True
    if not shown:
      print("    (none)")
    print()

  def hallucination():
    #The more times you have relived the day, the stranger the island gets
    if insanityLevel >= 6 and random.random() < 0.3:
      lines = (
        "Your watch is ticking. Louder than it should. Much louder.",
        "For a moment, you could swear you see yourself standing at the edge of the trees, watching.",
        "You hear the waves... but they're rolling backwards.",
        "Someone whispers your name. You don't even remember your name.",
        "The sand under your feet is warm. Exactly as warm as yesterday. And the day before.",
        "A bird lands nearby and sings the same three notes. You already know the fourth.",
      )
      print("\033[3m" + random.choice(lines) + "\033[0m\n")

  def action():
    #Between events the player can choose to do one thing: rest, hunt or manage resources.
    #Checking your status, inventory or journal is free.
    global hp
    general.hallucination()
    while True:
      general.hud()
      action = control.safeInput("What do you want to do?\nRest, hunt, or manage resources?  (free: status, inventory, journal, help)", "rest", "hunt", "manage resources", "check status", "status", "inventory", "journal", "help")

      if action == "check status" or action == "status":
        general.playerStatus()
        continue

      elif action == "inventory":
        general.invStatus()
        continue

      elif action == "journal":
        general.showJournal()
        continue

      elif action == "rest":
        if hp >= 20:
          print("You're already at full health. There must be something more useful to do.\n")
          continue
        print("You find a comfortable place to rest, sit down, lean back, and close your eyes.")
        control.wait(3)

        #Doesn't allow the user to heal to an amount over 20
        gained = min(10, 20 - hp)
        hp += gained
        print("You rested and gained " + general.fmt(gained) + " hp! (" + general.fmt(hp) + "/20)")
        break

      #If the user chooses to hunt
      elif action == "hunt":
        #You can only hunt if you have the weapons
        if not general.hasSpear() and "Bow" not in inventory:
          print("You don't have any hunting weapons. Craft a bow (to hunt) or a spear (to fish).\n")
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
You now have to choose an action. These use up your turn:
  rest - restores up to 10 HP
  hunt - hunt (needs a bow) or fish (needs a spear) to ease your hunger
  manage resources - gather materials and craft tools, weapons and armor

These are free:
  status    - your health, hunger, insanity, attack, armor and the time
  inventory - what you are carrying
  journal   - what you have learned so far
""")
        continue

  def hasSpear():
    return weapon in ("Wooden Spear", "Stone Spear", "Bone Spear", "Magic Spear")

def say(text):
  #print(), but word-wrapped to the terminal
  print(control.wrap(text))


"""
---------------------------------------------------------------------------------
                              Core Game Mechanics
---------------------------------------------------------------------------------
"""
#Enemy stats: hp, attack, armor, starting guard, heal, focus
ENEMIES = {
  "fox":             (5,   1,   0, 0, 0, 0),
  "wolf":            (7,   1.5, 0, 0, 0, 0.5),
  "cougar":          (12,  2,   0, 0, 0, 1),
  "bear":            (16,  4,   0, 0, 1, 1),
  "tribesman":       (15,  6,   2, 1, 0, 1),
  "goblin":          (10,  2,   1, 1, 1, 1),
  "zombie":          (12,  2,   0, 1, 3, 2),
  "beast":           (16,  6,   0, 2, 2, 2),
  "armored zombie":  (12,  5,   3, 1, 3, 2),
  "armored beast":   (16,  7,   4, 3, 2, 2),
  "Guardian Beast":  (100, 8,   1, 3, 5, 5),
}

class mechanics:
  """
                   ------------The Hunting Mechanic-------------
  """
  def hunt():
    global hunger
    global turtleShell

    options = []
    if "Bow" in inventory:
      options.append("hunt")
    if general.hasSpear():
      options.append("fish")

    #The user selects hunting or fishing (only asks if they can do both)
    if len(options) == 2:
      choice = control.safeInput("Do you want to hunt (bow) or fish (spear)?", "hunt", "fish")
    else:
      choice = options[0]

    if choice == "hunt":
      print("You find an area in the forest that seems like it would be good for hunting.\n")
      ranimal = random.choice(("deer", "rabbit", "duck", "boar"))
      hWeapon = "bow"
    else:
      print("You find a nearby stream that looks like it would be good for fishing.\n")
      ranimal = random.choice(("fish", "fish", "turtle"))
      hWeapon = "spear"

    #How long you have to react (generous enough for a terminal running in a browser)
    timeoutMax = 1.0

    #Prints which animal you found
    print("You found a " + ranimal + ".\n")
    control.wait(1, skippable = False)

    if hWeapon == "bow":
      print("You slowly draw back your bow. Hit ENTER to shoot the moment you see NOW!\n")
    else:
      print("You slowly raise your spear. Hit ENTER to throw the moment you see NOW!\n")
    print("Steady...")

    #Waits a random amount of time. Pressing ENTER during the wait spooks the animal.
    delay = random.uniform(2, 6)
    tooEarly = False
    control.flushInput()
    if FAST:
      pass
    elif select is not None and sys.stdin.isatty():
      try:
        ready, _, _ = select.select([sys.stdin], [], [], delay)
        if ready:
          sys.stdin.readline()
          tooEarly = True
      except (OSError, ValueError):
        time.sleep(delay)
    else:
      time.sleep(delay)

    if tooEarly:
      if hWeapon == "bow":
        print("You shot too early!")
      else:
        print("You threw too early!")
      print("The " + ranimal + " got away.")
      return

    #Prompts the user to shoot and measures the reaction time
    start = time.time()
    input(color(">>> NOW! <<<", "yellow") + "\n")
    reactionTime = time.time() - start

    #Checks if the player reacted fast enough and tell what the player gets out of the hunt
    if reactionTime > timeoutMax and not FAST:
      print("Too slow! (" + str(round(reactionTime, 2)) + "s) The " + ranimal + " got away.")
      return

    print("You hit the " + ranimal + "! (" + str(round(reactionTime, 2)) + "s)")
    food = {"deer": 3, "rabbit": 1, "duck": 2, "boar": 4, "turtle": 2}.get(ranimal)
    if ranimal == "fish":
      food = random.randint(1,3)
    print("You ate the " + ranimal + " and eased your hunger.")
    hunger = max(0, hunger - food)
    if ranimal == "turtle":
      r = random.randint(2,4)
      print("You also found " + str(r) + " turtleshell shards.")
      turtleShell += r

    #Tells the player how hungry they are
    general.updateStatus()
    print("You are: " + hungerStatus)

  """
              ------------The Resource Management Mechanic-------------
  """
  #name: (sticks, stone, vines, shells, description)
  RECIPES = {
    "wooden spear": (4, 0, 0, 0, "Weapon, 2 dmg. Lets you fish"),
    "stone spear":  (3, 3, 0, 0, "Weapon, 4 dmg. Lets you fish"),
    "stone dagger": (1, 1, 0, 0, "Weapon, 1 dmg"),
    "stone knife":  (1, 1, 0, 0, "Tool. Cuts more vines"),
    "stone ax":     (2, 2, 0, 0, "Tool. Gathers more sticks"),
    "bow":          (2, 0, 2, 0, "Lets you hunt"),
    "shell armor":  (0, 0, 0, 8, "Armor, blocks 2 dmg"),
  }

  def canAfford(recipe):
    s, st, v, sh, _ = mechanics.RECIPES[recipe]
    return sticks >= s and stone >= st and vines >= v and turtleShell >= sh

  def costText(recipe):
    s, st, v, sh, _ = mechanics.RECIPES[recipe]
    parts = []
    for amount, name in ((s, "sticks"), (st, "stone"), (v, "vines"), (sh, "turtleshell shards")):
      if amount:
        if amount == 1:
          name = name.replace("sticks", "stick").replace("vines", "vine").replace("shards", "shard")
        parts.append(str(amount) + " " + name)
    return " + ".join(parts)

  def collect():
    global sticks
    global stone
    global vines
    say("\nYou can gather twice (one action). Pick the same material twice if you like.")
    for i in range(2):
      #The first time it asks what you want to collect; the second time says what 'else' do you want to collect
      word = "What" if i == 0 else "What else"
      collect = control.safeInput(word + " do you want to collect? Sticks, stone, or vines?", "sticks", "stone", "vines")

      #Depending on what you collect, you get 2 of that resource (tools help)
      if collect == "sticks":
        amount = 3 if "Stone Ax" in inventory else 2
        extra = " Your ax makes quick work of a few low branches." if amount == 3 else ""
        say("\nYou walk into the forest and gather a bundle of sticks that are littered on the ground." + extra + "\n +" + str(amount) + " sticks")
        sticks += amount
      elif collect == "stone":
        say("\nYou look around and pick up a few different stones, some smooth, some jagged.\n +2 stone")
        stone += 2
      else:
        amount = 3 if "Stone Knife" in inventory else 2
        extra = " Your knife cuts them cleanly." if amount == 3 else ""
        say("\nYou walk into the forest and pull down some hanging vines. They seem fresh and could be used for binding." + extra + "\n +" + str(amount) + " vines")
        vines += amount

  def craft():
    #Returns True if something was crafted, False if the player went back
    global weapon
    global weaponDMG
    global armor
    global invArmor
    global inventory
    global sticks
    global stone
    global vines
    global turtleShell

    while True:
      print("\nWhat do you want to craft?  (* = you have the materials)")
      for name in mechanics.RECIPES:
        owned = name.title() in inventory or name.title() == weapon or name.title() == invArmor
        mark = "*" if mechanics.canAfford(name) and not owned else " "
        note = "  [have it]" if owned else ""
        print("  " + mark + " " + name.title().ljust(13) + " - " + mechanics.costText(name).ljust(22) + " (" + mechanics.RECIPES[name][4] + ")" + note)
      print("Note: You never know when a tool could come in handy...")
      craft = control.safeInput("Type the item's name, or \"back\" to go back.", *mechanics.RECIPES, "back")

      if craft == "back":
        return False
      if not mechanics.canAfford(craft):
        print("You don't have sufficient materials.\n")
        continue

      #Adds the crafted item. If you already have it (or something better) it asks again.
      if craft == "stone dagger" or craft == "wooden spear" or craft == "stone spear":
        dmg = {"stone dagger": 1, "wooden spear": 2, "stone spear": 4}[craft]
        if weaponDMG >= dmg and weapon is not None:
          print("You already have a weapon at least that good (" + str(weapon) + ").")
          continue
        weapon = craft.title()
        weaponDMG = dmg
      elif craft == "shell armor":
        if armor >= 2:
          print("You already have armor at least that good (" + str(invArmor) + ").")
          continue
        invArmor = "Shell Armor"
        armor = 2
      else:
        item = {"stone knife": "Stone Knife", "stone ax": "Stone Ax", "bow": "Bow"}[craft]
        if item in inventory:
          print("You already have a " + item + ".")
          continue
        inventory += (item,)

      s, st, v, sh, _ = mechanics.RECIPES[craft]
      sticks -= s
      stone -= st
      vines -= v
      turtleShell -= sh
      print("You crafted a " + craft.title() + "!  (-" + mechanics.costText(craft).replace(" + ", ", -") + ")")
      control.wait(0.5)
      return True

  def manageResources():
    #Print the player's inventory
    general.invStatus()

    #Allow the user to make 2 actions
    print("You can make 2 actions here.")
    actionsLeft = 2
    while actionsLeft > 0:
      #The user can either collect resources or craft
      choice = control.safeInput("\nWhat do you want to do? (" + str(actionsLeft) + " left)\nCollect resources, craft, or inventory?", "collect resources", "collect", "craft", "inventory", "help")
      if choice == "collect resources" or choice == "collect":
        mechanics.collect()
        actionsLeft -= 1
      elif choice == "craft":
        if mechanics.craft():
          actionsLeft -= 1
      elif choice == "inventory":
        general.invStatus()
      else:
        print("""
You can make 2 actions here. You have 2 choices for each action:
  collect - gather materials twice (sticks, stone or vines)
  craft   - based on the materials you have, craft items to help you survive
(inventory is free)""")


  """
                    ------------The Combat Mechanic-------------
  """
  def combat():
    #Returns when the fight is won or you escape. Losing ends the day.
    global hp
    global hunger
    global weaponDMG
    global armor
    global weapon
    global invArmor
    global inventory

    block = 0
    focus = 0
    eFocus = 0

    if weapon == None:
      weaponDMG = 0.5

    if setting == "forest":
      rEnemy = random.choice(("fox", "wolf", "cougar", "bear"))
    elif setting == "tribe encounter":
      rEnemy = "tribesman"
    elif setting == "mysterious forest":
      rEnemy = random.choice(("goblin", "zombie", "beast", "armored zombie", "armored beast"))
    else:
      #Final boss
      rEnemy = "Guardian Beast"
      general.learn("guardian")

    #eBlock starts at the enemy's natural guard, then only applies when it chooses to defend
    eHp, eAtk, eArmor, eBlock, eHeal, eFocusAmount = ENEMIES[rEnemy]

    initialHp = 20
    initialeHp = eHp

    cantBlock = ("fox", "wolf", "cougar", "bear")
    cantHeal = ("fox", "wolf", "cougar", "tribesman")
    cantRun = ("tribesman", "Guardian Beast")
    dropEnemies = ("goblin", "armored zombie", "armored beast")

    control.clear()
    article = "an" if rEnemy[0] in "aeiou" else "a"
    print("You encountered " + article + " " + rEnemy + "!\n")
    if weapon == None and rEnemy in ("cougar", "bear"):
      print("(You have no weapon. Fighting bare-handed won't get you far - running might be wise.)\n")

    while True:
      print(("You  " + general.bar(hp, initialHp, 15) + " " + general.fmt(hp) + "/" + str(initialHp)).ljust(36) + rEnemy.title() + " " + general.bar(eHp, initialeHp, 15) + " " + general.fmt(eHp) + "/" + str(initialeHp))
      print("It's your turn")
      fled = False
      block = 0

      while True:
        choice = control.safeInput("What do you want to do? \nAttack, block, heal, focus, or run?", "attack", "heal", "block", "focus", "run", "help")

        #Attack
        if choice == "attack":
          damage = weaponDMG + focus
          focus = 0
          blocked = eBlock + eArmor
          dealt = max(0, damage - blocked)
          eHp = max(0, eHp - dealt)

          if dealt == 0 and eBlock > 0:
            say(f"The {rEnemy} blocked your attack.\n")
          elif dealt == 0:
            say(f"Your attack glanced off the {rEnemy}'s armor.\n")
          elif blocked == 0:
            say(f"You attacked the {rEnemy} for {general.fmt(dealt)} damage. The {rEnemy} has {general.fmt(eHp)}/{initialeHp} hp remaining.\n")
          else:
            say(f"You attacked the {rEnemy} for {general.fmt(dealt)} damage ({general.fmt(blocked)} blocked). The {rEnemy} has {general.fmt(eHp)}/{initialeHp} hp remaining.\n")

          #Makes you win if eHp is less than or equal to 0
          if eHp <= 0:
            say(f"You defeated the {rEnemy}!\n")
            control.wait(2)
            #There is a 50% chance for an enemy with drops to actually drop their loot
            if rEnemy in dropEnemies and random.randint(1,2) == 1:
              dropItem = None
              if rEnemy == "goblin":
                #The goblin either drops a Steel Sword or a Shield, if you don't have something better
                if random.randint(1,2) == 1 and weaponDMG < 6:
                  dropItem = weapon = "Steel Sword"
                  weaponDMG = 6
                elif "Shield" not in inventory:
                  dropItem = "Shield"
                  inventory += ("Shield",)
              #Armored Zombies can drop Chain Mail Armor if you don't already have more powerful armor
              elif rEnemy == "armored zombie" and armor < 2:
                dropItem = invArmor = "Chain Mail Armor"
                armor = 2
              #Armored Beasts can drop Heavy Armor if you don't already have more powerful armor
              elif rEnemy == "armored beast" and armor < 4:
                dropItem = invArmor = "Heavy Armor"
                armor = 4
              if dropItem:
                say(f"You search the {rEnemy}'s dead body and find a {dropItem}!\n")

            #Wild animals can be eaten
            meat = {"fox": 1, "wolf": 2, "cougar": 2, "bear": 4}.get(rEnemy, 0)
            if meat:
              hunger = max(0, hunger - meat)
              general.updateStatus()
              say(f"You build a small fire and eat some of the {rEnemy}'s meat. Hunger: {hungerStatus}\n")

            control.pause()
            control.clear()
            return
          break

        #Heal
        elif choice == "heal":
          if hp >= initialHp:
            print("You're already at full health.\n")
            continue
          heal = 5 if invArmor == "Magic Tunic" else 2
          printHeal = min(heal, initialHp - hp)
          hp += printHeal
          say(f"You take a moment to catch your breath. You recovered {general.fmt(printHeal)} hp and have {general.fmt(hp)}/{initialHp} hp.\n")
          break

        #Block
        elif choice == "block":
          block = 5 if "Shield" in inventory else 2
          say(f"You prepare to defend. (blocks {block} damage this turn)\n")
          break

        #Focus
        elif choice == "focus":
          focus = 5 if weapon == "Magic Spear" else 2
          say(f"You focus on your breathing and gain +{focus} attack for your next attack.\n")
          break

        #Run
        elif choice == "run":
          #Some enemies won't let you go; otherwise you have a 2 in 3 chance. A failed attempt costs your turn.
          if rEnemy in cantRun:
            say(f"\nThere's no running from the {rEnemy}! You stumble and lose your footing.\n")
          elif random.randint(1,3) == 1:
            print("\nYou couldn't get away!\n")
          else:
            say(f"\nYou turn around and run until you can't hear anything following you.\nYou look around and can no longer see the {rEnemy}. You got away safely.")
            fled = True
          break
        else:
          print("""
Attack - does as much damage as your weapon to the enemy (no weapon means only 0.5 damage)
Block  - blocks 2 damage from the enemy's next attack (5 if you have a shield)
Heal   - recovers 2 health (5 if you have a Magic Tunic)
Focus  - +2 damage on your next attack (+5 if you have a Magic Spear)
Run    - try to escape the battle; doesn't always work, and some foes won't let you
Your armor always reduces the damage you take.
""")

      if fled:
        control.pause()
        control.clear()
        return

      #Moves on to enemy's turn
      control.wait(0.8)
      say(f"It's the {rEnemy}'s turn.")
      eBlock = 0

      while True:
        eChoice = random.randint(1,4)

        #Enemy Attack
        if eChoice == 1:
          damage = eAtk + eFocus
          eFocus = 0
          blocked = block + armor
          dealt = max(0, damage - blocked)
          hp = max(0, hp - dealt)

          if dealt == 0 and block > 0:
            say(f"You blocked the {rEnemy}'s attack.\n")
          elif dealt == 0:
            say(f"The {rEnemy}'s attack couldn't get through your armor.\n")
          elif blocked == 0:
            say(f"The {rEnemy} attacked you for {general.fmt(dealt)} damage. You have {general.fmt(hp)}/{initialHp} hp remaining.\n")
          else:
            say(f"The {rEnemy} attacked you for {general.fmt(dealt)} damage ({general.fmt(blocked)} blocked). You have {general.fmt(hp)}/{initialHp} hp remaining.\n")

          #Makes you lose if your hp is less than or equal to 0
          if hp <= 0:
            say(f"You lost to the {rEnemy}.")
            control.wait(1.5)
            if rEnemy == "Guardian Beast":
              control.die("guardian_lost")
            elif setting == "mysterious forest":
              control.die("misty")
            else:
              control.die("killed")
          break

        #Enemy Heal
        elif eChoice == 2:
          #If an enemy can't heal (or doesn't need to), it chooses another action
          if rEnemy in cantHeal or eHp == initialeHp:
            continue
          printeHeal = min(eHeal, initialeHp - eHp)
          eHp += printeHeal
          say(f"The {rEnemy} recovered {general.fmt(printeHeal)} hp and has {general.fmt(eHp)}/{initialeHp} hp.\n")
          break

        #Enemy Block
        elif eChoice == 3:
          #If an enemy can't block, it chooses another action
          if rEnemy in cantBlock:
            continue
          eBlock = 2
          say(f"The {rEnemy} prepared to defend.\n")
          break

        #Enemy Focus
        else:
          #If an enemy can't focus, it chooses another action; this only applies to fox
          if eFocusAmount == 0:
            continue
          eFocus = eFocusAmount
          say(f"The {rEnemy} focused its senses and gained +{general.fmt(eFocusAmount)} attack for one turn.\n")
          break

      #Moves to the next turn if neither the player or enemy have won
      control.wait(0.8)
      print("-" * 60)


  """
           ------------The Day Restart / Time Loop Mechanic-------------
  """
  def resetDay():
    #Puts the player back on the beach with nothing but the watch (insanity and the journal remain)
    global day, hp, weaponDMG, armor, hunger, health, hungerStatus, insanityStatus
    global hour, tHour, setting, weapon, invArmor, inventory
    global sticks, stone, vines, turtleShell, askedElder

    askedElder = False
    day = 1 + deathCount + restarts
    hp = 20
    weaponDMG = 0.5
    armor = 0
    hunger = 10
    health = "Healthy"
    hungerStatus = "Moderately Hungry"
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
    general.updateStatus()

  def dayEnds(reason, cause = None):
    #Describes how the day ended (deaths already describe themselves)
    if reason == "death":
      control.wait(1)
      print(color("\n          . . .   everything goes black   . . .", "red"))
      general.learn(cause)
    elif reason == "starved":
      control.storyLine("\nYour legs give out beneath you. You haven't eaten all day.", 2.5)
      control.storyLine("You collapse, too weak to stand, and the world slowly fades to grey...", 3)
      general.learn("starved")
    elif reason == "dawn":
      control.storyLine("\nThe sky begins to lighten. You glance at your watch as the hands click onto 6:00 AM.", 3)
      control.storyLine("The ticking stops. For a heartbeat, everything around you is perfectly still.", 3)
      control.storyLine("Then the world folds in on itself...", 3)
      general.learn("dawn")
    print()
    control.pause("(Hit enter to continue)")
    control.clear()

  def dayRestart(lastReason = "death"):
    global insanityLevel

    #Resetting the player, but the loop takes its toll on your mind
    mechanics.resetDay()
    insanityLevel += 3
    general.updateStatus()

    #Triggers the Insanity ending if the player's insanity level is too high
    if insanityLevel >= 20:
      endings.insanityEnding()
      return

    #Prints a different story passage depending on how many deaths they've had
    if deathCount == 1 and restarts == 0 and endingCount == 0:
      control.wait(2)
      control.storyLine("Your eyes fly open and you get up with a startled cry.", 2)
      if lastReason == "starved":
        control.storyLine("The gnawing emptiness in your stomach is gone. You feel strong. Rested, even.", 2)
        control.storyLine("But you collapsed. You felt your heart slowing down. It makes no sense.", 3)
      else:
        control.storyLine("You rip off your shirt and feel for your wounds.", 2)
        control.storyLine("They're gone. Vanished. Simply not there. It makes no sense.", 3)
      control.storyLine("You should be dead. You \x1B[3mremember\x1B[0m dying.", 3)
      control.storyLine("And yet there isn't even a scar.", 3)
      control.storyLine("You check your watch to see what time it is.", 3.5)
      control.storyLine("What you see in the small box that tells the date makes your heart stop.", 4)
      control.storyLine("It reads 3/14/22.", 4)
      control.dots()

    elif restarts == 1 and deathCount == 0 and endingCount == 0:
      control.wait(2)
      control.storyLine("You wake up lying on sand.", 2)
      control.storyLine("You weren't here seconds ago.", 2)
      control.storyLine("Your eyes widen as you realize that seconds ago, you were at a completely different location.", 2.5)
      control.storyLine("You get up and look around. This is where you woke up yesterday.", 2.5)
      control.storyLine("But when you check your watch, you realize that you didn't wake up on this beach yesterday.", 2.5)
      control.storyLine("You woke up here today. Your heart skips a beat as you look at your watch.", 4)
      control.storyLine("The small box on your watch reads 3/14/22.", 4)
      control.dots()

    else:
      rString = random.randint(1,3)
      if rString == 3 and day < 4:
        rString = random.randint(1,2)
      control.wait(2)
      if rString == 1:
        control.storyLine("You open your eyes and find yourself on the beach.", 2)
        control.storyLine("The same one as always. You already knew that that would happen.", 3)
        control.storyLine("The question is, how do you make it stop?", 3)
      elif rString == 2:
        control.storyLine("You slowly crack your eyes open, squinting against the glare of the Sun.", 2)
        control.storyLine("You expected this to happen.", 1.5)
        control.storyLine("You are on the beach again.", 1.5)
        control.storyLine("You check your watch, and the small box reads 3/14/22.", 3)
        control.storyLine("Of course it does.", 3)
      else:
        control.storyLine("You open your eyes, not surprised by what you see.", 2)
        control.storyLine("Sand.", 2)
        control.storyLine("You already know what your watch will read so you don't even bother checking.", 3)
      control.dots()

    #The loop is wearing you down
    if insanityLevel >= 15:
      control.storyLine("Your hands won't stop shaking. You can't keep doing this much longer.", 3)
    elif insanityLevel >= 9:
      control.storyLine("Something in the back of your mind feels... frayed.", 3)

    if journal:
      control.storyLine("At least you still remember what you learned on the days before. (type \"journal\" to review it)", 3)

"""
---------------------------------------------------------------------------------
                                  Story Functions
---------------------------------------------------------------------------------
"""
class story:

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

  def startStory():
    global hour
    global tHour
    global setting
    global deathCount

    while True:
      #Event 1
      control.storyLine("A pang of hunger hits your stomach, and you feel like you haven't eaten for days.", 3)
      control.storyLine("You realize that if you want to survive, you need to start moving.", 3)
      control.storyLine("You need food and a way off of this island.", 3)
      control.storyLine("Food is definitely a priority. However, you don't recognise any plants here.", 3)
      control.storyLine("You need to hunt, but you don't have any hunting weapons.", 3)
      control.storyLine("Looks like you'll have to make some.", 4)

      print("\n\nYou can make 3 actions.")
      for i in range(3):
        general.action()
        print("\n")
        control.wait(2)
      print("You have used your 3 actions.")
      control.wait(1)

      control.pause()

      control.timeKeeping()

      #Event 2
      control.clear()

      control.storyLine("As time passes, you realize that simply surviving isn't enough.", 3)
      control.storyLine("You need to figure out who you are, where you are, how you got here, and how to get back to civilization.", 3)
      control.storyLine("You should probably start by exploring.", 3)

      while True:
        choice = control.safeInput("Where do you want to go? \nThe beach or forest?", "beach", "forest")
        if choice == "beach":
          control.storyLine("\nYou decide to stay on the beach for a little longer.\n", 2)
          general.action()
          control.timeKeeping()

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
      mechanics.combat()
      control.timeKeeping()

      #Event 3
      control.clear()

      control.storyLine("\nYou look around and are met with unfamiliar surroundings.", 3)
      control.storyLine("\nThat fight had led you pretty far from the beach.", 3)
      control.storyLine("You can't even see it from between the trees anymore.", 3)
      control.storyLine("Nor can you feel the gentle breeze that blew from its direction.", 3)
      control.storyLine("You've lost your sense of direction, and need to choose a path to follow.", 3)

      while True:
        choice = control.safeInput("Which way do you want to go?\nLeft or right?", "left", "right")
        correctChoice = random.randint(1,3)
        if correctChoice == 1 or correctChoice == 2:
          correctChoice = "left"
        else:
          correctChoice = "right"

        if choice == correctChoice:
          break
        else:
          control.storyLine("You turn to the " + choice + " and begin walking.", 3)
          mechanics.combat()
          control.storyLine("You are lost again and need to choose a direction to travel in.", 3)
          continue
      control.storyLine("You turn to the " + choice + " and begin walking.", 3)
      control.storyLine("You walk deeper and deeper into the forest, and have a feeling that you're not going towards the beach.", 3)

      control.storyLine("After a while, you decide to take a break, but you want to do something useful.", 3)

      general.action()
      control.pause()

      control.storyLine("\nAfterwards, you continue to walk.", 3)
      control.storyLine("Eventually, you hear something rustling about 10 feet from your current location.", 3)
      control.storyLine("You hear voices coming from that direction. Human voices.", 3)
      control.storyLine("You crouch and look closer.", 3)

      choice = control.safeInput("Do you want to run or investigate", "run", "investigate")

      control.timeKeeping()

      if choice == "run":
        control.storyLine("\nYou turn around and flee. It's better that you don't get involved.", 3)
        control.storyLine("However, your movement alerts the tribesmen, and thinking that you are an animal, they cast their spears and arrows in your direction.", 3)
        control.storyLine("You are hit in three spots and you fall to the ground.", 3)
        control.storyLine("You hear alarmed voices as the hunting party catches up to you, but your vision is already going black.", 3)
        control.die("fled_hunters")

      else:
        control.storyLine("\nYou slowly creep towards the group of people. They are wearing tribal clothing and are carrying hunting equipment.", 3)

        choice = control.safeInput("What do you want to do?\nFight or talk?", "fight", "talk")
        break

    if choice == "fight":
      story.branch1()
    else:
      story.branch2()


  def elderStory():
    control.storyLine("\nYou ask him where his watch went.", 3)
    control.storyLine("The old man goes very still. Then he smiles, sadly, and sits down on a log beside you.", 3)
    control.storyLine("\"So it has happened again,\" he says quietly.", 3)
    control.storyLine("\"I was not born here. I washed up on that same beach, a long, long time ago.\"", 3)
    control.storyLine("\"I had nothing but my clothes and a brass watch. And every morning, the same day began again.\"", 3)
    control.storyLine("\"I lived that day more times than I can count. I scratched every one of them into the wall of a cave.\"", 3)
    control.storyLine("\"In the end I fought the beast on the mountain and threw the watch into the fire. And the days moved on.\"", 3)
    control.storyLine("He looks down at his empty wrist.", 3)
    control.storyLine("\"But I was in such a hurry to be free that I never looked inside it.\"", 3)
    control.storyLine("\"Whoever I was before the beach... burned with it. I have wondered about him every day since.\"", 3)
    control.storyLine("He grips your arm with surprising strength.", 3)
    control.storyLine("\"Look inside it before the fire takes it. Do not make my mistake.\"", 3)
    general.learn("secret")

  def trueEnding():
    global secretEnding
    control.storyLine("\nYou turn the watch over in your bloody fingers.", 3)
    control.storyLine("Along the edge of the brass case, almost invisible, is a tiny catch.", 3)
    control.storyLine("You press it with your thumbnail. The back of the watch swings open with a soft click.", 3)
    control.dots(3)
    control.storyLine("Folded inside is a small photograph, water-stained but still whole.", 3)
    control.storyLine("A family stands on the deck of a sailboat, squinting into the sun and laughing.", 3)
    control.storyLine("You are in the middle of them.", 3)
    control.storyLine("On the back, in neat handwriting: \"Happy birthday! So you never lose track of time. 3/14/22\"", 4)
    control.storyLine("\nAnd just like that, it all comes rushing back.", 3)
    control.storyLine("Your name. Your home. The birthday trip. The storm that came out of nowhere.", 3)
    control.storyLine("The wave that threw you overboard, and the water closing over your head.", 3)
    control.storyLine("It was the watch. Ever since that wave, it had been holding on to that day, refusing to let it end.", 3)
    control.storyLine("Holding on to the last day you were with them.", 4)
    control.dots(3)
    control.storyLine("You take the photograph out, and slip it into your pocket.", 3)
    control.storyLine("Then you stand up and throw the watch into the volcano.", 3)
    control.storyLine("It flashes once, brilliant and white, and is gone.", 3)
    control.storyLine("\nThe next morning, your watch-less wrist feels light. The date on the island is finally, simply, tomorrow.", 3)
    control.storyLine("When you tell the old man what you found, he cries, and laughs, and hugs you for a very long time.", 3)
    control.storyLine("The village gives you a canoe and food, and the best of their sailors take you to where the big ships pass.", 3)
    control.storyLine("A cargo ship picks you up two days later.", 3)
    control.dots(3)
    control.storyLine("\nThe first thing you do on dry land is find a phone.", 3)
    control.storyLine("You know the number by heart. You always did.", 3)
    control.storyLine("Someone picks up on the second ring, and you hear them start to cry when you say your name.", 4)
    control.storyLine("You are going home. And you remember every bit of the way.", 4)

    control.clear()
    print("You unlocked the secret ending:\n")
    print(r"""
     +------------------------------------------------------------+
     |                                                            |
     |        ___        _  _      ___  _           _             |
     |       | __| _  _ | || |    / __|(_) _ _  __ | | ___        |
     |       | _| | || || || |   | (__ | || '_|/ _|| |/ -_)       |
     |       |_|   \_,_||_||_|    \___||_||_|  \__||_|\___|       |
     |                                                            |
     +------------------------------------------------------------+
""")
    secretEnding = True
    print("You broke the loop, AND you remembered who you were.")
    print("You lived through " + str(day) + " day(s) and died " + str(deathCount) + " time(s) to get here.")
    print("Endings found: " + str(endingCount) + "/3 (+ the secret ending)\n")
    choice = control.safeInput("Do you want to quit or play again?", "quit", "play again")
    raise RunOver("replay" if choice == "play again" else "quit")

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
      control.storyLine("You get up and approach the group quickly and aggressively, hoping to steal some of their weapons and supplies.", 3)
      control.storyLine("However, you underestimated the group's size.", 3)
      control.storyLine("It is a hunting party of around 7-8 people.", 3)
      control.storyLine("You try attacking one now that you've already come this far, but someone hits you on the head with something blunt.", 3)
      control.storyLine("You black out immediately.", 3)
      control.dots(7)

      control.advanceTime(6, 1)
      setting = "village"
      control.storyLine("You wake up, tied to a wooden pole, your head pounding.", 3)
      control.storyLine("You are in a small village, with people in tribal clothing bustling about, doing their daily chores. Some cast you curious glances.", 3)
      control.storyLine("You look to the center of the camp. A group of tribesmen seem to be constructing a large fire.", 3)
      control.storyLine("You feel around and you realize that the tribespeople took everything you had.", 3);

      if "Stone Knife" in inventory:
        inventory = ("Stone Knife",)
        control.storyLine("However, they seem to have missed the small stone knife you made.", 3)
        control.storyLine("You use your knife to cut yourself free, and you run towards the village entrance.", 3)
        control.storyLine("On the way, you grab a leather tunic and a bone spear.", 3)
        if sticks or stone or vines or turtleShell:
          control.storyLine("You also snatch up your bundle of gathered materials. The tribe had tossed it aside as worthless.", 3)
        weapon = "Bone Spear"
        weaponDMG = 3
        invArmor = "Leather Tunic"
        armor = 1

        control.storyLine("You make it out of the village, but you hear shouts and footsteps thundering behind you.", 3)
        general.learn("knife")
        control.timeKeeping()
        setting = "forest"

      else:
        control.storyLine("You struggle helplessly against your bonds trying to get out. If only you had a way to cut them.", 3 )
        control.storyLine("Eventually you feel the wooden pole being picked up.",3 )
        control.storyLine("Realizing what was about to happen, you struggle and kick, but it's no use.", 3)
        control.storyLine("The pole is hoisted up, and thrown into the fire, taking you along with it.", 3)
        control.storyLine("You let out screams of agony as you watch your skin begin to burn and shrivel.", 3)
        control.storyLine("This is the end for you. Here is where you die.", 3)
        control.storyLine("The pain overwhelms you and everything goes black.", 3)
        control.die("burned")

      #Event 5a
      control.wait(1)
      control.clear()
      control.storyLine("As you run, you realize you need to lose the tribe, at least for a little while.", 3)
      choice = control.safeInput("Which way do you want to go?\nStraight, right, or left?", "straight", "right", "left")
      if choice == "straight":
        control.storyLine("The tribespeople know this forest better than you.", 3)
        control.storyLine("They chase you for a while, gaining on you slowly but surely.", 3)
        control.storyLine("Eventually one of them gets within throwing distance of you.", 3)
        control.storyLine("The tribesman draws back his hand and throws his spear straight at your back.", 3)
        control.storyLine("It burrows itself into your body and you see a tip protruding from the right side of your chest.", 3)
        control.storyLine("Seconds later another appears where your heart was supposed to be.", 3)
        control.storyLine("You fall to the ground, blood gurgling from your lips.", 3)
        control.storyLine("You curse your idiocy as everything goes black.", 3)
        control.die("ran_straight")
      elif choice == "left":
        control.storyLine("You turn left and run straight into a tree.", 3)
        control.storyLine("So much for getting away.", 3)
        control.storyLine("Your head is spinning as you get up, and you wobble a few steps, trying to continue running.", 3)
        control.storyLine("However, the tribesmen had caught up to you while you had been dazed.", 3)
        control.storyLine("One of them threw their spear at your heart while the other shot an arrow at your neck.", 3)
        control.storyLine("You don't even know which one killed you first.", 3)
        control.die("ran_left")
      else:
        control.storyLine("You look back and see glimpses of the tribesmen through the trees.", 2.5)
        control.storyLine("You realize that they will soon outrun you, so while they are still far enough away that they can't see you properly, you throw yourself to the right.", 4)
        control.storyLine("You land in a patch of bushes, and a half a minute later, you hear footsteps thunder past you.", 2.5)
        control.storyLine("You wait until you can no longer hear their footsteps.",2)
        control.dots(3)
        control.storyLine("Once you can no longer hear your pursuer's footsteps, you keep running on your new path to the right.", 3)
        control.storyLine("You eventually end up on an unfamiliar beach.", 3)
        control.timeKeeping()
        setting = "beach"

      #Event 6a
      control.storyLine("You have a little bit of time to make final preparations before you leave this island.", 3)
      general.action()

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
          control.die("no_vines")
      else:
        control.storyLine("Your heart beats rapidly as you realize that you need to build a raft to get off of this island.", 3)
        control.storyLine("After a few seconds, however, you realize that you don't have an ax.", 3)
        control.storyLine("You mentally kick yourself for not being better prepared.", 3)
        control.storyLine("Then, you hear shouting coming through the trees.", 3)
        control.storyLine("The tribesmen had tracked you.", 3)
        control.storyLine("You try running, but a few seconds later, multiple spears and arrows pepper your back.", 3)
        control.storyLine("You fall to the ground, struggling for breath as your life's blood seeps into the sand.", 3)
        control.storyLine("You go still and everything goes black.", 3)
        control.die("no_ax")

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
    global askedElder

    control.clear()
    while True:
      #Event 4b
      control.storyLine("You approach cautiously, your hands in the air to show that you don't have anything with you.", 3)
      control.storyLine("The moment you appear in the clearing the hunting party was resting in, four bows are aimed at your chest.", 3)
      control.storyLine("You speak slowly and carefully, saying that you mean no harm.", 3)
      control.storyLine("They seem to get the message, and lower their bows.", 3)

      setting = "village"
      control.storyLine("They gather around you, and escort you all the way back to their village, bringing along the animals they hunted.", 3)

      control.dots(3)

      control.storyLine("You are taken straight to the village leader.", 3)
      control.storyLine("He explains that he and a few of the elders had met an English-speaking man who had washed up on their island in the past.", 3)
      control.storyLine("He allows you to become part of the tribe, and introduces you to the rest of the village.", 3)
      control.storyLine("You are given a small hut to live in, which is fairly generous seeing that they had just met you.", 3)

      if day == 1:
        control.storyLine("However, there is something not quite right about this island, and you want to explore to figure out what that thing is.", 3)
      else:
        control.storyLine("However, there is still the issue of the time loop. All of this will be reset by the end of the day.", 3)

      control.timeKeeping()

      #Event 5b
      choice = control.safeInput("\nWhere do you want to go? To the forest, or the village?", "village", "forest")

      if choice == "village":
        control.storyLine("You wander the village, looking for anything useful to help you.", 3)
        control.storyLine("You realize that this is your home now, and that you should try to help.", 3)
        control.storyLine("As you prepare to leave to search for clues, an old man calls out to you, in English.", 3)
        control.storyLine("He must be one of the elders that the leader had spoken of.", 3)
        control.storyLine("The man says that he can tell that you are about to do something to help this island and its people greatly, and that he wants to aid you.", 3)
        control.storyLine("He gives you a Magic Tunic (+5 armor, +5 heal) and a Magic Spear (+8 attack, +5 focus).", 3)
        weapon = "Magic Spear"
        weaponDMG = 8
        invArmor = "Magic Tunic"
        armor = 5
        general.learn("elder")
        control.dots(3)

        #Only someone who has seen the cave on an earlier day knows what to ask
        if "mural" in journal:
          control.storyLine("As he fastens the tunic around your shoulders, you notice a pale band of skin around his left wrist.", 3)
          control.storyLine("The kind of mark a watch leaves after being worn for years.", 3)
          choice = control.safeInput("\nDo you ask him about the watch, or leave?", "ask", "leave")
          if choice == "ask":
            story.elderStory()
            askedElder = True
        control.storyLine("You thank the old man and leave the village.", 3)
        control.timeKeeping()
      else:
        pass

      control.storyLine("You travel through the forest for a while, and you notice that it is getting a little misty.", 3)
      control.storyLine("The trees begin looking old, black, and gnarled.", 3)
      setting = "mysterious forest"
      control.storyLine("Suddenly, something comes crashing through the forest.", 3)
      mechanics.combat()

      control.timeKeeping()

      #Event 6b
      control.storyLine("Your fight brought you deeper into the forest.", 3)
      control.storyLine("You see a small cave entrance in a nearby rock face. There might be something useful in there.", 3)

      while True:
        choice = control.safeInput("\nWhere do you want to explore?\nThe cave or the forest?", "cave", "forest")
        if choice == "cave":
          break
        elif choice == "forest":
          control.storyLine("You decide to explore the forest a little more.", 3)
          mechanics.combat()
          control.advanceTime(1, 1)
        break

      control.storyLine("You look inside the cave, and find odd markings on the wall.", 3)

      if "mural" in journal:
        control.storyLine("You don't need to look closely. You've seen these walls before.", 3)
        control.storyLine("The grove. The bowing figures. The tally marks. And the burning wristwatch.", 3)
      else:
        control.pause("Inspect more closely (ENTER)")
        control.storyLine("It seems to be a map of how to get to a grove in the forest.", 3)
        control.storyLine("You don't quite understand how this could help you.", 3)
        control.pause("Inspect more closely (ENTER)")
        control.storyLine("Further along, crude figures kneel before an enormous four-legged beast with burning eyes.", 3)
        control.storyLine("It is standing on top of a mountain. Or maybe a volcano.", 3)
        control.pause("Inspect more closely (ENTER)")
        control.storyLine("Near the floor, someone has scratched rows and rows of tally marks into the rock.", 3)
        control.storyLine("Hundreds of them. As if someone was counting days.", 3)
        control.storyLine("Or counting the same day, over and over again.", 3)
        control.pause("Inspect more closely (ENTER)")
        control.storyLine("\nAha! You found something different. There is a depiction of an analog wristwatch on fire. The watch looks vaguely familiar...", 3)
        control.storyLine("You look at the watch on your wrist. It is identical to the watch in the image on the wall.", 3)
        general.learn("mural")
      control.storyLine("You know what you must do. You go outside and look over the trees.", 3)
      control.storyLine("You see a tall volcano in the center of the island, and make your way towards it.", 3)
      control.storyLine("On the way, you decide to take a break, but you want to do something useful.\n", 3)

      general.action()

      control.pause()
      control.timeKeeping()
      control.clear()

      #Event 7b
      control.storyLine("Afterwards, you continue towards the volcano and begin to climb.", 3)

      setting = "volcano"
      control.storyLine("Eventually, you reach the top and when you are about 20 feet from the lip of the volcano, you begin to take off the watch.", 3)
      control.storyLine("The moment you do so, you hear a loud roar boom through the forest, and a massive beast bounds out of the trees.", 3)
      control.storyLine("You need to fight it so that you can get the watch into the volcano.", 3)

      mechanics.combat()

      control.storyLine("Your body dripping with blood, both the beast's and your own, you drop to your knees, exhausted.", 3)
      control.storyLine("You pick that wretched watch up from where you dropped it.", 3)

      if askedElder or "secret" in journal:
        control.storyLine("The old man's words echo in your head. Look inside it before the fire takes it.", 3)
        choice = control.safeInput("\nDo you open the watch, or throw it into the volcano?", "open", "throw")
        if choice == "open":
          story.trueEnding()

      control.storyLine("You toss it into the volcano.", 3)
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

      control.storyLine("You lean back into the bed of furs and cloth, making yourself comfortable.", 3)
      control.storyLine("You fall asleep immediately, content.", 3)

      control.dots(5)
      break
    endings.newBeginningsEnding()

"""
-----------------------------------------------------------------
                          Game Endings
-----------------------------------------------------------------
"""
class endings:
  def allEndings():
    print("\nYou have unlocked all of the endings!")
    print("Days lived: " + str(day) + "  |  Deaths: " + str(deathCount) + "  |  Times the watch reset the day: " + str(restarts))
    if not secretEnding:
      print("\nBut you still don't know who you were. Somewhere on this island, someone else does...")
    print("Thank you for playing!\n")
    choice = control.safeInput("Do you want to quit or play again?", "quit", "play again")
    raise RunOver("replay" if choice == "play again" else "quit")

  def insanityEnding():
    global endingCount
    global insanityEnding
    waitTime = 4
    subAmount = 0.2
    printCount = 0

    print("You wake up on the sand, your head spinning.")
    control.wait(2.5)
    print("Where were you again?")
    control.wait(2.5)
    print("You see sand and an ocean from your position on the ground.")
    control.wait(2.5)
    print("Ah yes, you were on an island.")
    control.wait(2.5)
    print("And for some reason the day was restarting.")
    control.wait(3)
    print("Did it really matter?")
    control.wait(3)
    print("Did anything matter?")
    control.wait(4)
    print("You lay there, confused.")
    control.wait(4)
    print("What were you thinking about again?")
    #The full spiral only plays the first time you reach this ending
    repeats = 20 if insanityEnding else 100
    if insanityEnding:
      waitTime = 1.5
    for i in range(repeats):
      printCount += 1
      control.wait(waitTime)
      print("You don't know")
      waitTime -= subAmount
      subAmount *= 1.3
      if waitTime <= 0 and printCount < 35:
        waitTime = 0.2
      elif waitTime <= 0 and printCount >= 35:
        waitTime = 0.1
    control.clear()
    print(r"""
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
   |0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|0|
   +-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
          """)
    control.wait(0.2)
    control.clear()
    print("You unlocked the:\n")

    print(r"""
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

    if insanityEnding == False:
      endingCount += 1

    insanityEnding = True

    print("\n\nYou have unlocked " + str(endingCount) + "/3 endings!")
    control.wait(3)
    if endingCount < 3:
      control.storyLine("\n\n A small corner of your mind that is still intact registers that you have been given a choice.", 3)
      control.storyLine("From whom, you don't know.", 3)
      control.storyLine("You need to choose to either let yourself spiral down into oblivion.", 3)
      control.storyLine("Or piece yourself back together and re-enter the loop.", 3)
      control.storyLine("You realize that things didn't have to go the way they did.", 3)
      control.storyLine("You could have broken the loop. You just need to take a different approach.\n", 3)
      choice = control.safeInput("Do you want to quit or continue?", "quit", "continue")
      if choice == "continue":
        control.storyLine("You brace yourself for what's about to happen.", 3)
      raise RunOver(choice)
    else:
      endings.allEndings()

  def escapeEnding():
    global endingCount
    global escapeEnding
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
    control.storyLine("Your eyes fill with tears as you recognise your family.", 3)
    control.storyLine("You are home.", 3)

    control.clear()

    print("You have unlocked the: \n")
    print(r"""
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

    if escapeEnding == False:
      endingCount += 1

    escapeEnding = True

    print("\n\nYou have unlocked " + str(endingCount) + "/3 endings!")

    if endingCount < 3:
      control.storyLine("\nHowever, in a small corner of your mind, something gives you a choice.", 3)
      control.storyLine("You don't know what it is, but you know it's real.", 3)
      control.storyLine("It tells you that things could have gone differently if you had taken a different approach.", 3)
      control.storyLine("It gives you the choice to either throw yourself back into the loop, or stay here, in relative safety.", 3)
      control.storyLine("You don't know if it would be worth it to go back, but you need to make a choice.", 3)

      choice = control.safeInput("Do you want to quit or continue?", "quit", "continue")
      if choice == "continue":
        control.storyLine("You brace yourself for what's about to happen.", 3)
      raise RunOver(choice)
    else:
      endings.allEndings()

  def newBeginningsEnding():
    global endingCount
    global newBeginningsEnding

    control.storyLine("You live the rest of your life on the island.", 3)
    control.storyLine("You learn their language, customs, traditions, etc.", 3)
    control.storyLine("You live out your life, getting married and watching your children, your grandchildren, and their children grow up.", 3)
    control.storyLine("When you die, your only regret is that you never learned about your past.", 3)

    control.clear()

    print("You unlocked the:")

    print(r"""
   _  _                  ___             _              _
  | \| | ___ __ __ __   | _ ) ___  __ _ (_) _ _   _ _  (_) _ _   __ _  ___
  | .` |/ -_)\ V  V /   | _ \/ -_)/ _` || || ' \ | ' \ | || ' \ / _` |(_-<
  |_|\_|\___| \_/\_/    |___/\___|\__, ||_||_||_||_||_||_||_||_|\__, |/__/
                                  |___/                         |___/

   ___           _  _
  | __| _ _   __| |(_) _ _   __ _
  | _| | ' \ / _` || || ' \ / _` |
  |___||_||_|\__,_||_||_||_|\__, |
                            |___/

""")

    if newBeginningsEnding == False:
      endingCount += 1

    newBeginningsEnding = True

    print("\n\nYou have unlocked " + str(endingCount) + "/3 endings!")

    if endingCount < 3:
      control.storyLine("\n As you lie on your deathbed, something in a small corner of your mind, gives you a choice.", 3)
      control.storyLine("You don't know what it is, but you know it's real.", 3)
      control.storyLine("It tells you that things could have gone differently if you had taken a different approach.", 3)
      control.storyLine("Perhaps you could have regained your memory...", 3)
      control.storyLine("It gives you the choice to either throw yourself back into the loop, or stay here, dying peacefully.", 3)
      control.storyLine("You don't know if it would be worth it to go back, but you need to make a choice.", 3)

      choice = control.safeInput("Do you want to quit or continue?", "quit", "continue")
      if choice == "continue":
        control.storyLine("You brace yourself for what's about to happen.", 3)
      raise RunOver(choice)
    else:
      endings.allEndings()



"""
-----------------------------------------------------------------
                          Running the game
-----------------------------------------------------------------
"""
def newGame():
  #Resets everything, including the things that normally survive the loop
  global deathCount, restarts, insanityLevel, endingCount
  global insanityEnding, newBeginningsEnding, escapeEnding, secretEnding
  secretEnding = False
  deathCount = 0
  restarts = 0
  insanityLevel = 0
  endingCount = 0
  insanityEnding = False
  newBeginningsEnding = False
  escapeEnding = False
  journal.clear()
  seenLines.clear()
  mechanics.resetDay()

def main():
  global deathCount, restarts, insanityLevel
  titleScreen()
  firstDay = True
  lastReason = "death"

  #Every pass through this loop is one day on the island
  while True:
    try:
      if firstDay:
        firstDay = False
        story.intro()
      else:
        control.clear()
        mechanics.dayRestart(lastReason)
      story.startStory()

    except LoopReset as reset:
      #The day ended: a death, starvation, or the watch reaching 6:00 AM again
      if reset.reason == "starved":
        deathCount += 1
      elif reset.reason == "dawn":
        restarts += 1
      mechanics.dayEnds(reset.reason, reset.cause)
      lastReason = reset.reason

    except RunOver as over:
      #An ending was reached
      if over.choice == "quit":
        print("\nThe island fades away. Thanks for playing!")
        print("(Days lived: " + str(day) + "  |  Deaths: " + str(deathCount) + "  |  Endings: " + str(endingCount) + "/3" + (" + secret" if secretEnding else "") + ")\n")
        return
      elif over.choice == "continue":
        #Re-entering the loop counts as another day
        insanityLevel = 0
        restarts += 1
      else:
        newGame()
        titleScreen()
        firstDay = True

if __name__ == "__main__":
  try:
    main()
  except (KeyboardInterrupt, EOFError):
    print("\n\nYou close your eyes and let the island fade away. Goodbye!\n")
  except RunOver:
    #"quit" typed on the title screen
    print("\nThe island fades away. Thanks for playing!\n")
