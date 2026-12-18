import unittest
from boostercad.assembly.options import BoosterOptions
from boostercad.assembly.planner import PumpInfo, plan_booster, load_components
from boostercad.engineering.pipe_catalogue import PipeCatalogue
from boostercad.interfaces.port_detection import PortCandidate, load_flange_table

CAT, FL, COMP = PipeCatalogue.load(), load_flange_table(), load_components()

def port(centre, normal, ref, pcd, n, hd, bore, od, dn):
    ang = [45.0 + 360.0 * k / n for k in range(n)]
    pc = PortCandidate(centre, normal, pcd, n, hd, bore, od, centre, ref_dir=ref, hole_angles_deg=ang, kind="flange"); pc.confirmed_dn = dn
    return pc

def k_pump():
    s = port((0, 0, 0), (-1, 0, 0), (0, 1, 0), 160, 4, 18, 80, 200, 80)
    d = port((100, 0, 225), (0, 0, 1), (1, 0, 0), 145, 4, 18, 65, 185, 65)
    return PumpInfo("K", (0, -136, -160), (600, 136, 225)), s, d

class TestPressureGauge(unittest.TestCase):
    def test_delivery_manifold_gets_single_pressure_gauge_and_no_suction_gauge(self):
        pump, s, d = k_pump()
        pl = plan_booster(pump, s, d, 40, 2, 1, CAT, FL, COMP, BoosterOptions())
        gauges = [p for p in pl.parts if p.kind == "gauge"]
        self.assertEqual(len(gauges), 1)
        self.assertEqual(gauges[0].name, "Delivery_PressureGauge")
        self.assertTrue(any(p.name == "Delivery_GaugeNipple" for p in pl.parts))
        self.assertFalse(any("Suction" in p.name and p.kind == "gauge" for p in pl.parts))
        self.assertTrue(any("DELIVERY manifold only" in n for n in pl.notes))
