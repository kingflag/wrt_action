"""Install module-owned root filesystem overlays into an OpenWrt build tree."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Iterable

from .model import PluginError

STATE_FILE = ".wrt-action-plugin-overlays.json"


def _target(root: Path, relative: str) -> Path:
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or "." in path.parts or not path.parts:
        raise PluginError(f"Unsafe overlay path: {relative!r}")
    destination = root.joinpath(*path.parts)
    resolved_root = root.resolve()
    resolved_destination = destination.resolve(strict=False)
    if resolved_root not in resolved_destination.parents:
        raise PluginError(f"Overlay path escapes files root: {relative!r}")
    return destination


def _read_state(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise PluginError(f"Cannot read overlay state {path}: {error}") from error
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("files"), dict)
        or not all(isinstance(k, str) and isinstance(v, str) for k, v in value["files"].items())
    ):
        raise PluginError(f"Invalid overlay state {path}")
    return value["files"]


def install_overlays(openwrt_root: Path, modules_dir: Path, module_ids: Iterable[str]) -> None:
    """Merge selected module overlays and prune only files managed previously."""

    desired: dict[str, tuple[str, bytes]] = {}
    for module_id in module_ids:
        overlay_root = modules_dir / module_id / "overlay"
        if not overlay_root.is_dir() or overlay_root.is_symlink():
            continue
        for path in sorted(overlay_root.rglob("*")):
            if path.is_symlink():
                raise PluginError(f"Overlay files must not be symlinks: {path}")
            if not path.is_file():
                continue
            relative = path.relative_to(overlay_root).as_posix()
            _target(openwrt_root / "files", relative)
            content = path.read_bytes()
            previous = desired.get(relative)
            if previous is not None and previous[1] != content:
                raise PluginError(
                    f"Overlay conflict at {relative}: modules {previous[0]} and {module_id}"
                )
            desired.setdefault(relative, (module_id, content))

    files_root = openwrt_root / "files"
    files_root.mkdir(parents=True, exist_ok=True)
    state_path = openwrt_root / STATE_FILE
    previous_files = _read_state(state_path)

    for relative in sorted(set(previous_files) - set(desired)):
        obsolete = _target(files_root, relative)
        if obsolete.is_symlink() or obsolete.is_file():
            if hashlib.sha256(obsolete.read_bytes()).hexdigest() != previous_files[relative]:
                raise PluginError(f"Managed overlay was modified outside wrt_action: {relative}")
            obsolete.unlink()
            parent = obsolete.parent
            while parent != files_root and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent

    installed: dict[str, str] = {}
    for relative, (_, content) in sorted(desired.items()):
        output = _target(files_root, relative)
        if output.is_symlink() or output.is_dir():
            raise PluginError(f"Overlay target is not a regular file: {relative}")
        if output.exists():
            current = hashlib.sha256(output.read_bytes()).hexdigest()
            if relative not in previous_files:
                raise PluginError(f"Overlay would overwrite an unmanaged file: {relative}")
            if current != previous_files[relative]:
                raise PluginError(f"Managed overlay was modified outside wrt_action: {relative}")
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(output.name + ".wrt-action-tmp")
        temporary.write_bytes(content)
        temporary.replace(output)
        installed[relative] = hashlib.sha256(content).hexdigest()

    state_path.write_text(
        json.dumps({"schema": 1, "files": installed}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
