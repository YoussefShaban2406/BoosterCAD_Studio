"""Collects everything needed to debug a failed start into diagnostic_report.txt"""
import sys, os, platform, traceback, pathlib, importlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
out = []
def log(s=""): print(s); out.append(str(s))
log(f"Python {sys.version}"); log(f"Platform {platform.platform()}"); log(f"Folder {ROOT}")
try:
    pl = subprocess.run([sys.executable, "-m", "pip", "list"], capture_output=True, text=True).stdout
    log("\n".join(l for l in pl.splitlines() if any(k in l.lower() for k in ("cadquery", "ocp", "pyside", "shiboken", "vtk", "numpy", "scipy"))))
except Exception as e: log(f"pip list failed: {e}")
def tryimp(name):
    try: m = importlib.import_module(name); log(f"OK    import {name} {getattr(m, '__version__', '')}"); return True
    except Exception: log(f"FAIL  import {name}\n{traceback.format_exc()}"); return False
for n in ("cadquery", "OCP", "PySide6", "PySide6.QtWidgets", "vtk", "vtkmodules.qt.QVTKRenderWindowInteractor"): tryimp(n)
for n in ("boostercad.engineering.hydraulics", "boostercad.interfaces.port_detection", "boostercad.assembly.planner",
          "boostercad.geometry.step_reader", "boostercad.assembly.builder", "boostercad.assembly.pipeline",
          "boostercad.validation.checks", "boostercad.export.step_export", "boostercad.ui.app"): tryimp(n)
try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6 import QtWidgets
    from boostercad.ui import app as appmod
    qa = QtWidgets.QApplication([]); w = appmod.MainWindow(); log("OK    MainWindow constructed (offscreen)")
    log(f"3D viewer available: {appmod.HAVE_VTK} {getattr(appmod, 'VTK_ERR', '')}")
except Exception: log("FAIL  MainWindow construction\n" + traceback.format_exc())
(ROOT / "diagnostic_report.txt").write_text("\n".join(out), encoding="utf-8")
log("\nSaved diagnostic_report.txt")
