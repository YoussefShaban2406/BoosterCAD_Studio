"""Loads manufactured pipe dimensions from engineering_data (single source of truth)."""
from __future__ import annotations
import json
from pathlib import Path
from boostercad.core import config
from boostercad.core.models import Pipe


class PipeCatalogue:
    def __init__(self, pipes: list[Pipe], standard: str, verification_status: str):
        self.pipes = sorted(pipes, key=lambda p: p.id_mm)
        self.standard = standard
        self.verification_status = verification_status

    @classmethod
    def load(cls, path: Path | None = None) -> "PipeCatalogue":
        path = path or (config.ENGINEERING_DATA_DIR / config.PIPE_CATALOGUE_FILE)
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        pipes = [Pipe(p["dn"], p["nps"], p["od_mm"], p["wall_mm"], p.get("standard", data["standard"]))
                 for p in data["pipes"]]
        return cls(pipes, data["standard"], data["verification_status"])

    def by_dn(self, dn: int) -> Pipe:
        for p in self.pipes:
            if p.dn == dn:
                return p
        raise KeyError(f"DN{dn} not in catalogue ({self.standard})")
