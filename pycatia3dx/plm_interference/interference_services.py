"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
"""
from __future__ import annotations

from typing import Any

from pycatia3dx.interfaces.service import Service
from pycatia3dx.plm_interference.interference_simulation import InterferenceSimulation
from pycatia3dx.system.enums import CATScriptLanguage


class InterferenceServices(Service):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    InfInterfaces.Service
                                        InterferenceServices

                Provides services around InterferenceSimulation.
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    def create_interference_simulation(
        self,
        i_reference: Any,
        o_interference_simulation: Any | None = None,
    ) -> InterferenceSimulation:
        """
        Creates an InterferenceSimulation on a reference entity.

        ``oInterferenceSimulation`` is a COM output parameter; omitting it invokes
        direct COM first and falls back to VBScript ``SystemService.Evaluate``.

        :param Any i_reference: Product/reference entity (wrapper or raw COM).
        :param Any | None o_interference_simulation: Optional legacy output placeholder.
        :return: InterferenceSimulation
        """
        ref = getattr(i_reference, "com_object", i_reference)
        if o_interference_simulation is not None:
            out_raw = getattr(o_interference_simulation, "com_object", o_interference_simulation)
            res = self.com_object.CreateInterferenceSimulation(ref, out_raw)
            return InterferenceSimulation(res if res is not None else out_raw)

        try:
            direct = self.com_object.CreateInterferenceSimulation(ref)
            if direct is not None:
                return InterferenceSimulation(direct)
        except Exception:
            pass

        vba_function_name = "pycatiaCreateItfSim"
        vba_code = """
        Public Function pycatiaCreateItfSim(target_obj, ref_obj)
            Dim oSim
            Set oSim = Nothing
            target_obj.CreateInterferenceSimulation ref_obj, oSim
            Set pycatiaCreateItfSim = oSim
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object, ref],
        )
        return InterferenceSimulation(res)

    def create_interference_simulation2(
        self,
        i_reference: Any,
        i_group_computation_type2: int,
        o_interference_simulation: Any | None = None,
    ) -> InterferenceSimulation:
        """
        Creates an InterferenceSimulation on a reference entity with the requested
        group computation mode (``CatInterferenceGroupComputationType2``).

        :param Any i_reference: Product/reference entity (wrapper or raw COM).
        :param int i_group_computation_type2: ``CatInterferenceGroupComputationType2`` value.
        :param Any | None o_interference_simulation: Optional legacy output placeholder.
        :return: InterferenceSimulation
        """
        ref = getattr(i_reference, "com_object", i_reference)
        grp_type = int(i_group_computation_type2)
        if o_interference_simulation is not None:
            out_raw = getattr(o_interference_simulation, "com_object", o_interference_simulation)
            res = self.com_object.CreateInterferenceSimulation2(ref, grp_type, out_raw)
            return InterferenceSimulation(res if res is not None else out_raw)

        try:
            direct = self.com_object.CreateInterferenceSimulation2(ref, grp_type)
            if direct is not None:
                return InterferenceSimulation(direct)
        except Exception:
            pass

        vba_function_name = "pycatiaCreateItfSim2"
        vba_code = """
        Public Function pycatiaCreateItfSim2(target_obj, ref_obj, grp_type)
            Dim oSim
            Set oSim = Nothing
            target_obj.CreateInterferenceSimulation2 ref_obj, CLng(grp_type), oSim
            Set pycatiaCreateItfSim2 = oSim
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object, ref, grp_type],
        )
        return InterferenceSimulation(res)

    def __repr__(self) -> str:
        return f'InterferenceServices(name="{getattr(self, "name", None)}")'
