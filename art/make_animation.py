#!/usr/bin/env python3
"""Make the looping animation used in the README (needs python3-pil).

usage: python3 art/make_animation.py art/flying.webp [quality, 0 to 100]
"""
import math
import pathlib
import random
import sys

from PIL import Image

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "flying_toasters" / "assets"
WIDTH, HEIGHT, SECONDS, FPS = 720, 405, 6, 20
SLOPE = 0.42
# (kind, picture width, how many share the path, swings per loop). Everything on a path is
# identical and evenly spaced, so by the end of the loop each has moved to where the next began.
PATHS = [("toaster", 230, 2, 5), ("toaster", 200, 2, 6), ("toaster", 160, 3, 5), ("toaster", 150, 3, 6),
         ("upright", 150, 2, 1), ("upright", 115, 3, 1), ("flat", 150, 2, 1), ("flat", 115, 3, 1)]


def places(path, start, phase, t):
    """Where everything on one path is, t of the way through the loop (0 to 1)."""
    _, size, count, _ = path
    for n in range(count):
        along = (phase + n + t) / count % 1
        run = WIDTH + size
        yield WIDTH + size / 2 - run * along, start + run * SLOPE * along


def crowding(layout):
    """Lower is better: counts how much things overlap, and how uneven the sky is."""
    score, shown = 0, []
    for step in range(12):
        seen = [(x, y, p[1]) for p, s, f in layout for x, y in places(p, s, f, step / 12)
                if 0 < x < WIDTH and 0 < y < HEIGHT]
        shown.append(len(seen))
        for i, (x, y, a) in enumerate(seen):
            for u, v, b in seen[:i]:
                score += max(0, (a + b) * 0.36 - math.hypot(x - u, (y - v) * 1.2)) ** 2
    return score + 4000 * (max(shown) - min(shown)) - 2500 * min(shown)


def main():
    rng = random.Random(7)

    def spot(path):
        return path, rng.uniform(-WIDTH * SLOPE * 0.8, HEIGHT * 0.8), rng.random()
    layout = [spot(p) for p in PATHS]
    best = crowding(layout)
    for _ in range(4000):
        n = rng.randrange(len(PATHS))
        trial = layout[:n] + [spot(PATHS[n])] + layout[n + 1:]
        score = crowding(trial)
        if score < best:
            layout, best = trial, score
    pictures = {}
    for kind, size in {(p[0], p[1]) for p in PATHS}:
        pictures[kind, size] = [Image.open(f).resize((size, round(size * 720 / 864)), Image.Resampling.LANCZOS)
                                for f in sorted(ASSETS.glob(f"{kind}_*.png"))]
    frames = []
    for n in range(SECONDS * FPS):
        t = n / (SECONDS * FPS)
        frame = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 255))
        for path, start, phase in sorted(layout, key=lambda item: item[0][1]):
            kind, size, _, swings = path
            views = pictures[kind, size]
            swing = 0.5 + 0.5 * math.sin(2 * math.pi * (t * swings + phase))
            view = views[round(swing * (len(views) - 1))]
            for x, y in places(path, start, phase, t):
                layer = Image.new("RGBA", frame.size)
                layer.paste(view, (round(x - view.width / 2), round(y - view.height / 2)))
                frame.alpha_composite(layer)
        frames.append(frame.convert("RGB"))
    frames[0].save(sys.argv[1], save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0,
                   quality=int(sys.argv[2]) if len(sys.argv) > 2 else 60, method=6)


if __name__ == "__main__":
    main()
