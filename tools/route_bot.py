"""Route bot: play one version of The Forgotten Island along a standard-playthrough route.

Promoted from the throwaway scratch/route_runner.py (ticket B1-CC-A, Part A3) by ticket
B2-CC-A, Part A2 (decision D33). Standard library only.

What it does
------------
For each run the bot copies the WHOLE version folder to a fresh temp dir and runs the entry
file there, in a pseudo-terminal, with that copy as the working directory and first on
sys.path (so multi-file versions can import their own modules). A small wrapper, and only
the wrapper, seeds `random` and replaces `time.sleep` with a no-op before the game starts.
The version folder itself is never written to; the temp copy is deleted afterwards.

The bot answers prompts by their text, following docs/STANDARD_PLAYTHROUGH.md:
  * Route A: auto mode, `talk`, village, cave, hunt #3, volcano boss -> New Beginnings,
    then `continue` and stop at the first action prompt of the new day.
  * Route B: manual mode, `fight`. The original crashes at line 1269. If a version does not
    crash, the bot continues with `right`, then action `status`, and records where the
    route ends (an ending, or the death and day restart that follow).
  * Route C: manual mode, `run` -> death -> day restart; at the first action prompt of that
    new day: `asdf`, `help`, `status`; stops at the next prompt.
Shared rules: `attack` every combat turn, `heal` when HP <= 8, never `run`; always `left`
at the left/right path; after a death the new day replays from Event 1 with the same
inputs; at the Insanity Ending choose `quit` and stop. A bot's hunts are always
"too early" (it presses Enter about 50 ms after the prompt).

Usage
-----
  python3 tools/route_bot.py --dir <version folder> [--entry main.py] --route A|B|C --seed N
  python3 tools/route_bot.py --dir <version folder> [--entry main.py] --matrix
Options:
  --idle S      seconds without output before a run counts as stalled (default 10)
  --timeout S   overall limit per run in seconds (default 120)
  --log FILE    (single run) write the raw terminal output to FILE
Makefile:  make bot DIR=<folder> ROUTE=<A|B|C> SEED=<n>   ·   make bot-matrix DIR=<folder>

--matrix runs the Breakdown 1 Part A3 set: Route A seeds 1-12, Routes B and C seeds 1-6,
prints one line per run as it goes, then a summary table.

Outcome classes (exit code of a single run)
-------------------------------------------
  ENDING <name> (N/3 endings)   an ending other than Insanity was reached           exit 0
  INSANITY                      the Insanity Ending (5th day restart); `quit` sent   exit 0
  DAY RESTART                   the route's scripted steps ended on a death and day
                                restart with no ending (Route C always; Route B when a
                                version doesn't crash); notes give the checks/cause  exit 0
  CRASH                         the game exited on its own; shows the last traceback
                                line, or "no traceback" with the exit status         exit 2
  STALLED at: <prompt>          the game showed a prompt the bot doesn't recognize,
                                a recognized prompt the route has no answer for at
                                that point, no output for --idle seconds, or the run
                                hit --timeout; prints the last 15 non-blank lines   exit 3
DAY RESTART is not in the ticket's list of classes; it was added because Route C (and a
non-crashing Route B) end on a day restart by design. Bot errors exit 1. --matrix exits 0
once every run has a result (the table is the result).

Later versions may change prompts or story text; where the bot stalls is a finding, not a
bot bug. The prompt table is PROMPTS below; story markers are the *_MARKER constants.
"""
import argparse
import os
import pty
import re
import select
import shutil
import signal
import sys
import tempfile
import time

WRAPPER = (
    "import os, random, runpy, sys, time\n"
    "seed, entry = int(sys.argv[1]), sys.argv[2]\n"
    "random.seed(seed)\n"
    "time.sleep = lambda s: None\n"
    "sys.path.insert(0, os.getcwd())\n"
    "sys.argv = [entry]\n"
    "runpy.run_path(entry, run_name='__main__')\n"
)

MATRIX = [("A", s) for s in range(1, 13)] + [("B", s) for s in range(1, 7)] + [("C", s) for s in range(1, 7)]

# ---- the protocol's fixed inputs (STANDARD_PLAYTHROUGH.md, shared opening) -------------
EVENT1_ACTIONS = ["manage resources"] * 3
EVENT1_CC = ["collect", "collect", "collect", "craft", "craft", "craft"]
EVENT1_COLLECT = ["sticks", "stone", "sticks", "stone", "sticks", "vines"]
EVENT1_CRAFT = ["stone spear", "bow", "stone knife"]

# ---- prompts: key -> text that must be the LAST thing printed (then only whitespace) ----
PROMPTS = [
    ("mode", "What mode do you want text display to be: Auto, or Manual"),
    ("start", "Hit enter to start the game."),
    ("shoot", "Hit enter to shoot!"),
    ("enter", "Hit enter to continue"),
    ("enter", "Hit enter to continue."),        # the hunt timer's "You missed!" message
    ("enter", "(ENTER)"),
    ("action", "Check status, rest, hunt, or manage resources?"),
    ("hof", "Do you want to hunt or fish."),
    ("cc", "Collect resources or craft?"),
    ("collect", "What do you want to collect? Sticks, stone, or vines?"),
    ("collect", "What else do you want to collect? Sticks, stone, or vines?"),
    ("craft", "Type back to go back"),          # last line of the long craft menu
    ("place", "The beach or forest?"),
    ("combat", "Attack, block, heal, focus, or run?"),
    ("lr", "Left or right?"),
    ("ri", "Do you want to run or investigate"),
    ("ft", "Fight or talk?"),
    ("srl", "Straight, right, or left?"),
    ("vf", "To the forest, or the village?"),
    ("cf", "The cave or the forest?"),
    ("qc", "Do you want to quit or continue?"),
    ("qp", "Do you want to quit or play again?"),
]

# ---- story text the bot keys on ---------------------------------------------------------
EVENT1_MARKER = "A pang of hunger hits your stomach"      # start of every in-game day
RESTART_OPENERS = ["Your eyes fly open", "You wake up laying on sand", "You open your eyes",
                   "You slowly crack your eyes open", "You wake up on the sand your head spinning",
                   "You brace yourself for what's about to happen"]
ENDING_SHOWN = re.compile(r"You (?:have )?unlocked the\s*:")
ENDING_COUNT = re.compile(r"You have unlocked (\d+)/(\d+) endings")
ENDING_CLUES = [("Insanity", "What were you thinking about again"),
                ("New Beginnings", "You live the rest of your life on the island"),
                ("Escape", "You are home.")]
HP_RE = re.compile(r"\bhave (-?[\d.]+)/[\d.]+ hp")
LOST_RE = re.compile(r"You lost to the ([^.\n]+)")
NO_CRAFT = "You no longer have a need to craft"
NO_MATERIALS = "You don't have sufficient materials"

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[()][A-Za-z0-9]")


def clean(s):
    return ANSI.sub("", s).replace("\r", "")


def match_prompt(text):
    """(key, prompt text) of the prompt that ends `text`, or None."""
    t = clean(text).rstrip()
    best = None
    for key, sub in PROMPTS:
        i = t.rfind(sub)
        if i < 0 or t[i + len(sub):].strip():
            continue
        if best is None or i > best[2]:
            best = (key, sub, i)
    return (best[0], best[1]) if best else None


def tail_lines(text, n=15):
    """Last n non-blank lines of the output, ANSI codes removed."""
    lines = [ln.rstrip() for ln in clean(text).split("\n") if ln.strip()]
    return lines[-n:]


def last_line(text):
    lines = tail_lines(text, 1)
    return lines[0].strip() if lines else ""


class Stop(Exception):
    """Ends a run with an outcome."""

    def __init__(self, cls, detail="", show_tail=False):
        super().__init__(cls)
        self.cls, self.detail, self.show_tail = cls, detail, show_tail


def is_collab(game_dir):
    """The collab versions (collab-version/original and collab-version/extended) default to
    their full-screen terminal UI; the bot reads plain text."""
    path = os.path.normpath(os.path.abspath(game_dir))
    return (os.path.basename(path) == "collab-version"
            or os.path.basename(os.path.dirname(path)) == "collab-version")


class Run:
    def __init__(self, game_dir, entry, route, seed, idle, timeout):
        self.route, self.seed, self.entry = route, seed, entry
        self.idle, self.timeout = idle, timeout
        self.src = os.path.abspath(game_dir)
        self.full = ""          # raw output
        self.pending = ""       # raw output since the last answer
        self.days = 0           # Event 1 starts seen
        self.hp = 20.0
        self.deaths = []        # (day, cause)
        self.hunts = []
        self.hunt_pending = False
        self.path_tries = 0
        self.notes = []
        self.endings = []       # (name, "N/3")
        self.last_answer = None
        self.q = {}
        self.stop_at_action = None   # outcome to report at the next action prompt
        self.ran = False             # Route C: `run` sent
        self.c_stage = -1            # Route C: -1 waiting, 0..2 asdf/help/status sent count
        self.c_checks = {}
        self.b_continued = False     # Route B: no crash; `right` sent
        self.b_status_day = None     # Route B: day on which the continuation `status` was sent

    # -- protocol bookkeeping -------------------------------------------------------------
    def new_day_queues(self):
        q = {"action": EVENT1_ACTIONS + ["hunt", "hunt", "status"],   # Event 1, beach x2, Event 3
             "cc": list(EVENT1_CC), "collect": list(EVENT1_COLLECT),
             "craft": list(EVENT1_CRAFT), "place": ["beach", "beach", "forest"]}
        if self.route == "A":
            q["action"].append("hunt")      # hunt #3 before the volcano
        if self.route == "B":
            q["action"].append("status")    # Event 6a, only reached if the fight branch doesn't crash
        self.q = q

    def death_cause(self, cf, end):
        """Last story line before the restart text, looking back from `end` in cleaned output
        to the previous day's Event 1."""
        start = cf.rfind(EVENT1_MARKER, 0, end)
        window = cf[start + 1 if start >= 0 else 0:end]
        cut = len(window)
        for op in RESTART_OPENERS:
            i = window.find(op)
            if 0 <= i < cut:
                cut = i
        story = window[:cut]
        lost = LOST_RE.findall(story)
        if lost:
            return f"lost to the {lost[-1]}"
        lines = [ln.replace(" (ENTER)", "").strip() for ln in story.split("\n")]
        lines = [ln for ln in lines if ln and ln != "." and not match_prompt(ln)]
        return lines[-1] if lines else "(unknown)"

    def ending_name(self, upto, after):
        window = upto[-8000:]
        m = ENDING_COUNT.search(after)
        named = after[:m.start()] if m else after[:400]
        for name in ("New Beginnings", "Insanity", "Escape"):
            if name.lower() in named.lower():
                return name
        best = None
        for name, clue in ENDING_CLUES:
            i = window.rfind(clue)
            if i >= 0 and (best is None or i > best[1]):
                best = (name, i)
        return best[0] if best else "unknown"

    def scan(self, seg_raw):
        """Update state from the output since the last answer (called when the game waits)."""
        base = len(clean(self.full)) - len(clean(seg_raw))
        cf = clean(self.full)
        seg = cf[base:]
        events = []
        for m in re.finditer(re.escape(EVENT1_MARKER), seg):
            events.append((m.start(), "day", m))
        for m in HP_RE.finditer(seg):
            events.append((m.start(), "hp", m))
        for m in ENDING_SHOWN.finditer(seg):
            events.append((m.start(), "ending", m))
        if self.hunt_pending:       # the output after the bot pressed Enter at "Hit enter to shoot!"
            self.hunt_pending = False
            if re.search(r"You hit the \w+!", seg):
                self.hunts.append("hit")
            elif re.search(r"too early!", seg):
                self.hunts.append("too early")
            elif re.search(r"You missed!|got away\.", seg):
                self.hunts.append("got away")
            else:
                self.hunts.append("?")
        for pos, kind, m in sorted(events, key=lambda e: e[0]):
            if kind == "day":
                self.days += 1
                if self.days > 1 and not self.stop_at_action:   # a restart after an ending isn't a death
                    self.deaths.append((self.days - 1, self.death_cause(cf, base + pos)))
                self.new_day_queues()
                self.hp = 20.0
                if self.route == "C" and self.ran and self.c_stage == -1:
                    self.c_stage = 0
            elif kind == "hp":
                self.hp = float(m.group(1))
            elif kind == "ending":
                after = cf[base + m.end():]
                name = self.ending_name(cf[:base + pos], after)
                cm = ENDING_COUNT.search(after)
                self.endings.append((name, f"{cm.group(1)}/{cm.group(2)}" if cm else "?/?"))
                if name == "Insanity":   # reached inside the 5th restart, before that day's Event 1
                    self.deaths.append((self.days, self.death_cause(cf, base + pos)))
        return seg

    # -- answering ------------------------------------------------------------------------
    def off_script(self, prompt, why):
        raise Stop("STALLED", f"at: {prompt!r} (recognized prompt, {why})", show_tail=True)

    def answer(self, key, prompt, seg):
        r = self.route
        if NO_CRAFT in seg:
            raise Stop("STALLED", f"at: {prompt!r} (game said {NO_CRAFT!r}; the fixed inputs stop "
                       f"working here)", show_tail=True)
        if key == "craft" and NO_MATERIALS in seg:
            raise Stop("STALLED", f"at: {prompt!r} (game said {NO_MATERIALS!r})", show_tail=True)

        # Route C after the run-death restart: at the first action prompt of that day send asdf,
        # help, status, then stop at the next prompt.
        if r == "C" and (self.c_stage >= 1 or (self.c_stage == 0 and key == "action")):
            resp = seg.split("\n", 1)[1] if "\n" in seg else ""   # drop the echoed input line
            if self.c_stage == 1:
                self.c_checks["asdf -> Invalid input"] = "Invalid input" in resp
            elif self.c_stage == 2:
                self.c_checks["help text"] = "actions" in resp.lower()
            elif self.c_stage == 3:
                self.c_checks["status shown"] = "hp" in resp.lower()
                raise Stop("DAY RESTART", self.c_summary())
            if key != "action":
                self.off_script(prompt, f"expected the action prompt for step {self.c_stage + 1} of "
                                        f"asdf/help/status")
            self.c_stage += 1
            return ["asdf", "help", "status"][self.c_stage - 1]

        if key == "action" and self.stop_at_action:
            raise Stop(*self.stop_at_action)
        if key == "action" and r == "B" and self.b_status_day is not None and self.days > self.b_status_day:
            cause = self.deaths[-1][1] if self.deaths else "(unknown)"
            raise Stop("DAY RESTART", f"Route B did not crash: took 'right', then 'status'; "
                       f"died ({cause!r}) and the day restarted")

        if key == "mode":
            return "auto" if r == "A" else "manual"
        if key in ("start", "enter"):
            return ""
        if key == "shoot":
            self.hunt_pending = True
            return ""
        if key == "action":
            if not self.q.get("action"):
                self.off_script(prompt, "no scripted action left")
            a = self.q["action"].pop(0)
            if r == "B" and self.b_continued and a == "status" and not self.q["action"]:
                self.b_status_day = self.days
            return a
        if key == "hof":
            return "hunt"
        if key in ("cc", "collect", "craft", "place"):
            if not self.q.get(key):
                self.off_script(prompt, f"nothing scripted left for {key}")
            return self.q[key].pop(0)
        if key == "combat":
            return "heal" if self.hp <= 8 else "attack"
        if key == "lr":
            self.path_tries += 1
            return "left"
        if key == "ri":
            if r == "C":
                self.ran = True
                return "run"
            return "investigate"
        if key == "ft":
            if r == "C":
                self.off_script(prompt, "Route C runs and should not reach fight/talk")
            return "fight" if r == "B" else "talk"
        if key == "srl":
            self.b_continued = True
            self.notes.append("did not crash at the capture scene; took 'right'")
            return "right"
        if key == "vf":
            return "village"
        if key == "cf":
            return "cave"
        if key in ("qc", "qp"):
            name, count = self.endings[-1] if self.endings else ("unknown", "?/?")
            if name == "Insanity" or key == "qp":
                cls = "INSANITY" if name == "Insanity" else f"ENDING {name}"
                self._send("quit")
                raise Stop(cls, f"{count} endings; after {len(self.deaths)} deaths; `quit` sent")
            self.stop_at_action = (f"ENDING {name}", f"{count} endings; after {len(self.deaths)} "
                                                     f"deaths; `continue` sent, stopped at the "
                                                     f"first action prompt of the new day")
            return "continue"
        self.off_script(prompt, "no rule for it")

    def c_summary(self):
        italic = self.italic_on_first_restart()
        parts = [f"died after 'run'; italic 'remember' on first restart: {fmt(italic)}"]
        parts += [f"{k}: {fmt(v)}" for k, v in self.c_checks.items()]
        return "; ".join(parts)

    def italic_on_first_restart(self):
        first = self.full.find(EVENT1_MARKER)
        second = self.full.find(EVENT1_MARKER, first + 1) if first >= 0 else -1
        if second < 0:
            return None
        return "\x1b[3m" in self.full[first:second]

    # -- the pty loop ---------------------------------------------------------------------
    def _send(self, s):
        os.write(self.fd, (s + "\r").encode())
        self.pending = ""
        self.last_answer = s

    def run(self):
        tmp = tempfile.mkdtemp(prefix="route-bot-")
        game = os.path.join(tmp, "game")
        shutil.copytree(self.src, game, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        if not os.path.isfile(os.path.join(game, self.entry)):
            shutil.rmtree(tmp, ignore_errors=True)
            raise SystemExit(f"route_bot: no {self.entry} in {self.src}")
        self.t0 = time.time()
        pid, self.fd = pty.fork()
        if pid == 0:
            try:
                os.chdir(game)
                env = dict(os.environ, TERM="xterm-256color")
                if is_collab(self.src):
                    env["FI_UI"] = "plain"     # the collab version's print/input UI (T9)
                os.execve(sys.executable, [sys.executable, "-I", "-B", "-W", "ignore::SyntaxWarning",
                                           "-c", WRAPPER, str(self.seed), self.entry], env)
            finally:
                os._exit(127)
        status = None
        try:
            result = self._loop()
        except Stop as s:
            result = s
        finally:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            # Close the pty before waiting: on macOS a killed child can't finish exiting while
            # the pty still holds output nobody reads, so waitpid would block forever.
            os.close(self.fd)
            try:
                _, st = os.waitpid(pid, 0)
                status = os.waitstatus_to_exitcode(st)
            except ChildProcessError:
                pass
            shutil.rmtree(tmp, ignore_errors=True)
        if result.cls == "EXITED":
            result = self.crash(status)
        self.result = result
        self.wall = time.time() - self.t0
        return result

    def _loop(self):
        last_out = time.time()
        prompt_seen = None
        while True:
            now = time.time()
            if now - self.t0 > self.timeout:
                at = prompt_seen or last_line(self.pending) or "(no prompt)"
                raise Stop("STALLED", f"at: {at!r} (overall timeout {self.timeout:g}s)", show_tail=True)
            r, _, _ = select.select([self.fd], [], [], 0.05)
            if r:
                try:
                    chunk = os.read(self.fd, 65536).decode("utf-8", "replace")
                except OSError:
                    chunk = ""
                if not chunk:
                    return Stop("EXITED")
                self.full += chunk
                self.pending += chunk
                last_out = time.time()
                continue
            quiet = now - last_out
            m = match_prompt(self.pending) if self.pending else None
            if m is None:
                if quiet > self.idle:
                    if self.pending.strip() and clean(self.pending).strip() != (self.last_answer or ""):
                        raise Stop("STALLED", f"at: {last_line(self.pending)!r} (unrecognized prompt; "
                                   f"no output for {self.idle:g}s)", show_tail=True)
                    raise Stop("STALLED", f"at: (no output for {self.idle:g}s after answering "
                               f"{self.last_answer!r})", show_tail=True)
                continue
            key, prompt_seen = m
            seg = self.scan(self.pending)
            self._send(self.answer(key, prompt_seen, seg))

    def crash(self, status):
        cf = clean(self.full)
        i = cf.rfind("Traceback (most recent call last)")
        if i < 0:
            return Stop("CRASH", f"no traceback; game exited with status {status}", show_tail=True)
        tb = cf[i:]
        lines = [ln.strip() for ln in tb.split("\n") if ln.strip()]
        err = next((ln for ln in reversed(lines) if re.match(r"^[A-Za-z_][\w.]*(Error|Exception|Exit|"
                                                             r"Interrupt)\b", ln)), lines[-1])
        locs = re.findall(r'File "([^"]+)", line (\d+), in (\S+)', tb)
        where = f"line {locs[-1][1]} in {locs[-1][2]} ({os.path.basename(locs[-1][0])}): " if locs else ""
        return Stop("CRASH", f"{where}{err}; game exited with status {status}")

    def summary_line(self):
        res = self.result
        extra = []
        if self.deaths:
            extra.append("deaths: " + ", ".join(f"day {d}: {c}" for d, c in self.deaths))
        if self.hunts:
            extra.append("hunts: " + ", ".join(self.hunts))
        extra.append(f"path tries: {self.path_tries}")
        extra += self.notes
        extra.append(f"{self.wall:.1f}s")
        head = f"{self.route} seed={self.seed:<2} {res.cls}"
        return f"{head} | {res.detail}" + ("" if not extra else " | " + "; ".join(extra))


def fmt(v):
    return {True: "yes", False: "no", None: "n/a"}.get(v, str(v))


EXIT = {"CRASH": 2, "STALLED": 3}


def run_one(args, route, seed, log=None):
    r = Run(args.dir, args.entry, route, seed, args.idle, args.timeout)
    r.run()
    print(r.summary_line(), flush=True)
    if r.result.show_tail:
        for ln in tail_lines(r.full, 15):
            print("    | " + ln)
    if log:
        with open(log, "w") as f:
            f.write(r.full)
    return r


def main(argv=None):
    p = argparse.ArgumentParser(description="Play a version of The Forgotten Island along a "
                                            "standard-playthrough route (see module docstring).")
    p.add_argument("--dir", required=True, help="version folder, e.g. bugfix-version")
    p.add_argument("--entry", default="main.py", help="entry file inside the folder (default main.py)")
    p.add_argument("--route", choices=["A", "B", "C"])
    p.add_argument("--seed", type=int)
    p.add_argument("--matrix", action="store_true", help="Route A seeds 1-12, B and C seeds 1-6")
    p.add_argument("--idle", type=float, default=10, help="stall after this many quiet seconds (10)")
    p.add_argument("--timeout", type=float, default=120, help="overall limit per run, seconds (120)")
    p.add_argument("--log", help="single run: write the raw terminal output here")
    args = p.parse_args(argv)
    if not os.path.isdir(args.dir):
        p.error(f"--dir {args.dir!r} is not a folder")
    if args.matrix:
        if args.route or args.seed is not None or args.log:
            p.error("--matrix runs a fixed set; don't combine it with --route/--seed/--log")
        runs = [run_one(args, route, seed) for route, seed in MATRIX]
        print_table(args, runs)
        return 0
    if not args.route or args.seed is None:
        p.error("give --route and --seed, or --matrix")
    r = run_one(args, args.route, args.seed, args.log)
    return EXIT.get(r.result.cls, 0)


def print_table(args, runs):
    print(f"\nSummary: {args.dir} ({args.entry}), Python {sys.version.split()[0]}")
    print(f"{'route':<6}{'seed':>4}  {'outcome':<26}{'deaths':>6}  detail")
    for r in runs:
        detail = r.result.detail
        if len(detail) > 90:
            detail = detail[:87] + "..."
        print(f"{r.route:<6}{r.seed:>4}  {r.result.cls:<26}{len(r.deaths):>6}  {detail}")
    counts = {}
    for r in runs:
        counts.setdefault((r.route, r.result.cls), []).append(r.seed)
    print("\nBy route and outcome:")
    for (route, cls), seeds in counts.items():
        print(f"  {route}  {cls:<26} seeds {', '.join(map(str, seeds))}")


if __name__ == "__main__":
    sys.exit(main())
