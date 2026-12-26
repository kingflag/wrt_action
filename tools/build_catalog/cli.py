"""Command-line boundary used by the Build Firmware workflow."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .catalog import TargetCatalog
from .model import CatalogError, Target

ROOT = Path(__file__).resolve().parents[2]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    resolve = commands.add_parser("resolve", help="validate and export one build target")
    resolve.add_argument("--repository", required=True)
    resolve.add_argument("--branch", required=True)
    resolve.add_argument("--device", required=True)
    resolve.add_argument("--requested-uboot", default="true")
    resolve.add_argument("--cache-root", type=Path, required=True)
    resolve.add_argument("--root", type=Path, default=ROOT)
    resolve.add_argument("--github-env", type=Path)
    resolve.add_argument("--summary", type=Path)
    resolve.add_argument("--runner-name", default="")
    resolve.add_argument("--runner-environment", default="")
    listing = commands.add_parser("list", help="show all valid targets")
    listing.add_argument("--root", type=Path, default=ROOT)
    return parser


def _bool(value: str) -> bool:
    lowered = value.lower()
    if lowered not in {"true", "false"}:
        raise CatalogError(f"Expected true or false, got {value!r}")
    return lowered == "true"


def _env(target: Target, cache_root: Path, workspace: Path) -> dict[str, str]:
    branch = target.branch
    device = target.device
    uboot = device.uboot
    build_root = cache_root / device.id / Path(*branch.repository.split("/")) / branch.name
    target_dir = target.directory
    owner, repository_name = branch.repository.split("/")
    return {
        "TARGET_ID": target.id,
        "DEVICE_NAME": device.name,
        "FIRMWARE_REPO": branch.repository,
        "FIRMWARE_BRANCH": branch.name,
        "FIRMWARE_VERSION": branch.firmware_version,
        "KERNEL_VERSION": branch.kernel_version,
        "FIRMWARE_REF": branch.ref,
        "FIRMWARE_TRACK_LATEST": str(branch.track_latest).lower(),
        "FIRMWARE_CONFIG": str(target_dir / "firmware.config"),
        "REPOSITORY_FILE": str(
            workspace / "repositories" / owner / f"{repository_name}.json"
        ),
        "UBOOT_ENABLED": str(uboot.enabled).lower(),
        "UBOOT_SOURCE_REPO": uboot.source_repo or "",
        "UBOOT_BOARD": uboot.board or "",
        "UBOOT_SOC": uboot.soc or "",
        "UBOOT_VERSION": uboot.version or "",
        "UBOOT_VARIANT": uboot.variant or "",
        "UBOOT_FSTHEME": uboot.fstheme or "",
        "DEVICE_DIR": str(workspace / "devices" / device.id),
        "TARGET_DIR": str(target_dir),
        "UBOOT_DIR": str(workspace / "third_party" / "bl-mt798x-dhcpd"),
        "BUILD_ROOT": str(build_root),
        "OPENWRT_DIR": str(build_root / "openwrt"),
        "UBOOT_DIST_DIR": str(build_root / "uboot-dist"),
        "TARGET_OUTPUT_SUBDIR": target.output_subdir,
    }


def _summary(target: Target, uboot_build: bool, runner_name: str, runner_environment: str, cache_root: Path) -> str:
    branch = target.branch
    device = target.device
    lines = [
        "### Build target",
        "",
        f"- Device: **{device.name}** (`{device.id}`)",
        f"- Repository: `{branch.repository}`",
        f"- Branch: `{branch.name}`",
        f"- Pinned commit: `{branch.ref}`",
        f"- Firmware: {branch.firmware_version}, Linux {branch.kernel_version}",
        f"- Friendly U-Boot: built={str(uboot_build).lower()} (device supported={str(device.uboot.enabled).lower()})",
        f"- Runner: `{runner_name}` ({runner_environment})",
        f"- Build cache: `{cache_root / device.id / Path(*branch.repository.split('/')) / branch.name}`",
        "",
    ]
    return "\n".join(lines)


def _run(args: argparse.Namespace) -> None:
    catalog = TargetCatalog.from_directory(args.root)
    if args.command == "list":
        for repository in sorted(catalog.repositories.values(), key=lambda item: item.slug):
            print(repository.slug)
            for branch in sorted(repository.branches.values(), key=lambda item: item.name):
                devices = sorted(
                    device_id
                    for repo, branch_name, device_id in [
                        (target.repository, target.branch.name, target.device.id)
                        for target in catalog.targets
                    ]
                    if (repo, branch_name) == (repository.slug, branch.name)
                )
                print(f"  {branch.name} -> {', '.join(devices)}")
        return

    target = catalog.resolve(args.repository, args.branch, args.device)
    requested = _bool(args.requested_uboot)
    uboot_build = requested and target.device.uboot.enabled
    if requested and not target.device.uboot.enabled:
        print(
            f"::notice title=Friendly U-Boot skipped::"
            f"{target.device.id} has UBOOT_ENABLED=false; its in-tree images are bundled instead."
        )
    values = _env(target, args.cache_root, args.root.resolve())
    values["UBOOT_BUILD"] = str(uboot_build).lower()
    if args.github_env:
        with args.github_env.open("a", encoding="utf-8") as handle:
            for key, value in values.items():
                if "\n" in value or "\r" in value:
                    raise CatalogError(f"Invalid GitHub environment value for {key}")
                handle.write(f"{key}={value}\n")
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as handle:
            handle.write(
                _summary(
                    target,
                    uboot_build,
                    args.runner_name,
                    args.runner_environment,
                    args.cache_root,
                )
                + "\n"
            )
    print(
        f"Target: {target.id} / {target.device.id} "
        f"(kernel {target.branch.kernel_version}, ref {target.branch.ref})"
    )


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
        _run(args)
    except (CatalogError, OSError, TypeError, ValueError) as error:
        print(f"::error title=Invalid build target::{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
