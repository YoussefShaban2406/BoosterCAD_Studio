import unittest
import numpy as np
from boostercad.assembly import orientation as ori
from boostercad.geometry.primitives import CylFace, PlaneFace
from boostercad.interfaces.datasheet import assign_roles, find_sheet, load_sheets
from boostercad.interfaces.port_detection import PortCandidate, detect_ports, port_from_plane
from tests.test_port_detection import flange


def P(center, normal, kind="flange", dn=None, score=3, thread=None, *, pcd=145, holes=4, hole_dia=18, od=185, bore=65):
    p = PortCandidate(center, normal, pcd, holes, hole_dia, bore, od, center, kind=kind, thread=thread, thread_dn=dn if kind == "thread" else None, score=score)
    if kind == "flange":
        p.nominal_matches = [{"dn": dn, "pn": "PN16", "exact_drilling": True, "issues": []}]
    return p


class TestHoleless(unittest.TestCase):
    def test_nkp_suction_without_bolt_holes_found_from_face_only(self):
        # DN100 suction flange: annulus OD 220 / bore 100 facing -Z, NO bolt holes in the model
        face = PlaneFace((0, 0, -339), (0, 0, -1), 25000, 220, 220, outer_r=110.0, inner_r=50.0)
        back = PlaneFace((0, 0, -319), (0, 0, 1), 30000, 220, 220, outer_r=110.0, inner_r=None)   # inward facing, ignored
        ports = detect_ports([], [face, back], body_center=(0, 0, 150))
        self.assertEqual(len(ports), 1)
        p = ports[0]
        self.assertEqual((p.source, p.score), ("face", 1))
        self.assertAlmostEqual(p.outward_normal[2], -1.0)
        self.assertIsNone(p.suggested_dn)
        self.assertEqual(p.kind, "flange_candidate")
        self.assertEqual((p.pcd_mm, p.hole_count), (0, 0))
        self.assertTrue(any("bolt holes/PCD" in n for n in p.notes))

    def test_holes_port_not_duplicated_by_face_detection(self):
        c, p = flange((0, 0, 0), (1, 0, 0), 145, 4, 18, 65, 185)
        pl = [PlaneFace(p[0].center, p[0].normal, p[0].area, p[0].span_a, p[0].span_b, outer_r=92.5, inner_r=32.5)]
        self.assertEqual(len(detect_ports(c, pl, body_center=(-200, 0, 0))), 1)

    def test_ranking_puts_exact_standard_flanges_first(self):
        c, p = flange((0, 0, 0), (1, 0, 0), 145, 4, 18, 65, 185)
        decoy_c, decoy_p = flange((500, 0, 0), (0, 1, 0), 257.4, 8, 14, 120, 300)   # motor-flange-like, no standard match
        ports = detect_ports(c + decoy_c, p + decoy_p, body_center=(250, -300, 0))
        self.assertTrue(any(m.get("exact_drilling") for m in ports[0].nominal_matches))
        self.assertIsNone(ports[0].suggested_dn)
        self.assertEqual(ports[0].score, 2)  # review priority, not confirmation
        self.assertEqual(ports[-1].score, 1)

    def test_manual_pick_converts_a_face(self):
        f = PlaneFace((10, 0, 0), (-1, 0, 0), 9000, 200, 200, outer_r=100.0, inner_r=40.0)     # DN80 OD200
        pc = port_from_plane(f, body_center=(-100, 0, 0))
        self.assertIsNone(pc.suggested_dn); self.assertEqual(pc.kind, "flange_candidate")
        self.assertAlmostEqual(pc.outward_normal[0], 1.0)  # flipped away from body
        t = port_from_plane(PlaneFace((0, 0, 185), (0, 0, 1), 5000, 70, 70, outer_r=35.0, inner_r=22.42), body_center=(0, 0, 0))
        self.assertEqual(t.kind, "thread_candidate")
        self.assertIsNone(t.thread)  # diameter similarity is not a thread designation


class TestDatasheetAssist(unittest.TestCase):
    def test_sheet_matching_by_filename(self):
        k, s = find_sheet("1794_NKP-G_80-160_169-A-BAQE-22-2_cod_1D5211BEB.stp")
        self.assertEqual(k, "NKP-G_80-160"); self.assertEqual((s["suction"]["dn"], s["delivery"]["dn"]), (100, 80))
        self.assertEqual(find_sheet("NKV_32-13_60167545.stp")[0], "NKV_32-13")    # not confused with NKV_32-1x
        self.assertEqual(find_sheet("something_else.stp")[0], None)

    def test_roles_assigned_by_size_when_dn_differs(self):
        ports = [
            P((0, 0, 0), (1, 0, 0), dn=80, pcd=160, holes=4, hole_dia=18, od=200, bore=80),
            P((0, 0, 200), (0, 0, 1), dn=65, pcd=145, holes=4, hole_dia=18, od=185, bore=65),
            P((0, 0, 0), (0, 1, 0), dn=125, score=0, pcd=250, holes=6, hole_dia=22, od=310, bore=125),
        ]
        s, d, msg = assign_roles(ports, find_sheet("K_50-800T_cod.stp")[1])
        self.assertEqual((s, d), (0, 1))
        self.assertIn("confirm roles against the pump flow arrow", msg)

    def test_equal_dn_is_never_guessed(self):
        ports = [P((-160, 0, 105), (-1, 0, 0), dn=65), P((160, 0, 105), (1, 0, 0), dn=65)]
        s, d, msg = assign_roles(ports, find_sheet("NKV_32-5_60167529.stp")[1])
        self.assertEqual((s, d), (None, None)); self.assertIn("must be confirmed by the user", msg)

    def test_missing_size_reported(self):
        s, d, msg = assign_roles([P((0, 0, 0), (1, 0, 0), dn=80)], find_sheet("K_50-800T.stp")[1])
        self.assertIsNone(d); self.assertIn("No unique, complete measured drilling match", msg)


class TestOrientation(unittest.TestCase):
    def test_top_discharge_pump_up_is_delivery_normal_and_rotates_to_z(self):
        # NKP-G: file is Y-up (delivery +Y), suction along -Z
        s = P((0, 0, -339), (0, 0, -1), dn=100); d = P((0, 225, 484), (0, 1, 0), dn=80)
        up = ori.guess_up(s, d, ((-184, -184, -339), (200, 286, 609)))
        self.assertEqual(tuple(np.round(up, 3)), (0, 1, 0))
        axis, deg = ori.rotation_to_z(up)
        ori.orient_ports([s, d], axis, deg)
        self.assertAlmostEqual(d.outward_normal[2], 1.0, places=6)      # delivery now points up
        self.assertAlmostEqual(abs(s.outward_normal[0]) + abs(s.outward_normal[1]), 1.0, places=6)  # suction horizontal

    def test_inline_vertical_pump_up_is_long_axis_toward_motor(self):
        s = P((-160, 0, 105), (-1, 0, 0), dn=65); d = P((160, 0, 105), (1, 0, 0), dn=65)
        up = ori.guess_up(s, d, ((-160, -145, -30), (160, 145, 1785)))
        self.assertEqual(tuple(np.round(up, 3)), (0, 0, 1))

    def test_z_up_is_identity_and_bbox_rotation(self):
        self.assertIsNone(ori.rotation_to_z((0, 0, 1)))
        lo, hi = ori.rotate_bbox(((0, 0, 0), (1, 2, 3)), (1, 0, 0), 90)
        self.assertEqual((round(hi[1] - lo[1]), round(hi[2] - lo[2])), (3, 2))


if __name__ == "__main__":
    unittest.main()
