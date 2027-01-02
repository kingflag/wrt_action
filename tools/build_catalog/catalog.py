"""Load and validate the repository, branch, device and target catalog."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, Iterable, Mapping, Tuple

from .model import Branch, CatalogError, Device, Repository, Target, Uboot

_REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_BRANCH = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_DEVICE_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_FIRMWARE_VERSION = re.compile(r"^(?:[0-9]+\.[0-9]+|SNAPSHOT)$")
_KERNEL_VERSION = re.compile(r"^[0-9]+\.[0-9]+$")
_REF = re.compile(r"^[0-9a-f]{40}$")
_OUTPUT_SUBDIR = re.compile(r"^[a-z0-9_-]+/[a-z0-9_-]+$")
_REPOSITORY_KEYS = {"schema", "repository", "display_name", "branches"}
_BRANCH_KEYS = {"firmware_version", "kernel_version", "ref", "description", "track_latest"}
_DEVICE_KEYS = {"schema", "id", "name", "uboot"}
_UBOOT_REQUIRED_KEYS = {
    "enabled",
    "source_repo",
    "board",
    "soc",
    "version",
    "variant",
    "fstheme",
}


def _read_object(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise CatalogError(f"{path}: {error}") from error
    if not isinstance(value, dict):
        raise CatalogError(f"{path}: expected a JSON object")
    return value


def _text(mapping: Mapping[str, object], key: str, label: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise CatalogError(f"{label}.{key} must be a non-empty string")
    return value.strip()


def _unknown(mapping: Mapping[str, object], allowed: set[str], label: str) -> None:
    extra = set(mapping) - allowed
    if extra:
        raise CatalogError(f"{label}: unknown fields: {', '.join(sorted(extra))}")


def _branch(raw: object, repository: str, name: str, label: str) -> Branch:
    if not isinstance(raw, dict):
        raise CatalogError(f"{label} must be an object")
    _unknown(raw, _BRANCH_KEYS, label)
    missing = (_BRANCH_KEYS - {"description", "track_latest"}) - set(raw)
    if missing:
        raise CatalogError(f"{label}: missing fields: {', '.join(sorted(missing))}")
    firmware_version = _text(raw, "firmware_version", label)
    kernel_version = _text(raw, "kernel_version", label)
    ref = _text(raw, "ref", label)
    if not _FIRMWARE_VERSION.fullmatch(firmware_version):
        raise CatalogError(f"{label}.firmware_version must look like 25.12 or SNAPSHOT")
    if not _KERNEL_VERSION.fullmatch(kernel_version):
        raise CatalogError(f"{label}.kernel_version must look like 6.12")
    if not _REF.fullmatch(ref):
        raise CatalogError(f"{label}.ref must be a full lowercase commit SHA")
    description = raw.get("description", "")
    if not isinstance(description, str):
        raise CatalogError(f"{label}.description must be a string")
    track_latest = raw.get("track_latest", False)
    if not isinstance(track_latest, bool):
        raise CatalogError(f"{label}.track_latest must be true or false")
    return Branch(
        repository=repository,
        name=name,
        firmware_version=firmware_version,
        kernel_version=kernel_version,
        ref=ref,
        description=description.strip(),
        track_latest=track_latest,
    )


def _repository(path: Path, root: Path) -> Repository:
    raw = _read_object(path)
    relative = path.relative_to(root).as_posix()
    if raw.get("schema") != 1:
        raise CatalogError(f"{relative}: schema must be 1")
    _unknown(raw, _REPOSITORY_KEYS, relative)
    slug = _text(raw, "repository", relative)
    display_name = _text(raw, "display_name", relative)
    if not _REPOSITORY.fullmatch(slug):
        raise CatalogError(f"{relative}.repository must look like owner/name")
    expected_path = f"repositories/{slug}.json"
    if relative != expected_path:
        raise CatalogError(f"{relative}: repository {slug} must be stored at {expected_path}")
    branches_raw = raw.get("branches")
    if not isinstance(branches_raw, dict) or not branches_raw:
        raise CatalogError(f"{relative}.branches must be a non-empty object")
    branches: Dict[str, Branch] = {}
    for name, value in branches_raw.items():
        label = f"{relative}.branches[{name!r}]"
        if not isinstance(name, str) or not _BRANCH.fullmatch(name):
            raise CatalogError(f"{label}: invalid branch name")
        branches[name] = _branch(value, slug, name, label)
    return Repository(slug=slug, display_name=display_name, branches=branches)


def _uboot(raw: object, label: str) -> Uboot:
    if not isinstance(raw, dict):
        raise CatalogError(f"{label} must be an object")
    enabled = raw.get("enabled")
    if not isinstance(enabled, bool):
        raise CatalogError(f"{label}.enabled must be true or false")
    if not enabled:
        _unknown(raw, {"enabled", "note"}, label)
        note = raw.get("note", "")
        if not isinstance(note, str):
            raise CatalogError(f"{label}.note must be a string")
        return Uboot(enabled=False, note=note.strip())
    _unknown(raw, _UBOOT_REQUIRED_KEYS, label)
    missing = _UBOOT_REQUIRED_KEYS - set(raw)
    if missing:
        raise CatalogError(f"{label}: missing fields: {', '.join(sorted(missing))}")
    values = {key: _text(raw, key, label) for key in _UBOOT_REQUIRED_KEYS - {"enabled"}}
    if not _REPOSITORY.fullmatch(values["source_repo"]):
        raise CatalogError(f"{label}.source_repo must look like owner/name")
    if not re.fullmatch(r"[a-z0-9_.-]+", values["board"]):
        raise CatalogError(f"{label}.board is invalid")
    if not re.fullmatch(r"mt79[0-9]{2}", values["soc"]):
        raise CatalogError(f"{label}.soc is invalid")
    if values["version"] not in {"2025", "SP1", "SP2"}:
        raise CatalogError(f"{label}.version is invalid")
    if values["variant"] not in {"default", "ubootmod", "nonmbm", "openwrt"}:
        raise CatalogError(f"{label}.variant is invalid")
    if values["fstheme"] not in {"bootstrap", "gl", "mtk"}:
        raise CatalogError(f"{label}.fstheme is invalid")
    return Uboot(enabled=True, **values)


def _device(path: Path) -> Device:
    raw = _read_object(path)
    label = path.as_posix()
    if raw.get("schema") != 1:
        raise CatalogError(f"{label}: schema must be 1")
    _unknown(raw, _DEVICE_KEYS, label)
    identifier = _text(raw, "id", label)
    if not _DEVICE_ID.fullmatch(identifier) or identifier != path.parent.name:
        raise CatalogError(f"{label}: id must match its lowercase kebab-case directory")
    return Device(id=identifier, name=_text(raw, "name", label), uboot=_uboot(raw.get("uboot"), f"{label}.uboot"))


class TargetCatalog:
    """All supported (repository, branch, device) tuples and source metadata."""

    def __init__(
        self,
        repository_map: Mapping[str, Repository],
        device_map: Mapping[str, Device],
        target_map: Mapping[Tuple[str, str, str], Target],
    ) -> None:
        self.repositories = dict(repository_map)
        self.devices = dict(device_map)
        self._targets = dict(target_map)
        for (repository, branch, device), target in self._targets.items():
            if repository not in self.repositories:
                raise CatalogError(f"Target for unknown repository {repository!r}")
            definition = self.repositories[repository].branches.get(branch)
            if definition is None:
                raise CatalogError(
                    f"Target for unknown branch {repository}@{branch}"
                )
            if device not in self.devices:
                raise CatalogError(f"Target for unknown device {device!r}")
            if target.branch != definition or target.device != self.devices[device]:
                raise CatalogError(f"Inconsistent target {target.id} for {device}")
        for repository in self.repositories.values():
            for branch in repository.branches.values():
                if not any(key[:2] == (repository.slug, branch.name) for key in self._targets):
                    raise CatalogError(
                        f"Branch {repository.slug}@{branch.name} has no supported device targets"
                    )

    @classmethod
    def from_directory(cls, root: Path) -> "TargetCatalog":
        root = root.resolve()
        repositories: Dict[str, Repository] = {}
        repository_files = sorted((root / "repositories").glob("*/*.json"))
        if not repository_files:
            raise CatalogError("No repository definitions were found")
        for path in repository_files:
            repository = _repository(path, root)
            if repository.slug in repositories:
                raise CatalogError(f"Duplicate repository: {repository.slug}")
            repositories[repository.slug] = repository

        devices: Dict[str, Device] = {}
        for path in sorted((root / "devices").glob("*/device.json")):
            device = _device(path)
            if device.id in devices:
                raise CatalogError(f"Duplicate device: {device.id}")
            devices[device.id] = device
        if not devices:
            raise CatalogError("No device definitions were found")

        targets: Dict[Tuple[str, str, str], Target] = {}
        for directory in sorted((root / "devices").glob("*/targets/*/*/*")):
            if not directory.is_dir():
                continue
            device_dir = directory.parents[3]
            device_id = device_dir.name
            branch_name = directory.name
            repository_slug = f"{directory.parent.parent.name}/{directory.parent.name}"
            label = f"{device_id}/{repository_slug}@{branch_name}"
            repository = repositories.get(repository_slug)
            if repository is None:
                raise CatalogError(f"{label}: unknown repository {repository_slug}")
            branch = repository.branches.get(branch_name)
            if branch is None:
                raise CatalogError(f"{label}: branch is not declared for this repository")
            device = devices.get(device_id)
            if device is None:
                raise CatalogError(f"{label}: device.json is missing or invalid")
            for name in ("firmware.config", "required-config.txt", "required-artifacts.txt", "README.md", "output-subdir.txt"):
                if not (directory / name).is_file():
                    raise CatalogError(f"{label}: missing {name}")
            output_subdir = (directory / "output-subdir.txt").read_text(encoding="utf-8").strip()
            if not _OUTPUT_SUBDIR.fullmatch(output_subdir):
                raise CatalogError(f"{label}: invalid output-subdir.txt")
            targets[(repository_slug, branch_name, device_id)] = Target(
                branch=branch, device=device, directory=directory, output_subdir=output_subdir
            )
        return cls(repositories, devices, targets)

    def resolve(self, repository: str, branch: str, device: str) -> Target:
        repository_definition = self.repositories.get(repository)
        if repository_definition is None:
            raise CatalogError(
                f"Unknown repository {repository!r}. Available repositories: "
                + ", ".join(sorted(self.repositories))
            )
        branch_definition = repository_definition.branches.get(branch)
        if branch_definition is None:
            raise CatalogError(
                f"Branch {branch!r} is not defined for {repository}. Available branches: "
                + ", ".join(sorted(repository_definition.branches))
            )
        if device not in self.devices:
            raise CatalogError(
                f"Unknown device {device!r}. Available devices: " + ", ".join(sorted(self.devices))
            )
        key = (repository, branch, device)
        target = self._targets.get(key)
        if target is None:
            supported = sorted(device_id for repo, branch_name, device_id in self._targets if (repo, branch_name) == (repository, branch))
            raise CatalogError(
                f"Device {device!r} is not supported by {repository}@{branch}. "
                f"Supported devices: {', '.join(supported) or 'none'}"
            )
        return target

    @property
    def targets(self) -> Tuple[Target, ...]:
        return tuple(self._targets[key] for key in sorted(self._targets))

    @property
    def repository_options(self) -> Tuple[str, ...]:
        return tuple(sorted(self.repositories))

    @property
    def branch_options(self) -> Tuple[str, ...]:
        return tuple(sorted({branch.name for repo in self.repositories.values() for branch in repo.branches.values()}))

    @property
    def device_options(self) -> Tuple[str, ...]:
        return tuple(sorted(self.devices))
