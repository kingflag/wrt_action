"""Git adapter that materializes pinned third-party sources in a build tree."""

from __future__ import annotations

import shutil
import subprocess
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


def install_source(openwrt_root: Path, source: Source) -> None:
    """Install one source at an exact commit after removing its declared paths."""

    for obsolete in source.remove:
        _remove_path(openwrt_root, obsolete)
    destination = _inside(openwrt_root, source.destination)
    if destination.exists():
        shutil.rmtree(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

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
