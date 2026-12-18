import pytest

from boostercad.components import manufacturer_threaded as mt
from boostercad.components import manufacturer_union as mu


@pytest.mark.parametrize(
    "kind,dn,expected_length",
    [
        (mt.NIPPLE_KINDS[0], 15, 36.0),
        (mt.NIPPLE_KINDS[1], 15, 60.0),
        (mt.NIPPLE_KINDS[2], 15, 36.0),
        (mt.NIPPLE_KINDS[2], 50, 65.5),
        (mt.ADAPTER_KINDS[0], 15, 35.0),
    ],
)
def test_manufacturer_threaded_products_build_valid_dimensioned_solids(kind, dn, expected_length):
    family = "Male adapter" if kind == mt.ADAPTER_KINDS[0] else "Pipe nipple"
    parts, details = mt.build_fitting(mt.FittingConfig(family, kind, dn))
    assert parts
    assert details["real_helical_external_threads"] is True
    assert details["overall_length_mm"] == pytest.approx(expected_length)
    for shape in parts.values():
        assert shape.isValid()
        assert len(shape.Solids()) == 1
        assert shape.BoundingBox().zlen == pytest.approx(expected_length, abs=0.02)


def test_manufacturer_catalogues_reject_unlisted_sizes_and_materials():
    with pytest.raises(ValueError, match="interpolation is prohibited"):
        mt.FittingConfig("Pipe nipple", mt.NIPPLE_KINDS[0], 100).validate()
    with pytest.raises(ValueError, match="does not have source-backed material"):
        mt.FittingConfig("Pipe nipple", mt.NIPPLE_KINDS[0], 15, "EN 1.4307 (304L)").validate()
    with pytest.raises(ValueError, match="does not have source-backed material"):
        mt.FittingConfig("Pipe nipple", mt.NIPPLE_KINDS[1], 15, "Carbon steel").validate()


def test_heco_union_has_all_12_official_size_links_and_only_exports_cached_sizes():
    assert len(mu.HECO_UNION_FF) == 12
    assert mu.HECO_UNION_FF[15][0:3] == ("1/2", 40, 41)
    assert mu.HECO_UNION_FF[100][0:3] == ("4", 110, 150)
    assert all(url.startswith("https://www.heco.de/webservice/downloads/") for _, _, _, url, _ in mu.HECO_UNION_FF.values())
    assert set(mu.cached_sizes()).issubset(set(mu.HECO_UNION_FF))


def test_manufacturer_accessory_step_round_trip(tmp_path):
    from boostercad.components.catalog import by_key
    from boostercad.core.models import EngineeringError
    from boostercad.export.component_export import export_component

    for key in ("dh_nhp_hex_nipple", "heco_barrel_nipple", "heco_weld_nipple"):
        item = by_key(key)
        with pytest.raises(EngineeringError, match="not fabrication-released"):
            export_component(item, 15, {"material": "EN 1.4404 (316L)"}, tmp_path, ext="step")
        path, message = export_component(
            item, 15, {"material": "EN 1.4404 (316L)"}, tmp_path, allow_draft=True, ext="step"
        )
        assert path.is_file() and path.name.startswith("DATASHEET_")
        assert "1 solid(s) re-imported" in message and "STATUS=DATASHEET" in message


def test_heco_en10241_three_inch_length_matches_current_manufacturer_catalogue():
    assert mt.HECO_MALE_WELD[80] == ("3", 88.9, 4.05, 65, 35)
