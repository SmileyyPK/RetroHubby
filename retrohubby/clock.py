"""Timers behind one small interface, so game logic can be tested without waiting."""
from __future__ import annotations

import heapq
import itertools
import threading
import time


class Scheduler:
    """Real time. Callbacks run on a timer thread; the room lock serialises them."""

    def now(self) -> float:
        return time.monotonic()

    def later(self, delay: float, fn):
        timer = threading.Timer(max(0.0, delay), fn)
        timer.daemon = True
        timer.start()
        return timer.cancel


class ManualScheduler:
    """Test clock: nothing happens until advance() is called."""

    def __init__(self):
        self.t = 0.0
        self.queue = []
        self.ids = itertools.count()

    def now(self) -> float:
        return self.t

    def later(self, delay: float, fn):
        entry = [self.t + max(0.0, delay), next(self.ids), fn]
        heapq.heappush(self.queue, entry)

        def cancel():
            entry[2] = None
        return cancel

    def advance(self, seconds: float):
        end = self.t + seconds
        while self.queue and self.queue[0][0] <= end:
            when, _, fn = heapq.heappop(self.queue)
            self.t = max(self.t, when)
            if fn:
                fn()
        self.t = end
