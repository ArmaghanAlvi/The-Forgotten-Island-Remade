"""The Forgotten Island (collab version, Extended): title screen, then the game.

The title screen keeps the 2022 art and layout, centered in the terminal (T9); when the terminal is
resized while it is up, it redraws the title and the waiting prompt centered for the new width
(B3-CC-H). After it, FI_UI picks the UI
(tui | plain, default tui) and game.flow.run(ui) plays the game. FI_SEED seeds random.
Without FI_UI, piped (non-terminal) input or output gets the plain UI, since the terminal
UI needs a real terminal. FI_TEST_FAST=1 (tests only) makes every wait 0.
"""
import os
import random
import shutil
import signal
import sys
import textwrap
import unicodedata

from game import flow
from game.state import GameState


# ---- title screen ---------------------------------------------------------------------
# The title art, exactly as in 2022 (a raw string now: it prints the same characters).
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

SEPARATOR = "-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳-̳"

INTRO = [
  "You wake up on an island with no memory of how you got there.",
  "You need to survive. But remember, things aren't always as they seem...",
]

HOW_TO_PLAY_HEADER = "How to play:"
# The prose keeps its 2022 line breaks when they fit; in a narrower terminal it is re-flowed.
HOW_TO_PLAY_PROSE = [
  "You make choices depending on the given prompts during story events. However, there are a",
  "lot of other things you need to do to stay alive. There are many things you can do on the",
  "island to help you survive. You can gather resources and craft tools and weapons to help you.",
  "You can also fish and hunt for food. Keep an eye on the status box to see the state of your health.",
]
HOW_TO_PLAY_END = [
  "",
  "Hover over any option to see what it does.",
  "In Manual mode, press Enter, Space or click to continue.",
  "Good Luck!",
  "",
  "Tip: Pay attention to everything. There are many ways to lose, and only a few to win.",
]

MODE_PROMPT = "What mode do you want text display to be: Manual, or Auto"
START_PROMPT = "Hit enter to start the game."


def terminal_cols():
  return shutil.get_terminal_size((80, 24)).columns or 80


def display_width(text):
  """Columns `text` takes: combining marks (the separator's underlines) take none."""
  return sum(0 if unicodedata.combining(ch) else 1 for ch in text)


def center_line(text, cols):
  """One line of plain text centered in `cols` columns (longer lines are wrapped first)."""
  text = text.strip()
  if not text:
    return [""]
  pieces = _balanced_wrap(text, cols) if display_width(text) > cols else [text]
  return [" " * max(0, (cols - display_width(p)) // 2) + p for p in pieces]


def _balanced_wrap(text, cols):
  """Wrap into as few lines as fit in `cols`, with the lines about the same length."""
  limit = max(20, cols - 2)
  count = len(textwrap.wrap(text, limit))
  width = -(-len(text) // count)
  while width < limit and len(textwrap.wrap(text, width)) > count:
    width += 1
  return textwrap.wrap(text, width)


def center_block(block_lines, cols):
  """An ASCII-art block centered as a whole: one left offset for all its lines."""
  rows = [line.rstrip() for line in block_lines]
  width = max((len(r) for r in rows), default=0)
  pad = " " * max(0, (cols - width) // 2)
  return [pad + r if r else "" for r in rows]


def art_blocks(art):
  """Split the title art into its word blocks (separated by blank lines)."""
  blocks, cur = [], []
  for line in art.strip("\n").split("\n"):
    if line.strip():
      cur.append(line)
    elif cur:
      blocks.append(cur)
      cur = []
  if cur:
    blocks.append(cur)
  return blocks


def separator(cols):
  """The underlined dash line, centered; cut down to fit a narrow terminal."""
  pairs = SEPARATOR.split("-")[1:]                 # each dash keeps its combining underline
  pairs = ["-" + p for p in pairs][:max(1, cols)]
  return center_line("".join(pairs), cols)


TITLE_GAP = 4          # spaces between "THE" and "FORGOTTEN" when they share lines
TITLE_MARGIN = 2       # columns kept free on each side of the combined block


def side_by_side(left, right, gap=TITLE_GAP):
  """Two art blocks on the same lines; `left` keeps its own width, so neither letter skews."""
  left = [r.rstrip() for r in left]
  right = [r.rstrip() for r in right]
  width = max(len(r) for r in left)
  rows = max(len(left), len(right))
  left += [""] * (rows - len(left))
  right += [""] * (rows - len(right))
  return [(l.ljust(width) + " " * gap + r).rstrip() for l, r in zip(left, right)]


def title_art_blocks(cols):
  """THE and FORGOTTEN side by side, ISLAND below; stacked as in 2022 if that doesn't fit."""
  the, forgotten, island = art_blocks(TITLE_ART)
  combined = side_by_side(the, forgotten)
  if max(len(r) for r in combined) + 2 * TITLE_MARGIN <= cols:
    return [combined, island]
  return [the, forgotten, island]


def title_lines(cols):
  """The whole title screen as lines, centered in `cols` columns."""
  out = [""]
  for i, block in enumerate(title_art_blocks(cols)):
    if i:
      out.append("")
    out += center_block(block, cols)
  out += ["", ""]
  for line in INTRO:
    out += center_line(line, cols)
  out += ["", ""]
  out += separator(cols)
  out.append("")
  out += center_line(HOW_TO_PLAY_HEADER, cols)
  if max(display_width(line) for line in HOW_TO_PLAY_PROSE) <= cols:
    prose = HOW_TO_PLAY_PROSE
  else:
    prose = textwrap.wrap(" ".join(HOW_TO_PLAY_PROSE), max(20, cols - 2))
  for line in prose + HOW_TO_PLAY_END:
    out += center_line(line, cols)
  out += separator(cols)
  out += ["", ""]
  return out


def centered_prompt(text, cols):
  """A prompt line centered, then the cursor on the next line near the middle."""
  return "\n".join(center_line(text, cols)) + "\n\n" + " " * max(0, cols // 2 - 3)


# Which prompt the title screen is waiting on (MODE_PROMPT, START_PROMPT or None), so a
# resize knows what to draw again under the title.
_waiting_prompt = None

# What `clear` sends: cursor home, erase the screen, erase the scrollback.
CLEAR_SCREEN = "\x1b[H\x1b[2J\x1b[3J"


def _prompt_text(prompt, cols):
  """The waiting prompt exactly as input() was given it, for a width of `cols`."""
  if prompt == START_PROMPT:
    return "\n".join(center_line(START_PROMPT, cols))
  return centered_prompt(prompt, cols)


def redraw_title(signum=None, frame=None):
  """SIGWINCH handler while the title is up: the title and the waiting prompt, centered for
  the new width. It runs inside a signal handler, so it writes escape codes itself instead of
  calling os.system("clear").

  Known limitation: anything typed but not yet submitted when the window is resized stays in
  the input buffer but isn't shown again after the redraw. Pressing Enter still submits it.
  """
  cols = terminal_cols()
  out = sys.stdout
  out.write(CLEAR_SCREEN)
  out.write("\n".join(title_lines(cols)) + "\n")
  if _waiting_prompt is not None:
    out.write(_prompt_text(_waiting_prompt, cols))
  out.flush()


def safe_input(string, *choices):
  global _waiting_prompt
  while True:
    cols = terminal_cols()        # measured on each attempt: the window may have been resized
    _waiting_prompt = string
    #Makes any input lowercase
    safe_string = input(centered_prompt(string, cols)).lower().strip()
    if safe_string not in choices:
      print("\n".join(center_line("Invalid input", cols)) + "\n")
      continue
    return safe_string


def title_screen():
  """Prints the title and how-to text and returns the text mode ("auto" or "manual")."""
  global _waiting_prompt
  os.system("clear")
  cols = terminal_cols()
  try:
    print("\n".join(title_lines(cols)))
  except SyntaxError:
    print("This will never be printed but thats fine, its for the grade.")

  # Redraw on resize while the title is up; the previous handler comes back afterwards, so
  # the terminal UI's own resize handling starts clean. No SIGWINCH (not Unix): no redraw.
  winch = getattr(signal, "SIGWINCH", None)
  previous = signal.signal(winch, redraw_title) if winch is not None else None
  try:
    text_display = safe_input(MODE_PROMPT, "auto", "manual")

    #Allows the player to start the game
    _waiting_prompt = START_PROMPT
    print(input(_prompt_text(START_PROMPT, terminal_cols())))
  finally:
    _waiting_prompt = None
    if winch is not None:
      signal.signal(winch, signal.SIG_DFL if previous is None else previous)  # None: set outside Python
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
