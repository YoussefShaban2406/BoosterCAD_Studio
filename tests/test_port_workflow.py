import math
import unittest

from boostercad.core.models import EngineeringError
from boostercad.engineering.pipe_catalogue import PipeCatalogue
from boostercad.interfaces.port_detection import PortCandidate
from boostercad.interfaces.workflow import infer_layout_dn, measured_opening_diameter, prepare_selected_interface


CAT = PipeCatalogue.load()


def candidate(**kw):
    values = dict(center=(0, 0, 0), outward_normal=(1, 0, 0), pcd_mm=0.0,
                  hole_count=0, hole_dia_mm=0.0, bore_dia_mm=43.6,
                  flange_od_mm=None, mating_plane_point=(0, 0, 0), kind="unclassified",
                  source="opening")
    values.update(kw)
    return PortCandidate(**values)


class TestSimplePortWorkflow(unittest.TestCase):
    def test_circular_opening_uses_measured_step_diameter_for_layout_dn(self):
        port = candidate(bore_dia_mm=43.6)
        dn = infer_layout_dn(port, CAT)
        self.assertIn(dn, [p.dn for p in CAT.pipes])
        self.assertEqual(prepare_selected_interface(port, CAT).kind, "detected")
        self.assertEqual(port.detected_dn, dn)

    def test_non_circular_opening_uses_measured_area(self):
        port = candidate(bore_dia_mm=0.0, opening_area_mm2=math.pi * 32.0**2 / 4.0,
                         opening_shape="obround", opening_width_mm=40.0, opening_height_mm=28.0)
        self.assertAlmostEqual(measured_opening_diameter(port), 32.0, places=6)
        self.assertIn(infer_layout_dn(port, CAT), [p.dn for p in CAT.pipes])

    def test_exact_flange_pattern_match_takes_precedence_over_bore_lookup(self):
        port = candidate(kind="flange_candidate", source="holes", bore_dia_mm=65.0,
                         hole_count=4, pcd_mm=145.0, hole_dia_mm=18.0,
                         flange_od_mm=185.0,
                         nominal_matches=[{"dn": 65, "exact_drilling": True}])
        self.assertEqual(infer_layout_dn(port, CAT), 65)
        self.assertEqual(prepare_selected_interface(port, CAT).kind, "flange")

    def test_unmeasurable_interface_is_not_assigned_an_arbitrary_dn(self):
        port = candidate(bore_dia_mm=0.0, opening_area_mm2=0.0,
                         opening_width_mm=0.0, opening_height_mm=0.0)
        with self.assertRaises(EngineeringError):
            infer_layout_dn(port, CAT)


if __name__ == "__main__":
    unittest.main()
