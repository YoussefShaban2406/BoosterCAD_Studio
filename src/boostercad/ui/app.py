"""PySide6 + VTK desktop UI. Pump workflow: Import Pump -> Identify Ports -> Generate Booster."""
from __future__ import annotations
import sys, traceback, copy, json, logging, time
from pathlib import Path
from PySide6 import QtWidgets, QtGui, QtCore
try:
    import vtk
    from vtkmodules.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
    HAVE_VTK, VTK_ERR = True, ""
except Exception as _e:          # the app still starts without the 3D viewer
    vtk = None; HAVE_VTK, VTK_ERR = False, repr(_e)
from boostercad.assembly import pipeline as pl
from boostercad.assembly.options import BoosterOptions
from boostercad.ui.dialogs import ComponentDialog
from boostercad.ui.options_dialog import OptionsDialog
from boostercad.core.models import EngineeringError
from boostercad.engineering.pipe_catalogue import PipeCatalogue
from boostercad.engineering import hydraulics as hyd
from boostercad.core.models import Side
from boostercad.persistence.project import Project, save_project, load_project, sha256_file, resolve_pump_path
from boostercad.core import appdata
from boostercad.ui import theme
from boostercad.ui.jobs import JobRunner

log = logging.getLogger("boostercad")
TOOL_ICONS = {"New": "new", "Open": "open", "Save": "save", "Import Pump": "import", "Identify Ports": "ports", "Calculate": "calculate",
              "Booster Options": "options", "Generate Booster": "generate", "Regenerate": "regenerate", "Export Drawings": "drawings",
              "Export STEP": "export", "Components": "components"}
SHORTCUTS = {"New": "Ctrl+N", "Open": "Ctrl+O", "Save": "Ctrl+S", "Import Pump": "Ctrl+I", "Generate Booster": "F5", "Export STEP": "Ctrl+E"}


VALVE_COLORS = {"ball": (0.10, 0.35, 0.85), "strainer": (0.15, 0.65, 0.35), "flex": (0.10, 0.10, 0.10)}
KIND_NOTES = {
    "bfv": "BUTTERFLY VALVE (wafer, between two flanges). GF039 or user-supplied dimension record. Disc, shaft and operator geometry are separate solids.",
    "nrv": "KSB BOA-RVK wafer-type lift check valve between EN 1092 flanges (DRAFT internals).",
    "syveco_1504": "SYVECO 1504 threaded EPDM rubber joint, Rc female ends (DRAFT sections).",
    "flanged_valve": "FLANGED VALVE with its own flanges (EN 558 length). Modelled: flanges + body envelope. NOT modelled: ball/disc, stem, handle.",
    "flex": "TVN V651 EPDM flexible rubber joint with galvanised steel rotary flanges (datasheet dimensions).",
    "bsp_ball": "THREADED BALL VALVE. Detailed DRAFT coordination model.",
    "vessel": "GWS inline pressure vessel: published overall dimensions; reconstructed internal geometry. Legacy capacities are envelopes only.",
}


def kind_note(part):
    if part.kind == "flex":
        from boostercad.components.tvn_v651 import NOTICE
        return NOTICE
    if part.params.get("role") == "strainer":
        from boostercad.components.zetkama_strainer import NOTICE
        return NOTICE
    if part.params.get("role") == "socla":
        from boostercad.components.socla_check import NOTICE
        return NOTICE
    if part.kind == "bfv" and part.params.get("mode") == "gf039":
        from boostercad.components.gf_butterfly import NOTICE
        if part.params.get("config") == "gear":
            from boostercad.components.gf_gear import NOTICE as GEAR
            return NOTICE + " " + GEAR
        return NOTICE
    if part.kind == "nrv":
        from boostercad.components.ksb_boa_rvk import NOTICE
        return NOTICE
    if part.kind == "syveco_1504":
        from boostercad.components.syveco_1504 import NOTICE
        return NOTICE
    if part.kind == "flanged_valve" and part.params.get("role") == "ball":
        from boostercad.components.flanged_ball import NOTICE
        return NOTICE
    if part.kind in ("bsp_ball", "gauge_isolation"):
        from boostercad.components.ball_detail import NOTICE
        return NOTICE
    return KIND_NOTES.get(part.kind, "Material/manufacturer: not specified.")


def part_color(part, colors, label=""):
    if "GWS_" in label:
        from boostercad.components.gws_vessel import color
        return color(label)
    if part.kind == "flex":
        from boostercad.components.tvn_v651 import color
        return color(label)
    if part.params.get("role") == "strainer":
        from boostercad.components.zetkama_strainer import color
        return color(label)
    if part.params.get("role") == "socla":
        from boostercad.components.socla_check import color
        return color(label)
    if part.kind == "bfv" and part.params.get("mode") == "gf039":
        from boostercad.components.gf_butterfly import color
        return color(label)
    if part.kind == "nrv":
        from boostercad.components.ksb_boa_rvk import color
        return color(label)
    if part.kind == "syveco_1504":
        from boostercad.components.syveco_1504 import color
        return color(label)
    if part.kind in ("bsp_ball", "gauge_isolation") or (part.kind == "flanged_valve" and part.params.get("role") == "ball"):
        from boostercad.components.ball_detail import color
        return color(label)
    if part.kind in ("flanged_valve", "flex"):
        return VALVE_COLORS.get(part.params.get("role", part.kind), colors.get(part.kind, (.5, .5, .5)))
    if part.kind == "bsp_ball": return VALVE_COLORS["ball"]
    if part.kind == "gauge":
        from boostercad.components.pressure_gauge import color
        return color(label)
    return colors.get(part.kind, (.5, .5, .5))


def part_label(part):
    dn = part.params.get("dn")
    d = f" DN{dn}" if dn else ""
    k, role = part.kind, part.params.get("role")
    if k == "bfv": return (f"GF 039{'G gear' if part.params.get('config') == 'gear' else ''}{d} (DRAFT)" if part.params.get("mode") == "gf039" else f"BUTTERFLY VALVE{d}")
    if k == "nrv": return f"KSB BOA-RVK{d} (DRAFT)"
    if k == "syveco_1504": return f"SYVECO 1504 FLEX JOINT{d} (DRAFT)"
    if k == "flanged_valve":
        if role == "strainer":
            model = part.params.get("strainer_model", "zetkama_821")
            if model == "zetkama_821":
                return f"ZETKAMA 821 {part.params.get('variant_id', 'A-PN16')} DN{part.params.get('dn', '')} (DRAFT)"
            return f"{part.params.get('manufacturer', model)} {part.params.get('pressure_class', '')} DN{part.params.get('dn', '')} Y-STRAINER (DRAFT)"
        return {"ball": f"BALL VALVE{d}", "socla": f"SOCLA 402B/402{d} (DRAFT)"}.get(role, "VALVE")
    if k == "flex": return f"TVN V651{d} L{part.params.get('BL', '')}" + (" PN10 drilling (confirm with TVN)" if part.params.get('pn') == 10 and part.params.get('body_k') else "")
    if k == "bsp_ball": return f"BALL VALVE (threaded){d}"
    if k == "vessel": return part.params.get("model", "LEGACY ZILMET VESSEL") + " (DRAFT)"
    if k == "vessel_boss": return "GWS FEMALE SADDLE BOSS (DRAFT)"
    if k == "gauge": return "DISCHARGE PRESSURE GAUGE (4089K16)"
    if k == "gauge_isolation": return "GAUGE ISOLATION VALVE DN15 (DRAFT)"
    if k == "gauge_boss": return "GAUGE WELDED BOSS (DRAFT)"
    if k == "gauge_nipple": return "GAUGE NIPPLE (DRAFT)"
    if k == "gauge_adapter": return "GAUGE THREAD ADAPTER (DRAFT)"
    return None


def mesh_tolerance(part):
    """Viewer chord tolerance (mm): coarse for the pump, fine for valves whose small features must read."""
    return 2.0 if part.kind == "pump" else 0.15 if part.kind in ("bfv", "bsp_ball") or (part.kind == "flanged_valve" and part.params.get("role") == "ball") else 0.5


class PortDialog(QtWidgets.QDialog):
    """Assign suction/delivery roles and confirm the suggested branch DN.

    The dialog keeps the application's existing Qt form appearance.  It adds
    editable nominal sizes to the original two-port selection rather than
    replacing the main BoosterCAD interface.
    """

    def __init__(self, ports, parent=None, si=None, di=None, pipe_catalogue=None):
        super().__init__(parent)
        self.setWindowTitle("Identify Suction and Delivery")
        self.ports = ports
        self.pipe_catalogue = pipe_catalogue or PipeCatalogue.load()
        self._dn_values = sorted({int(p.dn) for p in self.pipe_catalogue.pipes})
        self.resize(900, 300)

        root = QtWidgets.QVBoxLayout(self)
        intro = QtWidgets.QLabel(
            "Choose the pump suction and delivery interfaces. BoosterCAD suggests a nominal branch size "
            "from the detected opening; you may change either DN before generating the assembly."
        )
        intro.setWordWrap(True)
        root.addWidget(intro)

        form = QtWidgets.QFormLayout()
        labels = [self._port_label(i, port) for i, port in enumerate(ports)]
        self.s = QtWidgets.QComboBox(); self.s.addItems(labels)
        self.d = QtWidgets.QComboBox(); self.d.addItems(labels)
        self.s_dn = QtWidgets.QComboBox(); self.d_dn = QtWidgets.QComboBox()
        self.s_note = QtWidgets.QLabel(); self.d_note = QtWidgets.QLabel()
        self.s_note.setWordWrap(True); self.d_note.setWordWrap(True)
        self.s_note.setStyleSheet("color: #666;"); self.d_note.setStyleSheet("color: #666;")
        self.s.setCurrentIndex(si if si is not None and 0 <= si < len(ports) else 0)
        default_di = 1 if len(ports) > 1 else 0
        self.d.setCurrentIndex(di if di is not None and 0 <= di < len(ports) else default_di)
        form.addRow("Suction port", self.s)
        form.addRow("Suction nominal size", self.s_dn)
        form.addRow("", self.s_note)
        form.addRow("Delivery port", self.d)
        form.addRow("Delivery nominal size", self.d_dn)
        form.addRow("", self.d_note)
        root.addLayout(form)

        warning = QtWidgets.QLabel(
            "The selected DN is the nominal booster branch size. It is not the flange outside diameter. "
            "Thread standard, pitch, gender and pump-side flange compatibility still require confirmation."
        )
        warning.setWordWrap(True)
        root.addWidget(warning)
        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._accept_checked); buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self.s.currentIndexChanged.connect(lambda _=0: self._refresh_size("s"))
        self.d.currentIndexChanged.connect(lambda _=0: self._refresh_size("d"))
        self._refresh_size("s"); self._refresh_size("d")

    @staticmethod
    def _port_label(index, port):
        if port.hole_count >= 2 and port.pcd_mm > 0:
            geometry = (f"flange-like interface · {port.hole_count} holes · "
                        f"PCD {port.pcd_mm:.1f} mm · bore Ø{port.bore_dia_mm:.1f} mm")
        elif port.opening_shape:
            geometry = (f"{port.opening_shape} opening · "
                        f"{port.opening_width_mm or 0:.1f} × {port.opening_height_mm or 0:.1f} mm")
        elif port.kind == "thread_candidate":
            gender = (port.end_geometry or {}).get("connection_gender_candidate", "possible")
            geometry = f"possible {gender}-threaded interface · measured bore Ø{port.bore_dia_mm:.1f} mm (thread unconfirmed)"
        elif port.bore_dia_mm > 0:
            geometry = f"circular opening · Ø{port.bore_dia_mm:.1f} mm"
        else:
            geometry = "detected interface · opening size unavailable"
        return f"P{index} — {geometry}"

    def _suggestion(self, index):
        port = self.ports[index]
        # Preserve a previously user-confirmed override when reopening this dialog.
        existing = getattr(port, "confirmed_dn", None)
        if existing is not None:
            try:
                existing = int(existing)
                if existing in self._dn_values:
                    return existing, "Existing user-selected nominal branch size. You may change it here."
            except (TypeError, ValueError):
                pass
        probe = copy.deepcopy(port)
        from boostercad.interfaces.workflow import prepare_selected_interface
        try:
            prepared = prepare_selected_interface(probe, self.pipe_catalogue)
            dn = prepared.detected_dn or prepared.confirmed_dn or prepared.suggested_dn
            if dn is not None and int(dn) in self._dn_values:
                exact = next((m for m in (port.nominal_matches or ()) if m.get("exact_drilling") and m.get("dn") == int(dn)), None)
                near = next((n for n in reversed(getattr(prepared, "notes", None) or []) if n.startswith(f"DN{int(dn)} taken from the bolt pattern")), None)
                if exact:
                    reason = (f"Exact {exact.get('standard')} {exact.get('pn')} drilling match (PCD, hole count, hole diameter, OD). "
                              "Verify the pump drawing before fabrication.")
                elif near:
                    reason = near
                elif port.kind in ("flange", "flange_candidate"):
                    reason = (f"No standard drilling matches; DN from the measured opening Ø{port.bore_dia_mm:.1f} mm. "
                              "Cast casings are often bored larger than the pipe: check the pump datasheet.")
                elif port.kind == "thread_candidate":
                    reason = "Screening suggestion only; thread standard, pitch and gender are not confirmed."
                else:
                    reason = "Estimated from measured opening geometry. Confirm against pump documentation."
                return int(dn), reason
        except Exception as exc:
            return None, f"No automatic DN suggestion: {exc}"
        return None, "No supported DN suggestion. Select the nominal branch size manually."

    def _refresh_size(self, role):
        port_combo = self.s if role == "s" else self.d
        size_combo = self.s_dn if role == "s" else self.d_dn
        note = self.s_note if role == "s" else self.d_note
        suggested, message = self._suggestion(port_combo.currentIndex())
        size_combo.blockSignals(True)
        size_combo.clear()
        size_combo.addItem("Select DN…", None)
        for dn in self._dn_values:
            size_combo.addItem(f"DN{dn}", int(dn))
        if suggested in self._dn_values:
            size_combo.setCurrentIndex(self._dn_values.index(suggested) + 1)
            note.setText(f"Automatically suggested DN{suggested}. {message}")
        else:
            note.setText(message)
        size_combo.blockSignals(False)

    def _accept_checked(self):
        if self.s.currentIndex() == self.d.currentIndex():
            QtWidgets.QMessageBox.warning(self, "Choose two interfaces", "Suction and delivery must be two different detected interfaces.")
            return
        if self.s_dn.currentData() is None or self.d_dn.currentData() is None:
            QtWidgets.QMessageBox.warning(self, "Select both sizes", "Choose a nominal branch DN for both suction and delivery.")
            return
        self.accept()


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("BoosterCAD Studio"); self.resize(1500, 900)
        self.imp = self.plan = self.asm = None; self.built = []; self.suction = self.delivery = None
        self.actors = {}; self.catalogue = PipeCatalogue.load(); self.project = Project(); self.opts = BoosterOptions(); self.show_labels = True; self.label_actors = []
        self._dragging = False; self.project_path = None; self._autosaved = None
        self.jobs = JobRunner(self); self.jobs.started.connect(self._job_started); self.jobs.finished.connect(self._job_finished)
        self._build_ui()
        self.autosave_timer = QtCore.QTimer(self); self.autosave_timer.timeout.connect(self.autosave)
        self.autosave_timer.start(max(1, appdata.get("autosave_minutes")) * 60_000)

    # ---------- UI construction ----------
    def _build_ui(self):
        tb = self.addToolBar("Main"); tb.setMovable(False); tb.setObjectName("main_toolbar")
        tb.setToolButtonStyle(QtCore.Qt.ToolButtonTextUnderIcon); tb.setIconSize(QtCore.QSize(22, 22))
        self.cad_actions = {}
        for text, fn in (("New", self.new_project), ("Open", self.open_project), ("Save", self.save_project_),
                         ("Import Pump", self.import_pump), ("Identify Ports", self.identify),
                         ("Calculate", self.calculate), ("Booster Options", self.options_), ("Generate Booster", self.generate),
                         ("Regenerate", self.regenerate), ("Export Drawings", self.drawings_), ("Export STEP", self.export), ("Components", self.components_)):
            a = QtGui.QAction(theme.icon(TOOL_ICONS[text]), text, self); a.triggered.connect(fn); tb.addAction(a); self.cad_actions[text] = a
            if text in SHORTCUTS: a.setShortcut(QtGui.QKeySequence(SHORTCUTS[text])); a.setToolTip(f"{text} ({SHORTCUTS[text]})")
        fm = self.menuBar().addMenu("&File")
        for text in ("New", "Open"): fm.addAction(self.cad_actions[text])
        self.recent_menu = fm.addMenu("Open &Recent"); self.recent_menu.aboutToShow.connect(self._fill_recent)
        fm.addAction(self.cad_actions["Save"]); sa = fm.addAction("Save &As..."); sa.triggered.connect(lambda: self.save_project_(True))
        fm.addSeparator()
        for text in ("Import Pump", "Export STEP", "Export Drawings"): fm.addAction(self.cad_actions[text])
        fm.addSeparator(); fm.addAction("E&xit", self.close)
        bm = self.menuBar().addMenu("&Booster")
        for text in ("Identify Ports", "Calculate", "Booster Options", "Generate Booster", "Regenerate", "Components"): bm.addAction(self.cad_actions[text])
        hm = self.menuBar().addMenu("&Help"); hm.addAction("Open &log folder", lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(appdata.logs_dir()))))
        hm.addAction("&About BoosterCAD Studio", self._about)
        self.progress = QtWidgets.QProgressBar(); self.progress.setRange(0, 0); self.progress.setMaximumWidth(220); self.progress.hide()
        self.job_label = QtWidgets.QLabel(""); self.statusBar().addPermanentWidget(self.job_label); self.statusBar().addPermanentWidget(self.progress)
        self._job_t0 = 0.0; self._tick = QtCore.QTimer(self); self._tick.timeout.connect(self._job_tick)
        # left panel
        left = QtWidgets.QWidget(); f = QtWidgets.QFormLayout(left)
        self.lbl_pump = QtWidgets.QLabel("(none)"); self.lbl_s = QtWidgets.QLabel("-"); self.lbl_d = QtWidgets.QLabel("-")
        self.duty = QtWidgets.QSpinBox(); self.duty.setRange(1, 6); self.duty.setValue(2)
        self.standby = QtWidgets.QSpinBox(); self.standby.setRange(0, 4); self.standby.setValue(1)
        self.flow = QtWidgets.QDoubleSpinBox(); self.flow.setRange(1, 1000); self.flow.setValue(40); self.flow.setSuffix(" m3/h")
        self.lbl_size = QtWidgets.QLabel("-")
        for lab, w in (("Pump", self.lbl_pump), ("Suction connection", self.lbl_s), ("Delivery connection", self.lbl_d),
                       ("Duty pumps", self.duty), ("Standby pumps", self.standby), ("Total flow", self.flow),
                       ("Configuration", self.lbl_size)):
            f.addRow(lab, w)
        dl = QtWidgets.QDockWidget("Project", self); dl.setWidget(left); self.addDockWidget(QtCore.Qt.LeftDockWidgetArea, dl)
        self.port_list = QtWidgets.QListWidget(); dpo = QtWidgets.QDockWidget("Detected interfaces", self); dpo.setWidget(self.port_list); self.addDockWidget(QtCore.Qt.LeftDockWidgetArea, dpo)
        self.tree = QtWidgets.QTreeWidget(); self.tree.setHeaderLabel("Assembly")
        self.tree.itemChanged.connect(self._tree_vis); self.tree.itemSelectionChanged.connect(self._tree_sel); self.tree.itemDoubleClicked.connect(self._tree_zoom)
        dt = QtWidgets.QDockWidget("Assembly tree", self); dt.setWidget(self.tree); self.addDockWidget(QtCore.Qt.LeftDockWidgetArea, dt)
        self.info = QtWidgets.QTextEdit(); self.info.setReadOnly(True)
        di = QtWidgets.QDockWidget("Selected component", self); di.setWidget(self.info); self.addDockWidget(QtCore.Qt.RightDockWidgetArea, di)
        self.log = QtWidgets.QPlainTextEdit(); self.log.setReadOnly(True)
        dg = QtWidgets.QDockWidget("Diagnostics", self); dg.setWidget(self.log); self.addDockWidget(QtCore.Qt.BottomDockWidgetArea, dg)
        # viewer
        self._down = None
        if HAVE_VTK:
            from boostercad.ui.viewer import setup_renderer, orientation_axes
            self.vtk = QVTKRenderWindowInteractor(self); self.setCentralWidget(self.vtk)
            self.ren = vtk.vtkRenderer(); setup_renderer(self.vtk.GetRenderWindow(), self.ren, appdata.get("anti_aliasing"))
            self.vtk.GetRenderWindow().AddRenderer(self.ren); self.iren = self.vtk.GetRenderWindow().GetInteractor()
            self.iren.SetInteractorStyle(vtk.vtkInteractorStyleTrackballCamera())
            self.iren.AddObserver("LeftButtonPressEvent", self._press, 10); self.iren.AddObserver("LeftButtonReleaseEvent", self._release, 10)
            self.iren.Initialize(); self._axes = orientation_axes(self.iren); self._gl_logged = False
        else:
            self.vtk = self.ren = self.iren = None
            self.setCentralWidget(QtWidgets.QLabel("3D viewer unavailable (VTK failed to load).\nGeneration and STEP export still work.\n" + VTK_ERR))
        vb = self.addToolBar("View"); vb.setObjectName("view_toolbar"); vb.setIconSize(QtCore.QSize(20, 20))
        for text, d in (("Fit", None), ("Iso", (1, -1, 0.8)), ("Front", (0, -1, 0)), ("Top", (0, 0, 1)), ("Side", (1, 0, 0))):
            a = QtGui.QAction(theme.icon(text.lower()), text, self); a.setToolTip(f"{text} view"); a.triggered.connect(lambda _=False, d=d: self.view(d)); vb.addAction(a)
        self.show_labels = appdata.get("show_labels")
        la = QtGui.QAction(theme.icon("labels"), "Labels", self); la.setCheckable(True); la.setChecked(self.show_labels); la.toggled.connect(self._toggle_labels); vb.addAction(la)
        for name, dock in (("project", dl), ("interfaces", dpo), ("tree", dt), ("info", di), ("log", dg)): dock.setObjectName(f"dock_{name}")
        self.setWindowIcon(theme.app_icon())
        geo, st = appdata.get("window_geometry"), appdata.get("window_state")
        if geo: self.restoreGeometry(geo)
        if st: self.restoreState(st)

    def say(self, msg):
        self.log.appendPlainText(str(msg)); log.info(str(msg)); QtWidgets.QApplication.processEvents()

    def guard(fn):
        def w(self, *a, **kw):
            try: return fn(self, *a, **kw)
            except EngineeringError as e: self.say(f"ENGINEERING ERROR: {e}"); QtWidgets.QMessageBox.warning(self, "Cannot complete", str(e))
            except Exception: self._job_error(None, traceback.format_exc())
        return w

    # ---------- actions ----------
    @guard
    def new_project(self, *_):
        self.imp = self.plan = self.asm = None; self.built = []; self.suction = self.delivery = None
        self.project = Project(); self.project_path = None; self._autosaved = None; self._title()
        self.tree.clear(); self.log.clear(); self.lbl_pump.setText("(none)")
        if HAVE_VTK: self.ren.RemoveAllViewProps(); self.vtk.GetRenderWindow().Render()

    @guard
    def import_pump(self, *_):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Import pump", appdata.get("last_dir"), "STEP (*.stp *.step *.STP *.STEP)")
        if not path: return
        appdata.put("last_dir", str(Path(path).parent))
        self.say(f"Importing {path} ..."); self.jobs.run("Importing pump STEP", pl.PumpImport, path, on_done=self._imported, on_error=self._job_error)

    def _imported(self, imp, secs):
        self.imp = imp
        self.plan=self.asm=None; self.built=[]; self._review_findings=None; self.suction=self.delivery=None
        for l in self.imp.summary(): self.say(l)
        self.lbl_pump.setText(self.imp.path.stem); self._refresh_ports(); self._show_pump()
        self.say(f"Detected {len(self.imp.ports)} possible interface(s). Use Identify Ports to select suction and delivery.")
        self.say(f"Import took {secs:.1f} s.")


    @guard
    def identify(self, *_):
        if not self.imp:
            raise EngineeringError("Import a pump first.")
        if len(self.imp.ports) < 2:
            raise EngineeringError("The imported STEP contains fewer than two detected interfaces.")

        si_current = next((i for i, p in enumerate(self.imp.ports) if p.role == "suction"), None)
        di_current = next((i for i, p in enumerate(self.imp.ports) if p.role == "delivery"), None)
        dlg = PortDialog(self.imp.ports, self, si=si_current, di=di_current, pipe_catalogue=self.catalogue)
        if dlg.exec() != QtWidgets.QDialog.Accepted:
            return
        si, di = dlg.s.currentIndex(), dlg.d.currentIndex()
        if si == di:
            raise EngineeringError("Select two different interfaces for suction and delivery.")

        # Align the pump internally for the booster layout; the user only chooses
        # the two interfaces and is not asked to identify a pump model or UP axis.
        up = self.imp.guess_up(si, di)
        self.imp.orient(up)

        from boostercad.interfaces.workflow import prepare_selected_interface
        self.suction = prepare_selected_interface(self.imp.ports[si], self.catalogue)
        self.delivery = prepare_selected_interface(self.imp.ports[di], self.catalogue)
        self.suction.role = "suction"
        self.delivery.role = "delivery"
        # The user-selected DN is authoritative. It may differ from the automatic suggestion.
        self.suction.confirmed_dn = int(dlg.s_dn.currentData())
        self.delivery.confirmed_dn = int(dlg.d_dn.currentData())

        self.lbl_s.setText(f"P{si} · DN{self.suction.confirmed_dn}")
        self.lbl_d.setText(f"P{di} · DN{self.delivery.confirmed_dn}")
        from boostercad.engineering.configuration import select_configuration
        s_dn = self.suction.confirmed_dn
        d_dn = self.delivery.confirmed_dn
        self.lbl_size.setText(select_configuration(s_dn, d_dn).value.upper())

        for side, index, port in (("Suction", si, self.suction), ("Delivery", di, self.delivery)):
            measured = port.bore_dia_mm or 0.0
            self.say(f"{side}: P{index} selected · measured opening {measured:.1f} mm · detected suggestion DN{port.detected_dn} · selected layout DN{port.confirmed_dn}")
        from boostercad.interfaces.workflow import grundfos_outlet_dn
        odn = grundfos_outlet_dn(self.imp.path.stem)
        if odn is not None and odn != self.delivery.confirmed_dn:
            self.say(f"CHECK: the file name gives a Grundfos outlet DN{odn}, but the delivery is DN{self.delivery.confirmed_dn}. Check the port selection.")
        self._refresh_ports()
        self._show_pump()

    def _refresh_ports(self):
        self.port_list.clear()
        if not self.imp:
            return
        for i, port in enumerate(self.imp.ports):
            if port.hole_count >= 2 and port.pcd_mm > 0:
                geometry = f"flange-like interface · {port.hole_count} holes · PCD {port.pcd_mm:.1f} mm · bore {port.bore_dia_mm:.1f} mm"
            elif port.opening_shape:
                geometry = f"{port.opening_shape} opening · {port.opening_width_mm or 0:.1f} × {port.opening_height_mm or 0:.1f} mm"
            elif port.kind == "thread_candidate":
                gender = port.end_geometry.get("connection_gender_candidate", "possible")
                geometry = f"possible {gender}-threaded interface · measured bore Ø{port.bore_dia_mm:.1f} mm (thread unconfirmed)"
            elif port.bore_dia_mm > 0:
                geometry = f"circular opening · Ø{port.bore_dia_mm:.1f} mm"
            else:
                geometry = "detected interface"
            role = f" = {port.role.upper()}" if port.role else ""
            self.port_list.addItem(f"P{i} · {geometry}{role}")

    @guard
    def calculate(self, *_):
        q = self.flow.value()
        for side in (Side.SUCTION, Side.DELIVERY):
            s = hyd.select_header(self.catalogue, q, side)
            self.say(f"{side.value}: min bore {s.min_bore_mm:.1f} mm -> DN{s.pipe.dn} ({s.pipe.nps}) OD {s.pipe.od_mm} x {s.pipe.wall_mm}, "
                     f"ID {s.pipe.id_mm:.1f}, capacity {s.capacity_m3h:.1f} m3/h, v={s.actual_velocity_mps:.2f} m/s")
        self.say("Pipe data status: " + self.catalogue.verification_status)

    def _summary(self):
        if not (self.suction and self.delivery): return ""
        from boostercad.interfaces.workflow import effective_layout_dn
        s_dn = effective_layout_dn(self.suction)
        d_dn = effective_layout_dn(self.delivery)
        if s_dn is None or d_dn is None:
            return "Suction and delivery sizes need confirmation."
        from boostercad.engineering.configuration import select_configuration
        c = select_configuration(s_dn, d_dn).value.upper()
        return f"This pump is a {c} configuration (suction DN{s_dn}, delivery DN{d_dn})."

    def _options_context(self):
        """Per-side branch train and DN of the identified pump (None before identification)."""
        if not (self.suction and self.delivery): return None
        from boostercad.interfaces.workflow import effective_layout_dn
        from boostercad.assembly.planner import branch_trains
        s_dn, d_dn = effective_layout_dn(self.suction), effective_layout_dn(self.delivery)
        return None if s_dn is None or d_dn is None else branch_trains(self.suction, self.delivery, s_dn, d_dn)

    @guard
    def options_(self, *_):
        dlg = OptionsDialog(self.opts, self._summary(), self, context=self._options_context())
        if dlg.exec() == QtWidgets.QDialog.Accepted:
            self.opts = dlg.result_options(); self.say("Booster options saved."); return True
        return False

    @guard
    def components_(self, *_):
        ComponentDialog(self).exec()

    @guard
    def generate(self, *_):
        if not (self.imp and self.suction and self.delivery): raise EngineeringError("Import the pump and identify suction and delivery first.")
        self.regenerate()

    @guard
    def regenerate(self, *_):
        if not (self.imp and self.suction and self.delivery): raise EngineeringError("Import the pump and identify suction and delivery ports first.")
        self._review_findings = None
        self.say("Generating booster ...")
        self.jobs.run("Generating booster", _generate_job, self.imp, self.suction, self.delivery, self.flow.value(), self.duty.value(),
                      self.standby.value(), self.opts, on_done=self._generated, on_error=self._job_error)

    def _generated(self, res, secs):
        (self.plan, self.asm, self.built), meshes = res
        self.say(f"Generated {len(self.built)} solids / {len(self.plan.parts)} parts, pitch {self.plan.pitch_mm:.0f} mm ({secs:.1f} s)")
        for w in self.plan.warnings: self.say("WARNING: " + w)
        self.say("DATA SOURCES:"); [self.say("  " + v) for v in self.plan.verification]
        for n in self.plan.notes: self.say("NOTE: " + n)
        self._show_assembly(meshes); self.autosave()

    @guard
    def drawings_(self, *_):
        if not self.plan or not self.built: raise EngineeringError("Generate the booster first.")
        if QtWidgets.QMessageBox.warning(self,"Coordination drawings only","Drawings contain CAD-derived dimensions, not fabrication approval. Continue?",QtWidgets.QMessageBox.Yes|QtWidgets.QMessageBox.No,QtWidgets.QMessageBox.No)!=QtWidgets.QMessageBox.Yes: return
        directory=QtWidgets.QFileDialog.getExistingDirectory(self,"Choose drawing output folder")
        if not directory:return
        from boostercad.export.drawings import export_drawings
        self.jobs.run("Exporting drawings", export_drawings, self.plan, self.built, directory, "NOT VALIDATED", on_error=self._job_error,
                      on_done=lambda path, secs: self.say(f"Exported {path} and model-space DXF views/coordinate CSVs ({secs:.1f} s)"))

    @guard
    def export(self, *_):
        # Export STEP never requires Validate and never asks for confirmation: the file is written straight away.
        # Unverified/approximate geometry is reported in Diagnostics instead of blocking the export.
        if not self.asm: raise EngineeringError("Generate the booster first.")
        if self.plan.draft: self.say("NOTE: this booster contains approximate or unverified geometry - the STEP is for engineering coordination, not fabrication.")
        name = "DRAFT_booster.step" if self.plan.draft else "booster.step"
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Export STEP", str(Path(appdata.get("last_dir")) / name), "STEP (*.step *.stp)")
        if not path: return
        appdata.put("last_dir", str(Path(path).parent))
        # Collision detection runs after the STEP is written: reported, never blocking.
        self.say(f"Exporting {path}, then checking interference and contacts (pump 1, its branches and the shared parts); this can take a few minutes ...")
        self.jobs.run("Exporting STEP and checking interference", _export_job, self.plan, self.asm, self.built, path,
                      on_done=lambda r, secs: self._exported(path, r, secs), on_error=self._job_error)

    def _exported(self, path, r, secs):
        from boostercad.validation.review import status
        mode, res, findings, report = r
        self.say(f"Exported {path} ({mode} export)")
        for sev, t in res: self.say(f"[{sev}] {t}")
        if findings is None:
            self.say("ENGINEERING ERROR: The exported STEP failed verification - see Diagnostics.")
            QtWidgets.QMessageBox.warning(self, "Cannot complete", "The exported STEP failed verification - see Diagnostics."); return
        errors = [f for f in findings if f.severity == "ERROR"]
        self.say(f"Interference/contact check: {status(findings)}; {len(errors)} errors, "
                 f"{sum(f.severity == 'WARNING' for f in findings)} warnings. Full list: {report}")
        for f in errors[:15]: self.say(f"[ERROR] {f.text}")
        if len(errors) > 15: self.say(f"... {len(errors) - 15} more errors in {report.name}")
        self.say(f"Export and check took {secs:.1f} s.")

    @guard
    def save_project_(self, save_as=False):
        if not self.imp: raise EngineeringError("Nothing to save.")
        path = self.project_path if self.project_path and not save_as else None
        if path is None:
            path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save project", str(Path(appdata.get("last_dir")) / f"{self.imp.path.stem}.boostercad"), "BoosterCAD (*.boostercad)")
            if not path: return
        save_project(self._snapshot(), Path(path)); self.project_path = str(path); appdata.add_recent(path); appdata.put("last_dir", str(Path(path).parent))
        self._title(); self.say(f"Saved {path}")

    def _snapshot(self):
        """The current state as a Project (used by Save and by autosave)."""
        from dataclasses import asdict
        p = copy.deepcopy(self.project); p.pump_model = self.imp.path.stem; p.pump_step_path = str(self.imp.path)
        p.pump_step_sha256 = sha256_file(self.imp.path); p.total_flow_m3h = self.flow.value()
        p.duty_pumps, p.standby_pumps = self.duty.value(), self.standby.value()
        p.suction_interface = asdict(self.suction) if self.suction else None
        p.delivery_interface = asdict(self.delivery) if self.delivery else None
        p.design = self.opts.to_dict(); p.name = Path(self.project_path).stem if self.project_path else p.name
        return p

    @guard
    def open_project(self, *_):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Open project", appdata.get("last_dir"), "BoosterCAD (*.boostercad)")
        if path: self._open_path(path)

    @guard
    def _open_path(self, path, recovered=False):
        if self.jobs.busy: raise EngineeringError(f"Wait for '{self.jobs.title}' to finish.")
        p = load_project(Path(path)); self.project = p
        pump = resolve_pump_path(p, Path(path))
        if pump is None: raise EngineeringError(f"Pump STEP referenced by the project was not found ({p.pump_step_relpath or p.pump_step_path}).")
        if sha256_file(pump) != p.pump_step_sha256: raise EngineeringError("Pump STEP changed since the project was saved.")
        p.pump_step_path = str(pump); self.say(f"Opening {path} (pump {pump}) ...")
        self.jobs.run("Opening project", pl.PumpImport, pump, on_error=self._job_error,
                      on_done=lambda imp, secs: self._opened(p, path, imp, recovered))

    @guard
    def _opened(self, p, path, imp, recovered):
        from boostercad.interfaces.port_detection import PortCandidate
        self.imp = imp; self.plan = self.asm = None; self.built = []; self.lbl_pump.setText(self.imp.path.stem)
        def mk(d):
            d = dict(d)
            for k in ("center", "outward_normal", "mating_plane_point", "ref_dir"): d[k] = tuple(d[k])
            return PortCandidate(**d)
        self.suction, self.delivery = mk(p.suction_interface), mk(p.delivery_interface)
        self._refresh_ports(); self.flow.setValue(p.total_flow_m3h); self.duty.setValue(p.duty_pumps); self.standby.setValue(p.standby_pumps)
        self.opts = BoosterOptions.from_design({k: (tuple(v) if k == "chassis_rhs" else v) for k, v in (p.design or {}).items()})
        if not recovered:
            self.project_path = str(path); appdata.add_recent(path); appdata.put("last_dir", str(Path(path).parent))
        self._title(); self._show_pump(); self.regenerate()

    # ---------- recent files, autosave, crash recovery ----------
    def _fill_recent(self):
        self.recent_menu.clear()
        for f in appdata.get("recent_files"):
            self.recent_menu.addAction(f, lambda f=f: self._open_path(f)).setEnabled(Path(f).is_file())
        if self.recent_menu.isEmpty(): self.recent_menu.addAction("(none)").setEnabled(False)

    def _title(self):
        self.setWindowTitle(f"{Path(self.project_path).name if self.project_path else 'Untitled'} - BoosterCAD Studio")

    AUTOSAVE = "autosave.boostercad"

    def autosave(self):
        """Every few minutes and after each generation: the current project to %LOCALAPPDATA%/BoosterCAD/autosave."""
        if not (self.imp and self.suction and self.delivery) or self.jobs.busy: return
        try:
            snap = self._snapshot(); key = json.dumps(snap.__dict__, sort_keys=True, default=str)
            if key == self._autosaved: return
            save_project(snap, appdata.autosave_dir() / self.AUTOSAVE)
            (appdata.autosave_dir() / "autosave.json").write_text(json.dumps({"project_path": self.project_path, "time": time.time()}), encoding="utf-8")
            self._autosaved = key; self.statusBar().showMessage("Autosaved", 3000)
        except Exception:
            log.exception("autosave failed")

    def offer_recovery(self, crashed):
        """After an unclean exit, offer the autosaved project."""
        f = appdata.autosave_dir() / self.AUTOSAVE
        if not (crashed and f.is_file()): return
        try: meta = json.loads((appdata.autosave_dir() / "autosave.json").read_text(encoding="utf-8"))
        except Exception: meta = {}
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(meta.get("time", f.stat().st_mtime)))
        if QtWidgets.QMessageBox.question(self, "Recover project", f"BoosterCAD did not close normally last time.\n\n"
                                          f"Restore the project autosaved at {when}?") == QtWidgets.QMessageBox.Yes:
            self.project_path = meta.get("project_path"); self._open_path(str(f), recovered=True)

    def closeEvent(self, ev):
        if self.jobs.busy:
            QtWidgets.QMessageBox.information(self, "Please wait", f"'{self.jobs.title}' is still running. Close BoosterCAD when it has finished.")
            ev.ignore(); return
        appdata.put("window_geometry", self.saveGeometry()); appdata.put("window_state", self.saveState()); appdata.put("show_labels", self.show_labels)
        if HAVE_VTK: self.vtk.Finalize()
        super().closeEvent(ev)

    def _about(self):
        gl = "\n".join(getattr(self, "_gl", [])) or "(rendered after the first view)"
        QtWidgets.QMessageBox.about(self, "About BoosterCAD Studio", f"BoosterCAD Studio\n\nGeometry: CadQuery / OpenCascade (CPU)\n"
                                    f"3D view: VTK on OpenGL\n{gl}\n\nLogs: {appdata.logs_dir()}")

    # ---------- background jobs ----------
    def _job_started(self, title):
        for a in self.cad_actions.values(): a.setEnabled(False)
        self.job_label.setText(title); self.progress.show(); self._job_t0 = time.perf_counter(); self._tick.start(1000)
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.BusyCursor)

    def _job_tick(self):
        self.job_label.setText(f"{self.jobs.title} ... {time.perf_counter() - self._job_t0:.0f} s")

    def _job_finished(self, title, ok, secs):
        for a in self.cad_actions.values(): a.setEnabled(True)
        self._tick.stop(); self.progress.hide(); self.job_label.setText(""); QtWidgets.QApplication.restoreOverrideCursor()
        self.statusBar().showMessage(f"{title}: {'done' if ok else 'failed'}", 8000)

    def _job_error(self, exc, tb):
        if isinstance(exc, EngineeringError):
            self.say(f"ENGINEERING ERROR: {exc}"); QtWidgets.QMessageBox.warning(self, "Cannot complete", str(exc)); return
        self.say(tb); log.error(tb)
        QtWidgets.QMessageBox.critical(self, "Error", f"See the Diagnostics panel.\nLog: {appdata.logs_dir() / 'boostercad.log'}")

    # ---------- viewer ----------
    def _show_pump(self):
        if not HAVE_VTK: return
        self.ren.RemoveAllViewProps(); self.actors = {}
        pump_actor = self._pump_actor(); self.ren.AddActor(pump_actor); self._draw_ports(); self.view(None)

    def _pump_actor(self):
        """One polydata for the whole pump with a per-triangle face id, so a click can be mapped back to a B-rep face."""
        if self.imp.faces is None: self.imp.faces = self.imp.shape.Faces()
        from boostercad.ui.viewer import display_copy
        import cadquery as cq
        faces = cq.Shape.cast(display_copy(self.imp.shape.wrapped)).Faces()   # mesh a copy: same face order, pump B-rep untouched
        if len(faces) != len(self.imp.faces): raise RuntimeError("pump display copy has a different face count")
        pts = vtk.vtkPoints(); cells = vtk.vtkCellArray(); fid = vtk.vtkIntArray(); fid.SetName("fid"); off = 0
        for i, f in enumerate(faces):
            try: v, t = f.tessellate(2.0, 0.3)
            except Exception: continue
            for a in v: pts.InsertNextPoint(a.x, a.y, a.z)
            for (a, b, c) in t:
                tri = vtk.vtkTriangle(); tri.GetPointIds().SetId(0, off + a); tri.GetPointIds().SetId(1, off + b); tri.GetPointIds().SetId(2, off + c)
                cells.InsertNextCell(tri); fid.InsertNextValue(i)
            off += len(v)
        pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells); pd.GetCellData().AddArray(fid)
        n = vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.Update()
        m = vtk.vtkPolyDataMapper(); m.SetInputData(n.GetOutput()); m.ScalarVisibilityOff()
        a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(0.15, 0.35, 0.75); a._pd = n.GetOutput(); return a

    def _show_assembly(self, meshes=None):
        if not HAVE_VTK: return
        from boostercad.assembly.builder import COLORS
        from boostercad.ui.viewer import SceneBuilder
        self.ren.RemoveAllViewProps(); self.actors = {}; self.label_actors = []; labelled = set(); self.tree.blockSignals(True); self.tree.clear()
        scene = SceneBuilder(self.ren, meshes)
        nodes = {}
        def node(path):
            if path in nodes: return nodes[path]
            parent, _, leaf = path.rpartition("/")
            it = QtWidgets.QTreeWidgetItem(node(parent) if parent else self.tree, [leaf]); it.setFlags(it.flags() | QtCore.Qt.ItemIsUserCheckable)
            it.setCheckState(0, QtCore.Qt.Checked); nodes[path] = it; return it
        for part, lbl, sh in self.built:
            a = scene.actor(sh, part_color(part, COLORS, lbl), mesh_tolerance(part))
            if part.kind == "gauge":
                from boostercad.components.pressure_gauge import opacity
                a.GetProperty().SetOpacity(opacity(lbl))
            text = part_label(part)
            if text and id(part) not in labelled:
                labelled.add(id(part))
                bb = a.GetBounds(); t = vtk.vtkBillboardTextActor3D(); t.SetInput(text)
                t.SetPosition((bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2, bb[5] + 25)
                t.GetTextProperty().SetFontSize(15); t.GetTextProperty().SetColor(1, 1, 1); t.GetTextProperty().SetBold(True); t.PickableOff()
                t.SetVisibility(self.show_labels); self.ren.AddActor(t); self.label_actors.append(t)
            it = QtWidgets.QTreeWidgetItem(node(part.group), [f"{part.name} {lbl}".strip()]); it.setFlags(it.flags() | QtCore.Qt.ItemIsUserCheckable)
            it.setCheckState(0, QtCore.Qt.Checked); self.actors[id(it)] = (a, part, lbl, it); a._item = it
        self.tree.expandAll(); self.tree.blockSignals(False); self._draw_ports(); self.view(None)
        self.say(f"View: {scene.actor_count} parts, {scene.unique_meshes} unique meshes, {scene.triangle_count:,} triangles "
                 "(meshed on the CPU, rendered with OpenGL on the GPU).")

    def _draw_ports(self):
        """Labelled marker + outward arrow for every detected port (yellow=undecided, blue=suction, red=delivery)."""
        if not HAVE_VTK or not self.imp: return
        bb = self.imp.bbox; diag = sum((b - a) ** 2 for a, b in zip(bb[0], bb[1])) ** 0.5; L = diag * 0.12
        for i, p in enumerate(self.imp.ports):
            col = (0.2, 0.5, 1.0) if p is self.suggestion_role("suction") else (1.0, 0.2, 0.2) if p is self.suggestion_role("delivery") else (1.0, 0.9, 0.1)
            c = p.center; n = p.outward_normal; tip = [c[k] + n[k] * L for k in range(3)]
            ln = vtk.vtkLineSource(); ln.SetPoint1(*c); ln.SetPoint2(*tip); m = vtk.vtkPolyDataMapper(); m.SetInputConnection(ln.GetOutputPort())
            a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*col); a.GetProperty().SetLineWidth(4); self.ren.AddActor(a)
            sp = vtk.vtkSphereSource(); sp.SetCenter(*tip); sp.SetRadius(L * 0.12); m2 = vtk.vtkPolyDataMapper(); m2.SetInputConnection(sp.GetOutputPort())
            a2 = vtk.vtkActor(); a2.SetMapper(m2); a2.GetProperty().SetColor(*col); self.ren.AddActor(a2)
            t = vtk.vtkBillboardTextActor3D(); role = " SUCTION" if col[2] == 1.0 else " DELIVERY" if col[0] == 1.0 and col[1] == 0.2 else ""
            t.SetInput(f"P{i}{role}"); t.SetPosition(*[tip[k] + n[k] * L * 0.2 for k in range(3)]); t.GetTextProperty().SetFontSize(22); t.GetTextProperty().SetColor(*col); self.ren.AddActor(t)

    def suggestion_role(self, role):
        return self.suction if role == "suction" else self.delivery

    def _tree_zoom(self, item, _):
        """Double-click a part (or a group) in the tree: fly the camera to it."""
        if not HAVE_VTK: return
        def inside(it):
            while it is not None:
                if it is item: return True
                it = it.parent()
            return False
        acts = [a for a, part, lbl, it in self.actors.values() if inside(it)]
        if not acts: return
        bs = [a.GetBounds() for a in acts]
        lo = [min(b[2 * i] for b in bs) for i in range(3)]; hi = [max(b[2 * i + 1] for b in bs) for i in range(3)]
        c = [(lo[i] + hi[i]) / 2 for i in range(3)]; size = max(hi[i] - lo[i] for i in range(3)) or 100.0
        cam = self.ren.GetActiveCamera(); pos = cam.GetPosition(); fp = cam.GetFocalPoint()
        v = [pos[i] - fp[i] for i in range(3)]; nv = sum(x * x for x in v) ** 0.5 or 1.0
        cam.SetFocalPoint(*c); cam.SetPosition(*[c[i] + v[i] / nv * size * 2.4 for i in range(3)])
        self.ren.ResetCameraClippingRange(); self.vtk.GetRenderWindow().Render()

    def _toggle_labels(self, on):
        self.show_labels = bool(on)
        for t in self.label_actors: t.SetVisibility(self.show_labels)
        if HAVE_VTK: self.vtk.GetRenderWindow().Render()

    def _tree_vis(self, item, _):
        if not HAVE_VTK: return
        for a, part, lbl, it in self.actors.values():
            if it is item: a.SetVisibility(item.checkState(0) == QtCore.Qt.Checked)
        self.vtk.GetRenderWindow().Render()

    def _tree_sel(self):
        for it in self.tree.selectedItems():
            if id(it) in self.actors: self._highlight(self.actors[id(it)][0])

    def _highlight(self, actor):
        if not HAVE_VTK: return
        for a, part, lbl, it in self.actors.values(): a.GetProperty().SetEdgeVisibility(False)
        actor.GetProperty().SetEdgeVisibility(True); actor.GetProperty().SetEdgeColor(1, 1, 0)
        for a, part, lbl, it in self.actors.values():
            if a is actor:
                p = part.params
                self.info.setPlainText(f"{part.name} {lbl}\nkind: {part.kind}\nposition: {tuple(round(x,1) for x in part.origin)}\n"
                                       f"axis: {tuple(round(x,3) for x in part.axis)}\n" + "\n".join(f"{k}: {v}" for k, v in p.items() if k not in ('cuts', 'angles', 'bolt')) +
                                       "\n\n" + kind_note(part))
        self.vtk.GetRenderWindow().Render()

    def _press(self, o, e): self._down = self.iren.GetEventPosition(); self._dragging = True

    def _release(self, o, e):
        self._dragging = False
        if self._down == self.iren.GetEventPosition():
            x, y = self.iren.GetEventPosition()
            pk = vtk.vtkPropPicker(); pk.Pick(x, y, 0, self.ren); act = pk.GetActor()     # hardware (render-based) selection
            if act is not None and hasattr(act, "_item"):
                self.tree.setCurrentItem(act._item); self._highlight(act)

    def view(self, d):
        if not HAVE_VTK: return
        cam = self.ren.GetActiveCamera()
        if d is not None:
            self.ren.ResetCamera(); fp = cam.GetFocalPoint(); dist = cam.GetDistance()
            cam.SetPosition(fp[0] + d[0] * dist, fp[1] + d[1] * dist, fp[2] + d[2] * dist)
            cam.SetViewUp(0, 0, 1) if d[2] != 1 else cam.SetViewUp(0, 1, 0)
        self.ren.ResetCamera(); self.vtk.GetRenderWindow().Render()
        if not self._gl_logged:
            from boostercad.ui.viewer import opengl_info
            self._gl = opengl_info(self.vtk.GetRenderWindow()); self._gl_logged = True
            log.info("3D view OpenGL context: %s", "; ".join(self._gl) or "unknown")


def _generate_job(imp, suction, delivery, flow, duty, standby, opts):
    """Worker thread: generation, then CPU meshing of each unique shape for the viewer."""
    plan, asm, built = pl.generate(imp, suction, delivery, flow, duty, standby, opts)
    meshes = None
    if HAVE_VTK:
        from boostercad.ui.viewer import premesh
        meshes = premesh(built, mesh_tolerance)
    return (plan, asm, built), meshes


def _export_job(plan, asm, built, path):
    """Worker thread: STEP export with round-trip verification, then the interference/contact review."""
    from boostercad.export.step_export import export_booster, write_export_report
    from boostercad.validation.review import interference_review, status
    mode, res = export_booster(asm, built, path)
    if any(sev == "ERROR" for sev, _ in res): return mode, res, None, None
    findings = interference_review(plan, built)
    report = write_export_report(path, mode, res, engineering_status=status(findings),
                                 engineering_findings=[{"severity": f.severity, "message": f.text} for f in findings])
    return mode, res, findings, report


def _hook(et, ev, tb):
    msg = "".join(traceback.format_exception(et, ev, tb))
    try: (appdata.logs_dir() / "crash_log.txt").write_text(msg, encoding="utf-8")
    except Exception: pass
    log.critical(msg); print(msg)


def run():
    appdata.setup_logging(); sys.excepthook = _hook
    QtCore.QCoreApplication.setOrganizationName(appdata.ORG_NAME); QtCore.QCoreApplication.setApplicationName(appdata.APP_NAME)
    if sys.platform == "win32":     # own taskbar icon instead of python.exe's
        import ctypes
        try: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("BoosterCAD.Studio")
        except Exception: pass
    app = QtWidgets.QApplication(sys.argv); theme.apply(app); app.setWindowIcon(theme.app_icon())
    marker = appdata.base_dir() / "session.running"; crashed = marker.exists()   # left behind when the last session did not exit normally
    marker.write_text(str(time.time()), encoding="utf-8"); log.info("BoosterCAD Studio started (frozen=%s)", appdata.frozen())
    w = MainWindow(); w._title(); w.show(); QtCore.QTimer.singleShot(300, lambda: w.offer_recovery(crashed))
    code = app.exec(); marker.unlink(missing_ok=True); log.info("BoosterCAD Studio closed"); sys.exit(code)
