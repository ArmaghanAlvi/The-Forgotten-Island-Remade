"""Frame loop, events, views and tweens (contract section 6). No threads.

How a frame works in run_view():
  1. view.tick(now)
  2. the whole buffer is cleared, then every background layer draws
     (layer(term, now)), then view.draw(term, rect, now)
  3. term.flush() sends only the cells that changed (nothing if idle)
  4. events are read until the next frame is due and fed to view.on_event

Because the buffer is cleared every frame, background layers must draw
everything they want to keep on screen. Resize events always reach the view.

Extras beyond the contract:
  - run_view's `rect` may also be a zero-argument callable returning a Rect
    (or None); it is called every frame, so the overlay can follow a resize.
  - run_view / wait / fade accept clock= (default time.monotonic) for tests.
  - fade(term, rect, start, end, background, duration=0.6, steps=8, ...)
    runs a stepped set_dim fade (contract section 7) and leaves the final
    dim factor in place.
  - Tween takes an optional ease= function mapping 0..1 to 0..1.
"""

from __future__ import annotations

import time
from typing import Callable

from .term import Key, Mouse, Resize, Event  # re-exported: ui.loop.Key etc.

__all__ = ["Key", "Mouse", "Resize", "Event", "View", "run_view", "wait", "fade", "Tween"]

Layer = Callable[..., None]


class View:
    """Base class for overlay screens (menus, hunt, combat)."""

    done: bool = False
    result: object = None

    def draw(self, term, rect, now: float) -> None:
        pass

    def on_event(self, ev) -> None:
        pass

    def tick(self, now: float) -> None:
        pass


def _kept(ev, discard_input: bool) -> bool:
    """With discard_input, only resizes and mouse movement (for hover) get through."""
    if not discard_input:
        return True
    if isinstance(ev, Resize):
        return True
    return isinstance(ev, Mouse) and ev.kind == "move"


def _draw_frame(term, background, now: float) -> None:
    term.clear()
    for layer in background:
        layer(term, now)


def run_view(term, view: View, rect, background: list[Layer],
             discard_input: bool = False, fps: int = 30, clock=time.monotonic) -> object:
    frame = 1.0 / max(1, fps)
    while not view.done:
        now = clock()
        view.tick(now)
        if view.done:
            break
        _draw_frame(term, background, now)
        r = rect() if callable(rect) else rect
        if r is not None:
            view.draw(term, r, now)
        term.flush()
        deadline = now + frame
        while not view.done:
            remaining = deadline - clock()
            for ev in term.read_events(max(0.0, remaining)):
                if _kept(ev, discard_input):
                    view.on_event(ev)
                    if view.done:
                        break
            if clock() >= deadline:
                break
    return view.result


def wait(term, seconds: float, background: list[Layer], discard_input: bool = True,
         fps: int = 30, clock=time.monotonic) -> None:
    """Keep drawing frames for `seconds`.

    discard_input=True reads and throws away every key and click (mouse
    movement has no view to go to here). discard_input=False doesn't read
    input at all, so keys stay queued for whatever comes next.
    There is no view to hand a Resize to: the terminal's buffer is resized
    anyway, so layers that keep a layout should rebuild it when
    (term.cols, term.rows) changes.
    """
    frame = 1.0 / max(1, fps)
    start = clock()
    end = start + max(0.0, seconds)
    while True:
        now = clock()
        _draw_frame(term, background, now)
        term.flush()
        if now >= end:
            return
        deadline = min(now + frame, end)
        if discard_input:
            while True:
                remaining = deadline - clock()
                term.read_events(max(0.0, remaining))   # thrown away; resizes are applied inside
                if clock() >= deadline:
                    break
        else:
            term.poll_resize()
            remaining = deadline - clock()
            if remaining > 0:
                time.sleep(remaining)


def fade(term, rect, start: float, end: float, background: list[Layer],
         duration: float = 0.6, steps: int = 8, discard_input: bool = True,
         fps: int = 30, clock=time.monotonic) -> None:
    """Dim `rect` from factor `start` to `end` in `steps` even steps over `duration` s."""
    steps = max(1, steps)
    t0 = clock()

    def layer(t, now):
        k = steps if duration <= 0 else min(steps, int((now - t0) / duration * steps))
        t.set_dim(rect, start + (end - start) * k / steps)

    term.set_dim(rect, start)
    wait(term, duration, list(background) + [layer], discard_input, fps, clock)
    term.set_dim(rect, end)
    term.flush()


class Tween:
    """A value moving linearly from start to end over duration seconds, starting at now."""

    def __init__(self, start: float, end: float, duration: float, now: float,
                 ease: Callable[[float], float] | None = None) -> None:
        self.start = start
        self.end = end
        self.duration = duration
        self.t0 = now
        self.ease = ease

    def progress(self, now: float) -> float:
        if self.duration <= 0:
            return 1.0
        return max(0.0, min(1.0, (now - self.t0) / self.duration))

    def value(self, now: float) -> float:
        p = self.progress(now)
        if self.ease is not None:
            p = self.ease(p)
        return self.start + (self.end - self.start) * p

    def done(self, now: float) -> bool:
        return self.progress(now) >= 1.0
