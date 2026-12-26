"""Immutable domain objects for build targets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Tuple


class CatalogError(Exception):
    """An invalid catalog entry or unavailable build target."""


@dataclass(frozen=True)
class Branch:
    repository: str
    name: str
    firmware_version: str
    kernel_version: str
    ref: str
    description: str = ""
    track_latest: bool = False

    @property
    def target_id(self) -> str:
        return f"{self.repository}@{self.name}"


@dataclass(frozen=True)
class Uboot:
    enabled: bool
    source_repo: str | None = None
    board: str | None = None
    soc: str | None = None
    version: str | None = None
    variant: str | None = None
    fstheme: str | None = None
    note: str = ""


@dataclass(frozen=True)
class Device:
    id: str
    name: str
    uboot: Uboot


@dataclass(frozen=True)
class Repository:
    slug: str
    display_name: str
    branches: Mapping[str, Branch]


@dataclass(frozen=True)
class Target:
    branch: Branch
    device: Device
    directory: Path
    output_subdir: str

    @property
    def repository(self) -> str:
        return self.branch.repository

    @property
    def id(self) -> str:
        return self.branch.target_id

    @property
    def files(self) -> Tuple[str, ...]:
        return (
            "firmware.config",
            "required-config.txt",
            "required-artifacts.txt",
            "plugins.yml",
            "README.md",
            "output-subdir.txt",
        )
