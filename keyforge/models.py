"""Data models, shortcut metadata, conflict detection, and GDK->Hyprland key mapping."""

from __future__ import annotations

from dataclasses import dataclass, field
import ctypes
import uuid


BUILTIN_METADATA: dict[str, tuple[str, str, bool]] = {
    # Apps
    "kbTerminal": ("Open Terminal", "Apps", False),
    "kbBrowser": ("Open Browser", "Apps", False),
    "kbEditor": ("Open Code Editor", "Apps", False),
    "kbFileExplorer": ("Open File Explorer", "Apps", False),
    "kbAudioSettings": ("Open Audio Settings", "Apps", False),
    # Workspaces
    "kbGoToWs": ("Go to Workspace (0-9, modifier only)", "Workspaces", True),
    "kbGoToWsGroup": ("Go to Workspace Group (0-9, modifier only)", "Workspaces", True),
    "kbMoveWinToWs": ("Move Window to Workspace (0-9, modifier only)", "Workspaces", True),
    "kbMoveWinToWsSilent": ("Move Window Silently (0-9, modifier only)", "Workspaces", True),
    "kbMoveWinToWsGroup": ("Move Window to Workspace Group (0-9, modifier only)", "Workspaces", True),
    "kbNextWs": ("Next Workspace", "Workspaces", False),
    "kbPrevWs": ("Previous Workspace", "Workspaces", False),
    "kbNextWsGroup": ("Next Workspace Group", "Workspaces", False),
    "kbPrevWsGroup": ("Previous Workspace Group", "Workspaces", False),
    "kbMoveWinToWsNext": ("Move Window to Next Workspace", "Workspaces", False),
    "kbMoveWinToWsPrev": ("Move Window to Previous Workspace", "Workspaces", False),
    "kbMoveWinToWsSpecial": ("Move Window to Special Workspace", "Workspaces", False),
    "kbMoveWinFromWsSpecial": ("Move Window from Special Workspace", "Workspaces", False),
    # Window Actions
    "kbCloseWindow": ("Close Active Window", "Window Actions", False),
    "kbWindowFullscreen": ("Toggle Fullscreen", "Window Actions", False),
    "kbWindowBorderedFullscreen": ("Toggle Maximized (Bordered Fullscreen)", "Window Actions", False),
    "kbToggleWindowFloating": ("Toggle Floating", "Window Actions", False),
    "kbPinWindow": ("Pin Window (All Workspaces)", "Window Actions", False),
    "kbWindowPip": ("Picture-in-Picture Mode", "Window Actions", False),
    "kbCenterWindow": ("Center Window", "Window Actions", False),
    "kbNormalizeWindow": ("Normalize Window Size", "Window Actions", False),
    "kbMoveWindow": ("Move Window (Mouse Drag)", "Window Actions", False),
    "kbResizeWindow": ("Resize Window (Mouse Drag)", "Window Actions", False),
    "kbWindowDecreaseWidth": ("Decrease Window Width", "Window Actions", False),
    "kbWindowIncreaseWidth": ("Increase Window Width", "Window Actions", False),
    "kbWindowDecreaseHeight": ("Decrease Window Height", "Window Actions", False),
    "kbWindowIncreaseHeight": ("Increase Window Height", "Window Actions", False),
    # Window Groups
    "kbWindowCycleNext": ("Cycle Next Window", "Window Groups", False),
    "kbWindowCyclePrev": ("Cycle Previous Window", "Window Groups", False),
    "kbWindowGroupCycleNext": ("Cycle Next Window in Group", "Window Groups", False),
    "kbWindowGroupCyclePrev": ("Cycle Previous Window in Group", "Window Groups", False),
    "kbToggleGroup": ("Toggle Window Group", "Window Groups", False),
    "kbUngroup": ("Ungroup Active Window", "Window Groups", False),
    "kbGroupLockActive": ("Lock Active Group", "Window Groups", False),
    # Special Workspaces
    "kbSpecialWs": ("Toggle Special Workspace", "Special Workspaces", False),
    "kbSystemMonitorWs": ("Toggle System Monitor", "Special Workspaces", False),
    "kbMusicWs": ("Toggle Music Workspace (Spotify)", "Special Workspaces", False),
    "kbCommunicationWs": ("Toggle Communication Workspace", "Special Workspaces", False),
    "kbTodoWs": ("Toggle Todo Workspace", "Special Workspaces", False),
    # Utilities
    "kbScreenshot": ("Screenshot", "Utilities", False),
    "kbScreenshotFreeze": ("Screenshot (Freeze Screen)", "Utilities", False),
    "kbScreenshotRegion": ("Screenshot (Region)", "Utilities", False),
    "kbRecord": ("Screen Record", "Utilities", False),
    "kbRecordSound": ("Screen Record (With Audio)", "Utilities", False),
    "kbRecordRegion": ("Screen Record (Region)", "Utilities", False),
    "kbColorPicker": ("Color Picker", "Utilities", False),
    # Media
    "kbMediaToggle": ("Media Play / Pause", "Media", False),
    "kbMediaNext": ("Media Next Track", "Media", False),
    "kbMediaPrev": ("Media Previous Track", "Media", False),
    "kbMediaStop": ("Media Stop", "Media", False),
    "kbVolumeMute": ("Mute Audio", "Media", False),
    # Clipboard & Emoji
    "kbClipboard": ("Clipboard History", "Clipboard & Emoji", False),
    "kbClipboardDel": ("Delete Clipboard Entry", "Clipboard & Emoji", False),
    "kbClipboardPasteLatest": ("Paste Latest Clipboard Entry", "Clipboard & Emoji", False),
    "kbEmoji": ("Emoji Picker", "Clipboard & Emoji", False),
    # System & Misc
    "kbLauncher": ("App Launcher", "System & Misc", False),
    "kbSession": ("Session / Power Menu", "System & Misc", False),
    "kbShowSidebar": ("Toggle Caelestia Sidebar", "System & Misc", False),
    "kbClearNotifs": ("Clear Notifications", "System & Misc", False),
    "kbShowPanels": ("Show All Caelestia Panels", "System & Misc", False),
    "kbLock": ("Lock Screen", "System & Misc", False),
    "kbRestoreLock": ("Restore & Lock Screen", "System & Misc", False),
    "kbSleep": ("Suspend / Sleep", "System & Misc", False),
}

CATEGORIES_ORDER = [
    "Apps",
    "Workspaces",
    "Window Actions",
    "Window Groups",
    "Special Workspaces",
    "Utilities",
    "Media",
    "Clipboard & Emoji",
    "System & Misc",
]

MODIFIER_ORDER = ("CTRL", "SUPER", "ALT", "SHIFT")
MODIFIER_ALIASES = {
    "CONTROL": "CTRL",
    "CTRL": "CTRL",
    "SUPER": "SUPER",
    "MOD4": "SUPER",
    "META": "SUPER",
    "WIN": "SUPER",
    "ALT": "ALT",
    "MOD1": "ALT",
    "SHIFT": "SHIFT",
}

GDK_KEY_MAP = {
    "BackSpace": "Backspace",
    "Return": "Return",
    "KP_Enter": "Return",
    "Escape": "Escape",
    "Tab": "Tab",
    "ISO_Left_Tab": "Tab",
    "space": "Space",
    "minus": "Minus",
    "equal": "Equal",
    "comma": "Comma",
    "period": "Period",
    "slash": "Slash",
    "backslash": "Backslash",
    "semicolon": "Semicolon",
    "apostrophe": "Apostrophe",
    "grave": "Grave",
    "bracketleft": "Bracketleft",
    "bracketright": "Bracketright",
    "Delete": "Delete",
    "Insert": "Insert",
    "Home": "Home",
    "End": "End",
    "Page_Up": "Page_Up",
    "Prior": "Page_Up",
    "Page_Down": "Page_Down",
    "Next": "Page_Down",
    "Up": "Up",
    "Down": "Down",
    "Left": "Left",
    "Right": "Right",
    "Print": "Print",
}

MODIFIER_KEYVALS = {
    "Control_L",
    "Control_R",
    "Shift_L",
    "Shift_R",
    "Alt_L",
    "Alt_R",
    "Super_L",
    "Super_R",
    "Meta_L",
    "Meta_R",
    "ISO_Level3_Shift",
}


@dataclass
class BuiltinShortcut:
    """A Caelestia/Hyprland built-in kb* shortcut from variables.lua."""

    var_name: str
    label: str
    category: str
    default_bindings: list[str]
    bindings: list[str]
    modifier_only: bool = False
    description: str = ""

    @property
    def is_modified(self) -> bool:
        return [b.strip() for b in self.bindings if b.strip()] != [
            b.strip() for b in self.default_bindings if b.strip()
        ]


@dataclass
class CustomShortcut:
    """A user-defined shortcut written to hypr-custom-binds.lua."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str = ""
    key: str = ""
    action_type: str = "exec"  # "exec" | "caelestia_global" | "hypr_lua"
    value: str = ""
    enabled: bool = True
    locked: bool = False
    release: bool = False
    repeating: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "key": self.key,
            "action_type": self.action_type,
            "value": self.value,
            "enabled": self.enabled,
            "locked": self.locked,
            "release": self.release,
            "repeating": self.repeating,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> CustomShortcut:
        return cls(
            id=str(data.get("id") or uuid.uuid4().hex[:8]),
            name=str(data.get("name") or ""),
            key=str(data.get("key") or ""),
            action_type=str(data.get("action_type") or "exec"),
            value=str(data.get("value") or ""),
            enabled=bool(data.get("enabled", True)),
            locked=bool(data.get("locked", False)),
            release=bool(data.get("release", False)),
            repeating=bool(data.get("repeating", False)),
        )


def normalize_combo(combo: str) -> str:
    """Normalize a key combination string for conflict comparison."""
    parts = [p.strip() for p in combo.split("+") if p.strip()]
    if not parts:
        return ""
    mods: set[str] = set()
    keys: list[str] = []
    for part in parts:
        upper = part.upper()
        if upper in MODIFIER_ALIASES:
            mods.add(MODIFIER_ALIASES[upper])
        else:
            keys.append(part.lower())
    ordered_mods = [m for m in MODIFIER_ORDER if m in mods]
    return " + ".join([*ordered_mods, *keys])


def find_conflicts(
    builtins: list[BuiltinShortcut],
    customs: list[CustomShortcut],
) -> dict[str, list[str]]:
    """Return normalized key combos that are bound by 2 or more active shortcuts."""
    seen: dict[str, list[str]] = {}
    for item in builtins:
        if item.modifier_only:
            continue
        for binding in item.bindings:
            norm = normalize_combo(binding)
            if norm:
                seen.setdefault(norm, []).append(item.label)
    for custom in customs:
        if not custom.enabled:
            continue
        norm = normalize_combo(custom.key)
        if norm:
            seen.setdefault(norm, []).append(custom.name or custom.value or custom.key)
    return {k: names for k, names in seen.items() if len(names) > 1}


def find_combo_owners(
    combo: str,
    builtins: list[BuiltinShortcut],
    customs: list[CustomShortcut],
    exclude_builtin: str | None = None,
    exclude_custom_id: str | None = None,
) -> list[str]:
    """Return display names of other shortcuts that currently bind `combo`."""
    target = normalize_combo(combo)
    if not target:
        return []
    owners: list[str] = []
    for item in builtins:
        if item.modifier_only or item.var_name == exclude_builtin:
            continue
        if any(normalize_combo(b) == target for b in item.bindings):
            owners.append(item.label)
    for custom in customs:
        if not custom.enabled or custom.id == exclude_custom_id:
            continue
        if normalize_combo(custom.key) == target:
            owners.append(custom.name or custom.value or custom.key)
    return owners


def remove_combo_from_others(
    combo: str,
    builtins: list[BuiltinShortcut],
    customs: list[CustomShortcut],
    exclude_builtin: str | None = None,
    exclude_custom_id: str | None = None,
) -> list[str]:
    """Remove `combo` from any other built-in or custom shortcuts and return their names."""
    target = normalize_combo(combo)
    if not target:
        return []
    removed: list[str] = []
    for item in builtins:
        if item.modifier_only or item.var_name == exclude_builtin:
            continue
        filtered = [b for b in item.bindings if normalize_combo(b) != target]
        if len(filtered) != len(item.bindings):
            item.bindings = filtered
            removed.append(item.label)
    for custom in customs:
        if not custom.enabled or custom.id == exclude_custom_id:
            continue
        if normalize_combo(custom.key) == target:
            custom.key = ""
            custom.enabled = False
            removed.append(custom.name or custom.value or target)
    return removed


def gdk_key_to_hypr(keyname: str, state_flags: dict[str, bool]) -> str:
    """Convert a GDK keyval name and modifier flags into Hyprland Lua keybind syntax."""
    if not keyname or keyname in MODIFIER_KEYVALS:
        return ""

    mods: list[str] = []
    if state_flags.get("ctrl"):
        mods.append("CTRL")
    if state_flags.get("super"):
        mods.append("SUPER")
    if state_flags.get("alt"):
        mods.append("ALT")
    if state_flags.get("shift"):
        mods.append("SHIFT")

    if keyname in GDK_KEY_MAP:
        mapped = GDK_KEY_MAP[keyname]
    elif len(keyname) == 1 and keyname.isalpha():
        mapped = keyname.upper()
    else:
        mapped = keyname

    return " + ".join([*mods, mapped])


_XKB_LIB: ctypes.CDLL | None = None
_XKB_LOAD_ATTEMPTED = False


def xkb_keysym_name(keyval: int) -> str:
    """Resolve an XKB keysym integer (e.g. 0x10081247 -> 'XF86Assistant') via libxkbcommon."""
    global _XKB_LIB, _XKB_LOAD_ATTEMPTED
    if not _XKB_LOAD_ATTEMPTED:
        _XKB_LOAD_ATTEMPTED = True
        try:
            _XKB_LIB = ctypes.CDLL("libxkbcommon.so.0")
        except OSError:
            _XKB_LIB = None
    if _XKB_LIB is None:
        return ""
    buf = ctypes.create_string_buffer(64)
    length = _XKB_LIB.xkb_keysym_get_name(ctypes.c_uint32(keyval), buf, len(buf))
    if length <= 0:
        return ""
    return buf.value.decode("utf-8", errors="ignore")
