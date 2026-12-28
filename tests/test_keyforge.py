"""Unit tests for KeyForge (isolated to temporary directories)."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from keyforge.lua_store import (
    DEFAULT_VARS_PATH,
    generate_custom_binds_lua,
    load_builtin_shortcuts,
    load_custom_shortcuts,
    save_custom_shortcuts,
    save_hypr_vars,
)
from keyforge.models import (
    BuiltinShortcut,
    CustomShortcut,
    find_combo_owners,
    find_conflicts,
    gdk_key_to_hypr,
    normalize_combo,
    remove_combo_from_others,
    xkb_keysym_name,
)


class TestModels(unittest.TestCase):
    def test_gdk_key_to_hypr_copilot_and_specials(self) -> None:
        self.assertEqual(
            gdk_key_to_hypr("F23", {"ctrl": False, "super": True, "alt": False, "shift": True}),
            "SUPER + SHIFT + F23",
        )
        self.assertEqual(xkb_keysym_name(0x10081247), "XF86Assistant")
        self.assertEqual(
            gdk_key_to_hypr(
                xkb_keysym_name(0x10081247),
                {"ctrl": False, "super": True, "alt": False, "shift": True},
            ),
            "SUPER + SHIFT + XF86Assistant",
        )
        self.assertEqual(
            gdk_key_to_hypr("slash", {"ctrl": False, "super": True, "alt": False, "shift": False}),
            "SUPER + Slash",
        )
        self.assertEqual(
            gdk_key_to_hypr("t", {"ctrl": True, "super": True, "alt": False, "shift": False}),
            "CTRL + SUPER + T",
        )
        self.assertEqual(
            gdk_key_to_hypr("Super_L", {"ctrl": False, "super": True, "alt": False, "shift": False}),
            "",
        )

    def test_normalize_and_conflicts(self) -> None:
        self.assertEqual(
            normalize_combo("shift + super + F23"),
            normalize_combo("SUPER + SHIFT + f23"),
        )
        b1 = BuiltinShortcut("kbTerminal", "Open Terminal", "Apps", ["SUPER + T"], ["SUPER + T"])
        c1 = CustomShortcut(name="My Term", key="super + t", action_type="exec", value="kitty")
        conflicts = find_conflicts([b1], [c1])
        self.assertIn("SUPER + t", conflicts)
        self.assertEqual(len(conflicts["SUPER + t"]), 2)

    def test_find_and_remove_combo_owners(self) -> None:
        b1 = BuiltinShortcut("kbTerminal", "Open Terminal", "Apps", ["SUPER + T"], ["SUPER + T"])
        b2 = BuiltinShortcut("kbBrowser", "Open Browser", "Apps", ["SUPER + W"], ["SUPER + W"])
        c1 = CustomShortcut(id="c1", name="My Term", key="super + t", action_type="exec", value="kitty")

        owners = find_combo_owners("SUPER + T", [b1, b2], [c1], exclude_custom_id="other")
        self.assertEqual(owners, ["Open Terminal", "My Term"])

        removed = remove_combo_from_others("SUPER + T", [b1, b2], [c1], exclude_custom_id="c1")
        self.assertEqual(removed, ["Open Terminal"])
        self.assertEqual(b1.bindings, [])
        self.assertEqual(b2.bindings, ["SUPER + W"])
        self.assertTrue(c1.enabled)

        removed2 = remove_combo_from_others("SUPER + T", [b1, b2], [c1], exclude_builtin="kbBrowser")
        self.assertEqual(removed2, ["My Term"])
        self.assertFalse(c1.enabled)
        self.assertEqual(c1.key, "")


class TestLuaStore(unittest.TestCase):
    def test_load_real_variables_and_preserve_non_kb_overrides(self) -> None:
        if not DEFAULT_VARS_PATH.exists():
            self.skipTest("~/.config/hypr/variables.lua not present")

        with tempfile.TemporaryDirectory() as tmp:
            overrides = Path(tmp) / "hypr-vars.lua"
            overrides.write_text(
                'return {\n    terminal = "kitty",\n    gestureFingersMore = 5,\n    kbTerminal = "SUPER + Return",\n}\n',
                encoding="utf-8",
            )
            builtins, non_kb = load_builtin_shortcuts(DEFAULT_VARS_PATH, overrides)
            self.assertGreater(len(builtins), 40)
            self.assertEqual(non_kb, [("terminal", '"kitty"'), ("gestureFingersMore", "5")])

            term = next(b for b in builtins if b.var_name == "kbTerminal")
            self.assertTrue(term.is_modified)
            self.assertEqual(term.bindings, ["SUPER + Return"])

            save_hypr_vars(overrides, builtins, non_kb)
            saved_text = overrides.read_text(encoding="utf-8")
            self.assertIn('terminal = "kitty"', saved_text)
            self.assertIn("gestureFingersMore = 5", saved_text)
            self.assertIn('kbTerminal = "SUPER + Return"', saved_text)

    def test_custom_shortcuts_roundtrip_and_lua_generation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            json_path = tmp_path / "custom_shortcuts.json"
            lua_path = tmp_path / "hypr-custom-binds.lua"
            user_lua = tmp_path / "hypr-user.lua"
            user_lua.write_text("-- existing user config\n", encoding="utf-8")

            customs = [
                CustomShortcut(
                    name="Copilot Antigravity",
                    key="SUPER + SHIFT + F23",
                    action_type="exec",
                    value="/usr/local/bin/antigravity",
                    enabled=True,
                    locked=True,
                ),
                CustomShortcut(
                    name="Launcher",
                    key="SUPER + Space",
                    action_type="caelestia_global",
                    value="caelestia:launcher",
                    enabled=True,
                ),
                CustomShortcut(
                    name="Disabled",
                    key="SUPER + F1",
                    action_type="exec",
                    value="echo hi",
                    enabled=False,
                ),
            ]
            save_custom_shortcuts(customs, json_path, lua_path, user_lua)

            loaded = load_custom_shortcuts(json_path)
            self.assertEqual(len(loaded), 3)
            self.assertEqual(loaded[0].key, "SUPER + SHIFT + F23")

            lua_text = lua_path.read_text(encoding="utf-8")
            self.assertIn('hl.define_submap("keyforge_record"', lua_text)
            self.assertIn('hl.bind("SUPER + SHIFT + F23", hl.dsp.exec_cmd("/usr/local/bin/antigravity"), { locked = true })', lua_text)
            self.assertIn('hl.bind("SUPER + Space", hl.dsp.global("caelestia:launcher"))', lua_text)
            self.assertNotIn("Disabled", lua_text)

            user_text = user_lua.read_text(encoding="utf-8")
            self.assertIn("-- existing user config", user_text)
            self.assertIn('pcall(require, "hypr-custom-binds")', user_text)

            # Second save should not duplicate require
            save_custom_shortcuts(customs, json_path, lua_path, user_lua)
            self.assertEqual(user_lua.read_text(encoding="utf-8").count("hypr-custom-binds"), 1)


class TestUiImports(unittest.TestCase):
    def test_ui_modules_import(self) -> None:
        import keyforge.ui.app  # noqa: F401
        import keyforge.ui.custom_dialog  # noqa: F401
        import keyforge.ui.recorder_dialog  # noqa: F401
        import keyforge.ui.window  # noqa: F401


if __name__ == "__main__":
    unittest.main()
