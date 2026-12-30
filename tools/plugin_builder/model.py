"""Domain objects and errors for the plugin builder."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


class PluginError(Exception):
    """An invalid or unsatisfiable plugin selection."""


@dataclass(frozen=True)
class Source:
    """A pinned third-party source tree installed below package/custom."""

    name: str
    url: str
    commit: str
    destination: str
    remove: Tuple[str, ...] = ()
    subdir: str = ""


@dataclass(frozen=True)
class Compatibility:
    """Declarative limits checked against facts from the selected firmware."""

    firmware_versions: Tuple[str, ...] = ()
    target_subdirs: Tuple[str, ...] = ()


@dataclass(frozen=True)
class EnvironmentFacts:
    """Firmware facts available to the planner before compiling packages."""

    firmware_version: str | None = None
    target_subdir: str | None = None


@dataclass(frozen=True)
class Module:
    """A self-contained, opt-in firmware feature."""

    id: str
    title: str
    description: str
    packages: Tuple[str, ...]
    config: Tuple[str, ...]
    requires: Tuple[str, ...]
    conflicts: Tuple[str, ...]
    sources: Tuple[Source, ...]
    minimum_go: str | None = None
    compatibility: Compatibility | None = None
    default_enabled: bool = True
    overlays: Tuple[str, ...] = ()


@dataclass(frozen=True)
class SkippedModule:
    """A selected optional module omitted because its environment is unavailable."""

    id: str
    reason: str


@dataclass(frozen=True)
class Plan:
    """A dependency-closed, conflict-free module selection."""

    requested: Tuple[str, ...]
    modules: Tuple[Module, ...]
    mode: str = "custom"
    skipped: Tuple[SkippedModule, ...] = ()

    @property
    def ids(self) -> Tuple[str, ...]:
        return tuple(module.id for module in self.modules)

    @property
    def sources(self) -> Tuple[Source, ...]:
        unique = {source for module in self.modules for source in module.sources}
        return tuple(sorted(unique, key=lambda source: source.destination))
