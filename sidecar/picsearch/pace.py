"""Rate and ETA from recent, finished work only.

The old numbers were `done / (now - start)`: an average over the whole run.
That is wrong in three ways a user can see. Files a rescan skips cost ~0 s and
pull the average up. Time spent paused counted as time spent working. And the
first minute (model warm-up, a cold disk) weighed on the ETA for the whole run.

`Pace` keeps a sliding window of `(active time, finished count)` samples.
"""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable

# Long enough to ride over one GPU batch and one slow screenshot, short enough
# that a change in the work (new folder of RAWs) shows within half a minute.
WINDOW = 30.0
# Under this a rate is two samples a few ms apart: a number, not a measurement.
MIN_SPAN = 1.0
# Samples closer together than this are merged; bounds the window to ~600 entries.
MIN_GAP = 0.05
# How often a progress event may go out. Two a second reads as live.
EMIT_EVERY = 0.5


class Pace:
    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._idle = 0.0
        self._samples: deque[tuple[float, int]] = deque()
        self._last_emit: float | None = None

    def idle(self, seconds: float) -> None:
        """Time that was not work (a pause). Taken off the clock, so the rate does not sag."""
        self._idle += seconds

    def tick(self, done: int) -> None:
        """`done` = work that has *finished*, not work that has started."""
        now = self._clock() - self._idle
        # A skip pass ticks thousands of times a second; samples closer than
        # this carry no more information than the newer one.
        if(len(self._samples) > 1 and now - self._samples[-1][0] < MIN_GAP):
            self._samples[-1] = (now, done)
        else:
            self._samples.append((now, done))
        # Keep one sample at or past the window edge so the span covers the window.
        while(len(self._samples) > 2 and now - self._samples[1][0] >= WINDOW):
            self._samples.popleft()

    @property
    def rate(self) -> float:
        """Items per second over the window; 0.0 until there is something to measure."""
        if(len(self._samples) < 2):
            return 0.0
        t0, d0 = self._samples[0]
        t1, d1 = self._samples[-1]
        if(t1 - t0 < MIN_SPAN or d1 <= d0):
            return 0.0
        return (d1 - d0) / (t1 - t0)

    def eta(self, remaining: int) -> float:
        """Seconds left, or 0.0 when the rate is unknown (the UI hides a zero)."""
        rate = self.rate
        return max(0, remaining) / rate if rate > 0 else 0.0

    def due(self) -> bool:
        """True at most once per `EMIT_EVERY`; the first call is always due."""
        now = self._clock()
        if(self._last_emit is None or now - self._last_emit >= EMIT_EVERY):
            self._last_emit = now
            return True
        return False
