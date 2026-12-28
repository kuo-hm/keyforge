"""Lua/JSON config parsing, writing, and Hyprland reload helpers."""

from __future__ import annotations

import atexit
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any

from keyforge.models import (
    BUILTIN_METADATA,
    CATEGORIES_ORDER,
    BuiltinShortcut,
    CustomShortcut,
)

DEFAULT_VARS_PATH = Path("~/.config/hypr/variables.lua").expanduser()
DEFAULT_OVERRIDES_PATH = Path("~/.config/caelestia/hypr-vars.lua").expanduser()
DEFAULT_USER_LUA_PATH = Path("~/.config/caelestia/hypr-user.lua").expanduser()
DEFAULT_CUSTOM_LUA_PATH = Path("~/.config/caelestia/hypr-custom-binds.lua").expanduser()
DEFAULT_CUSTOM_JSON_PATH = Path("~/.config/keyforge/custom_shortcuts.json").expanduser()

KV_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+?)\s*,?\s*(?:--.*)?$")


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f".{path.name}.{os.getpid()}.tmp"
    tmp_path.write_text(content, encoding="utf-8")
    os.replace(tmp_path, path)


def _strip_lua_comment(line: str) -> str:
    in_quotes = False
    escape = False
    for idx, ch in enumerate(line):
        if escape:
            escape = False
            continue
        if ch == "\\" and in_quotes:
            escape = True
            continue
        if ch == '"':
            in_quotes = not in_quotes
        elif not in_quotes and line[idx : idx + 2] == "--":
            return line[:idx]
    return line


def parse_lua_table(path: Path) -> list[tuple[str, str]]:
    """Parse top-level key = raw_value entries from a Lua `return { ... }` file."""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    entries: list[tuple[str, str]] = []
    i = 0
    while i < len(lines):
        cleaned = _strip_lua_comment(lines[i]).strip()
        if not cleaned or cleaned in ("return {", "}"):
            i += 1
            continue
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$", cleaned)
        if not match:
            i += 1
            continue

        key, raw = match.group(1), match.group(2).strip()
        # Handle multiline `{ ... }` tables
        if raw.startswith("{") and not raw.rstrip(",").endswith("}"):
            buf = [raw]
            i += 1
            while i < len(lines):
                part = _strip_lua_comment(lines[i]).strip()
                buf.append(part)
                if part.rstrip(",").endswith("}"):
                    break
                i += 1
            raw = " ".join(buf)

        raw = raw.rstrip(",").strip()
        entries.append((key, raw))
        i += 1
    return entries


def _parse_bindings(raw: str) -> list[str]:
    if raw.startswith("{") and raw.endswith("}"):
        return [m for m in re.findall(r'"([^"]*)"', raw) if m.strip()]
    match = re.match(r'^"([^"]*)"$', raw)
    if match:
        val = match.group(1).strip()
        return [val] if val else []
    return []


def _format_lua_bindings(bindings: list[str], modifier_only: bool) -> str:
    clean = [b.strip() for b in bindings if b.strip()]
    if not clean:
        return '""'
    if modifier_only or len(clean) == 1:
        escaped = clean[0].replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    items = ", ".join('"' + b.replace("\\", "\\\\").replace('"', '\\"') + '"' for b in clean)
    return f"{{ {items} }}"


def load_builtin_shortcuts(
    vars_path: Path = DEFAULT_VARS_PATH,
    overrides_path: Path = DEFAULT_OVERRIDES_PATH,
) -> tuple[list[BuiltinShortcut], list[tuple[str, str]]]:
    """Load all kb* shortcuts from variables.lua overlaid with hypr-vars.lua."""
    base_entries = parse_lua_table(vars_path)
    override_entries = parse_lua_table(overrides_path)

    override_kb: dict[str, list[str]] = {}
    non_kb_overrides: list[tuple[str, str]] = []
    for key, raw in override_entries:
        if key.startswith("kb"):
            override_kb[key] = _parse_bindings(raw)
        else:
            non_kb_overrides.append((key, raw))

    shortcuts: list[BuiltinShortcut] = []
    seen_vars: set[str] = set()
    for key, raw in base_entries:
        if not key.startswith("kb"):
            continue
        seen_vars.add(key)
        defaults = _parse_bindings(raw)
        current = list(override_kb[key]) if key in override_kb else list(defaults)
        label, category, mod_only = BUILTIN_METADATA.get(
            key, (key, "System & Misc", False)
        )
        shortcuts.append(
            BuiltinShortcut(
                var_name=key,
                label=label,
                category=category,
                default_bindings=defaults,
                bindings=current,
                modifier_only=mod_only,
            )
        )

    cat_rank = {name: idx for idx, name in enumerate(CATEGORIES_ORDER)}
    shortcuts.sort(key=lambda s: (cat_rank.get(s.category, 99), s.label))
    return shortcuts, non_kb_overrides


def save_hypr_vars(
    overrides_path: Path,
    builtins: list[BuiltinShortcut],
    non_kb_overrides: list[tuple[str, str]],
) -> None:
    """Write non-kb overrides plus modified kb* overrides to hypr-vars.lua."""
    lines = ["return {"]
    for key, raw in non_kb_overrides:
        lines.append(f"    {key} = {raw},")
    for item in builtins:
        if item.is_modified:
            formatted = _format_lua_bindings(item.bindings, item.modifier_only)
            lines.append(f"    {item.var_name} = {formatted},")
    lines.append("}")
    _atomic_write(overrides_path, "\n".join(lines) + "\n")


def load_custom_shortcuts(json_path: Path = DEFAULT_CUSTOM_JSON_PATH) -> list[CustomShortcut]:
    """Load custom shortcuts from JSON storage."""
    if not json_path.exists():
        return []
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        items = data.get("shortcuts", []) if isinstance(data, dict) else data
        if not isinstance(items, list):
            return []
        return [CustomShortcut.from_dict(x) for x in items if isinstance(x, dict)]
    except (OSError, json.JSONDecodeError):
        return []


def _lua_quote(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
    )
    return f'"{escaped}"'


def generate_custom_binds_lua(customs: list[CustomShortcut]) -> str:
    """Render enabled custom shortcuts as Hyprland Lua hl.bind calls."""
    lines = [
        "-- Generated by KeyForge. Edit via KeyForge or custom_shortcuts.json.",
        "",
        "-- Empty submap used by KeyForge while recording shortcuts",
        'hl.define_submap("keyforge_record", function()',
        '    hl.bind("CTRL + ALT + Escape", hl.dsp.submap("reset"))',
        "end)",
        "",
    ]
    for item in customs:
        if not item.enabled or not item.key.strip() or not item.value.strip():
            continue

        if item.action_type == "caelestia_global":
            action_expr = f"hl.dsp.global({_lua_quote(item.value.strip())})"
        elif item.action_type == "hypr_lua":
            action_expr = item.value.strip()
        else:
            action_expr = f"hl.dsp.exec_cmd({_lua_quote(item.value.strip())})"

        flags: list[str] = []
        if item.locked:
            flags.append("locked = true")
        if item.release:
            flags.append("release = true")
        if item.repeating:
            flags.append("repeating = true")

        if item.name:
            lines.append(f"-- {item.name}")
        if flags:
            flag_str = "{ " + ", ".join(flags) + " }"
            lines.append(f"hl.bind({_lua_quote(item.key.strip())}, {action_expr}, {flag_str})")
        else:
            lines.append(f"hl.bind({_lua_quote(item.key.strip())}, {action_expr})")

    return "\n".join(lines).rstrip() + "\n"


def _ensure_user_lua_requires_custom(user_lua_path: Path) -> None:
    snippet = 'pcall(require, "hypr-custom-binds")'
    if user_lua_path.exists():
        text = user_lua_path.read_text(encoding="utf-8")
        if "hypr-custom-binds" in text:
            return
        sep = "\n" if text.endswith("\n") else "\n\n"
        _atomic_write(
            user_lua_path,
            f"{text}{sep}-- KeyForge custom shortcuts\n{snippet}\n",
        )
    else:
        _atomic_write(user_lua_path, f"-- KeyForge custom shortcuts\n{snippet}\n")


def save_custom_shortcuts(
    customs: list[CustomShortcut],
    json_path: Path = DEFAULT_CUSTOM_JSON_PATH,
    lua_path: Path = DEFAULT_CUSTOM_LUA_PATH,
    user_lua_path: Path = DEFAULT_USER_LUA_PATH,
) -> None:
    """Persist custom shortcuts JSON, regenerate hypr-custom-binds.lua, and hook hypr-user.lua."""
    payload: dict[str, Any] = {
        "version": 1,
        "shortcuts": [item.to_dict() for item in customs],
    }
    _atomic_write(json_path, json.dumps(payload, indent=2) + "\n")
    _atomic_write(lua_path, generate_custom_binds_lua(customs))
    _ensure_user_lua_requires_custom(user_lua_path)


def _hypr_env() -> dict[str, str]:
    env = os.environ.copy()
    if not env.get("HYPRLAND_INSTANCE_SIGNATURE"):
        hypr_dir = Path(f"/run/user/{os.getuid()}/hypr")
        if hypr_dir.is_dir():
            entries = sorted(p.name for p in hypr_dir.iterdir() if p.is_dir())
            if entries:
                env["HYPRLAND_INSTANCE_SIGNATURE"] = entries[0]
    return env


def reload_hyprland() -> tuple[bool, str]:
    """Run `hyprctl reload` and check `hyprctl configerrors`."""
    env = _hypr_env()
    try:
        res = subprocess.run(
            ["hyprctl", "reload"],
            env=env,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"Failed to run hyprctl reload: {exc}"

    if res.returncode != 0:
        err = (res.stderr or res.stdout or "hyprctl reload failed").strip()
        return False, err

    try:
        errs = subprocess.run(
            ["hyprctl", "configerrors"],
            env=env,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        err_text = (errs.stdout or "").strip()
        if err_text:
            return False, f"Config errors:\n{err_text}"
    except (OSError, subprocess.TimeoutExpired):
        pass

    return True, "Saved and reloaded Hyprland shortcuts."


def enter_record_submap() -> bool:
    """Switch Hyprland into keyforge_record submap to suppress global binds."""
    try:
        res = subprocess.run(
            ["hyprctl", "dispatch", 'hl.dsp.submap("keyforge_record")'],
            env=_hypr_env(),
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        return res.returncode == 0 and "ok" in (res.stdout or "").lower()
    except (OSError, subprocess.TimeoutExpired):
        return False


def exit_record_submap() -> None:
    """Reset Hyprland back to the default submap."""
    try:
        subprocess.run(
            ["hyprctl", "dispatch", 'hl.dsp.submap("reset")'],
            env=_hypr_env(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        pass


atexit.register(exit_record_submap)
