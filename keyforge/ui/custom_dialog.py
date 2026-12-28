"""Dialog for creating or editing a custom Hyprland shortcut."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

from keyforge.models import CustomShortcut
from keyforge.ui.recorder_dialog import KeyRecorderDialog

ACTION_TYPES = [
    ("exec", "Run Shell Command"),
    ("caelestia_global", "Caelestia Global Action"),
    ("hypr_lua", "Hyprland Lua Expression"),
]

COPILOT_PRESETS = [
    ("Antigravity", "Focus / Launch Antigravity", "SUPER + SHIFT + code:201", "exec", f"{Path.home()}/.config/caelestia/scripts/open_ai_chat.py Antigravity"),
    ("ChatGPT", "Focus / Launch ChatGPT", "SUPER + SHIFT + code:201", "exec", f"{Path.home()}/.config/caelestia/scripts/open_ai_chat.py ChatGPT"),
    ("Kitty", "Open Kitty Terminal", "SUPER + SHIFT + code:201", "exec", "kitty"),
]


class CustomShortcutDialog(Adw.Dialog):
    """Modal dialog to add or edit a CustomShortcut."""

    def __init__(
        self,
        existing: CustomShortcut | None,
        on_save: Callable[[CustomShortcut], None],
        conflict_lookup: Callable[[str], list[str]] | None = None,
    ) -> None:
        super().__init__()
        self._existing = existing
        self._on_save = on_save
        self._conflict_lookup = conflict_lookup

        self.set_title("Edit Custom Shortcut" if existing else "Add Custom Shortcut")
        self.set_content_width(500)
        self.set_content_height(560)

        toolbar_view = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_show_end_title_buttons(False)
        header.set_show_start_title_buttons(False)

        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.connect("clicked", lambda *_: self.close())
        header.pack_start(cancel_btn)

        save_btn = Gtk.Button(label="Save")
        save_btn.add_css_class("suggested-action")
        save_btn.connect("clicked", self._handle_save)
        header.pack_end(save_btn)

        toolbar_view.add_top_bar(header)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(480)
        clamp.set_margin_top(16)
        clamp.set_margin_bottom(24)
        clamp.set_margin_start(16)
        clamp.set_margin_end(16)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)

        # Copilot quick-presets
        preset_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        preset_label = Gtk.Label(label="Copilot Presets:")
        preset_label.add_css_class("dim-label")
        preset_box.append(preset_label)
        for btn_label, name, key, atype, val in COPILOT_PRESETS:
            btn = Gtk.Button(label=btn_label)
            btn.add_css_class("pill")
            btn.connect("clicked", self._apply_preset, name, key, atype, val)
            preset_box.append(btn)
        content.append(preset_box)

        # Main fields
        main_group = Adw.PreferencesGroup(title="Shortcut Details")

        self._name_row = Adw.EntryRow(title="Name")
        self._name_row.set_text(existing.name if existing else "")
        main_group.add(self._name_row)

        self._key_row = Adw.EntryRow(title="Key Combination (e.g. SUPER + SHIFT + code:201)")
        self._key_row.set_text(existing.key if existing else "")
        rec_btn = Gtk.Button(icon_name="input-keyboard-symbolic", tooltip_text="Record Shortcut")
        rec_btn.set_valign(Gtk.Align.CENTER)
        rec_btn.add_css_class("flat")
        rec_btn.connect("clicked", self._open_recorder)
        self._key_row.add_suffix(rec_btn)
        main_group.add(self._key_row)

        self._type_row = Adw.ComboRow(title="Action Type")
        model = Gtk.StringList.new([label for _, label in ACTION_TYPES])
        self._type_row.set_model(model)
        current_type = existing.action_type if existing else "exec"
        type_idx = next((i for i, (k, _) in enumerate(ACTION_TYPES) if k == current_type), 0)
        self._type_row.set_selected(type_idx)
        main_group.add(self._type_row)

        self._value_row = Adw.EntryRow(title="Command / Global Action / Lua")
        self._value_row.set_text(existing.value if existing else "")
        main_group.add(self._value_row)

        content.append(main_group)

        # Flags group
        flags_group = Adw.PreferencesGroup(title="Behavior Flags")

        self._enabled_row = Adw.SwitchRow(title="Enabled")
        self._enabled_row.set_active(existing.enabled if existing else True)
        flags_group.add(self._enabled_row)

        self._locked_row = Adw.SwitchRow(
            title="Works on Lock Screen",
            subtitle="Sets locked = true",
        )
        self._locked_row.set_active(existing.locked if existing else False)
        flags_group.add(self._locked_row)

        self._release_row = Adw.SwitchRow(
            title="Trigger on Key Release",
            subtitle="Sets release = true",
        )
        self._release_row.set_active(existing.release if existing else False)
        flags_group.add(self._release_row)

        self._repeat_row = Adw.SwitchRow(
            title="Repeat While Held",
            subtitle="Sets repeating = true",
        )
        self._repeat_row.set_active(existing.repeating if existing else False)
        flags_group.add(self._repeat_row)

        content.append(flags_group)

        clamp.set_child(content)
        scroll.set_child(clamp)
        toolbar_view.set_content(scroll)
        self.set_child(toolbar_view)

    def _apply_preset(
        self,
        _btn: Gtk.Button,
        name: str,
        key: str,
        action_type: str,
        value: str,
    ) -> None:
        self._name_row.set_text(name)
        self._key_row.set_text(key)
        idx = next((i for i, (k, _) in enumerate(ACTION_TYPES) if k == action_type), 0)
        self._type_row.set_selected(idx)
        self._value_row.set_text(value)

    def _open_recorder(self, _btn: Gtk.Button) -> None:
        dlg = KeyRecorderDialog(
            self._key_row.get_text(),
            lambda combo: self._key_row.set_text(combo),
            conflict_lookup=self._conflict_lookup,
            allow_reassign=True,
        )
        dlg.present(self)

    def _handle_save(self, _btn: Gtk.Button) -> None:
        key = self._key_row.get_text().strip()
        value = self._value_row.get_text().strip()
        if not key or not value:
            return
        type_idx = self._type_row.get_selected()
        action_type = ACTION_TYPES[type_idx][0] if 0 <= type_idx < len(ACTION_TYPES) else "exec"

        updated = CustomShortcut(
            id=self._existing.id if self._existing else CustomShortcut().id,
            name=self._name_row.get_text().strip() or value,
            key=key,
            action_type=action_type,
            value=value,
            enabled=self._enabled_row.get_active(),
            locked=self._locked_row.get_active(),
            release=self._release_row.get_active(),
            repeating=self._repeat_row.get_active(),
        )
        self._on_save(updated)
        self.close()
