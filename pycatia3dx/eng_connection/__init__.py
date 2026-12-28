from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pycatia3dx.eng_connection.assembly_constraint import AssemblyConstraint
    from pycatia3dx.eng_connection.assembly_constraints import AssemblyConstraints
    from pycatia3dx.eng_connection.eng_connection import EngConnection
    from pycatia3dx.eng_connection.eng_connections import EngConnections
    from pycatia3dx.eng_connection.enums import (
        CatAssemblyConstraintMode,
        CatAssemblyConstraintOption,
        CatAssemblyConstraintType,
        CatEngConnectionDirection,
        CatEngConnectionType,
    )

_EXPORTS: dict[str, tuple[str, str]] = {
    "AssemblyConstraint": ("pycatia3dx.eng_connection.assembly_constraint", "AssemblyConstraint"),
    "AssemblyConstraints": ("pycatia3dx.eng_connection.assembly_constraints", "AssemblyConstraints"),
    "EngConnection": ("pycatia3dx.eng_connection.eng_connection", "EngConnection"),
    "EngConnections": ("pycatia3dx.eng_connection.eng_connections", "EngConnections"),
    "CatAssemblyConstraintMode": ("pycatia3dx.eng_connection.enums", "CatAssemblyConstraintMode"),
    "CatAssemblyConstraintOption": ("pycatia3dx.eng_connection.enums", "CatAssemblyConstraintOption"),
    "CatAssemblyConstraintType": ("pycatia3dx.eng_connection.enums", "CatAssemblyConstraintType"),
    "CatEngConnectionDirection": ("pycatia3dx.eng_connection.enums", "CatEngConnectionDirection"),
    "CatEngConnectionType": ("pycatia3dx.eng_connection.enums", "CatEngConnectionType"),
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
