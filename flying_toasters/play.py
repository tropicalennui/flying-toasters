"""Shows the toasters on every monitor until someone comes back or GNOME blanks the screen."""
import ctypes
import os
import signal
import time

from .sky import Gdk, GLib, Gtk, Sky  # first, because it chooses the GTK version

from gi.repository import Gio

from . import config
from .gnome import Gnome
from .motion import MouseWake

GRACE_SECONDS = 2        # after a manual launch, your hand is still on the mouse
BLANK_MARGIN_SECONDS = 15  # GNOME takes about 10 seconds to fade out before it reports a blank


class Player:
    def __init__(self, args, log):
        self.args, self.log = args, log
        self.loop = GLib.MainLoop()
        self.gnome = Gnome(lambda: self.close("GNOME blanked the screen"),
                           lambda: self.close("the computer is suspending"), log)
        self.sensitivity = config.load()["mouse_sensitivity"]
        self.session = Gio.Settings.new("org.gnome.desktop.session")
        self.windows = []
        self.closing = False
        self.rebuild = 0
        self.last_input = 0.0

    def run(self):
        self.started = time.monotonic()
        monitors = Gdk.Display.get_default().get_monitors()
        self.open_windows()
        monitors.connect("items-changed", self.monitors_changed)
        GLib.timeout_add_seconds(5, self.check_blank)
        GLib.timeout_add(GRACE_SECONDS * 1000, self.watch_activity)
        if self.args.verbose:
            GLib.timeout_add(1500, self.report)
        if self.args.seconds:
            GLib.timeout_add_seconds(self.args.seconds, lambda: self.close("time limit reached"))
        self.loop.run()
        return 0

    def in_grace(self):
        return not self.args.idle and time.monotonic() - self.started < GRACE_SECONDS

    def open_windows(self):
        for monitor in Gdk.Display.get_default().get_monitors():
            window = Gtk.Window(title="Flying Toasters", decorated=self.args.windowed,
                                default_width=960, default_height=540)
            window.set_child(Sky())
            window.connect("close-request", lambda *_: self.close("window closed") or True)
            self.listen(window)
            if not self.args.windowed:
                window.set_cursor_from_name("none")
                window.fullscreen_on_monitor(monitor)
            window.present()
            self.windows.append((window, monitor))
            if self.args.windowed:
                break

    def monitors_changed(self, *_):
        """A monitor was plugged in or out. Wait for things to settle, then start again."""
        if self.rebuild:
            GLib.source_remove(self.rebuild)

        def reopen():
            self.rebuild = 0
            if not self.closing:
                self.log("monitors changed")
                old, self.windows = self.windows, []
                self.open_windows()
                for window, _ in old:
                    window.destroy()
            return False
        self.rebuild = GLib.timeout_add(500, reopen)

    def listen(self, window):
        wake = MouseWake(self.sensitivity)

        def closer(reason):
            def heard(*_):
                self.last_input = time.monotonic()
                self.close(reason)
                return True
            return heard

        def moved(_controller, x, y):
            now = self.last_input = time.monotonic()
            if not self.in_grace() and wake.moved(now, x, y):
                self.close("mouse moved")

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", closer("key press"))
        clicks = Gtk.GestureClick(button=0)
        clicks.connect("pressed", closer("mouse click"))
        wheel = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.BOTH_AXES)
        wheel.connect("scroll", closer("scroll"))
        motion = Gtk.EventControllerMotion()
        motion.connect("motion", moved)
        for controller in (keys, clicks, wheel, motion):
            controller.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
            window.add_controller(controller)

    def watch_activity(self):
        """Backup: GNOME saw a key or click, but our windows didn't (e.g. they lost focus)."""
        if self.closing or self.args.windowed:
            return False

        def active():
            seen = time.monotonic()
            GLib.timeout_add(500, check, seen)

        def check(seen):
            if self.last_input < seen - 0.5:
                self.close("activity elsewhere")
            else:
                self.watch_activity()  # our windows saw it, and it was only a bump
            return False
        self.gnome.when_active(active)
        return False

    def check_blank(self):
        """Backup, in case GNOME blanks the screen without saying so. 0 means never blank."""
        limit = self.session.get_uint("idle-delay")
        if limit and self.gnome.idle_seconds() > limit + BLANK_MARGIN_SECONDS and not self.gnome.inhibited():
            self.close("the screen should be blank by now")
        return not self.closing

    def report(self):
        for window, monitor in self.windows:
            area = monitor.get_geometry()
            self.log(f"{monitor.get_connector()}: window {window.get_width()}x{window.get_height()}, "
                     f"monitor {area.width}x{area.height}, focused {window.is_active()}")
        return False

    def close(self, reason):
        if self.closing:
            return False
        self.closing = True
        self.log(f"closing: {reason}")
        for window, _ in self.windows:
            window.destroy()
        GLib.timeout_add(50, self.loop.quit)
        return False


def main(args, log):
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    if args.parent:
        ctypes.CDLL(None).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG: close if the watcher dies
        if os.getppid() != args.parent:
            return 0
    lock = config.only_one("play")
    if lock is None:
        log("the toasters are already flying")
        return 0
    if not Gtk.init_check():
        log("no display to draw on")
        return 1
    return Player(args, log).run()
