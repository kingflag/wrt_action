"""Environment capability checks for optional plugin modules."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Tuple

from .model import PluginError

_VERSION = re.compile(r"^([0-9]+)\.([0-9]+)(?:\.([0-9]+))?$")
_GO_MAJOR_MINOR = re.compile(r"^\s*GO_VERSION_MAJOR_MINOR\s*:?=\s*([0-9]+\.[0-9]+)\s*$")
_GO_PATCH = re.compile(r"^\s*GO_VERSION_PATCH\s*:?=\s*([0-9]+)\s*$")


def parse_go_version(value: str) -> Tuple[int, int, int]:
    """Parse a numeric Go version used by module requirements and feed recipes."""

    match = _VERSION.fullmatch(value.strip())
    if not match:
        raise PluginError(f"Invalid Go version: {value!r}")
    return (
        int(match.group(1)),
        int(match.group(2)),
        int(match.group(3) or 0),
    )


def _format_go_version(version: Tuple[int, int, int]) -> str:
    return ".".join(str(part) for part in version)


def detect_go_versions(openwrt_root: Path) -> Tuple[str, ...]:
    """Return Go toolchains offered by the OpenWrt packages feed.

    Different firmware branches ship different Go compilers.  24.10 has only
    the ``golang`` recipe, while newer branches can also provide separate
    ``golang1.26``/``golang1.27`` recipes.  Bootstrap-only compilers are not
    normal plugin build toolchains and are ignored.
    """

    feed = openwrt_root / "feeds" / "packages" / "lang" / "golang"
    if not feed.is_dir():
        return ()

    versions = set()
    for makefile in sorted(feed.glob("*/Makefile")):
        recipe = makefile.parent.name
        if "bootstrap" in recipe.lower():
            continue
        try:
            lines = makefile.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError as error:
            raise PluginError(f"Cannot read Go version from {makefile}: {error}") from error
        major_minor = None
        patch = "0"
        for line in lines:
            match = _GO_MAJOR_MINOR.match(line)
            if match:
                major_minor = match.group(1)
                continue
            match = _GO_PATCH.match(line)
            if match:
                patch = match.group(1)
        if major_minor is not None:
            versions.add(parse_go_version(f"{major_minor}.{patch}"))
    return tuple(_format_go_version(version) for version in sorted(versions))
