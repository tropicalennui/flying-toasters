"""Run with: python3 -m unittest discover -s tests -t ."""
import unittest

from flying_toasters.motion import MouseWake


def play(wake, start, seconds, position, step=0.008):
    """Feed positions to the detector; returns when it woke, in seconds from the start."""
    for n in range(int(seconds / step) + 1):
        t = n * step
        if wake.moved(start + t, *position(t / seconds)):
            return t
    return None


class MouseWakeTest(unittest.TestCase):
    def test_bump_like_the_real_one_is_ignored(self):
        self.assertIsNone(play(MouseWake(), 0, 0.04, lambda p: (44 * p, 0)))

    def test_bump_that_springs_back_is_ignored(self):
        self.assertIsNone(play(MouseWake(), 0, 0.18, lambda p: (80 * (1 - abs(2 * p - 1)), 0)))

    def test_separate_bumps_do_not_add_up(self):
        wake = MouseWake()
        for n in range(5):
            self.assertIsNone(play(wake, n * 0.6, 0.06, lambda p: (60 * n + 50 * p, 0)))

    def test_normal_movement_wakes_quickly(self):
        woke = play(MouseWake(), 0, 0.6, lambda p: (400 * p, 100 * p))
        self.assertIsNotNone(woke)
        self.assertLess(woke, 0.3)

    def test_slow_movement_wakes(self):
        self.assertIsNotNone(play(MouseWake(), 0, 1.0, lambda p: (60 * p, 0)))

    def test_sensitivity_changes_how_long_it_takes(self):
        times = [play(MouseWake(s), 0, 1.0, lambda p: (400 * p, 0)) for s in ("high", "normal", "low")]
        self.assertEqual(times, sorted(times))
        self.assertLess(times[0], 0.15)
        self.assertLess(times[2], 0.6)

    def test_long_tiny_jitter_is_ignored(self):
        self.assertIsNone(play(MouseWake(), 0, 2.0, lambda p: (6 * (int(p * 100) % 2), 0)))


if __name__ == "__main__":
    unittest.main()
