"""Terminal: raw mode, alternate screen, cell buffer, diff flush, input parsing.

Standard library only. Contract section 6 is the public API. Extras that
other tickets may use:

  Terminal(cols=None, rows=None, *, in_fd=None, out=None)
      in_fd / out let tests run it on a pipe and a BytesIO without a TTY.
      Without entering the context manager nothing touches the real terminal.
  Terminal.full_redraw()      next flush repaints every cell
  Terminal.clear_dims()       drop every set_dim rect
  Terminal.dims_snapshot() / restore_dims(d)   save and put back the set_dim rects
  Terminal.poll_resize()      handle a pending SIGWINCH without reading input
  Terminal.restore()          undo everything __enter__ did (idempotent)
  Terminal.bytes_sent / frames_sent   counters for performance checks
  Terminal.requeue_resize()   make the next read_events/poll_resize report a Resize again
                              (for code that drains input and must not swallow a resize)
  Terminal.put(..., italic=True)   italic text (SGR 3); xterm.js supports it
  strip_escapes(text)         remove ANSI escape sequences; put() does this itself, so a
                              raw "\x1b[3m" can never show up as "[3m" on screen
  InputParser                 pure bytes -> events parser (tested on its own)

A cell is (char, fg, bg, attrs). attrs is an int bit mask: ATTR_BOLD | ATTR_ITALIC.
ATTR_BOLD is 1, so a bold cell's attrs still compares equal to True.

The events Key, Mouse and Resize live here so term.py has no import cycle;
ui.loop re-exports them, and the contract names them from there.
"""

from __future__ import annotations

import atexit
import codecs
import colorsys
import functools
import math
import os
import re
import select
import signal
import sys
import time
from dataclasses import dataclass

RGB = tuple[int, int, int]

TEXT: RGB = (220, 220, 220)
DIM: RGB = (110, 110, 110)
BLACK: RGB = (0, 0, 0)
GOOD: RGB = (80, 220, 100)
BAD: RGB = (235, 70, 70)
BLOCK: RGB = (80, 150, 255)
FOCUS: RGB = (255, 160, 40)
HOVER_BG: RGB = (50, 55, 80)
BOX_BORDER: RGB = (170, 170, 170)

# Light theme (FI_THEME=light, set by server/launch.py). Every color in the game was picked
# for a black screen. In the light theme each one is swapped at the last step, when it is
# written out, for the same hue that stands out about as much on PAPER as the original does
# on black. Drawing code, fades and effects don't change. Any other value changes nothing.
LIGHT_THEME = os.environ.get("FI_THEME") == "light"
PAPER: RGB = (246, 240, 228)    # what BLACK becomes; must equal the light background in
                                # TERMINAL_THEMES (site/app.js), or a seam shows
INK: RGB = (29, 25, 23)         # what white becomes


def _luminance(color: RGB) -> float:
    parts = [v / 255 for v in color]
    r, g, b = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in parts]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a: RGB, b: RGB) -> float:
    """WCAG contrast ratio, 1 (the same) to 21 (black on white)."""
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@functools.lru_cache(maxsize=4096)
def light_color(color: RGB, background: bool = False) -> RGB:
    """The light theme's version of `color`. Backgrounds come out paler, so text on them reads."""
    strength = math.log(_contrast(color, BLACK)) / math.log(21)         # 0 for black, 1 for white
    target = _contrast(INK, PAPER) ** (strength ** (1.2 if background else 0.85))
    if target > 5:                                                      # 5:1 reads well; going darker
        vivid = (max(color) - min(color)) / 255                         # turns bright colors to black
        target = 5 + (target - 5) * (1 - vivid) ** 2
    hue, _, sat = colorsys.rgb_to_hls(*(v / 255 for v in color))
    lo, hi, best = 0.0, 1.0, PAPER
    for _ in range(12):                                                 # 12 halvings: finer than 1/255
        mid = (lo + hi) / 2
        rgb = colorsys.hls_to_rgb(hue, mid, sat)
        best = tuple(round(i + (p - i) * v) for i, p, v in zip(INK, PAPER, rgb))
        if _contrast(best, PAPER) > target:
            lo = mid
        else:
            hi = mid
    return best

ATTR_BOLD = 1
ATTR_ITALIC = 2

# CSI (ESC [ ... final), OSC (ESC ] ... BEL or ESC \), other two-char ESC sequences, and
# a lone ESC at the end of the text.
_ESCAPE_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?|\x1b[@-_]?")


ESCAPE_RE = _ESCAPE_RE                 # public name, for code that parses rather than strips


def strip_escapes(text: str) -> str:
    """Text without ANSI escape sequences."""
    if "\x1b" not in text:
        return text
    return _ESCAPE_RE.sub("", text)


# --------------------------------------------------------------------------
# Events
# --------------------------------------------------------------------------

@dataclass
class Key:
    name: str   # "enter" "space" "up" "down" "left" "right" "esc" "tab" "backspace" or one printable char
                # (also "shift-tab"; "ctrl-c" never leaves Terminal, it raises KeyboardInterrupt)


@dataclass
class Mouse:
    kind: str   # "move" | "down" | "up" | "wheel_up" | "wheel_down"
    x: int      # 0-based column
    y: int      # 0-based row


@dataclass
class Resize:
    cols: int
    rows: int


Event = Key | Mouse | Resize


# --------------------------------------------------------------------------
# Input parsing
# --------------------------------------------------------------------------

_MAX_SEQ = 32           # longest escape sequence we keep waiting for
_ARROWS = {"A": "up", "B": "down", "C": "right", "D": "left"}


class InputParser:
    """Turns raw terminal bytes into Key / Mouse events.

    feed(data) returns the events that are complete so far and keeps any
    unfinished escape sequence for the next call, so sequences split across
    reads still parse. A lone Esc can't be told apart from the start of a
    sequence, so it stays pending until flush() is called (Terminal does
    that after a short quiet period).
    """

    def __init__(self) -> None:
        self._decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._buf = ""
        self._after_cr = False

    @property
    def pending(self) -> bool:
        return bool(self._buf)

    def feed(self, data: bytes) -> list[Event]:
        self._buf += self._decoder.decode(data)
        return self._parse()

    def flush(self) -> list[Event]:
        """Called when no more bytes came: a pending Esc really was Esc."""
        if not self._buf:
            return []
        # Only escape sequences are ever left pending, so this starts with ESC.
        # Whatever partial sequence followed it is dropped.
        self._buf = ""
        return [Key("esc")]

    # ---- internals -------------------------------------------------------

    def _parse(self) -> list[Event]:
        out: list[Event] = []
        s = self._buf
        n = len(s)
        i = 0
        while i < n:
            c = s[i]
            if c == "\x1b":
                used = self._escape(s, i, out)
                if used == 0:          # incomplete: wait for more bytes
                    break
                i += used
                self._after_cr = False
                continue
            i += 1
            if c == "\r":
                out.append(Key("enter"))
                self._after_cr = True
                continue
            if c == "\n":
                if not self._after_cr:      # CR LF counts as one Enter
                    out.append(Key("enter"))
                self._after_cr = False
                continue
            self._after_cr = False
            if c == " ":
                out.append(Key("space"))
            elif c == "\t":
                out.append(Key("tab"))
            elif c in ("\x7f", "\x08"):
                out.append(Key("backspace"))
            elif c == "\x03":
                out.append(Key("ctrl-c"))
            elif c >= " ":
                out.append(Key(c))
            # other control characters are ignored
        self._buf = s[i:]
        return out

    def _escape(self, s: str, i: int, out: list[Event]) -> int:
        """Parse an escape sequence at s[i]. Returns characters used, 0 if incomplete."""
        n = len(s)
        if i + 1 >= n:
            return 0
        c2 = s[i + 1]
        if c2 == "[":
            j = i + 2
            while j < n:
                o = ord(s[j])
                if 0x40 <= o <= 0x7E:
                    break
                if not 0x20 <= o <= 0x3F:     # not part of a CSI: treat ESC as a key
                    out.append(Key("esc"))
                    return 1
                j += 1
            if j >= n:
                if n - i > _MAX_SEQ:          # garbage that never ends
                    out.append(Key("esc"))
                    return 1
                return 0
            params, final = s[i + 2:j], s[j]
            if final == "M" and params == "":  # legacy X10 mouse: 3 raw bytes follow, ignored
                if n - (j + 1) < 3:
                    return 0
                return j + 4 - i
            self._csi(params, final, out)
            return j + 1 - i
        if c2 == "O":
            if i + 2 >= n:
                return 0
            name = _ARROWS.get(s[i + 2])
            if name:
                out.append(Key(name))
            return 3
        # ESC followed by anything else: report Esc, then handle the next char normally.
        out.append(Key("esc"))
        return 1

    @staticmethod
    def _csi(params: str, final: str, out: list[Event]) -> None:
        if params.startswith("<") and final in "Mm":
            try:
                b, x, y = (int(p) for p in params[1:].split(";"))
            except ValueError:
                return
            x, y = x - 1, y - 1
            if b & 64:
                kind = {0: "wheel_up", 1: "wheel_down"}.get(b & 3)
            elif b & 32:
                kind = "move"
            elif b & 3 == 0:                   # left button only
                kind = "down" if final == "M" else "up"
            else:
                kind = None
            if kind:
                out.append(Mouse(kind, max(0, x), max(0, y)))
            return
        if final in _ARROWS:
            out.append(Key(_ARROWS[final]))
        elif final == "Z":
            out.append(Key("shift-tab"))
        # everything else (F-keys, Home/End, focus reports...) is ignored


# --------------------------------------------------------------------------
# Terminal
# --------------------------------------------------------------------------

_ENTER_SEQ = (
    "\x1b[?1049h"      # alternate screen
    "\x1b[?25l"        # hide cursor
    "\x1b[?7l"         # no autowrap, so writing the last column never scrolls
    "\x1b[?1000h"      # mouse clicks
    "\x1b[?1003h"      # any-motion tracking (hover)
    "\x1b[?1006h"      # SGR mouse coordinates
    "\x1b[0m\x1b[2J"
)
_EXIT_SEQ = (
    "\x1b[?1006l\x1b[?1003l\x1b[?1000l"
    "\x1b[0m\x1b[?7h\x1b[?25h"
    "\x1b[?1049l"
)
_SYNC_ON, _SYNC_OFF = "\x1b[?2026h", "\x1b[?2026l"   # synchronized output; ignored if unsupported

_ESC_TIMEOUT = 0.05     # seconds of silence after which a pending Esc is a real Esc
_MAX_GAP = 3            # unchanged cells we rewrite rather than move the cursor past
_EXIT_SIGNALS = ("SIGTERM", "SIGHUP", "SIGINT", "SIGALRM")

_BLANK = (" ", TEXT, BLACK, 0)


def _clip_rect(rect, cols: int, rows: int):
    """Clip a Rect (or (x, y, w, h) tuple; None = whole screen) to the screen."""
    if rect is None:
        return 0, 0, cols, rows
    rx, ry, rw, rh = (rect.x, rect.y, rect.w, rect.h) if hasattr(rect, "x") else rect
    x0, y0 = max(0, rx), max(0, ry)
    x1, y1 = min(cols, rx + rw), min(rows, ry + rh)
    return x0, y0, max(0, x1 - x0), max(0, y1 - y0)


class Terminal:
    def __init__(self, cols: int | None = None, rows: int | None = None, *,
                 in_fd: int | None = None, out=None) -> None:
        self._in_fd = in_fd
        self._out = out
        self._parser = InputParser()
        self._last_data = 0.0
        self._active = False
        self._saved_attrs = None
        self._saved_handlers: dict[int, object] = {}
        self._resized = False
        self._dims: dict[tuple[int, int, int, int], float] = {}
        self._dim_cache: dict[tuple[RGB, float], RGB] = {}
        self._pen = None            # (fg, bg, attrs) the real terminal is using, None = unknown
        self.bytes_sent = 0
        self.frames_sent = 0
        if cols is None or rows is None:
            c, r = self._query_size((80, 24))
            cols = c if cols is None else cols
            rows = r if rows is None else rows
        self._alloc(cols, rows)

    # ---- size and buffer -------------------------------------------------

    def _alloc(self, cols: int, rows: int) -> None:
        self.cols, self.rows = max(1, cols), max(1, rows)
        self._buf = [[_BLANK] * self.cols for _ in range(self.rows)]
        self._last = None           # None = next flush repaints everything

    def _out_fd(self) -> int:
        return sys.stdout.fileno()

    def _query_size(self, fallback):
        for get_fd in (self._out_fd, lambda: self.in_fd):
            try:
                size = os.get_terminal_size(get_fd())
                return size.columns, size.lines
            except (OSError, ValueError, AttributeError):
                pass
        return fallback

    @property
    def in_fd(self) -> int:
        return sys.stdin.fileno() if self._in_fd is None else self._in_fd

    def full_redraw(self) -> None:
        self._last = None
        self._pen = None

    def resize(self, cols: int, rows: int) -> None:
        """Reallocate the buffer (contents are lost) and force a full repaint."""
        self._alloc(cols, rows)
        self._pen = None

    def requeue_resize(self) -> None:
        """The next read_events() / poll_resize() reports a Resize (with the current size)
        again. For code that drains pending input and must not swallow a resize."""
        self._resized = True

    def poll_resize(self) -> Resize | None:
        if not self._resized:
            return None
        self._resized = False
        cols, rows = self._query_size((self.cols, self.rows))
        self.resize(cols, rows)
        return Resize(self.cols, self.rows)

    # ---- drawing ---------------------------------------------------------

    def clear(self, rect=None, bg: RGB = BLACK) -> None:
        self.fill(rect, " ", TEXT, bg)

    def fill(self, rect, ch: str = " ", fg: RGB = TEXT, bg: RGB = BLACK) -> None:
        x, y, w, h = _clip_rect(rect, self.cols, self.rows)
        if w <= 0:
            return
        cell = (ch[:1] or " ", fg, bg, 0)
        run = [cell] * w
        for yy in range(y, y + h):
            self._buf[yy][x:x + w] = run

    def put(self, x: int, y: int, text: str, fg: RGB = TEXT, bg: RGB | None = None,
            bold: bool = False, italic: bool = False) -> None:
        """Write text at (x, y), clipped. bg=None keeps each cell's background.
        Escape sequences in text are removed first, never drawn."""
        if y < 0 or y >= self.rows or not text:
            return
        if "\x1b" in text:
            text = strip_escapes(text)
        attrs = (ATTR_BOLD if bold else 0) | (ATTR_ITALIC if italic else 0)
        row = self._buf[y]
        cols = self.cols
        for i, ch in enumerate(text):
            xx = x + i
            if xx < 0:
                continue
            if xx >= cols:
                break
            if ch < " " or ch == "\x7f":
                ch = " "
            row[xx] = (ch, fg, row[xx][2] if bg is None else bg, attrs)

    def get(self, x: int, y: int):
        """The (char, fg, bg, attrs) tuple at a cell (mainly for tests)."""
        return self._buf[y][x]

    def set_dim(self, rect, factor: float) -> None:
        if rect is None:
            key = (0, 0, 1 << 30, 1 << 30)
        else:
            key = (rect.x, rect.y, rect.w, rect.h) if hasattr(rect, "x") else tuple(rect)
        factor = max(0.0, min(1.0, float(factor)))
        if factor >= 1.0:
            self._dims.pop(key, None)
        else:
            self._dims[key] = factor

    def clear_dims(self) -> None:
        self._dims.clear()

    def dims_snapshot(self) -> dict:
        """A copy of every set_dim rect and factor (see restore_dims)."""
        return dict(self._dims)

    def restore_dims(self, dims: dict) -> None:
        """Put back what dims_snapshot() returned (e.g. after a pause that cleared them)."""
        self._dims = dict(dims)

    def _dim(self, color: RGB, f: float) -> RGB:
        key = (color, f)
        got = self._dim_cache.get(key)
        if got is None:
            if len(self._dim_cache) > 4096:
                self._dim_cache.clear()
            got = (int(color[0] * f + 0.5), int(color[1] * f + 0.5), int(color[2] * f + 0.5))
            self._dim_cache[key] = got
        return got

    def _effective_row(self, y: int):
        row = self._buf[y]
        if not self._dims:
            return row
        factors = None
        for (dx, dy, dw, dh), f in self._dims.items():
            if dy <= y < dy + dh and dw > 0:
                if factors is None:
                    factors = [1.0] * self.cols
                for x in range(max(0, dx), min(self.cols, dx + dw)):
                    factors[x] *= f
        if factors is None:
            return row
        dim = self._dim
        out = []
        for c, f in zip(row, factors):
            if f != 1.0:
                c = (c[0], dim(c[1], f), dim(c[2], f), c[3])
            out.append(c)
        return out

    # ---- output ----------------------------------------------------------

    def _sgr(self, fg: RGB, bg: RGB, attrs: int, space: bool) -> str:
        pen = self._pen
        codes = []
        if pen is None:
            codes.append("0")
            pen = (None, None, 0)
        pfg, pbg, pattrs = pen
        attrs = int(attrs)
        if space:                       # a space only shows its background
            fg, attrs = pfg if pfg is not None else fg, pattrs
        if (attrs ^ pattrs) & ATTR_BOLD:
            codes.append("1" if attrs & ATTR_BOLD else "22")
        if (attrs ^ pattrs) & ATTR_ITALIC:
            codes.append("3" if attrs & ATTR_ITALIC else "23")
        if fg != pfg:
            codes.append("38;2;%d;%d;%d" % (light_color(fg) if LIGHT_THEME else fg))
        if bg != pbg:
            codes.append("48;2;%d;%d;%d" % (light_color(bg, background=True) if LIGHT_THEME else bg))
        self._pen = (fg, bg, attrs)
        return "\x1b[" + ";".join(codes) + "m" if codes else ""

    def render(self) -> bytes:
        """Build the bytes for this frame and remember it as sent. flush() writes them."""
        cols, rows = self.cols, self.rows
        last = self._last
        full = last is None
        if full:
            last = [None] * rows
            self._pen = None
        parts: list[str] = []
        cur = None                       # (x, y) of the real cursor, None = unknown
        for y in range(rows):
            row = self._effective_row(y)
            old = last[y]
            if old is not None and row == old:
                continue
            x = 0
            while x < cols:
                if old is not None and row[x] == old[x]:
                    x += 1
                    continue
                start, end, gap = x, x + 1, 0
                j = x + 1
                while j < cols:
                    if old is None or row[j] != old[j]:
                        end, gap = j + 1, 0
                    else:
                        gap += 1
                        if gap > _MAX_GAP:
                            break
                    j += 1
                if cur is None or cur[1] != y or cur[0] > start:
                    parts.append("\x1b[%d;%dH" % (y + 1, start + 1))
                elif cur[0] < start:
                    d = start - cur[0]
                    parts.append("\x1b[%dC" % d if d > 1 else "\x1b[C")
                for cx in range(start, end):
                    ch, fg, bg, attrs = row[cx]
                    if fg == bg:            # invisible (e.g. fully faded): a space is cheaper
                        ch = " "
                    parts.append(self._sgr(fg, bg, attrs, ch == " "))
                    parts.append(ch)
                cur = (end, y) if end < cols else None
                x = end
            last[y] = row[:] if row is self._buf[y] else row
        self._last = last
        if not parts:
            return b""
        return (_SYNC_ON + "".join(parts) + _SYNC_OFF).encode("utf-8", "replace")

    def flush(self) -> None:
        data = self.render()
        if data:
            self._write(data)
            self.bytes_sent += len(data)
            self.frames_sent += 1

    def _write(self, data: bytes) -> None:
        if self._out is not None:
            self._out.write(data)
            if hasattr(self._out, "flush"):
                self._out.flush()
            return
        fd = self._out_fd()
        view = memoryview(data)
        while view:
            try:
                n = os.write(fd, view)
            except BlockingIOError:
                select.select([], [fd], [], 1.0)
                continue
            view = view[n:]

    # ---- input -----------------------------------------------------------

    def read_events(self, timeout: float) -> list[Event]:
        """Wait up to `timeout` seconds for input; return as soon as there are events.

        Raises KeyboardInterrupt on Ctrl-C (raw mode turns it into a byte) and
        EOFError if the terminal closed.
        """
        deadline = time.monotonic() + max(0.0, timeout)
        events: list[Event] = []
        fd = self.in_fd
        while True:
            r = self.poll_resize()
            if r:
                events.append(r)
            if events:
                return events
            now = time.monotonic()
            wait = deadline - now
            if self._parser.pending:
                wait = min(wait, self._last_data + _ESC_TIMEOUT - now)
            try:
                ready, _, _ = select.select([fd], [], [], max(0.0, wait))
            except InterruptedError:   # pragma: no cover (PEP 475 retries)
                ready = []
            if ready:
                data = os.read(fd, 4096)
                if not data:
                    raise EOFError("terminal closed")
                self._last_data = time.monotonic()
                for ev in self._parser.feed(data):
                    if isinstance(ev, Key) and ev.name == "ctrl-c":
                        raise KeyboardInterrupt
                    events.append(ev)
                continue
            now = time.monotonic()
            if self._parser.pending and now - self._last_data >= _ESC_TIMEOUT:
                events.extend(self._parser.flush())
                continue
            if now >= deadline:
                return events

    # ---- setup / restore -------------------------------------------------

    def __enter__(self) -> "Terminal":
        import termios
        import tty
        fd = self.in_fd
        if not os.isatty(fd):
            raise RuntimeError("The terminal UI needs an interactive terminal (try FI_UI=plain).")
        sys.stdout.flush()
        self._saved_attrs = termios.tcgetattr(fd)
        self._active = True
        atexit.register(self.restore)
        try:
            for name in _EXIT_SIGNALS:
                sig = getattr(signal, name, None)
                if sig is not None:
                    self._saved_handlers[sig] = signal.signal(sig, self._on_exit_signal)
            if hasattr(signal, "SIGWINCH"):
                self._saved_handlers[signal.SIGWINCH] = signal.signal(signal.SIGWINCH, self._on_winch)
            tty.setraw(fd)
            self._write(_ENTER_SEQ.encode())
            cols, rows = self._query_size((self.cols, self.rows))
            self.resize(cols, rows)
        except BaseException:
            self.restore()
            raise
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.restore()
        return False

    def restore(self) -> None:
        """Put the terminal back the way it was. Safe to call more than once."""
        if not self._active:
            return
        self._active = False
        try:
            self._write(_EXIT_SEQ.encode())
        except OSError:
            pass
        if self._saved_attrs is not None:
            try:
                import termios
                # TCSAFLUSH also throws away mouse reports still waiting in the input queue.
                termios.tcsetattr(self.in_fd, termios.TCSAFLUSH, self._saved_attrs)
            except (OSError, ValueError):
                pass
        for sig, handler in self._saved_handlers.items():
            try:
                signal.signal(sig, handler if handler is not None else signal.SIG_DFL)
            except (OSError, ValueError, TypeError):
                pass
        self._saved_handlers.clear()
        try:
            atexit.unregister(self.restore)
        except Exception:
            pass

    def _on_winch(self, signum, frame) -> None:
        self._resized = True

    def _on_exit_signal(self, signum, frame) -> None:
        self.restore()
        if signum == signal.SIGALRM:          # launch.py's 1-hour limit: leave quietly
            raise SystemExit(0)
        if signum == signal.SIGINT:
            raise KeyboardInterrupt
        raise SystemExit(128 + signum)
