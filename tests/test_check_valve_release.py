import json
from pathlib import Path

from boostercad.components.catalog import catalogue, by_key
from boostercad.core.models import EngineeringError


def test_generic_check_valves_are_removed_and_ksb_is_a_draft_builder():
    entries = {item.key: item for item in catalogue()}
    assert not {"check_swing", "check_wafer", "check_bsp"} & set(entries)        # no manufacturer geometry -> removed (2026-12-12)
    ksb = entries["check_lift_ksb_boa_rvk"]
    assert ksb.status == "DRAFT" and ksb.builder is not None


def test_ksb_boa_rvk_envelope_table_and_internals_are_separately_recorded():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "engineering_data" / "check_valves" / "ksb_boa_rvk_dimensions.json").read_text(encoding="utf-8"))
    assert data["manufacturer"] == "KSB"
    assert data["product"] == "BOA-RVK wafer-type lift check valve"
    assert data["release_status"].startswith("DRAFT_COORDINATION_BUILDER")
    assert len(data["dimensions"]) == 12
    dn50 = next(row for row in data["dimensions"] if row["dn"] == 50)
    assert (dn50["L"], dn50["D1"], dn50["D2"], dn50["do"], dn50["d1"]) == (40, 96, 108, 48.5, 71.5)
    assert any("Spring free length" in blocker for blocker in data["blockers"])
    assert any(part["name"] == "Spring" for part in data["parts"])


def test_selected_honeywell_pn16_is_registered_as_section_derived_draft_and_builds_all_bom_solids():
    import pytest
    pytest.importorskip("cadquery")
    item = by_key("honeywell_brass_check_pn16")
    assert item.status == "DRAFT"
    assert item.builder is not None
    assert item.sizes == [15, 20, 25, 32, 40, 50]
    shapes = dict(item.builder(25, {}))
    assert len(shapes) == 8
    assert all(shape.isValid() and len(shape.Solids()) == 1 and shape.Volume() > 0 for shape in shapes.values())
    assert any("not for fabrication" in item.note.lower() for _ in [0]) or "not for fabrication" in __import__("boostercad.components.honeywell_check", fromlist=["NOTICE"]).NOTICE.lower()
