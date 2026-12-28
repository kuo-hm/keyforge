"""Main KeyForge window."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk

from keyforge.lua_store import (
    DEFAULT_CUSTOM_JSON_PATH,
    DEFAULT_CUSTOM_LUA_PATH,
    DEFAULT_OVERRIDES_PATH,
    DEFAULT_USER_LUA_PATH,
    DEFAULT_VARS_PATH,
    load_builtin_shortcuts,
    load_custom_shortcuts,
    reload_hyprland,
    save_custom_shortcuts,
    save_hypr_vars,
)
from keyforge.models import (
    CATEGORIES_ORDER,
    BuiltinShortcut,
    CustomShortcut,
    find_combo_owners,
    find_conflicts,
    normalize_combo,
    remove_combo_from_others,
)
from keyforge.ui.custom_dialog import CustomShortcutDialog
from keyforge.ui.recorder_dialog import KeyRecorderDialog


class KeyForgeWindow(Adw.ApplicationWindow):
    """Two-pane shortcut editor for Caelestia + Hyprland + Custom binds."""

    def __init__(self, app: Adw.Application) -> None:
        super().__init__(application=app, title="KeyForge — Shortcuts")
        self.set_default_size(1060, 720)

        self._builtins, self._non_kb_overrides = load_builtin_shortcuts(
            DEFAULT_VARS_PATH, DEFAULT_OVERRIDES_PATH
        )
        self._customs = load_custom_shortcuts(DEFAULT_CUSTOM_JSON_PATH)
        self._selected_category = "All"
        self._search_query = ""
        self._dirty = False

        self._toast_overlay = Adw.ToastOverlay()
        self.set_content(self._toast_overlay)

        split = Adw.NavigationSplitView()
        split.set_min_sidebar_width(240)
        split.set_max_sidebar_width(300)
        self._toast_overlay.set_child(split)

        # Sidebar
        sidebar_page = Adw.NavigationPage(title="Categories")
        sidebar_view = Adw.ToolbarView()
        sidebar_header = Adw.HeaderBar()
        sidebar_view.add_top_bar(sidebar_header)

        sidebar_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        sidebar_box.set_margin_top(8)
        sidebar_box.set_margin_bottom(8)
        sidebar_box.set_margin_start(8)
        sidebar_box.set_margin_end(8)

        search_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        self._search_entry = Gtk.SearchEntry(placeholder_text="Search shortcuts or keys...")
        self._search_entry.set_hexpand(True)
        self._search_entry.connect("search-changed", self._on_search_changed)
        search_row.append(self._search_entry)

        search_rec_btn = Gtk.Button(
            icon_name="input-keyboard-symbolic",
            tooltip_text="Search by pressing a key combination",
        )
        search_rec_btn.add_css_class("flat")
        search_rec_btn.connect("clicked", self._on_record_search)
        search_row.append(search_rec_btn)

        sidebar_box.append(search_row)

        cat_scroll = Gtk.ScrolledWindow()
        cat_scroll.set_vexpand(True)
        cat_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self._cat_list = Gtk.ListBox()
        self._cat_list.add_css_class("navigation-sidebar")
        self._cat_list.connect("row-selected", self._on_category_selected)
        cat_scroll.set_child(self._cat_list)
        sidebar_box.append(cat_scroll)

        sidebar_view.set_content(sidebar_box)
        sidebar_page.set_child(sidebar_view)
        split.set_sidebar(sidebar_page)

        # Content pane
        content_page = Adw.NavigationPage(title="Shortcuts")
        content_view = Adw.ToolbarView()
        content_header = Adw.HeaderBar()

        add_btn = Gtk.Button(label="Add Custom", icon_name="list-add-symbolic")
        add_btn.connect("clicked", lambda *_: self.open_add_custom())
        content_header.pack_start(add_btn)

        self._apply_btn = Gtk.Button(label="Apply & Reload")
        self._apply_btn.add_css_class("suggested-action")
        self._apply_btn.connect("clicked", lambda *_: self.apply_and_reload())
        content_header.pack_end(self._apply_btn)

        content_view.add_top_bar(content_header)

        main_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        self._conflict_banner = Adw.Banner()
        self._conflict_banner.set_revealed(False)
        main_vbox.append(self._conflict_banner)

        list_scroll = Gtk.ScrolledWindow()
        list_scroll.set_vexpand(True)
        list_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(820)
        clamp.set_margin_top(16)
        clamp.set_margin_bottom(24)
        clamp.set_margin_start(16)
        clamp.set_margin_end(16)

        self._rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        clamp.set_child(self._rows_box)
        list_scroll.set_child(clamp)
        main_vbox.append(list_scroll)

        content_view.set_content(main_vbox)
        content_page.set_child(content_view)
        split.set_content(content_page)

        self._rebuild_sidebar()
        self._rebuild_list()
        self._update_conflicts()

    def show_toast(self, message: str) -> None:
        self._toast_overlay.add_toast(Adw.Toast.new(message))

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self._search_query = entry.get_text().strip().lower()
        self._rebuild_list()

    def _lookup_owners(
        self,
        combo: str,
        exclude_builtin: str | None = None,
        exclude_custom_id: str | None = None,
    ) -> list[str]:
        return find_combo_owners(
            combo,
            self._builtins,
            self._customs,
            exclude_builtin=exclude_builtin,
            exclude_custom_id=exclude_custom_id,
        )

    def _on_record_search(self, _btn: Gtk.Button) -> None:
        dlg = KeyRecorderDialog(
            self._search_entry.get_text(),
            lambda combo: self._search_entry.set_text(combo),
            conflict_lookup=lambda c: self._lookup_owners(c),
            allow_reassign=False,
        )
        dlg.present(self)

    def _on_category_selected(self, _box: Gtk.ListBox, row: Gtk.ListBoxRow | None) -> None:
        if row is None:
            return
        cat = getattr(row, "_category_key", None)
        if cat:
            self._selected_category = cat
            self._rebuild_list()

    def _rebuild_sidebar(self) -> None:
        while True:
            child = self._cat_list.get_first_child()
            if child is None:
                break
            self._cat_list.remove(child)

        mod_count = sum(1 for b in self._builtins if b.is_modified)
        items: list[tuple[str, str, int]] = [
            ("All", "All Shortcuts", len(self._builtins) + len(self._customs)),
            ("Custom", "Custom Shortcuts", len(self._customs)),
            ("Modified", "Modified Built-ins", mod_count),
        ]
        for cat in CATEGORIES_ORDER:
            count = sum(1 for b in self._builtins if b.category == cat)
            if count:
                items.append((cat, cat, count))

        selected_row = None
        for key, label, count in items:
            row = Gtk.ListBoxRow()
            row._category_key = key  # type: ignore[attr-defined]
            hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            hbox.set_margin_top(6)
            hbox.set_margin_bottom(6)
            hbox.set_margin_start(8)
            hbox.set_margin_end(8)

            lbl = Gtk.Label(label=label, xalign=0)
            lbl.set_hexpand(True)
            hbox.append(lbl)

            badge = Gtk.Label(label=str(count))
            badge.add_css_class("dim-label")
            hbox.append(badge)

            row.set_child(hbox)
            self._cat_list.append(row)
            if key == self._selected_category:
                selected_row = row

        if selected_row is not None:
            self._cat_list.select_row(selected_row)

    def _matches_search(self, text_parts: list[str], bindings: list[str] | None = None) -> bool:
        if not self._search_query:
            return True
        hay = " ".join(text_parts).lower()
        if self._search_query in hay:
            return True
        if "+" in self._search_query and bindings:
            norm_query = normalize_combo(self._search_query)
            if norm_query and any(norm_query in normalize_combo(b) for b in bindings):
                return True
        return False

    def _rebuild_list(self) -> None:
        while True:
            child = self._rows_box.get_first_child()
            if child is None:
                break
            self._rows_box.remove(child)

        # Custom shortcuts section
        if self._selected_category in ("All", "Custom"):
            visible_customs = [
                c
                for c in self._customs
                if self._matches_search([c.name, c.key, c.value, c.action_type], [c.key])
            ]
            if self._selected_category == "Custom" or visible_customs:
                group = Adw.PreferencesGroup(
                    title="Custom Shortcuts (Copilot Key & User Binds)",
                    description="Saved to hypr-custom-binds.lua",
                )
                if not visible_customs:
                    empty = Adw.ActionRow(
                        title="No custom shortcuts yet",
                        subtitle="Click 'Add Custom' (e.g. to remap the Copilot key SUPER + SHIFT + F23)",
                    )
                    group.add(empty)
                else:
                    for custom in visible_customs:
                        group.add(self._build_custom_row(custom))
                self._rows_box.append(group)

        # Built-in shortcuts grouped by category
        if self._selected_category != "Custom":
            by_cat: dict[str, list[BuiltinShortcut]] = {}
            for item in self._builtins:
                if self._selected_category == "Modified" and not item.is_modified:
                    continue
                if (
                    self._selected_category not in ("All", "Modified")
                    and item.category != self._selected_category
                ):
                    continue
                if not self._matches_search(
                    [item.label, item.var_name, item.category, *item.bindings],
                    item.bindings,
                ):
                    continue
                by_cat.setdefault(item.category, []).append(item)

            for cat in CATEGORIES_ORDER:
                items = by_cat.get(cat)
                if not items:
                    continue
                group = Adw.PreferencesGroup(title=cat)
                for item in items:
                    group.add(self._build_builtin_row(item))
                self._rows_box.append(group)

            if not by_cat and self._selected_category == "Modified":
                status = Adw.StatusPage(
                    icon_name="emblem-ok-symbolic",
                    title="No Modified Built-ins",
                    description="All built-in Caelestia shortcuts are at their defaults.",
                )
                self._rows_box.append(status)

    def _build_builtin_row(self, item: BuiltinShortcut) -> Adw.ActionRow:
        subtitle = item.var_name
        if item.is_modified:
            defaults_str = ", ".join(item.default_bindings) or "unbound"
            subtitle = f"{item.var_name} · Modified (default: {defaults_str})"

        row = Adw.ActionRow(title=item.label, subtitle=subtitle)

        entry = Gtk.Entry()
        entry.set_text(", ".join(item.bindings))
        entry.set_width_chars(28)
        entry.set_valign(Gtk.Align.CENTER)
        entry.set_tooltip_text(
            "Separate multiple bindings with commas (e.g. SUPER + T, SUPER + Return)"
        )

        reset_btn = Gtk.Button(icon_name="edit-undo-symbolic", tooltip_text="Reset to default")
        reset_btn.set_valign(Gtk.Align.CENTER)
        reset_btn.add_css_class("flat")
        reset_btn.set_sensitive(item.is_modified)

        def sync_row_ui() -> None:
            reset_btn.set_sensitive(item.is_modified)
            if item.is_modified:
                defaults_str = ", ".join(item.default_bindings) or "unbound"
                row.set_subtitle(f"{item.var_name} · Modified (default: {defaults_str})")
            else:
                row.set_subtitle(item.var_name)
            self._update_conflicts()
            self._rebuild_sidebar()

        def on_entry_changed(ent: Gtk.Entry) -> None:
            raw = ent.get_text()
            item.bindings = [p.strip() for p in raw.split(",") if p.strip()]
            self._dirty = True
            sync_row_ui()

        entry.connect("changed", on_entry_changed)

        def on_reset(_btn: Gtk.Button) -> None:
            item.bindings = list(item.default_bindings)
            entry.set_text(", ".join(item.bindings))
            self._dirty = True
            sync_row_ui()

        reset_btn.connect("clicked", on_reset)

        rec_btn = Gtk.Button(icon_name="input-keyboard-symbolic", tooltip_text="Record key")
        rec_btn.set_valign(Gtk.Align.CENTER)
        rec_btn.add_css_class("flat")

        def on_record(_btn: Gtk.Button) -> None:
            initial = item.bindings[0] if item.bindings else ""

            def on_recorded(combo: str) -> None:
                removed = (
                    remove_combo_from_others(
                        combo,
                        self._builtins,
                        self._customs,
                        exclude_builtin=item.var_name,
                    )
                    if combo
                    else []
                )
                entry.set_text(combo)
                if removed:
                    self._rebuild_list()
                    self._rebuild_sidebar()
                    self._update_conflicts()
                    self.show_toast(
                        f"Reassigned {combo} (removed from {', '.join(removed)})"
                    )

            dlg = KeyRecorderDialog(
                initial,
                on_recorded,
                conflict_lookup=lambda c: self._lookup_owners(c, exclude_builtin=item.var_name),
                allow_reassign=True,
            )
            dlg.present(self)

        rec_btn.connect("clicked", on_record)

        if not item.modifier_only:
            row.add_suffix(rec_btn)
        row.add_suffix(entry)
        row.add_suffix(reset_btn)
        return row

    def _build_custom_row(self, custom: CustomShortcut) -> Adw.ActionRow:
        row = Adw.ActionRow(
            title=custom.name or custom.value,
            subtitle=f"{custom.key}  →  {custom.value}",
        )

        switch = Gtk.Switch()
        switch.set_active(custom.enabled)
        switch.set_valign(Gtk.Align.CENTER)

        def on_toggle(sw: Gtk.Switch, _pspec: object) -> None:
            custom.enabled = sw.get_active()
            self._dirty = True
            self._update_conflicts()
            self.apply_and_reload()

        switch.connect("notify::active", on_toggle)

        edit_btn = Gtk.Button(icon_name="document-edit-symbolic", tooltip_text="Edit")
        edit_btn.set_valign(Gtk.Align.CENTER)
        edit_btn.add_css_class("flat")
        edit_btn.connect("clicked", lambda *_: self._open_edit_custom(custom))

        del_btn = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text="Delete")
        del_btn.set_valign(Gtk.Align.CENTER)
        del_btn.add_css_class("flat")
        del_btn.connect("clicked", lambda *_: self._delete_custom(custom))

        row.add_suffix(switch)
        row.add_suffix(edit_btn)
        row.add_suffix(del_btn)
        return row

    def _update_conflicts(self) -> None:
        conflicts = find_conflicts(self._builtins, self._customs)
        if not conflicts:
            self._conflict_banner.set_revealed(False)
            return
        first_key, names = next(iter(conflicts.items()))
        self._conflict_banner.set_title(
            f"Shortcut conflict on {first_key}: {' vs '.join(names[:3])}"
        )
        self._conflict_banner.set_revealed(True)

    def open_add_custom(self) -> None:
        dlg = CustomShortcutDialog(
            None,
            self._on_custom_added,
            conflict_lookup=lambda c: self._lookup_owners(c),
        )
        dlg.present(self)

    def _on_custom_added(self, new_item: CustomShortcut) -> None:
        self._customs.append(new_item)
        removed = (
            remove_combo_from_others(
                new_item.key,
                self._builtins,
                self._customs,
                exclude_custom_id=new_item.id,
            )
            if new_item.enabled and new_item.key
            else []
        )
        self._dirty = True
        self._rebuild_sidebar()
        self._rebuild_list()
        self._update_conflicts()
        self.apply_and_reload()
        if removed:
            self.show_toast(
                f"Reassigned {new_item.key} (removed from {', '.join(removed)})"
            )

    def _open_edit_custom(self, existing: CustomShortcut) -> None:
        def on_saved(updated: CustomShortcut) -> None:
            for idx, item in enumerate(self._customs):
                if item.id == updated.id:
                    self._customs[idx] = updated
                    break
            removed = (
                remove_combo_from_others(
                    updated.key,
                    self._builtins,
                    self._customs,
                    exclude_custom_id=updated.id,
                )
                if updated.enabled and updated.key
                else []
            )
            self._dirty = True
            self._rebuild_sidebar()
            self._rebuild_list()
            self._update_conflicts()
            self.apply_and_reload()
            if removed:
                self.show_toast(
                    f"Reassigned {updated.key} (removed from {', '.join(removed)})"
                )

        dlg = CustomShortcutDialog(
            existing,
            on_saved,
            conflict_lookup=lambda c: self._lookup_owners(c, exclude_custom_id=existing.id),
        )
        dlg.present(self)

    def _delete_custom(self, target: CustomShortcut) -> None:
        self._customs = [c for c in self._customs if c.id != target.id]
        self._dirty = True
        self._rebuild_sidebar()
        self._rebuild_list()
        self._update_conflicts()
        self.apply_and_reload()

    def apply_and_reload(self) -> None:
        save_hypr_vars(DEFAULT_OVERRIDES_PATH, self._builtins, self._non_kb_overrides)
        save_custom_shortcuts(
            self._customs,
            DEFAULT_CUSTOM_JSON_PATH,
            DEFAULT_CUSTOM_LUA_PATH,
            DEFAULT_USER_LUA_PATH,
        )
        ok, msg = reload_hyprland()
        if ok:
            self._dirty = False
        self.show_toast(msg)
