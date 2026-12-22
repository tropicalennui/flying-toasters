import unittest

from flying_toasters import config
from flying_toasters.watch import Watcher


class FakeGnome:
    def __init__(self):
        self.watches, self.next, self.is_blank, self.is_inhibited = {}, 1, False, False

    def when_idle(self, seconds, callback):
        self.watches[self.next] = seconds
        self.next += 1
        return self.next - 1

    def remove(self, watch):
        del self.watches[watch]

    def blanked(self):
        return self.is_blank

    def inhibited(self):
        return self.is_inhibited


class FakeToasters:
    running = True

    def poll(self):
        return None if self.running else 1


class WatcherTest(unittest.TestCase):
    def setUp(self):
        self.gnome, self.settings, self.started = FakeGnome(), dict(config.DEFAULTS), []

        def play():
            self.started.append(FakeToasters())
            return self.started[-1]
        self.stopped = []
        self.watcher = Watcher(self.gnome, play, load=lambda: self.settings, off=lambda: self.stopped.append(True))
        self.watcher.shell_ready()

    def test_waits_two_minutes_by_default(self):
        self.assertEqual(list(self.gnome.watches.values()), [120])

    def test_changed_time_replaces_the_old_one(self):
        self.settings["start_after_minutes"] = 5
        self.watcher.apply_settings()
        self.assertEqual(list(self.gnome.watches.values()), [300])

    def test_switching_off_stops_everything(self):
        self.settings["enabled"] = False
        self.watcher.apply_settings()
        self.assertEqual(self.gnome.watches, {})
        self.assertEqual(self.stopped, [True])

    def test_starts_once_then_again_after_closing_or_crashing(self):
        self.watcher.went_idle()
        self.watcher.went_idle()
        self.assertEqual(len(self.started), 1)
        self.started[0].running = False
        self.watcher.went_idle()
        self.assertEqual(len(self.started), 2)

    def test_stays_away_when_blank_or_kept_awake(self):
        self.gnome.is_blank = True
        self.watcher.went_idle()
        self.gnome.is_blank, self.gnome.is_inhibited = False, True
        self.watcher.went_idle()
        self.assertEqual(self.started, [])
