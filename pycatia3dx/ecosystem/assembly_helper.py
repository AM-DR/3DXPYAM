"""
High-Level Assembly Design, Engineering Connections, Interference, Sectioning & BOM
Automation for 3DXPYAM (CATIA 3DEXPERIENCE R2025x–R2027x).

Provides:
- Pure-math, offline-usable 3D rigid-body transform utilities:
  :func:`build_transform_matrix`, :func:`decompose_transform_matrix`,
  :func:`multiply_transforms`, and :func:`invert_transform`.
- :class:`AssemblyAutomation` (alias :class:`AssemblyManager`):
  UI-language-independent assembly lifecycle, component insertion, recursive
  instance traversal, publications, 3D positioning & relative movement,
  multi-language B-Rep face/edge selection via :func:`snapshot_topology_refs`,
  persistent link composition, semantic Engineering Connection mates,
  automated clash/contact/clearance analysis, dynamic sectioning, and
  recursive BOM extraction with CSV/JSON export.
"""
from __future__ import annotations

import csv
import json
import math
import time
from pathlib import Path
from typing import Any, Sequence

from pycatia3dx.ecosystem.core_helpers import (
    _ensure_prd_workbench,
    _set_vpm_title,
    create_physical_product,
    resolve_command_title,
    snapshot_topology_refs,
)
from pycatia3dx.ecosystem.dynamic_com import unwrap_com_arg
from pycatia3dx.measure.enums import CATMeasurableType
from pycatia3dx.mode.reference import Reference


# =============================================================================
# Pure-Math 3D Rigid-Body Transform Utilities (100% offline-usable)
# CATIA 12-float column-major format:
#   (Xx, Xy, Xz,  Yx, Yy, Yz,  Zx, Zy, Zz,  tx, ty, tz)
# Rotation convention: intrinsic ZYX -> R = Rz(rz) @ Ry(ry) @ Rx(rx)
# =============================================================================

def _validate_matrix_12(matrix_12: Sequence[float]) -> tuple[float, ...]:
    """Validate and coerce a 12-element rigid transform sequence to floats."""
    if isinstance(matrix_12, (str, bytes)):
        raise ValueError("Transform matrix must be a sequence of 12 numeric values, not str/bytes.")
    try:
        vals = tuple(float(v) for v in matrix_12)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Transform matrix must contain 12 numeric values: {exc}") from exc
    if len(vals) != 12:
        raise ValueError(f"Expected 12 transform floats, got {len(vals)}.")
    return vals


def build_transform_matrix(
    tx: float = 0.0,
    ty: float = 0.0,
    tz: float = 0.0,
    rx_deg: float = 0.0,
    ry_deg: float = 0.0,
    rz_deg: float = 0.0,
) -> tuple[float, ...]:
    """
    Build a CATIA 12-float column-major rigid transform tuple
    ``(Xx, Xy, Xz, Yx, Yy, Yz, Zx, Zy, Zz, tx, ty, tz)`` from translations (mm)
    and Euler angles ``(rx_deg, ry_deg, rz_deg)`` using ``R = Rz(rz) @ Ry(ry) @ Rx(rx)``.
    """
    rx = math.radians(float(rx_deg))
    ry = math.radians(float(ry_deg))
    rz = math.radians(float(rz_deg))

    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)

    # Local X column
    xx = cz * cy
    xy = sz * cy
    xz = -sy

    # Local Y column
    yx = cz * sy * sx - sz * cx
    yy = sz * sy * sx + cz * cx
    yz = cy * sx

    # Local Z column
    zx = cz * sy * cx + sz * sx
    zy = sz * sy * cx - cz * sx
    zz = cy * cx

    return (
        xx, xy, xz,
        yx, yy, yz,
        zx, zy, zz,
        float(tx), float(ty), float(tz),
    )


def decompose_transform_matrix(matrix_12: Sequence[float]) -> dict[str, Any]:
    """
    Decompose a 12-float CATIA column-major rigid transform into translation
    (mm), Euler angles (degrees, ``R = Rz(rz) @ Ry(ry) @ Rx(rx)``), axis unit
    vectors, and origin tuple. Handles gimbal lock cleanly at ``|sin(ry)| ≈ 1``.
    """
    xx, xy, xz, yx, yy, yz, zx, zy, zz, tx, ty, tz = _validate_matrix_12(matrix_12)

    sy = max(-1.0, min(1.0, -xz))
    ry = math.asin(sy)
    cy = math.cos(ry)

    if abs(cy) > 1e-7:
        rx = math.atan2(yz, zz)
        rz = math.atan2(xy, xx)
    else:
        # Gimbal lock (|ry| ≈ 90°): fix rz = 0 and solve rx from (yx, yy)
        rz = 0.0
        sign = 1.0 if sy >= 0.0 else -1.0
        rx = math.atan2(sign * yx, yy)

    return {
        "tx": tx,
        "ty": ty,
        "tz": tz,
        "rx_deg": math.degrees(rx),
        "ry_deg": math.degrees(ry),
        "rz_deg": math.degrees(rz),
        "x_axis": (xx, xy, xz),
        "y_axis": (yx, yy, yz),
        "z_axis": (zx, zy, zz),
        "origin": (tx, ty, tz),
    }


def multiply_transforms(
    m1: Sequence[float],
    m2: Sequence[float],
) -> tuple[float, ...]:
    """Compose two 12-float CATIA rigid transforms ``T = T1 · T2``."""
    a0, a1, a2, a3, a4, a5, a6, a7, a8, ax, ay, az = _validate_matrix_12(m1)
    b0, b1, b2, b3, b4, b5, b6, b7, b8, bx, by, bz = _validate_matrix_12(m2)

    # Columns of R1 @ R2
    xx = a0 * b0 + a3 * b1 + a6 * b2
    xy = a1 * b0 + a4 * b1 + a7 * b2
    xz = a2 * b0 + a5 * b1 + a8 * b2

    yx = a0 * b3 + a3 * b4 + a6 * b5
    yy = a1 * b3 + a4 * b4 + a7 * b5
    yz = a2 * b3 + a5 * b4 + a8 * b5

    zx = a0 * b6 + a3 * b7 + a6 * b8
    zy = a1 * b6 + a4 * b7 + a7 * b8
    zz = a2 * b6 + a5 * b7 + a8 * b8

    # t = R1 @ t2 + t1
    tx = a0 * bx + a3 * by + a6 * bz + ax
    ty = a1 * bx + a4 * by + a7 * bz + ay
    tz = a2 * bx + a5 * by + a8 * bz + az

    return (xx, xy, xz, yx, yy, yz, zx, zy, zz, tx, ty, tz)


def invert_transform(matrix_12: Sequence[float]) -> tuple[float, ...]:
    """Return the exact rigid-body inverse ``(R^T, -R^T · t)`` of a 12-float transform."""
    xx, xy, xz, yx, yy, yz, zx, zy, zz, tx, ty, tz = _validate_matrix_12(matrix_12)

    # R^T columns are the rows of R
    ixx, ixy, ixz = xx, yx, zx
    iyx, iyy, iyz = xy, yy, zy
    izx, izy, izz = xz, yz, zz

    itx = -(ixx * tx + iyx * ty + izx * tz)
    ity = -(ixy * tx + iyy * ty + izy * tz)
    itz = -(ixz * tx + iyz * ty + izz * tz)

    return (ixx, ixy, ixz, iyx, iyy, iyz, izx, izy, izz, itx, ity, itz)


# =============================================================================
# Vector Helpers
# =============================================================================

def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return float(a[0]) * float(b[0]) + float(a[1]) * float(b[1]) + float(a[2]) * float(b[2])


def _cross(a: Sequence[float], b: Sequence[float]) -> tuple[float, float, float]:
    return (
        float(a[1]) * float(b[2]) - float(a[2]) * float(b[1]),
        float(a[2]) * float(b[0]) - float(a[0]) * float(b[2]),
        float(a[0]) * float(b[1]) - float(a[1]) * float(b[0]),
    )


def _norm(v: Sequence[float]) -> float:
    return math.sqrt(_dot(v, v))


def _normalize(v: Sequence[float]) -> tuple[float, float, float]:
    n = _norm(v)
    if n <= 1e-12:
        return (0.0, 0.0, 0.0)
    return (float(v[0]) / n, float(v[1]) / n, float(v[2]) / n)


def _dist(a: Sequence[float], b: Sequence[float]) -> float:
    return math.sqrt(
        (float(a[0]) - float(b[0])) ** 2
        + (float(a[1]) - float(b[1])) ** 2
        + (float(a[2]) - float(b[2])) ** 2
    )


def _plm_attr(obj: Any, *names: str, default: str = "") -> str:
    raw = unwrap_com_arg(obj)
    for nm in names:
        try:
            if hasattr(raw, "GetAttributeValue"):
                val = raw.GetAttributeValue(nm)
                if isinstance(val, str) and val.strip():
                    return val.strip()
        except Exception:
            continue
    return default


def _obj_name(obj: Any, default: str = "") -> str:
    for attr in ("name", "Name"):
        try:
            val = getattr(obj, attr, None)
            if isinstance(val, str) and val.strip():
                return val.strip()
        except Exception:
            continue
    raw = unwrap_com_arg(obj)
    if raw is not obj:
        try:
            val = getattr(raw, "Name", None)
            if isinstance(val, str) and val.strip():
                return val.strip()
        except Exception:
            pass
    return default


def _coll_count(coll: Any) -> int:
    if coll is None:
        return 0
    for attr in ("count", "Count"):
        try:
            c = getattr(coll, attr, None)
            if c is None:
                continue
            val = c() if callable(c) else c
            return int(val)
        except Exception:
            continue
    try:
        return len(coll)
    except Exception:
        return 0


def _coll_item(coll: Any, index_1based: int) -> Any:
    for attr in ("item", "Item"):
        fn = getattr(coll, attr, None)
        if fn is not None and callable(fn):
            return fn(index_1based)
    return coll[index_1based - 1]


def _unwrap_list(obj: Any) -> list[Any]:
    out: list[Any] = []
    for i in range(1, _coll_count(obj) + 1):
        out.append(_coll_item(obj, i))
    return out


def _as_part(part_obj: Any):
    from pycatia3dx.mmr_automation_interfaces.part import Part

    if isinstance(part_obj, Part):
        return part_obj
    return Part(unwrap_com_arg(part_obj))


def _as_vpm_instance(obj: Any):
    from pycatia3dx.product_structure_client.vpm_instance import VPMInstance

    if isinstance(obj, VPMInstance):
        return obj
    return VPMInstance(unwrap_com_arg(obj))


def _as_vpm_occurrence(obj: Any):
    from pycatia3dx.product_structure_client.vpm_occurrence import VPMOccurrence

    if isinstance(obj, VPMOccurrence):
        return obj
    return VPMOccurrence(unwrap_com_arg(obj))


def _as_vpm_reference(obj: Any):
    from pycatia3dx.product_structure_client.vpm_reference import VPMReference

    if isinstance(obj, VPMReference):
        return obj
    return VPMReference(unwrap_com_arg(obj))


def _as_vpm_rep_instance(obj: Any):
    from pycatia3dx.product_structure_client.vpm_rep_instance import VPMRepInstance

    if isinstance(obj, VPMRepInstance):
        return obj
    return VPMRepInstance(unwrap_com_arg(obj))


def _as_vpm_publication(obj: Any):
    from pycatia3dx.product_structure_client.vpm_publication import VPMPublication

    if isinstance(obj, VPMPublication):
        return obj
    return VPMPublication(unwrap_com_arg(obj))


def _extract_part_from_reference(ref_obj: Any):
    """Return ``(rep_instance, Part)`` or ``(rep_instance, None)`` from a ``VPMReference``."""
    rep_inst = None
    try:
        rep_insts = getattr(ref_obj, "rep_instances", None)
        if _coll_count(rep_insts) > 0:
            raw_ri = _coll_item(rep_insts, 1)
            rep_inst = _as_vpm_rep_instance(raw_ri)
            rep_ref = rep_inst.reference_instance_of
            if hasattr(rep_ref, "part"):
                try:
                    p = rep_ref.part
                    if p is not None:
                        return rep_inst, _as_part(p)
                except Exception:
                    pass
            for meth in ("get_item", "GetItem"):
                fn = getattr(rep_ref, meth, None)
                if fn is not None:
                    try:
                        p = fn("Part")
                        if p is not None:
                            return rep_inst, _as_part(p)
                    except Exception:
                        continue
            raw_rr = unwrap_com_arg(rep_ref)
            if hasattr(raw_rr, "GetItem"):
                try:
                    p = raw_rr.GetItem("Part")
                    if p is not None:
                        return rep_inst, _as_part(p)
                except Exception:
                    pass
    except Exception:
        pass
    return rep_inst, None


def _is_occurrence_like(obj: Any) -> bool:
    for attr in ("instance_occurrence_of", "InstanceOccurrenceOf"):
        if hasattr(obj, attr):
            raw = unwrap_com_arg(obj)
            if hasattr(raw, "InstanceOccurrenceOf") or hasattr(obj, "instance_occurrence_of"):
                if not hasattr(raw, "ReferenceInstanceOf") and not hasattr(obj, "reference_instance_of"):
                    return True
                try:
                    return getattr(obj, "instance_occurrence_of", None) is not None
                except Exception:
                    return False
    return False


# =============================================================================
# High-Level AssemblyAutomation Class
# =============================================================================

class AssemblyAutomation:
    """
    Ergonomic, UI-language-independent Assembly Design & DMU automation helper
    for CATIA 3DEXPERIENCE (R2025x–R2027x).

    Supports both lazy hub usage (``dx.assembly``) and direct instantiation
    (``AssemblyAutomation(editor, application=app)``).
    """

    def __init__(
        self,
        editor: Any | None = None,
        application: Any | None = None,
        client: Any | None = None,
    ):
        self._editor = editor
        self._app = application
        self._client = client
        self._ps: Any | None = None

    # ------------------------------------------------------------------
    # Core Context Properties
    # ------------------------------------------------------------------
    @property
    def application(self) -> Any:
        if self._app is None:
            if self._editor is not None:
                raw_ed = unwrap_com_arg(self._editor)
                self._app = getattr(raw_ed, "Application", None) or getattr(self._editor, "application", None)
            if self._app is None:
                from pycatia3dx.base_interfaces.base_application import catia_application

                self._app = catia_application()
        return self._app

    @property
    def client(self) -> Any:
        if self._client is None:
            from pycatia3dx.ecosystem.universal_client import UniversalClientController

            self._client = UniversalClientController(self.application)
        return self._client

    @property
    def editor(self) -> Any:
        if self._editor is not None:
            return self._editor
        return self.application.active_editor

    @property
    def product_service(self) -> Any:
        from pycatia3dx.vpm_editor_context.plm_product_service import PLMProductService

        ed = self.editor
        if self._ps is not None:
            return self._ps
        raw = ed.get_service("PLMProductService")
        self._ps = raw if isinstance(raw, PLMProductService) else PLMProductService(unwrap_com_arg(raw))
        return self._ps

    @property
    def root_occurrence(self) -> Any:
        return self.product_service.root_occurrence

    @property
    def root_reference(self) -> Any:
        return self.root_occurrence.reference_root_occurrence_of

    def _reset_caches(self) -> None:
        self._ps = None

    # ------------------------------------------------------------------
    # Assembly Lifecycle
    # ------------------------------------------------------------------
    def open_assembly(self, name: str | None = None, *, create_if_missing: bool = True) -> Any:
        """Open or reuse an assembly product (or create one if missing)."""
        self._reset_caches()
        root = self.client.ensure_product(name=name, create_if_missing=create_if_missing)
        try:
            self._editor = self.application.active_editor
        except Exception:
            pass
        return root

    def create_assembly(
        self,
        name: str | None = None,
        *,
        description: str | None = None,
        timeout: float = 25.0,
    ) -> Any:
        """
        Create a new top-level ``Physical Product`` (``VPMReference``) assembly.

        Uses the license-safe R2027x path (``create_physical_product``) on
        ``release >= 429`` so it never triggers ``PLMCreate`` licensing popups.
        """
        self._reset_caches()
        ed, root_occ = create_physical_product(
            self.client,
            self.application,
            name=name,
            description=description,
            timeout=timeout,
        )
        self._editor = ed
        return root_occ

    def update_assembly(self, *, settle_seconds: float = 0.6) -> None:
        """Update the active assembly so Engineering Connections solve component positions."""
        for obj in (self.root_reference, self.root_occurrence):
            try:
                fn = getattr(obj, "update", None)
                if callable(fn):
                    fn()
                    return
                raw = unwrap_com_arg(obj)
                if hasattr(raw, "Update"):
                    raw.Update()
                    return
            except Exception:
                continue
        # Localized global assembly Update command (asynchronous in 3DEXPERIENCE UI queue)
        try:
            try:
                self.editor.selection.clear()
            except Exception:
                pass
            cmd = resolve_command_title(
                self.application,
                "CATAsmUpdtHeader",
                "CATAsmUpdtHeader.AsmGlobalUpdate.Title",
                "Update",
            )
            self.client.run_command(cmd, require_open_window=True)
            if settle_seconds > 0:
                time.sleep(float(settle_seconds))
        except Exception:
            pass

    def save_assembly(self) -> None:
        """Save (propagate) the active assembly session to 3DSpace."""
        self.client.save_session()

    # ------------------------------------------------------------------
    # Component Insertion & Tree Inspection
    # ------------------------------------------------------------------
    def _ensure_product_workbench(self) -> None:
        _ensure_prd_workbench(self.client, self.application, bootstrap_if_empty=False)

    def insert_new_part(self, name: str | None = None, *, timeout: float = 25.0) -> dict[str, Any]:
        """
        Insert a new ``3D Part`` under the root assembly using the localized
        Power Input command title (works across all 3DEXPERIENCE UI languages).
        """
        self._ensure_product_workbench()
        ro = self.root_occurrence
        vr = self.root_reference
        insts = vr.instances
        before_n = _coll_count(insts)

        sel = self.editor.selection
        sel.clear()
        sel.add(ro)
        try:
            cmd_title = resolve_command_title(
                self.application,
                "PRDCmdWorkshop",
                "PRDCmdWorkshop.PLMCmdInsertNew3DPartCtx.Title",
                "3D Part",
            )
            self.client.run_command(cmd_title, require_open_window=True)

            deadline = time.time() + max(0.5, float(timeout))
            while True:
                cur_n = _coll_count(vr.instances)
                if cur_n > before_n:
                    inst = _as_vpm_instance(_coll_item(vr.instances, cur_n))
                    child_ref = inst.reference_instance_of
                    if name:
                        _set_vpm_title(child_ref, name)
                    occ = None
                    try:
                        ro_occs = ro.occurrences
                        occ_n = _coll_count(ro_occs)
                        for idx in range(1, occ_n + 1):
                            cand = _as_vpm_occurrence(_coll_item(ro_occs, idx))
                            if _obj_name(cand.instance_occurrence_of) == _obj_name(inst):
                                occ = cand
                                break
                        if occ is None and occ_n >= cur_n:
                            occ = _as_vpm_occurrence(_coll_item(ro_occs, occ_n))
                    except Exception:
                        occ = None
                    rep_inst, part = _extract_part_from_reference(child_ref)
                    return {
                        "name": _obj_name(inst) or (name or ""),
                        "instance": inst,
                        "reference": child_ref,
                        "occurrence": occ,
                        "rep_instance": rep_inst,
                        "part": part,
                    }
                if time.time() >= deadline:
                    raise TimeoutError("Timed out waiting for newly inserted 3D Part instance.")
                time.sleep(0.2)
        finally:
            try:
                sel.clear()
            except Exception:
                pass

    def insert_new_product(self, name: str | None = None, *, timeout: float = 25.0) -> dict[str, Any]:
        """
        Insert a new ``3D Product`` sub-assembly under the root assembly using the
        localized Power Input command title (works across all UI languages).
        """
        self._ensure_product_workbench()
        ro = self.root_occurrence
        vr = self.root_reference
        insts = vr.instances
        before_n = _coll_count(insts)

        sel = self.editor.selection
        sel.clear()
        sel.add(ro)
        try:
            cmd_title = resolve_command_title(
                self.application,
                "PRDCmdWorkshop",
                "PRDCmdWorkshop.PLMCmdInsertNewProductDirectCtx.Title",
                "Product",
            )
            self.client.run_command(cmd_title, require_open_window=True)

            deadline = time.time() + max(0.5, float(timeout))
            while True:
                cur_n = _coll_count(vr.instances)
                if cur_n > before_n:
                    inst = _as_vpm_instance(_coll_item(vr.instances, cur_n))
                    child_ref = inst.reference_instance_of
                    if name:
                        _set_vpm_title(child_ref, name)
                    occ = None
                    try:
                        ro_occs = ro.occurrences
                        occ_n = _coll_count(ro_occs)
                        for idx in range(1, occ_n + 1):
                            cand = _as_vpm_occurrence(_coll_item(ro_occs, idx))
                            if _obj_name(cand.instance_occurrence_of) == _obj_name(inst):
                                occ = cand
                                break
                        if occ is None and occ_n >= cur_n:
                            occ = _as_vpm_occurrence(_coll_item(ro_occs, occ_n))
                    except Exception:
                        occ = None
                    return {
                        "name": _obj_name(inst) or (name or ""),
                        "instance": inst,
                        "reference": child_ref,
                        "occurrence": occ,
                    }
                if time.time() >= deadline:
                    raise TimeoutError("Timed out waiting for newly inserted 3D Product instance.")
                time.sleep(0.2)
        finally:
            try:
                sel.clear()
            except Exception:
                pass

    def _build_instance_entry(
        self,
        index: int,
        level: int,
        path: str,
        inst: Any,
        ref: Any,
        occ: Any | None,
    ) -> dict[str, Any]:
        inst_name = _obj_name(inst) or _obj_name(occ)
        part_number = _plm_attr(ref, "PLM_ExternalID", "V_PartNumber", default=_obj_name(ref))
        title = _plm_attr(ref, "V_Name", "Title", default=part_number or inst_name)
        revision = _plm_attr(ref, "revision", "V_version", "V_Revision", default="")
        rep_inst, part = _extract_part_from_reference(ref)
        has_3d_shape = part is not None
        if not has_3d_shape:
            try:
                has_3d_shape = _coll_count(getattr(ref, "rep_instances", None)) > 0
            except Exception:
                has_3d_shape = False
        kind = "3DPart" if has_3d_shape else "Product"
        return {
            "index": index,
            "level": level,
            "path": path,
            "name": inst_name,
            "part_number": part_number,
            "title": title,
            "revision": revision,
            "kind": kind,
            "has_3d_shape": has_3d_shape,
            "instance": inst,
            "reference": ref,
            "occurrence": occ,
            "rep_instance": rep_inst,
            "part": part,
        }

    def list_instances(self, *, recursive: bool = False, max_depth: int = 10) -> list[dict[str, Any]]:
        """
        Return metadata dicts for child components of the root assembly.
        Traverses ``occurrences`` first and falls back to ``root_reference.instances``.
        """
        results: list[dict[str, Any]] = []
        counter = [0]

        def _walk_occ(parent_occ: Any, parent_path: str, level: int) -> bool:
            try:
                occs = getattr(parent_occ, "occurrences", None)
                cnt = _coll_count(occs)
            except Exception:
                return False
            if cnt <= 0:
                return False
            for idx in range(1, cnt + 1):
                occ = _as_vpm_occurrence(_coll_item(occs, idx))
                inst = _as_vpm_instance(occ.instance_occurrence_of)
                ref = _as_vpm_reference(inst.reference_instance_of)
                nm = _obj_name(inst) or _obj_name(occ) or f"Instance.{idx}"
                cur_path = f"{parent_path}/{nm}" if parent_path else nm
                counter[0] += 1
                results.append(self._build_instance_entry(counter[0], level, cur_path, inst, ref, occ))
                if recursive and level < max_depth:
                    _walk_occ(occ, cur_path, level + 1)
            return True

        def _walk_ref(parent_ref: Any, parent_path: str, level: int) -> None:
            try:
                insts = getattr(parent_ref, "instances", None)
                cnt = _coll_count(insts)
            except Exception:
                return
            for idx in range(1, cnt + 1):
                inst = _as_vpm_instance(_coll_item(insts, idx))
                ref = _as_vpm_reference(inst.reference_instance_of)
                nm = _obj_name(inst) or f"Instance.{idx}"
                cur_path = f"{parent_path}/{nm}" if parent_path else nm
                counter[0] += 1
                results.append(self._build_instance_entry(counter[0], level, cur_path, inst, ref, None))
                if recursive and level < max_depth:
                    _walk_ref(ref, cur_path, level + 1)

        if not _walk_occ(self.root_occurrence, "", 1):
            _walk_ref(self.root_reference, "", 1)
        return results

    def resolve_instance(self, instance_ref: int | str | Any) -> dict[str, Any]:
        """
        Resolve a component from a 1-based ``int`` index, exact/case-insensitive
        name, title, part number, nested ``"SubAsm/Part.1"`` path, ``VPMInstance``,
        ``VPMOccurrence``, or raw COM object.
        """
        if isinstance(instance_ref, dict) and "instance" in instance_ref:
            return instance_ref

        if isinstance(instance_ref, int) and not isinstance(instance_ref, bool):
            direct = self.list_instances(recursive=False)
            if 1 <= instance_ref <= len(direct):
                return direct[instance_ref - 1]
            # Fallback direct index lookup
            raise IndexError(f"Instance index {instance_ref} out of range (1..{len(direct)}).")

        if isinstance(instance_ref, str):
            raw_spec = instance_ref.strip().replace("\\", "/")
            if not raw_spec:
                raise ValueError("Instance reference string cannot be empty.")
            spec_low = raw_spec.lower()
            all_entries = self.list_instances(recursive=True)
            # 1. Exact path match
            for entry in all_entries:
                if entry["path"].lower() == spec_low:
                    return entry
            # 2. Exact name, title, or part_number match (prefer shallower level)
            for key in ("name", "title", "part_number"):
                for entry in all_entries:
                    if str(entry.get(key, "")).lower() == spec_low:
                        return entry
            # 3. Trailing path suffix match (e.g. "Part.1" matching "Sub/Part.1")
            for entry in all_entries:
                if entry["path"].lower().endswith("/" + spec_low):
                    return entry
            raise LookupError(f"Assembly instance {instance_ref!r} not found.")

        # Wrapper or raw COM object
        raw = unwrap_com_arg(instance_ref)
        occ = None
        if hasattr(instance_ref, "instance_occurrence_of") and not hasattr(instance_ref, "reference_instance_of"):
            occ = _as_vpm_occurrence(instance_ref)
            inst = _as_vpm_instance(occ.instance_occurrence_of)
        elif hasattr(raw, "InstanceOccurrenceOf") and not hasattr(raw, "ReferenceInstanceOf"):
            occ = _as_vpm_occurrence(raw)
            inst = _as_vpm_instance(occ.instance_occurrence_of)
        else:
            inst = _as_vpm_instance(instance_ref)
            inst_nm = _obj_name(inst)
            for entry in self.list_instances(recursive=True):
                if entry["name"] == inst_nm or unwrap_com_arg(entry["instance"]) is raw:
                    return entry

        ref = _as_vpm_reference(inst.reference_instance_of)
        nm = _obj_name(inst) or _obj_name(occ)
        return self._build_instance_entry(1, 1, nm, inst, ref, occ)

    def get_part(self, instance_ref: int | str | Any):
        """Return the ``Part`` object associated with ``instance_ref``, or ``None``."""
        comp = self.resolve_instance(instance_ref)
        return comp.get("part")

    def remove_instance(self, instance_ref: int | str | Any) -> bool:
        """Select and delete the resolved instance/occurrence from the assembly."""
        comp = self.resolve_instance(instance_ref)
        target = comp.get("occurrence") or comp.get("instance")
        if target is None:
            return False
        sel = self.editor.selection
        sel.clear()
        try:
            sel.add(target)
            sel.delete()
            return True
        finally:
            try:
                sel.clear()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Publications
    # ------------------------------------------------------------------
    def list_publications(self, instance_ref: int | str | Any | None = None) -> list[dict[str, Any]]:
        """List publications on the root assembly or a specified child component."""
        if instance_ref is None:
            ref = self.root_reference
        else:
            ref = self.resolve_instance(instance_ref)["reference"]

        pubs = getattr(ref, "publications", None)
        out: list[dict[str, Any]] = []
        for idx in range(1, _coll_count(pubs) + 1):
            pub = _as_vpm_publication(_coll_item(pubs, idx))
            out.append({"index": idx, "name": _obj_name(pub), "publication": pub})
        return out

    def get_publication(self, pub_name: str, instance_ref: int | str | Any | None = None):
        """Return a named ``VPMPublication`` from the root assembly or child component."""
        if instance_ref is None:
            ref = self.root_reference
        else:
            ref = self.resolve_instance(instance_ref)["reference"]

        pubs = getattr(ref, "publications", None)
        target = str(pub_name).strip().lower()
        for idx in range(1, _coll_count(pubs) + 1):
            pub = _as_vpm_publication(_coll_item(pubs, idx))
            if _obj_name(pub).lower() == target:
                return pub
        raise LookupError(f"Publication {pub_name!r} not found.")

    # ------------------------------------------------------------------
    # 3D Positioning & Movement
    # ------------------------------------------------------------------
    def _position_obj(self, comp: dict[str, Any]):
        inst = comp.get("instance")
        pos = getattr(inst, "position", None)
        if pos is not None:
            return pos
        occ = comp.get("occurrence")
        if occ is not None:
            return getattr(occ, "position", None)
        return None

    def get_instance_position(
        self,
        instance_ref: int | str | Any,
        *,
        absolute: bool = False,
    ) -> dict[str, Any]:
        """Read an instance's 12-float transform and return decomposed Euler/vector dict."""
        comp = self.resolve_instance(instance_ref)
        pos = self._position_obj(comp)
        if pos is None:
            raise RuntimeError(f"Component {comp['path']!r} exposes no Position object.")
        vals = pos.get_abs_components() if absolute else pos.get_components()
        if vals is None or len(vals) != 12:
            raise RuntimeError(f"Failed to read 12-float position for {comp['path']!r}.")
        mat = tuple(float(v) for v in vals)
        return {"matrix_12": mat, **decompose_transform_matrix(mat)}

    def set_instance_position(
        self,
        instance_ref: int | str | Any,
        *,
        tx: float = 0.0,
        ty: float = 0.0,
        tz: float = 0.0,
        rx_deg: float = 0.0,
        ry_deg: float = 0.0,
        rz_deg: float = 0.0,
        matrix_12: Sequence[float] | None = None,
        absolute: bool = False,
    ) -> tuple[float, ...]:
        """Set an instance's relative or absolute 3D transform (mm, degrees)."""
        mat = (
            _validate_matrix_12(matrix_12)
            if matrix_12 is not None
            else build_transform_matrix(tx, ty, tz, rx_deg, ry_deg, rz_deg)
        )
        comp = self.resolve_instance(instance_ref)
        pos = self._position_obj(comp)
        if pos is None:
            raise RuntimeError(f"Component {comp['path']!r} exposes no Position object.")

        setter = pos.set_abs_components if absolute else pos.set_components
        try:
            setter(mat)
        except Exception:
            if absolute:
                raise
            # Fallback: compute relative delta and apply via Move.apply
            cur = pos.get_components()
            if cur is None or len(cur) != 12:
                raise
            delta = multiply_transforms(mat, invert_transform(cur))
            pos.apply(delta)
        return mat

    def move_instance(
        self,
        instance_ref: int | str | Any,
        *,
        dx: float = 0.0,
        dy: float = 0.0,
        dz: float = 0.0,
        rx_deg: float = 0.0,
        ry_deg: float = 0.0,
        rz_deg: float = 0.0,
        matrix_12: Sequence[float] | None = None,
    ) -> tuple[float, ...]:
        """Apply a relative rigid transform to an instance using ``Position``/``Move.apply``."""
        mat = (
            _validate_matrix_12(matrix_12)
            if matrix_12 is not None
            else build_transform_matrix(dx, dy, dz, rx_deg, ry_deg, rz_deg)
        )
        comp = self.resolve_instance(instance_ref)
        mover = getattr(comp["instance"], "move", None)
        if mover is None:
            mover = self._position_obj(comp)
        if mover is None:
            raise RuntimeError(f"Component {comp['path']!r} exposes no Move/Position object.")
        mover.apply(mat)
        return mat

    def translate_instance(
        self,
        instance_ref: int | str | Any,
        dx: float = 0.0,
        dy: float = 0.0,
        dz: float = 0.0,
    ) -> tuple[float, ...]:
        """Translate an instance relatively by ``(dx, dy, dz)`` mm."""
        return self.move_instance(instance_ref, dx=dx, dy=dy, dz=dz)

    def rotate_instance(
        self,
        instance_ref: int | str | Any,
        rx_deg: float = 0.0,
        ry_deg: float = 0.0,
        rz_deg: float = 0.0,
    ) -> tuple[float, ...]:
        """Rotate an instance relatively by ``(rx_deg, ry_deg, rz_deg)`` degrees."""
        return self.move_instance(instance_ref, rx_deg=rx_deg, ry_deg=ry_deg, rz_deg=rz_deg)

    # ------------------------------------------------------------------
    # Multi-Language B-Rep Selection & Persistent Links
    # ------------------------------------------------------------------
    def compose_link(self, instance_ref: int | str | Any, ref_or_pub: Any | None = None):
        """Compose a persistent PLM link via ``PLMProductService.compose_link``."""
        from pycatia3dx.product_structure_client.vpm_publication import VPMPublication

        comp = self.resolve_instance(instance_ref)
        occ = comp.get("occurrence") or comp.get("instance")
        if ref_or_pub is None or isinstance(ref_or_pub, VPMPublication):
            rep_inst = None
        else:
            rep_inst = comp.get("rep_instance")
        return self.product_service.compose_link(occ, rep_inst, ref_or_pub)

    def _measurable_service(self):
        return self.editor.get_service("MeasurableService")

    def _get_measurable_for_ref(self, msvc: Any, comp: dict[str, Any], rf: Any, mtype: Any) -> Any:
        try:
            return msvc.get_measurable(rf, mtype)
        except Exception:
            lnk = self.compose_link(comp, rf)
            return msvc.get_measurable(lnk, mtype)

    def find_face(
        self,
        instance_ref: int | str | Any,
        *,
        surface_type: str | None = None,
        normal: Sequence[float] | None = None,
        point_near: Sequence[float] | None = None,
        radius_mm: float | None = None,
        min_area_mm2: float | None = None,
        max_area_mm2: float | None = None,
        tol: float = 0.1,
    ) -> Reference | None:
        """
        Find a B-Rep face on ``instance_ref`` using multi-language
        :func:`snapshot_topology_refs` + ``MeasurableService``.
        """
        comp = self.resolve_instance(instance_ref)
        part = comp.get("part")
        if part is None:
            return None
        face_refs = snapshot_topology_refs(self.editor.selection, part.main_body, "Topology.Face,sel", part=part)
        if not face_refs:
            return None

        msvc = self._measurable_service()
        target_normal = _normalize(normal) if normal is not None else None
        stype_req = surface_type.strip().lower() if surface_type else None

        best_ref: Reference | None = None
        best_score = float("inf")

        for rf in face_refs:
            is_plane = False
            is_cyl = False
            face_normal: tuple[float, float, float] | None = None
            face_radius: float | None = None
            cog: tuple[float, float, float] | None = None
            area_mm2: float | None = None

            try:
                ms = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurableSurface)
                raw_cog = ms.get_c_of_g()
                if raw_cog is not None and len(raw_cog) >= 3:
                    cog = (float(raw_cog[0]), float(raw_cog[1]), float(raw_cog[2]))
                try:
                    if hasattr(ms, "get_area") and callable(ms.get_area):
                        area_mm2 = float(ms.get_area()) * 1e6
                    elif hasattr(ms, "area"):
                        area_mm2 = float(ms.area)
                except Exception:
                    pass
            except Exception:
                pass

            try:
                mp = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurablePlane)
                n_vec: tuple[float, float, float] | None = None
                if hasattr(mp, "get_plane") and callable(mp.get_plane):
                    pl = mp.get_plane()
                    if pl is not None and len(pl) >= 9:
                        n_vec = _normalize(_cross(pl[3:6], pl[6:9]))
                        if cog is None:
                            cog = (float(pl[0]), float(pl[1]), float(pl[2]))
                if n_vec is None and hasattr(mp, "get_normal") and callable(mp.get_normal):
                    n_raw = mp.get_normal()
                    if n_raw is not None and len(n_raw) >= 3:
                        n_vec = _normalize(n_raw)
                if n_vec is not None and _norm(n_vec) > 0.5:
                    is_plane = True
                    face_normal = n_vec
            except Exception:
                pass

            try:
                mc = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurableCylinder)
                rad = (
                    float(mc.get_radius())
                    if (hasattr(mc, "get_radius") and callable(mc.get_radius))
                    else float(mc.radius)
                )
                if rad > 0.0:
                    is_cyl = True
                    face_radius = rad
                    if face_normal is None:
                        try:
                            a_raw = mc.get_axis()
                            if a_raw is not None and len(a_raw) >= 3:
                                face_normal = _normalize(a_raw)
                        except Exception:
                            pass
                    if cog is None and hasattr(mc, "get_point") and callable(mc.get_point):
                        try:
                            pt_raw = mc.get_point()
                            if pt_raw is not None and len(pt_raw) >= 3:
                                cog = (float(pt_raw[0]), float(pt_raw[1]), float(pt_raw[2]))
                        except Exception:
                            pass
            except Exception:
                pass

            if stype_req == "plane" and not is_plane:
                continue
            if stype_req == "cylinder" and not is_cyl:
                continue

            if min_area_mm2 is not None and (area_mm2 is None or area_mm2 < min_area_mm2):
                continue
            if max_area_mm2 is not None and (area_mm2 is None or area_mm2 > max_area_mm2):
                continue

            if radius_mm is not None:
                if face_radius is None or abs(face_radius - float(radius_mm)) > tol:
                    continue

            if target_normal is not None:
                if face_normal is None:
                    continue
                align = abs(_dot(face_normal, target_normal))
                if 1.0 - align > max(tol * 0.1, 0.02):
                    continue

            score = 0.0
            if point_near is not None:
                if cog is None:
                    continue
                score = _dist(cog, point_near)
            elif target_normal is not None and face_normal is not None:
                score = 1.0 - abs(_dot(face_normal, target_normal))

            if score < best_score:
                best_score = score
                best_ref = rf

        return best_ref

    def find_edge(
        self,
        instance_ref: int | str | Any,
        *,
        curve_type: str | None = None,
        direction: Sequence[float] | None = None,
        point_near: Sequence[float] | None = None,
        radius_mm: float | None = None,
        min_length_mm: float | None = None,
        tol: float = 0.1,
    ) -> Reference | None:
        """
        Find a B-Rep edge on ``instance_ref`` using multi-language
        :func:`snapshot_topology_refs` + ``MeasurableService``.
        """
        comp = self.resolve_instance(instance_ref)
        part = comp.get("part")
        if part is None:
            return None
        edge_refs = snapshot_topology_refs(self.editor.selection, part.main_body, "Topology.Edge,sel", part=part)
        if not edge_refs:
            return None

        msvc = self._measurable_service()
        target_dir = _normalize(direction) if direction is not None else None
        ctype_req = curve_type.strip().lower() if curve_type else None

        best_ref: Reference | None = None
        best_score = float("inf")

        for rf in edge_refs:
            is_line = False
            is_circle = False
            edge_dir: tuple[float, float, float] | None = None
            edge_radius: float | None = None
            anchor: tuple[float, float, float] | None = None
            length_mm: float | None = None

            try:
                mc = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurableCurve)
                try:
                    if hasattr(mc, "get_length") and callable(mc.get_length):
                        length_mm = float(mc.get_length())
                    elif hasattr(mc, "length"):
                        length_mm = float(mc.length)
                except Exception:
                    pass
                try:
                    pts = mc.get_points()
                    if pts is not None and len(pts) >= 2 and isinstance(pts[0], (tuple, list)):
                        mid = pts[1] if len(pts[1]) >= 3 else pts[0]
                        anchor = (float(mid[0]), float(mid[1]), float(mid[2]))
                    elif pts is not None and len(pts) >= 6:
                        anchor = (float(pts[3]), float(pts[4]), float(pts[5]))
                    elif pts is not None and len(pts) >= 3:
                        anchor = (float(pts[0]), float(pts[1]), float(pts[2]))
                except Exception:
                    pass
            except Exception:
                pass

            try:
                ml = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurableLine)
                d_raw = ml.get_direction()
                if d_raw is not None and len(d_raw) >= 3:
                    d_vec = _normalize(d_raw)
                    if _norm(d_vec) > 0.5:
                        is_line = True
                        edge_dir = d_vec
                if anchor is None:
                    o_raw = ml.get_origin()
                    if o_raw is not None and len(o_raw) >= 3:
                        anchor = (float(o_raw[0]), float(o_raw[1]), float(o_raw[2]))
            except Exception:
                pass

            try:
                mci = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurableCircle)
                rad = (
                    float(mci.get_radius())
                    if (hasattr(mci, "get_radius") and callable(mci.get_radius))
                    else float(mci.radius)
                )
                if rad > 0.0:
                    is_circle = True
                    edge_radius = rad
                    if anchor is None:
                        c_raw = mci.get_center()
                        if c_raw is not None and len(c_raw) >= 3:
                            anchor = (float(c_raw[0]), float(c_raw[1]), float(c_raw[2]))
                    if edge_dir is None:
                        try:
                            a_raw = mci.get_axis()
                            if a_raw is not None and len(a_raw) >= 3:
                                edge_dir = _normalize(a_raw)
                        except Exception:
                            pass
            except Exception:
                pass

            if ctype_req == "line" and not is_line:
                continue
            if ctype_req == "circle" and not is_circle:
                continue

            if min_length_mm is not None and (length_mm is None or length_mm < min_length_mm):
                continue

            if radius_mm is not None:
                if edge_radius is None or abs(edge_radius - float(radius_mm)) > tol:
                    continue

            if target_dir is not None:
                if edge_dir is None:
                    continue
                align = abs(_dot(edge_dir, target_dir))
                if 1.0 - align > max(tol * 0.1, 0.02):
                    continue

            score = 0.0
            if point_near is not None:
                if anchor is None:
                    continue
                score = _dist(anchor, point_near)
            elif target_dir is not None and edge_dir is not None:
                score = 1.0 - abs(_dot(edge_dir, target_dir))

            if score < best_score:
                best_score = score
                best_ref = rf

        return best_ref

    # ------------------------------------------------------------------
    # Engineering Connections & Semantic Mates
    # ------------------------------------------------------------------
    def _resolve_parent_ref(self, parent_ref: Any | None = None):
        if parent_ref is None:
            return self.root_reference
        if isinstance(parent_ref, (int, str)):
            return self.resolve_instance(parent_ref)["reference"]
        return _as_vpm_reference(parent_ref)

    def get_engineering_connections(self, parent_ref: Any | None = None):
        """Return the ``EngConnections`` collection on ``parent_ref`` (or root assembly)."""
        from pycatia3dx.eng_connection.eng_connections import EngConnections

        ref = self._resolve_parent_ref(parent_ref)
        if hasattr(ref, "eng_connections"):
            try:
                ec = ref.eng_connections
                if ec is not None:
                    return ec
            except Exception:
                pass
        raw = unwrap_com_arg(ref).GetItem("CATEngConnections")
        return EngConnections(raw)

    def list_connections(self, parent_ref: Any | None = None) -> list[dict[str, Any]]:
        """List metadata for every Engineering Connection on ``parent_ref``."""
        conns = self.get_engineering_connections(parent_ref)
        out: list[dict[str, Any]] = []
        for idx in range(1, _coll_count(conns) + 1):
            conn = _coll_item(conns, idx)
            entry: dict[str, Any] = {
                "index": idx,
                "name": _obj_name(conn),
                "connection": conn,
            }
            try:
                entry["type"] = getattr(conn, "type")
            except Exception:
                entry["type"] = None
            try:
                entry["nb_impacted"] = conn.get_nb_impacteds()
            except Exception:
                entry["nb_impacted"] = None
            try:
                entry["constraint_count"] = _coll_count(conn.assembly_constraints)
            except Exception:
                entry["constraint_count"] = 0
            out.append(entry)
        return out

    def remove_connection(self, connection_ref: int | str | Any, parent_ref: Any | None = None) -> None:
        """Remove an Engineering Connection by 1-based index, name, or wrapper/COM object."""
        conns = self.get_engineering_connections(parent_ref)
        conns.remove(connection_ref)

    def _classify_ref_kind(self, comp: dict[str, Any], rf: Any) -> str:
        """Best-effort classification of a B-Rep ``Reference`` as ``plane``/``cylinder``/``line``/``circle``."""
        try:
            msvc = self._measurable_service()
        except Exception:
            return "plane"
        # Check cylinder first (a planar face fails GetRadius / CAAMeasurableCylinder)
        try:
            mc = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurableCylinder)
            rad = (
                float(mc.get_radius())
                if (hasattr(mc, "get_radius") and callable(mc.get_radius))
                else float(mc.radius)
            )
            if rad > 0.0:
                return "cylinder"
        except Exception:
            pass
        try:
            mp = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurablePlane)
            if hasattr(mp, "get_plane") and callable(mp.get_plane):
                pl = mp.get_plane()
                if pl is not None and len(pl) >= 9:
                    return "plane"
            elif hasattr(mp, "get_normal") and callable(mp.get_normal):
                n_raw = mp.get_normal()
                if n_raw is not None and len(n_raw) >= 3:
                    return "plane"
        except Exception:
            pass
        try:
            mci = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurableCircle)
            rad = (
                float(mci.get_radius())
                if (hasattr(mci, "get_radius") and callable(mci.get_radius))
                else float(mci.radius)
            )
            if rad > 0.0:
                return "circle"
        except Exception:
            pass
        try:
            ml = self._get_measurable_for_ref(msvc, comp, rf, CATMeasurableType.CAAMeasurableLine)
            d_raw = ml.get_direction()
            if d_raw is not None and len(d_raw) >= 3 and _norm(d_raw) > 0.5:
                return "line"
        except Exception:
            pass
        return "plane"

    def _promote_brep_to_named_extract(
        self,
        comp: dict[str, Any],
        geom_obj: Any,
        geom_name: str,
        *,
        as_axis: bool = False,
    ) -> str | None:
        """
        Promote a transient B-Rep ``Reference`` (``Selection_RSur:...`` / ``Selection_WireREdge:...``)
        into a persistent named GSD feature inside ``Assembly_Mate_Refs`` so
        3DEXPERIENCE ``AssemblyConstraints.Add`` resolves and solves the exact face/edge cleanly.

        When ``as_axis=True`` (for cylindrical faces or circular edges used in coaxial /
        line-based mates like ``coincidence``, ``revolute``, ``cylindrical``, ``offset``,
        ``angle``, ``parallelism``, ``perpendicularity``), creates a parametric 1D
        ``HybridShapeAxisLine`` via ``add_new_axis_line`` instead of a surface extract.
        This avoids CATIA's overconstraint error when mating cylinders of different radii
        (e.g., clearance fits between a shaft and bore).
        """
        part = comp.get("part")
        if part is None:
            return None
        try:
            hsf = part.hybrid_shape_factory
            hbs = part.hybrid_bodies
        except Exception:
            return None
        if hsf is None or hbs is None:
            return None

        # Cache per (stable_part_key, geom_name, as_axis) to avoid duplicate extracts
        if not hasattr(self, "_brep_extract_cache"):
            self._brep_extract_cache: dict[tuple[str, str, bool], str] = {}
        part_key = str(comp.get("part_number") or comp.get("path") or id(unwrap_com_arg(part)))
        cache_key = (part_key, geom_name, bool(as_axis))
        cached = self._brep_extract_cache.get(cache_key)
        if cached:
            return cached

        try:
            hb = None
            for idx in range(1, _coll_count(hbs) + 1):
                cand = _coll_item(hbs, idx)
                if _obj_name(cand) == "Assembly_Mate_Refs":
                    hb = cand
                    break
            if hb is None:
                hb = hbs.add()
                hb.name = "Assembly_Mate_Refs"

            ref_arg = geom_obj if isinstance(geom_obj, Reference) else Reference(unwrap_com_arg(geom_obj))
            ext = hsf.add_new_extract(ref_arg)
            try:
                ext.propagation_type = 3  # no propagation (single face/edge)
            except Exception:
                pass

            feat_idx = _coll_count(getattr(hb, "hybrid_shapes", None)) + 1
            ext_name = f"MateRef_{feat_idx}"
            ext.name = ext_name
            hb.append_hybrid_shape(ext)

            target_feat = ext
            created_feats = [ext]
            if as_axis and hasattr(hsf, "add_new_axis_line"):
                try:
                    part.update()
                    ext_ref = part.create_reference_from_object(ext)
                    ax = hsf.add_new_axis_line(ext_ref)
                    ax_idx = _coll_count(getattr(hb, "hybrid_shapes", None)) + 1
                    ax_name = f"MateAxis_{ax_idx}"
                    ax.name = ax_name
                    hb.append_hybrid_shape(ax)
                    target_feat = ax
                    created_feats.append(ax)
                except Exception:
                    target_feat = ext

            try:
                part.in_work_object = part.main_body
            except Exception:
                pass
            part.update()
            actual_name = _obj_name(target_feat) or (ax_name if target_feat is not ext else ext_name)
            # Best-effort hide the helper set and created features so 3D viewports stay clean
            try:
                sel = self.editor.selection
                sel.clear()
                sel.add(hb)
                for feat in created_feats:
                    sel.add(feat)
                sel.vis_properties.set_show(1)
                sel.clear()
            except Exception:
                pass
            self._brep_extract_cache[cache_key] = actual_name
            return actual_name
        except Exception:
            return None

    def _format_geom_path(
        self,
        comp: dict[str, Any],
        geom_obj: Any,
        *,
        is_publication: bool = False,
        as_axis: bool = False,
    ) -> Any:
        """
        Format a CATIA 3DEXPERIENCE ``AssemblyConstraints.Add`` geometry path string:

        - Publication: ``"<InstancePath>/<PublicationName>"``
        - Named feature (origin plane, GSD plane/line/extract): ``"<InstancePath>/<RepInstanceName>/<Name>"``
        - Transient B-Rep ``Reference`` (``Selection_RSur:...``): automatically promoted
          to a named ``HybridShapeAxisLine`` (when ``as_axis=True``) or ``HybridShapeExtract``
          inside ``Assembly_Mate_Refs`` so the CATIA constraint solver resolves and solves cleanly.

        Falls back to ``compose_link(comp, geom_obj)`` only when no name can be read.
        """
        inst_path = comp["path"]
        if is_publication:
            pub_name = _obj_name(geom_obj)
            if pub_name:
                return f"{inst_path}/{pub_name}"
            return self.compose_link(comp, geom_obj)

        geom_name = ""
        for attr in ("display_name", "DisplayName", "name", "Name"):
            try:
                val = getattr(geom_obj, attr, None)
                if isinstance(val, str) and val.strip():
                    geom_name = val.strip()
                    break
            except Exception:
                continue
        if not geom_name:
            raw = unwrap_com_arg(geom_obj)
            for attr in ("DisplayName", "Name"):
                try:
                    val = getattr(raw, attr, None)
                    if isinstance(val, str) and val.strip():
                        geom_name = val.strip()
                        break
                except Exception:
                    continue

        if geom_name.startswith(("Selection_", "RSur:", "REdge:", "WireREdge:", "FSur:", "FEdge:")):
            promoted = self._promote_brep_to_named_extract(comp, geom_obj, geom_name, as_axis=as_axis)
            if promoted:
                geom_name = promoted

        rep_inst = comp.get("rep_instance")
        rep_name = _obj_name(rep_inst) if rep_inst is not None else ""
        if geom_name and rep_name:
            return f"{inst_path}/{rep_name}/{geom_name}"
        if geom_name:
            return f"{inst_path}/{geom_name}"
        return self.compose_link(comp, geom_obj)

    def _resolve_mate_geom(
        self,
        inst_ref: Any,
        geom: Any,
        *,
        prefer_axis_for_cylinder: bool = True,
    ) -> tuple[dict[str, Any], Any, str]:
        """Resolve a mate geometry into ``(comp_dict, catia_geom_path_str, kind_hint)``."""
        from pycatia3dx.product_structure_client.vpm_publication import VPMPublication

        comp = self.resolve_instance(inst_ref)
        kind_hint = "plane"

        if isinstance(geom, dict):
            if "publication" in geom:
                pub = self.get_publication(str(geom["publication"]), comp)
                return comp, self._format_geom_path(comp, pub, is_publication=True), "plane"
            if "face" in geom and isinstance(geom["face"], dict):
                sel_kw = dict(geom["face"])
                face = self.find_face(comp, **sel_kw)
                if face is None:
                    raise LookupError(f"Face selector {sel_kw!r} matched no face on {comp['path']!r}.")
                kind_hint = (
                    "cylinder"
                    if str(sel_kw.get("surface_type", "")).lower() == "cylinder"
                    else self._classify_ref_kind(comp, face)
                )
                as_ax = prefer_axis_for_cylinder and kind_hint in ("cylinder", "circle")
                return comp, self._format_geom_path(comp, face, as_axis=as_ax), kind_hint
            if "edge" in geom and isinstance(geom["edge"], dict):
                sel_kw = dict(geom["edge"])
                edge = self.find_edge(comp, **sel_kw)
                if edge is None:
                    raise LookupError(f"Edge selector {sel_kw!r} matched no edge on {comp['path']!r}.")
                kind_hint = "line" if str(sel_kw.get("curve_type", "")).lower() == "line" else "circle"
                as_ax = prefer_axis_for_cylinder and kind_hint == "circle"
                return comp, self._format_geom_path(comp, edge, as_axis=as_ax), kind_hint
            # Direct face selector dict shorthand
            face = self.find_face(comp, **geom)
            if face is None:
                raise LookupError(f"Geometry selector {geom!r} matched nothing on {comp['path']!r}.")
            kind_hint = self._classify_ref_kind(comp, face)
            as_ax = prefer_axis_for_cylinder and kind_hint in ("cylinder", "circle")
            return comp, self._format_geom_path(comp, face, as_axis=as_ax), kind_hint

        if isinstance(geom, str):
            raw_s = geom.strip()
            low = raw_s.lower()
            part = comp.get("part")
            if low in ("xy", "yz", "zx", "xz", "plane_xy", "plane_yz", "plane_zx") and part is not None:
                oe = part.origin_elements
                pmap = {
                    "xy": oe.plane_xy, "plane_xy": oe.plane_xy,
                    "yz": oe.plane_yz, "plane_yz": oe.plane_yz,
                    "zx": oe.plane_zx, "xz": oe.plane_zx, "plane_zx": oe.plane_zx,
                }
                plane_obj = pmap[low]
                return comp, self._format_geom_path(comp, plane_obj), "plane"
            if "/" in raw_s:
                return comp, raw_s, "plane"
            pub = self.get_publication(raw_s, comp)
            return comp, self._format_geom_path(comp, pub, is_publication=True), "plane"

        if isinstance(geom, VPMPublication):
            return comp, self._format_geom_path(comp, geom, is_publication=True), "plane"

        kind_hint = self._classify_ref_kind(comp, geom)
        as_ax = prefer_axis_for_cylinder and kind_hint in ("cylinder", "circle")
        return comp, self._format_geom_path(comp, geom, as_axis=as_ax), kind_hint

    @staticmethod
    def _set_constraint_orientation(cst: Any, orientation: int | str | None) -> None:
        if orientation is None:
            return
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintOption

        if isinstance(orientation, str):
            key = orientation.strip().lower()
            opt_map = {
                "undefined": int(CatAssemblyConstraintOption.catOptionUndefinedOrientation),
                "same": int(CatAssemblyConstraintOption.catOptionSameOrientation),
                "opposite": int(CatAssemblyConstraintOption.catOptionOppositeOrientation),
            }
            if key not in opt_map:
                raise ValueError(
                    f"Unknown orientation {orientation!r}; use 'undefined', 'same', 'opposite', or a CatAssemblyConstraintOption int."
                )
            opt_val = opt_map[key]
        else:
            opt_val = int(orientation)
        cst.set_option(1, opt_val)

    @staticmethod
    def _set_constraint_value(cst: Any, value: float, attr_hint: str = "distance_mm") -> None:
        del attr_hint
        val = float(value)
        try:
            cst.set_value(1, val)
            return
        except Exception:
            pass
        param = cst.get_value_as_param(1)
        param.value = val

    def _create_connection(
        self,
        conn_type: int,
        impacted_paths: Sequence[str],
        *,
        name: str | None = None,
    ):
        conns = self.get_engineering_connections()
        conn = conns.add(int(conn_type), [str(p) for p in impacted_paths])
        if name:
            try:
                conn.name = str(name)
            except Exception:
                pass
        return conn

    def fix(self, instance_ref: int | str | Any, *, name: str | None = None) -> dict[str, Any]:
        """Ground (fix) an assembly component using ``CatEngConnectionType.catFix``."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        comp = self.resolve_instance(instance_ref)
        path = comp["path"]
        conn = self._create_connection(CatEngConnectionType.catFix, [path], name=name)
        ac_col = conn.assembly_constraints
        if _coll_count(ac_col) == 0:
            cst = ac_col.add(CatAssemblyConstraintType.catFixInstance, [path])
        else:
            cst = _coll_item(ac_col, 1)
        return {"type": "fix", "connection": conn, "constraint": cst, "components": [path]}

    def rigid(
        self,
        instance1: int | str | Any,
        instance2: int | str | Any,
        *,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Rigidly lock two components together using ``CatEngConnectionType.catRigid``."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1 = self.resolve_instance(instance1)
        c2 = self.resolve_instance(instance2)
        p1, p2 = c1["path"], c2["path"]
        conn = self._create_connection(CatEngConnectionType.catRigid, [p1, p2], name=name)
        ac_col = conn.assembly_constraints
        if _coll_count(ac_col) == 0:
            cst = ac_col.add(CatAssemblyConstraintType.catFixInstanceInstance, [p1, p2])
        else:
            cst = _coll_item(ac_col, 1)
        return {"type": "rigid", "connection": conn, "constraint": cst, "components": [p1, p2]}

    def coincidence(
        self,
        inst1: int | str | Any,
        geom1: Any,
        inst2: int | str | Any,
        geom2: Any,
        *,
        orientation: int | str | None = None,
        connection_type: int | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        """
        Create a coincidence mate (line-line, plane-plane, or line-plane) between two geometries.

        Defaults to ``CatEngConnectionType.catUserDefined`` so stacking multiple
        mates never triggers CATIA's ``Inconsistent type`` Update Report popup.
        """
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, link1, k1 = self._resolve_mate_geom(inst1, geom1)
        c2, link2, k2 = self._resolve_mate_geom(inst2, geom2)
        p1, p2 = c1["path"], c2["path"]

        is_axis1 = k1 in ("line", "cylinder", "circle")
        is_axis2 = k2 in ("line", "cylinder", "circle")
        if is_axis1 and is_axis2:
            cst_type = CatAssemblyConstraintType.catCoincidenceLineLine
        elif is_axis1 or is_axis2:
            cst_type = CatAssemblyConstraintType.catCoincidenceLinePlane
        else:
            cst_type = CatAssemblyConstraintType.catCoincidencePlanePlane

        conn_type = int(connection_type) if connection_type is not None else int(CatEngConnectionType.catUserDefined)
        conn = self._create_connection(conn_type, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(cst_type, [link1, link2])
        self._set_constraint_orientation(cst, orientation)
        return {"type": "coincidence", "connection": conn, "constraint": cst, "components": [p1, p2]}

    def contact(
        self,
        inst1: int | str | Any,
        geom1: Any,
        inst2: int | str | Any,
        geom2: Any,
        *,
        orientation: int | str | None = None,
        connection_type: int | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        """
        Create a surface contact mate (plane-plane, cylinder-cylinder, or plane-cylinder).

        Defaults to ``CatEngConnectionType.catUserDefined`` to avoid CATIA's
        ``Inconsistent type`` Update Report popup when combining multiple mates.
        """
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, link1, k1 = self._resolve_mate_geom(inst1, geom1, prefer_axis_for_cylinder=False)
        c2, link2, k2 = self._resolve_mate_geom(inst2, geom2, prefer_axis_for_cylinder=False)
        p1, p2 = c1["path"], c2["path"]

        if k1 == "cylinder" and k2 == "cylinder":
            cst_type = CatAssemblyConstraintType.catContactCylinderCylinder
        elif (k1 == "cylinder" and k2 == "plane") or (k1 == "plane" and k2 == "cylinder"):
            cst_type = CatAssemblyConstraintType.catContactPlaneCylinder
        else:
            cst_type = CatAssemblyConstraintType.catContactPlanePlane

        conn_type = int(connection_type) if connection_type is not None else int(CatEngConnectionType.catUserDefined)
        conn = self._create_connection(conn_type, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(cst_type, [link1, link2])
        self._set_constraint_orientation(cst, orientation)
        return {"type": "contact", "connection": conn, "constraint": cst, "components": [p1, p2]}

    def offset(
        self,
        inst1: int | str | Any,
        geom1: Any,
        inst2: int | str | Any,
        geom2: Any,
        *,
        distance_mm: float = 0.0,
        orientation: int | str | None = None,
        connection_type: int | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a distance (offset) mate in millimeters (plane-plane, line-line, or line-plane)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, link1, k1 = self._resolve_mate_geom(inst1, geom1)
        c2, link2, k2 = self._resolve_mate_geom(inst2, geom2)
        p1, p2 = c1["path"], c2["path"]

        is_axis1 = k1 in ("line", "cylinder")
        is_axis2 = k2 in ("line", "cylinder")
        if is_axis1 and is_axis2:
            cst_type = CatAssemblyConstraintType.catDistanceLineLine
        elif is_axis1 or is_axis2:
            cst_type = CatAssemblyConstraintType.catDistanceLinePlane
        else:
            cst_type = CatAssemblyConstraintType.catDistancePlanePlane

        conn_type = int(connection_type) if connection_type is not None else int(CatEngConnectionType.catUserDefined)
        conn = self._create_connection(conn_type, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(cst_type, [link1, link2])
        self._set_constraint_value(cst, distance_mm, attr_hint="distance_mm")
        self._set_constraint_orientation(cst, orientation)
        return {
            "type": "offset",
            "distance_mm": float(distance_mm),
            "connection": conn,
            "constraint": cst,
            "components": [p1, p2],
        }

    def angle(
        self,
        inst1: int | str | Any,
        geom1: Any,
        inst2: int | str | Any,
        geom2: Any,
        *,
        angle_deg: float = 0.0,
        orientation: int | str | None = None,
        connection_type: int | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create an angular mate in degrees (plane-plane, line-line, or line-plane)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, link1, k1 = self._resolve_mate_geom(inst1, geom1)
        c2, link2, k2 = self._resolve_mate_geom(inst2, geom2)
        p1, p2 = c1["path"], c2["path"]

        is_axis1 = k1 in ("line", "cylinder")
        is_axis2 = k2 in ("line", "cylinder")
        if is_axis1 and is_axis2:
            cst_type = CatAssemblyConstraintType.catAngleLineLine
        elif is_axis1 or is_axis2:
            cst_type = CatAssemblyConstraintType.catAngleLinePlane
        else:
            cst_type = CatAssemblyConstraintType.catAnglePlanePlane

        conn_type = int(connection_type) if connection_type is not None else int(CatEngConnectionType.catUserDefined)
        conn = self._create_connection(conn_type, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(cst_type, [link1, link2])
        self._set_constraint_value(cst, angle_deg, attr_hint="angle_deg")
        self._set_constraint_orientation(cst, orientation)
        return {
            "type": "angle",
            "angle_deg": float(angle_deg),
            "connection": conn,
            "constraint": cst,
            "components": [p1, p2],
        }

    def parallelism(
        self,
        inst1: int | str | Any,
        geom1: Any,
        inst2: int | str | Any,
        geom2: Any,
        *,
        orientation: int | str | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a parallelism mate (plane-plane, line-line, or line-plane)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, link1, k1 = self._resolve_mate_geom(inst1, geom1)
        c2, link2, k2 = self._resolve_mate_geom(inst2, geom2)
        p1, p2 = c1["path"], c2["path"]

        is_axis1 = k1 in ("line", "cylinder")
        is_axis2 = k2 in ("line", "cylinder")
        if is_axis1 and is_axis2:
            cst_type = CatAssemblyConstraintType.catParallelismLineLine
        elif is_axis1 or is_axis2:
            cst_type = CatAssemblyConstraintType.catParallelismLinePlane
        else:
            cst_type = CatAssemblyConstraintType.catParallelismPlanePlane

        conn = self._create_connection(CatEngConnectionType.catUserDefined, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(cst_type, [link1, link2])
        self._set_constraint_orientation(cst, orientation)
        return {"type": "parallelism", "connection": conn, "constraint": cst, "components": [p1, p2]}

    def perpendicularity(
        self,
        inst1: int | str | Any,
        geom1: Any,
        inst2: int | str | Any,
        geom2: Any,
        *,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a perpendicularity mate (plane-plane, line-line, or line-plane)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, link1, k1 = self._resolve_mate_geom(inst1, geom1)
        c2, link2, k2 = self._resolve_mate_geom(inst2, geom2)
        p1, p2 = c1["path"], c2["path"]

        is_axis1 = k1 in ("line", "cylinder")
        is_axis2 = k2 in ("line", "cylinder")
        if is_axis1 and is_axis2:
            cst_type = CatAssemblyConstraintType.catPerpendicularityLineLine
        elif is_axis1 or is_axis2:
            cst_type = CatAssemblyConstraintType.catPerpendicularityLinePlane
        else:
            cst_type = CatAssemblyConstraintType.catPerpendicularityPlanePlane

        conn = self._create_connection(CatEngConnectionType.catUserDefined, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(cst_type, [link1, link2])
        return {"type": "perpendicularity", "connection": conn, "constraint": cst, "components": [p1, p2]}

    def symmetry(
        self,
        inst1: int | str | Any,
        geom1: Any,
        inst2: int | str | Any,
        geom2: Any,
        plane_inst: int | str | Any,
        plane_geom: Any,
        *,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a symmetry constraint between two planes/axes about a reference symmetry plane."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, link1, k1 = self._resolve_mate_geom(inst1, geom1)
        c2, link2, k2 = self._resolve_mate_geom(inst2, geom2)
        cp, link_p, _ = self._resolve_mate_geom(plane_inst, plane_geom)
        p1, p2, pp = c1["path"], c2["path"], cp["path"]

        impacteds: list[str] = []
        for p in (p1, p2, pp):
            if p not in impacteds:
                impacteds.append(p)

        is_axis = k1 in ("line", "cylinder") and k2 in ("line", "cylinder")
        cst_type = (
            CatAssemblyConstraintType.catSymmetryLineLinePlane
            if is_axis
            else CatAssemblyConstraintType.catSymmetryPlanePlanePlane
        )
        conn = self._create_connection(CatEngConnectionType.catSymmetry, impacteds, name=name)
        cst = conn.assembly_constraints.add(cst_type, [link1, link2, link_p])
        return {"type": "symmetry", "connection": conn, "constraint": cst, "components": impacteds}

    def revolute(
        self,
        inst1: int | str | Any,
        axis1: Any,
        face1: Any,
        inst2: int | str | Any,
        axis2: Any,
        face2: Any,
        *,
        orientation: int | str | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a revolute joint (coincident axes + planar contact)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, l_axis1, _ = self._resolve_mate_geom(inst1, axis1, prefer_axis_for_cylinder=True)
        _, l_face1, _ = self._resolve_mate_geom(c1, face1, prefer_axis_for_cylinder=False)
        c2, l_axis2, _ = self._resolve_mate_geom(inst2, axis2, prefer_axis_for_cylinder=True)
        _, l_face2, _ = self._resolve_mate_geom(c2, face2, prefer_axis_for_cylinder=False)
        p1, p2 = c1["path"], c2["path"]

        conn = self._create_connection(CatEngConnectionType.catRevolute, [p1, p2], name=name)
        cst_ax = conn.assembly_constraints.add(CatAssemblyConstraintType.catCoincidenceLineLine, [l_axis1, l_axis2])
        cst_fc = conn.assembly_constraints.add(CatAssemblyConstraintType.catContactPlanePlane, [l_face1, l_face2])
        self._set_constraint_orientation(cst_fc, orientation)
        return {
            "type": "revolute",
            "connection": conn,
            "constraints": [cst_ax, cst_fc],
            "components": [p1, p2],
        }

    def cylindrical(
        self,
        inst1: int | str | Any,
        axis1: Any,
        inst2: int | str | Any,
        axis2: Any,
        *,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a cylindrical joint (coincident axes)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, l_axis1, _ = self._resolve_mate_geom(inst1, axis1)
        c2, l_axis2, _ = self._resolve_mate_geom(inst2, axis2)
        p1, p2 = c1["path"], c2["path"]

        conn = self._create_connection(CatEngConnectionType.catCylindrical, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(CatAssemblyConstraintType.catCoincidenceLineLine, [l_axis1, l_axis2])
        return {
            "type": "cylindrical",
            "connection": conn,
            "constraints": [cst],
            "components": [p1, p2],
        }

    def prismatic(
        self,
        inst1: int | str | Any,
        dir1: Any,
        face1: Any,
        inst2: int | str | Any,
        dir2: Any,
        face2: Any,
        *,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a prismatic (sliding) joint (coincident lines + planar contact)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, l_dir1, _ = self._resolve_mate_geom(inst1, dir1)
        _, l_face1, _ = self._resolve_mate_geom(c1, face1)
        c2, l_dir2, _ = self._resolve_mate_geom(inst2, dir2)
        _, l_face2, _ = self._resolve_mate_geom(c2, face2)
        p1, p2 = c1["path"], c2["path"]

        conn = self._create_connection(CatEngConnectionType.catPrismatic, [p1, p2], name=name)
        cst_dir = conn.assembly_constraints.add(CatAssemblyConstraintType.catCoincidenceLineLine, [l_dir1, l_dir2])
        cst_fc = conn.assembly_constraints.add(CatAssemblyConstraintType.catContactPlanePlane, [l_face1, l_face2])
        return {
            "type": "prismatic",
            "connection": conn,
            "constraints": [cst_dir, cst_fc],
            "components": [p1, p2],
        }

    def planar_joint(
        self,
        inst1: int | str | Any,
        face1: Any,
        inst2: int | str | Any,
        face2: Any,
        *,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a 3-DOF planar kinematic joint (``CatEngConnectionType.catPlanar``)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, l_face1, _ = self._resolve_mate_geom(inst1, face1)
        c2, l_face2, _ = self._resolve_mate_geom(inst2, face2)
        p1, p2 = c1["path"], c2["path"]

        conn = self._create_connection(CatEngConnectionType.catPlanar, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(CatAssemblyConstraintType.catCoincidencePlanePlane, [l_face1, l_face2])
        return {"type": "planar_joint", "connection": conn, "constraints": [cst], "components": [p1, p2]}

    def spherical(
        self,
        inst1: int | str | Any,
        point1: Any,
        inst2: int | str | Any,
        point2: Any,
        *,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a 3-DOF spherical (ball) joint (``CatEngConnectionType.catSpherical``)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, l_pt1, _ = self._resolve_mate_geom(inst1, point1)
        c2, l_pt2, _ = self._resolve_mate_geom(inst2, point2)
        p1, p2 = c1["path"], c2["path"]

        conn = self._create_connection(CatEngConnectionType.catSpherical, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(CatAssemblyConstraintType.catCoincidencePointPoint, [l_pt1, l_pt2])
        return {"type": "spherical", "connection": conn, "constraints": [cst], "components": [p1, p2]}

    def universal(
        self,
        inst1: int | str | Any,
        axis1: Any,
        inst2: int | str | Any,
        axis2: Any,
        *,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Create a universal joint (``CatEngConnectionType.catUniversal``)."""
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        c1, l_ax1, _ = self._resolve_mate_geom(inst1, axis1)
        c2, l_ax2, _ = self._resolve_mate_geom(inst2, axis2)
        p1, p2 = c1["path"], c2["path"]

        conn = self._create_connection(CatEngConnectionType.catUniversal, [p1, p2], name=name)
        cst = conn.assembly_constraints.add(CatAssemblyConstraintType.catPerpendicularityLineLine, [l_ax1, l_ax2])
        return {"type": "universal", "connection": conn, "constraints": [cst], "components": [p1, p2]}

    def set_connection_activity(
        self,
        connection_ref: int | str | Any,
        active: bool = True,
        *,
        parent_ref: Any | None = None,
    ) -> bool:
        """Activate (unsuppress) or deactivate (suppress) an Engineering Connection."""
        conns = self.get_engineering_connections(parent_ref)
        if isinstance(connection_ref, (int, str)):
            conn = conns.item(connection_ref)
        else:
            conn = connection_ref
        conn.activity = bool(active)
        return bool(conn.activity)

    # ------------------------------------------------------------------
    # Visibility, Appearance, Distance Measurement, Inertia & Explode View
    # ------------------------------------------------------------------
    def _set_instance_show(self, instance_ref: int | str | Any, show_mode: int) -> None:
        comp = self.resolve_instance(instance_ref)
        target = comp.get("occurrence") or comp["instance"]
        sel = self.editor.selection
        sel.clear()
        try:
            sel.add(target)
            sel.vis_properties.set_show(int(show_mode))
        finally:
            try:
                sel.clear()
            except Exception:
                pass

    def hide_instance(self, instance_ref: int | str | Any) -> None:
        """Hide an assembly component (``NoShow``)."""
        self._set_instance_show(instance_ref, 1)

    def show_instance(self, instance_ref: int | str | Any) -> None:
        """Show a hidden assembly component (``Show``)."""
        self._set_instance_show(instance_ref, 0)

    def set_instance_color(
        self,
        instance_ref: int | str | Any,
        r: int,
        g: int,
        b: int,
        *,
        opacity: int | None = None,
    ) -> None:
        """Apply an RGB display color (0–255) and optional opacity (0–255) to a component."""
        comp = self.resolve_instance(instance_ref)
        target = comp.get("occurrence") or comp["instance"]
        sel = self.editor.selection
        sel.clear()
        try:
            sel.add(target)
            vp = sel.vis_properties
            vp.set_real_color(int(r), int(g), int(b), 1)
            if opacity is not None:
                vp.set_real_opacity(int(opacity), 1)
        finally:
            try:
                sel.clear()
            except Exception:
                pass

    def measure_distance_between(
        self,
        inst1: int | str | Any,
        inst2: int | str | Any,
    ) -> dict[str, Any]:
        """Compute minimum 3D distance (mm) between two assembly components via ``MeasureService``."""
        c1 = self.resolve_instance(inst1)
        c2 = self.resolve_instance(inst2)
        t1 = c1.get("occurrence") or c1["instance"]
        t2 = c2.get("occurrence") or c2["instance"]
        msvc = self.editor.get_service("MeasureService")
        mb = msvc.get_measure_between((Reference(unwrap_com_arg(t1)),), (Reference(unwrap_com_arg(t2)),))
        mb.compute()
        dist = float(mb.get_distance())
        p1 = None
        p2 = None
        try:
            p1 = mb.get_first_point_coordinates()
            p2 = mb.get_second_point_coordinates()
        except Exception:
            pass
        return {
            "first": c1["path"],
            "second": c2["path"],
            "distance_mm": dist,
            "point1_mm": p1,
            "point2_mm": p2,
            "points": (p1, p2) if (p1 is not None and p2 is not None) else None,
        }

    def get_mass_properties(self, instance_ref: int | str | Any | None = None) -> dict[str, Any]:
        """
        Return mass (kg), center of gravity (m), inertia matrix, and 3D bounding
        box for a component (or the whole root assembly when ``instance_ref=None``).
        """
        if instance_ref is None:
            target = self.root_occurrence
            label = _obj_name(self.root_reference)
        else:
            comp = self.resolve_instance(instance_ref)
            target = comp.get("occurrence") or comp["instance"]
            label = comp["path"]

        inert_svc = self.editor.get_service("InertiaService")
        ie = inert_svc.get_inertia_element(target)
        out: dict[str, Any] = {
            "target": label,
            "mass_kg": float(ie.get_mass()),
            "cog_m": ie.get_cog_position(),
            "inertia_matrix": ie.get_inertia_matrix(),
        }
        try:
            box_svc = self.editor.get_service("InertiaBoxService")
            ibe = box_svc.get_inertia_box_element(target)
            out["bounding_box_m"] = ibe.get_bounding_box()
        except Exception:
            out["bounding_box_m"] = None
        return out

    def snapshot_positions(self) -> dict[str, tuple[float, ...]]:
        """Capture current 12-float relative transforms for all top-level instances."""
        snap: dict[str, tuple[float, ...]] = {}
        for comp in self.list_instances(recursive=False):
            try:
                snap[comp["path"]] = self.get_instance_position(comp, absolute=False)["matrix_12"]
            except Exception:
                continue
        return snap

    def restore_positions(self, snapshot: dict[str, Sequence[float]]) -> None:
        """Restore component positions previously captured with :meth:`snapshot_positions`."""
        for path, mat in snapshot.items():
            self.set_instance_position(path, matrix_12=mat, absolute=False)

    def explode_assembly(self, factor: float = 1.5) -> dict[str, tuple[float, ...]]:
        """
        Radially explode top-level assembly instances outward from their centroid by
        ``factor`` (e.g. ``1.5`` moves components 50% farther apart) and return the
        original positions snapshot so :meth:`restore_positions` can collapse it back.
        """
        snap = self.snapshot_positions()
        if len(snap) < 2:
            return snap
        origins = {p: (m[9], m[10], m[11]) for p, m in snap.items()}
        cx = sum(o[0] for o in origins.values()) / len(origins)
        cy = sum(o[1] for o in origins.values()) / len(origins)
        cz = sum(o[2] for o in origins.values()) / len(origins)
        scale = float(factor)
        for p, mat in snap.items():
            ox, oy, oz = origins[p]
            nx = cx + (ox - cx) * scale
            ny = cy + (oy - cy) * scale
            nz = cz + (oz - cz) * scale
            new_mat = (*mat[:9], nx, ny, nz)
            self.set_instance_position(p, matrix_12=new_mat, absolute=False)
        return snap

    # ------------------------------------------------------------------
    # Automated Interference / Clash / Clearance Analysis
    # ------------------------------------------------------------------
    def check_interference(
        self,
        *,
        mode: str = "clash",
        clearance_mm: float = 0.0,
        group1: Sequence[Any] | None = None,
        group2: Sequence[Any] | None = None,
        compute_quantifier: bool = True,
        close_simulation_window: bool = True,
    ) -> dict[str, Any]:
        """
        Run automated clash / contact / clearance detection using
        ``plm_interference.InterferenceServices``.

        ``mode``: ``"clash"``, ``"clash_no_contact"``, or ``"clearance"``.
        ``clearance_mm`` is converted to meters before setting ``sim.clearance_value``.
        """
        from pycatia3dx.plm_interference.enums import (
            CatInterferenceComputeQuantifier,
            CatInterferenceGroupComputationType2,
            CatInterferenceResultType,
            CatInterferenceSpecificationType,
        )

        mode_key = mode.strip().lower()
        mode_map = {
            "clash": CatInterferenceSpecificationType.catInterferenceSpecificationTypeClash,
            "clash_no_contact": CatInterferenceSpecificationType.catInterferenceSpecificationTypeClashWithoutContact,
            "clearance": CatInterferenceSpecificationType.catInterferenceSpecificationTypeClearance,
        }
        if mode_key not in mode_map:
            raise ValueError(f"Unknown interference mode {mode!r}; use 'clash', 'clash_no_contact', or 'clearance'.")

        if group1 and group2:
            grp_type = CatInterferenceGroupComputationType2.catInterferenceGroupComputationTypeGroupAgainstGroup
        elif group1:
            grp_type = CatInterferenceGroupComputationType2.catInterferenceGroupComputationTypeAllAgainstAllInGroup
        else:
            grp_type = CatInterferenceGroupComputationType2.catInterferenceGroupComputationTypeAllAgainstAllInContext

        itf_svc = self.editor.get_service("InterferenceServices")
        prev_win = None
        prev_win_names: set[str] = set()
        try:
            prev_win = self.application.active_window
            wins = self.application.windows
            for wi in range(1, _coll_count(wins) + 1):
                prev_win_names.add(_obj_name(_coll_item(wins, wi)))
        except Exception:
            pass

        try:
            sim = itf_svc.create_interference_simulation2(self.root_reference, grp_type)
            sim.interference_specification_type = int(mode_map[mode_key])
            if mode_key == "clearance" or clearance_mm:
                sim.clearance_value = float(clearance_mm) / 1000.0

            if compute_quantifier:
                q_mode = (
                    CatInterferenceComputeQuantifier.catInterferenceComputeQuantifierMinimumDistance
                    if mode_key == "clearance"
                    else CatInterferenceComputeQuantifier.catInterferenceComputeQuantifierPenetrationVector
                )
                try:
                    sim.add_compute_quantifier(int(q_mode))
                except Exception:
                    pass

            def _populate_group(grp_obj: Any, items: Sequence[Any]) -> None:
                for item in items:
                    comp = self.resolve_instance(item)
                    prod = comp.get("occurrence") or comp["instance"]
                    try:
                        grp_obj.add2(prod)
                    except Exception:
                        grp_obj.add(prod)

            if group1:
                g1 = sim.get_group_objects(1)
                _populate_group(g1, group1)
                if group2:
                    g2 = sim.get_group_objects(2)
                    _populate_group(g2, group2)

            sim.execute()

            results_coll = sim.interference_results
            items_out: list[dict[str, Any]] = []
            counts = {"clash": 0, "contact": 0, "clearance": 0, "no_interference": 0, "other": 0}

            for idx in range(1, _coll_count(results_coll) + 1):
                res = _coll_item(results_coll, idx)
                r_type = int(getattr(res, "type", CatInterferenceResultType.catInterferenceResultTypeUndefined))
                if r_type == CatInterferenceResultType.catInterferenceResultTypeClash:
                    label = "clash"
                    counts["clash"] += 1
                elif r_type == CatInterferenceResultType.catInterferenceResultTypeContact:
                    label = "contact"
                    counts["contact"] += 1
                elif r_type == CatInterferenceResultType.catInterferenceResultTypeClearance:
                    label = "clearance"
                    counts["clearance"] += 1
                elif r_type == CatInterferenceResultType.catInterferenceResultTypeNoInterference:
                    label = "no_interference"
                    counts["no_interference"] += 1
                else:
                    label = "other"
                    counts["other"] += 1

                geom = None
                try:
                    geom = res.get_geometrical_values()
                except Exception:
                    geom = None

                vol_info = None
                try:
                    vol_info = res.get_intersection_volume()
                except Exception:
                    vol_info = None

                items_out.append(
                    {
                        "index": idx,
                        "type_code": r_type,
                        "type": label,
                        "first_product": _obj_name(getattr(res, "first_product", None)),
                        "second_product": _obj_name(getattr(res, "second_product", None)),
                        "geometrical_values": geom,
                        "intersection_volume": vol_info,
                    }
                )

            return {
                "mode": mode_key,
                "clearance_mm": float(clearance_mm),
                "total": len(items_out),
                "clash_count": counts["clash"],
                "contact_count": counts["contact"],
                "clearance_count": counts["clearance"],
                "no_interference_count": counts["no_interference"],
                "has_clashes": counts["clash"] > 0,
                "results": items_out,
            }
        finally:
            if close_simulation_window:
                try:
                    wins = self.application.windows
                    for wi in range(_coll_count(wins), 0, -1):
                        w = _coll_item(wins, wi)
                        wn = _obj_name(w)
                        if wn and wn not in prev_win_names and (prev_win is None or wn != _obj_name(prev_win)):
                            try:
                                w.close()
                            except Exception:
                                pass
                except Exception:
                    pass
            if prev_win is not None:
                try:
                    prev_win.activate()
                except Exception:
                    pass

    check_clashes = check_interference

    # ------------------------------------------------------------------
    # Dynamic Sectioning (opns_section)
    # ------------------------------------------------------------------
    def create_section(
        self,
        *,
        section_type: str = "plane",
        origin: Sequence[float] = (0.0, 0.0, 0.0),
        rx_deg: float = 0.0,
        ry_deg: float = 0.0,
        rz_deg: float = 0.0,
        width: float | None = None,
        height: float | None = None,
        thickness: float | None = None,
        clipping: bool = True,
    ):
        """Create and position a dynamic section plane/slice/box via ``SectionService``."""
        from pycatia3dx.opns_section.enums import CatSectionType

        type_map = {
            "plane": CatSectionType.catSectionTypePlane,
            "slice": CatSectionType.catSectionTypeSlice,
            "box": CatSectionType.catSectionTypeBox,
        }
        key = section_type.strip().lower()
        if key not in type_map:
            raise ValueError(f"Unknown section_type {section_type!r}; use 'plane', 'slice', or 'box'.")

        sec_svc = self.editor.get_service("SectionService")
        try:
            sec = sec_svc.add()
        except Exception as exc:
            raise RuntimeError(
                "SectionService.Add() failed. In CATIA 3DEXPERIENCE, dynamic sections via "
                "SectionService require an active Design Review / Validation / Markup editor "
                "rather than a plain Physical Product editor."
            ) from exc
        sec.type = int(type_map[key])

        mat = build_transform_matrix(origin[0], origin[1], origin[2], rx_deg, ry_deg, rz_deg)
        sec.set_position(mat)

        if width is not None:
            sec.width = float(width)
        if height is not None:
            sec.height = float(height)
        if thickness is not None:
            sec.thickness = float(thickness)
        sec.scene_render = 1 if clipping else 0
        return sec

    def list_sections(self) -> list[Any]:
        """Return all active sections from ``SectionService``."""
        sec_svc = self.editor.get_service("SectionService")
        return _unwrap_list(sec_svc)

    # ------------------------------------------------------------------
    # Recursive BOM Extraction & CSV / JSON Export
    # ------------------------------------------------------------------
    def extract_bom(
        self,
        *,
        include_positions: bool = False,
        max_depth: int = 10,
    ) -> dict[str, Any]:
        """
        Extract a recursive Bill of Materials (BOM) containing both the
        hierarchical tree entries and a rolled-up part quantity summary.
        """
        entries = self.list_instances(recursive=True, max_depth=max_depth)
        items: list[dict[str, Any]] = []
        rollup_map: dict[tuple[str, str, str], dict[str, Any]] = {}

        for entry in entries:
            row: dict[str, Any] = {
                "index": entry["index"],
                "level": entry["level"],
                "path": entry["path"],
                "name": entry["name"],
                "part_number": entry["part_number"],
                "title": entry["title"],
                "revision": entry["revision"],
                "kind": entry["kind"],
                "has_3d_shape": entry["has_3d_shape"],
            }
            if include_positions:
                try:
                    row["position"] = self.get_instance_position(entry)
                except Exception:
                    row["position"] = None
            items.append(row)

            key = (entry["part_number"] or entry["name"], entry["title"], entry["revision"])
            if key not in rollup_map:
                rollup_map[key] = {
                    "part_number": key[0],
                    "title": key[1],
                    "revision": key[2],
                    "kind": entry["kind"],
                    "quantity": 0,
                    "paths": [],
                }
            rollup_map[key]["quantity"] += 1
            rollup_map[key]["paths"].append(entry["path"])

        root_ref = self.root_reference
        root_name = _plm_attr(root_ref, "V_Name", "PLM_ExternalID", default=_obj_name(root_ref))
        return {
            "root_name": root_name,
            "total_occurrences": len(items),
            "unique_parts": len(rollup_map),
            "items": items,
            "rollup": list(rollup_map.values()),
        }

    def export_bom_csv(
        self,
        output_path: str | Path,
        *,
        rollup: bool = True,
        include_positions: bool = False,
    ) -> Path:
        """Export the assembly BOM (rolled-up quantities or tree view) to CSV."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        bom = self.extract_bom(include_positions=include_positions)

        with out.open("w", newline="", encoding="utf-8") as fh:
            if rollup:
                fields = ["part_number", "title", "revision", "kind", "quantity", "paths"]
                writer = csv.DictWriter(fh, fieldnames=fields)
                writer.writeheader()
                for row in bom["rollup"]:
                    writer.writerow({**row, "paths": "; ".join(row["paths"])})
            else:
                fields = ["index", "level", "path", "name", "part_number", "title", "revision", "kind"]
                if include_positions:
                    fields += ["tx", "ty", "tz", "rx_deg", "ry_deg", "rz_deg"]
                writer = csv.DictWriter(fh, fieldnames=fields)
                writer.writeheader()
                for row in bom["items"]:
                    csv_row = {k: row[k] for k in fields if k in row}
                    if include_positions:
                        pos = row.get("position") or {}
                        for pk in ("tx", "ty", "tz", "rx_deg", "ry_deg", "rz_deg"):
                            csv_row[pk] = pos.get(pk, "")
                    writer.writerow(csv_row)
        return out

    def export_bom_json(
        self,
        output_path: str | Path,
        *,
        include_positions: bool = False,
    ) -> Path:
        """Export the full hierarchical + rolled-up assembly BOM to JSON."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        bom = self.extract_bom(include_positions=include_positions)
        out.write_text(json.dumps(bom, indent=2, ensure_ascii=False), encoding="utf-8")
        return out


# Convenience alias matching reference assembly_export.py naming
AssemblyManager = AssemblyAutomation
