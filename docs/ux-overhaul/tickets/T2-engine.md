# T2: Terminal engine, layout and widgets

Read `CLAUDE.md` and `docs/ux-overhaul/UI_CONTRACT.md` first. Contract sections 5, 6 and 7 define your API.

**Goal:** build the standard-library terminal engine that every screen is drawn with. It needs:
- raw input with mouse support (clicks, movement for hover, wheel)
- an off-screen buffer that sends only changed cells
- 24-bit color
- dimming for fades
- a frame loop for views

It must also leave the terminal clean no matter how the program exits.

**You own:** `collab-version/ui/__init__.py`, `ui/term.py`, `ui/loop.py`, `ui/layout.py`, `ui/widgets.py`, `collab-version/tools/demo_engine.py`, and `collab-version/tests/test_term.py`, `test_layout.py`, `test_widgets.py`.

## Requirements

1. **Terminal setup** (`ui/term.py`): `termios` + `tty` raw mode, alternate screen, hidden cursor, mouse modes `?1000`, `?1003` and `?1006` switched on. All of that is undone on exit, on exceptions, and on SIGTERM, SIGHUP, SIGINT and SIGALRM. For SIGALRM, restore the terminal, then exit quietly, because `launch.py` uses it to end a session after 1 hour.
2. **Input parsing:**
   - Keys: Enter (CR and LF), Space, arrows, Esc, Tab, Backspace, printable characters.
   - SGR mouse sequences: move, down, up, wheel.
   - Must cope with sequences split across reads, and a lone Esc. Coordinates are 0-based.
3. **Cell buffer:** each cell has a character, fg RGB, bg RGB and bold. `flush()` compares with the last frame and sends only changed runs, using 24-bit color escapes. Keep the bytes per frame small, because this runs over a network. `set_dim(rect, f)` scales colors at flush time. Resize (SIGWINCH) or an explicit `full_redraw()` forces a complete repaint.
4. **Loop** (`ui/loop.py`): `Key`, `Mouse` and `Resize` events, the `View` base class, `run_view`, `wait` and `Tween` as in the contract. About 30 fps. No threads. With `discard_input=True`, every key and click during the wait is thrown away. Mouse movement still updates hover.
5. **Layout** (`ui/layout.py`): exactly section 5, including `too_small` and `with_ending_mode`.
6. **Widgets** (`ui/widgets.py`):
   - `draw_box` and `Button` (hover background, press feedback, disabled = DIM with a tooltip).
   - `ButtonGroup`: keyboard focus (arrows, Tab, digits 1–9, Enter) and mouse hover/click both work. Hover and keyboard focus show the same highlight. It returns the chosen label.
   - Button labels can wrap to 2 lines if needed.
7. **Demo** (`tools/demo_engine.py`, run with `python3 tools/demo_engine.py`):
   - split screen; left half shows scrolling text plus the last key or mouse event
   - right half has a colored test pattern standing in for art, and a status box area
   - an overlay box over the art with 4 buttons: hover highlights, clicking one shows its name, one button fades the right half to black and back, one is disabled with a tooltip
   - "q" quits
   - shows the too-small message when the window is under 120×34
8. **Tests:** unit tests for the input parser (including split sequences), the diff renderer (feed it a buffer change, check the bytes sent), the layout math and ButtonGroup event handling. None of them need a real TTY.

## Done when

- The tests pass.
- The demo runs, and quitting or Ctrl-C leaves the terminal clean (normal cursor, normal screen, no mouse junk when you move the mouse).
- Commit as `T2: terminal engine, layout, widgets`.
