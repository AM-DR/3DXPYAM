# -*- coding: utf-8 -*-
"""
3DXPYAM Assembly Design Example — Mates, Clash Detection & BOM Export

Demonstrates the complete high-level Assembly Design & DMU workflow via
``dx.assembly`` (``AssemblyAutomation``):
  1. Open/create an assembly product (``Physical Product`` / ``VPMReference``)
  2. Insert or locate components (``BasePlate``, ``ShaftPin``) and position them
     with ``build_transform_matrix`` / ``set_instance_position`` / ``translate_instance``
  3. Apply semantic Engineering Connection mates (``fix``, ``coincidence``,
     ``contact``, ``offset``)
  4. Run automated clash & clearance detection (``check_interference``)
  5. Export rolled-up CSV and full JSON Bills of Materials (BOM)

Requirements (live mode):
    - 3DEXPERIENCE CATIA running (any UI language: EN, FR, DE, JP, CN, ...).
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from pycatia3dx import (
    CatConstraintMode,
    CatConstraintType,
    CatLimitMode,
    ThreeDExperience,
    build_transform_matrix,
)
from pycatia3dx.mode.reference import Reference


def _build_base_plate_geometry(part: Any) -> None:
    """Create an 80 x 60 x 12 mm plate with a centered Ø16 through-hole if empty."""
    if part is None or not hasattr(part, "shape_factory") or not hasattr(part, "origin_elements"):
        return
    body = part.main_body
    if getattr(getattr(body, "shapes", None), "count", 1) > 0:
        return
    sf = part.shape_factory
    ref_xy = Reference(part.origin_elements.plane_xy.com_object)
    ref = part.create_reference_from_object

    # Centered 80 x 60 mm iso-constrained rectangle
    sk_rect = body.sketches.add(ref_xy)
    f2d = sk_rect.open_edition()
    pts = [(-40.0, -30.0), (40.0, -30.0), (40.0, 30.0), (-40.0, 30.0)]
    verts = [f2d.create_point(x, y) for x, y in pts]
    lines = []
    for i in range(4):
        ln = f2d.create_line(*pts[i], *pts[(i + 1) % 4])
        ln.start_point, ln.end_point = verts[i], verts[(i + 1) % 4]
        lines.append(ln)
    ax = sk_rect.absolute_axis
    csts = sk_rect.constraints
    csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(lines[0]))
    csts.add_mono_elt_cst(CatConstraintType.catCstTypeHorizontality, ref(lines[2]))
    csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(lines[1]))
    csts.add_mono_elt_cst(CatConstraintType.catCstTypeVerticality, ref(lines[3]))
    csts.add_tri_elt_cst(CatConstraintType.catCstTypeSymmetry, ref(lines[1]), ref(lines[3]), ref(ax.vertical_reference))
    csts.add_tri_elt_cst(CatConstraintType.catCstTypeSymmetry, ref(lines[0]), ref(lines[2]), ref(ax.horizontal_reference))
    cw = csts.add_mono_elt_cst(CatConstraintType.catCstTypeLength, ref(lines[0]))
    cw.mode = CatConstraintMode.catCstModeDrivingDimension
    ch = csts.add_mono_elt_cst(CatConstraintType.catCstTypeLength, ref(lines[1]))
    ch.mode = CatConstraintMode.catCstModeDrivingDimension
    sk_rect.close_edition()
    sf.add_new_pad(sk_rect, 12.0)

    # Centered Ø16 mm through-pocket
    sk_hole = body.sketches.add(ref_xy)
    f2d_h = sk_hole.open_edition()
    ctr = f2d_h.create_point(0.0, 0.0)
    cir = f2d_h.create_closed_circle(0.0, 0.0, 8.0)
    cir.center_point = ctr
    ax_h = sk_hole.absolute_axis
    csts_h = sk_hole.constraints
    csts_h.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(ctr), ref(ax_h.origin))
    cr = csts_h.add_mono_elt_cst(CatConstraintType.catCstTypeRadius, ref(cir))
    cr.mode = CatConstraintMode.catCstModeDrivingDimension
    sk_hole.close_edition()
    pkt = sf.add_new_pocket(sk_hole, 12.0)
    pkt.first_limit.limit_mode = CatLimitMode.catUpToLastLimit
    pkt.second_limit.limit_mode = CatLimitMode.catUpToLastLimit
    part.update()


def _build_shaft_pin_geometry(part: Any) -> None:
    """Create a stepped Ø16 x 35 mm shaft pin with a Ø26 x 8 mm flange head if empty."""
    if part is None or not hasattr(part, "shape_factory") or not hasattr(part, "origin_elements"):
        return
    body = part.main_body
    if getattr(getattr(body, "shapes", None), "count", 1) > 0:
        return
    sf = part.shape_factory
    ref_xy = Reference(part.origin_elements.plane_xy.com_object)
    ref = part.create_reference_from_object

    for radius, height, reverse in ((8.0, 35.0, False), (13.0, 8.0, True)):
        sk = body.sketches.add(ref_xy)
        f2d = sk.open_edition()
        ctr = f2d.create_point(0.0, 0.0)
        cir = f2d.create_closed_circle(0.0, 0.0, radius)
        cir.center_point = ctr
        ax = sk.absolute_axis
        csts = sk.constraints
        csts.add_bi_elt_cst(CatConstraintType.catCstTypeOn, ref(ctr), ref(ax.origin))
        cr = csts.add_mono_elt_cst(CatConstraintType.catCstTypeRadius, ref(cir))
        cr.mode = CatConstraintMode.catCstModeDrivingDimension
        sk.close_edition()
        pad = sf.add_new_pad(sk, height)
        if reverse:
            pad.direction_orientation = 1
    part.update()


def run_assembly_workflow(
    dx: Any | None = None,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    """
    Execute the end-to-end assembly mates, interference check, and BOM export
    workflow. Pass a mocked ``dx`` to run strictly offline in tests/CI.
    """
    if dx is None:
        dx = ThreeDExperience()

    out_path = Path(output_dir) if output_dir is not None else Path.cwd() / "assembly_output"
    out_path.mkdir(parents=True, exist_ok=True)

    asm = dx.assembly
    asm.open_assembly(name="Demo_Assembly_3DXPYAM", create_if_missing=True)

    # 1. Insert or reuse two components and populate real 3D geometry if empty
    existing = asm.list_instances(recursive=False)
    if len(existing) >= 2:
        base_comp = existing[0]
        pin_comp = existing[1]
    else:
        base_comp = asm.insert_new_part(name="BasePlate")
        pin_comp = asm.insert_new_part(name="ShaftPin")

    try:
        _build_base_plate_geometry(base_comp.get("part"))
        _build_shaft_pin_geometry(pin_comp.get("part"))
    except Exception:
        # Gracefully tolerate minimal offline test mocks without full Part/Sketcher COM
        pass

    # 2. Position components in 3D space (mm, degrees)
    base_mat = build_transform_matrix(tx=0.0, ty=0.0, tz=0.0)
    asm.set_instance_position(base_comp["name"], matrix_12=base_mat)
    asm.set_instance_position(pin_comp["name"], tx=50.0, ty=0.0, tz=10.0)
    asm.translate_instance(pin_comp["name"], dx=0.0, dy=0.0, dz=5.0)

    # 3. Apply semantic Engineering Connection mates
    mates = [
        asm.fix(base_comp["name"], name="Fix_BasePlate"),
        asm.coincidence(
            base_comp["name"],
            "xy",
            pin_comp["name"],
            "xy",
            name="Coinc_XY_Alignment",
        ),
        asm.contact(
            base_comp["name"],
            "yz",
            pin_comp["name"],
            "yz",
            name="Contact_YZ_Face",
        ),
        asm.offset(
            base_comp["name"],
            "zx",
            pin_comp["name"],
            "zx",
            distance_mm=10.0,
            name="Offset_ZX_10mm",
        ),
    ]
    asm.update_assembly()

    # 4. Automated clash & clearance checks
    clash_report = asm.check_interference(mode="clash")
    clearance_report = asm.check_interference(mode="clearance", clearance_mm=2.0)

    # 5. Export rolled-up CSV & hierarchical JSON BOM
    csv_path = asm.export_bom_csv(out_path / "assembly_bom.csv", rollup=True)
    json_path = asm.export_bom_json(out_path / "assembly_bom.json", include_positions=True)

    return {
        "base_component": base_comp["name"],
        "pin_component": pin_comp["name"],
        "mates_created": len(mates),
        "clash_report": clash_report,
        "clearance_report": clearance_report,
        "bom_csv": str(csv_path),
        "bom_json": str(json_path),
    }


if __name__ == "__main__":
    summary = run_assembly_workflow()
    print(f"Assembly workflow completed! Mates created: {summary['mates_created']}")
    print(f"  Clashes   : {summary['clash_report']['clash_count']}")
    print(f"  Clearances: {summary['clearance_report']['clearance_count']}")
    print(f"  BOM CSV   : {summary['bom_csv']}")
    print(f"  BOM JSON  : {summary['bom_json']}")
