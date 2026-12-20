"""Render and verify the small Kconfig overlay owned by plugin modules."""

from __future__ import annotations

import re
from typing import Dict, Iterable, List, Mapping

from .model import Plan, PluginError

_SET = re.compile(r"^(CONFIG_[A-Za-z0-9_.+-]+)=(.*)$")
_UNSET = re.compile(r"^# (CONFIG_[A-Za-z0-9_.+-]+) is not set$")
_BLOCK_BEGIN = "# --- wrt_action optional plugin modules: begin ---"
_BLOCK_END = "# --- wrt_action optional plugin modules: end ---"


def assignments(plan: Plan) -> Dict[str, str]:
    """Collect package selections and explicit config options in module order."""

    result: Dict[str, str] = {}
    for module in plan.modules:
        entries = [f"CONFIG_PACKAGE_{package}=y" for package in module.packages]
        entries.extend(module.config)
        for entry in entries:
            match = _SET.fullmatch(entry)
            if not match:
                raise PluginError(f"{module.id}: invalid config entry {entry!r}")
            symbol, value = match.groups()
            previous = result.get(symbol)
            if previous is not None and previous != value:
                raise PluginError(
                    f"Conflicting settings for {symbol}: {previous!r} and {value!r}"
                )
            result[symbol] = value
    return result


def render(
    base: str, settings: Mapping[str, str], module_ids: Iterable[str]
) -> str:
    """Apply an overlay without changing the baseline when it is empty."""

    if not settings:
        return base

    kept: List[str] = []
    in_managed_block = False
    for line in base.splitlines():
        if line == _BLOCK_BEGIN:
            in_managed_block = True
            continue
        if in_managed_block:
            if line == _BLOCK_END:
                in_managed_block = False
            continue
        match = _SET.fullmatch(line) or _UNSET.fullmatch(line)
        if match and match.group(1) in settings:
            continue
        kept.append(line)

    while kept and not kept[-1].strip():
        kept.pop()
    rendered = "\n".join(kept) + "\n"
    rendered += _BLOCK_BEGIN + "\n"
    rendered += f"# Modules: {', '.join(module_ids)}\n"
    for symbol in sorted(settings):
        rendered += f"{symbol}={settings[symbol]}\n"
    rendered += _BLOCK_END + "\n"
    return rendered


def missing(config_text: str, required: Mapping[str, str]) -> List[str]:
    """Return requested Kconfig assignments that did not survive defconfig."""

    actual: Dict[str, str] = {}
    for line in config_text.splitlines():
        match = _SET.fullmatch(line)
        if match:
            actual[match.group(1)] = match.group(2)
    return sorted(
        f"{symbol}={value}"
        for symbol, value in required.items()
        if actual.get(symbol) != value
    )
