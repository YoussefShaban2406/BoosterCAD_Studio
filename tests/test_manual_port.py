import unittest
import numpy as np
from boostercad.assembly.options import BoosterOptions
from boostercad.assembly.planner import PumpInfo, plan_booster, load_components
from boostercad.core.models import EngineeringError
from boostercad.engineering.pipe_catalogue import PipeCatalogue
from boostercad.geometry.primitives import CylFace, PlaneFace
from boostercad.interfaces.manual_port import build_manual_port, derive_from_pick, standard_hole_angles, available_pns
from boostercad.interfaces.port_detection import load_flange_table

CAT, FL, COMP = PipeCatalogue.load(), load_flange_table(), load_components()


class TestManualPort(unittest.TestCase):
    def test_flanged_port_from_the_standard_table_with_user_chosen_pn(self):
        p = build_manual_port((0, 0, 0), (0, 0, 5), "flange", 80, "PN16", role="suction", source_document="OEM GA Rev A")
        self.assertEqual((p.kind, p.pcd_mm, p.hole_count, p.hole_dia_mm, p.flange_od_mm, p.confirmed_dn, p.role, p.source), ("flange", 160.0, 8, 18.0, 200.0, 80, "suction", "manual"))
        self.assertAlmostEqual(p.outward_normal[2], 1.0)                      # direction normalised
        self.assertEqual(p.hole_angles_deg, [22.5 + 45 * k for k in range(8)])
        q = build_manual_port((0, 0, 0), (1, 0, 0), "flange", 100, "PN40", hole_mode="on_axis", source_document="OEM GA Rev A")
        self.assertEqual((q.pcd_mm, q.hole_count, q.hole_dia_mm), (190.0, 8, 22.0)); self.assertEqual(q.hole_angles_deg[0], 0.0)

    def test_threaded_port_by_g_size_or_dn(self):
        p = build_manual_port((0, 0, 0), (0, 1, 0), "thread", 40, thread="G 1 1/2", thread_gender="female",
                             thread_standard="ISO 228-1 (BSPP)", seal_method="Gasket or face seal", source_document="OEM-GA-REV-A")
        self.assertEqual((p.kind, p.thread, p.thread_dn, p.confirmed_dn, p.suggested_dn), ("thread", "G 1 1/2", 40, 40, 40)); self.assertAlmostEqual(p.bore_dia_mm, 44.845)
        with self.assertRaises(EngineeringError):
            build_manual_port((0, 0, 0), (0, 1, 0), "thread", 50, source_document="OEM-GA-REV-A")

    def test_plain_pipe_end_uses_the_pn16_pattern_and_is_flagged(self):
        p = build_manual_port((0, 0, 0), (0, 0, 1), "plain", 65, "PN16", source_document="OEM-GA-REV-A")
        self.assertEqual((p.kind, p.hole_count, p.pcd_mm), ("plain", 8, 145.0)); self.assertTrue(any("welded on" in n for n in p.notes))

    def test_unknown_or_unavailable_combinations_are_refused_not_guessed(self):
        with self.assertRaises(EngineeringError): build_manual_port((0, 0, 0), (0, 0, 1), "flange", 80, "PN63")
        with self.assertRaises(EngineeringError): build_manual_port((0, 0, 0), (0, 0, 1), "flange", 33, "PN16")
        with self.assertRaises(EngineeringError): build_manual_port((0, 0, 0), (0, 0, 1), "thread", 33)
        with self.assertRaises(EngineeringError): build_manual_port((0, 0, 0), (0, 0, 1), "weld", 80)
        self.assertIn("PN16", available_pns(80))
        with self.assertRaises(EngineeringError):
            build_manual_port((0, 0, 0), (0, 0, 1), "flange", 80, source_document="OEM-GA-REV-A")

    def test_other_thread_standards_are_recorded_but_not_assumed_to_be_bsp(self):
        r = build_manual_port((0, 0, 0), (0, 0, 1), "thread", 25, thread="R 1", thread_gender="male",
                              thread_standard="ISO 7-1 (BSPT)", seal_method="Thread sealant / compound", source_document="OEM-GA-REV-B")
        self.assertEqual((r.thread, r.thread_standard, r.thread_gender), ("R 1", "ISO 7-1", "male"))
        self.assertEqual(r.bore_dia_mm, 0.0)  # no thread profile dimensions are invented
        npt = build_manual_port((0, 0, 0), (0, 0, 1), "thread", 25, thread="1/2 NPT", thread_gender="female",
                                thread_standard="ASME B1.20.1 (NPT)", seal_method="Thread sealant / compound", source_document="OEM-GA-REV-B")
        self.assertEqual((npt.thread, npt.thread_standard), ("1/2 NPT", "ASME B1.20.1"))


class TestDeriveFromClick(unittest.TestCase):
    def test_plugged_flange_disc_is_recognised_by_its_od_and_pointed_away_from_the_pump(self):
        face = PlaneFace((200, 0, 0), (-1, 0, 0), 30000, 200, 200, outer_r=100.0, inner_r=None)        # closed disc, normal points into the pump
        d = derive_from_pick(face, body_center=(0, 0, 0))
        self.assertAlmostEqual(d["normal"][0], 1.0); self.assertTrue(any("reversed" in n for n in d["notes"]))
        self.assertIsNone(d["kind"])  # click geometry must not automatically classify the face as a flange
        self.assertTrue(any("not inferred" in n for n in d["notes"]))

    def test_threaded_bore_cylinder_gives_kind_size_and_mouth_position(self):
        cyl = CylFace((0, 0, 170), (0, 0, 1), 22.42, True, 30.0)                                         # K 40-200T delivery bore, spans z 155..185
        d = derive_from_pick(cyl, body_center=(0, 0, 0))
        self.assertIsNone(d["kind"]); self.assertIsNone(d["thread"]); self.assertIsNone(d["dn"])
        self.assertTrue(any("cannot distinguish" in n for n in d["notes"])); self.assertAlmostEqual(d["centre"][2], 185.0)
        self.assertAlmostEqual(d["normal"][2], 1.0)

    def test_pipe_spigot_cylinder_is_a_plain_end_with_the_matching_dn(self):
        spigot = CylFace((0, 0, 0), (1, 0, 0), 30.4, False, 40.0)                                        # OD 60.8 = DN50 EN 10255
        d = derive_from_pick(spigot, body_center=(-200, 0, 0))
        self.assertIsNone(d["kind"]); self.assertIsNone(d["dn"])
        self.assertTrue(any("cannot distinguish" in n for n in d["notes"])); self.assertAlmostEqual(d["centre"][0], 20.0)

    def test_non_surface_is_refused(self):
        with self.assertRaises(EngineeringError): derive_from_pick("nothing", (0, 0, 0))


class TestBoosterAroundUserDefinedPorts(unittest.TestCase):
    def pump(self, s, d): return PumpInfo("p", (0, -136, -160), (600, 136, 225)), s, d

    def test_a_pump_with_no_flanges_at_all_still_gets_a_complete_booster(self):
        source = "OEM pump GA drawing Rev A"
        s = build_manual_port((0, 0, 0), (-1, 0, 0), "thread", 50, thread="G 2", role="suction", thread_gender="female", ref_dir=(0, 1, 0),
                             thread_standard="ISO 228-1 (BSPP)", seal_method="Gasket or face seal", source_document=source)
        d = build_manual_port((100, 0, 225), (0, 0, 1), "thread", 40, thread="G 1 1/2", role="delivery", thread_gender="female", ref_dir=(1, 0, 0),
                             thread_standard="ISO 228-1 (BSPP)", seal_method="Gasket or face seal", source_document=source)
        pump, s, d = self.pump(s, d)
        pl = plan_booster(pump, s, d, 15, 1, 1, CAT, FL, COMP, BoosterOptions())
        assert any(part.kind == "heco_r207" for part in pl.parts)
        assert any(part.kind == "heco_en10241" for part in pl.parts)
        assert any(part.kind == "dacom_djv2b" for part in pl.parts)

    def test_a_plain_pipe_end_gets_a_welded_flange_and_then_the_normal_flanged_chain(self):
        s = build_manual_port((0, 0, 0), (-1, 0, 0), "plain", 80, "PN16", role="suction", ref_dir=(0, 1, 0), source_document="OEM GA Rev A")
        d = build_manual_port((100, 0, 225), (0, 0, 1), "plain", 65, "PN16", role="delivery", ref_dir=(1, 0, 0), source_document="OEM GA Rev A")
        pump, s, d = self.pump(s, d)
        pl = plan_booster(pump, s, d, 40, 1, 0, CAT, FL, COMP, BoosterOptions())
        pf = [p for p in pl.parts if p.name.startswith("Suction_PumpFlange")]
        self.assertEqual(len(pf), 1); self.assertEqual(pf[0].origin, (0.0, 0.0, 0.0)); self.assertEqual(pf[0].axis, (-1.0, 0.0, 0.0))     # sealing face outward
        self.assertTrue(any(p.kind == "bolts" for p in pl.parts)); self.assertTrue(any("welded" in w for w in pl.warnings))

    def test_a_closed_flanged_port_is_built_as_a_normal_flange(self):
        s = build_manual_port((0, 0, 0), (-1, 0, 0), "flange", 80, "PN16", role="suction", ref_dir=(0, 1, 0), source_document="OEM GA Rev A")
        d = build_manual_port((100, 0, 225), (0, 0, 1), "flange", 65, "PN16", role="delivery", ref_dir=(1, 0, 0), source_document="OEM GA Rev A")
        pump, s, d = self.pump(s, d)
        pl = plan_booster(pump, s, d, 40, 2, 1, CAT, FL, COMP, BoosterOptions())
        self.assertEqual(sum(p.kind == "pump" for p in pl.parts), 3); self.assertTrue(any(p.kind == "bfv" for p in pl.parts))


if __name__ == "__main__":
    unittest.main()

class TestNonStandardOEMPortRecords(unittest.TestCase):
    def test_victaulic_and_sanitary_are_recorded_without_faking_a_flange(self):
        from boostercad.interfaces.port_probe import describe, suggestion_from_port
        for kind, description, size in (
            ("grooved", "Victaulic Style 77 groove coupling interface", "DN80 / Style 77"),
            ("sanitary", "DIN 32676 clamp ferrule, Series A", "DN50 / 2 inch"),
            ("auto_coupling", "Grundfos guide-rail auto-coupling socket", "DN100 / exact pump type required"),
            ("profile", "OEM oval threaded connection plate", "G 1 1/2 oval flange"),
        ):
            p = build_manual_port((1, 2, 3), (0, 0, 1), kind, None, source_document="OEM GA Rev C",
                                  interface_description=description, size_designation=size,
                                  opening_width_mm=80 if kind == "profile" else None,
                                  opening_height_mm=50 if kind == "profile" else None)
            self.assertEqual(p.kind, kind)
            self.assertIsNone(p.confirmed_dn)
            self.assertEqual(p.end_geometry["source_document"], "OEM GA Rev C")
            self.assertIn("does not build this connection family", p.notes[0])
            self.assertIn("User-defined", describe(p))
            sg = suggestion_from_port(p)
            self.assertEqual(sg["kind"], kind)
            self.assertEqual(sg["source_document"], "OEM GA Rev C")

    def test_nonstandard_port_requires_description_and_source_document(self):
        with self.assertRaisesRegex(EngineeringError, "interface description"):
            build_manual_port((0,0,0), (0,0,1), "grooved", None,
                              interface_description="grooved", source_document="OEM Rev A")
        with self.assertRaisesRegex(EngineeringError, "drawing/datasheet"):
            build_manual_port((0,0,0), (0,0,1), "grooved", None,
                              interface_description="Victaulic", source_document="")
