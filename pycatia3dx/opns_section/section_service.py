"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from pycatia3dx.interfaces.service import Service
from pycatia3dx.opns_section.section import Section
from pycatia3dx.types.general import CATVariant


class SectionService(Service):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    InfInterfaces.Service
                                        SectionService

                Interface representing CATIASectionService.
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    def add(self) -> Section:
        """
        Creates a section object taking all products of the documents into account.

        :return: Section
        """
        return Section(self.com_object.Add())

    def count(self) -> int:
        """
        Counts the number of sections in the current review.

        Handles both callable ``Count()`` and integer property ``Count`` COM bindings.

        :return: int
        """
        raw = self.com_object.Count
        return int(raw() if callable(raw) else raw)

    def item(self, i_index: CATVariant) -> Section:
        """
        Returns a Section object using its 1-based index or name.

        :param CATVariant i_index: 1-based index or name.
        :return: Section
        """
        return Section(self.com_object.Item(i_index))

    def remove(self, i_index: Section | CATVariant | Any) -> None:
        """
        Removes a Section object from the current review.

        Safely unwraps a ``Section`` wrapper or passes a 1-based ``int`` / ``str`` name.

        :param Section | CATVariant | Any i_index: Section, 1-based index, or name.
        :return: None
        """
        target = getattr(i_index, "com_object", i_index)
        return self.com_object.Remove(target)

    def __len__(self) -> int:
        return self.count()

    def __getitem__(self, n: int) -> Section:
        if (n + 1) > self.count():
            raise IndexError(n)
        return Section(self.com_object.Item(n + 1))

    def __iter__(self) -> Iterator[Section]:
        for i in range(self.count()):
            yield Section(self.com_object.Item(i + 1))

    def __repr__(self) -> str:
        return f'SectionService(name="{getattr(self, "name", None)}")'
