"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
"""
from __future__ import annotations

from typing import Any

from pycatia3dx.plm_interference.interference_group_objects import InterferenceGroupObjects
from pycatia3dx.plm_interference.interference_results import InterferenceResults
from pycatia3dx.plm_modeller_base.plm_entity import PLMEntity
from pycatia3dx.system.enums import CATScriptLanguage


class InterferenceSimulation(PLMEntity):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    PLMModelerBaseIDLItf.PLMEntity
                                        InterferenceSimulation

                Interface representing Interference Simulation Object.
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    @property
    def clearance_value(self) -> float:
        """
        Sets or returns the clearance value (in meters in CATIA).

        :return: float
        """
        return self.com_object.ClearanceValue

    @clearance_value.setter
    def clearance_value(self, value: float) -> None:
        self.com_object.ClearanceValue = value

    @property
    def first_group_objects(self) -> InterferenceGroupObjects:
        """
        Returns the first group (deprecated; prefer ``get_group_objects(1)``).

        :return: InterferenceGroupObjects
        """
        return InterferenceGroupObjects(self.com_object.FirstGroupObjects)

    @property
    def group_computation_type(self) -> int:
        """
        Sets or returns the InterferenceGroupComputationType (deprecated).

        :return: int
        """
        return self.com_object.GroupComputationType

    @group_computation_type.setter
    def group_computation_type(self, value: int) -> None:
        self.com_object.GroupComputationType = value

    @property
    def group_computation_type2(self) -> int:
        """
        Sets or returns the ``CatInterferenceGroupComputationType2`` mode.

        :return: int
        """
        return self.com_object.GroupComputationType2

    @group_computation_type2.setter
    def group_computation_type2(self, value: int) -> None:
        self.com_object.GroupComputationType2 = value

    @property
    def interference_comparison(self) -> int:
        """
        Sets or returns the ``CatInterferenceComparison`` mode.

        :return: int
        """
        return self.com_object.InterferenceComparison

    @interference_comparison.setter
    def interference_comparison(self, value: int) -> None:
        self.com_object.InterferenceComparison = value

    @property
    def interference_intermediate_representation(self) -> int:
        """
        Sets or returns the intermediate representation option.

        :return: int
        """
        return self.com_object.InterferenceIntermediateRepresentation

    @interference_intermediate_representation.setter
    def interference_intermediate_representation(self, value: int) -> None:
        self.com_object.InterferenceIntermediateRepresentation = value

    @property
    def interference_results(self) -> InterferenceResults:
        """
        Retrieves the ``InterferenceResults`` collection generated during execution.

        :return: InterferenceResults
        """
        return InterferenceResults(self.com_object.InterferenceResults)

    @property
    def interference_specification_type(self) -> int:
        """
        Sets or returns the ``CatInterferenceSpecificationType`` mode.

        :return: int
        """
        return self.com_object.InterferenceSpecificationType

    @interference_specification_type.setter
    def interference_specification_type(self, value: int) -> None:
        self.com_object.InterferenceSpecificationType = value

    @property
    def second_group_objects(self) -> InterferenceGroupObjects:
        """
        Returns the second group (deprecated; prefer ``get_group_objects(2)``).

        :return: InterferenceGroupObjects
        """
        return InterferenceGroupObjects(self.com_object.SecondGroupObjects)

    def add_compute_quantifier(self, i_quantifier_mode: int) -> None:
        """
        Adds the computation of a quantifier.

        :param int i_quantifier_mode: ``CatInterferenceComputeQuantifier`` value.
        :return: None
        """
        return self.com_object.AddComputeQuantifier(i_quantifier_mode)

    def add_group_objects(self, o_groups: Any | None = None) -> InterferenceGroupObjects:
        """
        Adds a group (if allowed by ``group_computation_type2``) and returns it.

        :param Any | None o_groups: Optional legacy output placeholder.
        :return: InterferenceGroupObjects
        """
        if o_groups is not None:
            out_raw = getattr(o_groups, "com_object", o_groups)
            res = self.com_object.AddGroupObjects(out_raw)
            return InterferenceGroupObjects(res if res is not None else out_raw)

        try:
            direct = self.com_object.AddGroupObjects()
            if direct is not None:
                return InterferenceGroupObjects(direct)
        except Exception:
            pass

        vba_function_name = "pycatiaAddItfGroup"
        vba_code = """
        Public Function pycatiaAddItfGroup(target_obj)
            Dim oGrp
            Set oGrp = Nothing
            target_obj.AddGroupObjects oGrp
            Set pycatiaAddItfGroup = oGrp
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object],
        )
        return InterferenceGroupObjects(res)

    def add_itf_specification_type_eng_cnx(self, i_type_eng_cnx: int) -> None:
        """
        Adds an engineering connection interference specification type.

        :param int i_type_eng_cnx: ``CatInterferenceSpecificationTypeEngCnx`` value.
        :return: None
        """
        return self.com_object.AddItfSpecificationTypeEngCnx(i_type_eng_cnx)

    def execute(self) -> None:
        """
        Executes the simulation and computes the interference results.

        :return: None
        """
        return self.com_object.Execute()

    def get_group_objects(self, i_index: int, o_groups: Any | None = None) -> InterferenceGroupObjects:
        """
        Retrieves the 1-based group from the simulation.

        :param int i_index: 1-based group index.
        :param Any | None o_groups: Optional legacy output placeholder.
        :return: InterferenceGroupObjects
        """
        idx = int(i_index)
        if o_groups is not None:
            out_raw = getattr(o_groups, "com_object", o_groups)
            res = self.com_object.GetGroupObjects(idx, out_raw)
            return InterferenceGroupObjects(res if res is not None else out_raw)

        try:
            direct = self.com_object.GetGroupObjects(idx)
            if direct is not None:
                return InterferenceGroupObjects(direct)
        except Exception:
            pass

        vba_function_name = "pycatiaGetItfGroup"
        vba_code = """
        Public Function pycatiaGetItfGroup(target_obj, grp_idx)
            Dim oGrp
            Set oGrp = Nothing
            target_obj.GetGroupObjects CLng(grp_idx), oGrp
            Set pycatiaGetItfGroup = oGrp
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object, idx],
        )
        return InterferenceGroupObjects(res)

    def get_number_of_group_objects(self) -> int:
        """
        Gets the number of groups in the simulation.

        :return: int
        """
        return self.com_object.GetNumberOfGroupObjects()

    def get_rule_set_name(self, o_rule_set_name: str | None = None) -> str:
        """
        Gets the name of the active RuleSet (empty string if none).

        :param str | None o_rule_set_name: Optional legacy output placeholder.
        :return: str
        """
        try:
            direct = (
                self.com_object.GetRuleSetName()
                if o_rule_set_name is None
                else self.com_object.GetRuleSetName(o_rule_set_name)
            )
            if isinstance(direct, str):
                return direct
            if isinstance(direct, (tuple, list)) and len(direct) >= 1 and direct[0] is not None:
                return str(direct[0])
        except Exception:
            pass

        vba_function_name = "pycatiaGetItfRuleSet"
        vba_code = """
        Public Function pycatiaGetItfRuleSet(target_obj)
            Dim oRuleSetName
            oRuleSetName = ""
            target_obj.GetRuleSetName oRuleSetName
            pycatiaGetItfRuleSet = oRuleSetName
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object],
        )
        return "" if res is None else str(res)

    def is_active_compute_quantifier(
        self,
        i_quantifier_mode: int,
        o_is_active: bool | None = None,
    ) -> bool:
        """
        Checks if the desired quantifier computation is active.

        :param int i_quantifier_mode: ``CatInterferenceComputeQuantifier`` value.
        :param bool | None o_is_active: Optional legacy output placeholder.
        :return: bool
        """
        mode = int(i_quantifier_mode)
        try:
            direct = (
                self.com_object.IsActiveComputeQuantifier(mode)
                if o_is_active is None
                else self.com_object.IsActiveComputeQuantifier(mode, o_is_active)
            )
            if isinstance(direct, (bool, int)):
                return bool(direct)
            if isinstance(direct, (tuple, list)) and len(direct) >= 1:
                return bool(direct[0])
        except Exception:
            pass

        vba_function_name = "pycatiaItfQuantActive"
        vba_code = """
        Public Function pycatiaItfQuantActive(target_obj, q_mode)
            Dim oActive
            oActive = False
            target_obj.IsActiveComputeQuantifier CLng(q_mode), oActive
            pycatiaItfQuantActive = oActive
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object, mode],
        )
        return bool(res)

    def is_active_itf_specification_type_eng_cnx(
        self,
        i_type_eng_cnx: int,
        o_is_active: bool | None = None,
    ) -> bool:
        """
        Determines if a specific engineering connection specification type is active.

        :param int i_type_eng_cnx: ``CatInterferenceSpecificationTypeEngCnx`` value.
        :param bool | None o_is_active: Optional legacy output placeholder.
        :return: bool
        """
        spec_type = int(i_type_eng_cnx)
        try:
            direct = (
                self.com_object.IsActiveItfSpecificationTypeEngCnx(spec_type)
                if o_is_active is None
                else self.com_object.IsActiveItfSpecificationTypeEngCnx(spec_type, o_is_active)
            )
            if isinstance(direct, (bool, int)):
                return bool(direct)
            if isinstance(direct, (tuple, list)) and len(direct) >= 1:
                return bool(direct[0])
        except Exception:
            pass

        vba_function_name = "pycatiaItfEngCnxActive"
        vba_code = """
        Public Function pycatiaItfEngCnxActive(target_obj, spec_type)
            Dim oActive
            oActive = False
            target_obj.IsActiveItfSpecificationTypeEngCnx CLng(spec_type), oActive
            pycatiaItfEngCnxActive = oActive
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object, spec_type],
        )
        return bool(res)

    def is_compute_quantifier_available(
        self,
        i_quantifier_mode: int,
        o_is_available: bool | None = None,
    ) -> bool:
        """
        Checks if the desired quantifier computation is available.

        :param int i_quantifier_mode: ``CatInterferenceComputeQuantifier`` value.
        :param bool | None o_is_available: Optional legacy output placeholder.
        :return: bool
        """
        mode = int(i_quantifier_mode)
        try:
            direct = (
                self.com_object.IsComputeQuantifierAvailable(mode)
                if o_is_available is None
                else self.com_object.IsComputeQuantifierAvailable(mode, o_is_available)
            )
            if isinstance(direct, (bool, int)):
                return bool(direct)
            if isinstance(direct, (tuple, list)) and len(direct) >= 1:
                return bool(direct[0])
        except Exception:
            pass

        vba_function_name = "pycatiaItfQuantAvail"
        vba_code = """
        Public Function pycatiaItfQuantAvail(target_obj, q_mode)
            Dim oAvail
            oAvail = False
            target_obj.IsComputeQuantifierAvailable CLng(q_mode), oAvail
            pycatiaItfQuantAvail = oAvail
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object, mode],
        )
        return bool(res)

    def put_rule_set_by_name(self, i_rule_set_name: str) -> None:
        """
        Adds a RuleSet containing knowledge rules to the simulation.

        :param str i_rule_set_name: RuleSet search pattern.
        :return: None
        """
        return self.com_object.PutRuleSetByName(i_rule_set_name)

    def remove_compute_quantifier(self, i_quantifier_mode: int) -> None:
        """
        Removes the computation of a quantifier.

        :param int i_quantifier_mode: ``CatInterferenceComputeQuantifier`` value.
        :return: None
        """
        return self.com_object.RemoveComputeQuantifier(i_quantifier_mode)

    def remove_group_objects(self, i_index: int) -> None:
        """
        Removes a group by 1-based index (if allowed by ``group_computation_type2``).

        :param int i_index: 1-based group index.
        :return: None
        """
        return self.com_object.RemoveGroupObjects(i_index)

    def remove_itf_specification_type_eng_cnx(self, i_type_eng_cnx: int) -> None:
        """
        Removes an engineering connection specification type.

        :param int i_type_eng_cnx: ``CatInterferenceSpecificationTypeEngCnx`` value.
        :return: None
        """
        return self.com_object.RemoveItfSpecificationTypeEngCnx(i_type_eng_cnx)

    def remove_rule_set(self) -> None:
        """
        Removes the RuleSet from the simulation.

        :return: None
        """
        return self.com_object.RemoveRuleSet()

    def __repr__(self) -> str:
        return f'InterferenceSimulation(name="{getattr(self, "name", None)}")'
