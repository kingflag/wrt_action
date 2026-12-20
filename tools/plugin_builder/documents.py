"""YAML documents owned by the repository (device plugin defaults)."""

from __future__ import annotations

import yaml

from .model import PluginError
from .resolver import parse_selection


def parse_default_document(text: str) -> tuple[str, ...]:
    """Parse a per-device ``plugins.yml`` document.

    The document is deliberately tiny:

        schema: 1
        modules:
          - ttyd
          - aurora
    """

    try:
        document = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise PluginError(f"Invalid plugins.yml: {error}") from error
    if not isinstance(document, dict):
        raise PluginError("plugins.yml must contain a mapping")
    unknown = set(document) - {"schema", "modules"}
    if unknown:
        raise PluginError(
            "plugins.yml has unknown fields: " + ", ".join(sorted(str(x) for x in unknown))
        )
    if document.get("schema") != 1:
        raise PluginError("plugins.yml schema must be 1")
    modules = document.get("modules")
    if not isinstance(modules, list) or not all(isinstance(item, str) for item in modules):
        raise PluginError("plugins.yml modules must be a list of module IDs")
    return parse_selection(" ".join(modules))
