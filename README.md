# KuroCursor

A lightweight cursor-theme manager for Ubuntu / GNOME X11. Mix individual static and animated cursors from different themes, preview them at actual pixel size, and save your own cursor scheme.

[中文说明](README.zh-CN.md) · [Changelog](CHANGELOG.md)

![KuroCursor interface with synthetic test materials](docs/preview.png)

## Features

- A clean two-button workflow: select a cursor role, choose a material, save and apply.
- 22 cursor roles; mix installed Xcursor themes with imported `.cur`, `.ani`, `.ico`, and Xcursor files.
- Animated previews, 16–128 px real image sizes, proportional hotspot scaling, and reusable schemes.
- Complete Xcursor themes with common X11/GTK/Qt/browser aliases.
- Optional Firefox / Chromium Snap theme sharing through the `icon-themes` content interface.
- A small Python/Tkinter application; no Electron, web server, or resident daemon.

## Install

Target environment: Ubuntu 22.04, GNOME, X11. Extract the source archive or clone the repository, then run:

```bash
bash install.sh
```

The installer uses system Python, Tkinter and Pillow. It asks before installing missing APT dependencies. Run as your desktop user, not root. Use `bash install.sh --no-launch` to skip automatic startup. Existing schemes, imports, and previously installed themes are preserved.

Launch from the GNOME application menu, or run:

```bash
kurocursor
```

If the current shell has not loaded `~/.local/bin`, use `~/.local/bin/kurocursor` or `export PATH="$HOME/.local/bin:$PATH"`. From the source directory, `bash kurocursor` works after dependencies are installed.

## Use

1. Select the cursor role on the left.
2. Select a theme or **All materials** on the right, and choose a cursor. You can also import several supported files at once using the file dialog; hold Ctrl or Shift to select them. ZIP files must be extracted first.
3. Choose a real pixel size and select **Save & apply**. The first save asks for a scheme name.
4. Use the scheme selector to load a saved scheme, save a copy, or replace its base theme. The ellipsis menu contains reset and compatibility tools.

This repository is the **source-only edition**. It discovers installed system/user themes, and can import your own cursor assets. Third-party cursor packs are not redistributed here. The screenshots use generated geometric test cursors, not bundled themes. If you already have the full local v0.5.0 edition, upgrading with this source package does not remove its existing materials.

![Custom menu](docs/menu.png)

## Firefox / Chromium Snap

After saving and applying a scheme, close the browser and run:

```bash
kurocursor snap check
kurocursor snap sync
```

The optional helper builds a local unsigned, strictly confined content snap with cursor assets only, then installs/connects it after confirmation (sudo may be required). It leaves browser data, existing providers and browser sandboxing intact. Reopen the browser after synchronization, and repeat sync when you change the theme or size. Websites that deliberately supply their own CSS cursor images are not overridden.

`kurocursor snap remove` removes only the local provider. Compatibility is intended for GNOME X11; other desktops, Wayland and Flatpak are not guaranteed. The original interface parser fix for both `content` and `content[icon-themes]` is retained.

## Development and tests

Install `python3-tk`, `python3-pil`, `libxcursor1`, `xvfb`, and `xauth` on Ubuntu. Tests generate their own static CUR/ICO, animated ANI and Xcursor fixtures in temporary directories. They do not download artwork or modify real GNOME settings.

```bash
KUROCURSOR_NATIVE_TEST=1 /usr/bin/python3 test_kurocursor.py
xvfb-run -a /usr/bin/python3 test_gui.py
xvfb-run -a /usr/bin/python3 test_popups.py
```

The GitHub Actions workflow runs the same tests. Real Snap installation and rendering need an actual desktop; they are not covered by headless CI.

## Data and uninstall

- `~/Apps/KuroCursor/`: installed application.
- `~/.local/bin/kurocursor`: command-line launcher.
- `${XDG_CONFIG_HOME:-~/.config}/kurocursor/`: saved schemes, imported assets, and initial settings backup.
- `~/.icons/` and `${XDG_DATA_HOME:-~/.local/share}/icons/`: generated themes.

Restore the default cursor or original settings in the menu before uninstalling if desired. If installed, remove the optional Snap provider separately with `kurocursor snap remove`.

```bash
bash ~/Apps/KuroCursor/uninstall.sh
```

Uninstalling the application preserves user themes, saved schemes and imported files.

## Credits and licensing

See [NOTICE.md](NOTICE.md). No third-party artwork is included. KuroCursor's source-code license has not yet been selected; this package is prepared for a private initial repository pending the owner's license decision.
