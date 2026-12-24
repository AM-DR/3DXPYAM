# -*- coding: utf-8 -*-
"""
3DXPYAM Complete Part Example — Revolved Pulley (Shaft + Groove + Formula)

Models a stepped flanged pulley with a peripheral rim groove using pure
revolved Part Design features, explicit construction center lines, native
sketch axis projection, a Knowledgeware formula,
and automatic metrology self-verification:

    Dimensions (mm):
        - Flange outer radius : 40.0  (Ø80 mm), height = 12.0
        - Hub outer radius    : 22.0  (Ø44 mm), height = 28.0 (total Z = 40.0)
        - Central bore radius : 10.0  (Ø20 mm), full height
        - Rim groove          : depth = 6.0 (inner R = 34.0), width = 6.0
                                centered axially on flange (Z = 3.0 -> 9.0)

    Exact analytical volume: 81,957.87 mm³ (81.96 cm³)

Requirements:
    - 3DEXPERIENCE CATIA running (any UI language: English, French, German, ...).
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from pycatia3dx import (
    CatConstraintMode,
    CatConstraintType,
    ThreeDExperience,
    add_formula,
    measure_body,
    param_name_for_relation,
)
from pycatia3dx.mode.reference import Reference

# ---------------------------------------------------------------------------
# Engineering Drawing Dimensions (mm)
# ---------------------------------------------------------------------------
FLANGE_OUTER_R = 40.0
FLANGE_HEIGHT = 12.0
HUB_OUTER_R = 22.0
HUB_HEIGHT = 28.0
BORE_R = 10.0
GROOVE_DEPTH = 6.0
GROOVE_WIDTH = 6.0

_PLANE_XY_DEFAULT = (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
_PLANE_ZX_DEFAULT = (0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0)


def analytical_volume_mm3() -> float:
    """Return the exact analytical volume (mm³) of the revolved pulley."""
    v_flange = math.pi * (FLANGE_OUTER_R ** 2 - BORE_R ** 2) * FLANGE_HEIGHT
    v_hub = math.pi * (HUB_OUTER_R ** 2 - BORE_R ** 2) * HUB_HEIGHT
    groove_inner_r = FLANGE_OUTER_R - GROOVE_DEPTH
    v_groove = math.pi * (FLANGE_OUTER_R ** 2 - groove_inner_r ** 2) * GROOVE_WIDTH
    return v_flange + v_hub - v_groove


def _read_sketch_axis(sk, default_axis: tuple[float, ...]) -> tuple[float, ...]:
    """Read native sketch axis coordinates, falling back to a right-handed basis."""
    try:
        data = sk.get_absolute_axis_data()
        if data and len(data) >= 9:
            return tuple(float(v) for v in data[:9])
    except Exception:
        pass
    return default_axis


def _project_3d_to_uv(axis_data: tuple[float, ...], x: float, y: float, z: float) -> tuple[float, float]:
    """Project a 3D point onto a sketch's local (u, v) basis via dot products."""
    ox, oy, oz, hx, hy, hz, vx, vy, vz = axis_data[:9]
    dx, dy, dz = x - ox, y - oy, z - oz
    return (dx * hx + dy * hy + dz * hz, dx * vx + dy * vy + dz * vz)


def _sketch_horizontal_vertical_axes(sk):
    ax = sk.absolute_axis
    return ax.horizontal_reference, ax.vertical_reference, ax.origin


def _add_distance_cst(csts, ref_a, ref_b, value: float, ctype=CatConstraintType.catCstTypeDistance):
    cst = csts.add_bi_elt_cst(ctype, ref_a, ref_b)
    cst.mode = CatConstraintMode.catCstModeDrivingDimension
    cst.dimension.value = float(value)
    return cst


def build_revolved_pulley(name: str = "Revolved_Pulley_3DXPYAM"):
    """Build the parametric revolved pulley (Shaft + Groove + Formula) in CATIA."""
    dx = ThreeDExperience()
    editor, part = dx.open_part_in_physical_product(reuse_empty=True, name=name)

    body = part.main_body
    sf = part.shape_factory
    ref = part.create_reference_from_object
    ref_zx = Reference(part.origin_elements.plane_zx.com_object)

    part.in_work_object = body

    total_height = FLANGE_HEIGHT + HUB_HEIGHT
    groove_inner_r = FLANGE_OUTER_R - GROOVE_DEPTH
    groove_outer_r = FLANGE_OUTER_R + 2.0
    groove_z_min = 0.5 * (FLANGE_HEIGHT - GROOVE_WIDTH)
    groove_z_max = groove_z_min + GROOVE_WIDTH

    # =========================================================================
    # 1. STEPPED PULLEY SHAFT (PlaneZX, 360° around Z axis)
    #    Closed 6-vertex half-section in (X=R, Z):
    #      (10,0) -> (40,0) -> (40,12) -> (22,12) -> (22,40) -> (10,40)
    # =========================================================================
    sk_shaft = body.sketches.add(ref_zx)
    sk_shaft.name = "Sketch_Pulley_Profile"
    ax_data = _read_sketch_axis(sk_shaft, _PLANE_ZX_DEFAULT)
    hx, hz = ax_data[3], ax_data[5]
    h_is_z = abs(hz) > abs(hx)

    profile_3d = [
        (BORE_R, 0.0, 0.0),
        (FLANGE_OUTER_R, 0.0, 0.0),
        (FLANGE_OUTER_R, 0.0, FLANGE_HEIGHT),
        (HUB_OUTER_R, 0.0, FLANGE_HEIGHT),
        (HUB_OUTER_R, 0.0, total_height),
        (BORE_R, 0.0, total_height),
    ]
    profile_uv = [_project_3d_to_uv(ax_data, *pt) for pt in profile_3d]
    ax0_uv = _project_3d_to_uv(ax_data, 0.0, 0.0, 0.0)
    ax1_uv = _project_3d_to_uv(ax_data, 0.0, 0.0, total_height)

    f2d = sk_shaft.open_edition()
    try:
        verts = [f2d.create_point(u, v) for u, v in profile_uv]
        lines = []
        for i in range(len(profile_uv)):
            j = (i + 1) % len(profile_uv)
            ln = f2d.create_line(*profile_uv[i], *profile_uv[j])
            ln.start_point, ln.end_point = verts[i], verts[j]
            lines.append(ln)

        p_ax0 = f2d.create_point(*ax0_uv)
        p_ax0.construction = True
        p_ax1 = f2d.create_point(*ax1_uv)
        p_ax1.construction = True
        rev_axis = f2d.create_line(*ax0_uv, *ax1_uv)
        rev_axis.start_point, rev_axis.end_point = p_ax0, p_ax1
        rev_axis.construction = True
        sk_shaft.center_line = rev_axis

        h_ax, v_ax, origin = _sketch_horizontal_vertical_axes(sk_shaft)
        csts = sk_shaft.constraints
        if h_is_z:
            # H = ±Z, V = ±X: constant-Z radial lines are vertical; constant-X axial lines are horizontal
            radial_type = CatConstraintType.catCstTypeVerticality
            axial_type = CatConstraintType.catCstTypeHorizontality
            z_ref, r_ref = v_ax, h_ax
        else:
            # H = ±X, V = ±Z: constant-Z radial lines are horizontal; constant-X axial lines are vertical
            radial_type = CatConstraintType.catCstTypeHorizontality
            axial_type = CatConstraintType.catCstTypeVerticality
            z_ref, r_ref = h_ax, v_ax

        for idx in (0, 2, 4):
            csts.add_mono_elt_cst(radial_type, ref(lines[idx]))
        for idx in (1, 3, 5):
            csts.add_mono_elt_cst(axial_type, ref(lines[idx]))

        csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(lines[0]), ref(z_ref))
        _add_distance_cst(csts, ref(z_ref), ref(lines[2]), FLANGE_HEIGHT)
        c_total_h = _add_distance_cst(csts, ref(z_ref), ref(lines[4]), total_height)
        _add_distance_cst(csts, ref(r_ref), ref(lines[5]), BORE_R)
        _add_distance_cst(csts, ref(r_ref), ref(lines[3]), HUB_OUTER_R)
        _add_distance_cst(csts, ref(r_ref), ref(lines[1]), FLANGE_OUTER_R)

        csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(p_ax0), ref(origin))
        csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(p_ax1), ref(r_ref))
        sk_shaft.evaluate()
    finally:
        sk_shaft.close_edition()

    # Drive total pulley height from a top-down Knowledgeware user parameter
    p_total_h = part.parameters.create_dimension("TotalHeight", "LENGTH", total_height / 1000.0)
    p_total_h.valuate_from_string(f"{total_height}mm")
    add_formula(part, c_total_h.dimension, param_name_for_relation(part, p_total_h))

    shaft = sf.add_new_shaft(sk_shaft)
    shaft.name = "Shaft_Pulley_Body"
    shaft.first_angle.value = 360.0
    shaft.second_angle.value = 0.0
    part.update()

    # =========================================================================
    # 2. PERIPHERAL RIM GROOVE (PlaneZX, 360° around Z axis)
    #    Closed rectangle (34,3) -> (42,3) -> (42,9) -> (34,9)
    # =========================================================================
    sk_groove = body.sketches.add(ref_zx)
    sk_groove.name = "Sketch_Rim_Groove"
    g_ax_data = _read_sketch_axis(sk_groove, _PLANE_ZX_DEFAULT)
    ghx, ghz = g_ax_data[3], g_ax_data[5]
    g_h_is_z = abs(ghz) > abs(ghx)

    groove_3d = [
        (groove_inner_r, 0.0, groove_z_min),
        (groove_outer_r, 0.0, groove_z_min),
        (groove_outer_r, 0.0, groove_z_max),
        (groove_inner_r, 0.0, groove_z_max),
    ]
    groove_uv = [_project_3d_to_uv(g_ax_data, *pt) for pt in groove_3d]
    g_ax0_uv = _project_3d_to_uv(g_ax_data, 0.0, 0.0, 0.0)
    g_ax1_uv = _project_3d_to_uv(g_ax_data, 0.0, 0.0, FLANGE_HEIGHT)

    f2d = sk_groove.open_edition()
    try:
        g_verts = [f2d.create_point(u, v) for u, v in groove_uv]
        g_lines = []
        for i in range(4):
            j = (i + 1) % 4
            ln = f2d.create_line(*groove_uv[i], *groove_uv[j])
            ln.start_point, ln.end_point = g_verts[i], g_verts[j]
            g_lines.append(ln)

        gp_ax0 = f2d.create_point(*g_ax0_uv)
        gp_ax0.construction = True
        gp_ax1 = f2d.create_point(*g_ax1_uv)
        gp_ax1.construction = True
        g_rev_axis = f2d.create_line(*g_ax0_uv, *g_ax1_uv)
        g_rev_axis.start_point, g_rev_axis.end_point = gp_ax0, gp_ax1
        g_rev_axis.construction = True
        sk_groove.center_line = g_rev_axis

        h_ax, v_ax, origin = _sketch_horizontal_vertical_axes(sk_groove)
        csts = sk_groove.constraints
        if g_h_is_z:
            radial_type = CatConstraintType.catCstTypeVerticality
            axial_type = CatConstraintType.catCstTypeHorizontality
            z_ref, r_ref = v_ax, h_ax
        else:
            radial_type = CatConstraintType.catCstTypeHorizontality
            axial_type = CatConstraintType.catCstTypeVerticality
            z_ref, r_ref = h_ax, v_ax

        csts.add_mono_elt_cst(radial_type, ref(g_lines[0]))
        csts.add_mono_elt_cst(radial_type, ref(g_lines[2]))
        csts.add_mono_elt_cst(axial_type, ref(g_lines[1]))
        csts.add_mono_elt_cst(axial_type, ref(g_lines[3]))

        _add_distance_cst(csts, ref(z_ref), ref(g_lines[0]), groove_z_min)
        _add_distance_cst(csts, ref(z_ref), ref(g_lines[2]), groove_z_max)
        _add_distance_cst(csts, ref(r_ref), ref(g_lines[3]), groove_inner_r)
        _add_distance_cst(csts, ref(r_ref), ref(g_lines[1]), groove_outer_r)

        csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(gp_ax0), ref(origin))
        csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(gp_ax1), ref(r_ref))
        sk_groove.evaluate()
    finally:
        sk_groove.close_edition()

    groove = sf.add_new_groove(sk_groove)
    groove.name = "Groove_Rim"
    groove.first_angle.value = 360.0
    groove.second_angle.value = 0.0
    part.update()

    # =========================================================================
    # 3. METROLOGY SELF-VERIFICATION AGAINST ANALYTICAL VOLUME
    # =========================================================================
    expected_vol = analytical_volume_mm3()
    try:
        measure_svc = editor.get_service("MeasureService")
        vol_mm3, area_mm2, cog = measure_body(measure_svc, body)
        err_pct = abs(vol_mm3 - expected_vol) / expected_vol * 100.0
        status = "PASS" if err_pct < 1.0 else "WARN"
        print(f"[{status}] Built '{part.name}' successfully!")
        print(f"  Measured Volume  : {vol_mm3:,.2f} mm³ ({vol_mm3 / 1000.0:.2f} cm³)")
        print(f"  Analytical Volume: {expected_vol:,.2f} mm³ (delta: {err_pct:.3f}%)")
        print(f"  Surface Area     : {area_mm2:,.2f} mm²")
        print(f"  Center of Gravity: X={cog[0]:.2f}, Y={cog[1]:.2f}, Z={cog[2]:.2f} mm")
    except Exception as exc:
        print(f"Built '{part.name}' successfully (Analytical Volume = {expected_vol:,.2f} mm³; measure note: {exc})")

    return editor, part


if __name__ == "__main__":
    build_revolved_pulley()
