"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
        
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterator

from pycatia3dx.plm_modeller_base.plm_entities import PLMEntities
from pycatia3dx.types.general import CATVariant

if TYPE_CHECKING:
    from pycatia3dx.product_structure_client.vpm_instance import VPMInstance


class VPMInstances(PLMEntities):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.Collection
                                    PLMModelerBaseIDLItf.PLMEntities
                                        VPMInstances
                
                A collection of PLM Product Instances.
                This collection contains the children of a PLM Product
                Reference.
    
    """

    def __init__(self, com_object):
        from pycatia3dx.product_structure_client.vpm_instance import VPMInstance

        super().__init__(com_object, child_object=VPMInstance)
        self.com_object = com_object

    def item(self, i_index: CATVariant) -> VPMInstance:
        from pycatia3dx.product_structure_client.vpm_instance import VPMInstance

        return VPMInstance(self.com_object.Item(i_index))

    def __getitem__(self, n: int) -> VPMInstance:
        from pycatia3dx.product_structure_client.vpm_instance import VPMInstance

        if (n + 1) > self.count:
            raise StopIteration

        return VPMInstance(self.com_object.Item(n + 1))

    def __iter__(self) -> Iterator[VPMInstance]:
        from pycatia3dx.product_structure_client.vpm_instance import VPMInstance

        for i in range(self.count):
            yield VPMInstance(self.com_object.Item(i + 1))

    def __repr__(self):
        return f'VPMInstances(name="{self.name}")'
