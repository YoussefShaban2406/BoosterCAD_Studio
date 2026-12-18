"""Regression coverage for optional strainers/flexible joints and editable port DN."""
from boostercad.assembly.options import BoosterOptions
from boostercad.interfaces.port_detection import PortCandidate
from boostercad.interfaces.workflow import effective_layout_dn
from tests.test_planner import k_pump, thread_pump, plan, parts


def test_strainer_and_flexible_joints_are_off_by_default():
    options = BoosterOptions()
    assert options.suction_strainer is False
    assert options.flex_suction is False
    assert options.flex_delivery is False

    assembly = plan(*k_pump(), q=40, duty=1, standby=0)
    assert not [p for p in assembly.parts if p.kind == "flex"]
    assert not [p for p in assembly.parts if p.params.get("role") == "strainer"]


def test_strainer_can_be_added_or_omitted_independently_of_flexible_joint():
    assembly_without = plan(*k_pump(), q=40, duty=1, standby=0, suction_strainer=False, flex_suction=False, flex_delivery=False)
    assert not [p for p in assembly_without.parts if p.params.get("role") == "strainer"]
    assert not [p for p in assembly_without.parts if p.kind == "flex"]

    assembly_with = plan(*k_pump(), q=40, duty=1, standby=0, suction_strainer=True, flex_suction=False, flex_delivery=False)
    assert len([p for p in assembly_with.parts if p.params.get("role") == "strainer"]) == 1
    assert not [p for p in assembly_with.parts if p.kind == "flex"]


def test_flexible_joint_can_be_selected_on_delivery_only():
    assembly = plan(*k_pump(), q=40, duty=1, standby=0,
                    suction_strainer=False, flex_suction=False, flex_delivery=True)
    flexible = [p for p in assembly.parts if p.kind == "flex"]
    assert len(flexible) == 1
    assert flexible[0].name.startswith("Delivery_")
    assert not [p for p in assembly.parts if p.params.get("role") == "strainer"]


def test_user_confirmed_dn_overrides_detected_suggestion():
    port = PortCandidate((0, 0, 0), (-1, 0, 0), 0, 0, 0, 80, None, (0, 0, 0))
    port.detected_dn = 80
    port.confirmed_dn = 50
    assert effective_layout_dn(port) == 50


def test_detected_dn_is_used_until_user_confirms_a_different_size():
    port = PortCandidate((0, 0, 0), (-1, 0, 0), 0, 0, 0, 80, None, (0, 0, 0))
    port.detected_dn = 80
    assert effective_layout_dn(port) == 80


def test_both_flexible_joint_locations_can_be_selected_together():
    assembly = plan(*k_pump(), q=40, duty=1, standby=0,
                    suction_strainer=False, flex_suction=True, flex_delivery=True)
    flexible = [part for part in assembly.parts if part.kind == "flex"]
    assert len(flexible) == 2
    assert {part.name.split("_")[0] for part in flexible} == {"Suction", "Delivery"}
    assert not [part for part in assembly.parts if part.params.get("role") == "strainer"]


def test_flanged_optional_accessories_are_not_silently_used_on_threaded_ports():
    import pytest
    from boostercad.core.models import EngineeringError

    pl = plan(*thread_pump(), q=15, duty=1, standby=0, small_suction_strainer=True)    # threaded port -> 192 brass Y-strainer
    assert any(p.kind == "strainer_192" for p in pl.parts) and not any(p.params.get("role") == "strainer" for p in pl.parts)
    # the Large-booster (flanged) switches do not reach a threaded branch: no ZETKAMA, no TVN
    pl = plan(*thread_pump(), q=15, duty=1, standby=0, suction_strainer=True, flex_delivery=True)
    assert not any(p.kind in ("strainer_192", "flex", "syveco_1504") or p.params.get("role") == "strainer" for p in pl.parts)
    # the Small-booster joint is the SYVECO 1504 threaded rubber joint, behind a HECO R.207 nipple (R into Rc)
    pl = plan(*thread_pump(), q=15, duty=1, standby=0, small_flex_delivery=True)
    joint = [p for p in pl.parts if p.kind == "syveco_1504"]
    assert len(joint) == 1 and joint[0].name.startswith("Delivery") and joint[0].params["L"] == 200
    names = [p.name for p in pl.parts if p.name.startswith("Delivery_")]
    assert names.index("Delivery_HECO_R207_HexNipple1_P1") < names.index(joint[0].name)
    with pytest.raises(EngineeringError, match="DN15-DN80"):
        __import__("boostercad.components.syveco_1504", fromlist=["x"]).parameters(100)
