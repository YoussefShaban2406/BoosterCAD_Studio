import tempfile, unittest
from pathlib import Path
from boostercad.interfaces.compatibility import Interface, check_interfaces
from boostercad.persistence.project import Project, save_project, load_project, sha256_file


class TestCompatibility(unittest.TestCase):
    A = dict(dn=80, standard="EN 1092-1", pressure_class="PN16", facing="B1",
             pcd_mm=160, hole_count=8, hole_dia_mm=18, bore_mm=80)

    def test_identical_ok(self):
        r = check_interfaces(Interface("a", **self.A), Interface("b", **self.A))
        self.assertTrue(r.ok); self.assertFalse(r.unverified)

    def test_same_dn_pn_but_different_drilling_rejected(self):
        b = dict(self.A, pcd_mm=150, hole_count=4)
        r = check_interfaces(Interface("a", **self.A), Interface("b", **b))
        self.assertFalse(r.ok)
        self.assertTrue(any("pcd" in e for e in r.errors))
        self.assertTrue(any("count" in e for e in r.errors))

    def test_standard_mismatch_rejected(self):
        b = dict(self.A, standard="ASME B16.5")
        self.assertFalse(check_interfaces(Interface("a", **self.A), Interface("b", **b)).ok)

    def test_missing_data_is_reported_not_assumed(self):
        r = check_interfaces(Interface("a", dn=80), Interface("b", dn=80))
        self.assertTrue(r.ok)  # nothing contradicts...
        self.assertTrue(r.unverified)  # ...but nothing is verified either


class TestPersistence(unittest.TestCase):
    def test_roundtrip_and_pump_count(self):
        p = Project(name="t", pump_model="X", total_flow_m3h=40, duty_pumps=2, standby_pumps=1)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.boostercad"
            save_project(p, f)
            q = load_project(f)
        self.assertEqual(p, q); self.assertEqual(q.total_pumps, 3)

    def test_project_folder_can_be_moved_and_v1_still_opens(self):
        import json, shutil
        from boostercad.persistence.project import resolve_pump_path
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "job"; (src / "pumps").mkdir(parents=True)
            pump = src / "pumps" / "p.step"; pump.write_bytes(b"step")
            save_project(Project(pump_step_path=str(pump)), src / "a.boostercad")
            dst = Path(d) / "moved"; shutil.move(str(src), str(dst))
            q = load_project(dst / "a.boostercad")
            self.assertEqual(q.pump_step_relpath, str(Path("pumps") / "p.step"))
            self.assertEqual(resolve_pump_path(q, dst / "a.boostercad"), (dst / "pumps" / "p.step").resolve())
            v1 = dst / "old.boostercad"   # a version-1 file has no relative path: the absolute path is used
            v1.write_text(json.dumps({"format_version": 1, "project": {"name": "old", "pump_step_path": str(dst / "pumps" / "p.step")}}), encoding="utf-8")
            self.assertEqual(resolve_pump_path(load_project(v1), v1), (dst / "pumps" / "p.step").resolve())
            (dst / "pumps" / "p.step").unlink()
            self.assertIsNone(resolve_pump_path(q, dst / "a.boostercad"))

    def test_sha256(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.step"; f.write_bytes(b"abc")
            self.assertEqual(sha256_file(f),
              "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


if __name__ == "__main__":
    unittest.main()
