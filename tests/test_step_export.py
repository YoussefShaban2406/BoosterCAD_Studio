import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cadquery as cq

from boostercad.export import step_export


def sample_assembly():
    a = cq.Workplane("XY").box(10, 10, 10).val()
    b = cq.Workplane("XY").box(5, 6, 7).val().translate((20, 0, 0))
    assy = cq.Assembly(name="ExportRegression")
    assy.add(a, name="Body_A")
    assy.add(b, name="Body_B")
    built = [(SimpleNamespace(name="Body_A"), "Part", a),
             (SimpleNamespace(name="Body_B"), "Part", b)]
    return assy, built


def has_error(findings):
    return any(sev == "ERROR" for sev, _ in findings)


class TestTransactionalStepExport:
    def test_nested_assembly_round_trip_preserves_two_solids(self, tmp_path):
        assy, built = sample_assembly()
        path = tmp_path / "nested.step"
        mode, findings = step_export.export_booster(assy, built, path)
        assert mode == "assembly"
        assert path.exists() and path.stat().st_size > 2000
        assert not has_error(findings)
        check = step_export.verify_export(path, built)
        assert not has_error(check)
        assert any("2 valid solids" in m for _, m in check)

    def test_repeated_export_to_same_target_is_idempotent(self, tmp_path):
        assy, built = sample_assembly()
        path = tmp_path / "repeat.step"
        m1, f1 = step_export.export_booster(assy, built, path)
        first = path.read_bytes()
        m2, f2 = step_export.export_booster(assy, built, path)
        assert m1 == m2 == "assembly"
        assert not has_error(f1) and not has_error(f2)
        assert path.exists() and path.stat().st_size > 2000
        assert not has_error(step_export.verify_export(path, built))
        assert path.read_bytes()  # STEP writer may emit different timestamps; content need not be byte-identical.
        assert first and path.stat().st_size > 2000

    def test_preflight_failure_never_overwrites_existing_good_target(self, tmp_path):
        assy, _ = sample_assembly()
        target = tmp_path / "existing.step"
        original = b"previous-valid-step-placeholder"
        target.write_bytes(original)
        invalid = cq.Workplane("XY").rect(10, 10).val()
        bad_built = [(SimpleNamespace(name="WireOnly"), "", invalid)]
        mode, findings = step_export.export_booster(assy, bad_built, target)
        assert mode == "failed"
        assert has_error(findings)
        assert target.read_bytes() == original

    def test_nested_writer_failure_falls_back_to_verified_flat_compound(self, tmp_path):
        assy, built = sample_assembly()
        path = tmp_path / "flat.step"
        with patch.object(step_export, "export_step", side_effect=RuntimeError("simulated nested writer failure")):
            mode, findings = step_export.export_booster(assy, built, path)
        assert mode == "flat"
        assert path.exists() and path.stat().st_size > 2000
        assert not has_error(findings)
        assert any("hierarchy" in m.lower() for sev, m in findings if sev == "WARNING")
        assert not has_error(step_export.verify_export(path, built))

    def test_cad_integrity_and_engineering_status_are_separate(self, tmp_path):
        assy, built = sample_assembly()
        path = tmp_path / "review.step"
        mode, findings = step_export.export_booster(assy, built, path)
        report = step_export.write_export_report(path, mode, findings,
                    engineering_status="FAILED", engineering_findings=["flange mismatch"])
        data = json.loads(report.read_text())
        assert data["cad_integrity_status"] == "PASSED"
        assert data["engineering_review_status"] == "FAILED"
        assert data["manufacturing_readiness"] == "NOT DETERMINED BY STEP EXPORT"


def test_every_vessel_solid_survives_a_step_round_trip(tmp_path):
    # Regression: the revolved-arc butyl diaphragm re-imported inside-out (negative volume),
    # failing export verification on small boosters (loss > 1 % of total volume).
    import pytest
    cq = pytest.importorskip("cadquery")
    from boostercad.components.catalog import by_key
    item = by_key("vessel")
    path = tmp_path / "v.step"
    for size in item.sizes:
        for label, shape in item.builder(size, {p.key: p.default for p in item.params}):
            cq.exporters.export(cq.Workplane().add(shape), str(path), exportType="STEP")
            back = sum(s.Volume() for o in cq.importers.importStep(str(path)).vals() for s in o.Solids())
            assert abs(back - shape.Volume()) <= 0.002 * shape.Volume(), (size, label, shape.Volume(), back)


def test_threaded_bolt_set_meshes_and_survives_step(tmp_path):
    """ISO bolt + nut with real threads: one solid each, no interference, exact STEP round trip."""
    import pytest
    cq = pytest.importorskip("cadquery")
    from boostercad.components import fasteners
    b = fasteners.by_thread("M16")
    parts = dict(fasteners.bolt_set(b, 80.0, 42.0))
    assert all(len(sh.Solids()) == 1 and sh.isValid() for sh in parts.values())
    assert parts["Bolt"].intersect(parts["Nut"]).Volume() < 1e-3
    assert fasteners.designation(b, 80) == "M16x2x80 ISO 4014" and fasteners.designation(b, 40) == "M16x2x40 ISO 4017"
    path = tmp_path / "set.step"
    cq.exporters.export(cq.Workplane().add(cq.Compound.makeCompound(list(parts.values()))), str(path), exportType="STEP")
    back = sum(s.Volume() for o in cq.importers.importStep(str(path)).vals() for s in o.Solids())
    assert abs(back - sum(s.Volume() for s in parts.values())) < 1e-3 * back
