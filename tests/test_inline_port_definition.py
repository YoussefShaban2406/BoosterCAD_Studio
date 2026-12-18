import unittest
from boostercad.core.models import EngineeringError
from boostercad.interfaces.manual_port import confirm_port_candidate
from boostercad.interfaces.port_detection import PortCandidate


class TestInlinePortDefinition(unittest.TestCase):
    def smooth(self, bore=50.0, od=60.3):
        return PortCandidate(
            center=(0.0, 0.0, 0.0), outward_normal=(1.0, 0.0, 0.0),
            pcd_mm=0.0, hole_count=0, hole_dia_mm=0.0,
            bore_dia_mm=bore, flange_od_mm=None, mating_plane_point=(0.0, 0.0, 0.0),
            kind="smooth", source="smooth_bore", nozzle_od_mm=od,
            ref_dir=(0.0, 1.0, 0.0))

    def test_unknown_smooth_candidate_is_not_automatically_classified(self):
        with self.assertRaisesRegex(EngineeringError, "Select Threaded or Plain"):
            confirm_port_candidate(self.smooth(), "suction", 50, end_type="detected")

    def test_plain_nozzle_confirmed_in_existing_workflow(self):
        p = confirm_port_candidate(
            self.smooth(), "suction", 50, end_type="plain",
            connection_method="butt_weld", bore_id_mm=50.0,
            nozzle_od_mm=60.3, wall_thickness_mm=5.15)
        self.assertEqual(p.kind, "plain")
        self.assertEqual(p.role, "suction")
        self.assertEqual(p.end_geometry["weld_method"], "butt_weld")
        self.assertAlmostEqual(p.wall_thickness_mm, 5.15)

    def test_plain_nozzle_requires_explicit_method(self):
        with self.assertRaisesRegex(EngineeringError, "choose Direct butt-weld"):
            confirm_port_candidate(self.smooth(), "delivery", 50, end_type="plain",
                                   bore_id_mm=50, nozzle_od_mm=60.3, wall_thickness_mm=5.15)

    def test_threaded_rp_connection(self):
        p = confirm_port_candidate(
            self.smooth(), "delivery", 50, end_type="thread",
            thread_designation="Rp 2", thread_gender="female")
        self.assertEqual(p.kind, "thread")
        self.assertEqual(p.thread_standard, "ISO 7-1")
        self.assertEqual(p.thread, "Rp 2")
        self.assertEqual(p.role, "delivery")

    def test_threaded_connection_requires_gender(self):
        with self.assertRaisesRegex(EngineeringError, "select male or female"):
            confirm_port_candidate(self.smooth(), "suction", 50, end_type="thread",
                                   thread_designation="G 2")

    def test_existing_detected_flange_is_preserved(self):
        flange = PortCandidate(
            center=(1, 2, 3), outward_normal=(0, 0, 1), pcd_mm=160, hole_count=8,
            hole_dia_mm=18, bore_dia_mm=80, flange_od_mm=200,
            mating_plane_point=(1, 2, 3), kind="flange", source="holes")
        p = confirm_port_candidate(flange, "suction", 80, end_type="detected")
        self.assertEqual((p.pcd_mm, p.hole_count, p.hole_dia_mm), (160, 8, 18))
        self.assertEqual(p.confirmed_dn, 80)

    def test_welded_mating_flange_needs_pressure_class(self):
        with self.assertRaisesRegex(EngineeringError, "pressure class"):
            confirm_port_candidate(self.smooth(), "suction", 50, end_type="plain",
                                   connection_method="welded_flange", bore_id_mm=50,
                                   nozzle_od_mm=60.3, wall_thickness_mm=5.15)


if __name__ == "__main__":
    unittest.main()
