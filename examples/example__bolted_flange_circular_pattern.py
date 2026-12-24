# -*- coding: utf-8 -*-
"""
3DXPYAM Complete Part Example — Bolted Flange (OffsetPlane + CircPattern)

Models a raised-neck bolted flange using iso-constrained (green) sketches,
a formula-driven GSD offset plane, a coaxial through-bore, a complete-crown
circular bolt-hole pattern, and automatic metrology self-verification:

    Dimensions (mm):
        - Base flange disc    : R = 60.0 (Ø120 mm), thickness = 14.0
        - Raised neck         : R = 32.0 (Ø64 mm), height = 24.0 above flange
        - Central bore        : R = 18.0 (Ø36 mm), full through-hole
        - Bolt circle (PCD)   : R = 46.0 (Ø92 mm), 6 holes of R = 5.0 (Ø10 mm)

    Exact analytical volume: 190,267.42 mm³ (190.27 cm³)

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
    CatCircularPatternParameters,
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
FLANGE_R = 60.0
FLANGE_THICK = 14.0
NECK_R = 32.0
NECK_HEIGHT = 24.0
BORE_R = 18.0
PCD_R = 46.0
BOLT_HOLE_R = 5.0
BOLT_COUNT = 6

_PLANE_XY_DEFAULT = (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
_PLANE_ZX_DEFAULT = (0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0)


def analytical_volume_mm3() -> float:
    """Return the exact analytical volume (mm³) of the bolted flange."""
    v_flange = math.pi * (FLANGE_R ** 2 - BORE_R ** 2) * FLANGE_THICK
    v_neck = math.pi * (NECK_R ** 2 - BORE_R ** 2) * NECK_HEIGHT
    v_bolts = BOLT_COUNT * (math.pi * (BOLT_HOLE_R ** 2) * FLANGE_THICK)
    return v_flange + v_neck - v_bolts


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


def _add_radius_cst(csts, ref_circle, radius: float):
    cst = csts.add_mono_elt_cst(CatConstraintType.catCstTypeRadius, ref_circle)
    cst.mode = CatConstraintMode.catCstModeDrivingDimension
    cst.dimension.value = float(radius)
    return cst


def build_bolted_flange(name: str = "Bolted_Flange_3DXPYAM"):
    """Build the parametric bolted flange with circular bolt pattern in CATIA."""
    dx = ThreeDExperience()
    editor, part = dx.open_part_in_physical_product(reuse_empty=True, name=name)

    body = part.main_body
    sf = part.shape_factory
    hsf = part.hybrid_shape_factory
    ref = part.create_reference_from_object
    ref_xy = Reference(part.origin_elements.plane_xy.com_object)

    part.in_work_object = body

    # =========================================================================
    # 1. BASE FLANGE DISC (PlaneXY, Z = 0 -> 14 mm)
    # =========================================================================
    sk_flange = body.sketches.add(ref_xy)
    sk_flange.name = "Sketch_Flange_Base"
    _read_sketch_axis(sk_flange, _PLANE_XY_DEFAULT)

    f2d = sk_flange.open_edition()
    try:
        p_ctr_flange = f2d.create_point(0.0, 0.0)
        p_ctr_flange.construction = True
        circ_flange = f2d.create_closed_circle(0.0, 0.0, FLANGE_R)
        circ_flange.center_point = p_ctr_flange

        _, _, origin = _sketch_horizontal_vertical_axes(sk_flange)
        csts = sk_flange.constraints
        csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(p_ctr_flange), ref(origin))
        _add_radius_cst(csts, ref(circ_flange), FLANGE_R)
        sk_flange.evaluate()
    finally:
        sk_flange.close_edition()

    pad_flange = sf.add_new_pad(sk_flange, FLANGE_THICK)
    pad_flange.name = "Pad_Flange_Base"
    part.update()

    # =========================================================================
    # 2. GSD REFERENCE GEOMETRY: OFFSET PLANE + Z ROTATION AXIS
    # =========================================================================
    hb = part.hybrid_bodies.add()
    hb.name = "Reference_Geometry"

    plane_top = hsf.add_new_plane_offset(ref_xy, FLANGE_THICK, False)
    plane_top.name = "Plane_Flange_Top"
    hb.append_hybrid_shape(plane_top)

    pt_origin = hsf.add_new_point_coord(0.0, 0.0, 0.0)
    pt_origin.name = "Origin_Point"
    hb.append_hybrid_shape(pt_origin)

    pt_top = hsf.add_new_point_coord(0.0, 0.0, 50.0)
    pt_top.name = "Z_Axis_Top_Point"
    hb.append_hybrid_shape(pt_top)

    z_axis_line = hsf.add_new_line_pt_pt(ref(pt_origin), ref(pt_top))
    z_axis_line.name = "Z_Rotation_Axis"
    hb.append_hybrid_shape(z_axis_line)

    add_formula(part, plane_top.offset, param_name_for_relation(part, pad_flange.first_limit.dimension))
    part.update()

    # =========================================================================
    # 3. RAISED NECK (Plane_Flange_Top, Z = 14 -> 38 mm)
    # =========================================================================
    part.in_work_object = body
    ref_top = Reference(plane_top.com_object)
    sk_neck = body.sketches.add(ref_top)
    sk_neck.name = "Sketch_Raised_Neck"
    _read_sketch_axis(sk_neck, (0.0, 0.0, FLANGE_THICK, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0))

    f2d = sk_neck.open_edition()
    try:
        p_ctr_neck = f2d.create_point(0.0, 0.0)
        p_ctr_neck.construction = True
        circ_neck = f2d.create_closed_circle(0.0, 0.0, NECK_R)
        circ_neck.center_point = p_ctr_neck

        _, _, origin = _sketch_horizontal_vertical_axes(sk_neck)
        csts = sk_neck.constraints
        csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(p_ctr_neck), ref(origin))
        _add_radius_cst(csts, ref(circ_neck), NECK_R)
        sk_neck.evaluate()
    finally:
        sk_neck.close_edition()

    pad_neck = sf.add_new_pad(sk_neck, NECK_HEIGHT)
    pad_neck.name = "Pad_Raised_Neck"
    part.update()

    # =========================================================================
    # 4. COAXIAL CENTRAL BORE (PlaneXY, R = 18 mm symmetric through-hole)
    # =========================================================================
    sk_bore = body.sketches.add(ref_xy)
    sk_bore.name = "Sketch_Central_Bore"
    _read_sketch_axis(sk_bore, _PLANE_XY_DEFAULT)

    f2d = sk_bore.open_edition()
    try:
        p_ctr_bore = f2d.create_point(0.0, 0.0)
        p_ctr_bore.construction = True
        circ_bore = f2d.create_closed_circle(0.0, 0.0, BORE_R)
        circ_bore.center_point = p_ctr_bore

        _, _, origin = _sketch_horizontal_vertical_axes(sk_bore)
        csts = sk_bore.constraints
        csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(p_ctr_bore), ref(origin))
        _add_radius_cst(csts, ref(circ_bore), BORE_R)
        sk_bore.evaluate()
    finally:
        sk_bore.close_edition()

    pocket_bore = sf.add_new_pocket(sk_bore, FLANGE_THICK + NECK_HEIGHT + 5.0)
    pocket_bore.is_symmetric = True
    pocket_bore.name = "Pocket_Central_Bore"
    part.update()

    # =========================================================================
    # 5. BOLT HOLE SEED + COMPLETE CROWN CIRCULAR PATTERN (6 x Ø10 on PCD Ø92)
    # =========================================================================
    sk_bolt = body.sketches.add(ref_xy)
    sk_bolt.name = "Sketch_Bolt_Seed"
    bolt_ax_data = _read_sketch_axis(sk_bolt, _PLANE_XY_DEFAULT)
    u_bolt, v_bolt = _project_3d_to_uv(bolt_ax_data, PCD_R, 0.0, 0.0)
    h_is_y = abs(bolt_ax_data[4]) > abs(bolt_ax_data[3])

    f2d = sk_bolt.open_edition()
    try:
        p_ctr_bolt = f2d.create_point(u_bolt, v_bolt)
        p_ctr_bolt.construction = True
        circ_bolt = f2d.create_closed_circle(u_bolt, v_bolt, BOLT_HOLE_R)
        circ_bolt.center_point = p_ctr_bolt

        h_ax, v_ax, _ = _sketch_horizontal_vertical_axes(sk_bolt)
        csts = sk_bolt.constraints
        if h_is_y:
            csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(p_ctr_bolt), ref(v_ax))
            _add_distance_cst(csts, ref(h_ax), ref(p_ctr_bolt), PCD_R)
        else:
            csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(p_ctr_bolt), ref(h_ax))
            _add_distance_cst(csts, ref(v_ax), ref(p_ctr_bolt), PCD_R)
        _add_radius_cst(csts, ref(circ_bolt), BOLT_HOLE_R)
        sk_bolt.evaluate()
    finally:
        sk_bolt.close_edition()

    bolt_pocket = sf.add_new_pocket(sk_bolt, FLANGE_THICK + 5.0)
    bolt_pocket.is_symmetric = True
    bolt_pocket.name = "Pocket_Bolt_Seed"
    part.update()

    pat = sf.add_new_circ_pattern(
        bolt_pocket,
        1,
        BOLT_COUNT,
        0.0,
        360.0 / BOLT_COUNT,
        1,
        1,
        ref(pt_origin),
        ref(z_axis_line),
        False,
        0.0,
        True,
    )
    pat.circular_pattern_parameters = CatCircularPatternParameters.catCompleteCrown
    pat.name = "CircPattern_Bolt_Holes"
    part.update()

    # =========================================================================
    # 6. METROLOGY SELF-VERIFICATION AGAINST ANALYTICAL VOLUME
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
    build_bolted_flange()
