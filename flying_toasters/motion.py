"""Tells a deliberate mouse movement from a bump of the desk or mouse."""
import math

# How long you have to keep moving the mouse, for each sensitivity setting.
SENSITIVITY = {"low": 0.5, "normal": 0.25, "high": 0.1}
STILL_SECONDS = 0.3  # a pause this long ends the movement
JITTER_PX = 10       # only filters out sensor jitter; not a user setting


class MouseWake:
    def __init__(self, sensitivity="normal"):
        self.needed = SENSITIVITY[sensitivity]
        self.reset()

    def reset(self):
        self.origin = self.started = self.last = None
        self.furthest = 0.0

    def moved(self, now, x, y):
        """Record a mouse position. Returns True once the movement is clearly deliberate."""
        if self.last is None or now - self.last > STILL_SECONDS:
            self.origin, self.started, self.furthest = (x, y), now, 0.0
        self.last = now
        self.furthest = max(self.furthest, math.dist(self.origin, (x, y)))
        return self.furthest > JITTER_PX and self.duration() >= self.needed

    def duration(self):
        return self.last - self.started if self.last is not None else 0.0
