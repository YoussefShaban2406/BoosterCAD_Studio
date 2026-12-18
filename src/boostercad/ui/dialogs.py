"""Component Library dialog. A dimension field left at 0 means 'not entered' - the program never fills it in."""
from __future__ import annotations
from pathlib import Path
from PySide6 import QtWidgets, QtCore


# The Booster Options window lives in ui/options_dialog.py (Small / Large booster sections, 2026-12-12).


class ComponentDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent); self.setWindowTitle("Component Library - export parts as STEP"); self.resize(760, 620)
        from boostercad.components.catalog import catalogue
        self.items = catalogue()
        self.pw = {}
        lay = QtWidgets.QVBoxLayout(self); form = QtWidgets.QFormLayout(); lay.addLayout(form)
        self.cb = QtWidgets.QComboBox()
        for it in self.items: self.cb.addItem(f"[{it.status}] {it.title}  -  {it.standard}", it.key)
        self.cb.currentIndexChanged.connect(self._load); form.addRow("Component", self.cb)
        self.note = QtWidgets.QLabel(); self.note.setWordWrap(True); form.addRow(self.note)
        self.sizes = QtWidgets.QListWidget(); self.sizes.setSelectionMode(QtWidgets.QAbstractItemView.MultiSelection); self.sizes.setMaximumHeight(150)
        allb = QtWidgets.QPushButton("Select all sizes"); allb.clicked.connect(self.sizes.selectAll)
        noneb = QtWidgets.QPushButton("Clear"); noneb.clicked.connect(self.sizes.clearSelection)
        row = QtWidgets.QHBoxLayout(); row.addWidget(self.sizes, 1); col = QtWidgets.QVBoxLayout(); col.addWidget(allb); col.addWidget(noneb); col.addStretch(1); row.addLayout(col)
        form.addRow("Sizes", row)
        self.pbox = QtWidgets.QFormLayout(); lay.addLayout(self.pbox)
        self.out = QtWidgets.QLineEdit(str(Path.home() / "BoosterCAD_Parts")); b = QtWidgets.QPushButton("Browse..."); b.clicked.connect(self._browse)
        r = QtWidgets.QHBoxLayout(); r.addWidget(self.out); r.addWidget(b); form.addRow("Output folder", r)
        self.ext = QtWidgets.QComboBox(); self.ext.addItems(["stp", "step"]); form.addRow("Extension", self.ext)
        self.draft = QtWidgets.QCheckBox("Allow DRAFT items (unverified - NOT FOR FABRICATION)"); form.addRow(self.draft)
        self.log = QtWidgets.QPlainTextEdit(); self.log.setReadOnly(True); lay.addWidget(self.log)
        go = QtWidgets.QPushButton("Export selected sizes"); go.clicked.connect(self._export); lay.addWidget(go); self._load()

    def _browse(self):
        d = QtWidgets.QFileDialog.getExistingDirectory(self, "Output folder", self.out.text())
        if d: self.out.setText(d)

    def _item(self): return self.items[self.cb.currentIndex()]

    def _load(self):
        it = self._item(); self.note.setText(it.note or ""); self.sizes.clear()
        for s in it.sizes:
            li = QtWidgets.QListWidgetItem(f"{it.size_label}{s}"); li.setData(QtCore.Qt.UserRole, s); self.sizes.addItem(li)
        while self.pbox.rowCount(): self.pbox.removeRow(0)
        self.pw = {}
        for p in it.params:
            if p.kind == "choice":
                w = QtWidgets.QComboBox(); w.addItems([str(c) for c in p.choices]); w.setCurrentText(str(p.default or p.choices[0]))
            elif p.kind == "file":
                w = QtWidgets.QLineEdit(); w.setPlaceholderText("path to the filled-in record .json")
            else:
                w = QtWidgets.QDoubleSpinBox(); w.setRange(0, 100000); w.setSuffix(f" {p.unit}"); w.setSpecialValueText("enter value"); w.setValue(float(p.default or 0))
            self.pw[p.key] = w; self.pbox.addRow(p.label + (" *" if p.required else ""), w)
        if it.key == "y_strainer":
            self.pw["variant"].currentTextChanged.connect(self._refresh_y_strainer_choices)
            self.sizes.itemSelectionChanged.connect(self._refresh_y_strainer_choices)
            self._refresh_y_strainer_choices()

    def _refresh_y_strainer_choices(self, *_):
        """Keep Fig.821 sizes and screen codes inside the selected manufacturer's range."""
        if not hasattr(self, "pw") or "variant" not in self.pw: return
        from boostercad.core import fitting_data as FD
        variant = self.pw["variant"].currentText()
        try: valid_sizes = FD.strainer_sizes(variant)
        except Exception: valid_sizes = []
        current = {int(x.data(QtCore.Qt.UserRole)) for x in self.sizes.selectedItems()}
        self.sizes.blockSignals(True); self.sizes.clear()
        for dn in valid_sizes:
            li = QtWidgets.QListWidgetItem(f"DN{dn}"); li.setData(QtCore.Qt.UserRole, dn)
            if dn in current: li.setSelected(True)
            self.sizes.addItem(li)
        self.sizes.blockSignals(False)
        if "screen_code" in self.pw:
            chosen = sorted(current) if current else []
            if chosen:
                code_sets = [set(FD.strainer_screen_codes(variant, dn)) for dn in chosen if dn in valid_sizes]
                allowed = set.intersection(*code_sets) if code_sets else {"AUTO"}
            else:
                allowed = set(FD.strainer_screen_codes(variant))
            allowed.add("AUTO")
            old = self.pw["screen_code"].currentText()
            values = [x for x in ("AUTO", "50", "49", "43", "44", "45", "46", "47", "48", "50-D", "49-D", "43-D", "44-D", "45-D", "46-D", "47-D", "48-D", "50-H", "49-H", "43-H", "44-H", "45-H", "46-H", "47-H", "48-H", "70", "69", "63") if x in allowed]
            self.pw["screen_code"].blockSignals(True); self.pw["screen_code"].clear(); self.pw["screen_code"].addItems(values)
            self.pw["screen_code"].setCurrentText(old if old in values else "AUTO")
            self.pw["screen_code"].blockSignals(False)

    def _values(self):
        v = {}
        for k, w in self.pw.items():
            v[k] = w.currentText() if isinstance(w, QtWidgets.QComboBox) else (w.text() if isinstance(w, QtWidgets.QLineEdit) else w.value())
        return v

    def _export(self):
        from boostercad.export.component_export import export_batch
        it = self._item(); sizes = [i.data(QtCore.Qt.UserRole) for i in self.sizes.selectedItems()]
        if not sizes: self.log.appendPlainText("Select at least one size."); return
        self.log.appendPlainText(f"Exporting {it.title} ...")
        try:
            ok, errs = export_batch(it, sizes, self._values(), self.out.text(), self.draft.isChecked(), self.ext.currentText())
        except Exception as e:
            self.log.appendPlainText(f"ERROR: {e}"); return
        for _, m in ok: self.log.appendPlainText("OK    " + m)
        for e in errs: self.log.appendPlainText("ERROR " + e)
        if ok: self.log.appendPlainText(f"Saved in {self.out.text()}")
