"""Git adapter that materializes pinned third-party sources in a build tree."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from typing import Iterable, Sequence

from .model import PluginError, Source


def _inside(root: Path, relative: str) -> Path:
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise PluginError(f"Unsafe source path: {relative!r}")
    target = (root / Path(*path.parts)).resolve()
    if root.resolve() not in target.parents:
        raise PluginError(f"Source path escapes the build tree: {relative!r}")
    return target


def _remove_path(root: Path, relative: str) -> None:
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise PluginError(f"Unsafe removal path: {relative!r}")
    target = _inside(root, relative)
    if target.exists() or target.is_symlink():
        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
        else:
            target.unlink()


def _git(*arguments: str, cwd: Path | None = None) -> None:
    subprocess.run(["git", *arguments], cwd=cwd, check=True)


def validate_source_tree(selected: Path) -> None:
    """Allow relative symlinks only when they stay inside the selected package."""

    root = selected.resolve()
    for child in selected.rglob("*"):
        if not child.is_symlink():
            continue
        target = child.resolve(strict=False)
        if root not in target.parents:
            raise PluginError(
                "Source contains a symlink escaping its selected subdir: "
                f"{child.relative_to(selected).as_posix()}"
            )
        if not target.exists():
            raise PluginError(
                "Source contains a broken symlink: "
                f"{child.relative_to(selected).as_posix()}"
            )


def install_source(openwrt_root: Path, source: Source) -> None:
    """Install one source at an exact commit after removing its declared paths."""

    for obsolete in source.remove:
        _remove_path(openwrt_root, obsolete)
    destination = _inside(openwrt_root, source.destination)
    if destination.exists():
        shutil.rmtree(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    if source.subdir:
        # Fetch outside the package tree so a cleanup failure can never leave a
        # partial repository visible to OpenWrt's package scanner.
        temporary = Path(tempfile.mkdtemp(prefix="wrt-action-source-"))
        try:
            _fetch(temporary, source)
            selected = _inside(temporary, source.subdir)
            if not selected.is_dir() or selected.is_symlink():
                raise PluginError(
                    f"Source {source.name} has no directory subdir {source.subdir!r}"
                )
            validate_source_tree(selected)
            shutil.copytree(selected, destination, symlinks=True)
        finally:
            shutil.rmtree(temporary, ignore_errors=True)
        return

    _fetch(destination, source)


def _fetch(destination: Path, source: Source) -> None:
    _git("init", "-q", str(destination))
    _git("-C", str(destination), "remote", "add", "origin", source.url)
    _git("-C", str(destination), "fetch", "--depth", "1", "origin", source.commit)
    _git("-C", str(destination), "checkout", "-q", "--detach", "FETCH_HEAD")
    actual = subprocess.check_output(
        ["git", "-C", str(destination), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != source.commit:
        raise PluginError(
            f"Source {source.name} resolved to {actual}, expected {source.commit}"
        )


def install_sources(openwrt_root: Path, sources: Iterable[Source]) -> None:
    for source in sources:
        print(f"Installing {source.name} @ {source.commit}")
        install_source(openwrt_root, source)
