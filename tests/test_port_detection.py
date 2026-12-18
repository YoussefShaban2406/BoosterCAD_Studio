import math, unittest
from boostercad.geometry.primitives import CylFace, PlaneFace
from boostercad.interfaces.port_detection import detect_ports


def flange(centre, axis, pcd, n, hole_d, bore_d, od, phase_deg=45.0):
    """Synthetic flange from drawing data: holes on PCD, coaxial bore, round flange face."""
    ax = axis; cx, cy, cz = centre
    u = (0, 1, 0) if abs(ax[0]) > 0.9 else (1, 0, 0)
    v = (ax[1]*u[2]-ax[2]*u[1], ax[2]*u[0]-ax[0]*u[2], ax[0]*u[1]-ax[1]*u[0])
    cyls = []
    for k in range(n):
        a = math.radians(phase_deg + 360.0 * k / n)
        o = tuple(c + pcd/2*(math.cos(a)*u[i] + math.sin(a)*v[i]) for i, c in enumerate(centre))
        cyls.append(CylFace(o, ax, hole_d/2, True))
        cyls.append(CylFace(o, ax, hole_d/2, True))      # half-face duplicate, as in real STEP
    cyls.append(CylFace(centre, ax, bore_d/2, True))
    plane = PlaneFace(centre, ax, math.pi*(od**2-bore_d**2)/4, od, od)
    return cyls, [plane]


class TestDrawingGroundTruth(unittest.TestCase):
    def test_drawing1_dn80_suction_dn65_delivery_plus_feet_decoys(self):
        c1, p1 = flange((0, 0, 0), (-1, 0, 0), 160, 4, 18, 80, 200)
        c2, p2 = flange((100, 0, 225), (0, 0, 1), 145, 4, 18, 65, 185)
        feet = [CylFace((x, y, 0), (0, 0, 1), 7, True) for x in (50, 262) for y in (-136.5, 136.5)]  # 212 x 273, rectangular
        sq = [CylFace((x, y, 0), (0, 1, 0), 7, True) for x in (10, 60) for y in (10, 60)]            # square, no bore
        ports = detect_ports(c1 + c2 + feet + sq, p1 + p2)
        self.assertEqual(len(ports), 2)
        by = {round(p.pcd_mm): p for p in ports}
        s, d = by[160], by[145]
        self.assertEqual((s.hole_count, round(s.hole_dia_mm), round(s.bore_dia_mm), round(s.flange_od_mm)), (4, 18, 80, 200))
        self.assertEqual((d.hole_count, round(d.hole_dia_mm), round(d.bore_dia_mm), round(d.flange_od_mm)), (4, 18, 65, 185))
        self.assertTrue(all(p.role is None for p in ports))             # role never inferred
        # DN65 4x18 matches the standard exactly; DN80 4-hole must be FLAGGED (standard has 8)
        self.assertTrue(any(m["dn"] == 65 and m["exact_drilling"] for m in d.nominal_matches))
        m80 = [m for m in s.nominal_matches if m["dn"] == 80]
        self.assertTrue(m80 and not m80[0]["exact_drilling"])
        self.assertIn("hole count", m80[0]["issues"][0])

    def test_nkv_opposed_inline_ports(self):
        a, pa = flange((-160, 0, 105), (-1, 0, 0), 145, 4, 19, 65, 185)
        b, pb = flange((160, 0, 105), (1, 0, 0), 145, 4, 19, 65, 185)
        ports = detect_ports(a + b, pa + pb)
        self.assertEqual(len(ports), 2)
        self.assertAlmostEqual(ports[0].outward_normal[0] * ports[1].outward_normal[0], -1.0)

    def test_no_bore_or_no_face_means_not_a_port(self):
        c, p = flange((0, 0, 0), (1, 0, 0), 145, 4, 18, 65, 185)
        self.assertEqual(detect_ports(c, []), [])          # flange face removed -> not a port
        dbg = []
        pc = detect_ports(c[:-1], p, debug=dbg)            # bore not a plain cylinder -> still found, flagged
        self.assertEqual(len(pc), 1); self.assertTrue(any("bore" in n for n in pc[0].notes))
        detect_ports(c, [], debug=dbg); self.assertTrue(any("NO planar flange face" in m for m in dbg))

    def test_ambiguous_nonstandard_flange_reports_note(self):
        c, p = flange((0, 0, 0), (1, 0, 0), 133, 4, 18, 50, 170)
        pc = detect_ports(c, p)[0]
        self.assertTrue(any("no exact standard drilling profile" in n for n in pc.notes))


class TestCustomTwoHolePorts(unittest.TestCase):
    def test_two_hole_oval_port_requires_coaxial_bore_and_mating_face(self):
        holes = [CylFace((50, -40, 0), (1, 0, 0), 7, True, 18),
                 CylFace((50, 40, 0), (1, 0, 0), 7, True, 18),
                 CylFace((48, 0, 0), (1, 0, 0), 25, True, 35)]
        face = PlaneFace((50, 0, 0), (1, 0, 0), 8000, 100, 100, None, 25)
        ports = detect_ports(holes, [face], body_center=(0, 0, 0))
        self.assertEqual(len(ports), 1)
        p = ports[0]
        self.assertEqual((p.source, p.kind, p.hole_count), ("custom_2hole", "flange_candidate", 2))
        self.assertAlmostEqual(p.pcd_mm, 80.0)
        self.assertAlmostEqual(p.bore_dia_mm, 50.0)
        self.assertEqual(p.nominal_matches, [])
        self.assertIsNone(p.suggested_dn)
        self.assertIsNone(p.role)
        self.assertTrue(any("no standard drilling" in n for n in p.notes))

    def test_two_holes_without_a_bore_are_not_promoted_to_a_port(self):
        holes = [CylFace((50, -40, 0), (1, 0, 0), 7, True, 18),
                 CylFace((50, 40, 0), (1, 0, 0), 7, True, 18)]
        face = PlaneFace((50, 0, 0), (1, 0, 0), 8000, 100, 100)
        self.assertEqual(detect_ports(holes, [face], body_center=(0, 0, 0)), [])

    def test_opposed_threaded_openings_on_same_axis_remain_separate(self):
        planes = [
            PlaneFace((15, 0, 0), (1, 0, 0), 5000, 80, 80, openings=((15, 0, 0, 22.42),)),
            PlaneFace((-15, 0, 0), (-1, 0, 0), 5000, 80, 80, openings=((-15, 0, 0, 22.42),)),
        ]
        ports = detect_ports([], planes, body_center=(0, 0, 0))
        self.assertEqual(len(ports), 2)
        self.assertAlmostEqual(ports[0].outward_normal[0] * ports[1].outward_normal[0], -1.0)

    def test_degenerate_step_descriptors_are_skipped(self):
        bad_cyl = CylFace((0, 0, 0), (0, 0, 0), 20, True, 25)
        bad_plane = PlaneFace((0, 0, 0), (float("nan"), 0, 0), 100, 10, 10)
        self.assertEqual(detect_ports([bad_cyl], [bad_plane]), [])


if __name__ == "__main__":
    unittest.main()


class TestOutwardSenseAndThreads(unittest.TestCase):
    def test_back_face_larger_than_sealing_face_does_not_flip_direction(self):
        # delivery flange on top of a pump centred at origin: sealing face at z=225 (normal +Z, outward),
        # back face at z=205 is LARGER (merges into casting) and its normal points DOWN into the pump.
        c, p = flange((0, 0, 225), (0, 0, 1), 145, 4, 18, 65, 185)
        back = PlaneFace((0, 0, 205), (0, 0, -1), 99999.0, 260, 260)
        ports = detect_ports(c, p + [back], body_center=(0, 0, 50))
        self.assertEqual(len(ports), 1)
        self.assertAlmostEqual(ports[0].outward_normal[2], 1.0)
        self.assertAlmostEqual(ports[0].mating_plane_point[2], 225.0)

    def test_real_k40_200t_threaded_ports(self):
        # numbers from the actual STEP: bore R22.42 on Z at z=185, bore R28.69 on Y at y=-55
        cyl = [CylFace((0, 0, 170), (0, 0, 1), 22.42, True, 30.0),          # spans z 155..185
               CylFace((0, -40, 0), (0, 1, 0), 28.69, True, 30.0)]          # spans y -55..-25
        pl = [PlaneFace((0, 0, 185), (0, 0, 1), 5000, 70, 70),
              PlaneFace((0, -55, 0), (0, -1, 0), 6000, 80, 80)]
        ports = detect_ports(cyl, pl, body_center=(0, 150, 0))
        self.assertEqual(len(ports), 2)
        by = {round(p.bore_dia_mm, 1): p for p in ports}
        self.assertIn(44.8, by)
        self.assertIsNone(by[44.8].thread)
        self.assertIsNone(by[44.8].thread_dn)
        self.assertAlmostEqual(by[44.8].outward_normal[2], 1.0)
        self.assertAlmostEqual(by[44.8].center[2], 185.0)
        self.assertTrue(all(p.kind == "thread_candidate" and p.role is None for p in ports))
        self.assertTrue(any("does NOT prove a thread" in n for p in ports for n in p.notes))
        sus = [p for p in ports if abs(p.outward_normal[1]) > 0.9][0]
        self.assertAlmostEqual(sus.outward_normal[1], -1.0)       # suction faces away from body (-Y)

    def test_internal_bore_without_mouth_is_not_a_port(self):
        cyl = [CylFace((0, 0, 100), (0, 0, 1), 22.42, True, 30.0)]
        self.assertEqual(detect_ports(cyl, [], body_center=(0, 0, 0)), [])


class TestNKV3DN25(unittest.TestCase):
    def test_dn25_opposed_ports_of_the_nkv3_are_recognised_as_exact_standard_flanges(self):
        # measured from NKV 3-x: OD 115, PCD 85, 4 x D14, bore 25, at y=-/+125, z=-50, axes -Y / +Y
        a, pa = flange((0, -125, -50), (0, -1, 0), 85, 4, 14, 25, 115)
        b, pb = flange((0, 125, -50), (0, 1, 0), 85, 4, 14, 25, 115)
        motor_c, motor_p = flange((0, 0, 21), (0, 0, 1), 169.7, 4, 13, 137, 233.1)       # base/motor pattern: no standard match
        ports = detect_ports(a + b + motor_c, pa + pb + motor_p, body_center=(0, 0, 250))
        hydraulic_candidates = [p for p in ports if p.hole_count == 4 and abs(p.bore_dia_mm - 25) < 0.1]
        self.assertEqual(len(hydraulic_candidates), 2)
        self.assertTrue(all(p.kind == "flange_candidate" and p.suggested_dn is None for p in hydraulic_candidates))
        self.assertTrue(all(p.role is None for p in ports))
        self.assertAlmostEqual(hydraulic_candidates[0].outward_normal[1] * hydraulic_candidates[1].outward_normal[1], -1.0)


class TestCustomThreeHolePorts(unittest.TestCase):
    def test_three_hole_pattern_is_retained_as_unclassified_candidate(self):
        centre = (30.0, 0.0, 0.0); axis = (1.0, 0.0, 0.0)
        holes = []
        for deg in (0, 120, 240):
            a = math.radians(deg)
            holes.append(CylFace((30.0, 35.0*math.cos(a), 35.0*math.sin(a)), axis, 5.5, True, 18.0))
        holes.append(CylFace(centre, axis, 22.0, True, 25.0))
        face = PlaneFace(centre, axis, 5000.0, 90.0, 90.0, None, 22.0)
        ports = detect_ports(holes, [face], body_center=(0, 0, 0))
        custom = [p for p in ports if p.source == "custom_3hole"]
        self.assertEqual(len(custom), 1)
        self.assertEqual(custom[0].kind, "flange_candidate")
        self.assertEqual(custom[0].hole_count, 3)
        self.assertIsNone(custom[0].suggested_dn)
        self.assertIsNone(custom[0].role)
