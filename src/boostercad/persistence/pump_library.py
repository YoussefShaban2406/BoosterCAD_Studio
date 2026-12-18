"""Offline reusable pump definitions: a copy of the STEP + confirmed ports, as JSON."""
from __future__ import annotations
import json, shutil
from dataclasses import asdict
from pathlib import Path
from boostercad.interfaces.port_detection import PortCandidate
from boostercad.persistence.project import sha256_file


def default_dir() -> Path:
    d = Path.home() / "BoosterCAD_Library"; d.mkdir(exist_ok=True); return d


def save_pump(name, step_path, suction: PortCandidate, delivery: PortCandidate, lib=None):
    lib = Path(lib or default_dir()); safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
    dst = lib / f"{safe}.stp"; shutil.copyfile(step_path, dst)
    meta = {"name": name, "step_file": dst.name, "sha256": sha256_file(dst),
            "suction": asdict(suction), "delivery": asdict(delivery)}
    (lib / f"{safe}.pump.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return lib / f"{safe}.pump.json"


def load_pump(json_path):
    meta = json.loads(Path(json_path).read_text(encoding="utf-8"))
    step = Path(json_path).parent / meta["step_file"]
    if sha256_file(step) != meta["sha256"]:
        raise ValueError("Stored pump STEP no longer matches its checksum.")
    def mk(d):
        d = dict(d); d["center"] = tuple(d["center"]); d["outward_normal"] = tuple(d["outward_normal"])
        d["mating_plane_point"] = tuple(d["mating_plane_point"]); d["ref_dir"] = tuple(d["ref_dir"])
        return PortCandidate(**d)
    return meta["name"], step, mk(meta["suction"]), mk(meta["delivery"])
