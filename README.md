# KeyForge

Native GTK4 / Libadwaita desktop app for viewing, editing, recording, and reloading Fedora / Hyprland / Caelestia keyboard shortcuts (including remapping the laptop Copilot key `SUPER + SHIFT + F23`).

## Features

- **Built-in Caelestia & Hyprland Shortcuts**: Reads `~/.config/hypr/variables.lua` overlaid with `~/.config/caelestia/hypr-vars.lua`, preserving all non-keybind overrides and showing modified badges with one-click reset.
- **Custom Shortcuts & Copilot Key Presets**: Add custom `exec`, `caelestia:global`, or Hyprland Lua binds stored in `~/.config/keyforge/custom_shortcuts.json` and generated into `~/.config/caelestia/hypr-custom-binds.lua`.
- **Live Key Recorder**: Press any key combination directly (including `SUPER + SHIFT + F23`, `XF86*`, `Print`, arrows, etc.).
- **Conflict Detection & One-Click Reload**: Highlights duplicate bindings and reloads Hyprland via `hyprctl reload` + `hyprctl configerrors`.

## Requirements

- Python 3
- GTK 4 & Libadwaita (`python3-gobject`, `gtk4`, `libadwaita`)
- Hyprland (with Caelestia Lua config)

Zero `pip` dependencies required.

## Install

```bash
./install.sh
```

This installs `~/.local/bin/keyforge`, the desktop entry, and the scalable SVG icon.

## Usage

```bash
keyforge            # Open the GUI
keyforge --list     # List all active built-in and custom shortcuts
keyforge --reload   # Reload Hyprland configuration
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```
