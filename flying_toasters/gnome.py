"""Talks to GNOME: idle time, screen blanking, suspend, and apps keeping the screen awake."""
from gi.repository import Gio, GLib

IDLE_FLAG = 8  # GNOME session manager: "don't treat the session as idle"


class Gnome:
    IDLE = ("org.gnome.Mutter.IdleMonitor", "/org/gnome/Mutter/IdleMonitor/Core",
            "org.gnome.Mutter.IdleMonitor")
    SESSION = ("org.gnome.SessionManager", "/org/gnome/SessionManager",
               "org.gnome.SessionManager")

    SCREEN = ("org.gnome.ScreenSaver", "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver")

    def __init__(self, on_blank=None, on_sleep=None, log=lambda message: None):
        self.log = log
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.system = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        self.on_blank, self.on_sleep = on_blank, on_sleep
        self.watches = {}
        self.listen(self.bus, *self.IDLE, "WatchFired", self._watch_fired)
        self.listen(self.bus, *self.SCREEN, "ActiveChanged", self._blank)
        self.listen(self.system, "org.freedesktop.login1", "/org/freedesktop/login1",
                    "org.freedesktop.login1.Manager", "PrepareForSleep", self._sleep)

    @staticmethod
    def listen(bus, name, path, interface, member, callback):
        bus.signal_subscribe(name, interface, member, path, None,
                             Gio.DBusSignalFlags.NONE,
                             lambda *a: callback(a[5].unpack()[0]))

    def call(self, target, method, args=None):
        name, path, interface = target
        reply = self.bus.call_sync(name, path, interface, method, args, None,
                                   Gio.DBusCallFlags.NONE, 3000, None).unpack()
        return reply[0] if reply else None

    def idle_seconds(self):
        return self.call(self.IDLE, "GetIdletime") / 1000

    def inhibited(self):
        return self.call(self.SESSION, "IsInhibited", GLib.Variant("(u)", (IDLE_FLAG,)))

    def blanked(self):
        return self.call(self.SCREEN, "GetActive")

    def on_shell_ready(self, callback):
        """Call back whenever GNOME Shell is up, now or later (e.g. during login)."""
        Gio.bus_watch_name(Gio.BusType.SESSION, self.IDLE[0], Gio.BusNameWatcherFlags.NONE,
                           lambda *_: callback(), None)

    def when_idle(self, seconds, callback):
        watch = self.call(self.IDLE, "AddIdleWatch", GLib.Variant("(t)", (seconds * 1000,)))
        self.watches[watch] = callback
        return watch

    def when_active(self, callback):
        self.watches[self.call(self.IDLE, "AddUserActiveWatch")] = callback

    def remove(self, watch):
        self.watches.pop(watch, None)
        self.call(self.IDLE, "RemoveWatch", GLib.Variant("(u)", (watch,)))

    def _watch_fired(self, watch):
        # Watch ids are shared by every listener, so ignore ones that aren't ours.
        if watch in self.watches:
            self.watches[watch]()

    def _blank(self, active):
        self.log(f"GNOME says the screen is {'blank' if active else 'back on'}")
        if active and self.on_blank:
            self.on_blank()

    def _sleep(self, starting):
        self.log(f"suspend signal: PrepareForSleep({starting})")
        if starting and self.on_sleep:
            self.on_sleep()
