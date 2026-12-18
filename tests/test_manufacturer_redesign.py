import pytest
from boostercad.core.manufacturer_redesign import exact_record, manufacturer_record, require_released_geometry, MODELS
from boostercad.core.models import EngineeringError


def test_gf_lengths_and_distinct_variants():
    b=exact_record('GF_038_039',model='039',dn=80,actuation='bare_shaft')['dimensions']
    assert b['L']['value_mm']==46 and b['H1']['value_mm']==71
    assert not any(r['model']=='038' for r in manufacturer_record('GF_038_039')['records'])
    assert exact_record('GF_038_039',model='039',dn=500,actuation='bare_shaft')['dimensions']['L']['value_mm']==126
    with pytest.raises(EngineeringError): exact_record('GF_038_039',dn=80)


def test_socla_length_and_pressure_are_independent():
    a=exact_record('SOCLA_402B_402',dn=80)
    assert a['dimensions']['B']['value_mm']==282 and a['pressure_pfa_bar']==16
    assert exact_record('SOCLA_402B_402',dn=200)['pressure_pfa_bar']==10


def test_npt_lengths_and_exact_units():
    a=exact_record('HONGXIN_NPT_NIPPLES',nps='2')
    assert a['pipe_od']['value_mm']==60.325
    assert a['close_length']['value_mm']==50.8
    assert a['commercial_lengths'][0]['original_value']==2.5
    assert manufacturer_record('HONGXIN_NPT_NIPPLES')['thread_standard_as_published'].endswith('(NPT)')


def test_unsupported_and_incomplete_records_are_blocked():
    with pytest.raises(EngineeringError): exact_record('SOCLA_402B_402',dn=32)
    with pytest.raises(EngineeringError): require_released_geometry('GF_038_039',model='039',dn=80,actuation='bare_shaft')
    for family in MODELS:
        assert all(r['geometry_status']=='INCOMPLETE' for r in manufacturer_record(family)['records'])


def test_hongxin_npt_nipple_is_complete_and_exports(tmp_path):
    from boostercad.components.catalog import by_key
    from boostercad.export.component_export import export_component
    item = by_key('hongxin_npt_nipple')
    assert item.status == 'DATASHEET' and '2' in item.sizes
    export_component(item, '2', {}, tmp_path, allow_draft=True)
    assert list(tmp_path.iterdir())
