"""Live key-combination recorder dialog."""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gtk

from keyforge.lua_store import enter_record_submap, exit_record_submap
from keyforge.models import gdk_key_to_hypr, xkb_keysym_name


class KeyRecorderDialog(Adw.Dialog):
    """Modal dialog that captures a keyboard shortcut (including Copilot F23)."""

    def __init__(
        self,
        initial_key: str,
        on_accept: Callable[[str], None],
        conflict_lookup: Callable[[str], list[str]] | None = None,
        allow_reassign: bool = True,
    ) -> None:
        super().__init__()
        self._on_accept = on_accept
        self._conflict_lookup = conflict_lookup
        self._allow_reassign = allow_reassign
        self._captured = initial_key.strip()

        self.set_title("Record Shortcut")
        self.set_content_width(440)
        self.set_content_height(300)

        toolbar_view = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_show_end_title_buttons(False)
        header.set_show_start_title_buttons(False)

        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.connect("clicked", lambda *_: self.close())
        header.pack_start(cancel_btn)

        self._use_btn = Gtk.Button(label="Use Shortcut")
        self._use_btn.add_css_class("suggested-action")
        self._use_btn.set_sensitive(bool(self._captured))
        self._use_btn.connect("clicked", self._on_use_clicked)
        header.pack_end(self._use_btn)

        toolbar_view.add_top_bar(header)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_margin_top(20)
        box.set_margin_bottom(20)
        box.set_margin_start(24)
        box.set_margin_end(24)
        box.set_valign(Gtk.Align.CENTER)

        hint = Gtk.Label(
            label="Press any key combination (including the Copilot key).\nPress Esc alone to cancel."
        )
        hint.set_justify(Gtk.Justification.CENTER)
        hint.add_css_class("dim-label")
        box.append(hint)

        self._combo_label = Gtk.Label(label=self._captured or "Waiting for key press...")
        self._combo_label.add_css_class("title-2")
        self._combo_label.add_css_class("key-pill")
        self._combo_label.set_selectable(False)
        box.append(self._combo_label)

        self._warning_label = Gtk.Label()
        self._warning_label.set_justify(Gtk.Justification.CENTER)
        self._warning_label.set_wrap(True)
        self._warning_label.add_css_class("warning")
        self._warning_label.set_visible(False)
        box.append(self._warning_label)

        clear_btn = Gtk.Button(label="Clear")
        clear_btn.set_halign(Gtk.Align.CENTER)
        clear_btn.connect("clicked", self._on_clear)
        box.append(clear_btn)

        toolbar_view.set_content(box)
        self.set_child(toolbar_view)

        controller = Gtk.EventControllerKey()
        controller.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        controller.connect("key-pressed", self._on_key_pressed)
        self.add_controller(controller)

        self.connect("closed", lambda *_: exit_record_submap())
        enter_record_submap()
        self._update_conflict_ui()

    def _update_conflict_ui(self) -> None:
        owners = self._conflict_lookup(self._captured) if (self._conflict_lookup and self._captured) else []
        if owners:
            names = ", ".join(owners[:3])
            if len(owners) > 3:
                names += f" (+{len(owners) - 3} more)"
            if self._allow_reassign:
                self._warning_label.set_text(
                    f"Already used by: {names}.\nUsing it here will remove it from those shortcut(s)."
                )
                self._use_btn.set_label("Replace & Use")
                self._use_btn.remove_css_class("suggested-action")
                self._use_btn.add_css_class("destructive-action")
            else:
                self._warning_label.set_text(f"Currently bound to: {names}")
                self._use_btn.set_label("Use Shortcut")
                self._use_btn.remove_css_class("destructive-action")
                self._use_btn.add_css_class("suggested-action")
            self._warning_label.set_visible(True)
        else:
            self._warning_label.set_visible(False)
            self._use_btn.set_label("Use Shortcut")
            self._use_btn.remove_css_class("destructive-action")
            self._use_btn.add_css_class("suggested-action")

    def _on_key_pressed(
        self,
        _controller: Gtk.EventControllerKey,
        keyval: int,
        keycode: int,
        state: Gdk.ModifierType,
    ) -> bool:
        keyname = Gdk.keyval_name(keyval) or ""
        if not keyname or keyname.startswith("0x"):
            keyname = xkb_keysym_name(keyval) or keyname
        if (keyname == "XF86Assistant" and keycode == 201) or (not keyname or keyname.startswith("0x")) and keycode:
            keyname = f"code:{keycode}"
        flags = {
            "ctrl": bool(state & Gdk.ModifierType.CONTROL_MASK),
            "super": bool(state & Gdk.ModifierType.SUPER_MASK),
            "alt": bool(state & Gdk.ModifierType.ALT_MASK),
            "shift": bool(state & Gdk.ModifierType.SHIFT_MASK),
        }

        if keyname == "Escape" and not any(flags.values()):
            self.close()
            return True

        combo = gdk_key_to_hypr(keyname, flags)
        if not combo:
            return True

        self._captured = combo
        self._combo_label.set_text(combo)
        self._use_btn.set_sensitive(True)
        self._update_conflict_ui()
        return True

    def _on_clear(self, _btn: Gtk.Button) -> None:
        self._captured = ""
        self._combo_label.set_text("Unbound (empty)")
        self._use_btn.set_sensitive(True)
        self._update_conflict_ui()

    def _on_use_clicked(self, _btn: Gtk.Button) -> None:
        self._on_accept(self._captured)
        self.close()
