"""Offline unit tests for 3DXPYAM.

Compatible with both ``python -m unittest discover tests/unit`` and ``pytest``.
"""
from __future__ import annotations

import tomllib
import unittest
from pathlib import Path
from unittest.mock import MagicMock


class TestCorePackage(unittest.TestCase):
    def test_top_level_imports_and_version(self):
        import pycatia3dx
        from pycatia3dx import (
            CATMeasurableType,
            CatConstraintMode,
            CatConstraintType,
            CatHoleType,
            CatLimitMode,
            DraftingAutomation,
            DynamicCOMObject,
            DynamicCOMService,
            PRD_WORKBENCHES,
            ThreeDExperience,
            UniversalClientController,
            Workbenches,
            add_formula,
            constrain_hole_origin,
            measure_body,
            open_part_in_physical_product,
            param_name_for_relation,
            resolve_command_title,
            resolve_nls_message,
            snapshot_topology_refs,
        )

        self.assertEqual(pycatia3dx.__project__, "3DXPYAM")
        self.assertNotEqual(pycatia3dx.__version__, "0.0.0")
        self.assertEqual(pycatia3dx.__version__, "0.1.0")
        self.assertIn("PrsConfiguration", PRD_WORKBENCHES)
        self.assertIsNotNone(ThreeDExperience)
        for fn in (
            open_part_in_physical_product,
            add_formula,
            snapshot_topology_refs,
            constrain_hole_origin,
            measure_body,
            param_name_for_relation,
            resolve_command_title,
            resolve_nls_message,
        ):
            self.assertTrue(callable(fn))
        for sym in (
            CATMeasurableType,
            CatConstraintMode,
            CatConstraintType,
            CatHoleType,
            CatLimitMode,
            DraftingAutomation,
            DynamicCOMObject,
            DynamicCOMService,
            UniversalClientController,
            Workbenches,
        ):
            self.assertIsNotNone(sym)

    def test_pyproject_cross_platform_packaging(self):
        pyproject_path = Path(__file__).resolve().parents[2] / "pyproject.toml"
        with open(pyproject_path, "rb") as f:
            cfg = tomllib.load(f)
        deps = cfg["project"]["dependencies"]
        pywin_deps = [d for d in deps if "pywin32" in d.lower()]
        self.assertTrue(pywin_deps, "Expected pywin32 in project dependencies")
        self.assertTrue(
            all("sys_platform" in d and "win32" in d for d in pywin_deps),
            f"pywin32 must be guarded by sys_platform == 'win32': {pywin_deps}",
        )

    def test_hub_lightweight_init(self):
        from pycatia3dx import ThreeDExperience

        dx = ThreeDExperience()
        summary = dx.discover()
        self.assertIn("3dexperience_installations", summary)
        self.assertIn("catenv_files", summary)

    def test_service_registry_core_only(self):
        from pycatia3dx.types.service import (
            application_service_types,
            editor_service_types,
            resolve_service_entry,
        )

        self.assertIsNotNone(resolve_service_entry("MeasurableService", editor_service_types))
        self.assertIsNotNone(resolve_service_entry("measureservice", editor_service_types))
        self.assertIsNotNone(resolve_service_entry("PLMProductService", editor_service_types))
        self.assertIsNotNone(resolve_service_entry("PLMNewService", application_service_types))
        self.assertIsNotNone(resolve_service_entry("CATDrawingService", editor_service_types))
        self.assertIsNone(resolve_service_entry("NonExistentService", application_service_types))

    def test_resolve_nls_message_direct_and_vbscript_fallback(self):
        from pycatia3dx.ecosystem.core_helpers import resolve_command_title

        # Direct GetMessage returning French / German / Japanese localized titles
        for localized in ("Pièce 3D", "3D-Teil", "3D パーツ", "3D 零件"):
            app = MagicMock()
            app.system_service.get_message.return_value = localized
            resolved = resolve_command_title(
                app,
                "PRDCmdWorkshop",
                "PRDCmdWorkshop.PLMCmdInsertNew3DPartCtx.Title",
                "3D Part",
            )
            self.assertEqual(resolved, localized)

        # Fallback to VBScript Evaluate when direct COM raises DISP_E_TYPEMISMATCH
        app_vb = MagicMock()
        app_vb.system_service.get_message.side_effect = RuntimeError("DISP_E_TYPEMISMATCH")
        app_vb.system_service.evaluate.return_value = "Pièce 3D"
        resolved_vb = resolve_command_title(
            app_vb,
            "PRDCmdWorkshop",
            "PRDCmdWorkshop.PLMCmdInsertNew3DPartCtx.Title",
            "3D Part",
        )
        self.assertEqual(resolved_vb, "Pièce 3D")
        eval_call = app_vb.system_service.evaluate.call_args
        fn_name = eval_call.args[2]
        self.assertFalse(fn_name.startswith("_"), f"VBScript function cannot start with '_': {fn_name}")

        # Fallback to default when sentinel is returned
        app_missing = MagicMock()
        app_missing.system_service.get_message.side_effect = lambda cat, key, params, default: default
        app_missing.system_service.evaluate.side_effect = RuntimeError("unavailable")
        self.assertEqual(
            resolve_command_title(app_missing, "PRDCmdWorkshop", "Missing.Key", "3D Part"),
            "3D Part",
        )

    def test_open_part_uses_localized_command_and_avoids_empty_popups(self):
        from pycatia3dx.ecosystem.core_helpers import open_part_in_physical_product

        # 1. Active Physical Product on French 3DEXPERIENCE -> must invoke "Pièce 3D", never "3D Part"
        app = MagicMock()
        app.windows.count = 1
        app.get_workbench_id.return_value = "PrsConfiguration"
        app.system_service.get_message.return_value = "Pièce 3D"

        ed = MagicMock()
        app.active_editor = ed
        ps_com = MagicMock()
        ed.get_service.return_value = MagicMock(com_object=ps_com)
        ro_com = ps_com.RootOccurrence
        vr_com = ro_com.ReferenceRootOccurrenceOf
        vr_com.RepInstances.Count = 0

        # Simulate child instance appearing after StartCommand("Pièce 3D")
        inst_count = [0]

        def _start_cmd(cmd):
            if cmd == "Pièce 3D":
                inst_count[0] = 1

        app.start_command.side_effect = _start_cmd
        type(vr_com.Instances).Count = property(lambda _self: inst_count[0])

        child_part_com = MagicMock()
        child_ref_com = MagicMock()
        child_ref_com.RepInstances.Count = 1
        child_ref_com.RepInstances.Item.return_value.ReferenceInstanceOf.GetItem.return_value = child_part_com
        vr_com.Instances.Item.return_value.ReferenceInstanceOf = child_ref_com

        dx = MagicMock()
        ed_res, part_res = open_part_in_physical_product(dx, app, reuse_empty=False, timeout=2.0)
        self.assertIs(ed_res, ed)
        self.assertIs(part_res.com_object, child_part_com)
        app.start_command.assert_called_once_with("Pièce 3D")

        # 2. Empty R2027x session (0 windows, no PLM seed) -> must NEVER call start_command("Physical Product")
        app_empty = MagicMock()
        app_empty.windows.count = 0
        app_empty.get_workbench_id.return_value = ""
        app_empty.system_configuration.release = 429
        app_empty.system_service.get_message.return_value = "Pièce 3D"

        dx_empty = MagicMock()
        dx_empty.client.search_plm.return_value = []
        ed_fb = MagicMock()
        part_fb_com = MagicMock()
        part_fb_com.MainBody = MagicMock()
        ed_fb.active_com_object = part_fb_com
        dx_empty.client.create_plm_entity.return_value = ed_fb

        ed_out, part_out = open_part_in_physical_product(dx_empty, app_empty, reuse_empty=False)
        self.assertIs(ed_out, ed_fb)
        self.assertIs(part_out.com_object, part_fb_com)
        app_empty.start_command.assert_not_called()

    def test_constrain_hole_origin_language_independent(self):
        from pycatia3dx.ecosystem.core_helpers import constrain_hole_origin
        from pycatia3dx.sketcher.enums import CatGeometricType

        part = MagicMock()
        hole = MagicMock()
        sk = hole.sketch
        origin = MagicMock(name="Origin", com_object=object())
        sk.absolute_axis.origin = origin

        axis_el = MagicMock(name="Achsensystem", geometric_type=int(CatGeometricType.catGeoTypeAxis2D), com_object=object())
        pt_de = MagicMock(name="Punkt.1", geometric_type=int(CatGeometricType.catGeoTypePoint2D), com_object=object())
        sk.geometric_elements.count = 2
        sk.geometric_elements.item.side_effect = [axis_el, pt_de]

        constrain_hole_origin(part, hole)
        sk.open_edition.assert_called_once()
        sk.close_edition.assert_called_once()
        sk.constraints.add_bi_elt_cst.assert_called_once()
        part.create_reference_from_object.assert_any_call(pt_de)
        part.create_reference_from_object.assert_any_call(origin)

    def test_dynamic_com_vbscript_identifier_valid(self):
        from pycatia3dx.ecosystem.dynamic_com import DynamicCOMObject

        raw_com = MagicMock()
        raw_com.Application.SystemService.Evaluate.return_value = (1.0, 2.0, 3.0)
        dyn = DynamicCOMObject(raw_com)
        res = dyn.call_vba_array_method("GetCoordinates", 3)
        self.assertEqual(res, (1.0, 2.0, 3.0))
        vb_code, _lang, fn_name, _params = raw_com.Application.SystemService.Evaluate.call_args.args
        self.assertFalse(fn_name.startswith("_"))
        self.assertIn(f"Function {fn_name}(", vb_code)

    def test_drafting_language_independent_views_and_pdf_printer(self):
        from pycatia3dx.ecosystem.drafting_helper import TechnicalDrawingBuilder

        app = MagicMock()
        editor = MagicMock()
        drw_root = MagicMock()
        views = drw_root.active_sheet.views

        # Views named in French ("Vue principale", "Calque de fond") -> must be accessed by 1-based index
        main_v_com = MagicMock(Name="Vue principale")
        bg_v_com = MagicMock(Name="Calque de fond")

        def _views_item(idx):
            if idx == 1:
                return MagicMock(com_object=main_v_com)
            if idx == 2:
                return MagicMock(com_object=bg_v_com)
            raise KeyError(f"Unknown view {idx!r}")

        views.item.side_effect = _views_item

        builder = TechnicalDrawingBuilder(app, editor, drw_root, MagicMock())
        self.assertIs(builder._get_builtin_view(2, "View.2").com_object, bg_v_com)
        self.assertIs(builder._get_builtin_view(1, "View.1").com_object, main_v_com)

        # PDF printer fallback when "Microsoft Print to PDF" is missing / renamed
        alt_pdf = MagicMock(device_name="Adobe PDF", name="Adobe PDF")
        other_pr = MagicMock(device_name="HP LaserJet", name="HP LaserJet")

        def _printer_item(idx):
            if isinstance(idx, str):
                raise KeyError("not found")
            return other_pr if idx == 1 else alt_pdf

        app.printers.count = 2
        app.printers.item.side_effect = _printer_item
        self.assertIs(builder._resolve_pdf_printer("Microsoft Print to PDF"), alt_pdf)

    def test_add_formula_and_validation(self):
        from pycatia3dx.ecosystem.core_helpers import add_formula, param_name_for_relation

        part = MagicMock()
        part.parameters.get_name_to_use_in_relation.return_value = "`Geometrical Set.1\\Plane.1\\Offset`"
        self.assertEqual(
            param_name_for_relation(part, MagicMock()),
            "`Geometrical Set.1\\Plane.1\\Offset`",
        )

        good_formula = MagicMock(value="10mm")
        part.relations.create_formula.return_value = good_formula
        self.assertIs(add_formula(part, MagicMock(name="Depth"), "10mm"), good_formula)

        bad_formula = MagicMock(value="")
        part.relations.create_formula.return_value = bad_formula
        with self.assertRaises(RuntimeError):
            add_formula(part, MagicMock(name="Depth"), "invalid_expr")

    def test_snapshot_topology_refs_clears_cso(self):
        from pycatia3dx.ecosystem.core_helpers import snapshot_topology_refs

        sel = MagicMock()
        sel.count = 2
        ref1, ref2 = MagicMock(), MagicMock()
        sel.item.side_effect = [MagicMock(reference=ref1), MagicMock(reference=ref2)]

        refs = snapshot_topology_refs(sel, MagicMock(), "Topology.Face,sel")
        self.assertEqual(refs, [ref1, ref2])
        self.assertEqual(sel.clear.call_count, 2)
        sel.search.assert_called_once_with("Topology.Face,sel")

    def test_measure_body_unit_conversion(self):
        from pycatia3dx.ecosystem.core_helpers import measure_body

        measure_svc = MagicMock()
        measure_svc.get_measure_item.return_value.get_volume_area_c_of_g.return_value = (
            1e-6,   # 1,000 mm^3
            5e-4,   # 500 mm^2
            10.0,
            20.0,
            30.0,
        )
        vol, area, cog = measure_body(measure_svc, MagicMock(com_object=object()))
        self.assertAlmostEqual(vol, 1000.0)
        self.assertAlmostEqual(area, 500.0)
        self.assertEqual(cog, (10.0, 20.0, 30.0))

    def test_examples_never_shadow_stdlib_and_self_healing_guards_work(self):
        import subprocess
        import sys
        from pathlib import Path

        repo_root = Path(__file__).resolve().parents[2]
        pkg_dir = repo_root / "pycatia3dx"

        # 1. No example script may insert `..\pycatia3dx` into sys.path
        for ex in sorted((repo_root / "examples").glob("*.py")):
            src = ex.read_text(encoding="utf-8", errors="ignore")
            self.assertNotIn("..\\pycatia3dx", src, f"{ex.name} inserts inner pycatia3dx/ into sys.path")
            self.assertNotIn("../pycatia3dx", src, f"{ex.name} inserts inner pycatia3dx/ into sys.path")

        # 2. Even if someone mistakenly puts pycatia3dx/ on sys.path[0], stdlib types & os still load cleanly
        code = (
            f"import sys; sys.path.insert(0, {str(pkg_dir)!r}); sys.path.insert(1, {str(repo_root)!r}); "
            "import enum, types, os; "
            "assert hasattr(types, 'GenericAlias') and hasattr(types, 'MappingProxyType'); "
            "assert hasattr(os, 'path'); "
            "from pycatia3dx import ThreeDExperience, catia3dx; "
            "from pycatia3dx.types.general import CATVariant; "
            "print('GUARD_OK')"
        )
        proc = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, f"Subprocess failed:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")
        self.assertIn("GUARD_OK", proc.stdout)

    def test_plm_product_service_root_occurrence_friendly_error(self):
        from pycatia3dx.vpm_editor_context.plm_product_service import PLMProductService

        bad_com = MagicMock()
        type(bad_com).RootOccurrence = property(lambda _self: (_ for _ in ()).throw(RuntimeError("COM E_NOINTERFACE")))
        svc = PLMProductService(bad_com)
        with self.assertRaises(RuntimeError) as ctx:
            _ = svc.root_occurrence
        self.assertIn("open_part_in_physical_product", str(ctx.exception))

    def test_ribbed_bracket_example_analytical_volume_and_importable(self):
        import ast
        import importlib.util
        from pathlib import Path

        ex_path = Path(__file__).resolve().parents[2] / "examples" / "example__ribbed_bracket_full_part.py"
        spec = importlib.util.spec_from_file_location("example_ribbed_bracket", ex_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        # Base (18,651.86) + Upper Boss (18,762.01) + Rib (3,087.00) - Hole (5,301.44) = 35,199.44 mm^3
        vol = mod.analytical_volume_mm3()
        self.assertAlmostEqual(vol, 35199.4376, places=2)

        # Regression guard: Circle2D.CenterPoint fails with COM E_FAIL if read before assignment.
        # Ensure every `.center_point` access in the example is an assignment (Store), never a read (Load).
        tree = ast.parse(ex_path.read_text(encoding="utf-8"))
        cp_nodes = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Attribute) and node.attr == "center_point"
        ]
        self.assertGreaterEqual(len(cp_nodes), 2, "Expected explicit center_point assignments for boss arc and hole")
        for node in cp_nodes:
            self.assertIsInstance(
                node.ctx,
                ast.Store,
                f"Never read Circle2D.center_point before assignment (line {node.lineno})",
            )

        # Ensure set_absolute_axis_data is never called
        axis_set_calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Attribute) and node.attr == "set_absolute_axis_data"
        ]
        self.assertEqual(axis_set_calls, [], "Example must never call set_absolute_axis_data")

        # Ensure center points mark .construction = True
        constr_stores = [
            node.value.id for node in ast.walk(tree)
            if isinstance(node, ast.Attribute)
            and node.attr == "construction"
            and isinstance(node.ctx, ast.Store)
            and isinstance(node.value, ast.Name)
        ]
        self.assertIn("p_ctr_boss", constr_stores)
        self.assertIn("p_ctr_hole", constr_stores)

    def test_ribbed_bracket_mocked_build_both_plane_zx_orientations(self):
        import importlib.util
        from unittest.mock import patch
        from pycatia3dx import CatConstraintType

        ex_path = Path(__file__).resolve().parents[2] / "examples" / "example__ribbed_bracket_full_part.py"
        spec = importlib.util.spec_from_file_location("example_ribbed_bracket_build", ex_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        # Verify analytical projection math directly
        self.assertEqual(mod._project_3d_to_uv((0, 0, 0, 0, 0, 1, 1, 0, 0), 18, 0, 9), (9, 18))
        self.assertEqual(mod._project_3d_to_uv((0, 0, 0, 0, 0, 1, 1, 0, 0), 60, 0, 9), (9, 60))
        self.assertEqual(mod._project_3d_to_uv((0, 0, 0, 0, 0, 1, 1, 0, 0), 18, 0, 30), (30, 18))

        for label, zx_axis, expected_rib_pts, exp_base_cst, exp_back_cst in (
            (
                "H=+Z,V=+X",
                (0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0),
                [(9.0, 18.0), (9.0, 60.0), (30.0, 18.0)],
                CatConstraintType.catCstTypeVerticality,
                CatConstraintType.catCstTypeHorizontality,
            ),
            (
                "H=+X,V=+Z",
                (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0),
                [(18.0, 9.0), (60.0, 9.0), (18.0, 30.0)],
                CatConstraintType.catCstTypeHorizontality,
                CatConstraintType.catCstTypeVerticality,
            ),
        ):
            sketches = []
            created_points_by_sk = {}
            mono_csts_by_sk = {}
            close_count = [0]

            def _make_sketch(plane_ref):
                sk = MagicMock()
                sk.name = ""
                sk.get_absolute_axis_data.return_value = (
                    zx_axis if plane_ref.com_object is zx_com else (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
                )
                f2d = MagicMock()
                pts = []
                lines = []

                def _create_point(u, v):
                    p = MagicMock(construction=False, coords=(u, v))
                    pts.append(p)
                    return p

                def _create_line(x1, y1, x2, y2):
                    ln = MagicMock(endpoints=((x1, y1), (x2, y2)))
                    lines.append(ln)
                    return ln

                f2d.create_point.side_effect = _create_point
                f2d.create_line.side_effect = _create_line
                f2d.create_circle.return_value = MagicMock()
                f2d.create_closed_circle.return_value = MagicMock()

                sk.open_edition.return_value = f2d
                sk.close_edition.side_effect = lambda: close_count.__setitem__(0, close_count[0] + 1)

                csts_list = []

                def _add_mono(ctype, el_ref):
                    csts_list.append((ctype, el_ref))
                    return MagicMock()

                sk.constraints.add_mono_elt_cst.side_effect = _add_mono
                sk.constraints.add_bi_elt_cst.return_value = MagicMock()

                sketches.append(sk)
                created_points_by_sk[id(sk)] = pts
                mono_csts_by_sk[id(sk)] = csts_list
                return sk

            xy_com, zx_com = object(), object()
            part = MagicMock(name="Part")
            part.name = "RibbedBracket"
            part.origin_elements.plane_xy.com_object = xy_com
            part.origin_elements.plane_zx.com_object = zx_com
            part.main_body.sketches.add.side_effect = _make_sketch
            part.create_reference_from_object.side_effect = lambda obj: obj

            editor = MagicMock(name="Editor")
            dx_inst = MagicMock()
            dx_inst.open_part_in_physical_product.return_value = (editor, part)

            with patch.object(mod, "ThreeDExperience", return_value=dx_inst), patch.object(
                mod, "measure_body", return_value=(mod.analytical_volume_mm3(), 1000.0, (1.0, 2.0, 3.0))
            ):
                ed_out, part_out = mod.build_ribbed_bracket()

            self.assertIs(ed_out, editor)
            self.assertIs(part_out, part)
            self.assertEqual(len(sketches), 4, f"{label}: expected 4 sketches")
            self.assertEqual(close_count[0], 4, f"{label}: every open_edition must call close_edition")

            by_name = {sk.name: sk for sk in sketches}
            self.assertIn("Sketch_Boss_Tower", by_name)
            self.assertIn("Sketch_Base_Shelf", by_name)
            self.assertIn("Sketch_Central_Rib", by_name)
            self.assertIn("Sketch_Boss_Hole", by_name)

            # Boss and hole center points marked construction = True
            boss_pts = created_points_by_sk[id(by_name["Sketch_Boss_Tower"])]
            hole_pts = created_points_by_sk[id(by_name["Sketch_Boss_Hole"])]
            self.assertTrue(boss_pts[0].construction, f"{label}: boss center must be construction")
            self.assertTrue(hole_pts[0].construction, f"{label}: hole center must be construction")

            # Rib vertex projections & constraint types
            rib_sk = by_name["Sketch_Central_Rib"]
            rib_pts = created_points_by_sk[id(rib_sk)]
            self.assertEqual([p.coords for p in rib_pts[:3]], expected_rib_pts, f"{label}: rib projection mismatch")
            rib_mono = mono_csts_by_sk[id(rib_sk)]
            self.assertEqual(rib_mono[0][0], exp_base_cst, f"{label}: rl_base constraint mismatch")
            self.assertEqual(rib_mono[1][0], exp_back_cst, f"{label}: rl_back constraint mismatch")

    def test_new_examples_ast_safety_volume_and_mocked_builds(self):
        import ast
        import importlib.util
        import math
        from unittest.mock import patch
        from pycatia3dx import CatCircularPatternParameters

        repo_root = Path(__file__).resolve().parents[2]
        specs = [
            (
                "examples/example__revolved_pulley_shaft_groove.py",
                "build_revolved_pulley",
                math.pi * (40.0**2 - 10.0**2) * 12.0 + math.pi * (22.0**2 - 10.0**2) * 28.0 - math.pi * (40.0**2 - 34.0**2) * 6.0,
            ),
            (
                "examples/example__bolted_flange_circular_pattern.py",
                "build_bolted_flange",
                math.pi * (60.0**2 - 18.0**2) * 14.0 + math.pi * (32.0**2 - 18.0**2) * 24.0 - 6 * (math.pi * 5.0**2 * 14.0),
            ),
            (
                "examples/example__shelled_enclosure_rect_pattern.py",
                "build_shelled_enclosure",
                100.0 * 70.0 * 35.0 - 94.0 * 64.0 * 32.0 - 12 * math.pi * (3.0**2) * 3.0,
            ),
            (
                "examples/example__knowledgeware_parametric_l_bracket.py",
                "build_parametric_l_bracket",
                (80.0 * 8.0 + 42.0 * 8.0) * 40.0 - 2 * (math.pi * (5.0**2) * 8.0),
            ),
        ]

        for rel_path, build_fn_name, expected_vol in specs:
            ex_path = repo_root / rel_path
            self.assertTrue(ex_path.is_file(), f"Missing example: {rel_path}")
            src = ex_path.read_text(encoding="utf-8")

            # AST safety checks
            self.assertNotIn("../pycatia3dx", src, f"{rel_path} must not insert ../pycatia3dx")
            self.assertNotIn("..\\pycatia3dx", src, f"{rel_path} must not insert ..\\pycatia3dx")
            tree = ast.parse(src, filename=str(ex_path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute) and node.attr == "center_point":
                    self.assertIsInstance(node.ctx, ast.Store, f"{rel_path}:{node.lineno} reads .center_point")
                if isinstance(node, ast.Attribute) and node.attr == "set_absolute_axis_data":
                    self.fail(f"{rel_path}:{node.lineno} must not call set_absolute_axis_data")

            # Every open_edition() must be paired with a try/finally calling close_edition()
            open_count = sum(
                1 for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr == "open_edition"
            )
            try_finally_closes = 0
            for n in ast.walk(tree):
                if isinstance(n, ast.Try) and n.finalbody:
                    if any(
                        isinstance(sub, ast.Attribute) and sub.attr == "close_edition"
                        for stmt in n.finalbody
                        for sub in ast.walk(stmt)
                    ):
                        try_finally_closes += 1
            self.assertGreater(open_count, 0, f"{rel_path} expected at least one open_edition()")
            self.assertEqual(
                open_count,
                try_finally_closes,
                f"{rel_path}: {open_count} open_edition() calls vs {try_finally_closes} try/finally close_edition()",
            )

            # Offline import + exact analytical volume
            mod_name = f"test_mod_{ex_path.stem}"
            spec = importlib.util.spec_from_file_location(mod_name, ex_path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            vol = mod.analytical_volume_mm3()
            self.assertAlmostEqual(vol, expected_vol, places=3, msg=f"{rel_path} analytical volume mismatch")

            # Mocked build_*() execution test
            sk_close_count = [0]
            sk_open_count = [0]
            created_sketches = []

            def _make_sk(_plane_ref):
                sk = MagicMock()
                sk.name = ""
                sk.get_absolute_axis_data.return_value = (0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0)
                f2d = MagicMock()
                f2d.create_point.side_effect = lambda u, v: MagicMock(construction=False, coords=(u, v))
                f2d.create_line.return_value = MagicMock(construction=False)
                f2d.create_closed_circle.return_value = MagicMock()

                def _open():
                    sk_open_count[0] += 1
                    return f2d

                def _close():
                    sk_close_count[0] += 1

                sk.open_edition.side_effect = _open
                sk.close_edition.side_effect = _close
                created_sketches.append(sk)
                return sk

            part = MagicMock()
            part.name = ex_path.stem
            part.main_body.sketches.add.side_effect = _make_sk
            part.create_reference_from_object.side_effect = lambda obj: obj

            editor = MagicMock()
            dx_inst = MagicMock()
            dx_inst.open_part_in_physical_product.return_value = (editor, part)

            patch_kwargs = {}
            patches = [
                patch.object(mod, "ThreeDExperience", return_value=dx_inst),
                patch.object(mod, "measure_body", return_value=(expected_vol, 2500.0, (0.0, 0.0, 10.0))),
            ]
            if hasattr(mod, "add_formula"):
                patches.append(patch.object(mod, "add_formula", return_value=MagicMock()))
            if hasattr(mod, "param_name_for_relation"):
                patches.append(patch.object(mod, "param_name_for_relation", return_value="`Param`"))
            if hasattr(mod, "snapshot_topology_refs"):
                top_face = MagicMock(name="TopFaceRef")
                patches.append(patch.object(mod, "snapshot_topology_refs", return_value=[top_face]))
                ms_mock = MagicMock()
                ms_mock.get_c_of_g.return_value = (0.0, 0.0, 35.0)
                editor.get_service.return_value.get_measurable.return_value = ms_mock

            with patches[0], patches[1]:
                extra_ctxs = patches[2:]
                for ctx in extra_ctxs:
                    ctx.__enter__()
                try:
                    ed_res, part_res = getattr(mod, build_fn_name)()
                finally:
                    for ctx in reversed(extra_ctxs):
                        ctx.__exit__(None, None, None)

            self.assertIs(ed_res, editor)
            self.assertIs(part_res, part)
            self.assertEqual(sk_open_count[0], sk_close_count[0], f"{rel_path}: unclosed sketch edition")
            self.assertEqual(sk_open_count[0], open_count, f"{rel_path}: unexpected sketch count")

            if build_fn_name == "build_bolted_flange":
                pat_mock = part.shape_factory.add_new_circ_pattern.return_value
                self.assertEqual(
                    pat_mock.circular_pattern_parameters,
                    CatCircularPatternParameters.catCompleteCrown,
                )
            elif build_fn_name == "build_shelled_enclosure":
                part.shape_factory.add_new_shell.assert_called_once()
                part.shape_factory.add_new_rect_pattern.assert_called_once()
            elif build_fn_name == "build_parametric_l_bracket":
                self.assertFalse(part.shape_factory.add_new_pad.return_value.is_symmetric)
                part.shape_factory.add_new_mirror.assert_called_once()
            elif build_fn_name == "build_revolved_pulley":
                part.shape_factory.add_new_shaft.assert_called_once()
                part.shape_factory.add_new_groove.assert_called_once()

    def test_topology_search_localization_and_part_services_fallback(self):
        from pycatia3dx import resolve_topology_search_query, snapshot_topology_refs

        # 1. French CATSearch.CATNls localization: Topology.Edge,sel -> Topologie.Arête,sel
        fr_catalog = {
            "Topology.Workshop": "Topologie",
            "CGMFace": "Face",
            "CGMEdge": "Arête",
            "CGMVertex": "Sommet",
        }
        app_fr = MagicMock()
        app_fr.SystemService.GetMessage.side_effect = lambda cat, key, params, default: fr_catalog.get(key, default)
        self.assertEqual(resolve_topology_search_query(app_fr, "Topology.Edge,sel"), ("Topologie.Arête,sel", 1))
        self.assertEqual(resolve_topology_search_query(app_fr, "Topology.Face,sel"), ("Topologie.Face,sel", 2))
        self.assertEqual(resolve_topology_search_query(app_fr, "Topology.Vertex,sel"), ("Topologie.Sommet,sel", 0))

        # 2. German & Japanese localization
        de_catalog = {"Topology.Workshop": "Topologie", "CGMFace": "Teilfläche", "CGMEdge": "Kante"}
        app_de = MagicMock()
        app_de.SystemService.GetMessage.side_effect = lambda cat, key, params, default: de_catalog.get(key, default)
        self.assertEqual(resolve_topology_search_query(app_de, "Topology.Edge,sel"), ("Topologie.Kante,sel", 1))
        self.assertEqual(resolve_topology_search_query(app_de, "Topology.Face,sel"), ("Topologie.Teilfläche,sel", 2))

        jp_catalog = {"Topology.Workshop": "トポロジー", "CGMEdge": "エッジ"}
        app_jp = MagicMock()
        app_jp.SystemService.GetMessage.side_effect = lambda cat, key, params, default: jp_catalog.get(key, default)
        self.assertEqual(resolve_topology_search_query(app_jp, "Topology.Edge,sel"), ("トポロジー.エッジ,sel", 1))

        # 3. snapshot_topology_refs uses localized French query first
        sel_fr = MagicMock()
        sel_fr.com_object.Application = app_fr
        sel_fr.application = app_fr
        sel_fr.count = 1
        ref_edge = MagicMock()
        sel_fr.item.return_value = MagicMock(reference=ref_edge)

        out_fr = snapshot_topology_refs(sel_fr, MagicMock(), "Topology.Edge,sel")
        self.assertEqual(out_fr, [ref_edge])
        sel_fr.search.assert_called_once_with("Topologie.Arête,sel")

        # 4. Fallback to language-independent CATPartServices.GetSubElements when Selection.Search raises COM E_FAIL
        sel_fail = MagicMock()
        sel_fail.search.side_effect = RuntimeError("COM E_FAIL: La méthode Search a échoué")

        sub_ref_com = MagicMock(name="SubEdgeRef")
        sub_refs_coll = MagicMock()
        sub_refs_coll.Count = 1
        sub_refs_coll.Item.return_value = sub_ref_com

        psvc = MagicMock()
        psvc.GetSubElements.return_value = sub_refs_coll
        part_mock = MagicMock()
        part_mock.com_object.GetItem.return_value = psvc
        pad_mock = MagicMock()

        out_fb = snapshot_topology_refs(sel_fail, pad_mock, "Topology.Edge,sel", part=part_mock)
        self.assertEqual(len(out_fb), 1)
        self.assertIs(out_fb[0].com_object, sub_ref_com)
        psvc.GetSubElements.assert_called_once_with(pad_mock.com_object, 1, False)

    def test_sketch_absolute_axis_vbscript_fallback(self):
        from pycatia3dx.sketcher.sketch import Sketch

        # Direct COM raises DISP_E_TYPEMISMATCH -> falls back cleanly to VBScript Evaluate
        sk_com = MagicMock()
        sk_com.SetAbsoluteAxisData.side_effect = RuntimeError("DISP_E_TYPEMISMATCH")
        sk_com.GetAbsoluteAxisData.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        # Simulate French/German locale comma decimals returned by VBScript stringification
        sk_com.Application.SystemService.Evaluate.side_effect = [
            True,
            "0,0;0,0;0,0;1,0;0,0;0,0;0,0;0,0;1,0",
        ]

        sk = Sketch(sk_com)
        axis = (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)
        sk.set_absolute_axis_data(axis)
        set_call = sk_com.Application.SystemService.Evaluate.call_args_list[0]
        self.assertEqual(set_call.args[2], "pycatiaSetAxisData")
        self.assertFalse(set_call.args[2].startswith("_"))
        self.assertEqual(set_call.args[3], [sk_com, *axis])

        got = sk.get_absolute_axis_data()
        self.assertEqual(got, axis)
        get_call = sk_com.Application.SystemService.Evaluate.call_args_list[1]
        self.assertEqual(get_call.args[2], "pycatiaGetAxisData")
        self.assertFalse(get_call.args[2].startswith("_"))

    def test_vbscript_blocks_are_valid_and_wrappers_have_fallbacks(self):
        import re
        from pathlib import Path
        from pycatia3dx.annotation.drawing_dimension import DrawingDimension
        from pycatia3dx.drafting.drawing_view import DrawingView
        from pycatia3dx.inertia.inertia import Inertia
        from pycatia3dx.plm_session_builder.plm_new_service import PLMNewService

        pkg_root = Path(__file__).resolve().parents[2] / "pycatia3dx"
        bad_as_type = re.compile(r"\b(?:Dim\s+\w+(?:\([^)]*\))?|\(\s*\w+)\s+As\s+(?:Double|Long|Integer|String|Variant|Plane)\b")
        bad_fn_name = re.compile(r"\bFunction\s+(_\w+)\s*\(")

        for py_file in pkg_root.rglob("*.py"):
            txt = py_file.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r'("""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\')', txt):
                blk = m.group(0)
                if "3DEXPERIENCE Automation Help" in blk or "Function " not in blk:
                    continue
                # Ignore commented-out autogenerated templates
                active_lines = [ln for ln in blk.splitlines() if not ln.strip().startswith("#")]
                active_blk = "\n".join(active_lines)
                if "Function " not in active_blk:
                    continue
                self.assertIsNone(
                    bad_as_type.search(active_blk),
                    f"VBA-only 'As <Type>' found in VBScript block of {py_file.name}",
                )
                self.assertIsNone(
                    bad_fn_name.search(active_blk),
                    f"Leading-underscore VBScript function found in {py_file.name}",
                )

        # 1. DrawingDimension.get_boundary_box must allocate 8 elements: Dim oValues(7)
        dim_com = MagicMock()
        dim_com.Application.SystemService.Evaluate.return_value = (0.0,) * 8
        dim = DrawingDimension(dim_com)
        bbox = dim.get_boundary_box()
        self.assertEqual(len(bbox), 8)
        vb_bbox = dim_com.Application.SystemService.Evaluate.call_args.args[0]
        self.assertIn("Dim oValues(7)", vb_bbox)

        # 2. DrawingView.size must use CATVBScriptLanguage (0), not CATVBALanguage (1)
        view_com = MagicMock()
        view_com.Application.SystemService.Evaluate.return_value = (0.0, 50.0, 0.0, 30.0)
        dv = DrawingView(view_com)
        self.assertEqual(dv.size(), (0.0, 50.0, 0.0, 30.0))
        self.assertEqual(view_com.Application.SystemService.Evaluate.call_args.args[1], 0)

        # 3. Inertia.get_cog_position VBScript fallback must have no VBA 'As Double'
        in_com = MagicMock()
        in_com.GetCOGPosition.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        in_com.Application.SystemService.Evaluate.return_value = (1.0, 2.0, 3.0)
        inertia = Inertia(in_com)
        self.assertEqual(inertia.get_cog_position(), (1.0, 2.0, 3.0))
        vb_cog = in_com.Application.SystemService.Evaluate.call_args.args[0]
        self.assertNotIn("As Double", vb_cog)

        # 4. PLMNewService.plm_create falls back to VBScript when direct PLMCreate raises
        plm_com = MagicMock()
        plm_com.PLMCreate.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        ed_com = MagicMock(name="CreatedEditorCOM")
        plm_com.Application.SystemService.Evaluate.return_value = ed_com
        svc = PLMNewService(plm_com)
        ed = svc.plm_create("3DShape")
        self.assertIs(ed.com_object, ed_com)

    def test_system_service_execute_script_and_run_macro_file(self):
        import tempfile
        from pycatia3dx import CATScriptLanguage, CatScriptLibraryType
        from pycatia3dx.ecosystem.universal_client import UniversalClientController
        from pycatia3dx.system.system_service import SystemService

        # Direct SystemService.execute_script converts tuple parameters to list
        ss_com = MagicMock()
        ss_com.ExecuteScript.return_value = "ok"
        ss = SystemService(ss_com)
        res = ss.execute_script(r"C:\macros", CatScriptLibraryType.catScriptLibraryTypeDirectory, "m.catvbs", "CATMain", (1, 2))
        self.assertEqual(res, "ok")
        ss_com.ExecuteScript.assert_called_once_with(
            r"C:\macros", CatScriptLibraryType.catScriptLibraryTypeDirectory, "m.catvbs", "CATMain", [1, 2]
        )

        # UniversalClientController.run_macro_file direct path
        app = MagicMock()
        app.system_service.execute_script.return_value = "direct_ok"
        ctrl = UniversalClientController(application=app)
        arg_obj = MagicMock(com_object=object())
        out = ctrl.run_macro_file(r"C:\macros", "demo.catvbs", "CATMain", [arg_obj])
        self.assertEqual(out, "direct_ok")
        app.system_service.execute_script.assert_called_once_with(
            r"C:\macros",
            CatScriptLibraryType.catScriptLibraryTypeDirectory,
            "demo.catvbs",
            "CATMain",
            [arg_obj.com_object],
        )

        # Directory fallback for .catscript (case-insensitive) and .catvbs
        with tempfile.TemporaryDirectory() as tmp:
            catscript_path = Path(tmp) / "Helper.CATScript"
            catscript_path.write_text("Function CATMain()\nEnd Function\n", encoding="utf-8")
            vbs_path = Path(tmp) / "helper.catvbs"
            vbs_path.write_text("Function CATMain()\nEnd Function\n", encoding="utf-8")

            app_cs = MagicMock()
            app_cs.system_service.execute_script.side_effect = AttributeError("no ExecuteScript")
            app_cs.system_service.evaluate.return_value = "cs_ok"
            ctrl_cs = UniversalClientController(application=app_cs)
            self.assertEqual(ctrl_cs.run_macro_file(tmp, "Helper.CATScript", "CATMain"), "cs_ok")
            cs_call = app_cs.system_service.evaluate.call_args.args
            self.assertEqual(cs_call[1], CATScriptLanguage.CATBasicScriptLanguage)
            self.assertEqual(cs_call[2], "CATMain")

            app_vbs = MagicMock()
            app_vbs.system_service.execute_script.side_effect = RuntimeError("COM E_FAIL")
            app_vbs.system_service.evaluate.return_value = "vbs_ok"
            ctrl_vbs = UniversalClientController(application=app_vbs)
            self.assertEqual(ctrl_vbs.run_macro_file(tmp, "helper.catvbs", "CATMain"), "vbs_ok")
            vbs_call = app_vbs.system_service.evaluate.call_args.args
            self.assertEqual(vbs_call[1], CATScriptLanguage.CATVBScriptLanguage)
            self.assertEqual(vbs_call[2], "CATMain")

    def test_knowledge_list_and_collection_wrapping(self):
        from pycatia3dx.knowledge_interfaces.knowledge_collection import KnowledgeCollection
        from pycatia3dx.knowledge_interfaces.list import List
        from pycatia3dx.system.any_object import AnyObject

        raw_item1, raw_item2 = MagicMock(name="raw1"), MagicMock(name="raw2")
        list_com = MagicMock()
        list_com.Count = 2
        list_com.Add.return_value = None
        list_com.Item.side_effect = lambda idx: raw_item1 if idx == 1 else raw_item2

        lst = List(list_com)
        wrapped_arg = AnyObject(raw_item1)
        self.assertIsNone(lst.add(wrapped_arg))
        list_com.Add.assert_called_once_with(raw_item1)

        got_item = lst.item(1)
        self.assertIsInstance(got_item, AnyObject)
        self.assertIs(got_item.com_object, raw_item1)

        list_com.Item.side_effect = lambda idx: raw_item1 if idx == 1 else raw_item2
        got_sub = lst[0]
        self.assertIsInstance(got_sub, AnyObject)
        self.assertIs(got_sub.com_object, raw_item1)

        list_com.Item.side_effect = lambda idx: raw_item1 if idx == 1 else raw_item2
        iterated = list(lst)
        self.assertEqual(len(iterated), 2)
        self.assertTrue(all(isinstance(x, AnyObject) for x in iterated))
        self.assertIs(iterated[0].com_object, raw_item1)
        self.assertIs(iterated[1].com_object, raw_item2)

        kc_com = MagicMock()
        kc_com.Item.return_value = raw_item2
        kc = KnowledgeCollection(kc_com)
        kc_item = kc.item(1)
        self.assertIsInstance(kc_item, AnyObject)
        self.assertIs(kc_item.com_object, raw_item2)

    def test_return_real_object_catia_application_coclass(self):
        from pycatia3dx.helpers import return_real_object
        from pycatia3dx.interfaces.application import Application
        from pycatia3dx.system.any_object import AnyObject

        app_mock = MagicMock()
        app_mock.vba_type_name.return_value = "CATIAApplicationCoClass"
        raw_app_com = MagicMock(name="AppCOM")
        res = return_real_object(app_mock, AnyObject(raw_app_com))
        self.assertIsInstance(res, Application)
        self.assertIs(res.com_object, raw_app_com)

    def test_instance_factory_instantiation_mode_spelling(self):
        from pycatia3dx.mmr_automation_interfaces.instance_factory import InstanceFactory

        class _SpecFactory:
            def __init__(self):
                self.InstantiationMode = "Inside"

        raw = _SpecFactory()
        factory = InstanceFactory(raw)
        self.assertEqual(factory.instantiation_mode, "Inside")
        factory.instantiation_mode = "After"
        self.assertEqual(raw.InstantiationMode, "After")
        self.assertFalse(hasattr(raw, "InstantationMode"))

    def test_print_area_height_fallback_and_float_annotations(self):
        import typing
        from pycatia3dx.drafting.print_area import PrintArea

        # 1. IDL spelling AreaHeigth
        class _HeigthCOM:
            def __init__(self):
                self.AreaHeigth = 100.5

        pa1 = PrintArea(_HeigthCOM())
        self.assertEqual(pa1.area_height, 100.5)
        pa1.area_height = 200.25
        self.assertEqual(pa1.com_object.AreaHeigth, 200.25)

        # 2. Fallback spelling AreaHeight using spec'd mock (no AreaHeigth attr)
        class _HeightOnlySpec:
            AreaHeight = 42.0

        raw_spec = MagicMock(spec=_HeightOnlySpec)
        raw_spec.AreaHeight = 55.5
        pa2 = PrintArea(raw_spec)
        self.assertEqual(pa2.area_height, 55.5)
        pa2.area_height = 88.0
        self.assertEqual(raw_spec.AreaHeight, 88.0)

        # 3. Numeric annotations are float
        for prop_name in ("area_height", "area_low_x", "area_low_y", "area_width"):
            prop = getattr(PrintArea, prop_name)
            g_hints = typing.get_type_hints(prop.fget)
            s_hints = typing.get_type_hints(prop.fset)
            self.assertIs(g_hints["return"], float, f"{prop_name} getter return should be float")
            self.assertIs(s_hints["value"], float, f"{prop_name} setter value should be float")

    def test_base_classes_repr_without_name(self):
        from pycatia3dx.system.cat_base_dispatch import CATBaseDispatch
        from pycatia3dx.system.cat_base_unknown import CATBaseUnknown
        from pycatia3dx.system.i_dispatch import IDispatch
        from pycatia3dx.system_ts.i_unknown import IUnknown

        for cls in (IUnknown, IDispatch, CATBaseUnknown, CATBaseDispatch):
            obj = cls(MagicMock())
            r = repr(obj)
            self.assertIn(cls.__name__.lower(), r.lower())
            named_obj = cls(MagicMock())
            named_obj.name = "DemoObj"
            self.assertIn("DemoObj", repr(named_obj))

    def test_csv_tools_convert_units_error_interpolation(self):
        from pycatia3dx.scripts.csv_tools import convert_units

        with self.assertRaises(FloatingPointError) as ctx:
            convert_units("not_a_number", "mm")
        msg = str(ctx.exception)
        self.assertIn("not_a_number", msg)
        self.assertNotIn("{number}", msg)

    def test_unwrapped_com_setters_targeted_and_repo_ast(self):
        import ast
        from pycatia3dx.drafting.drawing_root import DrawingRoot
        from pycatia3dx.mmr_automation_interfaces.axis_system import AxisSystem
        from pycatia3dx.mmr_automation_interfaces.part import Part
        from pycatia3dx.part.mirror import Mirror
        from pycatia3dx.sketcher.ellipse_2d import Ellipse2D

        # Targeted mock tests
        cases = [
            (Part, "main_body", "MainBody"),
            (DrawingRoot, "active_sheet", "ActiveSheet"),
            (Ellipse2D, "center_point", "CenterPoint"),
            (Mirror, "mirroring_plane", "MirroringPlane"),
            (AxisSystem, "origin_point", "OriginPoint"),
        ]
        for cls, py_prop, com_attr in cases:
            host_com = MagicMock()
            obj = cls(host_com)
            raw_val = object()
            wrapped_val = MagicMock(com_object=raw_val)
            setattr(obj, py_prop, wrapped_val)
            self.assertIs(getattr(host_com, com_attr), raw_val, f"{cls.__name__}.{py_prop} did not unwrap .com_object")
            setattr(obj, py_prop, raw_val)
            self.assertIs(getattr(host_com, com_attr), raw_val, f"{cls.__name__}.{py_prop} did not accept raw COM")

        # AST regression test across entire pycatia3dx/ tree
        pkg_root = Path(__file__).resolve().parents[2] / "pycatia3dx"
        enum_classes: set[str] = set()
        com_wrapper_classes: set[str] = set()
        parsed_files: list[tuple[str, ast.Module]] = []

        for py_file in sorted(pkg_root.rglob("*.py")):
            if "__pycache__" in py_file.parts:
                continue
            rel = str(py_file.relative_to(pkg_root.parent))
            tree = ast.parse(py_file.read_text(encoding="utf-8", errors="replace"), filename=str(py_file))
            parsed_files.append((rel, tree))
            for n in tree.body:
                if isinstance(n, ast.ClassDef):
                    bases = [ast.unparse(b) for b in n.bases]
                    if any("Enum" in b for b in bases):
                        enum_classes.add(n.name)
                    elif not any("Exception" in b or "Error" in b for b in bases):
                        if not rel.startswith("pycatia3dx\\types\\") and not rel.startswith("pycatia3dx/types/"):
                            com_wrapper_classes.add(n.name)

        unwrapped_setters: list[str] = []
        for rel, tree in parsed_files:
            if rel.startswith(("pycatia3dx\\ecosystem\\", "pycatia3dx/ecosystem/", "pycatia3dx\\types\\", "pycatia3dx/types/")):
                continue
            for cls in tree.body:
                if not isinstance(cls, ast.ClassDef):
                    continue
                for fn in cls.body:
                    if not isinstance(fn, ast.FunctionDef) or fn.name.startswith("__"):
                        continue
                    param_types = {}
                    for a in fn.args.args[1:]:
                        if a.annotation:
                            ann_s = ast.unparse(a.annotation)
                            if ann_s in com_wrapper_classes and ann_s not in enum_classes:
                                param_types[a.arg] = ann_s
                    if not param_types:
                        continue
                    reassigned = set()
                    for sub in ast.walk(fn):
                        if isinstance(sub, ast.Assign):
                            for t in sub.targets:
                                if isinstance(t, ast.Name) and t.id in param_types:
                                    reassigned.add(t.id)
                    for sub in ast.walk(fn):
                        if isinstance(sub, ast.Assign):
                            for t in sub.targets:
                                if (
                                    isinstance(t, ast.Attribute)
                                    and isinstance(t.value, ast.Attribute)
                                    and t.value.attr == "com_object"
                                    and isinstance(sub.value, ast.Name)
                                    and sub.value.id in param_types
                                    and sub.value.id not in reassigned
                                ):
                                    unwrapped_setters.append(f"{rel}:{sub.lineno} {cls.name}.{fn.name}")

        self.assertEqual(unwrapped_setters, [], f"Unwrapped COM setters found: {unwrapped_setters}")

    def test_measure_item_set_axis_and_set_selection(self):
        from pycatia3dx.measure.measure_item import MeasureItem

        vals12 = (0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1)
        floats12 = tuple(float(v) for v in vals12)

        # set_axis_system_on_measure: validation, direct, VBScript fallback
        mi_com = MagicMock()
        mi = MeasureItem(mi_com)
        with self.assertRaises(ValueError):
            mi.set_axis_system_on_measure((0.0, 1.0, 2.0))

        mi.set_axis_system_on_measure(vals12)
        mi_com.SetAxisSystemOnMeasure.assert_called_once_with(floats12)

        mi_com_fb = MagicMock()
        mi_com_fb.SetAxisSystemOnMeasure.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        mi_fb = MeasureItem(mi_com_fb)
        mi_fb.set_axis_system_on_measure(vals12)
        eval_call = mi_com_fb.Application.SystemService.Evaluate.call_args.args
        self.assertEqual(eval_call[1], 0)
        self.assertEqual(eval_call[2], "pycatiaArrayIn")
        self.assertEqual(eval_call[3], [mi_com_fb, *floats12])

        # set_selection: unwrap .com_object, direct, VBScript fallback
        raw1, raw2 = object(), object()
        s1 = MagicMock(com_object=raw1)
        mi_sel_com = MagicMock()
        mi_sel = MeasureItem(mi_sel_com)
        mi_sel.set_selection((s1, raw2))
        mi_sel_com.SetSelection.assert_called_once_with((raw1, raw2))

        mi_sel_fb_com = MagicMock()
        mi_sel_fb_com.SetSelection.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        mi_sel_fb = MeasureItem(mi_sel_fb_com)
        mi_sel_fb.set_selection((s1, raw2))
        eval_sel = mi_sel_fb_com.Application.SystemService.Evaluate.call_args.args
        self.assertEqual(eval_sel[1], 0)
        self.assertEqual(eval_sel[2], "pycatiaArrayIn")
        self.assertEqual(eval_sel[3], [mi_sel_fb_com, raw1, raw2])

    def test_safearray_methods_direct_and_vbscript_fallback(self):
        from pycatia3dx.drafting.drawing_service import DrawingService
        from pycatia3dx.mmr_automation_interfaces.axis_system import AxisSystem
        from pycatia3dx.mode.position import Position
        from pycatia3dx.part.draft_domain import DraftDomain
        from pycatia3dx.part.prism import Prism
        from pycatia3dx.sketcher.circle_2d import Circle2D
        from pycatia3dx.sketcher.curve_2d import Curve2D
        from pycatia3dx.sketcher.point_2d import Point2D

        # (cls, method, com_method, call_args, direct_return, fallback_return)
        cases = [
            # Formerly tuple-arg
            (Curve2D, "get_point_at_param", "GetPointAtParam", (0.5,), [1.0, 2.0], (3.0, 4.0)),
            (DraftDomain, "get_pulling_direction", "GetPullingDirection", (), [0.0, 0.0, 1.0], (0.0, 1.0, 0.0)),
            (DrawingService, "standard_names_list", "StandardNamesList", (), ["ISO", "ANSI"], ("DIN", "JIS")),
            (Position, "get_abs_components", "GetAbsComponents", (), list(range(12)), tuple(float(i) for i in range(12))),
            # Formerly zero-arg
            (Circle2D, "get_center", "GetCenter", (), [5.0, 6.0], (7.0, 8.0)),
            (Point2D, "get_coordinates", "GetCoordinates", (), [1.5, 2.5], (3.5, 4.5)),
            (Prism, "get_direction", "GetDirection", (), [1.0, 0.0, 0.0], (0.0, 0.0, 1.0)),
            (AxisSystem, "get_origin", "GetOrigin", (), [10.0, 20.0, 30.0], (1.0, 2.0, 3.0)),
        ]
        for cls, py_meth, com_meth, args, direct_ret, fb_ret in cases:
            # 1. Direct COM fast-path
            com_ok = MagicMock()
            if cls is DrawingService:
                com_ok.NumberOfStandards = len(fb_ret)
            getattr(com_ok, com_meth).return_value = direct_ret
            res_ok = getattr(cls(com_ok), py_meth)(*args)
            self.assertEqual(res_ok, tuple(direct_ret), f"{cls.__name__}.{py_meth} direct path failed")
            com_ok.Application.SystemService.Evaluate.assert_not_called()

            # 2. VBScript fallback on DISP_E_BADPARAMCOUNT
            com_fb = MagicMock()
            if cls is DrawingService:
                com_fb.NumberOfStandards = len(fb_ret)
            getattr(com_fb, com_meth).side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
            com_fb.Application.SystemService.Evaluate.return_value = list(fb_ret)
            res_fb = getattr(cls(com_fb), py_meth)(*args)
            self.assertEqual(res_fb, tuple(fb_ret), f"{cls.__name__}.{py_meth} fallback failed")
            ev_args = com_fb.Application.SystemService.Evaluate.call_args.args
            self.assertEqual(ev_args[1], 0, f"{cls.__name__}.{py_meth} must use VBScript lang=0")
            self.assertFalse(ev_args[2].startswith("_"), f"{cls.__name__}.{py_meth} fn name starts with '_'")

    def test_no_type_checking_only_runtime_uses(self):
        import ast

        pkg_root = Path(__file__).resolve().parents[2] / "pycatia3dx"
        tc_runtime_bugs: list[dict] = []

        for p in sorted(pkg_root.rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            rel = str(p.relative_to(pkg_root.parent))
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"), filename=str(p))

            tc_names: set[str] = set()
            runtime_defs: set[str] = set()

            for stmt in tree.body:
                if isinstance(stmt, ast.If) and ast.unparse(stmt.test) == "TYPE_CHECKING":
                    for sub in ast.walk(stmt):
                        if isinstance(sub, ast.ImportFrom):
                            for a in sub.names:
                                tc_names.add(a.asname or a.name)
                        elif isinstance(sub, ast.Import):
                            for a in sub.names:
                                tc_names.add(a.asname or a.name.split(".")[0])
                else:
                    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        runtime_defs.add(stmt.name)
                    elif isinstance(stmt, ast.ImportFrom):
                        for a in stmt.names:
                            runtime_defs.add(a.asname or a.name)
                    elif isinstance(stmt, ast.Import):
                        for a in stmt.names:
                            runtime_defs.add(a.asname or a.name.split(".")[0])

            tc_only = tc_names - runtime_defs
            if not tc_only:
                continue

            has_future_annotations = any(
                isinstance(s, ast.ImportFrom)
                and s.module == "__future__"
                and any(a.name == "annotations" for a in s.names)
                for s in tree.body
            )

            def collect_local_defs(fn_node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
                defs = {a.arg for a in fn_node.args.posonlyargs + fn_node.args.args + fn_node.args.kwonlyargs}
                if fn_node.args.vararg:
                    defs.add(fn_node.args.vararg.arg)
                if fn_node.args.kwarg:
                    defs.add(fn_node.args.kwarg.arg)
                for stmt in fn_node.body:
                    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        defs.add(stmt.name)
                        continue
                    for sub in ast.walk(stmt):
                        if isinstance(sub, ast.ImportFrom):
                            for a in sub.names:
                                defs.add(a.asname or a.name)
                        elif isinstance(sub, ast.Import):
                            for a in sub.names:
                                defs.add(a.asname or a.name.split(".")[0])
                        elif isinstance(sub, ast.Assign):
                            for t in sub.targets:
                                if isinstance(t, ast.Name):
                                    defs.add(t.id)
                return defs

            def scan_fn(fn_node: ast.FunctionDef | ast.AsyncFunctionDef, outer_defs: set[str]) -> None:
                cur_defs = outer_defs | collect_local_defs(fn_node)

                def scan_runtime(expr_or_stmt):
                    if isinstance(expr_or_stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        for d in expr_or_stmt.decorator_list:
                            scan_runtime(d)
                        for d in expr_or_stmt.args.defaults:
                            scan_runtime(d)
                        for d in expr_or_stmt.args.kw_defaults:
                            if d is not None:
                                scan_runtime(d)
                        if not has_future_annotations:
                            for a in (
                                expr_or_stmt.args.posonlyargs
                                + expr_or_stmt.args.args
                                + expr_or_stmt.args.kwonlyargs
                            ):
                                if a.annotation:
                                    scan_runtime(a.annotation)
                            if expr_or_stmt.returns:
                                scan_runtime(expr_or_stmt.returns)
                        scan_fn(expr_or_stmt, cur_defs)
                        return
                    if isinstance(expr_or_stmt, ast.AnnAssign):
                        if not has_future_annotations and expr_or_stmt.annotation:
                            scan_runtime(expr_or_stmt.annotation)
                        if expr_or_stmt.value:
                            scan_runtime(expr_or_stmt.value)
                        return
                    if isinstance(expr_or_stmt, ast.Name) and isinstance(expr_or_stmt.ctx, ast.Load):
                        if expr_or_stmt.id in tc_only and expr_or_stmt.id not in cur_defs:
                            tc_runtime_bugs.append({
                                "file": rel,
                                "func": fn_node.name,
                                "line": expr_or_stmt.lineno,
                                "name": expr_or_stmt.id,
                            })
                        return
                    for child in ast.iter_child_nodes(expr_or_stmt):
                        scan_runtime(child)

                for s in fn_node.body:
                    scan_runtime(s)

            for stmt in tree.body:
                if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    scan_fn(stmt, set())
                elif isinstance(stmt, ast.ClassDef):
                    for member in stmt.body:
                        if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            scan_fn(member, set())

        self.assertEqual(tc_runtime_bugs, [], f"TYPE_CHECKING-only runtime uses found: {tc_runtime_bugs}")

    def test_drafting_upgraded_layout_dimensions_and_monochrome_pdf(self):
        import tempfile
        from pycatia3dx.ecosystem.drafting_helper import TechnicalDrawingBuilder
        from pycatia3dx.interfaces.enums import CatPrintColor

        app = MagicMock()
        editor = MagicMock()
        drw_root = MagicMock()
        sheet = drw_root.active_sheet
        sheet.scale = 1.0
        sheet.orientation = 1

        # Build 4 mock generative views (Front, Side, Top, Iso)
        def _make_view_com(vname, xmin, xmax, ymin, ymax, ax, ay, scale=0.5, dims=()):
            vc = MagicMock()
            vc.Name = vname
            vc.xAxisData = ax
            vc.yAxisData = ay
            vc.Scale = scale
            vc.LockStatus = False
            vc.Size.return_value = (xmin, xmax, ymin, ymax)
            vc.Application.SystemService.Evaluate.return_value = (xmin, xmax, ymin, ymax)
            vc.Dimensions.Count = len(dims)
            vc.Dimensions.Item.side_effect = lambda i, _d=dims: _d[i - 1]
            return vc

        # 1 horizontal dim (val=100), 1 vertical dim (val=40), 1 radial dim (R10)
        d_h = MagicMock()
        d_h.DimType = 0
        d_h.GetValue.return_value.Value = 100.0
        d_h.Application.SystemService.Evaluate.return_value = (-10.0, -5.0, 10.0, -5.0, -10.0, 2.0, 10.0, 2.0)

        d_v = MagicMock()
        d_v.DimType = 0
        d_v.GetValue.return_value.Value = 40.0
        d_v.Application.SystemService.Evaluate.return_value = (15.0, -4.0, 15.0, 8.0, 8.0, -4.0, 8.0, 8.0)

        d_r = MagicMock()
        d_r.DimType = 5
        d_r.GetValue.return_value.Value = 10.0
        d_r.Application.SystemService.Evaluate.return_value = (-12.0, 10.0, -2.0, 10.0, -12.0, 16.0, -2.0, 16.0)

        v_front_c = _make_view_com("FRONT", 60.0, 120.0, 140.0, 170.0, 90.0, 155.0, scale=0.5, dims=[d_h, d_v, d_r])
        v_iso_c = _make_view_com("ISOMETRIC", 170.0, 220.0, 80.0, 120.0, 195.0, 100.0, scale=0.5, dims=[])

        sheet.views.count = 4
        view_items = [MagicMock(), MagicMock(), MagicMock(com_object=v_front_c), MagicMock(com_object=v_iso_c)]
        sheet.views.item.side_effect = lambda idx: view_items[idx - 1]

        builder = TechnicalDrawingBuilder(app, editor, drw_root, MagicMock(), width=297.0, height=210.0)
        # Ensure set_dimensions_color calls GetDimExtLine (not GetExtLine) and override inheritance=0
        from pycatia3dx.annotation.drawing_dimension import DrawingDimension
        from pycatia3dx.drafting.drawing_view import DrawingView

        kept = builder.generate_and_arrange_dimensions(
            exclude_views=[DrawingView(v_iso_c)],
            color_black=True,
        )
        self.assertEqual(len(kept), 3)
        # Verify horizontal dim was moved outside ly0 (model -30.0) in view-local coords, not inside (-15.0)
        moved_h = d_h.MoveValue.call_args.args
        self.assertLess(moved_h[1], -30.0)
        # Verify vertical dim was moved outside lx1 (model +60.0)
        moved_v = d_v.MoveValue.call_args.args
        self.assertGreater(moved_v[0], 60.0)
        # Verify GetDimExtLine was called and color was overridden with inheritance=0
        d_h.GetDimExtLine.assert_called()
        editor.selection.vis_properties.set_real_color.assert_called_with(0, 0, 0, 0)

        # Verify monochrome PDF export sets CatPrintColor.catColorMonochrome
        with tempfile.TemporaryDirectory() as tmp:
            out_pdf = Path(tmp) / "test.pdf"
            builder.export_pdf(out_pdf, monochrome=True)
            self.assertEqual(sheet.page_setup.color, CatPrintColor.catColorMonochrome)
            sheet.print_to_file.assert_called_once_with(str(out_pdf.resolve()))

    def test_open_part_never_pollutes_populated_product(self):
        from pycatia3dx.ecosystem.core_helpers import open_part_in_physical_product

        # Populated active 3D Part (RepInstances.Count == 1, non-empty MainBody)
        # must NOT receive an inserted child 3D Part in Step 2!
        app = MagicMock()
        app.windows.count = 1
        app.get_workbench_id.return_value = "PrsConfiguration"
        app.system_configuration.release = 428
        app.system_service.get_message.return_value = "3D Part"

        ed_cur = MagicMock()
        app.active_editor = ed_cur
        ps_com = MagicMock()
        ed_cur.get_service.return_value = MagicMock(com_object=ps_com)
        vr_com = ps_com.RootOccurrence.ReferenceRootOccurrenceOf
        vr_com.RepInstances.Count = 1
        vr_com.Instances.Count = 0
        existing_part = MagicMock()
        existing_part.MainBody.Shapes.Count = 3  # Non-empty!
        vr_com.RepInstances.Item.return_value.ReferenceInstanceOf.GetItem.return_value = existing_part

        dx = MagicMock()
        ed_new = MagicMock()
        new_part_com = MagicMock()
        new_part_com.MainBody = MagicMock()
        ed_new.active_com_object = new_part_com
        dx.client.create_plm_entity.return_value = ed_new

        ed_out, p_out = open_part_in_physical_product(dx, app, reuse_empty=True)
        self.assertIs(ed_out, ed_new)
        self.assertIs(p_out.com_object, new_part_com)
        app.start_command.assert_not_called()

    def test_full_library_audit_fixes_p0_p1_p2_p3(self):
        import ast
        from pycatia3dx.annotation.drawing_arrow import DrawingArrow
        from pycatia3dx.annotation.drawing_dim_line import DrawingDimLine
        from pycatia3dx.annotation.drawing_text import DrawingText
        from pycatia3dx.drafting.drawing_gen_view_properties import DrawingGenViewProperties
        from pycatia3dx.exceptions import CATIAApplicationException
        from pycatia3dx.hybrid_shapes.hybrid_shape_connect import HybridShapeConnect
        from pycatia3dx.hybrid_shapes.hybrid_shape_factory import HybridShapeFactory
        from pycatia3dx.hybrid_shapes.hybrid_shape_inverse import HybridShapeInverse
        from pycatia3dx.hybrid_shapes.hybrid_shape_line_bi_tangent import HybridShapeLineBiTangent
        from pycatia3dx.interfaces.viewer_2d import Viewer2D
        from pycatia3dx.interfaces.viewer_3d import Viewer3D
        from pycatia3dx.interfaces.viewpoint_3d import ViewPoint3D
        from pycatia3dx.interfaces.window import Window
        from pycatia3dx.measure.measurable_between import MeasurableBetween
        from pycatia3dx.measure.measures import Measures
        from pycatia3dx.mmr_automation_interfaces.axis_system import AxisSystem
        from pycatia3dx.mode.reference import Reference
        from pycatia3dx.plm_session_builder.plm_open_service import PLMOpenService
        from pycatia3dx.system.any_object import AnyObject

        # P0-1: HybridShapeFactory.add_new_position_transform calls AddNewPositionTransfo
        hsf_com = MagicMock()
        HybridShapeFactory(hsf_com).add_new_position_transform(0)
        hsf_com.AddNewPositionTransfo.assert_called_once_with(0)
        hsf_com.AddNewPositionTransform.assert_not_called()

        # P0-2: Alias-based setters in hybrid_shapes unwrap .com_object
        raw_ref = object()
        ref = Reference(raw_ref)
        inv_com = MagicMock()
        HybridShapeInverse(inv_com).element = ref
        self.assertIs(inv_com.Element, raw_ref)

        conn_com = MagicMock()
        hc = HybridShapeConnect(conn_com)
        hc.base_curve = ref
        hc.first_curve = ref
        hc.first_point = ref
        hc.second_curve = ref
        hc.second_point = ref
        for attr in ("BaseCurve", "FirstCurve", "FirstPoint", "SecondCurve", "SecondPoint"):
            self.assertIs(getattr(conn_com, attr), raw_ref)

        bt_com = MagicMock()
        hbt = HybridShapeLineBiTangent(bt_com)
        hbt.curve1 = ref
        hbt.element2 = ref
        hbt.support = ref
        for attr in ("Curve1", "Element2", "Support"):
            self.assertIs(getattr(bt_com, attr), raw_ref)

        # P0-3: CATIAApplicationException preserves str(exc) and exc.args
        err = CATIAApplicationException("boom")
        self.assertEqual(str(err), "boom")
        self.assertEqual(err.message, "boom")
        self.assertEqual(err.args, ("boom",))

        # P1-1: Window.active_viewer downcasts to Viewer3D / Viewer2D
        win3_com = MagicMock()
        raw_v3 = MagicMock()
        raw_v3.Viewpoint3D = MagicMock()
        win3_com.ActiveViewer = raw_v3
        self.assertIsInstance(Window(win3_com).active_viewer, Viewer3D)

        win2_com = MagicMock()
        raw_v2 = MagicMock(spec=["Viewpoint2D", "Name"])
        win2_com.ActiveViewer = raw_v2
        self.assertIsInstance(Window(win2_com).active_viewer, Viewer2D)

        # P1-2: ViewPoint3D.get_origin & put_origin VBScript fallback
        vp_com = MagicMock()
        vp_com.GetOrigin.side_effect = RuntimeError("ByRef")
        vp_com.PutOrigin.side_effect = RuntimeError("Type mismatch")
        vp_com.Application.SystemService.Evaluate.return_value = (1.0, 2.0, 3.0)
        vp = ViewPoint3D(vp_com)
        self.assertEqual(vp.get_origin(), (1.0, 2.0, 3.0))
        vp.put_origin((4.0, 5.0, 6.0))
        self.assertEqual(vp_com.Application.SystemService.Evaluate.call_args.args[2], "pycatiaArrayIn")

        # P1-2: DrawingGenViewProperties.retrieve_bck_color_property_for_op
        gvp_com = MagicMock()
        gvp_com.RetrieveBckColorPropertyForOp.side_effect = RuntimeError("ByRef")
        gvp_com.Application.SystemService.Evaluate.return_value = (255, 128, 0)
        self.assertEqual(DrawingGenViewProperties(gvp_com).retrieve_bck_color_property_for_op(True), (255, 128, 0))

        # P1-3: DrawingDimLine.get_geom_info uses call_variant_out_method (not unsized Dim out_arr())
        dl_com = MagicMock()
        dl_com.GetGeomInfo.side_effect = RuntimeError("ByRef")
        dl_com.Application.SystemService.Evaluate.return_value = (0.0, 0.0, 10.0, 0.0)
        self.assertEqual(DrawingDimLine(dl_com).get_geom_info(), (0.0, 0.0, 10.0, 0.0))

        # P2-1: ByRef bridges return typed tuples/wrappers without mutating args
        arr_com = MagicMock()
        arr_com.Application.SystemService.Evaluate.return_value = (12.5, 34.5)
        self.assertEqual(DrawingArrow(arr_com).get_point(1), (12.5, 34.5))

        mb_com = MagicMock()
        mb_com.Application.SystemService.Evaluate.return_value = (5.0, 1.0, 2.0, 3.0)
        self.assertEqual(MeasurableBetween(mb_com).distance_min_to_point(1.0, 2.0, 3.0), (5.0, 1.0, 2.0, 3.0))

        raw_ed = MagicMock(name="EditorCOM")
        open_com = MagicMock()
        open_com.Application.SystemService.Evaluate.return_value = raw_ed
        opened_ed = PLMOpenService(open_com).plm_open_in_new_window(MagicMock(com_object=object()))
        self.assertIs(opened_ed.com_object, raw_ed)

        ax_com = MagicMock()
        a1, a2, a3 = MagicMock(), MagicMock(), MagicMock()
        ax_com.Application.SystemService.Evaluate.return_value = (a1, a2, a3)
        ea = AxisSystem(ax_com).get_euler_angles()
        self.assertEqual(tuple(x.com_object for x in ea), (a1, a2, a3))

        # P2-2: Raw COM returners now wrap in AnyObject
        dt_com = MagicMock()
        raw_p = object()
        dt_com.GetParameterLink.return_value = raw_p
        res_p = DrawingText(dt_com).get_parameter_link(1)
        self.assertIsInstance(res_p, AnyObject)
        self.assertIs(res_p.com_object, raw_p)

        m_com = MagicMock()
        m_com.Item.return_value = raw_p
        self.assertIsInstance(Measures(m_com).item(1), AnyObject)

        # Guard: on R2027x (release >= 429), open_part_in_physical_product NEVER calls PLMCreate("3DPart"),
        # _ensure_prd_workbench skips leaf 3DPart windows, and _close_window_silently suppresses Save popups
        from pycatia3dx.ecosystem.core_helpers import (
            _close_window_silently,
            _ensure_prd_workbench,
            open_part_in_physical_product,
        )

        app429 = MagicMock()
        app429.windows.count = 1
        app429.get_workbench_id.return_value = "Assembly"
        app429.system_configuration.release = 429
        app429.system_service.get_message.return_value = "3D Part"
        leaf_ps = MagicMock()
        leaf_ps.RootOccurrence.ReferenceRootOccurrenceOf.RepInstances.Count = 1
        leaf_ps.RootOccurrence.ReferenceRootOccurrenceOf.Instances.Count = 0
        app429.active_editor.get_service.return_value = MagicMock(com_object=leaf_ps)
        dx429 = MagicMock()
        dx429.client.search_plm.return_value = []
        ok_host, _ = _ensure_prd_workbench(dx429, app429, bootstrap_if_empty=True)
        self.assertFalse(ok_host)

        # Verify silent window closing toggles display_file_alerts False -> closes -> restores True
        alert_history = []
        class _AlertApp:
            def __init__(self):
                self._a = True
            @property
            def display_file_alerts(self):
                return self._a
            @display_file_alerts.setter
            def display_file_alerts(self, v):
                self._a = v
                alert_history.append(v)
        alert_app = _AlertApp()
        tmp_win = MagicMock()
        tmp_win.close.side_effect = lambda: alert_history.append("CLOSE")
        _close_window_silently(alert_app, tmp_win)
        self.assertEqual(alert_history, [False, "CLOSE", True])

        ed_shape = MagicMock()
        p_shape = MagicMock()
        p_shape.MainBody = MagicMock()
        ed_shape.active_com_object = p_shape
        dx429.client.create_plm_entity.return_value = ed_shape
        open_part_in_physical_product(dx429, app429, reuse_empty=False)
        for call in dx429.client.create_plm_entity.call_args_list:
            self.assertNotEqual(call.args[0], "3DPart")

        # Crash-safety guard: MeasureItem.get_selection / MeasureBetween.get_*_selection never call 0-arg COM GetSelection()
        from pycatia3dx.measure.measure_service import MeasureService

        ms_com = MagicMock()
        mi_raw = MagicMock()
        ms_com.GetMeasureItem.return_value = mi_raw
        ms = MeasureService(ms_com)
        mi_obj = ms.get_measure_item((ref,))
        self.assertEqual(mi_obj.get_selection(), (ref,))
        mi_raw.GetSelection.assert_not_called()

        mb_raw = MagicMock()
        ms_com.GetMeasureBetween.return_value = mb_raw
        mb_obj = ms.get_measure_between((ref,), (ref,))
        self.assertEqual(mb_obj.get_first_selection(), (ref,))
        self.assertEqual(mb_obj.get_second_selection(), (ref,))
        mb_raw.GetFirstSelection.assert_not_called()
        mb_raw.GetSecondSelection.assert_not_called()

        # Permanent AST guard: ZERO alias-unwrapped Reference setters across all pycatia3dx modules
        pkg_root = Path(__file__).resolve().parents[2] / "pycatia3dx"
        bad_alias_setters = []
        for p in sorted(pkg_root.rglob("*.py")):
            src = p.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(src, filename=str(p))
            for node in tree.body:
                if not isinstance(node, ast.ClassDef):
                    continue
                for item in node.body:
                    if not isinstance(item, ast.FunctionDef):
                        continue
                    is_setter = any(isinstance(d, ast.Attribute) and d.attr == "setter" for d in item.decorator_list)
                    if is_setter and len(item.args.args) >= 2 and item.args.args[1].annotation is not None:
                        ann = ast.unparse(item.args.args[1].annotation)
                        if ann == "Reference":
                            bsrc = ast.get_source_segment(src, item) or ""
                            if ".com_object" not in bsrc and '"com_object"' not in bsrc and "unwrap_com_arg" not in bsrc:
                                bad_alias_setters.append((p.name, node.name, item.name))
        self.assertEqual(bad_alias_setters, [], f"Alias-unwrapped Reference setters found: {bad_alias_setters}")


if __name__ == "__main__":
    unittest.main()
