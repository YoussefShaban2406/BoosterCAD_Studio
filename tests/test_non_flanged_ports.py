"""Non-flanged ports (tapped openings in flat faces, plain spigots) and the hover/click probe.

Dimensions come from real Grundfos CM 25-3 / CM 32-2 'Rp' pump STEP files studied for this feature:
  CM32 head: four tapped openings, dia 55.6 mm (G 2 minor 56.66 - 1.06), on a square of +-49.3 mm, in big flat faces (Ro 176.5)
  CM25 head: tapped opening dia 43.6 mm (G 1 1/2 minor 44.85 - 1.2); boss mouth dia 30.5 mm (G 1 minor 30.29) on one axis
No STEP file is stored in the repository; these are the measured numbers only.
"""
import math
import unittest
import numpy as np
from boostercad.geometry.primitives import PlaneFace, CylFace, OpeningProfile
from boostercad.interfaces.port_detection import detect_ports, load_threads, PortCandidate
from boostercad.interfaces.port_openings import (match_thread_diameter, opening_to_port, detect_opening_ports, detect_spigot_ports,
                                                 _is_bolt_pattern)
from boostercad.interfaces import port_probe
from boostercad.interfaces.role_hint import role_hint, classify, pump_axis

Y = (0.0, 1.0, 0.0)


def face(c, openings, n=Y, ro=176.5):
    return PlaneFace(tuple(c), n, 90000.0, 2 * ro, 2 * ro, ro, min((o[3] for o in openings), default=None), tuple(openings))


def cm32_openings(y=58.7, r=27.8, a=49.3):
    return [(sx * a, y, sz * a, r) for sx in (1, -1) for sz in (1, -1)]


class TestThreadDiameterMatching(unittest.TestCase):
    T = load_threads()

    def test_tap_drill_diameters_of_the_real_pumps(self):
        self.assertEqual(match_thread_diameter(55.6, self.T)[0]["name"], "G 2")           # CM32 (1.06 under the minor)
        self.assertEqual(match_thread_diameter(43.64, self.T)[0]["name"], "G 1 1/2")      # CM25 (1.2 under the minor)
        self.assertEqual(match_thread_diameter(30.46, self.T)[0]["name"], "G 1")

    def test_unrelated_diameters_match_nothing_and_sizes_never_overlap(self):
        for d in (12.0, 51.8, 64.0, 100.0): self.assertEqual(match_thread_diameter(d, self.T), [], d)
        for t in self.T:
            for mid in (t["minor"] - 1.2, t["minor"], t["major"]):
                self.assertEqual(len(match_thread_diameter(mid, self.T)), 1, (t["name"], mid))


class TestOpeningDetection(unittest.TestCase):
    def test_cm32_four_tapped_openings_on_two_faces(self):
        ops = cm32_openings()
        planes = [face((-2, 59, -52), [o for o in ops if o[2] < 0]), face((2, 59, 52), [o for o in ops if o[2] > 0])]
        ports = detect_ports([], planes, body_center=(0, -100, 0))
        self.assertEqual(len(ports), 4)
        self.assertTrue(all(p.kind == "thread_candidate" and p.thread is None and p.source == "opening" and p.role is None for p in ports))
        self.assertTrue(all(any("BSP screening candidate G 2" in n for n in p.notes) for p in ports))
        self.assertTrue(all(abs(p.bore_dia_mm - 55.6) < 1e-6 and p.outward_normal == Y for p in ports))

    def test_all_four_on_one_face_are_not_mistaken_for_a_bolt_pattern(self):
        ports = detect_ports([], [face((0, 59, 0), cm32_openings())], body_center=(0, -100, 0))
        self.assertEqual(len(ports), 4)

    def test_real_bolt_hole_patterns_are_not_ports(self):
        bolts = [(80 * math.cos(math.radians(a)), 59, 80 * math.sin(math.radians(a)), 9.0) for a in range(0, 360, 45)]
        self.assertTrue(_is_bolt_pattern(bolts, 9.0))
        self.assertFalse(_is_bolt_pattern(cm32_openings(), 27.8))
        self.assertEqual(detect_opening_ports([face((0, 59, 0), bolts)], body_center=(0, -100, 0)), [])

    def test_face_looking_into_the_body_gives_no_port(self):
        self.assertEqual(detect_opening_ports([face((0, 59, 0), cm32_openings(), n=(0, -1, 0))], body_center=(0, -100, 0)), [])

    def test_coaxial_mouths_keep_the_outermost_one_whatever_the_face_order(self):
        outer = face((0, 15, -58), [(0, 15, -58, 15.23)], ro=26.8)               # boss mouth, G 1
        inner = face((0, 5, -58), [(0, 5, -58, 21.82)])                          # deeper opening, G 1 1/2
        for planes in ([outer, inner], [inner, outer]):
            ports = detect_opening_ports(planes, body_center=(0, -100, 0))
            self.assertEqual([p.thread for p in ports], [None])
            self.assertEqual([p.kind for p in ports], ["thread_candidate"])
            self.assertTrue(any("coaxial opening" in n and "43.6" in n for n in ports[0].notes))

    def test_openings_of_an_existing_flange_are_not_reported_twice(self):
        f = face((0, 59, 0), [(0, 59, 0, 27.8)])
        flange = PortCandidate((0, 59, 0), Y, 160.0, 8, 18.0, 55.6, 200.0, (0, 59, 0), kind="flange")
        self.assertEqual(detect_opening_ports([f], [flange], (0, -100, 0)), [])


    def test_selected_thread_candidate_retains_threaded_branch_identity_and_layout_dn(self):
        from boostercad.interfaces.workflow import prepare_selected_interface
        from boostercad.engineering.pipe_catalogue import PipeCatalogue
        # CM25-style 43.6 mm tapped opening is a geometry-only candidate close to G 1 1/2 / DN40.
        candidate = opening_to_port((0, 59, 0), Y, 43.6 / 2, __import__(
            "boostercad.interfaces.port_detection", fromlist=["load_threads"]
        ).load_threads())
        selected = prepare_selected_interface(candidate, PipeCatalogue.load())
        self.assertEqual(selected.kind, "thread_candidate")
        self.assertEqual(selected.detected_dn, 40)
        self.assertEqual(selected.end_geometry["connection_gender_candidate"], "female")
        self.assertFalse(selected.end_geometry["thread_standard_confirmed"])
        self.assertTrue(selected.thread_size_candidates)

    def test_selected_external_male_thread_spigot_is_not_mistaken_for_female_nipple_interface(self):
        c, p = _stub(47.803, length=80.0)  # G 1 1/2 major-diameter candidate
        ports = detect_spigot_ports(c, p, body_center=(0, -50, 0))
        self.assertEqual(len(ports), 1)
        self.assertEqual(ports[0].kind, "thread_candidate")
        self.assertEqual(ports[0].end_geometry["connection_gender_candidate"], "male")

    def test_unmatched_and_hostile_input_is_ignored(self):
        unclassified = detect_opening_ports([face((0, 59, 0), [(0, 59, 0, 25.9)])], body_center=(0, -100, 0))
        self.assertEqual(len(unclassified), 1)   # dia 51.8: retained, but no thread standard is assigned
        self.assertEqual(unclassified[0].kind, "unclassified")
        self.assertIsNone(unclassified[0].thread)
        self.assertEqual(detect_opening_ports([PlaneFace((0, 59, 0), Y, 1.0, 1.0, 1.0)], body_center=(0, 0, 0)), [])    # no openings attribute data
        self.assertEqual(detect_ports([], []), [])



class TestNonCircularOpeningProfiles(unittest.TestCase):
    def test_oval_and_rectangular_openings_are_retained_without_standard_guess(self):
        oval = OpeningProfile((10.0, 59.0, 0.0), 80.0, 50.0, 3100.0, 210.0, "elliptical", ("ELLIPSE",))
        rect = OpeningProfile((-10.0, 59.0, 0.0), 150.0, 100.0, 14500.0, 500.0, "polygonal", ("LINE",))
        planes = [
            PlaneFace((10, 59, 0), Y, 50000.0, 200, 200, profiles=(oval,)),
            PlaneFace((-10, 59, 0), Y, 50000.0, 250, 200, profiles=(rect,)),
        ]
        ports = detect_ports([], planes, body_center=(0, -100, 0))
        self.assertEqual(len(ports), 2)
        self.assertTrue(all(p.kind == "profile_candidate" and p.source == "profile" for p in ports))
        self.assertEqual({p.opening_shape for p in ports}, {"elliptical", "polygonal"})
        self.assertTrue(all(p.suggested_dn is None and p.role is None for p in ports))
        self.assertTrue(any("connection family" in n for p in ports for n in p.notes))


def _stub(od, length=80.0, bore=None, y0=0.0):
    cyl = CylFace((0, y0 + length / 2, 0), Y, od / 2, False, length)
    end = PlaneFace((0, y0 + length, 0), Y, math.pi * (od / 2) ** 2, od, od, od / 2, None if bore is None else bore / 2)
    return [cyl], [end]


class TestSpigots(unittest.TestCase):
    def test_open_pipe_end_of_catalogue_od_is_a_plain_candidate(self):
        c, p = _stub(60.3, bore=52.0)
        ports = detect_ports(c, p, body_center=(0, -50, 0))
        self.assertEqual([(q.kind, q.source) for q in ports], [("unclassified", "spigot")])
        self.assertTrue(any("ambiguous external stub" in n for n in ports[0].notes))
        self.assertAlmostEqual(ports[0].flange_od_mm, 60.3); self.assertAlmostEqual(ports[0].center[1], 80.0)
        self.assertIsNone(ports[0].role)

    def test_closed_male_threaded_stub_is_a_candidate_with_a_warning(self):
        c, p = _stub(47.8)                                                       # G 1 1/2 major
        ports = detect_spigot_ports(c, p, body_center=(0, -50, 0))
        self.assertEqual(len(ports), 1)
        self.assertEqual(ports[0].kind, "thread_candidate")
        self.assertIsNone(ports[0].thread_gender)
        self.assertIsNone(ports[0].thread)
        self.assertTrue(any("G 1 1/2" in n and "not proven" in n for n in ports[0].notes))

    def test_shaft_like_solid_end_and_short_boss_are_rejected(self):
        for od, bore, length in ((38.0, None, 80.0), (60.3, None, 30.0 * 0 + 8.0), (60.3, 52.0, 8.0)):
            c, p = _stub(od, length=length, bore=bore)
            self.assertEqual(detect_spigot_ports(c, p, body_center=(0, -50, 0)), [], (od, bore, length))

    def test_end_facing_into_the_body_is_not_a_port(self):
        c, p = _stub(60.3, bore=52.0)
        self.assertEqual(detect_spigot_ports(c, p, body_center=(0, 500, 0)), [])


class TestProbe(unittest.TestCase):
    BC = (0, -100, 0)

    def setUp(self):
        self.planes = [face((0, 59, 0), cm32_openings())]
        self.ports = detect_ports([], self.planes, body_center=self.BC)

    def _port_at(self, x, z): return next(i for i, p in enumerate(self.ports) if abs(p.center[0] - x) < 1 and abs(p.center[2] - z) < 1)

    def test_hovering_a_port_mouth_selects_it_and_nothing_else(self):
        i = self._port_at(49.3, -49.3)
        self.assertEqual(port_probe.hit_port((49.3, 58.7, -49.3), self.ports), i)
        self.assertEqual(port_probe.hit_port((60.0, 58.7, -49.3), self.ports), i)            # on the thread ring
        self.assertIsNone(port_probe.hit_port((0.0, 58.7, 0.0), self.ports))                 # the middle of the big face
        self.assertIsNone(port_probe.hit_port((49.3, 58.7, -49.3 + 60), self.ports))         # beyond the margin

    def test_probe_returns_a_prefilled_suggestion_in_the_define_port_format(self):
        pr = port_probe.probe((49.3, 58.7, 49.3), self.planes[0], self.ports, self.BC)
        self.assertIsNotNone(pr.port_index)
        sg = pr.suggestion
        self.assertEqual((sg["kind"], sg["thread"], sg["dn"]), (None, None, None))
        for k in ("centre", "normal", "pn", "notes"): self.assertIn(k, sg)
        self.assertTrue(any("BSP screening candidate G 2" in n for n in sg["notes"])); self.assertGreater(pr.radius, 27.8)

    def test_an_opening_that_was_not_auto_detected_is_found_from_its_face(self):
        f = face((0, 59, 0), [(0, 58.7, 0, 25.9)])                                         # dia 51.8: no thread -> not auto-detected
        pr = port_probe.probe((0, 58.7, 20.0), f, [], self.BC)
        self.assertIsNotNone(pr); self.assertIsNone(pr.port_index)
        self.assertIsNone(pr.suggestion["thread"]); self.assertIn("51.8", pr.label)

    def test_other_planes_and_cylinders_fall_back_to_the_face_click_suggestion(self):
        c, p = _stub(60.3, bore=52.0)
        pr = port_probe.probe((0, 40, 30.15), c[0], [], self.BC)
        self.assertIsNotNone(pr); self.assertIn("kind", pr.suggestion)
        self.assertIsNone(port_probe.probe((0, 0, 0), None, [], self.BC))

    def test_hover_is_strict_but_click_may_still_use_any_face(self):
        mid = (0.0, 58.7, 0.0)                                                              # middle of the big face: no port there
        self.assertIsNone(port_probe.probe(mid, self.planes[0], self.ports, self.BC, strict=True))
        self.assertIsNotNone(port_probe.probe(mid, self.planes[0], self.ports, self.BC))      # a click can still define from the face
        self.assertIsNotNone(port_probe.probe((49.3, 58.7, 49.3), self.planes[0], self.ports, self.BC, strict=True))

    def test_describe_covers_every_kind(self):
        spig = detect_ports(*_stub(60.3, bore=52.0), body_center=(0, -50, 0))[0]
        self.assertIn("Unclassified opening", port_probe.describe(spig, 3))
        self.assertTrue(port_probe.describe(self.ports[0], 0).startswith("P0 - Possible threaded opening"))
        fl = PortCandidate((0, 0, 0), Y, 180.0, 8, 19.0, 100.0, 230.0, (0, 0, 0), kind="flange")
        self.assertIn("Flanged", port_probe.describe(fl, 1))
        sg = port_probe.suggestion_from_port(fl); self.assertEqual(sg["kind"], "flange")


class TestRoleHints(unittest.TestCase):
    """Suction/delivery cannot be inferred from geometry-only pump descriptors."""
    SIZE = (150.0, 451.0, 150.0)

    @staticmethod
    def port(n, dn=None):
        return PortCandidate((0, 0, 0), n, 0.0, 0, 0.0, 50.0, None, (0, 0, 0), kind="thread_candidate", thread_dn=None)

    def test_shaft_axis_and_axial_radial_classification_are_not_guessed(self):
        with self.assertRaises(RuntimeError): pump_axis(self.SIZE)
        with self.assertRaises(RuntimeError): classify(self.port((0, 1, 0)), (0, 1, 0))

    def test_role_hint_is_disabled_for_all_geometric_relationships(self):
        ax, rad = self.port((0, -1, 0)), self.port((0, 0, 1))
        big, small = self.port((1, 0, 0), 80), self.port((-1, 0, 0), 65)
        self.assertIsNone(role_hint(ax, [ax, rad], self.SIZE))
        self.assertIsNone(role_hint(big, [big, small], self.SIZE))
        self.assertIsNone(role_hint(ax, [ax], None))

    def test_probe_has_no_suction_delivery_hint_from_bbox_or_diameter(self):
        planes = [face((0, 59, 0), cm32_openings())]
        ports = detect_ports([], planes, body_center=(0, -100, 0))
        pr = port_probe.probe((49.3, 58.7, 49.3), planes[0], ports, (0, -100, 0), pump_size=self.SIZE)
        self.assertIsNotNone(pr)
        self.assertNotIn("Hint:", pr.label)
        self.assertFalse(any(n.startswith("Hint:") for n in pr.suggestion["notes"]))


if __name__ == "__main__":
    unittest.main()
