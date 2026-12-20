"""Pure dependency and conflict resolution for plugin modules."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Dict, List, Sequence, Set

from .catalog import ModuleCatalog
from .model import Module, Plan, PluginError, Source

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


def _closure(catalog: ModuleCatalog, requested: Sequence[str]) -> list[str]:
    resolved: Set[str] = set()
    active: List[str] = []

    def visit(module_id: str) -> None:
        if module_id in resolved:
            return
        if module_id in active:
            cycle = " -> ".join(active[active.index(module_id) :] + [module_id])
            raise PluginError(f"Dependency cycle: {cycle}")
        module = catalog.get(module_id)
        active.append(module_id)
        for dependency in module.requires:
            visit(dependency)
        active.pop()
        resolved.add(module_id)

    for module_id in requested:
        visit(catalog.get(module_id).id)
    return sorted(resolved)


def _check_conflicts(modules: Sequence[Module]) -> None:
    selected = {module.id for module in modules}
    for module in modules:
        clashes = sorted(set(module.conflicts) & selected)
        if clashes:
            raise PluginError(
                f"Module {module.id!r} conflicts with: {', '.join(clashes)}"
            )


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


def parse_selection_document(text: str) -> tuple[str, ...]:
    """Read a per-device selection file (one or more IDs per line, # comments)."""

    values: List[str] = []
    for line in text.splitlines():
        values.extend(line.split("#", 1)[0].split(","))
    return parse_selection(" ".join(values))


def resolve(
    raw_selection: str | None,
    catalog: ModuleCatalog,
    default_modules: Sequence[str] = (),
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

    modules = tuple(
        catalog.get(module_id) for module_id in _closure(catalog, requested)
    )
    _check_conflicts(modules)
    _check_source_collisions(modules)
    return Plan(requested=requested, modules=modules, mode=mode)
