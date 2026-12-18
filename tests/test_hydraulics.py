import math, unittest
from boostercad.core.models import EngineeringError, Side
from boostercad.engineering import hydraulics as h
from boostercad.engineering.pipe_catalogue import PipeCatalogue
from boostercad.engineering.configuration import select_configuration
from boostercad.core.models import Configuration

CAT = PipeCatalogue.load()


class TestFormulas(unittest.TestCase):
    def test_min_bore_known_value(self):
        # 15 m3/h @1.5 m/s -> 59.5 mm
        self.assertAlmostEqual(h.min_bore_mm(15, 1.5), 59.49, delta=0.05)

    def test_capacity_roundtrip(self):
        d = h.min_bore_mm(40, 2.5)
        self.assertAlmostEqual(h.pipe_capacity_m3h(d, 2.5), 40, places=6)

    def test_invalid_inputs(self):
        with self.assertRaises(EngineeringError):
            h.min_bore_mm(0, 1.5)

    def test_id_is_od_minus_walls_not_nominal(self):
        p = CAT.by_dn(50)
        self.assertAlmostEqual(p.id_mm, 60.8 - 2 * 3.6)
        self.assertNotEqual(p.id_mm, 50)


class TestBenchmarks(unittest.TestCase):
    # Suction cases per spec: 15->2 1/2", 26->3", 40->4", 100->6"
    SUCTION = {15: "2 1/2\"", 26: "3\"", 40: "4\"", 100: "6\""}
    DELIVERY = {15: "2\"", 26: "2 1/2\"", 40: "3\"", 100: "5\""}

    def test_reference_cases(self):
        for q in self.SUCTION:
            s, d = h.size_booster(CAT, q)
            self.assertEqual(s.pipe.nps, self.SUCTION[q], f"suction {q}")
            self.assertEqual(d.pipe.nps, self.DELIVERY[q], f"delivery {q}")

    def test_never_undersized_and_within_velocity(self):
        for q in (5, 15, 26, 40, 77, 100):
            for side in Side:
                sel = h.select_header(CAT, q, side)
                self.assertGreaterEqual(sel.capacity_m3h, q)
                self.assertLessEqual(sel.actual_velocity_mps, sel.max_velocity_mps + 1e-9)

    def test_smallest_qualifying(self):
        for q in (15, 26, 40, 100):
            for side in Side:
                sel = h.select_header(CAT, q, side)
                smaller = [p for p in CAT.pipes if p.id_mm < sel.pipe.id_mm]
                for p in smaller:
                    self.assertLess(h.pipe_capacity_m3h(p.id_mm, sel.max_velocity_mps), q)

    def test_catalogue_exhausted_fails_loudly(self):
        with self.assertRaises(EngineeringError):
            h.select_header(CAT, 5000, Side.SUCTION)


class TestConfiguration(unittest.TestCase):
    def test_small(self):
        self.assertEqual(select_configuration(65, 50), Configuration.SMALL)

    def test_large_if_either_exceeds(self):
        self.assertEqual(select_configuration(65, 80), Configuration.LARGE)
        self.assertEqual(select_configuration(100, 50), Configuration.LARGE)


if __name__ == "__main__":
    unittest.main()
