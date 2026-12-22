"""Waits in the background and starts the toasters when nobody is using the computer."""
import os
import signal
import subprocess
import sys
import time

import gi

gi.require_version("GLibUnix", "2.0")
from gi.repository import Gio, GLib, GLibUnix  # noqa: E402

from . import config  # noqa: E402
from .gnome import Gnome  # noqa: E402


class Watcher:
    """GNOME does the timing. It holds its notification back while an app keeps the screen
    awake (e.g. a video), and starts a fresh countdown when that ends."""

    def __init__(self, gnome, play, load=config.load, seconds=None, log=lambda message: None, off=lambda: None):
        self.gnome, self.play, self.load, self.log = gnome, play, load, log
        self.off = off  # called when the toasters are switched off
        self.seconds = seconds  # overrides the setting, for testing
        self.watch = None
        self.toasters = None

    def shell_ready(self):
        self.watch = None  # GNOME Shell forgets old watches when it restarts
        self.apply_settings()

    def apply_settings(self):
        settings = self.load()
        if self.watch is not None:
            self.gnome.remove(self.watch)
            self.watch = None
        if settings["enabled"]:
            seconds = self.seconds or round(settings["start_after_minutes"] * 60)
            self.watch = self.gnome.when_idle(seconds, self.went_idle)
            self.log(f"toasters will start after {seconds} seconds idle")
        else:
            self.log("toasters are switched off, stopping")
            self.off()

    def went_idle(self):
        if self.toasters is not None and self.toasters.poll() is None:
            self.log("idle, but the toasters are already flying")
        elif self.gnome.blanked():
            self.log("idle, but the screen is already blank")
        elif self.gnome.inhibited():
            self.log("idle, but an app is keeping the screen awake")
        else:
            self.log("idle, starting the toasters")
            self.toasters = self.play()


def main(args, log):
    if not config.load()["enabled"]:
        log("the toasters are switched off")
        return 0
    lock = config.only_one("watch")
    for _ in range(20):  # the previous watcher may still be closing after a quick off and on
        if lock is not None:
            break
        time.sleep(0.1)
        lock = config.only_one("watch")
    if lock is None:
        log("the watcher is already running")
        return 0

    def play():
        command = [sys.executable, "-m", "flying_toasters", "play", "--idle", "--parent", str(os.getpid())]
        command += ["--windowed"] * args.windowed + ["--verbose"] * args.verbose
        return subprocess.Popen(command)

    loop = GLib.MainLoop()
    watcher = Watcher(Gnome(log=log), play, seconds=args.after, log=log, off=loop.quit)
    watcher.gnome.on_shell_ready(watcher.shell_ready)

    path = config.settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    monitor = Gio.File.new_for_path(str(path)).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
    pending = [0]

    def settings_changed(*_):  # saving can cause several notifications in a row
        if pending[0]:
            GLib.source_remove(pending[0])

        def apply():
            pending[0] = 0
            watcher.apply_settings()
            return False
        pending[0] = GLib.timeout_add(200, apply)

    monitor.connect("changed", settings_changed)
    for number in (signal.SIGINT, signal.SIGTERM):
        GLibUnix.signal_add(GLib.PRIORITY_HIGH, number, lambda *_: loop.quit() or True)
    loop.run()
    if watcher.toasters is not None and watcher.toasters.poll() is None:
        watcher.toasters.terminate()
        watcher.toasters.wait(3)
    return 0
