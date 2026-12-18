"""Engineering constants. Every number here is a stated design rule, not a guess."""
import sys
from pathlib import Path

MAX_VELOCITY_SUCTION_MPS = 1.5
MAX_VELOCITY_DELIVERY_MPS = 2.5
SMALL_CONFIG_MAX_DN = 65  # both pump connections <= DN65 -> Small

# Project root in a source checkout; the bundle folder in the installed (PyInstaller) build.
ROOT_DIR = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[3]
ENGINEERING_DATA_DIR = ROOT_DIR / "engineering_data"
PIPE_CATALOGUE_FILE = "pipes_en10255_medium.json"

# ---- Exposed DESIGN CONSTRAINTS (project choices, not standards; the user may change them) ----
PUMP_GAP_MM = 150.0            # clear gap between neighbouring pump envelopes / branch flanges
BRANCH_STUB_MM = 200.0         # free pipe length between last flange and the header wall
DELIVERY_SPOOL_MM = 150.0      # free pipe between non-return valve flange and butterfly flange
HEADER_END_OVERHANG_MM = 150.0 # header pipe beyond the first/last branch axis
COMPONENTS_FILE = "components.json"
FLANGE_FILE = "flanges_en1092_1.json"
ALLOWED_BUTTERFLY = ("lever", "gear", "disc", "normal")
