import unittest
import numpy as np
from boostercad.assembly.options import BoosterOptions
from boostercad.assembly.planner import PumpInfo, plan_booster, load_components
from boostercad.core import fitting_data as FD
from boostercad.core.models import EngineeringError
from boostercad.engineering.pipe_catalogue import PipeCatalogue
from boostercad.interfaces.compatibility import check_interfaces
from boostercad.interfaces.port_detection import PortCandidate, load_flange_table

CAT, FL, COMP = PipeCatalogue.load(), load_flange_table(), load_components()


def port(centre, normal, ref, pcd, n, hd, bore, od, dn):
    ang = [45.0 + 360.0 * k / n for k in range(n)]
    pc = PortCandidate(centre, normal, pcd, n, hd, bore, od, centre, ref_dir=ref, hole_angles_deg=ang, kind="flange"); pc.confirmed_dn = dn
    return pc


def k_pump():       # drawing 1: DN80 suction along -X, DN65 delivery up (+Z) -> LARGE configuration
    s = port((0, 0, 0), (-1, 0, 0), (0, 1, 0), 160, 4, 18, 80, 200, 80)
    d = port((100, 0, 225), (0, 0, 1), (1, 0, 0), 145, 4, 18, 65, 185, 65)
    return PumpInfo("K", (0, -136, -160), (600, 136, 225)), s, d


def nkv():          # NKV 32: opposed DN65 ports with 19 mm holes
    s = port((-160, 0, 105), (-1, 0, 0), (0, 1, 0), 145, 8, 19, 65, 185, 65)
    d = port((160, 0, 105), (1, 0, 0), (0, 1, 0), 145, 8, 19, 65, 185, 65)
    return PumpInfo("NKV", (-160, -145, -30), (160, 145, 1785)), s, d


def nkv3():         # NKV 3: opposed DN25 ports (OD 115, PCD 85, 4 x D14) -> SMALL configuration, flanged
    s = port((0, -125, -50), (0, -1, 0), (1, 0, 0), 85, 4, 14, 25, 115, 25)
    d = port((0, 125, -50), (0, 1, 0), (1, 0, 0), 85, 4, 14, 25, 115, 25)
    return PumpInfo("NKV3", (-105, -125, -200), (105, 125, 724)), s, d


def thread_pump():  # K 40-200T: G2 suction (DN50), G1 1/2 delivery (DN40)
    s = PortCandidate((0, -55, 0), (0, -1, 0), 0, 0, 0, 57.4, None, (0, -55, 0), ref_dir=(1, 0, 0), kind="thread", thread="G 2", thread_dn=50)
    d = PortCandidate((0, 0, 185), (0, 0, 1), 0, 0, 0, 44.8, None, (0, 0, 185), ref_dir=(1, 0, 0), kind="thread", thread="G 1 1/2", thread_dn=40)
    s.confirmed_dn, d.confirmed_dn = 50, 40
    return PumpInfo("K40", (-150, -55, -135), (150, 370, 185)), s, d


def plan(pump, s, d, q=40, duty=2, standby=1, **kw):
    return plan_booster(pump, s, d, q, duty, standby, CAT, FL, COMP, BoosterOptions(**kw))


def parts(pl, kind=None, name=None):
    return [p for p in pl.parts if (kind is None or p.kind == kind) and (name is None or name in p.name)]


class TestAutomaticSelection(unittest.TestCase):
    def test_large_pump_gets_butterfly_and_socla_check_from_the_tables(self):
        pump, s, d = k_pump(); pl = plan(pump, s, d)
        k = [p.kind for p in pl.parts]
        self.assertEqual((k.count("pump"), k.count("bfv"), len([p for p in pl.parts if p.params.get("role")=="socla"]), k.count("header")), (3, 6, 0, 2))
        self.assertEqual({p.params["T"] for p in parts(pl, "bfv") if p.params["dn"] == 80}, {FD.ftf("K1", 80)})           # 46
        self.assertFalse(parts(pl, "nrv"))
        self.assertTrue(any("LARGE" in n for n in pl.notes))

    def test_small_flanged_pump_gets_ball_and_swing_check_with_en558_lengths_and_gaskets(self):
        pump, s, d = nkv3(); pl = plan(pump, s, d, 3, 2, 1)
        self.assertTrue(any("SMALL" in n for n in pl.notes))
        fv = parts(pl, "flanged_valve")
        self.assertEqual(sorted({(p.params["role"], p.params["length"]) for p in fv}), [("ball", 127.0)])          # L&T DN25 A
        self.assertEqual(len(fv), 3 * 2)                                          # per pump: suction and delivery isolation ball only
        g = parts(pl, "gasket")
        self.assertTrue(all(p.params["t"] == 2.0 and p.params["d1"] == 34 and p.params["d2"] == 71 for p in g if "Header" not in p.name))   # DN25 PN16 gasket 34/71
        self.assertTrue(parts(pl, "bfv") == [] and parts(pl, "nrv") == [])

    def test_isolation_and_nrv_type_can_be_forced(self):
        pump, s, d = k_pump()
        pl = plan(pump, s, d, isolation_valve_type="ball", nrv_type="ksb")
        self.assertEqual({p.params["role"] for p in parts(pl, "flanged_valve")}, {"ball"})
        self.assertEqual(parts(pl, "bfv"), [])
        self.assertEqual({p.params["length"] for p in parts(pl, "flanged_valve") if p.params["role"] == "ball" and p.params["dn"] == 80}, {203.0})   # L&T DN80 A
        pl = plan(pump, s, d, delivery_nrv=True, nrv_type="ksb")            # KSB BOA-RVK wafer between the delivery flanges
        ksb = parts(pl, "nrv")
        self.assertEqual({p.params["mode"] for p in ksb}, {"ksb"})
        self.assertEqual({p.params["T"] for p in ksb}, {46.0})                # KSB 7119.1 p8: DN65 L = 46 (EN 558 series 49)
        self.assertEqual(parts(pl, "flanged_valve", "SOCLA"), [])
        for removed in ("wafer", "swing"):                                    # generic placeholders were removed
            with self.assertRaisesRegex(EngineeringError, "must be auto, socla or ksb"):
                plan(pump, s, d, delivery_nrv=True, nrv_type=removed)
        self.assertEqual(BoosterOptions.from_design({"nrv_type": "swing"}).nrv_type, "auto")    # old projects migrate

    def test_check_valve_outside_every_product_range_is_refused(self):
        s = port((0, 0, 0), (-1, 0, 0), (0, 1, 0), 410, 12, 26, 300, 460, 300); d = port((300, 0, 400), (0, 0, 1), (1, 0, 0), 410, 12, 26, 300, 460, 300)
        with self.assertRaisesRegex(EngineeringError, "KSB BOA-RVK is made DN15-DN200"):
            plan(PumpInfo("big", (0, -400, -300), (1800, 400, 400)), s, d, 500, 2, 1, delivery_nrv=True, nrv_type="ksb")

    def test_flex_joint_and_strainer_lengths_are_automatic(self):
        pump, s, d = k_pump(); pl = plan(pump, s, d, 40, 1, 0, flex_suction=True, suction_strainer=True)
        flex = parts(pl, "flex")[0]; st = parts(pl, "flanged_valve", "YStrainer")[0]
        self.assertEqual(flex.params["length"], FD.flex_length(80))                      # 100 (shortest V651)
        self.assertEqual((st.params["length"], st.params["H"], st.params["screen_d"]), (310.0, 215.0, 89.5))
        self.assertGreater(np.linalg.norm(np.array(st.origin) - np.array(flex.origin)), 100.0 - 1e-6)    # strainer follows the flex joint
        self.assertEqual(FD.strainer(400)["L"], 1100)
        with self.assertRaises(EngineeringError) as cm: FD.strainer(450)
        self.assertIn("DN15-DN400", str(cm.exception))

    def _dn_pump(self, dn):
        r = [f for f in FL if f["dn"] == dn and f["pn"] == "PN16"][0]
        s = port((0, 0, 0), (-1, 0, 0), (0, 1, 0), r["pcd"], r["holes"], r["hole_dia"], dn, r["od"], dn)
        d = port((200, 0, 600), (0, 0, 1), (1, 0, 0), r["pcd"], r["holes"], r["hole_dia"], dn, r["od"], dn)
        return PumpInfo("p", (0, -500, -400), (2500, 500, 600)), s, d

    def test_dn200_pump_uses_12_m20_bolts_and_the_en558_length(self):
        pl = plan(*self._dn_pump(200), q=300, duty=2, standby=1)
        st = parts(pl, "bolts")[0]; v = [p for p in pl.parts if p.kind == "bfv"][0]
        self.assertEqual((st.params["n"], st.params["bolt"]["thread"]), (12, "M20")); self.assertEqual(v.params["T"], 60.0)
        self.assertAlmostEqual(v.params["body_od"], 295 - 20 - 2.0)
        self.assertEqual(pl.selections["suction_header_used"].dn, 300)                  # 300 m3/h needs ID >= 266 mm

    def test_nothing_requires_typed_dimensions_and_every_option_default_generates(self):
        for mk in (k_pump, nkv3):
            pump, s, d = mk(); pl = plan(pump, s, d, 3 if mk is nkv3 else 40, 1, 1)
            self.assertTrue(len(pl.parts) > 10, mk.__name__)
        pump, s, d = thread_pump()
        pl = plan(pump, s, d, 15, 1, 1)
        self.assertTrue(parts(pl, "heco_r207"))
        self.assertTrue(parts(pl, "dacom_djv2b"))
        self.assertTrue(parts(pl, "heco_en10241"))

    def test_every_generated_booster_assembly_is_marked_coordination_only(self):
        pump, s, d = k_pump()
        pl = plan(pump, s, d, q=40, duty=1, standby=0)
        self.assertTrue(pl.draft)
        self.assertTrue(pl.warnings[0].startswith("DRAFT: coordination model only"))
        self.assertIn("NOT FOR FABRICATION", pl.warnings[0])


class TestStackAndHardware(unittest.TestCase):
    def test_bolt_length_is_the_smallest_standard_length_covering_the_grip(self):
        pump, s, d = k_pump(); s.flange_thickness_mm = 26.0
        pl = plan(pump, s, d, 40, 1, 0)
        st = [p for p in parts(pl, "bolts") if p.name.startswith("Suction_Studs")][0]; b = st.params["bolt"]
        self.assertAlmostEqual(st.params["clamp"], 26.0 + 46.0 + 20.0 + 3.0)               # pump flange + EN558 FTF + flange b + raised face
        need = st.params["clamp"] + 2 * b["washer_t"] + b["nut_h"] + 3 * b["pitch"]      # 2 threads beyond the nut + end chamfer
        self.assertEqual(st.params["L"], FD.commercial_bolt_length(need)); self.assertIn(st.params["L"], FD.bolt_lengths())
        self.assertGreaterEqual(st.params["L"], need)

    def test_gaskets_add_their_thickness_to_the_grip_and_can_be_switched_off(self):
        pump, s, d = nkv3()
        with_g = [p for p in parts(plan(pump, s, d, 3, 1, 0), "bolts") if p.name.startswith("Suction_Studs_P1_1")][0].params["clamp"]
        no_g = [p for p in parts(plan(pump, s, d, 3, 1, 0, gaskets=False), "bolts") if p.name.startswith("Suction_Studs_P1_1")][0].params["clamp"]
        self.assertAlmostEqual(with_g - no_g, 2.0)

    def test_flange_data_from_verified_tables_and_non_standard_pump_drilling_is_flagged(self):
        pump, s, d = k_pump(); pl = plan(pump, s, d)
        fl = {p.name: p for p in pl.parts if p.kind == "flange"}
        suc = fl["Suction_Flange_P1_1A"].params; dlv = fl["Delivery_Flange_P1_1A"].params
        self.assertEqual((suc["thick"], suc["bore"]), (20.0, 90.5)); self.assertEqual((dlv["thick"], dlv["bore"]), (18.0, 77.5))   # EN DN80 / DIN PN10 DN65
        self.assertTrue(any("matches no complete EN 1092-1 DN80 pattern" in w for w in pl.warnings))

    def test_header_end_flanges_face_the_right_way_and_the_closure_is_gasketed(self):
        pump, s, d = k_pump(); pl = plan(pump, s, d, 40, 1, 0)
        row = np.array(pl.row_dir); man = parts(pl, "header", "Suction_Manifold")[0]; end = np.array(man.origin) + row * man.params["length"]
        con = parts(pl, "flange", "Suction_Header_Flange_Connection")[0]; fe = parts(pl, "flange", "Suction_Header_Flange_End")[0]
        bl = parts(pl, "flange", "Suction_Header_BlindFlange")[0]; gk = parts(pl, "gasket", "Suction_Header_Gasket")[0]
        self.assertTrue(np.allclose(con.axis, -row)); self.assertTrue(np.allclose(fe.axis, row)); self.assertTrue(np.allclose(bl.axis, -row))   # slip-on bodies lie over the pipe
        self.assertTrue(np.allclose(np.array(fe.origin), end)); self.assertTrue(np.allclose(np.array(bl.origin), end + row * gk.params["t"]))
        self.assertTrue(parts(pl, "bolts", "Suction_Header_Studs"))

    def test_header_end_options(self):
        pump, s, d = k_pump()
        pl = plan(pump, s, d, header_blind_flange=False, header_connection_flange=False)
        self.assertFalse(any("Header_" in p.name for p in pl.parts))

    def test_joint_interfaces_consistent(self):
        pump, s, d = k_pump()
        for label, a, b in plan(pump, s, d, 40, 1, 0).joints: self.assertTrue(check_interfaces(a, b).ok, label)

    def test_measured_bolt_hole_without_standard_pattern_uses_nonblocking_draft_candidate(self):
        pump, s, d = nkv()
        # A nonmatching PCD must not stop a different manufacturer's pump STEP.
        s.pcd_mm = 150.0
        pl = plan(pump, s, d, 26, 2, 0)
        self.assertTrue(pl.draft)
        self.assertEqual(pl.selections["suction_bolt_thread"], "M16")
        self.assertTrue(any("provisional geometric DRAFT candidate" in w for w in pl.warnings))
        self.assertTrue(parts(pl, "bolts", "Suction_Studs"))
        pl = plan(pump, s, d, 26, 2, 0, suction_bolt_thread_override="M16")
        self.assertTrue(any("selected by user" in w for w in pl.warnings))

    def test_no_safe_bolt_candidate_does_not_block_booster_layout(self):
        pump, s, d = nkv(); s.hole_dia_mm = 8.0
        pl = plan(pump, s, d, 26, 1, 0)
        self.assertTrue(pl.draft)
        self.assertIsNone(pl.selections["suction_bolt_thread"])
        self.assertFalse(parts(pl, "bolts", "Suction_Studs_P1"))
        self.assertTrue(any("fasteners for this flange joint are omitted" in w for w in pl.warnings))

    def test_suction_and_delivery_can_use_different_manual_bolt_threads(self):
        pump, s, d = nkv(); d.hole_dia_mm = 14.0
        pl = plan(pump, s, d, 26, 1, 0, suction_bolt_thread_override="M16", delivery_bolt_thread_override="M12")
        self.assertEqual(pl.selections["suction_bolt_thread"], "M16")
        self.assertEqual(pl.selections["delivery_bolt_thread"], "M12")


class TestAccessoriesFromTables(unittest.TestCase):
    def test_vessel_and_drain_come_from_datasheet_tables(self):
        pump, s, d = k_pump(); pl = plan(pump, s, d, 40, 2, 1)
        ves = parts(pl, "vessel")[0]; nip = parts(pl, "vessel_boss")[0]
        self.assertEqual((ves.params["D"], ves.params["H"]), (290, 447)); self.assertEqual(nip.params["connection"], "R1-compatible female proxy")   # 24 L, G1 -> DN25 nipple 53
        dn = parts(pl, "drain_saddle_tube", "Delivery_DrainSaddleTube")[0]; dv = parts(pl, "bsp_ball", "Delivery_DrainValve")[0]
        self.assertEqual((dn.params["L"], dv.params["L"], dv.params["H"]), (44, 75.0, 35.5)); self.assertEqual(dv.axis, (0.0, 0.0, -1.0))
        self.assertEqual(dn.params["geometry_status"], "DRAFT")
        hdr = parts(pl, "header", "Delivery_Manifold")[0]; row = np.array(pl.row_dir); o = np.array(hdr.origin)
        t_v = float(np.dot(np.array(ves.origin) - o, row)); t_last = max(float(np.dot(np.array(c[0]) - o, row)) for c in hdr.params["cuts"][:3])
        self.assertGreater(t_v - 145, t_last + 60); self.assertLess(t_v + 145, hdr.params["length"]); self.assertGreater(ves.origin[2], hdr.origin[2])

    def test_options_can_remove_everything_optional(self):
        pump, s, d = k_pump()
        pl = plan(pump, s, d, vessel_litres=0, drain_valves=False, gaskets=False, header_blind_flange=False, chassis=False)
        self.assertEqual({p.kind for p in pl.parts} & {"vessel", "gasket", "bsp_ball", "hexnipple", "drain_saddle_tube", "rhs"}, set())

    def test_invalid_choices_are_rejected(self):
        pump, s, d = k_pump()
        for kw in ({"vessel_litres": 77}, {"isolation_valve_type": "gate"}, {"nrv_type": "x"}):
            with self.assertRaises(EngineeringError): plan(pump, s, d, **kw)


class TestThreadedSmall(unittest.TestCase):
    def test_threaded_chain_uses_approved_manufacturer_components(self):
        pump, s, d = thread_pump()
        pl = plan(pump, s, d, 15, 1, 1)
        self.assertTrue(parts(pl, "heco_r207"))
        self.assertTrue(parts(pl, "dacom_djv2b"))
        self.assertTrue(parts(pl, "heco_en10241"))


    def test_four_step_selected_thread_candidates_generate_the_small_threaded_branch(self):
        from boostercad.interfaces.port_openings import opening_to_port
        from boostercad.interfaces.workflow import prepare_selected_interface
        from boostercad.interfaces.port_detection import load_threads
        threads = load_threads()
        suction = opening_to_port((0, -55, 0), (0, -1, 0), 57.4 / 2, threads)
        delivery = opening_to_port((0, 0, 185), (0, 0, 1), 44.8 / 2, threads)
        suction = prepare_selected_interface(suction, CAT)
        delivery = prepare_selected_interface(delivery, CAT)
        self.assertEqual((suction.kind, suction.detected_dn), ("thread_candidate", 50))
        self.assertEqual((delivery.kind, delivery.detected_dn), ("thread_candidate", 40))
        pl = plan(PumpInfo("four-step-threaded", (-150, -55, -135), (150, 370, 185)), suction, delivery,
                  15, 1, 1, delivery_nrv_small=True)
        kinds = [part.kind for part in pl.parts]
        self.assertIn("heco_r207", kinds)
        self.assertIn("honeywell_check", kinds)
        self.assertIn("dacom_djv2b", kinds)
        self.assertIn("heco_en10241", kinds)
        self.assertTrue(any("thread standard" in w for w in pl.warnings))
        self.assertFalse(any(part.kind == "flange" and "Pump" in part.name for part in pl.parts))

    def test_threaded_strainer_option_uses_the_192_brass_y_strainer_with_hex_nipples(self):
        pump, s, d = thread_pump()
        pl = plan(pump, s, d, 15, 1, 0, small_suction_strainer=True)
        st = [p for p in pl.parts if p.kind == "strainer_192"]
        self.assertEqual(len(st), 1); self.assertEqual((st[0].params["dn"], st[0].params["L"]), (50, 126.0))
        self.assertEqual(len([p for p in pl.parts if p.kind == "heco_r207" and "Suction" in p.name]), 2)   # male-female-male-female chain

    def test_missing_verified_size_is_refused_not_guessed(self):
        s = PortCandidate((0, -55, 0), (0, -1, 0), 0, 0, 0, 113, None, (0, -55, 0), ref_dir=(1, 0, 0), kind="thread", thread="G 4", thread_dn=100)
        d = PortCandidate((0, 0, 185), (0, 0, 1), 0, 0, 0, 44.8, None, (0, 0, 185), ref_dir=(1, 0, 0), kind="thread", thread="G 1 1/2", thread_dn=40)
        s.confirmed_dn, d.confirmed_dn = 100, 40
        with self.assertRaises(EngineeringError) as cm: plan(PumpInfo("x", (-150, -55, -135), (150, 370, 185)), s, d, 15, 1, 0)
        self.assertIn("DACOM DJV-2B has no published threaded size", str(cm.exception))

    def test_inward_pointing_port_is_rejected(self):
        pump, s, d = thread_pump(); d.outward_normal = (0, 0, -1)
        with self.assertRaises(EngineeringError): plan(pump, s, d, 15, 1, 0)


class TestValveRecords(unittest.TestCase):
    def test_incomplete_record_is_refused(self):
        from boostercad.assembly.valve_records import check_record
        rec = {"model": "M", "sizes": {"80": {"face_to_face_mm": 46, "body_od_mm": 127}}}
        with self.assertRaises(EngineeringError) as cm: check_record(rec, 80, "lever")
        self.assertIn("stem_dia_mm", str(cm.exception)); self.assertIn("lever_length_mm", str(cm.exception))

    def test_complete_record_is_used_exactly_and_must_fit_between_the_studs(self):
        full = dict(face_to_face_mm=46, body_od_mm=120, stem_dia_mm=12, neck_dia_mm=30, stem_axis_to_top_of_neck_mm=95, disc_dia_mm=78, disc_thickness_mm=12,
                    stem_protrusion_mm=20, stem_axis_to_top_of_lever_mm=150, lever_length_mm=260, lever_width_mm=25, lever_thickness_mm=6)
        pump, s, d = k_pump()
        rec = {"manufacturer": "X", "model": "Y", "sizes": {"80": dict(full), "65": dict(full, body_od_mm=105)}}
        pl = plan_booster(pump, s, d, 40, 1, 0, CAT, FL, COMP, BoosterOptions(butterfly_config="lever"), record=rec)
        v = [p for p in pl.parts if p.name == "Suction_ButterflyValve_P1"][0]
        self.assertEqual((v.params["mode"], v.params["body_od"], v.params["record"]["lever_length_mm"]), ("record", 120, 260))
        bad = {"manufacturer": "X", "model": "Y", "sizes": {"80": dict(full, body_od_mm=400), "65": dict(full)}}
        with self.assertRaises(EngineeringError): plan_booster(pump, s, d, 40, 1, 0, CAT, FL, COMP, BoosterOptions(), record=bad)

    def test_unverified_option_does_not_restore_retired_butterfly(self):
        pump, s, d = k_pump(); pl = plan(pump,s,d,40,1,0,allow_unverified=True)
        self.assertTrue(pl.draft and pl.warnings[0].startswith("DRAFT"))
        self.assertTrue(all(p.params["mode"] == "gf039" for p in parts(pl,"bfv")))


if __name__ == "__main__":
    unittest.main()


class TestButterflyOperatorEnvelope(unittest.TestCase):
    def test_retired_envelope_no_longer_selectable(self):
        self.assertTrue(BoosterOptions(butterfly_model="envelope").validate())
        self.assertEqual(BoosterOptions.from_design({"butterfly_model":"envelope"}).butterfly_model,"gf039")

    def test_operator_data_is_consistent_with_iso_5211(self):
        from boostercad.core import fitting_data as FD
        for dn in (50, 65, 80, 100, 125, 150, 200):
            o = FD.bfv_operator(dn); self.assertEqual((o["K"], o["N"], o["holes"]), (90, 70, "4x9"))        # ISO 5211 F07: OD 90, PCD 70, 4 x D9
            self.assertGreater(o["H"], o["H1"])
        o = FD.bfv_operator(250); self.assertEqual((o["K"], o["N"], o["holes"]), (125, 102, "4x11"))         # ISO 5211 F10
        self.assertIsNone(FD.bfv_operator(300)); self.assertIsNone(FD.bfv_operator(40))


class TestDetectedGeometryInterfaces(unittest.TestCase):
    def test_selected_circular_candidates_generate_layout_without_model_or_connection_dialog(self):
        suction = PortCandidate(
            center=(0, 0, 0), outward_normal=(-1, 0, 0), pcd_mm=0, hole_count=0,
            hole_dia_mm=0, bore_dia_mm=43.6, flange_od_mm=None,
            mating_plane_point=(0, 0, 0), ref_dir=(0, 1, 0),
            kind="detected", source="opening", detected_dn=40,
        )
        delivery = PortCandidate(
            center=(100, 0, 225), outward_normal=(0, 0, 1), pcd_mm=0, hole_count=0,
            hole_dia_mm=0, bore_dia_mm=54.5, flange_od_mm=None,
            mating_plane_point=(100, 0, 225), ref_dir=(1, 0, 0),
            kind="detected", source="opening", detected_dn=50,
        )
        planned = plan(PumpInfo("generic", (0, -136, -160), (600, 136, 225)),
                       suction, delivery, q=20, duty=1, standby=0)
        self.assertTrue(planned.parts)
        self.assertTrue(planned.draft)
        self.assertTrue(any("thread standard" in w for w in planned.warnings))      # small non-flanged -> threaded ball-valve train
        self.assertTrue(any(p.kind == "dacom_djv2b" for p in planned.parts))
        self.assertTrue(any(p.kind == "header" for p in planned.parts))
