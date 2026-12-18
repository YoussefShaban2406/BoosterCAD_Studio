import pytest
from tests.test_planner import nkv, k_pump, plan, parts
from boostercad.core.models import EngineeringError


@pytest.mark.parametrize('duty,standby', [(1,0),(2,1),(4,2),(6,4)])
def test_matched_inline_pattern_19mm_uses_generalized_pattern_candidate(duty,standby):
    pump,s,d=nkv()
    pl=plan(pump,s,d,26,duty,standby)
    assert pl.draft
    assert len(parts(pl,'pump')) == duty+standby
    for side in ('Suction','Delivery'):
        studs=parts(pl,'bolts',side+'_Studs')
        assert studs and all(p.params['bolt']['thread']=='M16' for p in studs)
        fl=parts(pl,'flange',side+'_Flange')
        assert fl and all(p.params['hole_dia']==19 for p in fl)
        assert any(side in w and 'DRAFT candidate from the matched EN 1092-1 drilling pattern' in w for w in pl.warnings)


@pytest.mark.parametrize('field,value,expected', [
    ('pcd_mm',150,'M16'), ('flange_od_mm',195,'M16'), ('hole_count',6,'M16'),
    ('hole_dia_mm',20,'M16'), ('hole_dia_mm',23,'M20'), ('hole_dia_mm',25,'M24'),
])
def test_unmatched_pattern_gets_generic_candidate_without_blocking(field,value,expected):
    pump,s,d=nkv(); setattr(s,field,value)
    pl=plan(pump,s,d,26,1,0)
    assert pl.draft
    assert pl.selections['suction_bolt_thread']==expected
    assert parts(pl,'bolts','Suction_Studs_P1')
    assert any('matches no complete EN 1092-1' in w for w in pl.warnings)
    assert any('provisional geometric DRAFT candidate' in w for w in pl.warnings)


def test_no_candidate_omits_only_unresolved_pump_flange_fasteners():
    pump,s,d=nkv(); s.hole_dia_mm=60       # beyond M45 (largest ISO size in the app)
    pl=plan(pump,s,d,26,1,0)
    assert pl.draft
    assert pl.selections['suction_bolt_thread'] is None
    assert not parts(pl,'bolts','Suction_Studs_P1')
    assert parts(pl,'bolts','Delivery_Studs_P1')
    assert any('fasteners for this flange joint are omitted' in w for w in pl.warnings)


def test_side_specific_override_is_enforced_and_independent():
    pump,s,d=nkv(); d.hole_dia_mm=14
    pl=plan(pump,s,d,26,1,0,suction_bolt_thread_override='M16',delivery_bolt_thread_override='M12')
    assert pl.selections['suction_bolt_thread']=='M16'
    assert pl.selections['delivery_bolt_thread']=='M12'


def test_incompatible_override_rejected():
    with pytest.raises(EngineeringError,match='incompatible with the measured 19.0 mm hole'):
        plan(*nkv(),26,1,0,bolt_thread_override='M20')


def test_existing_18mm_iso273_selection_unchanged():
    pl=plan(*k_pump(),40,2,1)
    assert all(p.params['bolt']['thread']=='M16' for p in parts(pl,'bolts','Suction_Studs'))


def test_legacy_global_override_is_preserved_for_old_projects():
    pl=plan(*nkv(),26,1,0,bolt_thread_override='M16')
    assert pl.selections['suction_bolt_thread']=='M16'
    assert pl.selections['delivery_bolt_thread']=='M16'

@pytest.mark.parametrize('hole_dia,expected', [
    (11,'M10'), (12,'M10'), (14,'M12'), (15,'M12'), (17,'M16'),
    (18,'M16'), (19,'M16'), (20,'M16'), (21,'M20'), (22,'M20'),
    (23,'M20'), (25,'M24'), (26,'M24'), (29,'M27'), (30,'M27'),
    (32,'M30'), (33,'M30'), (35,'M33'), (36,'M33'), (38,'M36'),
    (39,'M36'), (41,'M39'), (42,'M39'), (43, 'M42'), (44, 'M42'),
])
def test_universal_metric_hole_range_returns_fit_candidate(hole_dia, expected):
    from boostercad.core.datastatus import resolve_port_bolt
    from tests.test_planner import COMP
    bolt, status, explanation = resolve_port_bolt(COMP['bolts'], hole_dia, 'test flange')
    assert bolt['thread'] == expected
    assert status in ('ISO273_EXACT', 'GEOMETRIC_DRAFT')
    if status == 'GEOMETRIC_DRAFT':
        assert 'DRAFT' in explanation


def test_near_pattern_with_oversize_holes_sets_dn_from_drilling_not_bore():
    from types import SimpleNamespace
    from boostercad.interfaces.workflow import infer_layout_dn
    from boostercad.engineering.pipe_catalogue import PipeCatalogue
    cat = PipeCatalogue.load()
    near = [{'dn': 300, 'pn': 'PN10', 'exact_drilling': False, 'issues': ['hole diameter 23 mm vs catalogue 22 mm']},
            {'dn': 300, 'pn': 'PN10', 'exact_drilling': False, 'issues': ['flange outside diameter differs by 10 mm (strict tolerance 2 mm)']}]
    port = SimpleNamespace(nominal_matches=near, notes=[], bore_dia_mm=340.0, kind='flange_candidate', source='holes')
    assert infer_layout_dn(port, cat) == 300 and 'near match' in port.notes[-1]
    for bad in (['hole count 8 vs catalogue 12'], ['hole diameter 21 mm vs catalogue 22 mm'], ['hole diameter 26 mm vs catalogue 22 mm']):
        port = SimpleNamespace(nominal_matches=[{'dn': 300, 'issues': bad}], notes=[], bore_dia_mm=340.0, kind='flange_candidate', source='holes')
        assert infer_layout_dn(port, cat) == 350          # no qualifying pattern: falls back to the measured bore
