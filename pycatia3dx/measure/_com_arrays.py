"""
Helpers for COM methods accepting or returning ``CATSafeArrayVariant`` parameters
(for example ``GetAxisSystemFromMeasure``, ``SetAxisSystemOnMeasure``).

CATIA's ``IDispatch`` implementation rejects Python ``win32com`` SAFEARRAY
parameters with ``DISP_E_TYPEMISMATCH`` ("Type mismatch"). Consistent with
``MeasurableAxisSystem.get_axis``, ``MeasureBetween.get_components`` and the
other array-returning methods in pycatia3dx, we evaluate a tiny ``CATVBScript``
helper through ``SystemService.Evaluate`` so CATIA receives a native VBScript
Variant array. ``On Error Resume Next`` ensures that unset optional results
(such as a measure with no associated axis system) cleanly return ``None``
instead of raising a COM error.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from pycatia3dx.system.enums import CATScriptLanguage


def _get_application_and_com_object(target: Any) -> tuple[Any, Any]:
    """Return ``(application, com_object)`` for a pycatia3dx wrapper or raw COM object."""
    if hasattr(target, "application") and hasattr(target, "com_object"):
        return target.application, target.com_object
    from pycatia3dx.interfaces.application import Application
    return Application(target.Application), target


def _unwrap_com_arg(arg: Any) -> Any:
    """Unwrap ``.com_object`` if ``arg`` is a pycatia3dx wrapper."""
    return arg.com_object if hasattr(arg, "com_object") else arg


def call_array_out_method(target: Any, method_name: str, size: int) -> tuple | None:
    """
    Invoke ``method_name`` on ``target`` (an ``AnyObject`` wrapper or raw COM
    object) with a VBScript Variant array of ``size`` elements and return the
    populated tuple, or ``None`` if no values were produced.
    """
    if size <= 0:
        raise ValueError(f"size must be positive, got {size}")

    application, com_object = _get_application_and_com_object(target)

    upper = size - 1
    vba_function_name = "pycatia3dx_get_array_out"
    vba_code = f"""
    Public Function {vba_function_name}(target_obj)
        On Error Resume Next
        Dim out_arr({upper})
        target_obj.{method_name} out_arr
        If Err.Number <> 0 Then
            {vba_function_name} = Null
        Else
            {vba_function_name} = out_arr
        End If
    End Function
    """

    result = application.system_service.evaluate(
        vba_code,
        CATScriptLanguage.CATVBScriptLanguage,
        vba_function_name,
        [com_object],
    )

    if isinstance(result, (list, tuple)):
        if all(item is None for item in result):
            return None
        return tuple(result)
    return None


def call_array_out_method_with_args(
    target: Any,
    method_name: str,
    size: int,
    *in_args: Any,
) -> tuple | None:
    """
    Invoke ``target.<method_name>(*in_args, out_arr)`` via VBScript ``Evaluate``
    with a native Variant output array of ``size`` elements.

    Any wrapper in ``in_args`` exposing ``.com_object`` is unwrapped before
    passing to ``SystemService.Evaluate``. Returns ``None`` if evaluation
    returns a non-sequence or all ``None`` values, else ``tuple(result)``.
    """
    if size <= 0:
        raise ValueError(f"size must be positive, got {size}")

    application, com_object = _get_application_and_com_object(target)
    unwrapped_args = [_unwrap_com_arg(arg) for arg in in_args]

    upper = size - 1
    arg_names = [f"arg{i}" for i in range(len(unwrapped_args))]
    sig_params = ", ".join(["target_obj", *arg_names])
    call_args = ", ".join([*arg_names, "out_arr"])
    vba_function_name = "pycatiaArrayOutArgs"
    vba_code = f"""
    Public Function {vba_function_name}({sig_params})
        On Error Resume Next
        Dim out_arr({upper})
        target_obj.{method_name} {call_args}
        If Err.Number <> 0 Then
            {vba_function_name} = Null
        Else
            {vba_function_name} = out_arr
        End If
    End Function
    """

    result = application.system_service.evaluate(
        vba_code,
        CATScriptLanguage.CATVBScriptLanguage,
        vba_function_name,
        [com_object, *unwrapped_args],
    )

    if isinstance(result, (list, tuple)):
        if all(item is None for item in result):
            return None
        return tuple(result)
    return None


def call_array_in_method(
    target: Any,
    method_name: str,
    values: Sequence[Any],
    *,
    cast_float: bool = False,
) -> None:
    """
    Invoke ``target.<method_name>(in_arr)`` via VBScript ``Evaluate`` with a
    native Variant input array populated from ``values``.

    When ``cast_float`` is ``True``, elements are converted with ``float()`` on
    the Python side and ``CDbl(...)`` in VBScript. Otherwise wrappers exposing
    ``.com_object`` are unwrapped and assigned with ``Set`` when ``IsObject``.
    """
    application, com_object = _get_application_and_com_object(target)
    vba_function_name = "pycatiaArrayIn"

    if len(values) == 0:
        vba_code = f"""
        Public Function {vba_function_name}(target_obj)
            Dim in_arr
            in_arr = Array()
            target_obj.{method_name} in_arr
            {vba_function_name} = True
        End Function
        """
        application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [com_object],
        )
        return None

    if cast_float:
        unwrapped_values = [float(v) for v in values]
        assignments = [f"        in_arr({i}) = CDbl(arg{i})" for i in range(len(unwrapped_values))]
    else:
        unwrapped_values = [_unwrap_com_arg(v) for v in values]
        assignments = [
            (
                f"        If IsObject(arg{i}) Then\n"
                f"            Set in_arr({i}) = arg{i}\n"
                f"        Else\n"
                f"            in_arr({i}) = arg{i}\n"
                f"        End If"
            )
            for i in range(len(unwrapped_values))
        ]

    upper = len(unwrapped_values) - 1
    arg_names = [f"arg{i}" for i in range(len(unwrapped_values))]
    sig_params = ", ".join(["target_obj", *arg_names])
    assign_block = "\n".join(assignments)
    vba_code = f"""
    Public Function {vba_function_name}({sig_params})
        Dim in_arr({upper})
{assign_block}
        target_obj.{method_name} in_arr
        {vba_function_name} = True
    End Function
    """

    application.system_service.evaluate(
        vba_code,
        CATScriptLanguage.CATVBScriptLanguage,
        vba_function_name,
        [com_object, *unwrapped_values],
    )
    return None


def call_doubles_out_method(target: Any, method_name: str, count: int) -> tuple[float, ...] | None:
    """
    Invoke ``target.<method_name>(o0, o1, ..., o{count-1})`` via VBScript
    ``Evaluate`` for COM subroutines taking ``count`` ByRef ``double`` output
    arguments (for example ``GetCOfG``, ``GetAxis``, ``GetCenter``, ``GetDirection``).
    """
    if count <= 0:
        raise ValueError(f"count must be positive, got {count}")

    application, com_object = _get_application_and_com_object(target)
    var_names = [f"v{i}" for i in range(count)]
    dim_lines = "\n".join(f"        Dim {v}\n        {v} = 0.0" for v in var_names)
    call_args = ", ".join(var_names)
    vba_function_name = "pycatiaDoublesOut"
    vba_code = f"""
    Public Function {vba_function_name}(target_obj)
        On Error Resume Next
{dim_lines}
        target_obj.{method_name} {call_args}
        If Err.Number <> 0 Then
            {vba_function_name} = Null
        Else
            {vba_function_name} = Array({call_args})
        End If
    End Function
    """
    result = application.system_service.evaluate(
        vba_code,
        CATScriptLanguage.CATVBScriptLanguage,
        vba_function_name,
        [com_object],
    )
    if isinstance(result, (list, tuple)) and len(result) >= count:
        if all(item is None for item in result[:count]):
            return None
        return tuple(float(result[i]) for i in range(count))
    return None
