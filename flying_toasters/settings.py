"""The settings window: the toasters' own options, then GNOME's screen blank and lock."""
import pathlib
import subprocess
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from . import config  # noqa: E402

APP_ID = "io.github.tropicalennui.FlyingToasters"
LAUNCHER = pathlib.Path(__file__).resolve().parent.parent / "flying-toasters"
START_CHOICES = [(m, config.minutes_text(m)) for m in (1, 2, 3, 5, 8, 10, 15)]
SENSITIVITY_CHOICES = [("low", "Low"), ("normal", "Normal"), ("high", "High")]
# The same choices GNOME Settings offers, in seconds.
BLANK_CHOICES = [(m * 60, config.minutes_text(m)) for m in (1, 2, 3, 4, 5, 8, 10, 12, 15)] + [(0, "Never")]
LOCK_CHOICES = [(0, "Immediately"), (30, "30 seconds")] + [
    (m * 60, config.minutes_text(m)) for m in (1, 2, 3, 5, 30)] + [(3600, "1 hour")]


class Choice:
    """A dropdown row tied to a value. A value that isn't on the list is added to it."""

    def __init__(self, title, subtitle, choices, describe, changed):
        self.standard, self.describe, self.changed = choices, describe, changed
        self.row = Adw.ComboRow(title=title, subtitle=subtitle)
        self.showing = False
        self.values = []
        self.row.connect("notify::selected", self.selected)

    def show(self, value):
        choices = list(self.standard)
        if value not in [v for v, _ in choices]:
            choices.append((value, self.describe(value)))
        self.showing = True  # don't treat this as the user choosing something
        values = [v for v, _ in choices]
        if values != self.values:
            self.values = values
            self.row.set_model(Gtk.StringList.new([text for _, text in choices]))
        self.row.set_selected(self.values.index(value))
        self.showing = False

    def selected(self, *_):
        if not self.showing and self.row.get_selected() < len(self.values):
            value = self.values[self.row.get_selected()]
            # Wait until the dropdown has finished, because this may rebuild its list.
            GLib.idle_add(lambda: self.changed(value) and False)


class Window(Adw.ApplicationWindow):
    def __init__(self, app, **kwargs):
        super().__init__(application=app, title="Flying Toasters", default_width=520, default_height=660, **kwargs)
        self.settings = config.load()
        self.session = Gio.Settings.new("org.gnome.desktop.session")
        self.lock = Gio.Settings.new("org.gnome.desktop.screensaver")

        self.banner = Adw.Banner()
        page = Adw.PreferencesPage()
        page.add(self.toaster_group())
        page.add(self.gnome_group())
        view = Adw.ToolbarView()
        view.add_top_bar(Adw.HeaderBar())
        view.add_top_bar(self.banner)
        view.set_content(page)
        self.set_content(view)

        self.session.connect("changed::idle-delay", self.refresh)
        self.lock.connect("changed", self.refresh)
        self.refresh()

    def toaster_group(self):
        self.toasters = Adw.PreferencesGroup(title="Toasters")
        self.enabled = Adw.SwitchRow(title="Release the toasters", active=self.settings["enabled"],
                                     subtitle="Off means nothing runs in the background")
        self.enabled.connect("notify::active", lambda row, _: self.release(row.get_active()))
        self.start = Choice("Start after", "How long the computer must be idle", START_CHOICES,
                            config.minutes_text, lambda v: self.change("start_after_minutes", v))
        self.mouse = Choice("Mouse sensitivity", "How easily moving the mouse closes the toasters",
                            SENSITIVITY_CHOICES, str, lambda v: self.change("mouse_sensitivity", v))
        preview = Gtk.Button(label="Preview", valign=Gtk.Align.CENTER)
        preview.connect("clicked", self.preview)
        see = Adw.ActionRow(title="See them now", subtitle="Press any key or move the mouse to close them")
        see.add_suffix(preview)
        see.set_activatable_widget(preview)
        for row in (self.enabled, self.start.row, self.mouse.row, see):
            self.toasters.add(row)
        return self.toasters

    def gnome_group(self):
        group = Adw.PreferencesGroup(
            title="Screen", description="These are GNOME's own settings, and also appear in the Settings app.")

        def seconds(value):
            return f"{value} seconds" if value % 60 else config.minutes_text(value / 60)
        self.blank = Choice("Screen blank after", "", BLANK_CHOICES, seconds,
                            lambda v: self.session.set_uint("idle-delay", v))
        self.autolock = Adw.SwitchRow(title="Automatic screen lock")
        self.lock.bind("lock-enabled", self.autolock, "active", Gio.SettingsBindFlags.DEFAULT)
        self.delay = Choice("Lock after screen blanks", "", LOCK_CHOICES, seconds,
                            lambda v: self.lock.set_uint("lock-delay", v))
        self.lock.bind("lock-enabled", self.delay.row, "sensitive",
                       Gio.SettingsBindFlags.GET | Gio.SettingsBindFlags.NO_SENSITIVITY)
        for row in (self.blank.row, self.autolock, self.delay.row):
            group.add(row)
        return group

    def change(self, name, value):
        if self.settings[name] != value:
            self.settings[name] = value
            config.save(self.settings)
        self.refresh()

    def release(self, on):
        """The watcher stops itself when switched off, so only starting needs doing here."""
        self.change("enabled", on)
        if on:
            subprocess.Popen([LAUNCHER, "watch"], start_new_session=True, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def refresh(self, *_):
        """Show the current values, including changes made in GNOME Settings."""
        blank = self.session.get_uint("idle-delay")
        self.start.show(self.settings["start_after_minutes"])
        self.mouse.show(self.settings["mouse_sensitivity"])
        self.blank.show(blank)
        self.delay.show(self.lock.get_uint("lock-delay"))
        message, problem = config.outlook(self.settings, blank)
        self.toasters.set_description("" if problem else message)
        self.banner.set_title(message if problem else "")
        self.banner.set_revealed(problem)

    def preview(self, *_):
        Gio.Subprocess.new([sys.executable, "-m", "flying_toasters", "play"], Gio.SubprocessFlags.NONE)


def main(args, log):
    app = Adw.Application(application_id=APP_ID)
    # Opening it a second time brings the existing window forward.
    app.connect("activate", lambda a: (a.get_active_window() or Window(a)).present())
    return app.run([])
