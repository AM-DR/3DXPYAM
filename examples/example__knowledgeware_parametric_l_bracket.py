# -*- coding: utf-8 -*-
"""
3DXPYAM Complete Part Example — Knowledgeware Parametric L-Bracket (R2025x–R2027x)

Models a symmetric L-bracket driven top-down by Knowledgeware user parameters
and formulas, using a half-width pad (Y = 0 -> +20) and Mirror across PlaneZX:

    User Parameters (mm):
        - BracketLength : 80.0
        - BracketHeight : 50.0
        - BracketWidth  : 40.0 (half-pad = BracketWidth / 2)
        - WallThickness : 8.0
        - HoleRadius    : 5.0 (Ø10 mounting holes at X = 50, Y = ±10)

    Exact analytical volume: 37,783.36 mm³ (37.78 cm³)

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
# Engineering Dimensions (mm)
# ---------------------------------------------------------------------------
LEG_X = 80.0
LEG_Z = 50.0
WIDTH = 40.0
THICK = 8.0
HOLE_R = 5.0
HOLE_X = 50.0
HOLE_Y = 10.0

_DEFAULT_XY_AXIS = (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
_DEFAULT_ZX_AXIS = (0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0)


def analytical_volume_mm3() -> float:
    """Return the exact analytical volume (mm³) of the parametric L-bracket."""
    section_area = (LEG_X * THICK) + ((LEG_Z - THICK) * THICK)
    gross_vol = section_area * WIDTH
    holes_vol = 2.0 * math.pi * (HOLE_R ** 2) * THICK
    return gross_vol - holes_vol


def _read_sketch_axis(sk, default_axis: tuple[float, ...]) -> tuple[float, ...]:
    """Read native sketch absolute axis data without mutating it."""
    try:
        data = sk.get_absolute_axis_data()
        if data is not None and len(data) == 9:
            return tuple(float(v) for v in data)
    except Exception:
        pass
    return default_axis


def _project_3d_to_uv(axis_data: tuple[float, ...], x: float, y: float, z: float) -> tuple[float, float]:
    """Project a 3D point into native sketch (U, V) coordinates."""
    ox, oy, oz, hx, hy, hz, vx, vy, vz = axis_data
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


def _add_radius_cst(csts, ref_circle, radius: float):
    cst = csts.add_mono_elt_cst(CatConstraintType.catCstTypeRadius, ref_circle)
    cst.mode = CatConstraintMode.catCstModeDrivingDimension
    cst.dimension.value = float(radius)
    return cst


def _create_length_param(part, name: str, val_mm: float):
    """Create a top-down LENGTH parameter in part.parameters and set value in mm."""
    param = part.parameters.create_dimension(name, "LENGTH", val_mm / 1000.0)
    param.valuate_from_string(f"{val_mm}mm")
    return param


def build_parametric_l_bracket(name: str = "Parametric_L_Bracket_3DXPYAM"):
    """Build the Knowledgeware-driven symmetric L-bracket in 3DEXPERIENCE CATIA."""
    dx = ThreeDExperience()
    editor, part = dx.open_part_in_physical_product(reuse_empty=True, name=name)

    body = part.main_body
    sf = part.shape_factory
    ref = part.create_reference_from_object
    ref_xy = Reference(part.origin_elements.plane_xy.com_object)
    ref_zx = Reference(part.origin_elements.plane_zx.com_object)

    part.in_work_object = body

    # =========================================================================
    # 1. TOP-DOWN KNOWLEDGEWARE USER PARAMETERS (mm)
    # =========================================================================
    p_len = _create_length_param(part, "BracketLength", LEG_X)
    p_hei = _create_length_param(part, "BracketHeight", LEG_Z)
    p_width = _create_length_param(part, "BracketWidth", WIDTH)
    p_thick = _create_length_param(part, "WallThickness", THICK)
    p_hole_r = _create_length_param(part, "HoleRadius", HOLE_R)

    # =========================================================================
    # 2. L-PROFILE SKETCH (ZX Plane, Y = 0)
    #    Closed 6-vertex L-shape: (0,0) -> (80,0) -> (80,8) -> (8,8) -> (8,50) -> (0,50)
    # =========================================================================
    sk_l = body.sketches.add(ref_zx)
    sk_l.name = "Sketch_L_Profile"
    ax_zx = _read_sketch_axis(sk_l, _DEFAULT_ZX_AXIS)
    _, _, _, hx, _, hz, _, _, _ = ax_zx
    h_is_z = abs(hz) > abs(hx)

    f2d = sk_l.open_edition()
    try:
        pts_3d = [
            (0.0, 0.0, 0.0),
            (LEG_X, 0.0, 0.0),
            (LEG_X, 0.0, THICK),
            (THICK, 0.0, THICK),
            (THICK, 0.0, LEG_Z),
            (0.0, 0.0, LEG_Z),
        ]
        uvs = [_project_3d_to_uv(ax_zx, x, y, z) for x, y, z in pts_3d]
        pts = [f2d.create_point(u, v) for u, v in uvs]

        l_bot = f2d.create_line(*uvs[0], *uvs[1])
        l_bot.start_point, l_bot.end_point = pts[0], pts[1]

        l_tip_x = f2d.create_line(*uvs[1], *uvs[2])
        l_tip_x.start_point, l_tip_x.end_point = pts[1], pts[2]

        l_step_h = f2d.create_line(*uvs[2], *uvs[3])
        l_step_h.start_point, l_step_h.end_point = pts[2], pts[3]

        l_step_v = f2d.create_line(*uvs[3], *uvs[4])
        l_step_v.start_point, l_step_v.end_point = pts[3], pts[4]

        l_tip_z = f2d.create_line(*uvs[4], *uvs[5])
        l_tip_z.start_point, l_tip_z.end_point = pts[4], pts[5]

        l_back = f2d.create_line(*uvs[5], *uvs[0])
        l_back.start_point, l_back.end_point = pts[5], pts[0]

        h_ax, v_ax, _ = _sketch_horizontal_vertical_axes(sk_l)
        csts = sk_l.constraints
        if h_is_z:
            # H = ±Z, V = ±X: constant-Z edges are vertical, constant-X edges are horizontal
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(l_bot))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(l_step_h))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(l_tip_z))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(l_back))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(l_step_v))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(l_tip_x))
            csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(l_bot), ref(v_ax))
            csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(l_back), ref(h_ax))
            c_len = _add_distance_cst(csts, ref(h_ax), ref(l_tip_x), LEG_X)
            c_hei = _add_distance_cst(csts, ref(v_ax), ref(l_tip_z), LEG_Z)
        else:
            # H = ±X, V = ±Z: constant-Z edges are horizontal, constant-X edges are vertical
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(l_bot))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(l_step_h))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(l_tip_z))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(l_back))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(l_step_v))
            csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(l_tip_x))
            csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(l_bot), ref(h_ax))
            csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(l_back), ref(v_ax))
            c_len = _add_distance_cst(csts, ref(v_ax), ref(l_tip_x), LEG_X)
            c_hei = _add_distance_cst(csts, ref(h_ax), ref(l_tip_z), LEG_Z)

        c_thk_h = _add_distance_cst(csts, ref(l_bot), ref(l_step_h), THICK)
        c_thk_v = _add_distance_cst(csts, ref(l_back), ref(l_step_v), THICK)
        sk_l.evaluate()
    finally:
        sk_l.close_edition()

    # Drive sketch dimensions via Knowledgeware formulas
    add_formula(part, c_len.dimension, param_name_for_relation(part, p_len))
    add_formula(part, c_hei.dimension, param_name_for_relation(part, p_hei))
    add_formula(part, c_thk_h.dimension, param_name_for_relation(part, p_thick))
    add_formula(part, c_thk_v.dimension, param_name_for_relation(part, p_thick))

    # =========================================================================
    # 3. HALF-BRACKET PAD (Y = 0 -> +20 mm, non-symmetric for clean Mirror)
    # =========================================================================
    pad_l = sf.add_new_pad(sk_l, WIDTH / 2.0)
    pad_l.is_symmetric = False
    pad_l.name = "Pad_Half_L_Bracket"
    add_formula(part, pad_l.first_limit.dimension, f"({param_name_for_relation(part, p_width)}) / 2")
    part.update()

    # =========================================================================
    # 4. MOUNTING HOLE SEED (XY Plane, R5.0 at (50, +10), symmetric through leg)
    # =========================================================================
    sk_hole = body.sketches.add(ref_xy)
    sk_hole.name = "Sketch_Mount_Hole_1"
    ax_xy = _read_sketch_axis(sk_hole, _DEFAULT_XY_AXIS)

    f2d = sk_hole.open_edition()
    try:
        u_ctr, v_ctr = _project_3d_to_uv(ax_xy, HOLE_X, HOLE_Y, 0.0)
        p_ctr = f2d.create_point(u_ctr, v_ctr)
        p_ctr.construction = True

        circ_hole = f2d.create_closed_circle(u_ctr, v_ctr, HOLE_R)
        circ_hole.center_point = p_ctr

        h_ax, v_ax, _ = _sketch_horizontal_vertical_axes(sk_hole)
        csts = sk_hole.constraints
        _add_distance_cst(csts, ref(v_ax), ref(p_ctr), abs(u_ctr))
        _add_distance_cst(csts, ref(h_ax), ref(p_ctr), abs(v_ctr))
        c_hole_r = _add_radius_cst(csts, ref(circ_hole), HOLE_R)
        sk_hole.evaluate()
    finally:
        sk_hole.close_edition()

    add_formula(part, c_hole_r.dimension, param_name_for_relation(part, p_hole_r))

    pocket_hole = sf.add_new_pocket(sk_hole, THICK + 4.0)
    pocket_hole.is_symmetric = True
    pocket_hole.name = "Pocket_Mount_Hole_1"
    part.update()

    # =========================================================================
    # 5. MIRROR ACROSS ZX PLANE (Y = 0) -> FULL 40 mm SYMMETRIC L-BRACKET
    # =========================================================================
    mirror = sf.add_new_mirror(ref_zx)
    mirror.name = "Mirror_Full_Bracket"
    part.update()

    # =========================================================================
    # 6. METROLOGY SELF-VERIFICATION AGAINST ANALYTICAL VOLUME
    # =========================================================================
    expected_vol = analytical_volume_mm3()
    try:
        measure_svc = editor.get_service("MeasureService")
        vol_mm3, area_mm2, cog = measure_body(measure_svc, body)
        err_pct = abs(vol_mm3 - expected_vol) / expected_vol * 100.0
        status = "[PASS]" if err_pct < 1.0 else "[WARN]"
        print(f"{status} Built '{part.name}'")
        print(f"  Measured Volume  : {vol_mm3:,.2f} mm³ ({vol_mm3 / 1000.0:.2f} cm³)")
        print(f"  Analytical Volume: {expected_vol:,.2f} mm³ (delta: {err_pct:.3f}%)")
        print(f"  Surface Area     : {area_mm2:,.2f} mm²")
        print(f"  Center of Gravity: X={cog[0]:.2f}, Y={cog[1]:.2f}, Z={cog[2]:.2f} mm")
    except Exception as exc:
        print(f"Built '{part.name}' (Analytical Volume = {expected_vol:,.2f} mm³; measure note: {exc})")

    return editor, part


if __name__ == "__main__":
    build_parametric_l_bracket()
