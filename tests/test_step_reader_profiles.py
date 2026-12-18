import unittest
import cadquery as cq
from boostercad.geometry.step_reader import extract_descriptors


class TestStepReaderNonCircularProfiles(unittest.TestCase):
    def test_step_brep_retains_ellipse_and_rectangular_inner_wires(self):
        # A real OCC B-rep test: both holes are through-openings in the same planar top face.
        plate = cq.Workplane("XY").box(120, 80, 10)
        plate = plate.faces(">Z").workplane().ellipse(18, 9).cutThruAll()
        plate = plate.faces(">Z").workplane().center(35, 0).rect(14, 8).cutThruAll()
        cylinders, planes = extract_descriptors([plate.val()])
        profiles = [profile for face in planes for profile in face.profiles]
        self.assertGreaterEqual(len(profiles), 2)
        dims = sorted(tuple(sorted((round(p.span_a, 1), round(p.span_b, 1)))) for p in profiles)
        self.assertIn((18.0, 36.0), dims)
        self.assertIn((8.0, 14.0), dims)
        self.assertTrue(all(p.area_mm2 > 0 and p.perimeter_mm > 0 for p in profiles))


if __name__ == "__main__":
    unittest.main()
