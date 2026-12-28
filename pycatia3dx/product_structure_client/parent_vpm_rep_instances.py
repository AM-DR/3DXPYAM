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
    from pycatia3dx.product_structure_client.vpm_rep_instance import VPMRepInstance


class ParentVPMRepInstances(PLMEntities):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.Collection
                                    PLMModelerBaseIDLItf.PLMEntities
                                        ParentVPMRepInstances
                
                Collection containing all the parent PLM Representation Instances of a PLM
                Representation Reference.
                To retrieve PLM Representation Instances from a PLM Product Reference,
                you can also use the following collection :
                @ref CATIAVPMRepInstances /!\\ The parent of this collection is
                the PLM Representation Reference
    
    """

    def __init__(self, com_object):
        from pycatia3dx.product_structure_client.vpm_rep_instance import VPMRepInstance

        super().__init__(com_object, child_object=VPMRepInstance)
        self.com_object = com_object

    def item(self, i_index: CATVariant) -> VPMRepInstance:
        from pycatia3dx.product_structure_client.vpm_rep_instance import VPMRepInstance

        return VPMRepInstance(self.com_object.Item(i_index))

    def __getitem__(self, n: int) -> VPMRepInstance:
        from pycatia3dx.product_structure_client.vpm_rep_instance import VPMRepInstance

        if (n + 1) > self.count:
            raise StopIteration

        return VPMRepInstance(self.com_object.Item(n + 1))

    def __iter__(self) -> Iterator[VPMRepInstance]:
        from pycatia3dx.product_structure_client.vpm_rep_instance import VPMRepInstance

        for i in range(self.count):
            yield VPMRepInstance(self.com_object.Item(i + 1))

    def __repr__(self):
        return f'ParentVPMRepInstances(name="{self.name}")'
