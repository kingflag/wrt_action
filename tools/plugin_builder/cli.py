"""Command-line boundary used by the Build Firmware workflow."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable, Sequence

from .catalog import ModuleCatalog
from .compatibility import detect_go_versions
from .config import assignments, missing, render
from .documents import parse_default_document
from .model import EnvironmentFacts, PluginError, Source
from .overlays import install_overlays
from .report import env_values, markdown_summary, write_manifest
from .resolver import resolve
from .sources import install_sources

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODULES = ROOT / "plugins" / "modules"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    plan = commands.add_parser("plan", help="validate selection and write a JSON plan")
    plan.add_argument("--selection", default="")
    plan.add_argument(
        "--default-selection",
        type=Path,
        help="per-device plugin list used by the 'default' selection",
    )
    plan.add_argument("--modules-dir", type=Path, default=DEFAULT_MODULES)
    plan.add_argument(
        "--openwrt-root",
        type=Path,
        help="detect available Go toolchains from this prepared OpenWrt tree",
    )
    plan.add_argument("--firmware-version")
    plan.add_argument("--target-subdir")
    plan.add_argument("--output", type=Path, required=True)
    plan.add_argument("--github-env", type=Path)
    plan.add_argument("--summary", type=Path)

    config = commands.add_parser("render-config", help="apply the plan to a .config")
    config.add_argument("--input", type=Path, required=True)
    config.add_argument("--plan", type=Path, required=True)
    config.add_argument("--output", type=Path, required=True)

    verify = commands.add_parser("verify-config", help="verify defconfig kept the options")
    verify.add_argument("--plan", type=Path, required=True)
    verify.add_argument("--config", type=Path, required=True)

    sources = commands.add_parser("install-sources", help="fetch pinned source trees")
    sources.add_argument("--plan", type=Path, required=True)
    sources.add_argument("--openwrt-root", type=Path, required=True)

    overlays = commands.add_parser("install-overlays", help="install selected module overlays")
    overlays.add_argument("--plan", type=Path, required=True)
    overlays.add_argument("--modules-dir", type=Path, default=DEFAULT_MODULES)
    overlays.add_argument("--openwrt-root", type=Path, required=True)

    report = commands.add_parser("export-report", help="write the shipped manifest")
    report.add_argument("--plan", type=Path, required=True)
    report.add_argument("--output", type=Path, required=True)
    return parser


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise PluginError(f"Cannot read plugin plan {path}: {error}") from error


def _sources(plan: dict) -> Iterable[Source]:
    for raw in plan["sources"]:
        yield Source(
            name=raw["name"],
            url=raw["url"],
            commit=raw["commit"],
            destination=raw["dest"],
            remove=tuple(raw.get("remove", [])),
            subdir=raw.get("subdir", ""),
        )


def _append_github_env(path: Path, values: dict[str, str]) -> None:
    with path.open("a", encoding="utf-8") as handle:
        for key, value in values.items():
            if "\n" in value or "\r" in value:
                raise PluginError(f"Invalid GitHub environment value for {key}")
            handle.write(f"{key}={value}\n")


def _run(args: argparse.Namespace) -> None:
    if args.command == "plan":
        catalog = ModuleCatalog.from_directory(args.modules_dir)
        default_modules = ()
        if args.default_selection:
            default_modules = parse_default_document(
                args.default_selection.read_text(encoding="utf-8")
            )
        go_versions = (
            detect_go_versions(args.openwrt_root)
            if args.openwrt_root is not None
            else None
        )
        environment = None
        if args.firmware_version or args.target_subdir:
            environment = EnvironmentFacts(
                firmware_version=args.firmware_version,
                target_subdir=args.target_subdir,
            )
        plan = resolve(
            args.selection,
            catalog,
            default_modules,
            go_versions=go_versions,
            environment=environment,
        )
        write_manifest(plan, args.output)
        values = env_values(plan, args.output)
        if args.github_env:
            _append_github_env(args.github_env, values)
        if args.summary:
            with args.summary.open("a", encoding="utf-8") as handle:
                handle.write(markdown_summary(plan) + "\n")
        for skipped in plan.skipped:
            print(
                f"::warning title=Optional plugin skipped::"
                f"{skipped.id}: {skipped.reason}. "
                "The plugin will not be included; the remaining build continues."
            )
        print(
            f"Plugin modules ({plan.mode}): {values['PLUGIN_MODULES_LABEL']} "
            f"(sources: {values['PLUGIN_SOURCE_COUNT']}, "
            f"skipped: {values['PLUGIN_SKIPPED_COUNT']})"
        )
        return

    if args.command == "install-sources":
        install_sources(args.openwrt_root, _sources(_load(args.plan)))
        return

    if args.command == "install-overlays":
        plan = _load(args.plan)
        install_overlays(
            args.openwrt_root,
            args.modules_dir,
            [module["id"] for module in plan["modules"]],
        )
        return

    if args.command == "render-config":
        plan = _load(args.plan)
        text = args.input.read_text(encoding="utf-8")
        module_ids = [module["id"] for module in plan["modules"]]
        args.output.write_text(
            render(text, plan["config"], module_ids), encoding="utf-8"
        )
        return

    if args.command == "verify-config":
        plan = _load(args.plan)
        config_text = args.config.read_text(encoding="utf-8")
        absent = missing(config_text, plan["config"])
        if absent:
            raise PluginError(
                "Plugin options missing after make defconfig: " + ", ".join(absent)
            )
        print(f"Plugin config verified: {len(plan['config'])} options")
        return

    if args.command == "export-report":
        plan = _load(args.plan)
        args.output.write_text(
            json.dumps(plan, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return

    raise PluginError(f"Unknown command: {args.command}")


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
        _run(args)
    except (PluginError, OSError, KeyError, TypeError, ValueError) as error:
        print(f"::error title=Plugin configuration::{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
