#!/bin/sh
# Removes everything install.sh added, including the settings.
#   --keep-settings   leave the settings file in place
set -eu
data=${XDG_DATA_HOME:-$HOME/.local/share}
config=${XDG_CONFIG_HOME:-$HOME/.config}
run=${XDG_RUNTIME_DIR:-$HOME/.cache}

for name in watch play; do
    lock=$run/flying-toasters-$name.lock
    [ -f "$lock" ] || continue
    pid=$(cat "$lock")
    # Only stop it if that process really is ours; the number may have been reused.
    if [ -n "$pid" ] && cat "/proc/$pid/cmdline" 2>/dev/null | tr '\0' ' ' | grep -q "flying_toasters $name"; then
        kill "$pid" 2>/dev/null || true
        for _ in 1 2 3 4 5 6 7 8 9 10; do
            kill -0 "$pid" 2>/dev/null || break
            sleep 0.2
        done
    fi
    rm -f "$lock"
done

rm -f "$config/autostart/flying-toasters.desktop" \
      "$data/applications/flying-toasters.desktop" \
      "$data/icons/hicolor/256x256/apps/flying-toasters.png"
rm -rf "$data/flying-toasters"
if [ "${1:-}" != --keep-settings ]; then
    rm -rf "$config/flying-toasters"
fi
echo "Flying Toasters has been removed."
