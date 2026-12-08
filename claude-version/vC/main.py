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
import re
import textwrap

try:
  import select
  import termios
except ImportError:  # Not available on every platform; the game still works without them
  select = None
  termios = None

#Set ISLAND_FAST=1 in the environment to skip all story delays (useful for testing)
FAST = os.environ.get("ISLAND_FAST") == "1"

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
rememberEnding = False

#Player Inventory
weapon = None
invArmor = None
inventory = ("Wristwatch",)
sticks = 0
stone = 0
vines = 0
turtleShell = 0

textDisplay = ""

#Things you have learned. Unlike everything else, these survive the loop.
journal = []

#How the current day ended, used to pick the right wake-up text
lastCause = None

#Scenes the player has already watched in an earlier loop
seen = set()

#The way through the forest. The island is the same every loop, so this
#is decided once per playthrough.
forestPath = random.choice(("left", "right"))


class DayOver(Exception):
  """Raised whenever the current day ends: death, starvation, or the day running out."""
  def __init__(self, cause):
    super().__init__(cause)
    self.cause = cause


"""
-----------------------------------------------------------------------------
                              Title Screen
-----------------------------------------------------------------------------
"""
def titleScreen():
  global textDisplay
  control.clear()
  if shutil.get_terminal_size((100, 24)).columns < 82:
    #The big title doesn't fit in narrow terminals, so use a compact one
    print(BOLD + """
      +-------------------------------------------+
      |                                           |
      |         T H E    F O R G O T T E N        |
      |                I S L A N D                |
      |                                           |
      +-------------------------------------------+
""" + RESET)
    return titleScreenText()
  print(r"""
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
          """)
  titleScreenText()


def titleScreenText():
  global textDisplay
  print("\nYou wake up on an island with no memory of how you got there.\nYou need to survive. But remember, things aren't always as they seem...\n")

  print("""===============================================================================

      How to play:
You make choices by typing one of the options you are given (the first few letters
are enough, e.g. "for" for forest). Between story events you get a limited number of
actions: rest to heal, hunt or fish for food, and gather materials to craft tools and
weapons. Hunger rises as time passes, so keep yourself fed.

Checking your status, inventory, or journal never costs an action.
Type "mode" at any prompt to change how text is displayed.
If you are ever confused about the choices you are given, type "help".
Type "quit" at almost any prompt to leave the game.

Tip: Pay attention to everything. There are many ways to lose, and only a few to win.
===============================================================================
  """)
  textDisplay = control.safeInput("What mode do you want text display to be?\n  Auto   - text plays by itself\n  Fast   - like auto, but quicker (good for replaying loops)\n  Manual - press ENTER after each line", "auto", "fast", "manual")

  #Allows the player to start the game
  control.pause("Hit enter to start the game.")


"""
---------------------------------------------------------------------------------
                                Control Functions
---------------------------------------------------------------------------------
"""
#ANSI styling helpers (every real terminal understands these)
DIM = "\033[2m"
BOLD = "\033[1m"
RED = "\033[31m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
GREEN = "\033[32m"
RESET = "\033[0m"
ANSI_CODES = re.compile(r"\x1b\[[0-9;]*m")
if os.environ.get("NO_COLOR"):
  DIM = BOLD = RED = YELLOW = CYAN = GREEN = RESET = ""

class control:
  def clear():
    #Used to clear the console to improve playability
    print("\033[2J\033[H", end="", flush=True)

  def sleep(seconds):
    if FAST:
      return
    #While waiting, hide anything the player types so stray ENTER presses
    #don't leave blank lines behind (they are thrown away before the next prompt)
    old = None
    if termios is not None and sys.stdin.isatty():
      try:
        old = termios.tcgetattr(sys.stdin)
        quiet = termios.tcgetattr(sys.stdin)
        quiet[3] &= ~termios.ECHO
        termios.tcsetattr(sys.stdin, termios.TCSANOW, quiet)
      except (termios.error, OSError, ValueError):
        old = None
    try:
      time.sleep(seconds)
    finally:
      if old is not None:
        try:
          termios.tcsetattr(sys.stdin, termios.TCSANOW, old)
        except (termios.error, OSError, ValueError):
          pass

  def flushInput():
    #Throws away anything typed while text was printing, so that an impatient
    #ENTER press doesn't accidentally skip a line or answer the next question
    if termios is not None and sys.stdin.isatty():
      try:
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
      except (termios.error, OSError, ValueError):
        pass

  def ask(prompt):
    control.flushInput()
    try:
      return input(prompt)
    except EOFError:
      control.quitGame()

  def quitGame():
    print("\n\nThe island fades away... Thanks for playing!\n")
    sys.exit(0)

  def safeInput(string, *choices):
    global textDisplay
    #choices are the possible valid inputs; at least one is required.
    #A unique beginning of a choice (like "for" for "forest") is also accepted.
    while True:
      safeString = control.ask(string + "\n> ").lower().strip()
      if safeString in choices:
        return safeString
      #Free commands that work at (almost) any prompt
      if safeString not in choices and not any(c.startswith(safeString) for c in choices if safeString):
        if safeString in ("status", "stats"):
          general.playerStatus()
          continue
        if safeString in ("inventory", "inv", "i"):
          general.invStatus()
          continue
        if safeString in ("journal", "j"):
          general.showJournal()
          continue
        if safeString == "mode":
          textDisplay = control.safeInput("Switch text display to auto, fast, or manual?", "auto", "fast", "manual")
          print(DIM + "Text display is now " + textDisplay + "." + RESET + "\n")
          continue
        if safeString == "help":
          print(DIM + "Type one of: " + ", ".join(choices) + "\nYou can also check your status, inventory, or journal at any time, type mode to change\nthe text speed, or type quit to leave." + RESET + "\n")
          continue
      if safeString in ("quit", "exit") and "quit" not in choices:
        confirm = control.ask("Are you sure you want to quit? Your progress will be lost. (yes/no)\n> ").lower().strip()
        if confirm in ("y", "yes"):
          control.quitGame()
        continue
      if safeString:
        matches = [c for c in choices if c.startswith(safeString)]
        if len(matches) > 1 and "help" in matches:
          matches.remove("help")
        if len(matches) > 1:
          #e.g. "coll" matches both "collect" and "collect resources", which mean the same thing
          shortest = min(matches, key=len)
          if all(m.startswith(shortest) for m in matches):
            matches = [shortest]
        if len(matches) == 1:
          return matches[0]
      print(DIM + "Invalid input. Please type one of: " + ", ".join(choices) + RESET + "\n")

  def clockString(h):
    #h is the number of hours since 6:00 AM
    clock = (6 + h) % 24
    m = "AM" if clock < 12 else "PM"
    shown = clock % 12
    if shown == 0:
      shown = 12
    return str(shown) + ":00 " + m

  def timeKeeping(steps = 1, hungerSteps = None):
    #Each step is 2 hours. Hunger rises by 1 per step unless told otherwise.
    global hour
    global tHour
    global hunger

    if hungerSteps is None:
      hungerSteps = steps
    hour += 2 * steps
    hunger += hungerSteps
    tHour = control.clockString(hour)

    if hunger >= 20:
      raise DayOver("starved")
    if hour >= 24:
      raise DayOver("night")

    print(DIM + "\n(Time passes. Your watch reads " + tHour + ".)" + RESET)
    if hunger >= 17:
      print(RED + "Your stomach cramps painfully. You are starving, and won't last much longer without food." + RESET)
    elif hunger >= 15:
      print(YELLOW + "Your stomach growls loudly. You really need to find something to eat." + RESET)
    if hour == 12:
      print(DIM + "The sun is beginning to set." + RESET)
    elif hour >= 18:
      print(DIM + "It is the dead of night. The watch ticks on, louder than it should." + RESET)

  def wrap(string):
    #Wraps long lines at word boundaries to fit the terminal
    width = max(40, min(shutil.get_terminal_size((80, 24)).columns - 1, 100))
    return "\n".join(textwrap.fill(part, width) if len(ANSI_CODES.sub("", part)) > width else part
                     for part in string.split("\n"))

  def storyLine(string, delay):
    string = control.wrap(string)
    if textDisplay in ("auto", "fast"):
      print(string)
      #Blend the scripted delay with an estimate of reading time for this line
      readingTime = 1.0 + len(ANSI_CODES.sub("", string).strip()) / 30
      wait = min(6, (delay + readingTime) / 2)
      control.sleep(wait * 0.45 if textDisplay == "fast" else wait)
    else:
      control.ask(string + DIM + " (ENTER)" + RESET)

  def pause(string = "Hit enter to continue"):
    control.ask(DIM + string.strip("\n") + RESET + "\n")

  def dots(n):
    for i in range(n):
      print(".")
      control.sleep(0.8)

  def scene(key, lines, brief):
    #Plays the full text the first time a scene is seen, and a shorter
    #version on later loops, so repeating the day doesn't mean rereading everything
    if key in seen:
      lines = brief
    seen.add(key)
    for line in lines:
      control.storyLine(line, 3)

  def learn(key, text):
    #Adds an entry to the journal. The journal survives the time loop.
    for k, t in journal:
      if k == key:
        return
    journal.append((key, text))
    print(CYAN + "\n" + control.wrap("(This burns itself into your memory. New journal entry: " + text + ")") + RESET)

  def recall(key, text):
    #Shows a reminder at a decision point if the player learned something relevant before
    if control.knows(key):
      print(CYAN + "(You remember: " + text + ")" + RESET)

  def knows(key):
    return any(k == key for k, t in journal)


"""
--------------------------------------------------------------------------------
                              General Functions
--------------------------------------------------------------------------------
"""
class general:
  def statusWords():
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
    general.statusWords()
    print("\nHealth: " + health)
    print("Hunger: " + hungerStatus + DIM + "  (" + str(hunger) + "/20 - at 20 you starve)" + RESET)
    print("Insanity: " + insanityStatus)
    print("HP: " + general.num(hp) + "/20")
    print("Attack Damage: " + general.num(weaponDMG))
    print("Armor: " + str(armor))
    countdown = (DIM + "  (" + str(24 - hour) + " hours left before the day resets)" + RESET) if control.knows("loop") else ""
    print("\nWatch display: " + tHour + "    Date: 3/14/22" + countdown)
    if day > 1:
      print("Loop: " + str(day))
    print()

  def num(x):
    #Prints 4.0 as 4 but keeps 0.5 as 0.5
    if x == int(x):
      return str(int(x))
    return str(x)

  def invStatus():
    print("\nInventory: \n  Weapon: " + str(weapon) + "\n  Armor: " + str(invArmor) + "\n\n  Items:")

    #Prints all the items in the inventory
    for item in inventory:
      print("    " + item)

    print("\n  Materials:")
    counts = {"sticks": sticks, "stone": stone, "vines": vines, "turtleshell shards": turtleShell}
    shown = False
    for name in ("sticks", "stone", "vines", "turtleshell shards"):
      if counts[name] > 0:
        print("    " + name + ": " + str(counts[name]))
        shown = True
    if not shown:
      print("    (none)")
    print()

  def showJournal():
    print("\n" + BOLD + "Journal" + RESET + DIM + " - things you remember, no matter how many times the day restarts" + RESET)
    if not journal:
      print("  The pages are blank. You haven't learned anything worth remembering... yet.\n")
      return
    width = max(40, min(shutil.get_terminal_size((80, 24)).columns - 1, 100))
    for k, t in journal:
      print(textwrap.fill(t, width, initial_indent="  - ", subsequent_indent="    "))
    print()

  def action():
    #Between events the player can choose to do one action:
    #rest, hunt, or manage resources. Checking things is free.
    global hp
    while True:
      action = control.safeInput("What do you want to do?\nRest, hunt, or manage resources?  (free: status, inventory, journal, help)", "rest", "hunt", "manage resources", "status", "check status", "inventory", "journal", "help")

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
        print("You find a comfortable place to rest, sit down, lean back, and close your eyes.")
        control.sleep(2)

        #Doesn't allow the user to heal to an amount over 20
        healed = min(10, 20 - hp)
        hp += healed
        if healed > 0:
          print("You rested and gained " + general.num(healed) + " hp! (" + general.num(hp) + "/20)")
        else:
          print("You were already at full health, but the rest was nice.")
        break

      #If the user chooses to hunt
      elif action == "hunt":
        #You can only hunt if you have the weapons
        if weapon not in ("Wooden Spear", "Stone Spear", "Bone Spear", "Magic Spear") and "Bow" not in inventory:
          print("You don't have any hunting weapons. A spear lets you fish, and a bow lets you hunt.\n")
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
You now have to choose an action. These 3 each use up the action:
  rest - Restore up to 10 HP
  hunt - Hunt with a bow or fish with a spear; catching something eases your hunger
  manage resources - Gather materials and craft items (2 steps)

These are free and can be used as often as you like:
  status    - Your health, hunger, insanity, HP, attack damage, armor, and the time
  inventory - Your weapon, armor, items, and materials
  journal   - Things you've learned that carry over when the day restarts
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
    canFish = weapon in ("Wooden Spear", "Stone Spear", "Bone Spear", "Magic Spear")

    #The user selects hunting or fishing (only asks if they can do both)
    if canHunt and canFish:
      choice = control.safeInput("Do you want to hunt (bow) or fish (spear)?", "hunt", "fish")
    elif canHunt:
      choice = "hunt"
    else:
      choice = "fish"

    if choice == "hunt":
      print("You find an area in the forest that seems like it would be good for hunting.\n")
      ranimal = random.choice(("deer", "rabbit", "duck", "boar"))
      hWeapon = "bow"
    else:
      print("You find a nearby stream that looks like it would be good for fishing.\n")
      ranimal = random.choice(("fish", "fish", "turtle"))
      hWeapon = "spear"

    #How full each animal makes you, and how long you have to react (seconds)
    food = {"deer": 4, "rabbit": 2, "duck": 3, "boar": 5, "fish": random.randint(2, 3), "turtle": 3}
    window = {"deer": 1.4, "rabbit": 1.1, "duck": 1.2, "boar": 1.5, "fish": 1.3, "turtle": 1.7}[ranimal]

    article = "an" if ranimal[0] in "aeiou" else "a"
    if ranimal == "fish":
      print("You spot a fish darting through the water.\n")
    else:
      print("You spot " + article + " " + ranimal + ".\n")
    control.sleep(1)

    if hWeapon == "bow":
      print("You slowly draw back your bow and hold your breath...")
    else:
      print("You slowly raise your spear and wait...")
    print(DIM + "Press ENTER the moment you see " + RESET + BOLD + "NOW!" + RESET + DIM + " Not before." + RESET + "\n")

    control.flushInput()
    delay = random.uniform(2, 6)
    early = False
    canWatch = select is not None and sys.stdin.isatty() and not FAST
    if canWatch:
      #Watches for an ENTER press while waiting, so pressing early counts as a miss
      try:
        ready, _, _ = select.select([sys.stdin], [], [], delay)
        if ready:
          sys.stdin.readline()
          early = True
      except (OSError, ValueError):
        control.sleep(delay)
    else:
      control.sleep(delay)

    if early:
      if hWeapon == "bow":
        print("You loosed your arrow too early!")
      else:
        print("You threw too early!")
      print("The " + ranimal + " got away.\n")
      return

    print(BOLD + YELLOW + "\n          >>>  NOW!  <<<\n" + RESET)
    start = time.time()
    try:
      input()
    except EOFError:
      control.quitGame()
    reactionTime = time.time() - start

    if reactionTime > window and not FAST:
      print("Too slow! The " + ranimal + " got away. (" + str(round(reactionTime, 2)) + "s)\n")
      return

    timing = "" if FAST else " (" + str(round(reactionTime, 2)) + "s)"
    if hWeapon == "bow":
      print("Your arrow flies true. You hit the " + ranimal + "!" + timing)
    else:
      print("Your spear strikes the " + ranimal + "!" + timing)
    print("You cook the " + ranimal + " over a small fire and eat. It eases your hunger.")
    hunger = max(0, hunger - food[ranimal])
    if ranimal == "turtle":
      r = random.randint(2, 4)
      turtleShell += r
      print("You also salvage " + str(r) + " turtleshell shards. (+" + str(r) + ")")

    general.statusWords()
    print("You are now: " + hungerStatus + "\n")
  """
              ------------The Resource Management Mechanic-------------
  """
  #name: (cost, kind, value, description)
  RECIPES = {
    "wooden spear": ({"sticks": 4}, "weapon", 2, "2 atk, fishing"),
    "stone spear": ({"sticks": 3, "stone": 3}, "weapon", 4, "4 atk, fishing"),
    "stone dagger": ({"sticks": 1, "stone": 1}, "weapon", 1, "1 atk"),
    "stone knife": ({"sticks": 1, "stone": 1}, "tool", 0, "tool, hideable"),
    "stone ax": ({"sticks": 2, "stone": 2}, "tool", 0, "tool, chops wood"),
    "bow": ({"sticks": 2, "vines": 2}, "tool", 0, "tool, hunting"),
    "shell armor": ({"turtleshell shards": 6}, "armor", 1, "1 armor"),
  }

  def materialCount(name):
    return {"sticks": sticks, "stone": stone, "vines": vines, "turtleshell shards": turtleShell}[name]

  def spendMaterial(name, amount):
    global sticks, stone, vines, turtleShell
    if name == "sticks":
      sticks -= amount
    elif name == "stone":
      stone -= amount
    elif name == "vines":
      vines -= amount
    else:
      turtleShell -= amount

  def craftStatus(name):
    #Returns why an item can't be crafted, or None if it can
    cost, kind, value, desc = mechanics.RECIPES[name]
    title = name.title()
    if kind == "tool" and title in inventory:
      return "owned"
    if kind == "weapon" and weaponDMG >= value and weapon is not None:
      return "have better" if weaponDMG > value else "owned"
    if kind == "armor" and armor >= value:
      return "have better" if armor > value else "owned"
    for mat, amount in cost.items():
      if mechanics.materialCount(mat) < amount:
        return "need materials"
    return None

  def craftMenu():
    global weapon, weaponDMG, invArmor, armor, inventory
    while True:
      print("\nWhat do you want to craft?")
      for name, (cost, kind, value, desc) in mechanics.RECIPES.items():
        costText = " + ".join(str(n) + " " + (m.replace("sticks", "stick") if n == 1 else m) for m, n in cost.items())
        status = mechanics.craftStatus(name)
        tag = (GREEN + "[ready]" + RESET) if status is None else (DIM + "[" + status + "]" + RESET)
        print("  " + name.title().ljust(14) + costText.ljust(24) + desc.ljust(17) + tag)
      print(DIM + "Note: You never know when a tool could come in handy..." + RESET)
      craft = control.safeInput("Type the item's name, or \"back\" to go back.", *mechanics.RECIPES.keys(), "back")
      if craft == "back":
        return False
      status = mechanics.craftStatus(craft)
      if status == "need materials":
        print("You don't have sufficient materials.")
        continue
      elif status is not None:
        print("You can't craft that: " + status + ".")
        continue

      cost, kind, value, desc = mechanics.RECIPES[craft]
      title = craft.title()
      if kind == "weapon":
        weapon = title
        weaponDMG = value
      elif kind == "armor":
        invArmor = title
        armor = value
      else:
        inventory += (title,)
      print("\nYou crafted a " + title + "!")
      for mat, amount in cost.items():
        mechanics.spendMaterial(mat, amount)
        print("  -" + str(amount) + " " + mat)
      control.sleep(0.5)
      return True

  def collect():
    global sticks, stone, vines
    print("\nYou can collect 2 batches of materials (they can be the same type).")
    for i in range(2):
      word = "What" if i == 0 else "What else"
      collect = control.safeInput(word + " do you want to collect? Sticks, stone, or vines?", "sticks", "stone", "vines")
      if collect == "sticks":
        print("\nYou walk into the forest and gather a bundle of sticks that are littered on the ground.\n +2 sticks (" + str(sticks + 2) + ")")
        sticks += 2
      elif collect == "stone":
        print("\nYou look around and pick up a few different stones, some smooth, some jagged.\n +2 stone (" + str(stone + 2) + ")")
        stone += 2
      else:
        print("\nYou walk into the forest and pull down some hanging vines. They seem fresh and could be used for binding.\n +2 vines (" + str(vines + 2) + ")")
        vines += 2

  def manageResources():
    #Print the player's inventory
    general.invStatus()

    #Allow the user to make 2 steps
    print("You can do 2 things here.")
    i = 0
    while i < 2:
      choice = control.safeInput("\nWhat do you want to do? (" + str(2 - i) + " left)\nCollect resources or craft?  (free: inventory, help)", "collect resources", "collect", "craft", "inventory", "help")
      if choice in ("collect resources", "collect"):
        mechanics.collect()
        i += 1
      elif choice == "craft":
        if all(mechanics.craftStatus(n) is not None for n in mechanics.RECIPES):
          print("You don't have the materials to craft anything useful right now.")
          continue
        if mechanics.craftMenu():
          i += 1
      elif choice == "inventory":
        general.invStatus()
      else:
        print("""
You can do 2 things here. Each one is either:
  collect - Choose 2 batches of materials to collect (2 of each)
  craft   - Use your materials to craft items that help you survive
""")


  """
                    ------------The Combat Mechanic-------------
  """
  #name: hp, attack, armor, starting block, heal, focus
  ENEMIES = {
    "fox":            (5, 1, 0, 0, 0, 0),
    "wolf":           (7, 1.5, 0, 0, 0, 0.5),
    "cougar":         (12, 2, 0, 0, 0, 1),
    "bear":           (16, 4, 0, 0, 1, 1),
    "tribesman":      (15, 6, 2, 1, 0, 1),
    "goblin":         (10, 2, 1, 1, 1, 1),
    "zombie":         (12, 2, 0, 1, 3, 2),
    "beast":          (16, 6, 0, 2, 2, 2),
    "armored zombie": (12, 5, 3, 1, 3, 2),
    "armored beast":  (16, 7, 4, 3, 2, 2),
    "Guardian Beast": (50, 8, 1, 3, 5, 5),
  }

  def bar(current, maximum, width = 20):
    filled = int(round(width * max(current, 0) / maximum))
    return "[" + "#" * filled + "-" * (width - filled) + "]"

  def combat():
    global hp
    global weaponDMG
    global invArmor
    global armor
    global weapon
    global inventory

    if weapon == None:
      weaponDMG = 0.5

    if setting == "forest":
      rEnemy = random.choice(("fox", "wolf", "cougar", "bear"))
    elif setting == "tribe encounter":
      rEnemy = "tribesman"
    elif setting == "mysterious forest":
      rEnemy = random.choice(("goblin", "zombie", "beast", "armored zombie", "armored beast"))
    else:
      rEnemy = "Guardian Beast"

    eHp, eAtk, eArmor, eBlock, eHeal, eFocusAmount = mechanics.ENEMIES[rEnemy]
    initialHp = 20
    initialeHp = eHp
    eFocus = 0
    focus = 0

    cantBlock = ("fox", "wolf", "cougar", "bear")
    cantHeal = ("fox", "wolf", "cougar", "tribesman")
    cantRun = ("tribesman", "Guardian Beast")
    dropEnemies = ("goblin", "armored zombie", "armored beast")
    title = rEnemy.title()

    control.clear()
    article = "an" if rEnemy[0] in "aeiouAEIOU" else "a"
    print(BOLD + RED + "You encountered " + article + " " + rEnemy + "!" + RESET)
    flavor = {
      "fox": "It's small and scrawny, but it's hungry, and it's looking at you.",
      "wolf": "It circles you slowly, lips pulled back over yellow teeth.",
      "cougar": "It drops from a branch above and lands in a low crouch, tail twitching.",
      "bear": "It rises onto its hind legs and roars. It is enormous.",
      "tribesman": "He levels his spear at you without a word.",
      "goblin": "A hunched, grinning thing with too many teeth, a shield, and a gleaming blade.",
      "zombie": "It shambles out of the mist. Its skin is gray, and its eyes are empty.",
      "beast": "Something huge and black, with too many eyes, pushes through the gnarled trees.",
      "armored zombie": "A shambling corpse in rusted chain mail. It moves faster than it should.",
      "armored beast": "A massive creature covered in bony plates. The ground shakes when it walks.",
      "Guardian Beast": "It is the size of a house, with eyes like molten rock. It will not let you pass.",
    }[rEnemy]
    print(DIM + flavor + RESET + "\n")

    while True:
      print("  You".ljust(18) + mechanics.bar(hp, initialHp) + " " + general.num(hp) + "/" + str(initialHp) + " HP")
      print(("  " + title).ljust(18) + mechanics.bar(eHp, initialeHp) + " " + general.num(eHp) + "/" + str(initialeHp) + " HP")
      print()
      print("It's your turn.")
      block = 0

      while True:
        choice = control.safeInput("What do you want to do?\nAttack, block, heal, focus, or run?  (first letter works)", "attack", "heal", "block", "focus", "run", "help")

        #Attack
        if choice == "attack":
          atk = weaponDMG + focus
          focus = 0
          defense = eBlock + eArmor
          dealt = max(0, atk - defense)
          if dealt == 0:
            print(f"The {rEnemy} blocked your attack!\n")
          else:
            eHp = max(0, eHp - dealt)
            if defense == 0:
              print(f"You attacked the {rEnemy} for {general.num(dealt)} damage. It has {general.num(eHp)}/{initialeHp} hp remaining.\n")
            else:
              print(f"You attacked the {rEnemy}. It blocked {general.num(defense)} damage, took {general.num(dealt)}, and has {general.num(eHp)}/{initialeHp} hp remaining.\n")

          #You win if the enemy's hp reaches 0
          if eHp <= 0:
            print(BOLD + f"You defeated the {rEnemy}!" + RESET + "\n")
            control.sleep(1.5)
            #There is a 50% chance for an enemy with drops to actually drop their loot
            if rEnemy in dropEnemies and random.randint(1,2) == 1:
              if rEnemy == "goblin":
                #The goblin drops either a Steel Sword or a Shield, if you don't already have something better
                if random.randint(1,2) == 1 and weaponDMG < 6:
                  weapon = "Steel Sword"
                  weaponDMG = 6
                  print(f"You search the {rEnemy}'s body and find a Steel Sword! (6 attack)")
                elif "Shield" not in inventory:
                  inventory += ("Shield",)
                  print(f"You search the {rEnemy}'s body and find a Shield! (blocking now stops 5 damage)")
              elif rEnemy == "armored zombie" and armor < 2:
                invArmor = "Chain Mail Armor"
                armor = 2
                print(f"You search the {rEnemy}'s body and find Chain Mail Armor! (2 armor)")
              elif rEnemy == "armored beast" and armor < 4:
                invArmor = "Heavy Armor"
                armor = 4
                print(f"You search the {rEnemy}'s body and find Heavy Armor! (4 armor)")

            control.pause()
            control.clear()
            return True
          break

        #Heal
        elif choice == "heal":
          heal = 5 if invArmor == "Magic Tunic" else 2
          printHeal = min(heal, initialHp - hp)
          hp += printHeal
          print(f"You take a moment to catch your breath. You recovered {general.num(printHeal)} hp and have {general.num(hp)}/{initialHp} hp.\n")
          break

        #Block
        elif choice == "block":
          block = 5 if "Shield" in inventory else 2
          print(f"You prepare to defend. (The next attack is reduced by {block}.)\n")
          break

        #Focus
        elif choice == "focus":
          focus = 5 if weapon == "Magic Spear" else 2
          print(f"You focus on your breathing and gain +{focus} attack for your next attack.\n")
          break

        #Run
        elif choice == "run":
          if rEnemy in cantRun:
            print("\nThere's no running from this fight!\n")
            continue
          elif random.randint(1,3) == 1:
            print("\nYou try to run, but you couldn't get away!\n")
            break
          else:
            print(f"\nYou turn around and run until you can't hear anything following you.\nYou look around and can no longer see the {rEnemy}. You got away safely.")
            control.pause()
            control.clear()
            return None
        else:
          print(f"""
Attack - Deal damage equal to your attack ({general.num(weaponDMG)}) minus the enemy's armor and block
Block  - Reduce the damage of the enemy's next attack by 2 (5 if you have a shield)
Heal   - Recover 2 HP (5 if you have a Magic Tunic)
Focus  - +2 damage on your next attack (5 if you have a Magic Spear)
Run    - Try to escape the battle; doesn't always work, and some fights can't be escaped
""")

      #Moves on to enemy's turn
      control.sleep(0.8)
      print(f"It's the {rEnemy}'s turn.")
      control.sleep(0.8)
      eBlock = 0

      while True:
        eChoice = random.choice(("attack", "attack", "heal", "block", "focus"))

        #Enemy Attack
        if eChoice == "attack":
          atk = eAtk + eFocus
          eFocus = 0
          defense = block + armor
          dealt = max(0, atk - defense)
          if dealt == 0:
            print(f"You blocked the {rEnemy}'s attack!\n")
          else:
            hp = max(0, hp - dealt)
            if defense == 0:
              print(f"The {rEnemy} attacked you for {general.num(dealt)} damage. You have {general.num(hp)}/{initialHp} hp remaining.\n")
            else:
              print(f"The {rEnemy} attacked you. You blocked {general.num(defense)} damage, took {general.num(dealt)}, and have {general.num(hp)}/{initialHp} hp remaining.\n")

          #You lose if your hp reaches 0
          if hp <= 0:
            print(RED + f"You lost to the {rEnemy}." + RESET)
            control.storyLine("Your vision blurs, and everything goes black.", 2)
            if setting == "forest":
              control.learn("forest beasts", "Wild animals roam the forest past the beach. Craft a real weapon first, or run.")
            elif setting == "mysterious forest":
              control.learn("monsters", "Monsters lurk in the misty black forest. I'll need strong weapons and armor to get through.")
            elif setting == "volcano":
              control.learn("guardian", "A Guardian Beast defends the volcano. Ordinary weapons barely scratch it. Maybe someone on the island can help me.")
            raise DayOver("death")
          break

        #Enemy Heal
        elif eChoice == "heal":
          #If an enemy can't heal, or doesn't need to, it chooses another action
          if rEnemy in cantHeal or eHp == initialeHp or eHeal == 0:
            continue
          printeHeal = min(eHeal, initialeHp - eHp)
          eHp += printeHeal
          print(f"The {rEnemy} recovered {general.num(printeHeal)} hp and has {general.num(eHp)}/{initialeHp} hp.\n")
          break

        #Enemy Block
        elif eChoice == "block":
          if rEnemy in cantBlock:
            continue
          eBlock = 2
          print(f"The {rEnemy} prepared to defend.\n")
          break

        #Enemy Focus
        else:
          if eFocusAmount == 0:
            continue
          eFocus = eFocusAmount
          print(f"The {rEnemy} focused its senses and gained +{general.num(eFocusAmount)} attack for its next attack.\n")
          break

      control.sleep(0.6)
      print(DIM + "-" * 50 + RESET)


  """
           ------------The Day Restart / Time Loop Mechanic-------------
  """
  def resetDay():
    #Puts everything back the way it was at 6:00 AM on 3/14/22.
    #Only the journal, the endings, and your slipping sanity survive.
    global hp, weaponDMG, armor, hunger, health, hungerStatus, insanityStatus
    global hour, tHour, setting, weapon, invArmor, inventory
    global sticks, stone, vines, turtleShell

    hp = 20
    weaponDMG = 0.5
    armor = 0
    hunger = 10
    health = "Healthy"
    hungerStatus = "Moderately Hungry"
    insanityStatus = "Sane"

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

  def dayRestart():
    #Resets the day and prints a story passage about waking up on the beach again
    global day
    global insanityLevel

    day += 1
    mechanics.resetDay()
    control.clear()
    control.sleep(2)

    if day == 2 and lastCause == "death":
      control.storyLine("Your eyes fly open and you get up with a startled cry.", 2)
      control.storyLine("You rip off your shirt and feel for your wounds.", 2)
      control.storyLine("They're gone. Vanished. Simply not there. It makes no sense.", 3)
      control.storyLine("You should be dead. You \x1B[3mremember\x1B[0m dying.", 3)
      control.storyLine("And yet there isn't even a scar.", 3)
      control.storyLine("You check your watch to see what time it is.", 3.5)
      control.storyLine("What you see in the small box that tells the date makes your heart stop.", 4)
      control.storyLine("It reads 3/14/22.", 4)
      control.dots(3)

    elif day == 2 and lastCause == "starved":
      control.storyLine("You wake up with a gasp, clutching your stomach.", 2)
      control.storyLine("The last thing you remember is your legs giving out, the hunger gnawing at you from the inside.", 3)
      control.storyLine("But the pain is gone. You feel... the same as you did this morning.", 3)
      control.storyLine("Exactly the same.", 2)
      control.storyLine("You are lying on the same sand, on the same beach, staring at the same empty sea.", 3)
      control.storyLine("Your heart skips a beat as you look at your watch.", 3)
      control.storyLine("6:00 AM. The small box reads 3/14/22.", 4)
      control.dots(3)

    elif day == 2:
      control.storyLine("You wake up lying on sand.", 2)
      control.storyLine("You weren't here seconds ago.", 2)
      control.storyLine("Your eyes widen as you realize that seconds ago, you were at a completely different location.", 2.5)
      control.storyLine("You get up and look around. This is where you woke up yesterday.", 2.5)
      control.storyLine("But when you check your watch, you realize that you didn't wake up on this beach yesterday.", 2.5)
      control.storyLine("You woke up here today. Your heart skips a beat as you look at your watch.", 4)
      control.storyLine("The small box on your watch reads 3/14/22.", 4)
      control.dots(3)

    else:
      rString = random.randint(1, 3 if day >= 4 else 2)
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

      #The longer you are stuck, the more the island gets to you
      if insanityLevel >= 16:
        control.storyLine(RED + "The ticking of the watch is so loud. Has it always been this loud? You can't remember a time before the ticking." + RESET, 3)
      elif insanityLevel >= 12:
        control.storyLine(YELLOW + "The waves sound like they're whispering your name. Whatever your name is." + RESET, 3)
      elif insanityLevel >= 8:
        control.storyLine("Your hands are shaking. You're not sure how many more of these mornings you can take.", 3)
      control.dots(3)

    print(DIM + "[Loop " + str(day) + "]" + RESET)
    if day == 2:
      control.learn("loop", "The day repeats. Whenever I die, or the day runs out, I wake up on the beach at 6:00 AM on 3/14/22.")



"""
---------------------------------------------------------------------------------
                                  Story Functions
---------------------------------------------------------------------------------
"""
class story:

  def intro():
    control.clear()
    control.storyLine("You wake up lying on sand. You get up and look around, not recognizing your surroundings.", 3)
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
    #Plays through one day. Returns the player's choice at an ending
    #("continue", "quit", or "play again"), or raises DayOver if the day ends early.
    global setting

    while True:
      #Event 1
      control.scene("event1", [
        "A pang of hunger hits your stomach, and you feel like you haven't eaten for days.",
        "You realize that if you want to survive, you need to start moving.",
        "You need food and a way off of this island.",
        "Food is definitely a priority. However, you don't recognize any plants here.",
        "You need to hunt, but you don't have any hunting weapons.",
        "Looks like you'll have to make some."], [
        "The same pang of hunger hits your stomach. The same empty sea stretches out before you.",
        "You need food, weapons, and a way off of this island. Again."])
      if journal:
        print(DIM + "(You remember things from previous loops. Type \"journal\" to review them.)" + RESET)

      print("\n\nYou can make 3 actions.")
      for i in range(3):
        print(DIM + "[Action " + str(i + 1) + " of 3]" + RESET)
        general.action()
        print()
        control.sleep(1)
      print("You have used your 3 actions.")
      control.sleep(1)

      control.pause("Hit enter to continue")

      #Event 2
      control.clear()
      control.timeKeeping()

      control.scene("event2", [
        "As time passes, you realize that simply surviving isn't enough.",
        "You need to figure out who you are, where you are, how you got here, and how to get back to civilization.",
        "You should probably start by exploring."], [
        "Surviving isn't enough. You need answers, and they aren't on this beach."])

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
      print()
      control.scene("forest", [
        "You decide to explore the forest to see if you can find anything useful.",
        "As you walk between the trees, filtered sunlight occasionally breaking through the canopy and splashing onto your face, you hear the sounds of nature all around you.",
        "You hear small animals skittering through the undergrowth, and larger animals rustling through the forest.",
        "It would probably be best to stay away from those.",
        "You hear something crashing through the undergrowth.",
        "Too late. Looks like one of those larger animals found you."], [
        "You head into the forest. You know what's coming.",
        "Right on cue, something comes crashing through the undergrowth."])
      mechanics.combat()

      #Event 3
      control.clear()
      control.timeKeeping()

      control.scene("event3", [
        "You look around and are met with unfamiliar surroundings.",
        "That fight had led you pretty far from the beach.",
        "You can't even see it from between the trees anymore.",
        "Nor can you feel the gentle breeze that blew from its direction.",
        "You've lost your sense of direction, and need to choose a path to follow."], [
        "That fight led you deep into the trees. Somehow, the paths never seem to be in the same place twice.",
        "You need to choose a direction."])

      while True:
        control.recall("forest path", "the " + forestPath + " path is the way forward.")
        choice = control.safeInput("Which way do you want to go?\nLeft or right?", "left", "right")
        if choice == forestPath:
          break
        else:
          control.storyLine("You turn to the " + choice + " and begin walking.", 3)
          control.storyLine("The undergrowth gets thicker, and you hear a low growl. This path leads straight into an animal's territory.", 3)
          mechanics.combat()
          control.learn("forest path", "After the first fight in the forest, the " + choice + " path leads into animal territory. The " + forestPath + " path is the way forward.")
          control.storyLine("You make your way back to where the path split.", 3)
          continue
      control.storyLine("You turn to the " + choice + " and begin walking.", 3)
      control.storyLine("You walk deeper and deeper into the forest, and have a feeling that you're not going towards the beach.", 3)

      control.storyLine("After a while, you decide to take a break, but you want to do something useful.", 3)

      general.action()
      control.pause("Hit enter to continue")

      control.storyLine("\nAfterwards, you continue to walk.", 3)
      control.storyLine("Eventually, you hear something rustling about 10 feet from your current location.", 3)
      control.storyLine("You hear voices coming from that direction. Human voices.", 3)
      control.storyLine("You crouch and look closer.", 3)

      control.recall("hunters", "these are the tribe's hunters. Running gets you shot.")
      choice = control.safeInput("Do you want to run or investigate?", "run", "investigate")

      control.timeKeeping()

      if choice == "run":
        control.storyLine("\nYou turn around and flee. It's better that you don't get involved.", 3)
        control.storyLine("However, your movement alerts the tribesmen, and thinking that you are an animal, they cast their spears and arrows in your direction.", 3)
        control.storyLine("You are hit in three spots and you fall to the ground.", 3)
        control.storyLine("You hear alarmed voices as the hunting party catches up to you, but your vision is already going black.", 3)
        control.learn("hunters", "The voices in the forest belong to a tribe's hunting party. If I run, they mistake me for an animal and shoot.")
        raise DayOver("death")

      else:
        control.storyLine("\nYou slowly creep towards the group of people. They are wearing tribal clothing and are carrying hunting equipment.", 3)

        control.recall("tribe", "the tribe is friendly if you approach them calmly.")
        if control.knows("knife"):
          if "Stone Knife" in inventory:
            print(CYAN + "(You remember: if they capture you, they take everything. But your stone knife is small enough to hide.)" + RESET)
          else:
            print(CYAN + "(You remember: if they capture you, they take everything... and you have nothing hidden to cut yourself free.)" + RESET)
        choice = control.safeInput("What do you want to do?\nFight or talk?", "fight", "talk")
        break

    if choice == "fight":
      return story.branch1()
    else:
      return story.branch2()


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
      control.scene("ambush", [
        "You get up and approach the group quickly and aggressively, hoping to steal some of their weapons and supplies.",
        "However, you underestimated the group's size.",
        "It is a hunting party of around 7-8 people.",
        "You try attacking one now that you've already come this far, but someone hits you on the head with something blunt."], [
        "You charge the hunting party, knowing full well how this goes.",
        "Seven, maybe eight of them. Someone hits you on the head with something blunt, right on schedule."])
      control.storyLine("You black out immediately.", 3)
      control.dots(5)

      control.timeKeeping(3, hungerSteps = 1)
      setting = "village"
      control.storyLine("You wake up, tied to a wooden pole, your head pounding.", 3)
      control.storyLine("You are in a small village, with people in tribal clothing bustling about, doing their daily chores. Some cast you curious glances.", 3)
      control.storyLine("You look to the center of the camp. A group of tribesmen seem to be constructing a large fire.", 3)
      control.storyLine("You feel around and you realize that the tribespeople took everything you had.", 3);

      hadKnife = "Stone Knife" in inventory
      #The tribe takes your weapon, armor, tools, and materials
      inventory = ("Wristwatch",)
      weapon = None
      weaponDMG = 0.5
      invArmor = None
      armor = 0
      sticks = stone = vines = turtleShell = 0

      if hadKnife:
        inventory += ("Stone Knife",)
        control.storyLine("However, they seem to have missed the small stone knife you made.", 3)
        control.storyLine("You use your knife to cut yourself free, and you run towards the village entrance.", 3)
        control.storyLine("On the way, you grab a leather tunic and a bone spear.", 3)
        weapon = "Bone Spear"
        weaponDMG = 3
        invArmor = "Leather Tunic"
        armor = 1

        control.storyLine("You make it out of the village, but you hear shouts and footsteps thundering behind you.", 3)
        control.timeKeeping()
        setting = "forest"

      else:
        control.storyLine("You struggle helplessly against your bonds trying to get out. If only you had a way to cut them.", 3)
        control.storyLine("Eventually you feel the wooden pole being picked up.", 3)
        control.storyLine("Realizing what was about to happen, you struggle and kick, but it's no use.", 3)
        control.storyLine("The pole is hoisted up, and thrown into the fire, taking you along with it.", 3)
        control.storyLine("You let out screams of agony as you watch your skin begin to burn and shrivel.", 3)
        control.storyLine("This is the end for you. Here is where you die.", 3)
        control.storyLine("The pain overwhelms you and everything goes black.", 3)
        control.learn("knife", "Attacking the tribe gets me captured. They take everything I'm carrying... but something small, like a stone knife, might go unnoticed.")
        raise DayOver("death")

      #Event 5a
      control.pause()
      control.clear()
      control.storyLine("As you run, you realize you need to lose the tribe, at least for a little while.", 3)
      if control.knows("chase straight"):
        control.recall("chase straight", "running straight ahead is hopeless.")
      if control.knows("chase left"):
        control.recall("chase left", "there's a tree to the left. A very solid tree.")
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
        control.learn("chase straight", "Escaping the village, running straight ahead is hopeless. The tribe knows the forest too well.")
        raise DayOver("death")
      elif choice == "left":
        control.storyLine("You turn left and run straight into a tree.", 3)
        control.storyLine("So much for getting away.", 3)
        control.storyLine("Your head is spinning as you get up, and you wobble a few steps, trying to continue running.", 3)
        control.storyLine("However, the tribesmen had caught up to you while you had been dazed.", 3)
        control.storyLine("One of them threw their spear at your heart while the other shot an arrow at your neck.", 3)
        control.storyLine("You don't even know which one killed you first.", 3)
        control.learn("chase left", "Escaping the village, turning left leads straight into a tree. Literally.")
        raise DayOver("death")
      else:
        control.storyLine("You look back and see glimpses of the tribesmen through the trees.", 2.5)
        control.storyLine("You realize that they will soon outrun you, so while they are still far enough away that they can't see you properly, you throw yourself to the right.", 4)
        control.storyLine("You land in a patch of bushes, and half a minute later, you hear footsteps thunder past you.", 2.5)
        control.storyLine("You wait until you can no longer hear their footsteps.", 2)
        control.dots(3)
        control.storyLine("Once you can no longer hear your pursuer's footsteps, you keep running on your new path to the right.", 3)
        control.storyLine("You eventually end up on an unfamiliar beach.", 3)
        control.timeKeeping()
        setting = "beach"

      #Event 6a
      control.storyLine("You have a little bit of time to make final preparations before you leave this island.", 3)
      control.recall("raft", "a raft needs a stone ax to chop logs and at least 4 vines to bind them.")
      print("\nYou can make 2 actions.")
      for i in range(2):
        print(DIM + "[Action " + str(i + 1) + " of 2]" + RESET)
        general.action()
        print()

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
          control.learn("raft", "To escape by sea I need a raft: a stone ax to chop the logs, and at least 4 vines to bind them.")
          raise DayOver("death")
      else:
        control.storyLine("Your heart beats rapidly as you realize that you need to build a raft to get off of this island.", 3)
        control.storyLine("After a few seconds, however, you realize that you don't have an ax.", 3)
        control.storyLine("You mentally kick yourself for not being better prepared.", 3)
        control.storyLine("Then, you hear shouting coming through the trees.", 3)
        control.storyLine("The tribesmen had tracked you.", 3)
        control.storyLine("You try running, but a few seconds later, multiple spears and arrows pepper your back.", 3)
        control.storyLine("You fall to the ground, struggling for breath as your life's blood seeps into the sand.", 3)
        control.storyLine("You go still and everything goes black.", 3)
        control.learn("raft", "To escape by sea I need a raft: a stone ax to chop the logs, and at least 4 vines to bind them.")
        raise DayOver("death")

    return endings.escapeEnding()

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
    global hp
    global setting
    global sticks
    global stone
    global vines
    global turtleShell
    global deathCount

    control.clear()
    while True:
      #Event 4b
      control.scene("tribe meeting", [
        "You approach cautiously, your hands in the air to show that you don't have anything with you.",
        "The moment you appear in the clearing the hunting party was resting in, 4 bows are aimed at your chest.",
        "You speak slowly and carefully, saying that you mean no harm.",
        "They seem to get the message, and lower their bows.",
        "They gather around you, and escort you all the way back to their village, bringing along the animals they hunted."], [
        "You step into the clearing with your hands raised, and say the same calming words as last time.",
        "The bows lower, right on cue, and the hunters lead you back to their village."])
      setting = "village"
      control.dots(3)

      control.scene("village leader", [
        "You are taken straight to the village leader.",
        "He explains that he and a few of the elders had met an English-speaking man who had washed up on their island in the past.",
        "He allows you to become part of the tribe, and introduces you to the rest of the village.",
        "You are given a small hut to live in, which is fairly generous seeing that they had just met you."], [
        "The leader welcomes you into the tribe, exactly as he did before, and gives you the same small hut."])

      if day == 1:
        control.storyLine("However, there is something not quite right about this island, and you want to explore to figure out what that thing is.", 3)
      else:
        control.storyLine("However, there is still the issue of the time loop. All of this will be reset by the end of the day.", 3)
      control.learn("tribe", "The tribe is friendly if I approach them calmly. Their leader once met an English-speaking man who washed up here.")

      control.timeKeeping()

      #Event 5b
      control.recall("elder gifts", "an elder in the village gives powerful gifts to those who stay and help.")
      control.recall("guardian", "a Guardian Beast waits at the volcano. Ordinary weapons won't do.")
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
        control.learn("elder gifts", "An old English-speaking elder in the village gives a Magic Spear and Magic Tunic to those who stay and help.")
        control.dots(3)
        if newBeginningsEnding:
          story.elderSecret()
        control.storyLine("You thank the old man and leave the village.", 3)
        control.timeKeeping()

      control.storyLine("You travel through the forest for a while, and you notice that it is getting a little misty.", 3)
      control.storyLine("The trees begin looking old, black, and gnarled.", 3)
      setting = "mysterious forest"
      control.storyLine("Suddenly, something comes crashing through the forest.", 3)
      mechanics.combat()

      control.timeKeeping()

      #Event 6b
      control.storyLine("Your fight brought you deeper into the forest.", 3)
      control.storyLine("You see a small cave entrance in a nearby rock face. There might be something useful in there.", 3)

      if control.knows("mural"):
        choice = control.safeInput("\nWhere do you want to explore?\nThe cave, the forest, or (you remember the mural) head straight for the volcano?", "cave", "forest", "volcano")
      else:
        choice = control.safeInput("\nWhere do you want to explore?\nThe cave or the forest?", "cave", "forest")
      if choice == "forest":
        control.storyLine("You decide to explore the forest a little more.", 3)
        mechanics.combat()
        control.timeKeeping()
        control.storyLine("Nothing out here but more of those things. You head back to the cave.", 3)
        choice = "cave"

      if choice == "cave":
        control.storyLine("You look inside the cave, and find odd markings on the wall.", 3)
        control.pause("Inspect more closely (ENTER)")
        control.storyLine("It seems to be a map of how to get to a grove in the forest.", 3)
        control.storyLine("Little trees heavy with fruit are scratched around it. You commit the route to memory.", 3)
        control.learn("grove", "The cave in the black forest has a map to a hidden grove full of fruit. A good place to recover before the volcano.")
        control.pause("Inspect more closely (ENTER)")
        control.storyLine("Beneath the map are rows of tally marks. Hundreds of them. Someone was counting days here.", 3)
        control.storyLine("Or counting the same day, over and over.", 3)
        control.pause("Inspect more closely (ENTER)")
        control.storyLine("\nAha! You found something different. There is a depiction of an analog wristwatch on fire. The watch looks vaguely familiar...", 3)
        control.storyLine("You look at the watch on your wrist. It is identical to the watch in the image on the wall.", 3)
        control.learn("mural", "A mural in the cave in the black forest shows my watch, burning. The volcano at the island's center must be where this ends.")
        control.storyLine("You know what you must do. You go outside and look over the trees.", 3)
      else:
        control.storyLine("You don't need to see the mural again. Its image is burned into your memory.", 3)
      control.storyLine("You see a tall volcano in the center of the island, and make your way towards it.", 3)

      choice = control.safeInput("\nOn the way, you could follow the map to the hidden grove, or take a break here.\nGrove or break?", "grove", "break")
      if choice == "grove":
        control.storyLine("You follow the route from the cave wall, squeezing between black trunks and over twisted roots.", 3)
        control.storyLine("Then the mist parts, and you step into sunlight.", 3)
        control.storyLine("The grove is small and quiet. Fruit hangs heavy from every branch, and a clear spring bubbles between the roots.", 3)
        control.storyLine("You eat until you can't eat anymore, drink from the spring, and lie in the grass for a while.", 3)
        hunger = 0
        hp = 20
        print(GREEN + "Your hunger is gone and your HP is fully restored. (20/20)" + RESET)
        control.timeKeeping()
      else:
        control.storyLine("You decide to take a break, but you want to do something useful.\n", 3)
        general.action()

      control.pause("\nHit enter to continue")
      control.clear()
      control.timeKeeping()

      #Event 7b
      control.storyLine("Afterwards, you continue towards the volcano and begin to climb.", 3)

      setting = "volcano"
      control.storyLine("Eventually, you reach the top and when you are about 20 feet from the lip of the volcano, you begin to take off the watch.", 3)
      control.storyLine("The moment you do so, you hear a loud roar boom through the forest, and a massive beast bounds out of the trees.", 3)
      control.storyLine("You need to fight it so that you can get the watch into the volcano.", 3)
      control.pause()

      mechanics.combat()

      control.storyLine("Your body dripping with blood, both the beast's and your own, you drop to your knees, exhausted.", 3)
      control.storyLine("You pick that wretched watch up from where you dropped it.", 3)

      if control.knows("elder secret"):
        control.storyLine("You hold it over the lava, and the old man's words echo in your head.", 3)
        control.storyLine(CYAN + "\"Don't throw it away. Open it.\"" + RESET, 3)
        choice = control.safeInput("\nDo you throw the watch into the volcano, or open it?", "throw", "open")
        if choice == "open":
          return story.remembrance()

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
    return endings.newBeginningsEnding()

  """
                     ------------End of the Day-------------
  """
  def endOfDay(cause):
    #Narrates how the day ended and keeps count
    global deathCount, restarts, lastCause
    lastCause = cause
    print()
    if cause == "starved":
      deathCount += 1
      control.storyLine(RED + "Your stomach twists into a hard knot. You haven't eaten all day." + RESET, 2)
      control.storyLine("Your legs tremble, then give out entirely. You fall to your knees.", 2.5)
      control.storyLine("You try to stand, but your body simply refuses.", 2.5)
      control.storyLine("The world fades to gray, then to black.", 3)
      control.learn("hunger", "If I don't eat, I'll starve before the day is out. A spear lets me fish, and a bow lets me hunt.")
    elif cause == "night":
      restarts += 1
      control.storyLine("The sky in the east begins to pale. A whole day has passed.", 2.5)
      control.storyLine("You glance at your watch. The hands are creeping towards 6:00 AM.", 2.5)
      control.storyLine("The ticking grows louder... and louder...", 2.5)
      control.storyLine("The hands snap together, and the world dissolves into white.", 3)
      control.learn("time", "I only have one day, from 6:00 AM until 6:00 AM the next morning. Every journey and every fight costs time.")
    else:
      deathCount += 1
    control.dots(3)
    control.pause()

  """
                      ------------The Secret-------------
  """
  def elderSecret():
    control.storyLine("As he hands you the spear, you notice something.", 3)
    control.storyLine("There is a pale band of skin around his left wrist. The kind a watch leaves behind after many, many years.", 3)
    control.storyLine("He sees you staring at your own watch, and his face goes very still.", 3)
    choice = control.safeInput("\nDo you ask him about the mark on his wrist, or thank him and leave?", "ask", "leave")
    if choice == "leave":
      return
    control.storyLine("\nHe follows your gaze, and a slow, sad smile spreads across his wrinkled face.", 3)
    control.storyLine("\"I wondered if you would notice,\" he says quietly.", 3)
    control.storyLine("\"A lifetime ago, I woke up on that beach wearing a watch exactly like yours. The same date. The same morning, over and over.\"", 3)
    control.storyLine("\"I threw it into the fire. The day finally moved forward, and I made a life here. A good life.\"", 3)
    control.storyLine("\"But I never found out who I was, or who was waiting for me. And years later, the hunters brought in a stranger wearing my watch.\"", 3)
    control.storyLine("\"It always finds its way back to that beach.\"", 3)
    control.storyLine("He grips your wrist, just above the watch. His hand is shaking.", 3)
    control.storyLine("\"That watch isn't only holding the day. It's holding everything you lost. Don't throw it away.\"", 3)
    control.storyLine(CYAN + "\"Open it.\"" + RESET, 3)
    control.learn("elder secret", "The village elder was trapped by this same watch long ago. He threw it into the volcano and never remembered who he was. He told me: \"Don't throw it away. Open it.\"")

  def remembrance():
    control.clear()
    control.storyLine("You turn the watch over in your trembling hands.", 3)
    control.storyLine("There is a tiny groove along the edge of its brass back. In all these loops, you never noticed it.", 3)
    control.storyLine("You dig your thumbnail into it, and with a soft click, the back swings open.", 3)
    control.storyLine("Inside, engraved in tiny, careful letters:", 3)
    print(CYAN + "\n        \"For the voyage. Come home to us.  - M. & the kids.  3/14/22\"\n" + RESET)
    control.sleep(3)
    control.storyLine("The world tilts.", 3)
    control.storyLine("And then, all at once, you remember.", 3)
    control.dots(3)
    control.storyLine("The little sailboat. The open sea. Your daughter laughing as she fastened the watch to your wrist at the dock.", 4)
    control.storyLine("The storm that came out of nowhere. The mast snapping. The cold, black water closing over your head.", 4)
    control.storyLine("The watch stopping at 6:00 AM, at the very moment the island rose out of the dark.", 4)
    control.storyLine("Your name. You remember your name.", 4)
    control.storyLine("Below you, the lava hisses. In your hand, the second hand of the watch trembles...", 3)
    control.storyLine("...and ticks forward.", 3)
    control.storyLine(BOLD + "6:01." + RESET, 4)
    control.dots(3)
    control.storyLine("You make your way back down the mountain, to the village.", 3)
    control.storyLine("The old man is waiting at the edge of the village, as if he knew you would come.", 3)
    control.storyLine("He looks at the open watch in your hand, at the engraving, and his eyes fill with tears.", 3)
    control.storyLine("\"You did what I couldn't,\" he whispers. \"Go home. Go home to them.\"", 4)
    control.dots(3)
    control.storyLine("Weeks later, a fishing boat anchors off the island's shore.", 3)
    control.storyLine("You say goodbye to the tribe, and to the old man, who presses your hand one last time.", 3)
    control.storyLine("You climb aboard, the watch ticking steadily on your wrist.", 3)
    control.storyLine("The small box on its face reads 4/2/22.", 3)
    control.storyLine("You know your name. You know where home is. And you know who is waiting for you there.", 4)
    control.storyLine("You are going home.", 5)
    return endings.rememberEnding()


"""
-----------------------------------------------------------------
                          Game Endings
-----------------------------------------------------------------
"""
class endings:
  def insanityEnding():
    global endingCount
    global insanityEnding
    global insanityLevel
    waitTime = 4
    subAmount = 0.2
    printCount = 0

    control.clear()
    control.sleep(2)
    print("You wake up on the sand, your head spinning.")
    control.sleep(2.5)
    print("Where were you again?")
    control.sleep(2.5)
    print("You see sand and an ocean from your position on the ground.")
    control.sleep(2.5)
    print("Ah yes, you were on an island.")
    control.sleep(2.5)
    print("And for some reason the day was restarting.")
    control.sleep(3)
    print("Did it really matter?")
    control.sleep(3)
    print("Did anything matter?")
    control.sleep(4)
    print("You lay there, confused.")
    control.sleep(4)
    print("What were you thinking about again?")
    for i in range(100):
      printCount += 1
      control.sleep(waitTime)
      print("You don't know")
      waitTime -= subAmount
      subAmount *= 1.3
      if waitTime <= 0 and printCount < 35:
        waitTime = 0.2
      elif waitTime <= 0 and printCount >= 35:
        waitTime = 0.1
    control.clear()
    print(r"""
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
    control.sleep(0.2)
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

    return endings.finish("insanity", [
      "A small corner of your mind that is still intact registers that you have been given a choice.",
      "From whom, you don't know.",
      "You need to choose to either let yourself spiral down into oblivion,",
      "or piece yourself back together and re-enter the loop.",
      "You realize that things didn't have to go the way they did.",
      "You could have broken the loop. You just need to take a different approach."])

  def escapeEnding():
    global endingCount
    global escapeEnding
    global insanityLevel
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
    control.storyLine("Your eyes fill with tears as you recognize your family", 3)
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

    return endings.finish("escape", [
      "However, in a small corner of your mind, something gives you a choice.",
      "You don't know what it is, but you know it's real.",
      "It tells you that things could have gone differently if you had taken a different approach.",
      "It gives you the choice to either throw yourself back into the loop, or stay here, in relative safety.",
      "You don't know if it would be worth it to go back, but you need to make a choice."])

  def newBeginningsEnding():
    global endingCount
    global newBeginningsEnding
    global insanityLevel

    control.storyLine("You live the rest of your life on the island.", 3)
    control.storyLine("You learn their language, customs, traditions, and stories.", 3)
    control.storyLine("You live out your life, getting married and watching your children, your grandchildren, and their children grow up.", 3)
    control.storyLine("Decades later, when you are old and gray, the hunters bring a confused stranger to the village.", 3)
    control.storyLine("You can't explain why, but you feel that you must help them. You give them your finest spear and tunic.", 3)
    control.storyLine("When you die, your only regret is that you never learned about your past.", 3)

    control.clear()

    print("You unlocked the:")

    if shutil.get_terminal_size((100, 24)).columns < 92:
      print(BOLD + """
      +-------------------------------------------+
      |                                           |
      |        N E W   B E G I N N I N G S        |
      |                E N D I N G                |
      |                                           |
      +-------------------------------------------+
""" + RESET)
    else:
      print(r"""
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

    return endings.finish("new beginnings", [
      "As you lie on your deathbed, something in a small corner of your mind gives you a choice.",
      "You don't know what it is, but you know it's real.",
      "It tells you that things could have gone differently if you had taken a different approach.",
      "Perhaps you could have regained your memory...",
      "It gives you the choice to either throw yourself back into the loop, or stay here, dying peacefully.",
      "You don't know if it would be worth it to go back, but you need to make a choice."])

  def rememberEnding():
    control.clear()
    print("You unlocked the:\n")
    print(CYAN + r"""
  @@@@   @@@@@  @   @  @@@@@  @   @  @@@@   @@@@    @@@   @   @   @@@@  @@@@@
  @   @  @      @@ @@  @      @@ @@  @   @  @   @  @   @  @@  @  @      @
  @@@@   @@@@   @ @ @  @@@@   @ @ @  @@@@   @@@@   @@@@@  @ @ @  @      @@@@
  @  @   @      @   @  @      @   @  @   @  @  @   @   @  @  @@  @      @
  @   @  @@@@@  @   @  @@@@@  @   @  @@@@   @   @  @   @  @   @   @@@@  @@@@@

                    ~ the true ending ~
""" + RESET)
    return endings.finish("remembrance", [])

  #Ending names in the order they're listed, and the global flag for each
  NAMES = (("escape", "Escape Ending"), ("new beginnings", "New Beginnings Ending"),
           ("insanity", "Insanity Ending"), ("remembrance", "??? (secret)"))

  def unlocked(key):
    return {"insanity": insanityEnding, "escape": escapeEnding,
            "new beginnings": newBeginningsEnding, "remembrance": rememberEnding}[key]

  def finish(key, choiceLines):
    #Records an ending, shows progress, and asks the player what to do next.
    #Returns "continue", "quit", or "play again".
    global endingCount, insanityEnding, escapeEnding, newBeginningsEnding, rememberEnding

    if not endings.unlocked(key):
      endingCount += 1
      if key == "insanity":
        insanityEnding = True
      elif key == "escape":
        escapeEnding = True
      elif key == "new beginnings":
        newBeginningsEnding = True
      else:
        rememberEnding = True

    print("\n\nYou have unlocked " + str(endingCount) + "/4 endings:")
    for k, name in endings.NAMES:
      if endings.unlocked(k):
        shown = "Remembrance Ending" if k == "remembrance" else name
        print("  " + GREEN + "[x] " + shown + RESET)
      else:
        print("  " + DIM + "[ ] " + ("???" if k == "remembrance" else name) + RESET)
    print(DIM + "  (Loops lived through: " + str(day) + ", deaths: " + str(deathCount) + ")" + RESET)
    control.sleep(2)

    if key == "new beginnings" and not rememberEnding:
      print(CYAN + "\n  Hint: The village elder seems to know more than he lets on. Visit him again." + RESET)

    if key == "remembrance" or endingCount >= 4:
      if endingCount >= 4:
        print("\nYou have unlocked all of the endings! Thank you for playing.")
      if key == "remembrance" and endingCount < 4:
        print("\nYou broke the loop for good. There are still other endings to find, if you want to go back.")
        choice = control.safeInput("Do you want to quit, play again from the start, or continue the loop?", "quit", "play again", "continue")
      else:
        choice = control.safeInput("Do you want to quit or play again?", "quit", "play again")
    else:
      print()
      for line in choiceLines:
        control.storyLine(line, 3)
      choice = control.safeInput("\nDo you want to quit or continue?", "quit", "continue")

    if choice == "continue":
      control.storyLine("You brace yourself for what's about to happen.", 3)
    return choice


#Runs the Code
def main():
  global insanityLevel, lastCause, deathCount, restarts
  while True:
    titleScreen()
    story.intro()
    while True:
      try:
        result = story.startStory()
      except DayOver as over:
        story.endOfDay(over.cause)
        insanityLevel += 4
        if insanityLevel < 20:
          mechanics.dayRestart()
          continue
        #The loop finally breaks your mind
        result = endings.insanityEnding()

      if result == "continue":
        insanityLevel = 0
        lastCause = "ending"
        mechanics.dayRestart()
        continue
      break

    if result == "play again":
      resetGame()
      continue
    break
  control.quitGame()


def resetGame():
  #Wipes everything, including the journal and endings, for a fresh start
  global deathCount, day, restarts, insanityLevel, journal, lastCause, seen, forestPath
  global endingCount, insanityEnding, escapeEnding, newBeginningsEnding, rememberEnding
  seen = set()
  forestPath = random.choice(("left", "right"))
  deathCount = 0
  day = 1
  restarts = 0
  insanityLevel = 0
  journal = []
  lastCause = None
  endingCount = 0
  insanityEnding = escapeEnding = newBeginningsEnding = rememberEnding = False
  mechanics.resetDay()


if __name__ == "__main__":
  try:
    main()
  except KeyboardInterrupt:
    print(RESET)
    control.quitGame()
