"""Per-user writable locations, settings and logging. Nothing is ever written next to the program files,
so an installed copy under Program Files keeps working."""
from __future__ import annotations
import logging, os, sys
from pathlib import Path

APP_NAME, ORG_NAME = "BoosterCAD Studio", "BoosterCAD"


def base_dir() -> Path:
    root = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    p = Path(root) / "BoosterCAD"; p.mkdir(parents=True, exist_ok=True); return p


def sub(name: str) -> Path:
    p = base_dir() / name; p.mkdir(parents=True, exist_ok=True); return p


def logs_dir() -> Path: return sub("logs")
def autosave_dir() -> Path: return sub("autosave")
def cache_dir() -> Path: return sub("cache")


def frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def setup_logging() -> Path:
    """Rotating log in %LOCALAPPDATA%/BoosterCAD/logs/boostercad.log (also used by the crash handler)."""
    from logging.handlers import RotatingFileHandler
    f = logs_dir() / "boostercad.log"
    root = logging.getLogger()
    if not any(isinstance(h, RotatingFileHandler) for h in root.handlers):
        h = RotatingFileHandler(f, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        root.addHandler(h); root.setLevel(logging.INFO)
    return f


def settings():
    """QSettings in the user's registry hive (HKCU\\Software\\BoosterCAD\\BoosterCAD Studio)."""
    from PySide6 import QtCore
    return QtCore.QSettings(ORG_NAME, APP_NAME)


DEFAULTS = {"autosave_minutes": 5, "recent_files": [], "last_dir": str(Path.home()), "show_labels": True,
            "mesh_quality": "normal", "anti_aliasing": True}


def get(key, default=None):
    s = settings(); d = DEFAULTS.get(key, default)
    v = s.value(key, d)
    if isinstance(d, bool): return v in (True, "true", "1", 1)
    if isinstance(d, int) and not isinstance(d, bool):
        try: return int(v)
        except (TypeError, ValueError): return d
    if isinstance(d, list): return list(v) if isinstance(v, (list, tuple)) else ([v] if v else [])
    return v


def put(key, value):
    settings().setValue(key, value)


def add_recent(path: str, limit=8):
    rec = [p for p in get("recent_files") if p != str(path)]
    put("recent_files", [str(path)] + rec[: limit - 1])
