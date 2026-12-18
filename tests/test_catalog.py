import unittest
from boostercad.components.catalog import catalogue, by_key, _row
from boostercad.export.component_export import file_name, check_values
from boostercad.core.models import EngineeringError
from boostercad.core import fitting_data as FD


class TestCatalog(unittest.TestCase):
    def test_every_item_states_how_trustworthy_its_data_is(self):
        cat = {i.key: i for i in catalogue()}
        by = lambda st: {k for k, i in cat.items() if i.status == st}
        self.assertEqual(by("VERIFIED"), {"pipe"})
        union = "DATASHEET" if cat["heco_union_ff"].builder else "UNAVAILABLE"     # DATASHEET once the official HECO STEP files are cached
        self.assertEqual(cat["heco_union_ff"].status, union)
        self.assertEqual(by("DATASHEET") - {"heco_union_ff"}, {"dh_nhp_hex_nipple", "flex_joint", "heco_barrel_nipple", "heco_weld_nipple", "heco_r207_hex_nipple",
                                                              "hex_nipple", "hongxin_npt_nipple", "strainer_192"})
        self.assertEqual(by("USER-SUPPLIED"), {"bfv_record"})
        # 2026-12-12: unfinished entries were finished (KSB BOA-RVK, SYVECO 1504) or removed (generic swing / wafer /
        # threaded check valves, generic union, threaded elbow, gauge, transmitter, anti-vibration pad placeholders)
        self.assertEqual(by("UNAVAILABLE") - {"heco_union_ff"}, set())
        self.assertEqual(by("INCOMPLETE"), set())
        for k in ("check_swing", "check_wafer", "check_bsp", "union", "thr_elbow", "gauge", "transmitter", "pad"): self.assertNotIn(k, cat)
        self.assertEqual(len(by("DRAFT")), 21)
        for k in ("socla_double_check", "check_lift_ksb_boa_rvk", "flex_threaded_syveco_1504"): self.assertIsNotNone(cat[k].builder)
        self.assertEqual(cat["heco_union_ff"].sizes, [6, 8, 10, 15, 20, 25, 32, 40, 50, 65, 80, 100])

    def test_sizes_come_from_the_verified_tables(self):
        self.assertEqual(by_key("gf039_coordination").sizes, [50, 65, 80, 100, 125, 150, 200, 250, 300, 350, 400, 450, 500, 600])
        self.assertEqual(by_key("pipe").sizes, [15, 20, 25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300, 350, 400, 450, 500, 600])
        self.assertEqual(by_key("flange_slip_on").sizes, [10, 15, 20, 25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300, 350, 400, 450, 500, 600, 700, 800, 900, 1000])
        self.assertEqual(by_key("bolt_hex").sizes, ["M8", "M10", "M12", "M16", "M20", "M24", "M27", "M30", "M33", "M36", "M39", "M42", "M45"])
        self.assertEqual(by_key("ball_flanged").sizes, [15, 20, 25, 32, 40, 50, 65, 80, 100, 125, 150, 200])
        self.assertEqual(by_key("flex_threaded_syveco_1504").sizes, [15, 20, 25, 32, 40, 50, 65, 80]); self.assertEqual(by_key("check_lift_ksb_boa_rvk").sizes, [15,20,25,32,40,50,65,80,100,125,150,200]); self.assertEqual(by_key("y_strainer").sizes[-1], 400)
        self.assertEqual(by_key("flex_joint").sizes, [25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300, 350, 400, 450, 500, 600, 700, 800, 900, 1000])
        self.assertEqual(by_key("vessel").sizes, [2, 3, 4, 6, 8, 12, 18, 24, 35]); self.assertEqual(by_key("gasket").sizes[-1], 1000)
        self.assertEqual(by_key("reducer_conc").sizes[0], 20)
        self.assertEqual(by_key("dh_nhp_hex_nipple").sizes, [6, 8, 10, 15, 20, 25, 32, 40, 50, 65, 80])
        self.assertEqual(by_key("heco_barrel_nipple").sizes[-1], 100)
        self.assertEqual(by_key("heco_weld_nipple").sizes[-1], 100)
        self.assertEqual(by_key("heco_r207_hex_nipple").sizes, [6, 8, 10, 15, 20, 25, 32, 40, 50, 65, 80, 100])
        self.assertEqual(by_key("honeywell_brass_check_pn16").sizes, [15, 20, 25, 32, 40, 50])
        self.assertEqual(by_key("strainer_192").sizes, [8, 10, 15, 20, 25, 32, 40, 50, 65, 80, 100])
        self.assertEqual(by_key("hex_nipple").sizes, [10, 15, 20, 25, 32, 40, 50, 65, 80, 100])
        r = _row(100, "PN16"); self.assertEqual((r["od"], r["pcd"], r["holes"], r["b"], r["d1"]), (220, 180, 8, 22, 116.0))

    def test_required_inputs_are_enforced_and_names_are_explicit(self):
        with self.assertRaises(EngineeringError): check_values(by_key("pipe"), {})
        check_values(by_key("pipe"), {"length": 1000}); check_values(by_key("flex_joint"), {})          # nothing to type for automatic items
        self.assertEqual(file_name(by_key("pipe"), 80, {"length": 1000}), "STANDARD_DIM_pipe_DN80_1000.stp")
        self.assertEqual(file_name(by_key("blind_flange"), 80, {}), "DRAFT_blind_flange_DN80.stp")
        self.assertEqual(file_name(by_key("bolt_hex"), "M16", {"length": 70}), "DRAFT_bolt_hex_ThreadM16_70.stp")
        self.assertEqual(file_name(by_key("vessel"), 24, {}), "DRAFT_vessel_L24.stp")


class TestVerifiedTables(unittest.TestCase):
    def test_small_flanges_from_the_complete_en1092_table(self):
        r = _row(25, "PN16"); self.assertEqual((r["od"], r["pcd"], r["holes"], r["hole_dia"], r["b"], r["rf_d"], r["rf_f"], r["bolt"]), (115, 85, 4, 14, 16, 68, 2, "M12"))
        r = _row(40, "PN16"); self.assertEqual((r["od"], r["pcd"], r["holes"], r["hole_dia"], r["b"]), (150, 110, 4, 18, 18))
        r = _row(100, "PN25"); self.assertEqual((r["od"], r["pcd"], r["holes"], r["hole_dia"], r["b"]), (235, 190, 8, 22, 26))
        self.assertEqual(_row(65, "PN16")["holes"], 8); self.assertEqual(_row(65, "PN10-DIN")["holes"], 4)

    def test_bolt_lookup_accepts_the_float_hole_diameter_real_detection_returns(self):
        from boostercad.core.datastatus import load_components, lookup
        comp = load_components()
        self.assertEqual(lookup(comp["bolts"], 18.0, "bolt")["thread"], "M16")
        self.assertEqual(lookup(comp["bolts"], 14.0, "bolt")["thread"], "M12")
        self.assertEqual(lookup(comp["bolts"], 22.0, "bolt")["nut_af"], 30)
        self.assertEqual(lookup(comp["bolts"], 14.0, "bolt")["nut_h"], 10.8)

    def test_measured_hole_diameters_are_matched_within_tolerance_and_never_guessed(self):
        from boostercad.core.datastatus import load_components, lookup_hole
        from boostercad.core.models import EngineeringError
        comp = load_components()
        self.assertEqual(lookup_hole(comp["bolts"], 13.8, "b")["thread"], "M12")
        self.assertEqual(lookup_hole(comp["bolts"], 14.2, "b")["thread"], "M12")
        self.assertEqual(lookup_hole(comp["bolts"], 18.4, "b")["thread"], "M16")
        for bad in (16.0, 12.0, 50.0, 19.0):
            with self.assertRaises(EngineeringError) as cm: lookup_hole(comp["bolts"], bad, "b")
            self.assertIn("verified bolt data exists only", str(cm.exception))


class TestExtendedVerifiedTables(unittest.TestCase):
    """Every value below was transcribed from the sources listed in engineering_data/*.json."""
    def test_large_flanges_pn10_16_25_40(self):
        for pn, dn, want in (("PN16", 200, (340, 295, 12, 22, 26)), ("PN10", 200, (340, 295, 8, 22, 24)), ("PN16", 300, (460, 410, 12, 26, 32)),
                             ("PN25", 300, (485, 430, 16, 30, 38)), ("PN40", 300, (515, 450, 16, 33, 52)), ("PN16", 600, (840, 770, 20, 36, 55)),
                             ("PN16", 400, (580, 525, 16, 30, 38)), ("PN25", 150, (300, 250, 8, 26, 30))):
            r = _row(dn, pn); self.assertEqual((r["od"], r["pcd"], r["holes"], r["hole_dia"], r["b"]), want, f"{pn} DN{dn}")
        with self.assertRaises(EngineeringError): _row(450, "PN40")          # thickness not published -> refused, not guessed

    def test_every_flange_row_has_a_verified_bolt_unless_the_thread_is_beyond_the_table(self):
        import json
        from boostercad.core.datastatus import load_components, lookup_hole
        from boostercad.core import config
        comp = load_components()["bolts"]; rows = json.load(open(config.ENGINEERING_DATA_DIR / config.FLANGE_FILE))["flanges"]
        for r in rows:                                                          # every EN 1092-1 drilling now has an ISO bolt (M45 added)
            self.assertEqual(lookup_hole(comp, r["hole_dia"], "b")["thread"], r["bolt"], f"{r['pn']} DN{r['dn']}")
        self.assertEqual(comp[str(48)]["thread"], "M45"); self.assertEqual(comp[str(42)]["washer_id"], 42)   # ISO 7089 M39 d1 = 42

    def test_fastener_values_iso_4032_4014_7089(self):
        from boostercad.core.datastatus import load_components
        b = load_components()["bolts"]
        for hole, want in (("26", ("M24", 36, 21.5, 15, 44, 25, 4)), ("30", ("M27", 41, 23.8, 17, 50, 28, 4)), ("33", ("M30", 46, 25.6, 18.7, 56, 31, 4)),
                           ("36", ("M33", 50, 28.7, 21, 60, 34, 5)), ("39", ("M36", 55, 31.0, 22.5, 66, 37, 5)), ("11", ("M10", 16, 8.4, 6.4, 20, 10.5, 2))):
            v = b[hole]; self.assertEqual((v["thread"], v["nut_af"], v["nut_h"], v["head_h"], v["washer_od"], v["washer_id"], v["washer_t"]), want, hole)
        self.assertNotIn("19", b)                                              # the unsupported Ø19 -> M16 guess is gone

    def test_valve_lengths_en558_s20_dn40_to_dn600(self):
        from boostercad.core.datastatus import load_components
        t = load_components()["butterfly_wafer_ftf_en558_s20"]
        self.assertEqual({int(k): v for k, v in t.items()}, {40: 33, 50: 43, 65: 46, 80: 46, 100: 52, 125: 56, 150: 56, 200: 60, 250: 68, 300: 78, 350: 78, 400: 102, 450: 114, 500: 127, 600: 154})

    def test_pipes_dn200_to_600_asme_b36_10_std_wall_and_hydraulics_reach_them(self):
        from boostercad.engineering import hydraulics as h
        from boostercad.engineering.pipe_catalogue import PipeCatalogue
        from boostercad.core.models import Side
        c = PipeCatalogue.load()
        for dn, od, w in ((200, 219.1, 8.18), (250, 273.1, 9.27), (300, 323.9, 9.53), (400, 406.4, 9.53), (600, 609.6, 9.53)):
            p = c.by_dn(dn); self.assertEqual((p.od_mm, p.wall_mm), (od, w)); self.assertIn("B36.10", p.standard)
        ids = [p.id_mm for p in c.pipes]; self.assertEqual(ids, sorted(ids))          # sizing walks the catalogue in order
        s = h.select_header(c, 300, Side.SUCTION)                                    # 300 m3/h is beyond DN150 at 1.5 m/s
        self.assertAlmostEqual(s.min_bore_mm, 266.0, delta=0.2); self.assertEqual(s.pipe.dn, 300)   # DN250 ID 254.6 < 266 mm
        self.assertLessEqual(s.actual_velocity_mps, 1.5)
        self.assertEqual(h.select_header(c, 100, Side.SUCTION).pipe.dn, 150)         # the 100 m3/h benchmark is unchanged


class TestNewFamiliesFromDatasheets(unittest.TestCase):
    def test_en558_din3202_length_series(self):
        for ser, dn, L in (("F1", 50, 230), ("F1", 300, 850), ("F4", 25, 125), ("F4", 80, 180), ("F4", 600, 390), ("F5", 100, 300), ("K1", 40, 33), ("K1", 600, 154),
                           ("K3", 80, 64), ("K3", 150, 76), ("K3", 600, 178)):
            self.assertEqual(FD.ftf(ser, dn), L, f"{ser} DN{dn}")
        self.assertFalse(FD.ftf_available("K3", 300)); self.assertFalse(FD.ftf_available("K1", 32))
        with self.assertRaises(EngineeringError) as cm: FD.ftf("K3", 300)
        self.assertIn("verified", str(cm.exception))

    def test_butt_weld_fittings_asme_b16_9(self):
        f = FD.fitting(100); self.assertEqual((f["elbow90_lr_A"], f["elbow45_lr_B"], f["tee_CM"], f["reducer_H"]), (152.4, 63.5, 104.65, 101.6))
        f = FD.fitting(300); self.assertEqual((f["elbow90_lr_A"], f["tee_CM"], f["reducer_H"]), (457.2, 254.0, 203.2))
        self.assertEqual(FD.fitting(50)["tee_CM"], 63.5); self.assertEqual(FD.fitting(600)["elbow90_lr_A"], 914.4)
        with self.assertRaises(EngineeringError): FD.fitting(700)

    def test_gaskets_en1514_1_form_ibc(self):
        self.assertEqual(FD.gasket(80, "PN16"), {"d1": 89.0, "d2": 142.0, "t": 2.0}); self.assertEqual(FD.gasket(100, "PN25")["d2"], 168.0)
        self.assertEqual(FD.gasket(200, "PN40")["d2"], 290.0); self.assertEqual(FD.gasket(25, "PN10-DIN")["d1"], 34.0)
        self.assertEqual(FD.gasket(600, "PN16"), {"d1": 610.0, "d2": 734.0, "t": 2.0})   # Garlock p5 / Nieruf FD01
        with self.assertRaises(EngineeringError): FD.gasket(700, "PN40")             # not made above DN600
        with self.assertRaises(EngineeringError): FD.gasket(1100, "PN16")

    def test_strainers_flex_vessel_and_threaded_tables(self):
        s = FD.strainer(80); self.assertEqual((s["L"], s["H"], s["screen_d"], s["screen_len"]), (310, 215, 89.5, 149))
        self.assertEqual((FD.flex_length(50), FD.flex_length(100), FD.flex_length(300)), (100.0, 100.0, 130.0))
        self.assertEqual((FD.vessel(24)["D"], FD.vessel(24)["H"], FD.vessel(24)["conn"]), (290,447,"R1 BSPT male")); self.assertEqual(FD.vessel(200)["dn"], 40)
        self.assertEqual(FD.threaded("ball_valve_bsp", 50), {"L": 140.0, "H": 68.5}); self.assertEqual(FD.threaded("check_valve_bsp", 25), {"L": 88.9, "D": 54.0})
        self.assertEqual(FD.threaded("hex_nipple", 40)["A"], 59); self.assertEqual(FD.threaded("y_strainer_bsp", 50), {"L": 140, "H": 103, "D": 75})
        for fam, dn in (("check_valve_bsp", 65), ("hex_nipple", 80), ("ball_valve_bsp", 100)):
            with self.assertRaises(EngineeringError): FD.threaded(fam, dn)

    def test_standard_bolt_lengths(self):
        self.assertEqual(FD.commercial_bolt_length(63), 65.0); self.assertEqual(FD.commercial_bolt_length(81), 90.0); self.assertEqual(FD.commercial_bolt_length(45), 45.0)
        with self.assertRaises(EngineeringError): FD.commercial_bolt_length(400)


if __name__ == "__main__":
    unittest.main()
