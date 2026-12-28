"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
"""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Any

from pycatia3dx.eng_connection.assembly_constraint import (
    AssemblyConstraint,
    _vbscript_build_variant_array_call,
)
from pycatia3dx.system.collection import Collection
from pycatia3dx.types.general import CATVariant


class AssemblyConstraints(Collection):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.Collection
                                    AssemblyConstraints

                Interface representing the collection of Assembly Constraints in an Engineering
                Connection.
    """

    def __init__(self, com_object):
        super().__init__(com_object, child_object=AssemblyConstraint)
        self.com_object = com_object

    def add(self, i_type: int, i_geometries: Sequence[Any]) -> AssemblyConstraint:
        """
        Adds an Assembly Constraint in the Engineering Connection.

        Unwraps ``.com_object`` on each item in ``i_geometries``. Tries direct COM
        call first and falls back to VBScript ``SystemService.Evaluate`` with a native
        Variant array when ``IDispatch`` rejects Python tuples.

        :param int i_type: ``CatAssemblyConstraintType`` value.
        :param Sequence[Any] i_geometries: Sequence of geometry links or strings.
        :return: AssemblyConstraint
        """
        unwrapped = tuple(getattr(g, "com_object", g) for g in i_geometries)
        try:
            res = self.com_object.Add(int(i_type), unwrapped)
            return AssemblyConstraint(res)
        except Exception:
            res = _vbscript_build_variant_array_call(
                self,
                "Add",
                [int(i_type)],
                unwrapped,
                fn_name="pycatiaAddAsmConstraint",
            )
            return AssemblyConstraint(res)

    def item(self, i_index: CATVariant) -> AssemblyConstraint:
        """
        Returns an Assembly Constraint by 1-based index or name.

        :param CATVariant i_index: Index or name.
        :return: AssemblyConstraint
        """
        return AssemblyConstraint(self.com_object.Item(i_index))

    def remove(self, i_eng_connection: AssemblyConstraint | int | str | Any) -> None:
        """
        Removes an Assembly Constraint defined in the Engineering Connection.

        Accepts an ``AssemblyConstraint`` wrapper, raw COM object, 1-based index, or name.
        Falls back to removing by string ``name`` when COM rejects an object pointer.

        :param AssemblyConstraint | int | str | Any i_eng_connection: Constraint to remove.
        :return: None
        """
        target = getattr(i_eng_connection, "com_object", i_eng_connection)
        try:
            return self.com_object.Remove(target)
        except Exception:
            if not isinstance(target, (int, str)):
                name = getattr(i_eng_connection, "name", None) or getattr(target, "Name", None)
                if isinstance(name, str) and name:
                    return self.com_object.Remove(name)
            raise

    def __getitem__(self, n: int) -> AssemblyConstraint:
        if (n + 1) > self.count:
            raise StopIteration
        return AssemblyConstraint(self.com_object.Item(n + 1))

    def __iter__(self) -> Iterator[AssemblyConstraint]:
        for i in range(self.count):
            yield AssemblyConstraint(self.com_object.Item(i + 1))

    def __repr__(self) -> str:
        return f'AssemblyConstraints(name="{getattr(self, "name", None)}")'
