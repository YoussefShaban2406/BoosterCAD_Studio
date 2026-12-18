import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))
if len(sys.argv) >= 4 and sys.argv[1] == "--check":     # installation check without the window (see boostercad/installcheck.py)
    from PySide6 import QtWidgets  # same import order as the application
    from boostercad.installcheck import run_check
    sys.exit(run_check(sys.argv[2], sys.argv[3]))
try:
    from PySide6 import QtWidgets  # must be imported before cadquery/vtk to avoid DLL conflicts
    from boostercad.ui.app import run
except ImportError as e:
    print(f"BoosterCAD cannot start: {e}")
    print("Close this window and run Start_BoosterCAD.bat again (it repairs known Qt DLL problems automatically).")
    sys.exit(1)
run()
