"""Load and validate the on-disk module catalog."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path, PurePosixPath
from typing import Dict, Iterable, Mapping, Tuple

from .compatibility import parse_go_version
from .model import Compatibility, Module, PluginError, Source

_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_PACKAGE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+_-]*$")
_CONFIG = re.compile(r"^(CONFIG_[A-Za-z0-9_.+-]+)=y$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_SOURCE_URL = re.compile(
    r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.git$"
)
_MODULE_KEYS = {
    "schema",
    "id",
    "title",
    "description",
    "requires",
    "conflicts",
    "packages",
    "config",
    "sources",
    "minimum_go",
    "compatibility",
    "default_enabled",
}
_SOURCE_KEYS = {"name", "url", "commit", "dest", "remove", "subdir"}
_COMPATIBILITY_KEYS = {"firmware_versions", "target_subdirs"}


def _text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PluginError(f"{label} must be a non-empty string")
    return value.strip()


def _string_list(value: object, label: str) -> Tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise PluginError(f"{label} must be a list of strings")
    return tuple(value)


def _validate_id(value: str, label: str) -> str:
    if not _ID.fullmatch(value) or len(value) > 40:
        raise PluginError(f"{label} must be a lowercase kebab-case id: {value!r}")
    return value


def _relative_path(value: str, label: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if (
        not value
        or value.startswith("/")
        or "\\" in value
        or ".." in path.parts
        or "." in path.parts
        or not path.parts
    ):
        raise PluginError(f"{label} must be a normalized relative POSIX path: {value!r}")
    return path


def _source_from_dict(raw: Mapping[str, object], module_id: str, index: int) -> Source:
    label = f"{module_id}.sources[{index}]"
    unknown = set(raw) - _SOURCE_KEYS
    if unknown:
        raise PluginError(f"{label} has unknown fields: {', '.join(sorted(unknown))}")
    for field in ("name", "url", "commit", "dest"):
        if field not in raw:
            raise PluginError(f"{label} is missing {field}")

    name = _validate_id(_text(raw["name"], f"{label}.name"), f"{label}.name")
    url = _text(raw["url"], f"{label}.url")
    commit = _text(raw["commit"], f"{label}.commit")
    if not _SOURCE_URL.fullmatch(url):
        raise PluginError(f"{label}.url must be a GitHub https clone URL ending in .git")
    if not _COMMIT.fullmatch(commit):
        raise PluginError(f"{label}.commit must be a full lowercase git commit SHA")

    destination = _relative_path(_text(raw["dest"], f"{label}.dest"), f"{label}.dest")
    if destination.parts[:2] != ("package", "custom") or len(destination.parts) < 3:
        raise PluginError(f"{label}.dest must be below package/custom/")

    remove = _string_list(raw.get("remove", []), f"{label}.remove")
    for item in remove:
        path = _relative_path(item, f"{label}.remove")
        if path.parts[0] not in {"feeds", "package"}:
            raise PluginError(f"{label}.remove may only target feeds/ or package/")
    subdir = ""
    if "subdir" in raw:
        subdir = str(_relative_path(_text(raw["subdir"], f"{label}.subdir"), f"{label}.subdir"))
    return Source(
        name=name,
        url=url,
        commit=commit,
        destination=str(destination),
        remove=remove,
        subdir=subdir,
    )


def _compatibility(value: object, label: str) -> Compatibility | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise PluginError(f"{label} must be an object")
    unknown = set(value) - _COMPATIBILITY_KEYS
    if unknown:
        raise PluginError(f"{label} has unknown fields: {', '.join(sorted(unknown))}")
    parsed = {}
    for key in _COMPATIBILITY_KEYS:
        items = _string_list(value.get(key, []), f"{label}.{key}")
        if any(not item.strip() or any(ch.isspace() for ch in item) for item in items):
            raise PluginError(f"{label}.{key} entries must be non-empty strings without whitespace")
        parsed[key] = items
    return Compatibility(**parsed)


def _module_from_mapping(raw: Mapping[str, object], directory: str) -> Module:
    unknown = set(raw) - _MODULE_KEYS
    if unknown:
        raise PluginError(f"{directory}: unknown fields: {', '.join(sorted(unknown))}")
    missing = _MODULE_KEYS - set(raw) - {
        "requires",
        "conflicts",
        "config",
        "sources",
        "minimum_go",
        "compatibility",
        "default_enabled",
    }
    if missing:
        raise PluginError(f"{directory}: missing fields: {', '.join(sorted(missing))}")
    if raw.get("schema") != 1:
        raise PluginError(f"{directory}: schema must be 1")

    module_id = _validate_id(_text(raw["id"], f"{directory}.id"), f"{directory}.id")
    if module_id != directory:
        raise PluginError(f"{directory}: directory name must match module id {module_id!r}")
    title = _text(raw["title"], f"{directory}.title")
    description = _text(raw["description"], f"{directory}.description")
    minimum_go = None
    if "minimum_go" in raw:
        minimum_go = _text(raw["minimum_go"], f"{directory}.minimum_go")
        parse_go_version(minimum_go)
    requires = tuple(
        _validate_id(value, f"{directory}.requires")
        for value in _string_list(raw.get("requires", []), f"{directory}.requires")
    )
    conflicts = tuple(
        _validate_id(value, f"{directory}.conflicts")
        for value in _string_list(raw.get("conflicts", []), f"{directory}.conflicts")
    )
    packages = tuple(_string_list(raw.get("packages", []), f"{directory}.packages"))
    for package in packages:
        if not _PACKAGE.fullmatch(package):
            raise PluginError(f"{directory}: invalid package name {package!r}")
    config = tuple(_string_list(raw.get("config", []), f"{directory}.config"))
    for line in config:
        if not _CONFIG.fullmatch(line):
            raise PluginError(
                f"{directory}: config entries must be CONFIG_<symbol>=y: {line!r}"
            )
    if not packages and not config and not any(raw.get("sources", [])):
        raise PluginError(f"{directory}: a module must enable a package or add a source")

    sources_raw = raw.get("sources", [])
    if not isinstance(sources_raw, list) or not all(
        isinstance(item, dict) for item in sources_raw
    ):
        raise PluginError(f"{directory}.sources must be a list of objects")
    sources = tuple(
        _source_from_dict(item, module_id, index)
        for index, item in enumerate(sources_raw)
    )
    default_enabled = raw.get("default_enabled", True)
    if not isinstance(default_enabled, bool):
        raise PluginError(f"{directory}.default_enabled must be true or false")
    return Module(
        id=module_id,
        title=title,
        description=description,
        packages=packages,
        config=config,
        requires=requires,
        conflicts=conflicts,
        sources=sources,
        minimum_go=minimum_go,
        compatibility=_compatibility(raw.get("compatibility"), f"{directory}.compatibility"),
        default_enabled=default_enabled,
    )


class ModuleCatalog:
    """An immutable collection of modules loaded from plugin directories."""

    def __init__(self, modules: Iterable[Module]):
        self._modules: Dict[str, Module] = {module.id: module for module in modules}
        if not self._modules:
            raise PluginError("No plugin modules were found")
        for module in self._modules.values():
            if module.id in module.requires:
                raise PluginError(f"{module.id}: a module cannot require itself")
            if module.id in module.conflicts:
                raise PluginError(f"{module.id}: a module cannot conflict with itself")
            for reference in module.requires + module.conflicts:
                if reference not in self._modules:
                    raise PluginError(
                        f"{module.id}: references unknown module {reference!r}"
                    )

    @classmethod
    def from_directory(cls, directory: Path) -> "ModuleCatalog":
        modules = []
        for child in sorted(directory.iterdir(), key=lambda path: path.name):
            if child.name.startswith("."):
                continue
            if not child.is_dir() or not (child / "module.json").is_file():
                raise PluginError(f"{child.name}: expected a directory with module.json")
            try:
                raw = json.loads((child / "module.json").read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as error:
                raise PluginError(f"{child.name}/module.json: {error}") from error
            if not isinstance(raw, dict):
                raise PluginError(f"{child.name}/module.json must contain an object")
            module = _module_from_mapping(raw, child.name)
            overlay_root = child / "overlay"
            overlays = []
            if overlay_root.is_symlink():
                raise PluginError(f"{child.name}: overlay directory must not be a symlink")
            if overlay_root.exists():
                if not overlay_root.is_dir():
                    raise PluginError(f"{child.name}: overlay must be a directory")
                for path in sorted(overlay_root.rglob("*")):
                    if path.is_symlink():
                        raise PluginError(f"{child.name}: overlay files must not be symlinks")
                    if path.is_file():
                        relative = path.relative_to(overlay_root).as_posix()
                        _relative_path(relative, f"{child.name}.overlay")
                        overlays.append(relative)
            modules.append(replace(module, overlays=tuple(overlays)))
        return cls(modules)

    def get(self, module_id: str) -> Module:
        try:
            return self._modules[module_id]
        except KeyError as error:
            raise PluginError(f"Unknown module: {module_id}") from error

    @property
    def ids(self) -> Tuple[str, ...]:
        return tuple(self._modules)

    def __iter__(self):
        return iter(self._modules.values())
