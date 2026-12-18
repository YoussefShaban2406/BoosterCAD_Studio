import json
import numpy as np
import pytest
from boostercad.components import tvn_v651 as V
from boostercad.core.config import ENGINEERING_DATA_DIR
from boostercad.core.models import EngineeringError
from boostercad.validation.checks import check_plan
from tests.test_planner import k_pump, plan


def test_datasheet_rows():
    assert len(V.records()) == 21 and V.supported_sizes()[0] == 25 and V.supported_sizes()[-1] == 1000
    d = V.dimensions(100); assert (d['D'], d['k'], d['d'], d['n'], d['b'], d['BL'], d['pn'], d['weight_kg']) == (220, 180, 18, 8, 20, 100, 16, 7.8)
    assert V.dimensions(300, 275)['weight_kg'] == 31.5 and V.dimensions(400)['pn'] == 10
    for dn, L in ((20, None), (100, 125)):
        with pytest.raises(EngineeringError): V.dimensions(dn, L)


def test_drilling_matches_en1092_1_iso7005_1():
    rows = {(r['dn'], r['pn']): r for r in json.load(open(ENGINEERING_DATA_DIR / 'flanges_en1092_1.json'))['flanges']}
    for r in V.records():
        f = rows[(r['dn'], f"PN{r['pn']}")]
        assert (f['od'], f['pcd'], f['hole_dia']) == (r['D'], r['k'], r['d'])
        assert f['holes'] == r['n'] or (r['dn'] == 65 and r['n'] == 4)     # EN 1092-1 DN65 PN16 4-hole option


def test_dn65_four_holes_bolt_every_second_hole_of_eight():
    p = V.parameters(65, angles=[22.5 + 45 * i for i in range(8)], pcd=145, hole_dia=18)
    assert p['n'] == 4 and p['mating_pattern_ok'] and p['bolt_angles'] == [22.5 + 90 * i for i in range(4)]


def test_build_is_clash_free_and_dn100_matches_datasheet_mass():
    parts = V.build(V.parameters(100)); sh = dict(parts)
    assert len(parts) == 5 and all(s.isValid() and len(s.Solids()) == 1 for s in sh.values())
    assert max(sh[a].intersect(sh[b]).Volume() for a in sh for b in sh if a < b) < 1e-6
    assert abs(sh['V651_Body_EPDM'].BoundingBox().zlen - 100) < 1e-6
    assert abs(V.mass_kg(parts) / 7.8 - 1) < 0.05          # drawing is a true-scale DN100 section


def test_planned_joint_and_mismatch():
    pl = plan(*k_pump(), q=40, duty=1, standby=0, flex_suction=True, flex_delivery=True, suction_strainer=True)
    flex = [p for p in pl.parts if p.kind == 'flex']; assert len(flex) == 2
    for f in flex:
        assert f.params['model'] == 'TVN V651' and f.params['length'] == 100
        nxt = next(p for p in pl.parts if p.name.startswith('Suction_YStrainer' if f.name.startswith('Suction') else 'Delivery_ButterflyValve'))
        assert abs(np.dot(np.array(nxt.origin) - f.origin, f.axis) - 100) < 1e-8
    pump, s, d = k_pump(); s.hole_count = 4; s.hole_angles_deg = [22.5, 112.5, 202.5, 292.5]
    pl = plan(pump, s, d, q=40, duty=1, standby=0, flex_suction=True)
    f = next(p for p in pl.parts if p.kind == 'flex'); assert f.params['n'] == 8 and f.params['mating_hole_count'] == 4
    assert any(x.severity == 'ERROR' and 'TVN V651' in x.text for x in check_plan(pl))


def test_pn10_drilling_variant_dn200_350_only_when_needed():
    p = V.parameters(300, angles=[15 + 30 * i for i in range(12)], pcd=400, hole_dia=23)
    assert (p['pn'], p['k'], p['d'], p['n'], p['D'], p['drilling']) == (10, 400, 22, 12, 445, V.PN10_NOTE)
    assert V.section(p) == V.section(V.dimensions(300))                     # same rubber body as the datasheet
    assert V.parameters(300, angles=[15 + 30 * i for i in range(12)], pcd=410, hole_dia=26)['pn'] == 16
    sh = dict(V.build(p)); assert max(sh[a].intersect(sh[b]).Volume() for a in sh for b in sh if a < b) < 1e-6
    with pytest.raises(EngineeringError): V.parameters(150, angles=[22.5 + 45 * i for i in range(8)], pcd=250, hole_dia=26)


def test_measured_hole_float_noise_is_tolerated():
    assert V.parameters(250, angles=[15 + 30 * i for i in range(12)], pcd=350.000000000001, hole_dia=23.000000000000018)['pn'] == 10
