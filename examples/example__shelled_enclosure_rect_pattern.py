# -*- coding: utf-8 -*-
"""
3DXPYAM Complete Part Example — Shelled Enclosure with Rectangular Vent Pattern (R2025x–R2027x)

Models a hollow rectangular enclosure using 100% iso-constrained (green) sketches,
multi-language-safe topological face selection (`snapshot_topology_refs`), Shell,
and a Rectangular Pattern of cooling vents:

    Dimensions (mm):
        - Outer box        : 100 x 70 x 35 (centered on origin, Z = 0 -> 35)
        - Wall thickness   : 3 (open top face at Z = 35 removed via Shell)
        - Vent hole seed   : R3.0 (Ø6.0) at (-24, -12), symmetric through bottom wall
        - Vent pattern     : 4 x 3 grid, pitch 16 mm (X) x 12 mm (Y)
                             (X = -24, -8, +8, +24; Y = -12, 0, +12)

    Exact analytical volume: 51,470.12 mm³ (51.47 cm³)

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
    CATMeasurableType,
    CatConstraintMode,
    CatConstraintType,
    ThreeDExperience,
    measure_body,
    snapshot_topology_refs,
)
from pycatia3dx.mode.reference import Reference

# ---------------------------------------------------------------------------
# Engineering Dimensions (mm)
# ---------------------------------------------------------------------------
BOX_LEN = 100.0
BOX_WID = 70.0
BOX_H = 35.0
WALL_THICK = 3.0
VENT_R = 3.0
VENT_NX = 4
VENT_NY = 3
VENT_PITCH_X = 16.0
VENT_PITCH_Y = 12.0
VENT_SEED_X = -24.0
VENT_SEED_Y = -12.0

_DEFAULT_XY_AXIS = (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)


def analytical_volume_mm3() -> float:
    """Return the exact analytical volume (mm³) of the shelled enclosure."""
    outer_vol = BOX_LEN * BOX_WID * BOX_H
    inner_vol = (BOX_LEN - 2.0 * WALL_THICK) * (BOX_WID - 2.0 * WALL_THICK) * (BOX_H - WALL_THICK)
    vent_vol = (VENT_NX * VENT_NY) * math.pi * (VENT_R ** 2) * WALL_THICK
    return outer_vol - inner_vol - vent_vol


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


def _find_top_planar_face(editor, part, body, target_z: float) -> Reference:
    """Locate the top planar face (Z ≈ target_z) using language-safe topology snapshot."""
    sel = editor.selection
    face_refs = snapshot_topology_refs(sel, body, "Topology.Face,sel", part=part)
    measurable_svc = editor.get_service("MeasurableService")
    for rf in face_refs:
        try:
            ms = measurable_svc.get_measurable(rf, CATMeasurableType.CAAMeasurableSurface)
            cog = ms.get_c_of_g()
            if abs(float(cog[2]) - target_z) < 0.2:
                return rf
        except Exception:
            continue
    raise RuntimeError(f"Could not locate top planar face at Z ≈ {target_z:.2f} mm")


def build_shelled_enclosure(name: str = "Shelled_Enclosure_3DXPYAM"):
    """Build the shelled enclosure with rectangular cooling vent pattern."""
    dx = ThreeDExperience()
    editor, part = dx.open_part_in_physical_product(reuse_empty=True, name=name)

    body = part.main_body
    sf = part.shape_factory
    hsf = part.hybrid_shape_factory
    ref = part.create_reference_from_object
    ref_xy = Reference(part.origin_elements.plane_xy.com_object)

    part.in_work_object = body

    # =========================================================================
    # 1. OUTER BOX (XY Plane, Z = 0 -> 35 mm, centered 100 x 70 mm)
    # =========================================================================
    sk_box = body.sketches.add(ref_xy)
    sk_box.name = "Sketch_Outer_Box"
    ax_xy = _read_sketch_axis(sk_box, _DEFAULT_XY_AXIS)

    f2d = sk_box.open_edition()
    try:
        hx = BOX_LEN / 2.0
        hy = BOX_WID / 2.0
        uv_bl = _project_3d_to_uv(ax_xy, -hx, -hy, 0.0)
        uv_br = _project_3d_to_uv(ax_xy, hx, -hy, 0.0)
        uv_tr = _project_3d_to_uv(ax_xy, hx, hy, 0.0)
        uv_tl = _project_3d_to_uv(ax_xy, -hx, hy, 0.0)

        p_bl = f2d.create_point(*uv_bl)
        p_br = f2d.create_point(*uv_br)
        p_tr = f2d.create_point(*uv_tr)
        p_tl = f2d.create_point(*uv_tl)

        l_bot = f2d.create_line(*uv_bl, *uv_br)
        l_bot.start_point, l_bot.end_point = p_bl, p_br

        l_right = f2d.create_line(*uv_br, *uv_tr)
        l_right.start_point, l_right.end_point = p_br, p_tr

        l_top = f2d.create_line(*uv_tr, *uv_tl)
        l_top.start_point, l_top.end_point = p_tr, p_tl

        l_left = f2d.create_line(*uv_tl, *uv_bl)
        l_left.start_point, l_left.end_point = p_tl, p_bl

        h_ax, v_ax, _ = _sketch_horizontal_vertical_axes(sk_box)
        csts = sk_box.constraints
        csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(l_bot))
        csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(l_top))
        csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(l_left))
        csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(l_right))
        csts.add_tri_elt_cst(CatConstraintType.catCstTypeSymmetry, ref(l_left), ref(l_right), ref(v_ax))
        csts.add_tri_elt_cst(CatConstraintType.catCstTypeSymmetry, ref(l_bot), ref(l_top), ref(h_ax))
        _add_distance_cst(csts, ref(l_left), ref(l_right), BOX_LEN)
        _add_distance_cst(csts, ref(l_bot), ref(l_top), BOX_WID)
        sk_box.evaluate()
    finally:
        sk_box.close_edition()

    pad_box = sf.add_new_pad(sk_box, BOX_H)
    pad_box.name = "Pad_Outer_Box"
    part.update()

    # =========================================================================
    # 2. SHELL (Remove top planar face at Z ≈ 35 mm, wall = 3 mm)
    # =========================================================================
    top_face = _find_top_planar_face(editor, part, body, BOX_H)
    shell = sf.add_new_shell(top_face, WALL_THICK, 0.0)
    shell.name = "Shell_Hollow_Body"
    part.update()

    # =========================================================================
    # 3. REFERENCE PATTERN DIRECTIONS (GSD HybridBody "Pattern_Directions")
    # =========================================================================
    hb_dirs = part.hybrid_bodies.add()
    hb_dirs.name = "Pattern_Directions"

    pt_o = hsf.add_new_point_coord(0.0, 0.0, 0.0)
    pt_x = hsf.add_new_point_coord(50.0, 0.0, 0.0)
    pt_y = hsf.add_new_point_coord(0.0, 50.0, 0.0)
    hb_dirs.append_hybrid_shape(pt_o)
    hb_dirs.append_hybrid_shape(pt_x)
    hb_dirs.append_hybrid_shape(pt_y)

    dir_x_line = hsf.add_new_line_pt_pt(ref(pt_o), ref(pt_x))
    dir_x_line.name = "Dir_X"
    dir_y_line = hsf.add_new_line_pt_pt(ref(pt_o), ref(pt_y))
    dir_y_line.name = "Dir_Y"
    hb_dirs.append_hybrid_shape(dir_x_line)
    hb_dirs.append_hybrid_shape(dir_y_line)
    part.update()

    # =========================================================================
    # 4. VENT HOLE SEED (XY Plane, R3.0 at (-24, -12), symmetric through bottom)
    # =========================================================================
    part.in_work_object = body
    sk_vent = body.sketches.add(ref_xy)
    sk_vent.name = "Sketch_Vent_Seed"
    ax_vent = _read_sketch_axis(sk_vent, _DEFAULT_XY_AXIS)

    f2d = sk_vent.open_edition()
    try:
        u_ctr, v_ctr = _project_3d_to_uv(ax_vent, VENT_SEED_X, VENT_SEED_Y, 0.0)
        p_ctr = f2d.create_point(u_ctr, v_ctr)
        p_ctr.construction = True

        circ_vent = f2d.create_closed_circle(u_ctr, v_ctr, VENT_R)
        circ_vent.center_point = p_ctr

        h_ax, v_ax, _ = _sketch_horizontal_vertical_axes(sk_vent)
        csts = sk_vent.constraints
        _add_distance_cst(csts, ref(v_ax), ref(p_ctr), abs(u_ctr))
        _add_distance_cst(csts, ref(h_ax), ref(p_ctr), abs(v_ctr))
        _add_radius_cst(csts, ref(circ_vent), VENT_R)
        sk_vent.evaluate()
    finally:
        sk_vent.close_edition()

    vent_pocket = sf.add_new_pocket(sk_vent, WALL_THICK + 4.0)
    vent_pocket.is_symmetric = True
    vent_pocket.name = "Pocket_Vent_Seed"
    part.update()

    # =========================================================================
    # 5. RECTANGULAR PATTERN (4 x 3 cooling vents, pitch 16 x 12 mm)
    # =========================================================================
    rect_pat = sf.add_new_rect_pattern(
        vent_pocket,
        VENT_NX,
        VENT_NY,
        VENT_PITCH_X,
        VENT_PITCH_Y,
        1,
        1,
        ref(dir_x_line),
        ref(dir_y_line),
        True,
        True,
        0.0,
    )
    rect_pat.name = "RectPattern_Cooling_Vents"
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
    build_shelled_enclosure()
