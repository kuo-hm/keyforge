#!/usr/bin/env python3
"""KeyForge CLI and GUI launcher."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from keyforge import __version__
from keyforge.lua_store import (
    load_builtin_shortcuts,
    load_custom_shortcuts,
    reload_hyprland,
)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if not args:
        from keyforge.ui.app import launch_gui

        return launch_gui()

    cmd = args[0]
    if cmd in ("-h", "--help", "help"):
        print(
            f"KeyForge {__version__} — Fedora / Hyprland / Caelestia Shortcut Manager\n\n"
            "Usage:\n"
            "  keyforge            Open the KeyForge desktop app\n"
            "  keyforge --list     List all active built-in and custom shortcuts\n"
            "  keyforge --reload   Reload Hyprland configuration\n"
            "  keyforge --help     Show this help message\n"
        )
        return 0

    if cmd in ("-v", "--version"):
        print(f"keyforge {__version__}")
        return 0

    if cmd == "--list":
        builtins, _ = load_builtin_shortcuts()
        customs = load_custom_shortcuts()
        for b in builtins:
            tag = " [modified]" if b.is_modified else ""
            print(f"{', '.join(b.bindings):<36} {b.label} ({b.var_name}){tag}")
        for c in customs:
            state = "enabled" if c.enabled else "disabled"
            print(f"{c.key:<36} [Custom:{state}] {c.name} -> {c.value}")
        return 0

    if cmd == "--reload":
        ok, msg = reload_hyprland()
        print(msg, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1

    print(f"Unknown option: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
