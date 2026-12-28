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
    """Return ``(application, com_object)`` for any pycatia3dx wrapper or raw COM object."""
    if hasattr(target, "application") and hasattr(target, "com_object"):
        return target.application, target.com_object
    com_obj = target.com_object if hasattr(target, "com_object") else target
    from pycatia3dx.interfaces.application import Application

    try:
        app_raw = getattr(com_obj, "Application", None)
        if app_raw is not None:
            return Application(app_raw), com_obj
    except Exception:
        pass
    from pycatia3dx.base_interfaces.catia_application import catia_application

    return catia_application(), com_obj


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


def call_variant_out_method(
    target: Any,
    method_name: str,
    *in_args: Any,
    size: int | None = None,
) -> tuple | None:
    """
    Safely invoke a COM method returning a ``CATSafeArrayVariant``:

    1. Direct COM call (works when the COM interface exposes a return array).
    2. If ``size`` is provided (known fixed array length, e.g. ``8`` for
       ``DrawingDimLine.GetGeomInfo``), invoke via ``call_array_out_method``
       using a properly allocated ``VT_ARRAY | VT_VARIANT`` (``Dim out_arr(size-1)``).
    3. Otherwise try VBScript function-return form (``out_var = target.<Method>()``)
       without ever passing ``VT_EMPTY`` to a ``CATSafeArrayVariant`` ByRef parameter
       (which can crash native CATIA C++ wrappers expecting ``VT_ARRAY``).
    """
    unwrapped = [_unwrap_com_arg(a) for a in in_args]
    try:
        _, com_object = _get_application_and_com_object(target)
        direct = getattr(com_object, method_name)(*unwrapped)
        if isinstance(direct, (list, tuple)):
            return tuple(direct)
    except Exception:
        pass

    if size is not None and size > 0:
        return (
            call_array_out_method_with_args(target, method_name, size, *in_args)
            if in_args
            else call_array_out_method(target, method_name, size)
        )

    application, com_object = _get_application_and_com_object(target)
    arg_names = [f"arg{i}" for i in range(len(unwrapped))]
    sig_params = ", ".join(["target_obj", *arg_names])
    in_csv = ", ".join(arg_names)
    fn_call = f"target_obj.{method_name}({in_csv})" if arg_names else f"target_obj.{method_name}"

    vba_fn = "pycatiaVariantOut"
    vba_code = f"""
    Public Function {vba_fn}({sig_params})
        On Error Resume Next
        Dim out_var
        out_var = {fn_call}
        If Err.Number = 0 And IsArray(out_var) Then
            {vba_fn} = out_var
        Else
            {vba_fn} = Null
        End If
    End Function
    """
    try:
        result = application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_fn,
            [com_object, *unwrapped],
        )
        if isinstance(result, (list, tuple)) and not all(item is None for item in result):
            return tuple(result)
    except Exception:
        pass
    return None


def call_byref_out_method(
    target: Any,
    method_name: str,
    out_count: int,
    *in_args: Any,
    is_func: bool = False,
    out_wrappers: Sequence[Any] | None = None,
) -> Any:
    """
    Invoke a COM subroutine or function taking zero or more input arguments
    followed by ``out_count`` ByRef output parameters (scalars or COM objects):

        ``target.<method_name>(*in_args, o0, o1, ..., o{out_count-1})``

    Handles both scalar values (``double``, ``long``, ``boolean``, ``BSTR``)
    and COM object references (using ``IsObject`` / ``Set`` in VBScript).
    Returns:
      - If ``is_func=False`` and ``out_count == 1``: single value (or wrapped).
      - If ``is_func=False`` and ``out_count > 1``: tuple of ``out_count`` values.
      - If ``is_func=True``: tuple ``(return_value, o0, ..., o{out_count-1})``.
    """
    if out_count <= 0:
        raise ValueError(f"out_count must be positive, got {out_count}")

    application, com_object = _get_application_and_com_object(target)
    unwrapped = [_unwrap_com_arg(a) for a in in_args]

    in_names = [f"in{i}" for i in range(len(unwrapped))]
    out_names = [f"o{i}" for i in range(out_count)]
    sig_params = ", ".join(["target_obj", *in_names])
    all_call_args = ", ".join([*in_names, *out_names])
    dim_lines = "\n".join(f"        Dim {v}" for v in out_names)
    vba_fn = "pycatiaByRefOut"

    if is_func:
        total = out_count + 1
        assigns = [
            "            If IsObject(ret_val) Then\n"
            "                Set res(0) = ret_val\n"
            "            Else\n"
            "                res(0) = ret_val\n"
            "            End If"
        ]
        for idx, vn in enumerate(out_names, start=1):
            assigns.append(
                f"            If IsObject({vn}) Then\n"
                f"                Set res({idx}) = {vn}\n"
                f"            Else\n"
                f"                res({idx}) = {vn}\n"
                f"            End If"
            )
        assign_block = "\n".join(assigns)
        vba_code = f"""
    Public Function {vba_fn}({sig_params})
        On Error Resume Next
{dim_lines}
        Dim ret_val
        ret_val = target_obj.{method_name}({all_call_args})
        If Err.Number <> 0 Then
            Err.Clear
            Set ret_val = target_obj.{method_name}({all_call_args})
        End If
        If Err.Number <> 0 Then
            {vba_fn} = Null
        Else
            Dim res({total - 1})
{assign_block}
            {vba_fn} = res
        End If
    End Function
    """
    elif out_count == 1:
        vba_code = f"""
    Public Function {vba_fn}({sig_params})
        On Error Resume Next
{dim_lines}
        target_obj.{method_name} {all_call_args}
        If Err.Number <> 0 Then
            {vba_fn} = Null
        Else
            If IsObject(o0) Then
                Set {vba_fn} = o0
            Else
                {vba_fn} = o0
            End If
        End If
    End Function
    """
    else:
        assigns = []
        for idx, vn in enumerate(out_names):
            assigns.append(
                f"            If IsObject({vn}) Then\n"
                f"                Set res({idx}) = {vn}\n"
                f"            Else\n"
                f"                res({idx}) = {vn}\n"
                f"            End If"
            )
        assign_block = "\n".join(assigns)
        vba_code = f"""
    Public Function {vba_fn}({sig_params})
        On Error Resume Next
{dim_lines}
        target_obj.{method_name} {all_call_args}
        If Err.Number <> 0 Then
            {vba_fn} = Null
        Else
            Dim res({out_count - 1})
{assign_block}
            {vba_fn} = res
        End If
    End Function
    """

    result = application.system_service.evaluate(
        vba_code,
        CATScriptLanguage.CATVBScriptLanguage,
        vba_fn,
        [com_object, *unwrapped],
    )

    if not is_func and out_count == 1:
        if result is None:
            return None
        if out_wrappers and out_wrappers[0] is not None:
            return out_wrappers[0](result)
        return result

    if isinstance(result, (list, tuple)):
        vals = list(result)
        if out_wrappers:
            for idx, w in enumerate(out_wrappers):
                if idx < len(vals) and w is not None and vals[idx] is not None:
                    vals[idx] = w(vals[idx])
        return tuple(vals)
    return None
