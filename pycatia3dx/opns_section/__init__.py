from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pycatia3dx.opns_section.enums import (
        CATSectioningMode,
        CATSectioningPlaneVisuMode,
        CatSectionBehavior,
        CatSectionType,
    )
    from pycatia3dx.opns_section.section import Section
    from pycatia3dx.opns_section.section_service import SectionService
    from pycatia3dx.opns_section.sectioning_setting_att import SectioningSettingAtt

_EXPORTS: dict[str, tuple[str, str]] = {
    "CATSectioningMode": ("pycatia3dx.opns_section.enums", "CATSectioningMode"),
    "CATSectioningPlaneVisuMode": ("pycatia3dx.opns_section.enums", "CATSectioningPlaneVisuMode"),
    "CatSectionBehavior": ("pycatia3dx.opns_section.enums", "CatSectionBehavior"),
    "CatSectionType": ("pycatia3dx.opns_section.enums", "CatSectionType"),
    "Section": ("pycatia3dx.opns_section.section", "Section"),
    "SectionService": ("pycatia3dx.opns_section.section_service", "SectionService"),
    "SectioningSettingAtt": ("pycatia3dx.opns_section.sectioning_setting_att", "SectioningSettingAtt"),
}

__all__ = list(_EXPORTS)


def __getattr__(name: str):
    if name in _EXPORTS:
        import importlib

        mod_name, attr_name = _EXPORTS[name]
        val = getattr(importlib.import_module(mod_name), attr_name)
        globals()[name] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
