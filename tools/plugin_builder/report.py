"""Stable plan/manifest serialization and human-readable reporting."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from .config import assignments
from .model import Plan, Source

SCHEMA = "wrt_action.plugin-plan/v1"


def manifest(plan: Plan) -> dict:
    """Convert a plan to the JSON-safe manifest shipped with the firmware."""

    owners: Dict[Source, set[str]] = defaultdict(set)
    for module in plan.modules:
        for source in module.sources:
            owners[source].add(module.id)
    sources: List[dict] = []
    for source in plan.sources:
        sources.append(
            {
                "name": source.name,
                "url": source.url,
                "commit": source.commit,
                "dest": source.destination,
                "remove": list(source.remove),
                "subdir": source.subdir,
                "modules": sorted(owners[source]),
            }
        )
    return {
        "schema": SCHEMA,
        "selection_mode": plan.mode,
        "requested": list(plan.requested),
        "modules": [
            {
                "id": module.id,
                "title": module.title,
                "description": module.description,
                "packages": list(module.packages),
                "config": list(module.config),
                "requires": list(module.requires),
                "conflicts": list(module.conflicts),
                "minimum_go": module.minimum_go,
                "default_enabled": module.default_enabled,
                "compatibility": (
                    {
                        "firmware_versions": list(module.compatibility.firmware_versions),
                        "target_subdirs": list(module.compatibility.target_subdirs),
                    }
                    if module.compatibility is not None
                    else None
                ),
                "overlays": list(module.overlays),
            }
            for module in plan.modules
        ],
        "skipped": [
            {"id": skipped.id, "reason": skipped.reason}
            for skipped in plan.skipped
        ],
        "config": dict(sorted(assignments(plan).items())),
        "sources": sources,
        "overlays": sorted({path for module in plan.modules for path in module.overlays}),
    }


def write_manifest(plan: Plan, output: Path) -> None:
    output.write_text(
        json.dumps(manifest(plan), indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def markdown_summary(plan: Plan) -> str:
    lines = [
        "### Optional plugin modules",
        "",
        f"- Selection mode: **{plan.mode}**",
    ]
    if plan.modules:
        lines.extend(
            [
                "",
                "| Module | Title | Packages | Sources |",
                "| --- | --- | ---: | ---: |",
            ]
        )
        for module in plan.modules:
            lines.append(
                f"| `{module.id}` | {module.title} | {len(module.packages)} | {len(module.sources)} |"
            )
        lines.extend(["", f"- Third-party sources: {len(plan.sources)}"])
        for source in plan.sources:
            lines.append(f"  - `{source.name}`: `{source.commit}`")
    else:
        wording = "pure firmware" if not plan.skipped else "no compatible optional modules"
        lines.extend(["", f"- Included optional modules: **none** ({wording})"])
    if plan.skipped:
        lines.extend(
            [
                "",
                f"#### Skipped optional modules ({len(plan.skipped)})",
                "",
                "| Module | Reason |",
                "| --- | --- |",
            ]
        )
        for skipped in plan.skipped:
            lines.append(f"| `{skipped.id}` | {skipped.reason} |")
        lines.extend(
            [
                "",
                "These modules are omitted from the firmware; the remaining build continues.",
            ]
        )
    return "\n".join(lines) + "\n"


def env_values(plan: Plan, plan_path: Path) -> Dict[str, str]:
    sources = len(plan.sources)
    ids = ",".join(plan.ids)
    return {
        "PLUGIN_PLAN": str(plan_path),
        "PLUGIN_SELECTION_MODE": plan.mode,
        "PLUGIN_MODULE_IDS": ids,
        "PLUGIN_MODULE_COUNT": str(len(plan.modules)),
        "PLUGIN_MODULES_LABEL": ", ".join(plan.ids) if ids else "none",
        "PLUGIN_SOURCE_COUNT": str(sources),
        "PLUGIN_SKIPPED_COUNT": str(len(plan.skipped)),
        "PLUGIN_SKIPPED_IDS": ",".join(skipped.id for skipped in plan.skipped),
        "PLUGIN_SKIPPED_LABEL": (
            ", ".join(skipped.id for skipped in plan.skipped)
            if plan.skipped
            else "none"
        ),
    }
