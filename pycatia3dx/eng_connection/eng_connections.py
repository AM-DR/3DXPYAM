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

from pycatia3dx.eng_connection.assembly_constraint import _vbscript_build_variant_array_call
from pycatia3dx.eng_connection.eng_connection import EngConnection
from pycatia3dx.system.collection import Collection
from pycatia3dx.types.general import CATVariant


class EngConnections(Collection):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.Collection
                                    EngConnections

                Collection to manage all the Engineering Connections of a Product
                Reference.
    """

    def __init__(self, com_object):
        super().__init__(com_object, child_object=EngConnection)
        self.com_object = com_object

    def add(self, i_type: int, i_impacteds: Sequence[Any]) -> EngConnection:
        """
        Adds an Engineering Connection.

        Unwraps ``.com_object`` on each item in ``i_impacteds``. Tries direct COM
        call first and falls back to VBScript ``SystemService.Evaluate`` with a native
        Variant array when ``IDispatch`` rejects Python tuples.

        :param int i_type: ``CatEngConnectionType`` value.
        :param Sequence[Any] i_impacteds: Impacted instance references or path strings.
        :return: EngConnection
        """
        unwrapped = tuple(getattr(item, "com_object", item) for item in i_impacteds)
        try:
            res = self.com_object.Add(int(i_type), unwrapped)
            return EngConnection(res)
        except Exception:
            res = _vbscript_build_variant_array_call(
                self,
                "Add",
                [int(i_type)],
                unwrapped,
                fn_name="pycatiaAddEngConn",
            )
            return EngConnection(res)

    def add_with_context(
        self,
        i_type: int,
        i_impacteds: Sequence[Any],
        i_reference_context: Any,
        i_name: str = "",
    ) -> EngConnection:
        """
        Adds an Engineering Connection in an explicit reference context.

        Unwraps ``.com_object`` on each impacted item and on ``i_reference_context``.
        Tries direct COM call first and falls back to VBScript ``SystemService.Evaluate``
        with a native Variant array when ``IDispatch`` rejects Python tuples.

        :param int i_type: ``CatEngConnectionType`` value.
        :param Sequence[Any] i_impacteds: Impacted instance references or path strings.
        :param Any i_reference_context: Context reference object.
        :param str i_name: Optional Engineering Connection name.
        :return: EngConnection
        """
        unwrapped_items = tuple(getattr(item, "com_object", item) for item in i_impacteds)
        ctx = getattr(i_reference_context, "com_object", i_reference_context)
        try:
            res = self.com_object.AddWithContext(int(i_type), unwrapped_items, ctx, str(i_name))
            return EngConnection(res)
        except Exception:
            res = _vbscript_build_variant_array_call(
                self,
                "AddWithContext",
                [int(i_type)],
                unwrapped_items,
                suffix_args=[ctx, str(i_name)],
                fn_name="pycatiaAddEngConnCtx",
            )
            return EngConnection(res)

    def item(self, i_index: CATVariant) -> EngConnection:
        """
        Returns an Engineering Connection by 1-based index or name.

        :param CATVariant i_index: Index or name.
        :return: EngConnection
        """
        return EngConnection(self.com_object.Item(i_index))

    def remove(self, i_eng_cnt: EngConnection | int | str | Any) -> None:
        """
        Removes an Engineering Connection.

        Accepts an ``EngConnection`` wrapper, raw COM object, 1-based index, or name.
        On 3DEXPERIENCE R2025x–R2027x COM, ``Remove`` often expects the connection's
        string name or 1-based index rather than an object pointer; when removing a
        wrapper/COM object fails directly, automatically falls back to its ``name``.

        :param EngConnection | int | str | Any i_eng_cnt: Connection to remove.
        :return: None
        """
        target = getattr(i_eng_cnt, "com_object", i_eng_cnt)
        try:
            return self.com_object.Remove(target)
        except Exception:
            if not isinstance(target, (int, str)):
                name = getattr(i_eng_cnt, "name", None) or getattr(target, "Name", None)
                if isinstance(name, str) and name:
                    return self.com_object.Remove(name)
            raise

    def __getitem__(self, n: int) -> EngConnection:
        if (n + 1) > self.count:
            raise StopIteration
        return EngConnection(self.com_object.Item(n + 1))

    def __iter__(self) -> Iterator[EngConnection]:
        for i in range(self.count):
            yield EngConnection(self.com_object.Item(i + 1))

    def __repr__(self) -> str:
        return f'EngConnections(name="{getattr(self, "name", None)}")'
