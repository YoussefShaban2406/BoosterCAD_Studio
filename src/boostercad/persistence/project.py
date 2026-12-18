"""Editable .boostercad project file (JSON). Pump STEP is embedded by reference + SHA-256.

Version 2 also stores the pump path relative to the project file, so a project folder can be moved or copied
to another PC with its pump STEP. Version 1 files still open.
"""
from __future__ import annotations
import hashlib, json, os
from dataclasses import dataclass, field, asdict
from pathlib import Path

FORMAT_VERSION = 2
READABLE_VERSIONS = (1, 2)


@dataclass
class Project:
    name: str = "Untitled"
    pump_model: str | None = None
    pump_step_sha256: str | None = None
    pump_step_path: str | None = None
    pump_step_relpath: str | None = None     # v2: relative to the project file's folder
    design: dict = field(default_factory=dict)
    total_flow_m3h: float = 0.0
    duty_pumps: int = 1
    standby_pumps: int = 0
    suction_interface: dict | None = None
    delivery_interface: dict | None = None
    hydraulic_selection: dict = field(default_factory=dict)
    validation_results: list[str] = field(default_factory=list)

    @property
    def total_pumps(self) -> int:
        return self.duty_pumps + self.standby_pumps


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def save_project(p: Project, path: Path) -> None:
    path = Path(path)
    if p.pump_step_path:
        try:
            p.pump_step_relpath = os.path.relpath(Path(p.pump_step_path).resolve(), path.resolve().parent)
        except ValueError:          # pump on another drive: only the absolute path can be stored
            p.pump_step_relpath = None
    payload = {"format_version": FORMAT_VERSION, "project": asdict(p)}
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    os.replace(tmp, path)           # never leave a half-written project behind


def load_project(path: Path) -> Project:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("format_version") not in READABLE_VERSIONS:
        raise ValueError(f"Unsupported project version {payload.get('format_version')}")
    return Project(**payload["project"])


def resolve_pump_path(p: Project, project_file: Path) -> Path | None:
    """The pump STEP: relative path first, then the stored absolute path, then the same file name beside the project."""
    base = Path(project_file).resolve().parent
    candidates = [base / p.pump_step_relpath] if p.pump_step_relpath else []
    if p.pump_step_path:
        candidates += [Path(p.pump_step_path), base / Path(p.pump_step_path).name]
    return next((c.resolve() for c in candidates if c.is_file()), None)
