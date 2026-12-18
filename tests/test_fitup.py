"""Fit-up moves, sub-part overlaps, gasket table, joint audit and the Grundfos name cross-check."""
import itertools
import json
from types import SimpleNamespace

import pytest

from boostercad.core import config


def _no_overlaps(parts):
    return [(a, b, round(x.intersect(y).Volume(), 3)) for (a, x), (b, y) in itertools.combinations(parts, 2)
            if x.intersect(y).Volume() > 1e-3]


def test_gasket_d2_is_inside_bolt_circle_for_every_row():
    g = json.loads((config.ENGINEERING_DATA_DIR / "gaskets_en1514_1.json").read_text(encoding="utf-8"))["gaskets"]
    f = {(r["dn"], r["pn"]): r for r in json.loads((config.ENGINEERING_DATA_DIR / "flanges_en1092_1.json").read_text(encoding="utf-8"))["flanges"]}
    assert {600, 700, 800, 900, 1000} <= {r["dn"] for r in g}
    checked = 0
    for r in g:
        for pn in ("PN10", "PN16", "PN25", "PN40"):
            fl = f.get((r["dn"], pn))
            if fl and pn in r["d2"]:
                assert r["d2"][pn] == fl["pcd"] - fl["hole_dia"], (r["dn"], pn)
                checked += 1
    assert checked >= 86


@pytest.mark.parametrize("dn", [15, 50, 80])
def test_ball_valve_subparts_do_not_overlap(dn):
    from boostercad.components import ball_detail as B
    p = B.threaded_parameters(dn)
    if dn == 15:
        p.update(port_thread_dia=20.955, port_thread_depth=8.0)
    assert _no_overlaps(B.build(p)) == []


@pytest.mark.parametrize("angle", [0, 45, 90])
def test_gf039_disc_hub_stays_inside_liner(angle):
    from boostercad.components import gf_butterfly as G
    p, _ = G.parameters(100, "lever", angle, 158, 180, 18, [22.5 + 45 * i for i in range(8)])
    assert _no_overlaps(G.build(p)) == []


def test_disc_protrusion_from_published_q_and_l():
    from boostercad.assembly.planner import _disc_protrusion
    prm = {"T": 68.0, "dims": {"Q": 243.0}}      # GF 039 DN250 p23
    assert _disc_protrusion(prm, None) == pytest.approx(126.168 - 34.0, abs=0.01)


def _plan(*parts):
    return SimpleNamespace(parts=list(parts), notes=[], warnings=[], draft=False)


def test_lever_is_turned_away_from_an_obstacle_in_bolt_pitches():
    import numpy as np
    from boostercad.assembly.planner import Part
    from boostercad.assembly.builder import build_part_shapes
    from boostercad.assembly import fitup
    from boostercad.components import gf_butterfly as G
    from boostercad.geometry.cadutil import box
    prm, _ = G.parameters(100, "lever", 90, 158, 180, 18, [22.5 + 45 * i for i in range(8)])
    valve = Part("Suction_ButterflyValve_P1", "bfv", "g", (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), dict(prm))
    shapes = build_part_shapes(valve, None)
    walls = []
    for flip in (False, True):     # block the grip with the lever either way round: only a bolt-pitch turn clears it
        v = Part(valve.name, valve.kind, "g", valve.origin, valve.axis, valve.xdir, dict(prm, lever_flip=flip))
        grip = next(sh for lbl, sh in build_part_shapes(v, None) if lbl == "GF039_Lever_Grip_DRAFT").BoundingBox()
        walls.append(box(grip.xlen + 20, grip.ylen + 20, grip.zlen + 20, cx=grip.center.x, cy=grip.center.y, cz=grip.center.z))
    wall = walls[0].fuse(walls[1])
    obstacle = Part("Pump_1", "obstacle", "g", (0, 0, 0), (0, 0, 1), (1, 0, 0), {})
    plan = _plan(valve, obstacle)
    built = [(valve, lbl, sh) for lbl, sh in shapes] + [(obstacle, "", wall)]
    assert fitup.clock_operators(plan, built, None) == ["Suction_ButterflyValve_P1"]
    turned = plan.parts[0]
    theta = float(np.degrees(np.arctan2(np.cross((0, 0, 1), turned.xdir) @ np.array((1.0, 0, 0)), np.dot(turned.xdir, (0, 0, 1)))))
    assert abs(theta) % 45 == pytest.approx(0, abs=1e-6) and abs(theta) > 1 and np.dot(turned.xdir, (0, 0, 1)) >= 0
    assert turned.params["bolt_angles"] == pytest.approx([a - theta for a in prm["bolt_angles"]])
    ops = [sh for lbl, sh in build_part_shapes(turned, None) if lbl in fitup.OPERATOR_LABELS]
    assert fitup._first_hit(ops, [(obstacle, "", wall)]) is None
    assert "turned" in plan.notes[-1] and not plan.warnings


def test_pump_side_bolts_are_turned_round_when_the_nut_hits_the_casing():
    from boostercad.assembly.planner import Part
    from boostercad.assembly import fitup
    from boostercad.components.fasteners import by_thread
    from boostercad.geometry.cadutil import box
    b = by_thread("M16")
    angles = [22.5 + 45 * i for i in range(8)]
    studs = Part("Suction_Studs_P1_1", "bolts", "g", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0),
                 {"pcd": 180.0, "n": 8, "angles": angles, "clamp": 60.0, "L": 100.0, "bolt": b, "designation": "M16x2x100 ISO 4014", "pump_joint": True})
    pump = Part("Pump_1", "pump", "g", (0.0, 0.0, 0.0), (0, 0, 1), (1, 0, 0), {})
    casing = box(600, 600, 200, cz=-20 - 100)          # casing face 20 mm behind the flange: head side 3 + 10 fits, nut side 3 + 13 + tip does not
    plan = _plan(pump, studs)
    assert fitup.orient_pump_bolts(plan, [], casing) == ["Suction_Studs_P1_1"]
    assert studs.params["flip"] is True and "turned round" in plan.notes[-1]
    assert any("straight path" in w for w in plan.warnings)    # the solid casing also blocks pushing the bolts in


def test_joint_audit_flags_a_short_bolt():
    from boostercad.assembly.planner import Part
    from boostercad.components.fasteners import by_thread
    from boostercad.validation.checks import audit_bolted_joints
    b = by_thread("M16")
    ok = Part("A_Studs_P1_1", "bolts", "g", (0, 0, 0), (0, 0, 1), (1, 0, 0), {"pcd": 180, "n": 8, "angles": [], "clamp": 60, "L": 90, "bolt": b, "designation": "x"})
    short = Part("B_Studs_P1_1", "bolts", "g", (0, 0, 0), (0, 0, 1), (1, 0, 0), {"pcd": 180, "n": 8, "angles": [], "clamp": 60, "L": 80, "bolt": b, "designation": "x"})
    f = audit_bolted_joints(_plan(ok, short))
    assert [x.severity for x in f] == ["ERROR", "INFO"] and "B_Studs" in f[0].text and "1 problems" in f[-1].text


def test_grundfos_outlet_dn_from_file_name():
    from boostercad.interfaces.workflow import grundfos_outlet_dn as g
    assert g("NB 250-500_CI_F1_WEG_50HZ_4P_200KW") == 250
    assert g("NK 32-180/166") == 32
    assert g("NBG 125-100-250") is None and g("Pump_1_extracted") is None


def _ball_valve_and_walls(dn, both_sides):
    from boostercad.assembly.planner import Part
    from boostercad.assembly.builder import build_part_shapes
    from boostercad.components import flanged_ball as FB
    from boostercad.components.catalog import _flanged_params
    from boostercad.geometry.cadutil import box
    prm = FB.parameters(dn, _flanged_params(dn, FB.face_to_face(dn), "ball"))
    valve = Part("Suction_BallValve_P1", "flanged_valve", "g", (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), dict(prm))
    walls = []
    for flip in ((False, True) if both_sides else (False,)):
        v = Part(valve.name, valve.kind, "g", valve.origin, valve.axis, valve.xdir, dict(prm, lever_flip=flip))
        g = next(sh for lbl, sh in build_part_shapes(v, None) if lbl == "BV_HandleSleeve_Plastic_DRAFT").BoundingBox()
        walls.append(box(g.xlen + 10, g.ylen + 10, g.zlen + 10, cx=g.center.x, cy=g.center.y, cz=g.center.z))
    obstacle = Part("Pump_1", "obstacle", "g", (0, 0, 0), (0, 0, 1), (1, 0, 0), {})
    wall = walls[0] if len(walls) == 1 else walls[0].fuse(walls[1])
    built = [(valve, lbl, sh) for lbl, sh in build_part_shapes(valve, None)] + [(obstacle, "", wall)]
    return valve, obstacle, wall, built


def test_ball_valve_lever_is_reversed_before_the_valve_is_turned():
    from boostercad.assembly.builder import build_part_shapes
    from boostercad.assembly import fitup
    valve, obstacle, wall, built = _ball_valve_and_walls(50, both_sides=False)
    plan = _plan(valve, obstacle)
    assert fitup.clock_operators(plan, built, None) == ["Suction_BallValve_P1"]
    moved = plan.parts[0]
    assert moved.xdir == valve.xdir and moved.params["angles"] == valve.params["angles"] and moved.params["lever_flip"] is True
    ops = [sh for lbl, sh in build_part_shapes(moved, None) if lbl in fitup.OPERATOR_LABELS]
    assert fitup._first_hit(ops, [(obstacle, "", wall)]) is None
    assert "other way round on the stem" in plan.notes[-1] and "body was not moved" in plan.notes[-1] and not plan.warnings


def test_ball_valve_is_turned_in_bolt_pitches_when_both_lever_sides_are_blocked():
    import numpy as np
    from boostercad.assembly.builder import build_part_shapes
    from boostercad.assembly import fitup
    valve, obstacle, wall, built = _ball_valve_and_walls(50, both_sides=True)
    plan = _plan(valve, obstacle)
    assert fitup.clock_operators(plan, built, None) == ["Suction_BallValve_P1"]
    moved = plan.parts[0]
    theta = float(np.degrees(np.arctan2(np.cross(valve.xdir, moved.xdir) @ np.array(valve.axis), np.dot(valve.xdir, moved.xdir))))
    assert abs(theta) % 90 == pytest.approx(0, abs=1e-6) and abs(theta) > 1 and np.dot(moved.xdir, (0, 0, 1)) >= -1e-6
    assert moved.params["angles"] == pytest.approx([a - theta for a in valve.params["angles"]])
    ops = [sh for lbl, sh in build_part_shapes(moved, None) if lbl in fitup.OPERATOR_LABELS]
    assert fitup._first_hit(ops, [(obstacle, "", wall)]) is None
    assert "did not clear it" in plan.notes[-1] and "bolt pitch" in plan.notes[-1]


def test_threaded_ball_handle_reverses_on_its_stem():
    from boostercad.components import ball_detail as B
    a = dict(B.build(B.threaded_parameters(25))); b = dict(B.build(dict(B.threaded_parameters(25), lever_flip=True)))
    L = B.DJV_2B[25][1]; ga, gb = a["BV_HandleSleeve_Plastic_DRAFT"].BoundingBox(), b["BV_HandleSleeve_Plastic_DRAFT"].BoundingBox()
    assert ga.zmax < L / 2 < gb.zmin and abs(ga.xmax - gb.xmax) < 1e-6
    assert a["BV_Body_DRAFT"].BoundingBox().zmax == pytest.approx(b["BV_Body_DRAFT"].BoundingBox().zmax)
