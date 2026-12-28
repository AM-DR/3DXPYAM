"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
"""
from __future__ import annotations

from pycatia3dx.eng_connection.assembly_constraints import AssemblyConstraints
from pycatia3dx.system.any_object import AnyObject
from pycatia3dx.system.enums import CATScriptLanguage


class EngConnection(AnyObject):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    EngConnection

                Interface representing an Engineering Connection.
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    @property
    def activity(self) -> bool:
        """
        Returns/Sets the Engineering Connection Activity.

        :return: bool
        """
        return self.com_object.Activity

    @activity.setter
    def activity(self, value: bool) -> None:
        self.com_object.Activity = value

    @property
    def assembly_constraints(self) -> AssemblyConstraints:
        """
        Returns the list of Assembly Constraints contained in the Engineering Connection.

        :return: AssemblyConstraints
        """
        return AssemblyConstraints(self.com_object.AssemblyConstraints)

    @property
    def type(self) -> int:
        """
        Returns/Sets the type of Engineering Connection.

        :return: int
        """
        return self.com_object.Type

    @type.setter
    def type(self, value: int) -> None:
        self.com_object.Type = value

    def compute_equivalent_type(self) -> None:
        """
        Compute and set the equivalent type.

        :return: None
        """
        return self.com_object.ComputeEquivalentType()

    def get_direction(self, i_nbp: int) -> int:
        """
        Returns the direction of the Engineering Connection for impacted ``i_nbp``.

        :param int i_nbp: Impacted instance identifier.
        :return: int
        """
        return self.com_object.GetDirection(i_nbp)

    def get_impacted(
        self,
        i_num_impacted: int,
        o_impacted: str | None = None,
        o_ctx_impacted: str | None = None,
    ) -> tuple[str, str]:
        """
        Returns impacted path and context string for ``i_num_impacted``.

        Tries direct COM invocation first (handling early-bound/tuple returns) and
        falls back to VBScript ``SystemService.Evaluate`` with ByRef string outputs.

        :param int i_num_impacted: Impacted number (1-based in CATIA).
        :param str | None o_impacted: Optional legacy placeholder.
        :param str | None o_ctx_impacted: Optional legacy placeholder.
        :return: ``(impacted, context)`` tuple of strings.
        """
        try:
            if o_impacted is not None or o_ctx_impacted is not None:
                direct = self.com_object.GetImpacted(int(i_num_impacted), o_impacted, o_ctx_impacted)
            else:
                direct = self.com_object.GetImpacted(int(i_num_impacted))
            if isinstance(direct, (tuple, list)) and len(direct) >= 2:
                return (str(direct[0]), str(direct[1]))
        except Exception:
            pass

        vba_function_name = "pycatiaGetImpacted"
        vba_code = """
        Public Function pycatiaGetImpacted(target_obj, num_imp)
            Dim oImpacted
            Dim oCtxImpacted
            oImpacted = ""
            oCtxImpacted = ""
            target_obj.GetImpacted CInt(num_imp), oImpacted, oCtxImpacted
            pycatiaGetImpacted = Array(oImpacted, oCtxImpacted)
        End Function
        """
        result = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object, int(i_num_impacted)],
        )
        if isinstance(result, (tuple, list)) and len(result) >= 2:
            return (str(result[0] if result[0] is not None else ""), str(result[1] if result[1] is not None else ""))
        return ("", "")

    def get_nb_impacteds(self) -> int:
        """
        Returns number of impacted instances.

        :return: int
        """
        return self.com_object.GetNbImpacteds()

    def set_direction(self, i_nbp: int, i_direction: int) -> None:
        """
        Sets the direction in the Engineering Connection.

        :param int i_nbp: Impacted instance identifier.
        :param int i_direction: ``CatEngConnectionDirection`` value.
        :return: None
        """
        return self.com_object.SetDirection(i_nbp, i_direction)

    def __repr__(self) -> str:
        return f'EngConnection(name="{getattr(self, "name", None)}")'
