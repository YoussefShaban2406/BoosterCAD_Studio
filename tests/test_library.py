import tempfile, unittest
from pathlib import Path
from boostercad.interfaces.port_detection import PortCandidate
from boostercad.persistence import pump_library


class TestLibrary(unittest.TestCase):
    def test_roundtrip_and_checksum(self):
        s = PortCandidate((0, 0, 0), (-1, 0, 0), 160, 4, 18, 80, 200, (0, 0, 0), ref_dir=(0, 1, 0), hole_angles_deg=[45, 135, 225, 315], kind="flange")
        d = PortCandidate((1, 2, 3), (0, 0, 1), 145, 4, 18, 65, 185, (1, 2, 3), ref_dir=(1, 0, 0), hole_angles_deg=[45, 135, 225, 315], kind="flange")
        s.confirmed_dn, d.confirmed_dn, s.role, d.role = 80, 65, "suction", "delivery"
        with tempfile.TemporaryDirectory() as t:
            step = Path(t) / "x.stp"; step.write_bytes(b"ISO-10303-21;")
            j = pump_library.save_pump("K 50/800", step, s, d, lib=t)
            name, path, s2, d2 = pump_library.load_pump(j)
            self.assertEqual((name, s2, d2), ("K 50/800", s, d))
            path.write_bytes(b"tampered")
            with self.assertRaises(ValueError): pump_library.load_pump(j)


if __name__ == "__main__":
    unittest.main()
