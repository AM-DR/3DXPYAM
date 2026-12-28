from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pycatia3dx.plm_interference.enums import (
        CatInterferenceComparison,
        CatInterferenceComputeQuantifier,
        CatInterferenceGroupComputationType,
        CatInterferenceGroupComputationType2,
        CatInterferenceIntermediateRepresentation,
        CatInterferenceResultStatus,
        CatInterferenceResultType,
        CatInterferenceResultUserType,
        CatInterferenceSpecificationType,
        CatInterferenceSpecificationTypeEngCnx,
    )
    from pycatia3dx.plm_interference.interference_group_objects import InterferenceGroupObjects
    from pycatia3dx.plm_interference.interference_result import InterferenceResult
    from pycatia3dx.plm_interference.interference_results import InterferenceResults
    from pycatia3dx.plm_interference.interference_services import InterferenceServices
    from pycatia3dx.plm_interference.interference_simulation import InterferenceSimulation

_EXPORTS: dict[str, tuple[str, str]] = {
    "CatInterferenceComparison": ("pycatia3dx.plm_interference.enums", "CatInterferenceComparison"),
    "CatInterferenceComputeQuantifier": ("pycatia3dx.plm_interference.enums", "CatInterferenceComputeQuantifier"),
    "CatInterferenceGroupComputationType": ("pycatia3dx.plm_interference.enums", "CatInterferenceGroupComputationType"),
    "CatInterferenceGroupComputationType2": ("pycatia3dx.plm_interference.enums", "CatInterferenceGroupComputationType2"),
    "CatInterferenceIntermediateRepresentation": ("pycatia3dx.plm_interference.enums", "CatInterferenceIntermediateRepresentation"),
    "CatInterferenceResultStatus": ("pycatia3dx.plm_interference.enums", "CatInterferenceResultStatus"),
    "CatInterferenceResultType": ("pycatia3dx.plm_interference.enums", "CatInterferenceResultType"),
    "CatInterferenceResultUserType": ("pycatia3dx.plm_interference.enums", "CatInterferenceResultUserType"),
    "CatInterferenceSpecificationType": ("pycatia3dx.plm_interference.enums", "CatInterferenceSpecificationType"),
    "CatInterferenceSpecificationTypeEngCnx": ("pycatia3dx.plm_interference.enums", "CatInterferenceSpecificationTypeEngCnx"),
    "InterferenceGroupObjects": ("pycatia3dx.plm_interference.interference_group_objects", "InterferenceGroupObjects"),
    "InterferenceResult": ("pycatia3dx.plm_interference.interference_result", "InterferenceResult"),
    "InterferenceResults": ("pycatia3dx.plm_interference.interference_results", "InterferenceResults"),
    "InterferenceServices": ("pycatia3dx.plm_interference.interference_services", "InterferenceServices"),
    "InterferenceSimulation": ("pycatia3dx.plm_interference.interference_simulation", "InterferenceSimulation"),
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
