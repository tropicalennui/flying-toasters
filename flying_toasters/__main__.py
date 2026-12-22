"""Command line: `settings` opens the settings window, `play` shows the toasters now, `watch` waits for the computer to be idle."""
import argparse
import sys
import time

from gi.repository import GLib

START = time.monotonic()


def main():
    parser = argparse.ArgumentParser(prog="flying-toasters", description="Flying Toasters, a screensaver for GNOME.")
    commands = parser.add_subparsers(dest="command", required=True)
    play = commands.add_parser("play", help="show the toasters now")
    play.add_argument("--seconds", type=int, default=0, help="close after this long")
    play.add_argument("--idle", action="store_true", help=argparse.SUPPRESS)  # started by the watcher
    play.add_argument("--parent", type=int, default=0, help=argparse.SUPPRESS)
    watch = commands.add_parser("watch", help="start the toasters whenever the computer is idle")
    watch.add_argument("--after", type=int, help="idle seconds, instead of the saved setting")
    settings = commands.add_parser("settings", help="open the settings window")
    for command in (play, watch):
        command.add_argument("--windowed", action="store_true", help="use one ordinary window")
    for command in (play, watch, settings):
        command.add_argument("--verbose", action="store_true", help="say what's happening")
    args = parser.parse_args()
    GLib.set_prgname("flying-toasters")  # lets GNOME match the window to the app icon

    def log(message):
        if args.verbose:
            print(f"[{args.command} {time.monotonic() - START:7.2f}s] {message}", flush=True)

    if args.command == "play":
        from . import play as module
    elif args.command == "settings":
        from . import settings as module
    else:
        from . import watch as module
    return module.main(args, log)


if __name__ == "__main__":
    sys.exit(main())
