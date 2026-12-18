import pytest
from boostercad.interfaces.flange_catalogue import match_flange_patterns, profiles, available_standards
from boostercad.core import fitting_data as FD
from boostercad.core.models import EngineeringError


def test_registry_has_standards_separated_profile_sets():
    assert len(profiles()) == 357
    ids = [x['id'] for x in available_standards()]
    assert len(ids) == len(set(ids))
    assert set(ids) >= {
        'EN 1092-1', 'EN 1092-2', 'JIS B 2220', 'ASME B16.5',
        'ASME B16.47 Series A/B', 'ASME B16.47 Series A', 'ASME B16.47 Series B',
        'AWWA C207', 'CUSTOM / MANUFACTURER-SPECIFIC', 'DIN 2533', 'AMCO ANSI 150', 'AMCO ANSI 300'
    }


def test_innomotics_dn250_step_measured_pattern_is_near_en1092_1_pn10_not_exact():
    m = match_flange_patterns(pcd_mm=350, hole_count=12, hole_dia_mm=23,
                              od_mm=395, dn=250)
    assert m
    best = m[0]
    assert best['standard'] == 'EN 1092-1'
    assert best['pressure_class'] == 'PN10'
    assert best['match_status'] == 'NEAR_PATTERN'
    assert not best['exact_drilling']
    assert best['hole_dia_mm'] == 22
    assert best['measured_hole_dia_mm'] == 23
    assert 'hole diameter' in best['issues'][0]


def test_zetkama_published_en1092_2_dn80_pn16_pattern_is_exact():
    m = match_flange_patterns(pcd_mm=160, hole_count=8, hole_dia_mm=19,
                              od_mm=200, dn=80, standard='EN 1092-2')
    z = [x for x in m if str(x.get('source', '')).startswith('ZETKAMA Fig.821')]
    assert z and any(x['exact_drilling'] and x['pressure_class'] == 'PN16' for x in z)
    assert any(x['pressure_class'] == 'PN16' for x in z)


def test_reference_only_jis_pattern_is_never_promoted_to_verified_exact():
    m = match_flange_patterns(pcd_mm=150, hole_count=8, hole_dia_mm=19,
                              od_mm=185, dn=80, standard='JIS B 2220')
    assert m and m[0]['match_status'] == 'PARTIAL_REFERENCE'
    assert not m[0]['exact_drilling']


def test_asme_profile_without_clearance_hole_diameter_is_partial_only():
    m = match_flange_patterns(pcd_mm=190.5, hole_count=8, hole_dia_mm=22,
                              od_mm=229, dn=100, standard='ASME B16.5')
    assert m and m[0]['match_status'] == 'PARTIAL_REFERENCE'
    assert m[0]['hole_dia_mm'] is None and not m[0]['exact_drilling']


def test_unmatched_custom_pattern_stays_unclassified():
    assert match_flange_patterns(pcd_mm=999, hole_count=17, hole_dia_mm=31, od_mm=1100) == []


def test_zetkama_all_material_pressure_variant_ranges_and_flange_standards():
    checks = [
        ('A-PN6', 200, 'EN 1092-2', 6),
        ('A-PN16', 400, 'EN 1092-2', 16),
        ('C-PN16', 300, 'EN 1092-2', 16),
        ('C-PN25', 200, 'EN 1092-2', 25),
        ('F-PN40', 200, 'EN 1092-1', 40),
        ('I-PN40', 200, 'EN 1092-1', 40),
    ]
    for variant, dn, standard, pressure in checks:
        x = FD.strainer(dn, variant)
        assert x['flange_standard'] == standard
        assert x['nominal_pressure_bar'] == pressure
        assert x['geometry_status'] == 'DRAFT'
        assert x['face_thickness_status'] == 'NOT_PUBLISHED_IN_FIG821_PATTERN_TABLE'


def test_zetkama_variant_size_limits_are_not_extrapolated():
    for variant, dn in [('A-PN6', 250), ('C-PN16', 350), ('C-PN25', 250), ('F-PN40', 250), ('I-PN40', 250)]:
        with pytest.raises(EngineeringError):
            FD.strainer(dn, variant)


def test_zetkama_auto_and_special_screen_choices():
    assert FD.strainer(40, 'A-PN16', 'AUTO')['screen_code'] == '50'
    assert FD.strainer(80, 'A-PN16', 'AUTO')['screen_code'] == '49'
    assert FD.strainer(100, 'A-PN16', 'AUTO')['screen_code'] == '43'
    assert FD.strainer(80, 'C-PN16', '69')['mesh_mm'] == 1.25
    assert FD.strainer(100, 'I-PN40', '43-H')['screen_option_notes']
    with pytest.raises(EngineeringError):
        FD.strainer(300, 'F-PN40', '50')


def test_zetkama_pn16_dn300_published_flange_dimensions_and_materials():
    x = FD.strainer(300, 'C-PN16')
    assert (x['od'], x['pcd'], x['n'], x['hole_dia']) == (460, 410, 12, 28)
    assert x['body_material'].startswith('EN-GJS-400-18-LT')
    assert x['materials']['screen'].startswith('X5CrNi 18-10')


def test_fig821_each_material_pressure_variant_builds_a_valid_draft_part_set():
    pytest.importorskip('cadquery')
    from boostercad.components.catalog import build_strainer
    for variant in ('A-PN6', 'A-PN16', 'C-PN16', 'C-PN25', 'F-PN40', 'I-PN40'):
        shapes = build_strainer(80, {'variant': variant, 'screen_code': 'AUTO'})
        assert len(shapes) >= 12
        assert all(shape.isValid() and len(shape.Solids()) == 1 for _, shape in shapes), variant


def test_pump_and_zetkama_hole_diameter_difference_can_be_geometrically_bolted_but_stays_draft():
    from tests.test_planner import k_pump, plan
    pump, s, d = k_pump()
    # Simulate a pump with the same DN80 PCD and 8-hole circle as Fig.821,
    # but the pump manufacturer measures 18 mm holes while Fig.821 publishes 19 mm.
    s.hole_count = 8
    s.hole_dia_mm = 18
    s.hole_angles_deg = [22.5 + 45*i for i in range(8)]
    p = plan(pump, s, d, q=40, duty=1, standby=0, suction_strainer=True)
    st = next(x for x in p.parts if x.params.get('role') == 'strainer')
    assert st.params['mating_pattern_ok']
    assert not st.params['mating_hole_dia_match']
    assert not st.params['mating_direct_joint_ok']
    assert st.params['mating_fastener_geometry_ok']
    assert any('passes the geometric fit screen' in w for w in p.warnings)


def test_asme_partial_candidate_never_exposes_bolt_thread_for_selection():
    rows = profiles("ASME B16.5")
    assert rows
    assert all(row.get("bolt_thread") is None for row in rows)
    match = match_flange_patterns(pcd_mm=200.0, hole_count=8, hole_dia_mm=22.0, od_mm=254.0, dn=100, standard="ASME B16.5")
    assert match
    assert match[0]["match_status"] == "PARTIAL_REFERENCE"
    assert match[0]["bolt_thread"] is None
