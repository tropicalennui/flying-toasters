"""The flying toasters themselves: a GTK widget that fills whatever window it's in."""
import functools
import math
import os
import pathlib
import random
import sys

import gi

# GTK's Vulkan drawing prints warnings when a window goes full screen, so use OpenGL.
os.environ.setdefault("GSK_RENDERER", "gl")

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Graphene", "1.0")
gi.require_version("Gsk", "4.0")
from gi.repository import Gdk, GLib, Graphene, Gsk, Gtk  # noqa: E402

ASSETS = pathlib.Path(__file__).resolve().parent / "assets"
ASPECT = 720 / 864
SLOPE = 0.42  # how far things drop for each step left; matches the way the toaster faces
KINDS = {  # relative size, seconds per swing
    "toaster": (1.0, 1.1),
    "upright": (0.75, 5.0),
    "flat": (0.75, 6.0),
}


@functools.cache
def load_frames(kind):
    """Load a set of pictures once, however many monitors use them."""
    files = sorted(ASSETS.glob(f"{kind}_*.png"))
    if not files:
        sys.exit(f"No pictures in {ASSETS}. Run: python3 art/render_toaster.py flying_toasters/assets --frames")
    return [Gdk.Texture.new_from_filename(str(f)) for f in files]


class Flyer:
    def __init__(self, kind):
        self.kind = kind
        self.size, self.period = KINDS[kind]
        self.depth = random.uniform(0.6, 1.0)  # further away is smaller and slower
        self.period *= random.uniform(0.85, 1.15)
        self.phase = random.random()
        self.speed = random.uniform(0.9, 1.1)
        self.x = self.y = 0.0

    def width(self, height):
        return height * 0.50 * self.size * self.depth


class Sky(Gtk.Widget):
    def __init__(self, toasters=6, slices=4):  # slices of each kind of toast
        super().__init__(hexpand=True, vexpand=True)
        self.frames = {kind: load_frames(kind) for kind in KINDS}
        kinds = ["toaster"] * toasters + ["upright", "flat"] * slices
        self.flyers = sorted((Flyer(k) for k in kinds), key=lambda f: f.depth)
        self.last = None
        self.ticks = 0
        self.area = None
        self.add_tick_callback(self.tick)

    def place(self, flyer, w, h, anywhere):
        """Pick the emptiest of a few random spots, on screen or just off the top or right edge."""
        size = flyer.width(h)
        best = None
        for _ in range(40):
            if anywhere:
                x, y = random.uniform(0, w), random.uniform(0, h)
            elif random.random() * (w * SLOPE + h) < h:
                x, y = w + size / 2, random.uniform(-0.1 * h, 0.9 * h)
            else:
                x, y = random.uniform(0.15 * w, w), -size * ASPECT / 2
            gap = min((math.hypot(x - o.x, y - o.y) for o in self.flyers if o is not flyer), default=0)
            if best is None or gap > best[0]:
                best = gap, x, y
        _, flyer.x, flyer.y = best

    def tick(self, _widget, clock):
        now = clock.get_frame_time() / 1e6
        step = min(now - self.last, 0.1) if self.last else 0
        self.last = now
        self.ticks += 1
        w, h = self.get_width(), self.get_height()
        if w and h:
            if self.area is None:
                for flyer in self.flyers:
                    flyer.x = flyer.y = -1e6
                for flyer in self.flyers:
                    self.place(flyer, w, h, True)
            elif self.area != (w, h):  # keep the same arrangement when the window changes size
                for flyer in self.flyers:
                    flyer.x *= w / self.area[0]
                    flyer.y *= h / self.area[1]
            self.area = w, h
            for f in self.flyers:
                travel = h * 0.20 * f.depth * f.speed * step
                f.x -= travel
                f.y += travel * SLOPE
                f.phase = (f.phase + step / f.period) % 1
                half = f.width(h) / 2
                if f.x < -half or f.y > h + half * ASPECT:
                    self.place(f, w, h, False)
            self.queue_draw()
        return GLib.SOURCE_CONTINUE

    def do_snapshot(self, snapshot):
        w, h = self.get_width(), self.get_height()
        black = Gdk.RGBA()
        black.parse("black")
        snapshot.append_color(black, Graphene.Rect().init(0, 0, w, h))
        snapshot.push_clip(Graphene.Rect().init(0, 0, w, h))
        for f in self.flyers:
            frames = self.frames[f.kind]
            swing = 0.5 + 0.5 * math.sin(f.phase * 2 * math.pi)
            fw = f.width(h)
            fh = fw * ASPECT
            # Toasters rise slightly as their wings push down.
            bob = fh * 0.02 * math.cos(f.phase * 2 * math.pi) if f.kind == "toaster" else 0
            snapshot.append_scaled_texture(
                frames[round(swing * (len(frames) - 1))], Gsk.ScalingFilter.LINEAR,
                Graphene.Rect().init(f.x - fw / 2, f.y - fh / 2 + bob, fw, fh))
        snapshot.pop()
