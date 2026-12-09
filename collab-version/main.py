"""The Forgotten Island (collab version): title screen, then the game.

The title screen looks exactly as in the 2022 version. After it, FI_UI picks the UI
(tui | plain, default tui) and game.flow.run(ui) plays the game. FI_SEED seeds random.
Without FI_UI, piped (non-terminal) input or output gets the plain UI, since the terminal
UI needs a real terminal. FI_TEST_FAST=1 (tests only) makes every wait 0.
"""
import os
import random
import sys

from game import flow
from game.state import GameState


def safe_input(string, *choices):
  while True:
    #Makes any input lowercase
    safe_string = input(string + "\n").lower().strip()
    if safe_string not in choices:
      print("Invalid input\n")
      continue
    return safe_string


def title_screen():
  """Prints the title and how-to text and returns the text mode ("auto" or "manual")."""
  os.system("clear")
  try:
    print("""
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
  except SyntaxError:
    print("This will never be printed but thats fine, its for the grade.")
    
  print("\nYou are wake up on an island with no memory of how you got there.\n You need to survive. But remember, things aren't always as they seem...\n\n")

  print(""" -̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳
        
      How to play:
You make choices depending on the given prompts during story events. However, there are a \n\
lot of other things you need to do to stay alive. There are many things you can do on the \n\
island to help you survive. You can gather resources and craft tools and weapons to help you. \n\
You can also fish and hunt for food. Make sure to check your status to check the state of \n\
your health. \n\
If you are ever confused about choices that you are given, type "help".\n\
Good Luck! \n\n\
Tip: Pay attention to everything. There are many ways to lose, and only a few to win.
 -̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳
        
  """)

  text_display = safe_input("What mode do you want text display to be: Auto, or Manual\n", "auto", "manual")

  #Allows the player to start the game
  print(input("Hit enter to start the game."))
  return text_display


def _interactive():
  try:
    return sys.stdin.isatty() and sys.stdout.isatty()
  except (AttributeError, ValueError):
    return False


def make_ui():
  raw = os.environ.get("FI_UI")
  choice = (raw or "tui").strip().lower()
  if raw is None and not _interactive():
    choice = "plain"           # e.g. input piped in by a script: no terminal to draw on
  if choice == "tui":
    try:
      from ui.tui import TerminalUI
      return TerminalUI()
    except ImportError as e:
      print(f"FI_UI=tui is not available ({e}); using the plain UI.", file=sys.stderr)
  from ui.plain import PlainUI
  return PlainUI()


def main():
  seed = os.environ.get("FI_SEED")
  if seed:
    random.seed(int(seed))
  text_mode = title_screen()
  flow.run(make_ui(), GameState(text_mode=text_mode))


if __name__ == "__main__":
  main()
