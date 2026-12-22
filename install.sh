#!/bin/sh
# Installs Flying Toasters for the current user. No sudo needed. Run it again to update.
#   ./install.sh              install and start waiting for idle
#   ./install.sh --no-start   install, but don't start until the next login
set -eu
here=$(dirname "$(readlink -f "$0")")
data=${XDG_DATA_HOME:-$HOME/.local/share}
config=${XDG_CONFIG_HOME:-$HOME/.config}
app=$data/flying-toasters

if ! python3 - <<'PY' 2>/dev/null
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GLibUnix", "2.0")
from gi.repository import Adw, GLibUnix, Gtk
PY
then
    echo "Flying Toasters needs GTK 4 and libadwaita for Python. On Ubuntu, install it with:"
    echo "    sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1"
    echo "Then run this again."
    exit 1
fi

# Remove the previous version first, but keep the settings.
if [ -d "$app" ]; then "$here/uninstall.sh" --keep-settings >/dev/null; fi

mkdir -p "$app" "$data/applications" "$data/icons/hicolor/256x256/apps" "$config/autostart"
cp -r "$here/flying_toasters" "$here/flying-toasters" "$here/uninstall.sh" "$app/"
rm -rf "$app/flying_toasters/__pycache__"
cp "$here/art/icon.png" "$data/icons/hicolor/256x256/apps/flying-toasters.png"

cat > "$data/applications/flying-toasters.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Flying Toasters
Comment=Winged toasters for when you're away
Exec="$app/flying-toasters" settings
Icon=flying-toasters
Categories=Utility;
Keywords=screensaver;toaster;toast;
StartupNotify=true
StartupWMClass=io.github.tropicalennui.FlyingToasters
Actions=play;

[Desktop Action play]
Name=Show Toasters Now
Exec="$app/flying-toasters" play
DESKTOP

cat > "$config/autostart/flying-toasters.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Flying Toasters
Comment=Start the flying toasters when the computer is idle
Exec="$app/flying-toasters" watch
Icon=flying-toasters
OnlyShowIn=GNOME;
NoDisplay=true
DESKTOP

echo "Flying Toasters is installed. Open it from your apps to change the settings."
if [ "${1:-}" = --no-start ]; then
    echo "It will start waiting for idle the next time you log in."
else
    setsid -f "$app/flying-toasters" watch >/dev/null 2>&1 </dev/null
    echo "The toasters will fly after 2 minutes idle, unless you've changed the setting."
fi
echo "To remove it: \"$app/uninstall.sh\""
# A Git clone is probably someone's working copy, so only say this for a plain download.
if [ ! -e "$here/.git" ]; then echo "You can delete this folder now."; fi
