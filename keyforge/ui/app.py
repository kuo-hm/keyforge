"""Adw.Application entrypoint for KeyForge."""

from __future__ import annotations

from pathlib import Path
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, Gtk

from keyforge.ui.window import KeyForgeWindow

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
APP_CSS = """
.key-pill {
    padding: 12px 20px;
    border-radius: 12px;
    background-color: alpha(@accent_bg_color, 0.14);
}
"""


class KeyForgeApp(Adw.Application):
    """GTK4 / Libadwaita application for KeyForge."""

    def __init__(self) -> None:
        super().__init__(
            application_id="dev.keyforge.App",
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )
        self._window: KeyForgeWindow | None = None

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        Gtk.Window.set_default_icon_name("dev.keyforge.App")

        display = Gdk.Display.get_default()
        if display is not None:
            if ASSETS_DIR.is_dir():
                theme = Gtk.IconTheme.get_for_display(display)
                theme.add_search_path(str(ASSETS_DIR))
            provider = Gtk.CssProvider()
            provider.load_from_string(APP_CSS)
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

        self._register_action("save", lambda *_: self._window and self._window.apply_and_reload(), "<Ctrl>s")
        self._register_action("new-custom", lambda *_: self._window and self._window.open_add_custom(), "<Ctrl>n")
        self._register_action("quit", lambda *_: self.quit(), "<Ctrl>q")

    def _register_action(self, name: str, callback, accel: str) -> None:
        action = Gio.SimpleAction.new(name, None)
        action.connect("activate", callback)
        self.add_action(action)
        self.set_accels_for_action(f"app.{name}", [accel])

    def do_activate(self) -> None:
        if self._window is None:
            self._window = KeyForgeWindow(self)
        self._window.present()


def launch_gui(argv: list[str] | None = None) -> int:
    app = KeyForgeApp()
    return app.run(argv if argv is not None else sys.argv[:1])
