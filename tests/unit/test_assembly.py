"""Comprehensive offline mocked unit tests for Assembly Design, DMU, positioning,
product structure, Engineering Connections, Interference, and Sectioning in 3DXPYAM.

Compatible with both ``python -m unittest discover -s tests/unit`` and ``pytest``.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch


REPO_ROOT = Path(__file__).resolve().parents[2]


class TestPositioningAndPLMFixes(unittest.TestCase):
    def test_move_apply_direct_fallback_and_validation(self):
        from pycatia3dx.mode.move import Move

        vals = [1, 0, 0, 0, 1, 0, 0, 0, 1, 10, 20, 30]
        floats = tuple(float(v) for v in vals)

        # Validation
        mv_bad = Move(MagicMock())
        with self.assertRaises(ValueError):
            mv_bad.apply((1.0, 2.0, 3.0))

        # Direct path
        mv_com = MagicMock()
        Move(mv_com).apply(vals)
        mv_com.Apply.assert_called_once_with(floats)

        # VBScript fallback
        mv_fb_com = MagicMock()
        mv_fb_com.Apply.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        Move(mv_fb_com).apply(vals)
        ev = mv_fb_com.Application.SystemService.Evaluate.call_args.args
        self.assertEqual(ev[1], 0)
        self.assertEqual(ev[2], "pycatiaArrayIn")
        self.assertEqual(ev[3], [mv_fb_com, *floats])

    def test_position_set_components_and_abs_direct_fallback_validation(self):
        from pycatia3dx.mode.position import Position

        vals = [0, -1, 0, 1, 0, 0, 0, 0, 1, 5, 6, 7]
        floats = tuple(float(v) for v in vals)

        for py_method, com_method in (
            ("set_components", "SetComponents"),
            ("set_abs_components", "SetAbsComponents"),
        ):
            # Validation
            pos_bad = Position(MagicMock())
            with self.assertRaises(ValueError):
                getattr(pos_bad, py_method)((1.0, 2.0))

            # Direct path
            com_ok = MagicMock()
            getattr(Position(com_ok), py_method)(vals)
            getattr(com_ok, com_method).assert_called_once_with(floats)

            # VBScript fallback
            com_fb = MagicMock()
            getattr(com_fb, com_method).side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
            getattr(Position(com_fb), py_method)(vals)
            ev = com_fb.Application.SystemService.Evaluate.call_args.args
            self.assertEqual(ev[1], 0)
            self.assertEqual(ev[2], "pycatiaArrayIn")
            self.assertEqual(ev[3], [com_fb, *floats])

    def test_plm_product_service_compose_link_direct_and_vbscript(self):
        from pycatia3dx.system.any_object import AnyObject
        from pycatia3dx.vpm_editor_context.plm_product_service import PLMProductService

        occ_raw, rep_raw, ref_raw, link_raw = object(), object(), object(), MagicMock(name="LinkCOM")
        occ_wrap = MagicMock(com_object=occ_raw)
        rep_wrap = MagicMock(com_object=rep_raw)
        ref_wrap = MagicMock(com_object=ref_raw)

        # Direct path with wrappers and None
        ps_com = MagicMock()
        ps_com.ComposeLink.return_value = link_raw
        ps = PLMProductService(ps_com)
        res = ps.compose_link(occ_wrap, rep_wrap, ref_wrap)
        self.assertIsInstance(res, AnyObject)
        self.assertIs(res.com_object, link_raw)
        ps_com.ComposeLink.assert_called_once_with(occ_raw, rep_raw, ref_raw)

        # VBScript fallback with None -> Nothing binding
        ps_fb_com = MagicMock()
        ps_fb_com.ComposeLink.side_effect = RuntimeError("DISP_E_TYPEMISMATCH")
        ps_fb_com.Application.SystemService.Evaluate.return_value = link_raw
        res_fb = PLMProductService(ps_fb_com).compose_link(occ_wrap, None, ref_raw)
        self.assertIsInstance(res_fb, AnyObject)
        self.assertIs(res_fb.com_object, link_raw)
        vb_code, lang, fn_name, params = ps_fb_com.Application.SystemService.Evaluate.call_args.args
        self.assertEqual(lang, 0)
        self.assertIn("Nothing", vb_code)
        self.assertEqual(fn_name, "pycatiaComposeLink")
        self.assertEqual(params, [ps_fb_com, occ_raw, ref_raw])

    def test_typed_vpm_collections_and_no_circular_imports(self):
        from pycatia3dx.mmr_automation_interfaces.part import Part
        from pycatia3dx.product_structure_client.parent_vpm_rep_instances import ParentVPMRepInstances
        from pycatia3dx.product_structure_client.shape_3d import Shape3D
        from pycatia3dx.product_structure_client.vpm_instance import VPMInstance
        from pycatia3dx.product_structure_client.vpm_instances import VPMInstances
        from pycatia3dx.product_structure_client.vpm_publication import VPMPublication
        from pycatia3dx.product_structure_client.vpm_publications import VPMPublications
        from pycatia3dx.product_structure_client.vpm_reference import VPMReference
        from pycatia3dx.product_structure_client.vpm_rep_instance import VPMRepInstance
        from pycatia3dx.eng_connection.eng_connections import EngConnections

        for coll_cls, item_cls in (
            (VPMInstances, VPMInstance),
            (VPMPublications, VPMPublication),
            (ParentVPMRepInstances, VPMRepInstance),
        ):
            r1, r2 = MagicMock(name="item1"), MagicMock(name="item2")
            c_com = MagicMock()
            c_com.Count = 2
            c_com.Item.side_effect = lambda idx: r1 if idx == 1 else r2
            coll = coll_cls(c_com)
            self.assertIsInstance(coll.item(1), item_cls)
            self.assertIsInstance(coll[0], item_cls)
            items = list(coll)
            self.assertEqual(len(items), 2)
            self.assertTrue(all(isinstance(x, item_cls) for x in items))

        # VPMReference.eng_connections & Shape3D.part
        ec_raw = MagicMock(name="EC")
        ref_com = MagicMock()
        ref_com.GetItem.return_value = ec_raw
        ec = VPMReference(ref_com).eng_connections
        self.assertIsInstance(ec, EngConnections)
        self.assertIs(ec.com_object, ec_raw)
        ref_com.GetItem.assert_called_once_with("CATEngConnections")

        part_raw = MagicMock(name="PartCOM")
        s3d_com = MagicMock()
        s3d_com.Part = part_raw
        p = Shape3D(s3d_com).part
        self.assertIsInstance(p, Part)
        self.assertIs(p.com_object, part_raw)

        # Verify zero circular imports across different import orders in fresh interpreters
        for stmt in (
            "import pycatia3dx",
            "from pycatia3dx.eng_connection import EngConnections",
            "from pycatia3dx.plm_interference import InterferenceServices",
            "from pycatia3dx.opns_section import SectionService",
            "from pycatia3dx.product_structure_client.vpm_instances import VPMInstances",
            "from pycatia3dx.product_structure_client.parent_vpm_rep_instances import ParentVPMRepInstances",
            "from pycatia3dx.product_structure_client.vpm_reference import VPMReference",
        ):
            proc = subprocess.run(
                [sys.executable, "-W", "error::SyntaxWarning", "-c", f"import sys; sys.path.insert(0, {str(REPO_ROOT)!r}); {stmt}"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"Import order failed for {stmt!r}:\n{proc.stderr}")

    def test_service_registry_interference_and_section(self):
        from pycatia3dx.opns_section.section_service import SectionService
        from pycatia3dx.plm_interference.interference_services import InterferenceServices
        from pycatia3dx.types.service import editor_service_types, resolve_service_entry

        self.assertEqual(resolve_service_entry("InterferenceServices", editor_service_types), ("InterferenceServices", InterferenceServices))
        self.assertEqual(resolve_service_entry("PLMInterferenceServices", editor_service_types), ("PLMInterferenceServices", InterferenceServices))
        self.assertEqual(resolve_service_entry("SectionService", editor_service_types), ("SectionService", SectionService))

        from pycatia3dx.interfaces.editor import Editor

        ed_com = MagicMock()
        ed_com.GetService.side_effect = lambda name: MagicMock(name=f"SVC_{name}")
        ed = Editor(ed_com)
        self.assertIsInstance(ed.get_service("InterferenceServices"), InterferenceServices)
        self.assertIsInstance(ed.get_service("PLMInterferenceServices"), InterferenceServices)
        self.assertIsInstance(ed.get_service("SectionService"), SectionService)


class TestNewDMUPackages(unittest.TestCase):
    def test_eng_connection_and_assembly_constraints(self):
        from pycatia3dx.eng_connection.assembly_constraint import AssemblyConstraint
        from pycatia3dx.eng_connection.assembly_constraints import AssemblyConstraints
        from pycatia3dx.eng_connection.eng_connection import EngConnection
        from pycatia3dx.eng_connection.eng_connections import EngConnections
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintType, CatEngConnectionType

        raw_t1, raw_t2, raw_ctx = object(), object(), object()
        t1 = MagicMock(com_object=raw_t1)
        t2 = MagicMock(com_object=raw_t2)
        ctx = MagicMock(com_object=raw_ctx)
        conn_raw = MagicMock(name="ConnCOM")

        # EngConnections.add direct + VBScript fallback
        ec_ok = MagicMock()
        ec_ok.Add.return_value = conn_raw
        c = EngConnections(ec_ok).add(CatEngConnectionType.catPlanar, [t1, t2])
        self.assertIsInstance(c, EngConnection)
        self.assertIs(c.com_object, conn_raw)
        ec_ok.Add.assert_called_once_with(int(CatEngConnectionType.catPlanar), (raw_t1, raw_t2))

        ec_fb = MagicMock()
        ec_fb.Add.side_effect = RuntimeError("DISP_E_TYPEMISMATCH")
        ec_fb.Application.SystemService.Evaluate.return_value = conn_raw
        c_fb = EngConnections(ec_fb).add(CatEngConnectionType.catPlanar, [t1, t2])
        self.assertIsInstance(c_fb, EngConnection)
        self.assertEqual(ec_fb.Application.SystemService.Evaluate.call_args.args[1], 0)

        # add_with_context direct + fallback
        ec_ok.AddWithContext.return_value = conn_raw
        c_ctx = EngConnections(ec_ok).add_with_context(CatEngConnectionType.catRigid, [t1, t2], ctx, "RigidCtx")
        self.assertIsInstance(c_ctx, EngConnection)
        ec_ok.AddWithContext.assert_called_once_with(int(CatEngConnectionType.catRigid), (raw_t1, raw_t2), raw_ctx, "RigidCtx")

        ec_fb.AddWithContext.side_effect = RuntimeError("DISP_E_TYPEMISMATCH")
        c_ctx_fb = EngConnections(ec_fb).add_with_context(CatEngConnectionType.catRigid, [t1, t2], ctx, "RigidCtx")
        self.assertIsInstance(c_ctx_fb, EngConnection)

        # remove handles wrapper, int, str
        ec_rm = MagicMock()
        ecs = EngConnections(ec_rm)
        ecs.remove(c)
        ecs.remove(1)
        ecs.remove("Conn.1")
        self.assertEqual([call.args[0] for call in ec_rm.Remove.call_args_list], [conn_raw, 1, "Conn.1"])

        # EngConnection.get_impacted direct + VBScript
        cn_ok = MagicMock()
        cn_ok.GetImpacted.return_value = ("Imp.1", "Ctx.1")
        self.assertEqual(EngConnection(cn_ok).get_impacted(1), ("Imp.1", "Ctx.1"))

        cn_fb = MagicMock()
        cn_fb.GetImpacted.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        cn_fb.Application.SystemService.Evaluate.return_value = ["Imp.2", "Ctx.2"]
        self.assertEqual(EngConnection(cn_fb).get_impacted(1), ("Imp.2", "Ctx.2"))

        # AssemblyConstraints.add direct + VBScript, remove wrapper/int/str
        cst_raw = MagicMock(name="CstCOM")
        ac_ok = MagicMock()
        ac_ok.Add.return_value = cst_raw
        cst = AssemblyConstraints(ac_ok).add(CatAssemblyConstraintType.catContactPlanePlane, [t1, t2])
        self.assertIsInstance(cst, AssemblyConstraint)
        ac_ok.Add.assert_called_once_with(int(CatAssemblyConstraintType.catContactPlanePlane), (raw_t1, raw_t2))

        ac_fb = MagicMock()
        ac_fb.Add.side_effect = RuntimeError("DISP_E_TYPEMISMATCH")
        ac_fb.Application.SystemService.Evaluate.return_value = cst_raw
        cst_fb = AssemblyConstraints(ac_fb).add(CatAssemblyConstraintType.catContactPlanePlane, [t1, t2])
        self.assertIsInstance(cst_fb, AssemblyConstraint)

        ac_rm = MagicMock()
        ac_col = AssemblyConstraints(ac_rm)
        ac_col.remove(cst)
        ac_col.remove(2)
        ac_col.remove("Cst.2")
        self.assertEqual([call.args[0] for call in ac_rm.Remove.call_args_list], [cst_raw, 2, "Cst.2"])

        # AssemblyConstraint.get_support direct + VBScript
        cs_ok = MagicMock()
        cs_ok.GetSupport.return_value = ("Sup.1", "Ctx.1")
        self.assertEqual(AssemblyConstraint(cs_ok).get_support(1), ("Sup.1", "Ctx.1"))

        cs_fb = MagicMock()
        cs_fb.GetSupport.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        cs_fb.Application.SystemService.Evaluate.return_value = ["Sup.2", "Ctx.2"]
        self.assertEqual(AssemblyConstraint(cs_fb).get_support(1, ib_fold=False), ("Sup.2", "Ctx.2"))

    def test_plm_interference_wrappers(self):
        from pycatia3dx.plm_interference.interference_group_objects import InterferenceGroupObjects
        from pycatia3dx.plm_interference.interference_result import InterferenceResult
        from pycatia3dx.plm_interference.interference_services import InterferenceServices
        from pycatia3dx.plm_interference.interference_simulation import InterferenceSimulation

        ref_raw = object()
        ref_w = MagicMock(com_object=ref_raw)
        sim_raw = MagicMock(name="SimCOM")

        # create_interference_simulation & 2 (direct + VBScript)
        svc_ok = MagicMock()
        svc_ok.CreateInterferenceSimulation.return_value = sim_raw
        svc_ok.CreateInterferenceSimulation2.return_value = sim_raw
        self.assertIsInstance(InterferenceServices(svc_ok).create_interference_simulation(ref_w), InterferenceSimulation)
        self.assertIsInstance(InterferenceServices(svc_ok).create_interference_simulation2(ref_w, 1), InterferenceSimulation)

        svc_fb = MagicMock()
        svc_fb.CreateInterferenceSimulation.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        svc_fb.CreateInterferenceSimulation2.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        svc_fb.Application.SystemService.Evaluate.return_value = sim_raw
        self.assertIsInstance(InterferenceServices(svc_fb).create_interference_simulation(ref_w), InterferenceSimulation)
        self.assertIsInstance(InterferenceServices(svc_fb).create_interference_simulation2(ref_w, 1), InterferenceSimulation)

        # InterferenceSimulation out-param methods
        grp_raw = MagicMock(name="GrpCOM")
        sm_ok = MagicMock()
        sm_ok.AddGroupObjects.return_value = grp_raw
        sm_ok.GetGroupObjects.return_value = grp_raw
        sm_ok.GetRuleSetName.return_value = "DefaultRules"
        sm_ok.IsActiveComputeQuantifier.return_value = True
        sm_ok.IsActiveItfSpecificationTypeEngCnx.return_value = False
        sm_ok.IsComputeQuantifierAvailable.return_value = True
        sm = InterferenceSimulation(sm_ok)
        self.assertIsInstance(sm.add_group_objects(), InterferenceGroupObjects)
        self.assertIsInstance(sm.get_group_objects(1), InterferenceGroupObjects)
        self.assertEqual(sm.get_rule_set_name(), "DefaultRules")
        self.assertTrue(sm.is_active_compute_quantifier(1))
        self.assertFalse(sm.is_active_itf_specification_type_eng_cnx(1))
        self.assertTrue(sm.is_compute_quantifier_available(1))

        # VBScript fallback on simulation
        sm_fb = MagicMock()
        sm_fb.GetRuleSetName.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        sm_fb.Application.SystemService.Evaluate.return_value = "FallbackRules"
        self.assertEqual(InterferenceSimulation(sm_fb).get_rule_set_name(), "FallbackRules")

        # InterferenceGroupObjects unwrapping
        raw_p = object()
        wrap_p = MagicMock(com_object=raw_p)
        g_com = MagicMock()
        g = InterferenceGroupObjects(g_com)
        g.add(wrap_p)
        g.add2(raw_p)
        g.remove(wrap_p)
        g.remove2(raw_p)
        g_com.Add.assert_called_once_with(raw_p)
        g_com.Add2.assert_called_once_with(raw_p)
        g_com.Remove.assert_called_once_with(raw_p)
        g_com.Remove2.assert_called_once_with(raw_p)

        # InterferenceResult direct + VBScript
        r_ok = MagicMock()
        r_ok.GetGeometricalValues.return_value = ((1, 2, 3), (4, 5, 6), 5.2)
        r_ok.GetIntersectionVolume.return_value = ((10, 20, 30), 125.5)
        self.assertEqual(
            InterferenceResult(r_ok).get_geometrical_values(),
            ((1.0, 2.0, 3.0), (4.0, 5.0, 6.0), 5.2),
        )
        self.assertEqual(
            InterferenceResult(r_ok).get_intersection_volume(),
            ((10.0, 20.0, 30.0), 125.5),
        )

        r_fb = MagicMock()
        r_fb.GetGeometricalValues.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        r_fb.GetIntersectionVolume.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        r_fb.Application.SystemService.Evaluate.side_effect = [
            [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.5],
            [10.0, 20.0, 30.0, 99.0],
        ]
        self.assertEqual(
            InterferenceResult(r_fb).get_geometrical_values(),
            ((1.0, 2.0, 3.0), (4.0, 5.0, 6.0), 7.5),
        )
        self.assertEqual(
            InterferenceResult(r_fb).get_intersection_volume(),
            ((10.0, 20.0, 30.0), 99.0),
        )

    def test_opns_section_wrappers(self):
        from pycatia3dx.opns_section.section import Section
        from pycatia3dx.opns_section.section_service import SectionService
        from pycatia3dx.opns_section.sectioning_setting_att import SectioningSettingAtt
        from pycatia3dx.system.collection import Collection

        pos12 = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 10.0, 20.0, 30.0)
        sec_com = MagicMock()
        sec_com.GetPosition.return_value = list(pos12)
        sec_com.Markers = MagicMock(name="MarkersCOM")
        sec = Section(sec_com)

        self.assertEqual(sec.get_position(), pos12)
        sec.set_position(pos12)
        sec_com.SetPosition.assert_called_once_with(pos12)
        with self.assertRaises(ValueError):
            sec.set_position((1.0, 2.0, 3.0))
        self.assertIsInstance(sec.markers, Collection)

        # export / export_to_existing unwrapping
        raw_target = object()
        wrap_target = MagicMock(com_object=raw_target)
        sec.export_to_existing(wrap_target)
        sec_com.ExportToExisting.assert_called_once_with(raw_target)

        # VBScript fallback for get_position / set_position
        sec_fb = MagicMock()
        sec_fb.GetPosition.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        sec_fb.SetPosition.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        sec_fb.Application.SystemService.Evaluate.return_value = list(pos12)
        self.assertEqual(Section(sec_fb).get_position(), pos12)
        Section(sec_fb).set_position(pos12)
        self.assertEqual(sec_fb.Application.SystemService.Evaluate.call_args.args[2], "pycatiaArrayIn")

        # SectionService with callable Count() and int Count
        s1_raw, s2_raw = MagicMock(name="S1"), MagicMock(name="S2")
        ss_int = MagicMock()
        ss_int.Count = 2
        ss_int.Item.side_effect = lambda i: s1_raw if i == 1 else s2_raw
        svc_int = SectionService(ss_int)
        self.assertEqual(svc_int.count(), 2)
        self.assertEqual(len(svc_int), 2)
        self.assertEqual([x.com_object for x in svc_int], [s1_raw, s2_raw])
        svc_int.remove(sec)
        ss_int.Remove.assert_called_once_with(sec_com)

        ss_fn = MagicMock()
        ss_fn.Count = lambda: 1
        ss_fn.Item.return_value = s1_raw
        self.assertEqual(SectionService(ss_fn).count(), 1)

        # SectioningSettingAtt getters (direct + VBScript fallback)
        att_com = MagicMock()
        att_com.GetPlaneColor.return_value = (255, 128, 0)
        att_com.GetSectionMode.return_value = 1
        att = SectioningSettingAtt(att_com)
        self.assertEqual(att.get_plane_color(), (255, 128, 0))
        self.assertEqual(att.get_section_mode(), 1)
        att_fb = MagicMock()
        att_fb.GetPlaneColor.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        att_fb.GetSectionMode.side_effect = RuntimeError("DISP_E_BADPARAMCOUNT")
        att_fb.Application.SystemService.Evaluate.side_effect = [(10, 20, 30), 2]
        self.assertEqual(SectioningSettingAtt(att_fb).get_plane_color(), (10, 20, 30))
        self.assertEqual(SectioningSettingAtt(att_fb).get_section_mode(), 2)


class TestTransformMathAndAssemblyAutomation(unittest.TestCase):
    def test_rigid_transform_math_roundtrips_gimbal_lock_and_inverses(self):
        from pycatia3dx import (
            build_transform_matrix,
            decompose_transform_matrix,
            invert_transform,
            multiply_transforms,
        )

        identity = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0)

        # Round-trips across general and negative angles
        cases = [
            (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
            (10.0, -20.0, 35.5, 25.0, -15.0, 60.0),
            (-120.0, 45.0, -8.25, -40.0, 33.0, -110.0),
            (5.0, 6.0, 7.0, 30.0, 90.0, 0.0),    # gimbal lock +90
            (-3.0, 4.0, -5.0, -25.0, -90.0, 0.0),  # gimbal lock -90
        ]
        for tx, ty, tz, rx, ry, rz in cases:
            m = build_transform_matrix(tx, ty, tz, rx, ry, rz)
            d = decompose_transform_matrix(m)
            m_rt = build_transform_matrix(d["tx"], d["ty"], d["tz"], d["rx_deg"], d["ry_deg"], d["rz_deg"])
            for a, b in zip(m, m_rt):
                self.assertAlmostEqual(a, b, places=6)

            # Orthogonality R^T R = I and det(R) = +1
            xx, xy, xz, yx, yy, yz, zx, zy, zz = m[:9]
            self.assertAlmostEqual(xx * xx + xy * xy + xz * xz, 1.0, places=9)
            self.assertAlmostEqual(yx * yx + yy * yy + yz * yz, 1.0, places=9)
            self.assertAlmostEqual(zx * zx + zy * zy + zz * zz, 1.0, places=9)
            self.assertAlmostEqual(xx * yx + xy * yy + xz * yz, 0.0, places=9)
            det = (
                xx * (yy * zz - zy * yz)
                - yx * (xy * zz - zy * xz)
                + zx * (xy * yz - yy * xz)
            )
            self.assertAlmostEqual(det, 1.0, places=9)

            # Inverse identities
            inv = invert_transform(m)
            for a, b in zip(multiply_transforms(m, inv), identity):
                self.assertAlmostEqual(a, b, places=7)
            for a, b in zip(multiply_transforms(inv, m), identity):
                self.assertAlmostEqual(a, b, places=7)

        # Associativity (T1 * T2) * T3 == T1 * (T2 * T3)
        t1 = build_transform_matrix(10, 0, 5, 15, 20, -30)
        t2 = build_transform_matrix(-4, 12, 3, -45, 10, 25)
        t3 = build_transform_matrix(0, -8, 19, 60, -12, 5)
        left = multiply_transforms(multiply_transforms(t1, t2), t3)
        right = multiply_transforms(t1, multiply_transforms(t2, t3))
        for a, b in zip(left, right):
            self.assertAlmostEqual(a, b, places=7)

    def _build_mock_assembly_env(self, localized_part="Pièce 3D", localized_prod="Produit 3D"):
        """Create a self-consistent mocked 3DEXPERIENCE assembly hierarchy."""
        from pycatia3dx.ecosystem.assembly_helper import AssemblyAutomation
        from pycatia3dx.eng_connection.assembly_constraint import AssemblyConstraint
        from pycatia3dx.eng_connection.assembly_constraints import AssemblyConstraints
        from pycatia3dx.eng_connection.eng_connection import EngConnection
        from pycatia3dx.eng_connection.eng_connections import EngConnections
        from pycatia3dx.plm_interference.enums import CatInterferenceResultType
        from pycatia3dx.plm_interference.interference_group_objects import InterferenceGroupObjects
        from pycatia3dx.plm_interference.interference_result import InterferenceResult
        from pycatia3dx.plm_interference.interference_services import InterferenceServices
        from pycatia3dx.plm_interference.interference_simulation import InterferenceSimulation
        from pycatia3dx.opns_section.section import Section
        from pycatia3dx.opns_section.section_service import SectionService
        from pycatia3dx.vpm_editor_context.plm_product_service import PLMProductService

        app = MagicMock(name="App")
        app.windows.count = 1
        app.get_workbench_id.return_value = "PrsConfiguration"

        def _get_msg(cat, key, params, default):
            if "InsertNew3DPart" in key:
                return localized_part
            if "InsertNewProduct" in key:
                return localized_prod
            return default

        app.system_service.get_message.side_effect = _get_msg

        def _make_part_ref(name, part_number, rev="A.1", pub_names=("TopFace",)):
            ref = MagicMock(name=f"Ref_{name}")
            ref.Name = name
            attrs = {"PLM_ExternalID": part_number, "V_Name": name, "revision": rev}
            ref.GetAttributeValue.side_effect = lambda k: attrs.get(k, "")
            ref.Instances.Count = 0

            part_com = MagicMock(name=f"Part_{name}")
            rep_ref_com = MagicMock(name=f"RepRef_{name}")
            rep_ref_com.Part = part_com
            rep_ref_com.GetItem.return_value = part_com
            rep_inst_com = MagicMock(name=f"RepInst_{name}")
            rep_inst_com.ReferenceInstanceOf = rep_ref_com
            ref.RepInstances.Count = 1
            ref.RepInstances.Item.return_value = rep_inst_com

            pubs = []
            for pn in pub_names:
                p = MagicMock(name=f"Pub_{name}_{pn}")
                p.Name = pn
                pubs.append(p)
            ref.Publications.Count = len(pubs)
            ref.Publications.Item.side_effect = lambda idx, _p=pubs: _p[idx - 1]
            return ref

        def _make_occ(name, ref, child_occs=(), pos_val=(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0)):
            inst = MagicMock(name=f"Inst_{name}")
            inst.Name = name
            inst.ReferenceInstanceOf = ref
            inst.Position.GetComponents.return_value = list(pos_val)
            inst.Position.GetAbsComponents.return_value = list(pos_val)

            occ = MagicMock(name=f"Occ_{name}")
            occ.Name = name
            occ.InstanceOccurrenceOf = inst
            occ.Occurrences.Count = len(child_occs)
            occ.Occurrences.Item.side_effect = lambda idx, _c=child_occs: _c[idx - 1]
            return occ, inst

        bolt_ref = _make_part_ref("Bolt_M6", "PN-BOLT", rev="B.1", pub_names=("Axis",))
        base_ref = _make_part_ref("BasePlate", "PN-BASE", rev="A.1", pub_names=("TopFace", "XY_Ref"))
        pin_ref = _make_part_ref("ShaftPin", "PN-PIN", rev="A.2", pub_names=("Axis",))

        bolt_occ1, _ = _make_occ("Bolt.1", bolt_ref)
        bolt_occ2, _ = _make_occ("Bolt.2", bolt_ref)

        sub_ref = MagicMock(name="Ref_SubAsm")
        sub_ref.Name = "SubAsm"
        sub_ref.GetAttributeValue.side_effect = lambda k: {"PLM_ExternalID": "PN-SUB", "V_Name": "SubAsm", "revision": "A.1"}.get(k, "")
        sub_ref.RepInstances.Count = 0
        sub_ref.Instances.Count = 2
        sub_occ, _ = _make_occ("SubAsm.1", sub_ref, child_occs=[bolt_occ1, bolt_occ2])

        base_occ, base_inst = _make_occ("BasePlate.1", base_ref)
        pin_occ, pin_inst = _make_occ("ShaftPin.1", pin_ref)

        root_ref = MagicMock(name="RootRef")
        root_ref.Name = "TopAsm"
        root_ref.GetAttributeValue.side_effect = lambda k: {"PLM_ExternalID": "PN-TOP", "V_Name": "TopAsm"}.get(k, "")
        # Strict fake COM classes for wrappers so wrong IDL names fail immediately!
        class _StrictCstCOM:
            def __init__(self, cst_type, geoms):
                self.cst_type = cst_type
                self.geoms = geoms
                self.Name = "Cst.1"
                self.set_value_calls = []
                self.set_option_calls = []

            def SetValue(self, idx, val):
                self.set_value_calls.append((idx, val))

            def SetOption(self, idx, opt):
                self.set_option_calls.append((idx, opt))

        class _StrictCstCollCOM:
            def __init__(self, pre_populated=None):
                self._items = list(pre_populated or [])

            @property
            def Count(self):
                return len(self._items)

            def Item(self, idx):
                return self._items[idx - 1]

            def Add(self, cst_type, geoms):
                cs = _StrictCstCOM(cst_type, geoms)
                self._items.append(cs)
                return cs

        class _StrictConnCOM:
            def __init__(self, name, ctype, impacteds, auto_cst=False):
                self.Name = name
                self.Type = ctype
                self.impacteds = impacteds
                pre = [_StrictCstCOM(-1, impacteds)] if auto_cst else []
                self.AssemblyConstraints = _StrictCstCollCOM(pre_populated=pre)

            def GetNbImpacteds(self):
                return len(self.impacteds)

        class _StrictConnCollCOM:
            def __init__(self):
                self._items = []
                self.add_calls = []
                self.remove_calls = []

            @property
            def Count(self):
                return len(self._items)

            def Item(self, idx):
                return self._items[idx - 1]

            def Add(self, ctype, impacteds):
                from pycatia3dx.eng_connection.enums import CatEngConnectionType

                self.add_calls.append((ctype, impacteds))
                # Simulate CATIA auto-creating a constraint on catFix / catRigid
                auto = int(ctype) in (int(CatEngConnectionType.catFix), int(CatEngConnectionType.catRigid))
                cn = _StrictConnCOM(f"Conn.{len(self._items)+1}", ctype, impacteds, auto_cst=auto)
                self._items.append(cn)
                return cn

            def Remove(self, target):
                self.remove_calls.append(target)

        ec_com = _StrictConnCollCOM()
        root_ref.GetItem.return_value = ec_com
        root_ref.EngConnections = ec_com

        top_occs = [base_occ, pin_occ, sub_occ]
        top_insts = [base_inst, pin_inst, sub_occ.InstanceOccurrenceOf]
        root_ref.Instances.Count = len(top_insts)
        root_ref.Instances.Item.side_effect = lambda idx: top_insts[idx - 1]

        root_occ = MagicMock(name="RootOcc")
        root_occ.ReferenceRootOccurrenceOf = root_ref
        root_occ.Occurrences.Count = len(top_occs)
        root_occ.Occurrences.Item.side_effect = lambda idx: top_occs[idx - 1]

        # Real PLMProductService backed by strict mock COM
        class _StrictPSCOM:
            def __init__(self):
                self.RootOccurrence = root_occ
                self.compose_calls = []

            def ComposeLink(self, o, r, f):
                self.compose_calls.append((o, r, f))
                return MagicMock(name="ComposedLink")

        ps_com = _StrictPSCOM()

        # Real InterferenceSimulation / Result / GroupObjects backed by strict COM
        class _StrictGroupCOM:
            def __init__(self):
                self.added = []

            def Add(self, obj):
                self.added.append(obj)

            def Add2(self, obj):
                self.added.append(obj)

        class _StrictItfResCOM:
            def __init__(self):
                self.Type = int(CatInterferenceResultType.catInterferenceResultTypeClash)
                self.FirstProduct = MagicMock(Name="BasePlate.1")
                self.SecondProduct = MagicMock(Name="ShaftPin.1")

            def GetGeometricalValues(self):
                return ((0, 0, 0), (1, 0, 0), -1.0)

            def GetIntersectionVolume(self):
                return ((0.5, 0, 0), 12.5)

        class _StrictSimCOM:
            def __init__(self, grp_type):
                self.grp_type = grp_type
                self.InterferenceSpecificationType = None
                self.ClearanceValue = None
                self.quantifiers = []
                self.groups = {1: _StrictGroupCOM(), 2: _StrictGroupCOM()}
                self.executed = False
                self._res = _StrictItfResCOM()

                class _ResColl:
                    Count = 1

                    def Item(_s, idx):
                        return self._res

                self.InterferenceResults = _ResColl()

            def AddComputeQuantifier(self, q_mode):
                self.quantifiers.append(q_mode)

            def GetGroupObjects(self, idx):
                return self.groups[idx]

            def Execute(self):
                self.executed = True

        created_sims = []

        class _StrictItfSvcCOM:
            def CreateInterferenceSimulation2(self, ref, grp_type):
                sim = _StrictSimCOM(grp_type)
                created_sims.append(sim)
                return sim

        itf_svc_com = _StrictItfSvcCOM()

        # Real Section / SectionService backed by strict COM
        class _StrictSecCOM:
            def __init__(self):
                self.Type = None
                self.Width = None
                self.Height = None
                self.Thickness = None
                self.SceneRender = None
                self.position = None

            def SetPosition(self, mat):
                self.position = mat

        sec_com = _StrictSecCOM()
        sec_svc_com = MagicMock()
        sec_svc_com.Add.return_value = sec_com
        sec_svc_com.Count = 1
        sec_svc_com.Item.return_value = sec_com

        # MeasurableService mock for find_face / find_edge
        ms_svc = MagicMock(name="MeasurableSvc")

        def _get_service(svc_name):
            if svc_name == "PLMProductService":
                return PLMProductService(ps_com)
            if svc_name == "InterferenceServices":
                return InterferenceServices(itf_svc_com)
            if svc_name == "SectionService":
                return SectionService(sec_svc_com)
            if svc_name == "MeasurableService":
                return ms_svc
            return MagicMock()

        editor = MagicMock(name="Editor")
        editor.get_service.side_effect = _get_service
        app.active_editor = editor

        client = MagicMock(name="Client")
        client.ensure_product.return_value = root_occ

        asm = AssemblyAutomation(editor=editor, application=app, client=client)
        return {
            "asm": asm,
            "app": app,
            "editor": editor,
            "client": client,
            "root_ref": root_ref,
            "root_occ": root_occ,
            "base_inst": base_inst,
            "pin_inst": pin_inst,
            "top_occs": top_occs,
            "top_insts": top_insts,
            "ps_com": ps_com,
            "ec_com": ec_com,
            "created_sims": created_sims,
            "sec_com": sec_com,
            "ms_svc": ms_svc,
        }

    def test_hub_exports_and_multilanguage_insertion(self):
        import pycatia3dx
        from pycatia3dx import ThreeDExperience

        for sym in (
            "AssemblyAutomation",
            "AssemblyManager",
            "build_transform_matrix",
            "decompose_transform_matrix",
            "multiply_transforms",
            "invert_transform",
            "CatEngConnectionType",
            "CatAssemblyConstraintType",
            "CatInterferenceResultType",
            "CatSectionType",
        ):
            self.assertTrue(hasattr(pycatia3dx, sym), f"Missing top-level export {sym}")

        dx = ThreeDExperience()
        self.assertIsNotNone(dx.assembly)

        # Multi-language insert_new_part & insert_new_product (FR, DE, EN)
        for part_title, prod_title in (
            ("Pièce 3D", "Produit 3D"),
            ("3D-Teil", "3D-Produkt"),
            ("3D Part", "3D Product"),
        ):
            env = self._build_mock_assembly_env(localized_part=part_title, localized_prod=prod_title)
            asm, client, root_ref = env["asm"], env["client"], env["root_ref"]

            def _spawn(cmd, **_kw):
                new_ref = MagicMock(name="NewRef")
                new_ref.RepInstances.Count = 0
                new_inst = MagicMock(name="NewInst")
                new_inst.Name = "Inserted.1"
                new_inst.ReferenceInstanceOf = new_ref
                env["top_insts"].append(new_inst)
                root_ref.Instances.Count = len(env["top_insts"])

            client.run_command.side_effect = _spawn
            res_part = asm.insert_new_part("Plate")
            self.assertEqual(client.run_command.call_args.args[0], part_title)
            self.assertEqual(res_part["name"], "Inserted.1")

            res_prod = asm.insert_new_product("Sub")
            self.assertEqual(client.run_command.call_args.args[0], prod_title)
            self.assertEqual(res_prod["name"], "Inserted.1")

    def test_tree_publications_positioning_mates_interference_sections_and_bom(self):
        env = self._build_mock_assembly_env()
        asm = env["asm"]

        # Tree traversal & resolution
        flat = asm.list_instances(recursive=False)
        self.assertEqual(len(flat), 3)
        tree = asm.list_instances(recursive=True)
        self.assertEqual(len(tree), 5)
        self.assertEqual(asm.resolve_instance(1)["name"], "BasePlate.1")
        self.assertEqual(asm.resolve_instance("BasePlate")["name"], "BasePlate.1")
        self.assertEqual(asm.resolve_instance("SubAsm.1/Bolt.2")["name"], "Bolt.2")
        self.assertIsNotNone(asm.get_part("BasePlate.1"))
        self.assertTrue(asm.remove_instance("ShaftPin.1"))
        env["editor"].selection.delete.assert_called_once()

        # Publications
        pubs = asm.list_publications("BasePlate.1")
        self.assertEqual([p["name"] for p in pubs], ["TopFace", "XY_Ref"])
        self.assertEqual(asm.get_publication("TopFace", "BasePlate.1").name, "TopFace")

        # Positioning & movement
        pos = asm.get_instance_position("BasePlate.1")
        self.assertEqual(pos["origin"], (0.0, 0.0, 0.0))
        asm.set_instance_position("BasePlate.1", tx=10.0, ty=20.0, tz=30.0)
        env["base_inst"].Position.SetComponents.assert_called_once()
        asm.set_instance_position("BasePlate.1", tx=1.0, ty=2.0, tz=3.0, absolute=True)
        env["base_inst"].Position.SetAbsComponents.assert_called_once()
        asm.translate_instance("ShaftPin.1", dx=5.0, dy=0.0, dz=2.0)
        asm.rotate_instance("ShaftPin.1", rz_deg=90.0)
        self.assertEqual(env["pin_inst"].Position.Apply.call_count, 2)

        # find_face & find_edge (using real CATIA Measurable* method signatures)
        fake_face_ref = MagicMock(name="FaceRef")
        fake_edge_ref = MagicMock(name="EdgeRef")

        class _StrictSurf:
            def get_c_of_g(self):
                return (0.0, 0.0, 10.0)

            def get_area(self):
                return 500e-6  # m^2 -> 500 mm^2

        class _StrictPlane:
            def get_plane(self):
                return (0.0, 0.0, 10.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)

        class _StrictCurve:
            def get_length(self):
                return 31.4

            def get_points(self):
                return ((0.0, 0.0, 10.0), (5.0, 0.0, 10.0), (10.0, 0.0, 10.0))

        class _StrictCircle:
            def get_radius(self):
                return 5.0

            def get_center(self):
                return (0.0, 0.0, 10.0)

            def get_axis(self):
                return (0.0, 0.0, 1.0)

        class _StrictNoMatch:
            def get_radius(self):
                raise RuntimeError("not a cylinder/circle")

            def get_direction(self):
                raise RuntimeError("not a line")

        def _get_meas(_ref, mtype):
            from pycatia3dx.measure.enums import CATMeasurableType

            return {
                CATMeasurableType.CAAMeasurableSurface: _StrictSurf(),
                CATMeasurableType.CAAMeasurablePlane: _StrictPlane(),
                CATMeasurableType.CAAMeasurableCurve: _StrictCurve(),
                CATMeasurableType.CAAMeasurableCircle: _StrictCircle(),
            }.get(mtype, _StrictNoMatch())

        env["ms_svc"].get_measurable.side_effect = _get_meas
        with patch("pycatia3dx.ecosystem.assembly_helper.snapshot_topology_refs", side_effect=[[fake_face_ref], [fake_edge_ref]]):
            self.assertIs(asm.find_face("BasePlate.1", surface_type="plane", normal=(0, 0, 1)), fake_face_ref)
            self.assertIs(asm.find_edge("ShaftPin.1", curve_type="circle", radius_mm=5.0), fake_edge_ref)

        # compose_link: rep_inst=None for VPMPublication & None; real rep_inst for Reference
        from pycatia3dx.mode.reference import Reference
        pub_obj = asm.get_publication("TopFace", "BasePlate.1")
        asm.compose_link("BasePlate.1", pub_obj)
        self.assertIsNone(env["ps_com"].compose_calls[-1][1], "compose_link must pass rep_inst=None for VPMPublication")
        asm.compose_link("BasePlate.1", None)
        self.assertIsNone(env["ps_com"].compose_calls[-1][1], "compose_link must pass rep_inst=None for None")
        asm.compose_link("BasePlate.1", Reference(fake_face_ref))
        self.assertIsNotNone(env["ps_com"].compose_calls[-1][1], "compose_link must pass rep_inst for Reference")

        # All 9 semantic mates (passing path strings + strict AssemblyConstraint/EngConnection checks)
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintOption
        from pycatia3dx.plm_interference.enums import (
            CatInterferenceComputeQuantifier,
            CatInterferenceGroupComputationType2,
            CatInterferenceSpecificationType,
        )

        fix_res = asm.fix("BasePlate.1", name="Fix1")
        self.assertEqual(fix_res["type"], "fix")
        # Auto-created constraint reused (Add not called on Fix1.AssemblyConstraints)
        self.assertEqual(fix_res["constraint"].com_object.cst_type, -1)

        self.assertEqual(asm.rigid("BasePlate.1", "ShaftPin.1")["type"], "rigid")
        self.assertEqual(
            asm.coincidence("BasePlate.1", "xy", "ShaftPin.1", "xy", orientation="same")["type"],
            "coincidence",
        )
        self.assertEqual(
            asm.contact("BasePlate.1", "yz", "ShaftPin.1", "yz", orientation="opposite")["type"],
            "contact",
        )
        off_res = asm.offset(
            "BasePlate.1", "zx", "ShaftPin.1", "zx",
            distance_mm=12.5,
            orientation=int(CatAssemblyConstraintOption.catOptionSameOrientation),
        )
        self.assertEqual(off_res["distance_mm"], 12.5)
        self.assertEqual(off_res["constraint"].com_object.set_value_calls, [(1, 12.5)])
        self.assertEqual(
            off_res["constraint"].com_object.set_option_calls,
            [(1, int(CatAssemblyConstraintOption.catOptionSameOrientation))],
        )

        ang_res = asm.angle("BasePlate.1", "xy", "ShaftPin.1", "zx", angle_deg=45.0)
        self.assertEqual(ang_res["angle_deg"], 45.0)
        self.assertEqual(ang_res["constraint"].com_object.set_value_calls, [(1, 45.0)])

        self.assertEqual(asm.revolute("BasePlate.1", "TopFace", "xy", "ShaftPin.1", "Axis", "yz")["type"], "revolute")
        self.assertEqual(asm.cylindrical("BasePlate.1", "TopFace", "ShaftPin.1", "Axis")["type"], "cylindrical")
        self.assertEqual(asm.prismatic("BasePlate.1", "TopFace", "xy", "ShaftPin.1", "Axis", "yz")["type"], "prismatic")

        # Verify ALL 9 EngConnections.Add calls received path strings (NOT occurrence objects!)
        self.assertEqual(len(env["ec_com"].add_calls), 9)
        for _ctype, impacteds in env["ec_com"].add_calls:
            self.assertTrue(all(isinstance(x, str) for x in impacteds), f"Expected path strings, got {impacteds!r}")
        self.assertEqual(env["ec_com"].add_calls[0][1], ("BasePlate.1",))
        self.assertEqual(env["ec_com"].add_calls[1][1], ("BasePlate.1", "ShaftPin.1"))

        conns = asm.list_connections()
        self.assertEqual(len(conns), 9)
        # list_connections called GetNbImpacteds() on strict EngConnection COM objects
        self.assertEqual(conns[0]["nb_impacted"], 1)
        self.assertEqual(conns[1]["nb_impacted"], 2)
        asm.remove_connection(1)
        self.assertEqual(env["ec_com"].remove_calls, [1])

        # Interference check: strict InterferenceSpecificationType, AddComputeQuantifier, AllAgainstAllInContext
        clash = asm.check_interference(mode="clash", group1=["BasePlate.1"], group2=["ShaftPin.1"])
        sim_clash = env["created_sims"][-1]
        self.assertEqual(clash["clash_count"], 1)
        self.assertTrue(clash["has_clashes"])
        self.assertEqual(sim_clash.grp_type, CatInterferenceGroupComputationType2.catInterferenceGroupComputationTypeGroupAgainstGroup)
        self.assertEqual(sim_clash.InterferenceSpecificationType, int(CatInterferenceSpecificationType.catInterferenceSpecificationTypeClash))
        self.assertEqual(sim_clash.quantifiers, [int(CatInterferenceComputeQuantifier.catInterferenceComputeQuantifierPenetrationVector)])
        self.assertTrue(sim_clash.executed)

        clr = asm.check_interference(mode="clearance", clearance_mm=3.5)
        sim_clr = env["created_sims"][-1]
        self.assertEqual(sim_clr.grp_type, CatInterferenceGroupComputationType2.catInterferenceGroupComputationTypeAllAgainstAllInContext)
        self.assertEqual(sim_clr.InterferenceSpecificationType, int(CatInterferenceSpecificationType.catInterferenceSpecificationTypeClearance))
        self.assertEqual(sim_clr.quantifiers, [int(CatInterferenceComputeQuantifier.catInterferenceComputeQuantifierMinimumDistance)])
        self.assertAlmostEqual(sim_clr.ClearanceValue, 0.0035, places=9)
        self.assertEqual(sim_clr.groups[1].added, [])  # no group population in AllAgainstAllInContext mode
        self.assertEqual(clr["clearance_mm"], 3.5)

        # Dynamic sections: strict SceneRender check (NOT cut_mode!)
        asm.create_section(section_type="plane", origin=(0, 0, 15), rx_deg=90.0, clipping=True)
        self.assertIsNotNone(env["sec_com"].position)
        self.assertEqual(env["sec_com"].SceneRender, 1)
        self.assertFalse(hasattr(env["sec_com"], "cut_mode"))
        self.assertEqual(len(asm.list_sections()), 1)

        # Recursive BOM extraction + CSV (rollup & tree) + JSON
        bom = asm.extract_bom(include_positions=True)
        self.assertEqual(bom["total_occurrences"], 5)
        rollup_by_pn = {r["part_number"]: r["quantity"] for r in bom["rollup"]}
        self.assertEqual(rollup_by_pn["PN-BOLT"], 2)
        self.assertEqual(rollup_by_pn["PN-BASE"], 1)

        with tempfile.TemporaryDirectory() as tmp:
            csv_rollup = asm.export_bom_csv(Path(tmp) / "bom_rollup.csv", rollup=True)
            csv_tree = asm.export_bom_csv(Path(tmp) / "bom_tree.csv", rollup=False, include_positions=True)
            json_path = asm.export_bom_json(Path(tmp) / "bom.json", include_positions=True)

            with csv_rollup.open(encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 4)
            with csv_tree.open(encoding="utf-8") as fh:
                trows = list(csv.DictReader(fh))
            self.assertEqual(len(trows), 5)
            self.assertIn("tx", trows[0])
            loaded = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["total_occurrences"], 5)

    def test_assembly_example_mocked_workflow(self):
        ex_path = REPO_ROOT / "examples" / "example__assembly__001_mates_bom_clash.py"
        spec = importlib.util.spec_from_file_location("example_assembly_001", ex_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        env = self._build_mock_assembly_env()
        dx_mock = MagicMock()
        dx_mock.assembly = env["asm"]

        with tempfile.TemporaryDirectory() as tmp:
            summary = mod.run_assembly_workflow(dx=dx_mock, output_dir=tmp)
            self.assertEqual(summary["mates_created"], 4)
            self.assertEqual(summary["clash_report"]["clash_count"], 1)
            self.assertAlmostEqual(env["created_sims"][-1].ClearanceValue, 0.002, places=9)
            self.assertTrue(Path(summary["bom_csv"]).is_file())
            self.assertTrue(Path(summary["bom_json"]).is_file())

    def test_live_r2027x_fixes_regressions(self):
        from pycatia3dx.eng_connection.assembly_constraint import AssemblyConstraint
        from pycatia3dx.eng_connection.assembly_constraints import AssemblyConstraints
        from pycatia3dx.eng_connection.eng_connection import EngConnection
        from pycatia3dx.eng_connection.eng_connections import EngConnections
        from pycatia3dx.measure.measurable_cylinder import MeasurableCylinder
        from pycatia3dx.measure.measurable_surface import MeasurableSurface
        from pycatia3dx.plm_modeller_base.plm_occurrence import PLMOccurrence
        from pycatia3dx.product_structure_client.vpm_occurrence import VPMOccurrence
        from pycatia3dx.product_structure_client.vpm_root_occurrence import VPMRootOccurrence
        from pycatia3dx.system.any_object import AnyObject
        from pycatia3dx.system.collection import Collection

        # 1. VPMRootOccurrence / VPMOccurrence / PLMOccurrence .name fallback when COM Name fails
        class _FailNameRoot:
            ReferenceRootOccurrenceOf = MagicMock(Name="RootRef_429")

            @property
            def Name(self):
                raise RuntimeError("The method Name failed")

        class _FailNameOcc:
            InstanceOccurrenceOf = MagicMock(Name="Inst_429.1")

            @property
            def Name(self):
                raise RuntimeError("The method Name failed")

        class _FailNamePLMOcc:
            PLMEntity = MagicMock(Name="Entity_429")

            @property
            def Name(self):
                raise RuntimeError("The method Name failed")

        self.assertEqual(VPMRootOccurrence(_FailNameRoot()).name, "RootRef_429")
        self.assertEqual(VPMOccurrence(_FailNameOcc()).name, "Inst_429.1")
        self.assertEqual(PLMOccurrence(_FailNamePLMOcc()).name, "Entity_429")

        # 2. Collection.application & AnyObject.application Parent-walk fallback
        parent_app = MagicMock(Name="CATIA")

        class _NoAppCom:
            Parent = MagicMock(Application=parent_app)

            @property
            def Application(self):
                raise RuntimeError("The method Application failed")

        self.assertIs(Collection(_NoAppCom()).application.com_object, parent_app)
        self.assertIs(AnyObject(_NoAppCom()).application.com_object, parent_app)

        # 3. EngConnections.remove & AssemblyConstraints.remove fall back from COM object to string name
        class _NameOnlyRemove:
            def __init__(self):
                self.removed = []

            def Remove(self, arg):
                if not isinstance(arg, (int, str)):
                    raise RuntimeError("The method Remove failed")
                self.removed.append(arg)

        ec_raw = _NameOnlyRemove()
        EngConnections(ec_raw).remove(EngConnection(MagicMock(Name="Rigid.1")))
        self.assertEqual(ec_raw.removed, ["Rigid.1"])

        ac_raw = _NameOnlyRemove()
        AssemblyConstraints(ac_raw).remove(AssemblyConstraint(MagicMock(Name="Coincidence.1")))
        self.assertEqual(ac_raw.removed, ["Coincidence.1"])

        # 4. MeasurableSurface.get_c_of_g & MeasurableCylinder.get_axis VBScript ByRef fallback
        ms_app = MagicMock()
        ms_app.SystemService.Evaluate.return_value = (1.0, 2.0, 3.0)
        ms_com = MagicMock(Application=ms_app)
        ms_com.GetCOfG.side_effect = RuntimeError("ByRef required")
        self.assertEqual(MeasurableSurface(ms_com).get_c_of_g(), (1.0, 2.0, 3.0))

        mc_app = MagicMock()
        mc_app.SystemService.Evaluate.return_value = (0.0, 0.0, 1.0)
        mc_com = MagicMock(Application=mc_app)
        mc_com.GetAxis.side_effect = RuntimeError("ByRef required")
        self.assertEqual(MeasurableCylinder(mc_com).get_axis(), (0.0, 0.0, 1.0))

        # 5. B-Rep Reference promotion to named HybridShapeExtract inside Assembly_Mate_Refs (cached)
        env = self._build_mock_assembly_env()
        asm = env["asm"]
        fake_hb = MagicMock()
        fake_hb.name = "Assembly_Mate_Refs"
        fake_hb.hybrid_shapes.count = 0
        fake_ext = MagicMock()
        fake_ext.name = "MateRef_1"
        base_comp = asm.resolve_instance("BasePlate.1")
        part_mock = MagicMock()
        part_mock.com_object = object()
        part_mock.hybrid_bodies.count = 0
        part_mock.hybrid_bodies.add.return_value = fake_hb
        part_mock.hybrid_shape_factory.add_new_extract.return_value = fake_ext
        base_comp["part"] = part_mock
        base_comp["rep_instance"] = MagicMock(name="RepInst")
        base_comp["rep_instance"].name = "3DShape.1"

        brep_ref = MagicMock()
        brep_ref.display_name = "Selection_RSur:(Face:(Brp:(Pad.1;2)))"
        brep_ref.com_object = object()
        geom_path = asm._format_geom_path(base_comp, brep_ref)
        self.assertEqual(geom_path, "BasePlate.1/3DShape.1/MateRef_1")
        geom_path2 = asm._format_geom_path(base_comp, brep_ref)
        self.assertEqual(geom_path2, "BasePlate.1/3DShape.1/MateRef_1")
        part_mock.hybrid_shape_factory.add_new_extract.assert_called_once()

    def test_expanded_assembly_options_and_catuserdefined_defaults(self):
        from pycatia3dx.eng_connection.enums import CatEngConnectionType
        from pycatia3dx.part.shape_factory import ShapeFactory

        env = self._build_mock_assembly_env()
        asm = env["asm"]

        # 1. Single mates default to catUserDefined (15) to avoid "Update Report: Inconsistent type" popups
        asm.coincidence("BasePlate.1", "xy", "ShaftPin.1", "xy")
        asm.contact("BasePlate.1", "yz", "ShaftPin.1", "yz")
        asm.offset("BasePlate.1", "zx", "ShaftPin.1", "zx", distance_mm=5.0)
        asm.angle("BasePlate.1", "xy", "ShaftPin.1", "zx", angle_deg=30.0)
        asm.parallelism("BasePlate.1", "xy", "ShaftPin.1", "xy")
        asm.perpendicularity("BasePlate.1", "yz", "ShaftPin.1", "zx")
        for ctype, _imp in env["ec_com"].add_calls:
            self.assertEqual(int(ctype), int(CatEngConnectionType.catUserDefined))

        # 2. Additional kinematic joints & symmetry
        self.assertEqual(asm.symmetry("BasePlate.1", "yz", "ShaftPin.1", "yz", "BasePlate.1", "xy")["type"], "symmetry")
        self.assertEqual(asm.planar_joint("BasePlate.1", "xy", "ShaftPin.1", "xy")["type"], "planar_joint")
        self.assertEqual(asm.spherical("BasePlate.1", "TopFace", "ShaftPin.1", "Axis")["type"], "spherical")
        self.assertEqual(asm.universal("BasePlate.1", "TopFace", "ShaftPin.1", "Axis")["type"], "universal")

        # 3. Activity toggle, visibility, RGB color
        conn_obj = env["ec_com"]._items[0]
        conn_obj.ActivationState = True
        self.assertFalse(asm.set_connection_activity(conn_obj, False))
        self.assertTrue(asm.set_connection_activity(conn_obj, True))

        asm.hide_instance("ShaftPin.1")
        asm.show_instance("ShaftPin.1")
        asm.set_instance_color("BasePlate.1", 88, 44, 131, opacity=200)
        env["editor"].selection.vis_properties.set_real_color.assert_called_with(88, 44, 131, 1)
        env["editor"].selection.vis_properties.set_real_opacity.assert_called_with(200, 1)

        # 4. measure_distance_between calls Compute() before GetDistance() and returns points
        mb_mock = MagicMock()
        mb_mock.get_distance.return_value = 4.0
        mb_mock.get_first_point_coordinates.return_value = (10.0, 0.0, 0.0)
        mb_mock.get_second_point_coordinates.return_value = (14.0, 0.0, 0.0)
        msvc_mock = MagicMock()
        msvc_mock.get_measure_between.return_value = mb_mock

        orig_get_svc = env["editor"].get_service.side_effect
        inert_el = MagicMock()
        inert_el.get_mass.return_value = 1.25
        inert_el.get_cog_position.return_value = (0.01, 0.0, 0.02)
        inert_el.get_inertia_matrix.return_value = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
        inert_svc = MagicMock()
        inert_svc.get_inertia_element.return_value = inert_el
        box_el = MagicMock()
        box_el.get_bounding_box.return_value = ((0.0, 0.0, 0.0), (0.1, 0.1, 0.05))
        box_svc = MagicMock()
        box_svc.get_inertia_box_element.return_value = box_el

        def _svc_dispatch(name):
            if name == "MeasureService":
                return msvc_mock
            if name == "InertiaService":
                return inert_svc
            if name == "InertiaBoxService":
                return box_svc
            return orig_get_svc(name)

        env["editor"].get_service.side_effect = _svc_dispatch

        dist = asm.measure_distance_between("BasePlate.1", "ShaftPin.1")
        mb_mock.compute.assert_called_once()
        self.assertAlmostEqual(dist["distance_mm"], 4.0)
        self.assertEqual(dist["point1_mm"], (10.0, 0.0, 0.0))
        self.assertEqual(dist["point2_mm"], (14.0, 0.0, 0.0))

        mp = asm.get_mass_properties()
        self.assertAlmostEqual(mp["mass_kg"], 1.25)
        self.assertEqual(mp["bounding_box_m"], ((0.0, 0.0, 0.0), (0.1, 0.1, 0.05)))

        # 5. snapshot_positions / explode_assembly / restore_positions
        snap = asm.explode_assembly(factor=2.0)
        self.assertIn("BasePlate.1", snap)
        asm.restore_positions(snap)

        # 6. ShapeFactory.add_new_draft accepts i_parting=None safely
        sf_com = MagicMock()
        sf = ShapeFactory(sf_com)
        f_ref = MagicMock(com_object=object())
        n_ref = MagicMock(com_object=object())
        sf.add_new_draft(f_ref, n_ref, 0, None, 0.0, 0.0, 1.0, 0, 5.0, 0)
        self.assertIsNone(sf_com.AddNewDraft.call_args.args[3])

    def test_cylindrical_brep_promotes_to_axis_line_for_coaxial_mates(self):
        from pycatia3dx.eng_connection.enums import CatAssemblyConstraintOption
        from pycatia3dx.measure.enums import CATMeasurableType

        env = self._build_mock_assembly_env()
        asm = env["asm"]

        fake_hb = MagicMock()
        fake_hb.name = "Assembly_Mate_Refs"
        fake_hb.hybrid_shapes.count = 0
        fake_ext = MagicMock()
        fake_ext.name = "MateRef_1"
        fake_ax = MagicMock()
        fake_ax.name = "MateAxis_2"

        part_mock = MagicMock()
        part_mock.com_object = object()
        part_mock.hybrid_bodies.count = 0
        part_mock.hybrid_bodies.add.return_value = fake_hb
        part_mock.hybrid_shape_factory.add_new_extract.return_value = fake_ext
        part_mock.hybrid_shape_factory.add_new_axis_line.return_value = fake_ax
        part_mock.create_reference_from_object.return_value = MagicMock(com_object=object())

        base_comp = asm.resolve_instance("BasePlate.1")
        base_comp["part"] = part_mock
        base_comp["rep_instance"] = MagicMock(name="RepInst")
        base_comp["rep_instance"].name = "3DShape.1"

        cyl_ref = MagicMock()
        cyl_ref.display_name = "Selection_RSur:(Face:(Brp:(Pocket.1;0:(Brp:(Sketch.2;1)))))"
        cyl_ref.com_object = object()

        class _CylMeas:
            def get_radius(self):
                return 16.0

        env["ms_svc"].get_measurable.side_effect = lambda _r, mt: (
            _CylMeas() if mt == CATMeasurableType.CAAMeasurableCylinder else MagicMock(side_effect=RuntimeError)
        )

        # Coaxial / line-based resolution promotes cylindrical face -> HybridShapeAxisLine (MateAxis_*)
        _, ax_path, kind_ax = asm._resolve_mate_geom(base_comp, cyl_ref, prefer_axis_for_cylinder=True)
        self.assertEqual(kind_ax, "cylinder")
        self.assertEqual(ax_path, "BasePlate.1/3DShape.1/MateAxis_1")
        part_mock.hybrid_shape_factory.add_new_axis_line.assert_called_once()

        # Surface contact resolution keeps surface extract (MateRef_*)
        _, surf_path, kind_sf = asm._resolve_mate_geom(base_comp, cyl_ref, prefer_axis_for_cylinder=False)
        self.assertEqual(kind_sf, "cylinder")
        self.assertEqual(surf_path, "BasePlate.1/3DShape.1/MateRef_1")

        # revolute supports explicit orientation on planar contact constraint
        rev = asm.revolute(
            "BasePlate.1", "TopFace", "xy", "ShaftPin.1", "Axis", "yz",
            orientation="opposite",
            name="Rev_Orient",
        )
        self.assertEqual(
            rev["constraints"][1].com_object.set_option_calls,
            [(1, int(CatAssemblyConstraintOption.catOptionOppositeOrientation))],
        )


if __name__ == "__main__":
    unittest.main()
