"""Declarative, opt-in plugin modules for wrt_action firmware builds."""

from .catalog import ModuleCatalog
from .model import PluginError, Source
from .resolver import resolve

__all__ = ["ModuleCatalog", "PluginError", "Source", "resolve"]
