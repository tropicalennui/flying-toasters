# Flying Toasters

Winged toasters and toast fly across every monitor when you leave your computer alone. A little nostalgia for GNOME, which has no screensavers of its own.

![Winged toasters and slices of toast flying across a black screen](art/flying.webp)

## What it does

- Starts after 2 minutes idle and covers every monitor.
- Closes on any key, click, scroll or deliberate mouse movement. A bump of the desk doesn't count.
- Stays away while an app is keeping the screen awake, such as a playing video.
- Closes when GNOME blanks the screen, and never changes GNOME's own blank, lock or suspend settings.

It isn't a lock screen and gives no security. If you need one, turn on GNOME's screen lock.

## Install

It's been tested on Ubuntu 26.04 with GNOME 50 on Wayland. Other recent GNOME desktops may work. It needs Python 3, GTK 4 and libadwaita:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

Download or clone this repository, then run this from its folder:

```sh
./install.sh
```

It installs only for you, inside your home folder, and doesn't need `sudo`. To update, get the new version and run `./install.sh` again.

## Use

It starts by itself when you log in. Open **Flying Toasters** from your apps to change the settings or see a preview. Right-click its icon and choose **Show Toasters Now** to skip the settings.

![The settings window](art/settings.png)

The window also shows GNOME's own screen blank and lock settings, and warns you if the screen would go blank before the toasters start.

## Uninstall

```sh
~/.local/share/flying-toasters/uninstall.sh
```

This removes everything, including the settings.

## For developers

```sh
./flying-toasters play --windowed --verbose   # try it in a window
python3 -m unittest discover -s tests -t .    # run the tests
```

The artwork is a 3D model in `art/toaster.frag`. After changing it, redraw the pictures with `python3 art/render_toaster.py flying_toasters/assets --frames` and the animation above with `python3 art/make_animation.py art/flying.webp`. Both need `python3-pil`.

## Credits

Inspired by the flying toasters in Berkeley Systems' After Dark. The artwork and code here are original, and this project isn't connected with After Dark or its owners.

## Licence

[MIT](LICENSE)
