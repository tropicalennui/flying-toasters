"""The user's toaster settings, kept in ~/.config/flying-toasters/settings.json."""
import fcntl
import json
import os
import pathlib

from .motion import SENSITIVITY

DEFAULTS = {"enabled": True, "start_after_minutes": 2, "mouse_sensitivity": "normal"}


def settings_path():
    base = os.environ.get("XDG_CONFIG_HOME") or pathlib.Path.home() / ".config"
    return pathlib.Path(base) / "flying-toasters" / "settings.json"


def load(path=None):
    """Read the settings. Anything missing or nonsensical falls back to its default."""
    settings = dict(DEFAULTS)
    try:
        saved = json.loads((path or settings_path()).read_text())
    except (OSError, ValueError):
        return settings
    if not isinstance(saved, dict):
        return settings
    if isinstance(saved.get("enabled"), bool):
        settings["enabled"] = saved["enabled"]
    minutes = saved.get("start_after_minutes")
    if isinstance(minutes, (int, float)) and not isinstance(minutes, bool) and 0 < minutes <= 24 * 60:
        settings["start_after_minutes"] = minutes
    if saved.get("mouse_sensitivity") in list(SENSITIVITY):
        settings["mouse_sensitivity"] = saved["mouse_sensitivity"]
    return settings


def only_one(name):
    """Take a lock so only one copy runs. Returns None if another copy already has it.

    The lock disappears with the program, even after a crash. Keep the returned file open.
    """
    folder = os.environ.get("XDG_RUNTIME_DIR") or pathlib.Path.home() / ".cache"
    lock = open(pathlib.Path(folder) / f"flying-toasters-{name}.lock", "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock.close()
        return None
    lock.truncate(0)
    lock.write(str(os.getpid()))
    lock.flush()
    return lock


def save(settings, path=None):
    """Write the settings in one step, so the watcher never sees a half-written file."""
    path = path or settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(settings, indent=2) + "\n")
    draft.replace(path)


def minutes_text(minutes):
    amount = f"{minutes:g}"
    return f"{amount} minute" if amount == "1" else f"{amount} minutes"


def outlook(settings, blank_seconds):
    """Describe what will happen. Returns (message, is it a problem?). 0 means never blank."""
    if not settings["enabled"]:
        return "The toasters are switched off.", False
    start = settings["start_after_minutes"]
    if not blank_seconds:
        return "Toasters will play until you come back.", False
    if start * 60 >= blank_seconds:
        return "The screen will blank before the toasters start.", True
    return f"Toasters will play for {minutes_text(blank_seconds / 60 - start)} before the screen blanks.", False
