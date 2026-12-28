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

from pycatia3dx.plm_modeller_base.plm_occurrence import PLMOccurrence
from pycatia3dx.product_structure_client.vpm_occurrence import VPMOccurrence
from pycatia3dx.system.collection import Collection
from pycatia3dx.types.general import CATVariant


class InterferenceGroupObjects(Collection):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.Collection
                                    InterferenceGroupObjects

                A collection of InterferenceGroupObjects.
    """

    def __init__(self, com_object):
        super().__init__(com_object, child_object=VPMOccurrence)
        self.com_object = com_object

    def add(self, i_plm_occurence: PLMOccurrence | Any) -> None:
        """
        Adds an occurrence in the InterferenceGroupObjects collection (deprecated; prefer ``add2``).

        :param PLMOccurrence | Any i_plm_occurence: Occurrence wrapper or raw COM object.
        :return: None
        """
        return self.com_object.Add(getattr(i_plm_occurence, "com_object", i_plm_occurence))

    def add2(self, i_vpm_occurence: VPMOccurrence | Any) -> None:
        """
        Adds a VPMOccurrence in the InterferenceGroupObjects collection.

        :param VPMOccurrence | Any i_vpm_occurence: Occurrence wrapper or raw COM object.
        :return: None
        """
        return self.com_object.Add2(getattr(i_vpm_occurence, "com_object", i_vpm_occurence))

    def item(self, i_index: CATVariant) -> VPMOccurrence:
        """
        Returns an occurrence using its 1-based index from the collection.

        :param CATVariant i_index: Index or name.
        :return: VPMOccurrence
        """
        return VPMOccurrence(self.com_object.Item(i_index))

    def remove(self, i_plm_occurence: PLMOccurrence | Any) -> None:
        """
        Removes an occurrence from the collection (deprecated; prefer ``remove2``).

        :param PLMOccurrence | Any i_plm_occurence: Occurrence wrapper or raw COM object.
        :return: None
        """
        return self.com_object.Remove(getattr(i_plm_occurence, "com_object", i_plm_occurence))

    def remove2(self, i_vpm_occurence: VPMOccurrence | Any) -> None:
        """
        Removes a VPMOccurrence from the collection.

        :param VPMOccurrence | Any i_vpm_occurence: Occurrence wrapper or raw COM object.
        :return: None
        """
        return self.com_object.Remove2(getattr(i_vpm_occurence, "com_object", i_vpm_occurence))

    def __getitem__(self, n: int) -> VPMOccurrence:
        if (n + 1) > self.count:
            raise StopIteration
        return VPMOccurrence(self.com_object.Item(n + 1))

    def __iter__(self) -> Iterator[VPMOccurrence]:
        for i in range(self.count):
            yield VPMOccurrence(self.com_object.Item(i + 1))

    def __repr__(self) -> str:
        return f'InterferenceGroupObjects(name="{getattr(self, "name", None)}")'
