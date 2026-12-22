# Flying Toasters

Winged toasters and toast fly across your monitors when you leave your computer alone, just like in the 90s. A little bit of nostalgia for GNOME, which doesn't ship with any screensaver functionality.

![Winged toasters and slices of toast flying across a black screen](art/flying.webp)

## What it does

 wit- Starts after the configured idle time.
- Closes on any key, click, scroll or deliberate mouse movement. A bump of the desk shouldn't count.
- Won't interrupt while an app is keeping the screen awake, like when playing a video.
- Stops when GNOME blanks the screen.

It isn't a lock screen and gives no security. If you need one, use GNOME's screen lock feature.

## Install

This project has been tested on Ubuntu 26.04 with GNOME 50 on Wayland. It's not guaranteed to work on any other configuration.

1. **Download it.** On this page, choose **Code → Download ZIP** and extract it. Or, if you use Git:

   ```sh
   git clone https://github.com/tropicalennui/flying-toasters.git
   ```

2. **Run the installer.** Open a terminal in the extracted folder and run:

   ```sh
   ./install.sh
   ```

That's usually it. The installer checks that you have everything it needs. If something's missing, it stops without changing anything and shows you the command to run, which on Ubuntu is:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

Run that, then run `./install.sh` again.

It installs to `~/.local/share/flying-toasters`, so the installer doesn't need `sudo`. You can delete the download afterwards.

To update, download the new version and run `./install.sh` again. Your settings are kept.

## Use

It starts by itself when you log in. Open **Flying Toasters** from your apps to change the settings or see a preview. Right-click the app icon and choose **Show Toasters Now** to skip the settings.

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

Inspired by the flying toasters in Berkeley Systems' After Dark. The artwork and code here are original. This project isn't connected with After Dark or its owners.

## Licence

[MIT](LICENSE)
