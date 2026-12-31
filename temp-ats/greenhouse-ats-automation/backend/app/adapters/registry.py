"""Auto-discovery registry for all Greenhouse company adapters."""
from __future__ import annotations

import importlib
import inspect
import pkgutil
from typing import Dict, List, Optional

from . import companies as companies_pkg
from .base import GreenhouseCompanyAdapter


class AdapterRegistry:
    def __init__(self) -> None:
        self._by_id: Dict[str, GreenhouseCompanyAdapter] = {}
        self._by_slug: Dict[str, GreenhouseCompanyAdapter] = {}
        self._load_all()

    def _load_all(self) -> None:
        for _, module_name, is_pkg in sorted(pkgutil.iter_modules(companies_pkg.__path__)):
            if is_pkg or module_name.startswith("_"):
                continue
            mod = importlib.import_module(f"{companies_pkg.__name__}.{module_name}")
            for _, obj in inspect.getmembers(mod, inspect.isclass):
                if (
                    issubclass(obj, GreenhouseCompanyAdapter)
                    and obj is not GreenhouseCompanyAdapter
                    and obj.board_slug
                ):
                    inst = obj()
                    self._by_id[inst.company_id] = inst
                    self._by_slug[inst.board_slug] = inst

    def list_adapters(self) -> List[GreenhouseCompanyAdapter]:
        return sorted(self._by_id.values(), key=lambda a: a.company_name.lower())

    def get(self, identifier: str) -> Optional[GreenhouseCompanyAdapter]:
        key = (identifier or "").strip().lower()
        return self._by_id.get(key) or self._by_slug.get(key)

    def register(self, adapter: GreenhouseCompanyAdapter) -> None:
        self._by_id[adapter.company_id] = adapter
        self._by_slug[adapter.board_slug] = adapter


registry = AdapterRegistry()
