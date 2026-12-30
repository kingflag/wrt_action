"""Pure dependency and conflict resolution for plugin modules."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import replace
from typing import Dict, List, Sequence, Set

from .catalog import ModuleCatalog
from .compatibility import parse_go_version
from .model import EnvironmentFacts, Module, Plan, PluginError, SkippedModule, Source

_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def parse_selection(raw: str | None) -> tuple[str, ...]:
    """Parse a comma/whitespace separated selection while preserving order."""

    if not raw or not raw.strip():
        return ()
    requested: List[str] = []
    for token in re.split(r"[,\s]+", raw.strip().lower()):
        if not token or token in requested:
            continue
        if not _ID.fullmatch(token):
            raise PluginError(f"Invalid module id: {token!r}")
        requested.append(token)
    return tuple(requested)


def _unavailable_go_reason(module: Module, go_versions: Sequence[str] | None) -> str | None:
    if go_versions is None or module.minimum_go is None:
        return None
    required = parse_go_version(module.minimum_go)
    available = sorted(parse_go_version(version) for version in go_versions)
    if available and available[-1] >= required:
        return None
    if available:
        offered = ", ".join(".".join(map(str, version)) for version in available)
        return (
            f"requires Go >= {module.minimum_go}, but the firmware offers Go {offered}"
        )
    return (
        f"requires Go >= {module.minimum_go}, but no Go toolchain was detected in the firmware feed"
    )


def _check_conflicts(modules: Sequence[Module]) -> None:
    selected = {module.id for module in modules}
    for module in modules:
        clashes = sorted(set(module.conflicts) & selected)
        if clashes:
            raise PluginError(
                f"Module {module.id!r} conflicts with: {', '.join(clashes)}"
            )


def _incompatible_reason(module: Module, facts: EnvironmentFacts | None) -> str | None:
    if facts is None or module.compatibility is None:
        return None
    limits = module.compatibility
    if limits.firmware_versions:
        offered = facts.firmware_version or "unknown"
        if offered not in limits.firmware_versions:
            return (
                f"supports firmware {', '.join(limits.firmware_versions)}, "
                f"but the target uses {offered}"
            )
    if limits.target_subdirs:
        offered = facts.target_subdir or "unknown"
        if offered not in limits.target_subdirs:
            return (
                f"supports target {', '.join(limits.target_subdirs)}, "
                f"but the target is {offered}"
            )
    return None


def _check_source_collisions(modules: Sequence[Module]) -> None:
    by_destination: Dict[str, Set[Source]] = defaultdict(set)
    by_name: Dict[str, Set[Source]] = defaultdict(set)
    for module in modules:
        for source in module.sources:
            by_destination[source.destination].add(source)
            by_name[source.name].add(source)
    for destination, variants in sorted(by_destination.items()):
        if len(variants) > 1:
            raise PluginError(
                f"Multiple sources target the same destination: {destination}"
            )
    for name, variants in sorted(by_name.items()):
        if len(variants) > 1:
            raise PluginError(f"Source name {name!r} is defined more than once")


def resolve(
    raw_selection: str | None,
    catalog: ModuleCatalog,
    default_modules: Sequence[str] = (),
    *,
    go_versions: Sequence[str] | None = None,
    environment: EnvironmentFacts | None = None,
) -> Plan:
    """Resolve a selection, with ``default``/empty using the device profile.

    ``none`` selects an empty module set explicitly for a pure build. Other
    values are explicit comma/whitespace-separated module IDs.
    """

    tokens = parse_selection(raw_selection)
    if not tokens or tokens == ("default",):
        mode = "default"
        requested = tuple(default_modules)
    elif tokens == ("none",):
        mode = "none"
        requested = ()
    elif set(tokens) & {"default", "none"}:
        raise PluginError("'default' and 'none' cannot be combined with module IDs")
    else:
        mode = "custom"
        requested = tokens

    resolved: Set[str] = set()
    active: List[str] = []
    skipped: Dict[str, SkippedModule] = {}

    def visit(module_id: str) -> bool:
        if module_id in resolved:
            return True
        if module_id in skipped:
            return False
        if module_id in active:
            cycle = " -> ".join(active[active.index(module_id) :] + [module_id])
            raise PluginError(f"Dependency cycle: {cycle}")
        module = catalog.get(module_id)
        reason = _unavailable_go_reason(module, go_versions)
        if reason is None:
            reason = _incompatible_reason(module, environment)
        if reason is not None:
            skipped[module.id] = SkippedModule(id=module.id, reason=reason)
            return False
        active.append(module.id)
        missing = []
        for dependency in module.requires:
            if not visit(dependency):
                missing.append(dependency)
        active.pop()
        if missing:
            skipped[module.id] = SkippedModule(
                id=module.id,
                reason="requires skipped module(s): " + ", ".join(missing),
            )
            return False
        resolved.add(module.id)
        return True

    for module_id in requested:
        visit(catalog.get(module_id).id)

    modules = tuple(catalog.get(module_id) for module_id in sorted(resolved))
    skipped_modules = tuple(skipped[module_id] for module_id in sorted(skipped))
    _check_conflicts(modules)
    _check_source_collisions(modules)
    return Plan(
        requested=requested,
        modules=modules,
        mode=mode,
        skipped=skipped_modules,
    )


def resolve_enabled(
    catalog: ModuleCatalog,
    *,
    go_versions: Sequence[str] | None = None,
    environment: EnvironmentFacts | None = None,
) -> Plan:
    """Resolve all modules whose own manifest has ``enable: true``.

    Required dependencies are still pulled in transitively. There is no
    per-target or per-run selection override; editing each module's manifest
    is the single source of truth.
    """

    enabled = tuple(module.id for module in catalog if module.enable)
    plan = resolve(
        None,
        catalog,
        enabled,
        go_versions=go_versions,
        environment=environment,
    )
    return replace(plan, mode="configured")
