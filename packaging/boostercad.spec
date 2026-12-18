# PyInstaller spec: BoosterCAD Studio as a one-folder Windows application (BoosterCAD.exe + _internal\).
# Build with packaging\build_installer.bat (it runs this spec, then Inno Setup).
import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules, collect_data_files
import OCP

ROOT = Path(SPECPATH).resolve().parent
SITE = Path(OCP.__file__).resolve().parents[1]

datas = [
    (str(ROOT / "engineering_data"), "engineering_data"),
    (str(ROOT / "manufacturer_references" / "cad_cache"), "manufacturer_references/cad_cache"),
    (str(ROOT / "src" / "boostercad" / "ui" / "assets"), "boostercad/ui/assets"),
    (str(ROOT / "src" / "boostercad" / "components" / "assets"), "boostercad/components/assets"),
] + collect_data_files("ezdxf") + collect_data_files("casadi")

# OCP/__init__ and vtk add these folders (next to the packages) to the DLL search path, so they must exist in the bundle.
binaries = [(str(p), "cadquery_ocp.libs") for p in (SITE / "cadquery_ocp.libs").glob("*.dll")]
binaries += [(str(p), "vtk.libs") for p in (SITE / "vtk.libs").glob("*.dll")]

hidden = collect_submodules("boostercad") + collect_submodules("OCP")

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    excludes=["tkinter", "pytest", "IPython", "jupyter", "notebook", "matplotlib", "numba", "llvmlite"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="BoosterCAD",
    icon=str(ROOT / "packaging" / "boostercad.ico"),
    version=str(ROOT / "packaging" / "version_info.txt"),
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="BoosterCAD", upx=False)
