import json
from pathlib import Path


def test_research_registry_covers_diverse_connection_topologies_and_is_explicitly_non_exhaustive():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "engineering_data" / "pump_connection_families.json").read_text(encoding="utf-8"))
    assert data["schema_version"] == 3
    assert len(data["families"]) >= 20
    assert "Not an exhaustive" in data["purpose"]
    names = {(x["manufacturer"], x["family"]) for x in data["families"]}
    assert ("KSB", "Etaline in-line pump") in names
    assert ("Grundfos", "SP / SPE borehole submersible pumps") in names
    assert ("ProMinent", "Sigma X motor-driven diaphragm metering pump Sigma/3") in names
    assert ("NETZSCH", "NEMO BO/BS progressing-cavity pump with hopper") in names
    for fam in data["families"]:
        assert fam.get("source_urls"), f"No source URL for {fam.get('family')}"
        assert fam.get("role_identification_rule"), f"No role policy for {fam.get('family')}"
