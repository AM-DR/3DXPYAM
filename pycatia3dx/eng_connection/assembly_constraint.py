"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from pycatia3dx.knowledge_interfaces.parameter import Parameter
from pycatia3dx.system.any_object import AnyObject
from pycatia3dx.system.enums import CATScriptLanguage


def _vbscript_build_variant_array_call(
    target: Any,
    method_name: str,
    prefix_args: Sequence[Any],
    items: Sequence[Any],
    suffix_args: Sequence[Any] = (),
    *,
    fn_name: str = "pycatiaArrayRetObj",
) -> Any:
    """Invoke ``Set fn = target.<method_name>(*prefix, arr, *suffix)`` via VBScript."""
    unwrapped_prefix = [getattr(a, "com_object", a) for a in prefix_args]
    unwrapped_items = [getattr(a, "com_object", a) for a in items]
    unwrapped_suffix = [getattr(a, "com_object", a) for a in suffix_args]

    p_names = [f"p{i}" for i in range(len(unwrapped_prefix))]
    i_names = [f"e{i}" for i in range(len(unwrapped_items))]
    s_names = [f"s{i}" for i in range(len(unwrapped_suffix))]

    sig_params = ", ".join(["target_obj", *p_names, *i_names, *s_names])
    call_args = ", ".join([*p_names, "arrItems", *s_names])

    if unwrapped_items:
        upper = len(unwrapped_items) - 1
        dim_line = f"        Dim arrItems({upper})"
        assign_lines = "\n".join(
            (
                f"        If IsObject({nm}) Then\n"
                f"            Set arrItems({idx}) = {nm}\n"
                f"        Else\n"
                f"            arrItems({idx}) = {nm}\n"
                f"        End If"
            )
            for idx, nm in enumerate(i_names)
        )
    else:
        dim_line = "        Dim arrItems\n        arrItems = Array()"
        assign_lines = ""

    vba_code = f"""
    Public Function {fn_name}({sig_params})
{dim_line}
{assign_lines}
        Set {fn_name} = target_obj.{method_name}({call_args})
    End Function
    """
    return target.application.system_service.evaluate(
        vba_code,
        CATScriptLanguage.CATVBScriptLanguage,
        fn_name,
        [target.com_object, *unwrapped_prefix, *unwrapped_items, *unwrapped_suffix],
    )


class AssemblyConstraint(AnyObject):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    AssemblyConstraint

                This interface is implemented by the Assembly Constraint.

                Role: Contains API to manage the Assembly Constraint.
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    @property
    def activity(self) -> bool:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)
                Property Activity() As boolean
                    Returns/Sets the Assembly Constraint Activity.

        :return: bool
        """
        return self.com_object.Activity

    @activity.setter
    def activity(self, value: bool) -> None:
        self.com_object.Activity = value

    @property
    def mode(self) -> int:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)
                Property Mode() As CatAssemblyConstraintMode
                    Sets/Gets the mode of the constraint.

        :return: int
        """
        return self.com_object.Mode

    @mode.setter
    def mode(self, value: int) -> None:
        self.com_object.Mode = value

    @property
    def type(self) -> int:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)
                Property Type() As CatAssemblyConstraintType
                    Returns/Sets the Assembly Constraint Type.

        :return: int
        """
        return self.com_object.Type

    @type.setter
    def type(self, value: int) -> None:
        self.com_object.Type = value

    def get_max_value(self, inbv: int) -> float:
        """
        Gets a maximal value of the constraint.

        :param int inbv: Value identifier.
        :return: float
        """
        return self.com_object.GetMaxValue(inbv)

    def get_max_value_as_param(self, inbv: int) -> Parameter:
        """
        Returns the Parameter corresponding to a maximum value of the constraint.

        :param int inbv: Value identifier.
        :return: Parameter
        """
        return Parameter(self.com_object.GetMaxValueAsParam(inbv))

    def get_min_value(self, inbv: int) -> float:
        """
        Gets a minimal value of the constraint.

        :param int inbv: Value identifier.
        :return: float
        """
        return self.com_object.GetMinValue(inbv)

    def get_min_value_as_param(self, inbv: int) -> Parameter:
        """
        Returns the Parameter corresponding to a minimum value of the constraint.

        :param int inbv: Value identifier.
        :return: Parameter
        """
        return Parameter(self.com_object.GetMinValueAsParam(inbv))

    def get_nb_options(self) -> int:
        """
        Gets the number of possible options for this constraint.

        :return: int
        """
        return self.com_object.GetNbOptions()

    def get_nb_supports(self) -> int:
        """
        Returns number of supports.

        :return: int
        """
        return self.com_object.GetNbSupports()

    def get_nb_values(self) -> int:
        """
        Returns the number of values in the constraint.

        :return: int
        """
        return self.com_object.GetNbValues()

    def get_option(self, inum_option: int) -> int:
        """
        Gets an option of the constraint.

        :param int inum_option: Option identifier.
        :return: int
        """
        return self.com_object.GetOption(inum_option)

    def get_support(
        self,
        i_num_support: int,
        ib_fold: bool = True,
        o_support: str | None = None,
        o_ctx_support: str | None = None,
    ) -> tuple[str, str]:
        """
        Returns support string and context string for ``i_num_support``.

        Tries direct COM invocation first (handling early-bound/tuple returns) and
        falls back to VBScript ``SystemService.Evaluate`` with ByRef string outputs.

        :param int i_num_support: Support index (1-based in CATIA).
        :param bool ib_fold: Whether to fold support path.
        :param str | None o_support: Optional legacy placeholder.
        :param str | None o_ctx_support: Optional legacy placeholder.
        :return: ``(support, context)`` tuple of strings.
        """
        try:
            if o_support is not None or o_ctx_support is not None:
                direct = self.com_object.GetSupport(int(i_num_support), bool(ib_fold), o_support, o_ctx_support)
            else:
                direct = self.com_object.GetSupport(int(i_num_support), bool(ib_fold))
            if isinstance(direct, (tuple, list)) and len(direct) >= 2:
                return (str(direct[0]), str(direct[1]))
        except Exception:
            pass

        vba_function_name = "pycatiaGetCstSupport"
        vba_code = """
        Public Function pycatiaGetCstSupport(target_obj, num_sup, b_fold)
            Dim oSupport
            Dim oCtxSupport
            oSupport = ""
            oCtxSupport = ""
            target_obj.GetSupport CInt(num_sup), CBool(b_fold), oSupport, oCtxSupport
            pycatiaGetCstSupport = Array(oSupport, oCtxSupport)
        End Function
        """
        result = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object, int(i_num_support), bool(ib_fold)],
        )
        if isinstance(result, (tuple, list)) and len(result) >= 2:
            return (str(result[0] if result[0] is not None else ""), str(result[1] if result[1] is not None else ""))
        return ("", "")

    def get_value(self, inbv: int) -> float:
        """
        Gets a value of the constraint.

        :param int inbv: Value identifier.
        :return: float
        """
        return self.com_object.GetValue(inbv)

    def get_value_as_param(self, inbv: int) -> Parameter:
        """
        Returns the Parameter corresponding to a value of the constraint.

        :param int inbv: Value identifier.
        :return: Parameter
        """
        return Parameter(self.com_object.GetValueAsParam(inbv))

    def set_max_value(self, inbv: int, ival: float) -> None:
        """
        Sets a maximal value of the constraint.

        :param int inbv: Value identifier.
        :param float ival: Maximum value in CATIA units (mm or degrees).
        :return: None
        """
        return self.com_object.SetMaxValue(inbv, ival)

    def set_min_value(self, inbv: int, ival: float) -> None:
        """
        Sets a minimal value of the constraint.

        :param int inbv: Value identifier.
        :param float ival: Minimum value in CATIA units (mm or degrees).
        :return: None
        """
        return self.com_object.SetMinValue(inbv, ival)

    def set_option(self, inum_option: int, ioption: int) -> None:
        """
        Sets an option of the constraint.

        :param int inum_option: Option identifier.
        :param int ioption: Option value.
        :return: None
        """
        return self.com_object.SetOption(inum_option, ioption)

    def set_value(self, inbv: int, ival: float) -> None:
        """
        Sets a value of the constraint.

        :param int inbv: Value identifier.
        :param float ival: Value in CATIA units (mm or degrees).
        :return: None
        """
        return self.com_object.SetValue(inbv, ival)

    def __repr__(self) -> str:
        return f'AssemblyConstraint(name="{getattr(self, "name", None)}")'
