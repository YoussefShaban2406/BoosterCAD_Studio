"""Booster Options window: Small (threaded) and Large (flanged) booster sections, additional accessories.

The section that does not apply to the identified pump connections is disabled and collapsed. Which section
applies is decided per side with the planner's own rule (threaded train vs flanged train), and every item
is greyed out when the manufacturer does not make it at the port size.
"""
from __future__ import annotations
from dataclasses import replace
from pathlib import Path
from PySide6 import QtWidgets, QtCore, QtGui
from boostercad.assembly.options import BoosterOptions, RHS_STANDARD_SIZES
from boostercad.core import config
from boostercad.ui import theme

SCREEN_CODES = ("AUTO", "50", "49", "43", "44", "45", "46", "47", "48", "50-D", "49-D", "43-D", "44-D", "45-D", "46-D", "47-D", "48-D",
                "50-H", "49-H", "43-H", "44-H", "45-H", "46-H", "47-H", "48-H", "70", "69", "63")
BUTTERFLY_LABELS = {"lever": "lever", "gear": "gear box with handwheel (039G)", "disc": "disc only", "normal": "bare shaft"}
NRV_LABELS = {"auto": "auto: SOCLA 402B/402, KSB BOA-RVK below DN40", "socla": "SOCLA 402B/402 double check (DN40-DN400)",
              "ksb": "KSB BOA-RVK wafer lift check (DN15-DN200)"}
ISO_LABELS = {"auto": "auto: GF 039 butterfly from DN50 on large boosters, ball valve otherwise", "butterfly": "GF 039 butterfly valve",
              "ball": "flanged ball valve (L&T / Genebre)"}


def _sizes():
    """Manufacturer size ranges, read from the component modules (nothing typed here)."""
    from boostercad.core import fitting_data as FD
    from boostercad.components import strainer_192, syveco_1504, honeywell_check, socla_check, ksb_boa_rvk, tvn_v651, flanged_ball
    from boostercad.components.ball_detail import DJV_2B
    out = {"dacom": sorted(int(k) for k in DJV_2B), "y192": strainer_192.supported_sizes(), "syveco": syveco_1504.supported_sizes(),
           "honeywell": sorted(honeywell_check.DIMENSIONS), "socla": socla_check.supported_sizes(), "ksb": ksb_boa_rvk.supported_sizes(),
           "tvn": tvn_v651.supported_sizes(), "ball_flanged": flanged_ball.supported_sizes(),
           "gf039": [dn for dn in range(15, 1001) if FD.ftf_available("K1", dn) and dn >= 50]}
    return out


def _range(v):
    return f"DN{min(v)}\u2013DN{max(v)}" if v else "-"


class Card(QtWidgets.QFrame):
    """Collapsible section card with an icon, a title, a subtitle and a chevron."""
    def __init__(self, icon, title, subtitle="", accent=True, parent=None):
        super().__init__(parent); self.setObjectName("card")
        lay = QtWidgets.QVBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        self.header = QtWidgets.QFrame(); self.header.setObjectName("cardHeader"); self.header.setProperty("accent", accent)
        self.header.setCursor(QtCore.Qt.PointingHandCursor)
        h = QtWidgets.QHBoxLayout(self.header); h.setContentsMargins(16, 12, 16, 12); h.setSpacing(14)
        ic = QtWidgets.QLabel(); ic.setPixmap(theme.icon(icon).pixmap(44 if subtitle else 34, 44 if subtitle else 34)); h.addWidget(ic)
        tl = QtWidgets.QVBoxLayout(); tl.setSpacing(2)
        self.title = QtWidgets.QLabel(title); self.title.setObjectName("cardTitle"); tl.addWidget(self.title)
        if subtitle:
            self.subtitle = QtWidgets.QLabel(subtitle); self.subtitle.setObjectName("cardSubtitle"); tl.addWidget(self.subtitle)
        h.addLayout(tl, 1)
        self.chev = QtWidgets.QToolButton(); self.chev.setAutoRaise(True); self.chev.setIconSize(QtCore.QSize(22, 22)); self.chev.clicked.connect(self.toggle)
        h.addWidget(self.chev)
        self.body = QtWidgets.QWidget(); self.body.setObjectName("cardBody")
        lay.addWidget(self.header); lay.addWidget(self.body)
        self.header.mousePressEvent = lambda e: self.toggle()
        self.set_open(True)

    def toggle(self): self.set_open(not self.body.isVisible())

    def set_open(self, on):
        self.body.setVisible(on); self.chev.setIcon(theme.icon("chevron-up" if on else "chevron-down"))


class OptionsDialog(QtWidgets.QDialog):
    """Choices only: every size is selected automatically from the verified tables.

    context = {"suction": {"train": "threaded"|"flanged", "dn": int}, "delivery": {...}} from the identified pump,
    or None before the ports are identified (then both sections stay editable)."""

    def __init__(self, opts: BoosterOptions, summary="", parent=None, context=None):
        super().__init__(parent)
        self.setWindowTitle("Booster Options - choose what goes into the booster"); self.setWindowIcon(theme.app_icon())
        self.resize(1000, 980); self.o = opts; self.ctx = context or {}; self.sz = _sizes()
        lay = QtWidgets.QVBoxLayout(self); lay.setContentsMargins(14, 14, 14, 14); lay.setSpacing(12)
        tabs = QtWidgets.QTabWidget(); lay.addWidget(tabs, 1)
        tabs.addTab(self._valves_tab(opts, summary), "Valves && joints")
        tabs.addTab(self._manifold_tab(opts), "Manifolds && vessel")
        tabs.addTab(self._frame_tab(opts), "Frame")
        tabs.addTab(self._data_tab(opts), "Data")
        bb = QtWidgets.QHBoxLayout(); bb.addStretch(1)
        ok = QtWidgets.QPushButton("OK"); ok.setObjectName("primary"); ok.setDefault(True); ok.setMinimumWidth(120); ok.clicked.connect(self.accept)
        ca = QtWidgets.QPushButton("Cancel"); ca.setMinimumWidth(120); ca.clicked.connect(self.reject)
        bb.addWidget(ok); bb.addWidget(ca); lay.addLayout(bb)
        self._apply_context()

    # ---------- Valves & joints ----------
    def _valves_tab(self, o, summary):
        page = QtWidgets.QWidget(); outer = QtWidgets.QVBoxLayout(page); outer.setContentsMargins(0, 0, 0, 0)
        scroll = QtWidgets.QScrollArea(); scroll.setWidgetResizable(True); scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff); outer.addWidget(scroll)
        inner = QtWidgets.QWidget(); v = QtWidgets.QVBoxLayout(inner); v.setContentsMargins(14, 14, 14, 14); v.setSpacing(16); scroll.setWidget(inner)
        banner = QtWidgets.QFrame(); banner.setObjectName("banner"); bl = QtWidgets.QHBoxLayout(banner); bl.setContentsMargins(16, 12, 16, 12); bl.setSpacing(14)
        ic = QtWidgets.QLabel(); ic.setPixmap(theme.icon("info").pixmap(34, 34)); bl.addWidget(ic)
        bl.addWidget(QtWidgets.QLabel("Configuration based on imported pump type:"))
        self.banner_value = QtWidgets.QLabel(); self.banner_value.setObjectName("bannerValue"); bl.addWidget(self.banner_value); bl.addStretch(1)
        v.addWidget(banner)
        if summary:
            s = QtWidgets.QLabel(summary); s.setObjectName("hint"); s.setWordWrap(True); v.addWidget(s)
        sz = self.sz
        # Small booster: threaded train
        self.small = Card("pump", "Small Booster Options", f"THREADED  •  DN{min(sz['dacom'])}–DN{config.SMALL_CONFIG_MAX_DN}")
        sv = QtWidgets.QHBoxLayout(self.small.body); sv.setContentsMargins(24, 16, 24, 18); sv.setSpacing(24)
        a, b = self._column("drop", "Suction"), self._column("arrow-up", "Delivery")
        ball = f"DACOM DJV-2B threaded ball valve, {_range(sz['dacom'])}"
        y192 = f"192 brass Y-strainer, female ISO 228, {_range(sz['y192'])}"
        syv = f"SYVECO 1504 EPDM threaded rubber joint, Rc female, PN16, {_range(sz['syveco'])} (HECO R.207 nipple each side)"
        self.s_iso = self._chk(a, "Isolation Valve – Ball", o.small_suction_isolation_valve, ball)
        self.s_str = self._chk(a, "Y-Strainer – 192 Brass", o.small_suction_strainer, y192)
        self.s_fs = self._chk(a, "Flexible Joint", o.small_flex_suction, syv)
        self.s_div = self._chk(b, "Isolation Valve – Ball", o.small_delivery_isolation_valve, ball)
        self.s_nrv = self._chk(b, "Non-Return Valve – Honeywell Brass PN16", o.delivery_nrv_small, f"Honeywell brass check valve PN16, {_range(sz['honeywell'])}")
        self.s_fd = self._chk(b, "Flexible Joint", o.small_flex_delivery, syv)
        self._columns(sv, a, b); v.addWidget(self.small)
        # Large booster: flanged train
        self.large = Card("pump", "Large Booster Options", f"FLANGED  •  {_range(sorted(set(sz['ball_flanged']) | set(sz['gf039'])))}")
        lv = QtWidgets.QVBoxLayout(self.large.body); lv.setContentsMargins(24, 16, 24, 18); lv.setSpacing(14)
        cols = QtWidgets.QHBoxLayout(); cols.setSpacing(24)
        a, b = self._column("drop", "Suction"), self._column("arrow-up", "Delivery")
        iso = f"GF 039 wafer butterfly {_range(sz['gf039'])} or flanged ball valve (L&T / Genebre) {_range(sz['ball_flanged'])} - see 'Isolation valve type'"
        tvn = f"TVN V651 EPDM rubber joint, rotary flanges, {_range(sz['tvn'])}"
        self.l_iso = self._chk(a, "Isolation Valve – Butterfly / Ball", o.suction_isolation_valve, iso)
        self.l_str = self._chk(a, "Y-Strainer – ZETKAMA Fig.821", o.suction_strainer, "ZETKAMA Fig.821 flanged Y-strainer - material/pressure and screen below")
        self.l_fs = self._chk(a, "Flexible Joint – TVN V651", o.flex_suction, tvn)
        self.l_div = self._chk(b, "Isolation Valve – Butterfly / Ball", o.delivery_isolation_valve, iso)
        self.l_nrv = self._chk(b, "Non-Return Valve – SOCLA / KSB", o.delivery_nrv,
                               f"SOCLA 402B/402 double check {_range(sz['socla'])} or KSB BOA-RVK wafer lift check {_range(sz['ksb'])} - see 'Non-return valve type'")
        self.l_fd = self._chk(b, "Flexible Joint – TVN V651", o.flex_delivery, tvn)
        self._columns(cols, a, b); lv.addLayout(cols)
        f = QtWidgets.QFormLayout(); f.setHorizontalSpacing(18); f.setVerticalSpacing(10); f.setLabelAlignment(QtCore.Qt.AlignLeft)
        self.iso = self._combo(ISO_LABELS, o.isolation_valve_type); f.addRow("Isolation valve type", self.iso)
        self.nrvt = self._combo(NRV_LABELS, o.nrv_type if o.nrv_type in NRV_LABELS else "auto"); f.addRow("Non-return valve type", self.nrvt)
        self.strainer_variant = QtWidgets.QComboBox(); self.strainer_variant.addItems(["A-PN6", "A-PN16", "C-PN16", "C-PN25", "F-PN40", "I-PN40"])
        self.strainer_variant.setCurrentText(o.strainer_variant); f.addRow("ZETKAMA Fig.821 material / pressure", self.strainer_variant)
        self.strainer_screen = QtWidgets.QComboBox(); self.strainer_screen.addItems(SCREEN_CODES); self.strainer_screen.setCurrentText(o.strainer_screen_code)
        f.addRow("ZETKAMA screen", self.strainer_screen)
        lv.addLayout(f); v.addWidget(self.large)
        # Additional accessories
        self.acc = Card("gear", "Additional Accessories", accent=False)
        af = QtWidgets.QFormLayout(self.acc.body); af.setContentsMargins(24, 16, 24, 18); af.setHorizontalSpacing(18); af.setVerticalSpacing(12)
        self.c_gk = QtWidgets.QCheckBox("EN 1514-1 gaskets in flange-to-flange joints"); self.c_gk.setChecked(o.gaskets); af.addRow(self.c_gk)
        self.bmodel = QtWidgets.QComboBox(); self.bmodel.addItem("gf039 = GF coordination DRAFT", "gf039"); af.addRow("Butterfly valve model", self.bmodel)
        self.cfg = self._combo({k: BUTTERFLY_LABELS[k] for k in config.ALLOWED_BUTTERFLY}, o.butterfly_config); af.addRow("Butterfly valve option", self.cfg)
        self.angle = QtWidgets.QDoubleSpinBox(); self.angle.setRange(0, 90); self.angle.setDecimals(2); self.angle.setSuffix(" deg"); self.angle.setValue(o.valve_angle_deg)
        af.addRow("Disc angle (0 closed - 90 open)", self.angle)
        self.rec = QtWidgets.QLineEdit(o.valve_record or ""); pick = QtWidgets.QPushButton("Browse..."); pick.clicked.connect(self._pick_record)
        row = QtWidgets.QHBoxLayout(); row.addWidget(self.rec, 1); row.addWidget(pick); af.addRow("Manufacturer valve record", row)
        v.addWidget(self.acc); v.addStretch(1)
        for w in (self.l_str, self.l_nrv, self.nrvt, self.strainer_variant, self.cfg):
            (w.toggled if isinstance(w, QtWidgets.QCheckBox) else w.currentIndexChanged).connect(self._refresh)
        return page

    def _column(self, icon, title):
        w = QtWidgets.QWidget(); l = QtWidgets.QVBoxLayout(w); l.setContentsMargins(0, 0, 0, 0); l.setSpacing(14)
        h = QtWidgets.QHBoxLayout(); h.setSpacing(10); ic = QtWidgets.QLabel(); ic.setPixmap(theme.icon(icon).pixmap(26, 26)); h.addWidget(ic)
        t = QtWidgets.QLabel(title); t.setObjectName("columnTitle"); h.addWidget(t); h.addStretch(1); l.addLayout(h)
        w.lay = l; return w

    def _columns(self, row, a, b):
        a.lay.addStretch(1); b.lay.addStretch(1)
        line = QtWidgets.QFrame(); line.setObjectName("vline"); line.setFrameShape(QtWidgets.QFrame.VLine)
        row.addWidget(a, 1); row.addWidget(line); row.addWidget(b, 1)

    def _chk(self, col, text, val, product=""):
        c = QtWidgets.QCheckBox(text); c.setChecked(bool(val)); c.base_text = text; c.product = product; col.lay.addWidget(c); return c

    def _combo(self, labels, current):
        c = QtWidgets.QComboBox()
        for k, t in labels.items(): c.addItem(t, k)
        c.setCurrentIndex(max(c.findData(current), 0)); return c

    # ---------- other tabs (unchanged choices) ----------
    def _form_page(self):
        w = QtWidgets.QWidget(); f = QtWidgets.QFormLayout(w); f.setContentsMargins(18, 18, 18, 18); f.setHorizontalSpacing(18); f.setVerticalSpacing(12)
        return w, f

    def _manifold_tab(self, o):
        from boostercad.core import fitting_data
        w, f = self._form_page()
        self.c_hc = QtWidgets.QCheckBox("Slip-on connection flange at the inlet/outlet end of each manifold"); self.c_hc.setChecked(o.header_connection_flange); f.addRow(self.c_hc)
        self.c_hb = QtWidgets.QCheckBox("Gasketed blind-flange closure at the far end of each manifold"); self.c_hb.setChecked(o.header_blind_flange); f.addRow(self.c_hb)
        self.c_dr = QtWidgets.QCheckBox("Drain ball valve under each manifold"); self.c_dr.setChecked(o.drain_valves); f.addRow(self.c_dr)
        self.ves = QtWidgets.QComboBox(); self.ves.addItems([str(i) for i in [0] + fitting_data.vessel_sizes()]); self.ves.setCurrentText(str(o.vessel_litres))
        f.addRow("Delivery vessel (L): GWS 2/3/4/6/8/12/18/24/35; other sizes legacy; 0 = none", self.ves)
        def sp(label, val):
            s = QtWidgets.QDoubleSpinBox(); s.setRange(0, 100000); s.setDecimals(0); s.setSuffix(" mm"); s.setValue(val); f.addRow(label, s); return s
        self.gap = sp("Gap between pump envelopes (design choice)", o.pump_gap_mm); self.stub = sp("Free pipe between last flange and manifold (design choice)", o.branch_stub_mm)
        self.spool = sp("Spool between delivery valves (design choice)", o.delivery_spool_mm); self.over = sp("Manifold overhang beyond first/last branch (design choice)", o.header_overhang_mm)
        return w

    def _frame_tab(self, o):
        w, f = self._form_page()
        self.c_ch = QtWidgets.QCheckBox("Folded steel base under the pumps"); self.c_ch.setChecked(o.chassis); f.addRow(self.c_ch)
        self.c_panel = QtWidgets.QCheckBox("Mock control panel and stand (600 x 400 x 200 mm)"); self.c_panel.setChecked(o.mock_panel); f.addRow(self.c_panel)
        self.rhs = QtWidgets.QComboBox(); [self.rhs.addItem(f"{a:g} mm fold depth / {c:g} mm sheet (DRAFT)", (a, b, c)) for a, b, c in RHS_STANDARD_SIZES]
        self.rhs.setCurrentIndex(next((k for k, x in enumerate(RHS_STANDARD_SIZES) if x == tuple(o.chassis_rhs)), 1)); f.addRow("Folded base dimensions", self.rhs)
        n = QtWidgets.QLabel("The chassis is geometric only - NO structural/load verification."); n.setObjectName("hint"); f.addRow(n)
        return w

    def _data_tab(self, o):
        from boostercad.core.datastatus import load_components
        w, f = self._form_page()
        recs = list(load_components()["bolts"].values())
        def bolt_combo(value):
            cb = QtWidgets.QComboBox(); cb.addItem("Automatic (verified match / provisional DRAFT candidate)", None)
            for r in recs: cb.addItem(r["thread"], r["thread"])
            cb.setCurrentIndex(max(cb.findData(value), 0)); return cb
        # Old projects stored one global override; apply it to both ports when no per-port choice exists.
        self.s_bolt_ov = bolt_combo(o.suction_bolt_thread_override or o.bolt_thread_override)
        self.d_bolt_ov = bolt_combo(o.delivery_bolt_thread_override or o.bolt_thread_override)
        f.addRow("Suction flange bolt thread", self.s_bolt_ov); f.addRow("Delivery flange bolt thread", self.d_bolt_ov)
        h = QtWidgets.QLabel("Automatic mode never stops booster generation for an unknown hole size. It uses verified matches where possible, otherwise a clearly "
                             "labelled DRAFT geometric candidate; if no safe candidate exists, the flange is generated without fasteners. Confirm all DRAFT bolting "
                             "against the pump manufacturer's drawing."); h.setWordWrap(True); h.setObjectName("hint"); f.addRow(h)
        self.c_draft = QtWidgets.QCheckBox("Allow unverified engineering data (DRAFT; not for fabrication)"); self.c_draft.setChecked(o.allow_unverified); f.addRow(self.c_draft)
        return w

    # ---------- behaviour ----------
    def _side_train(self, side):
        return (self.ctx.get(side) or {}).get("train")

    def _apply_context(self):
        s_tr, d_tr = self._side_train("suction"), self._side_train("delivery")
        if not s_tr:
            self.banner_value.setText("No pump identified yet - both sections editable")
            small_s = small_d = large_s = large_d = True
        else:
            small_s, small_d = s_tr == "threaded", d_tr == "threaded"
            large_s, large_d = not small_s, not small_d
            if small_s and small_d: self.banner_value.setText("Small Booster (Threaded)")
            elif large_s and large_d: self.banner_value.setText("Large Booster (Flanged)")
            else: self.banner_value.setText(f"Mixed: {s_tr} suction, {d_tr} delivery")
        self._enabled = {"small_s": small_s, "small_d": small_d, "large_s": large_s, "large_d": large_d}
        self.small.set_open(small_s or small_d); self.large.set_open(large_s or large_d)
        self.small.body.setEnabled(small_s or small_d); self.large.body.setEnabled(large_s or large_d)
        self._refresh()

    def _avail(self, key, side):
        """(available, reason) for one item at this side's port DN."""
        dn = (self.ctx.get(side) or {}).get("dn")
        if dn is None: return True, ""
        sizes = {"s_iso": "dacom", "s_div": "dacom", "s_str": "y192", "s_fs": "syveco", "s_fd": "syveco", "s_nrv": "honeywell",
                 "l_fs": "tvn", "l_fd": "tvn"}.get(key)
        if key == "l_str":
            from boostercad.core import fitting_data as FD
            ok = dn in FD.strainer_sizes(self.strainer_variant.currentText())
            return ok, "" if ok else f"ZETKAMA Fig.821 {self.strainer_variant.currentText()} is not made in DN{dn}"
        if key == "l_nrv":
            t = self.nrvt.currentData()
            ok = (dn in self.sz["socla"] or dn in self.sz["ksb"]) if t == "auto" else dn in self.sz[t]
            return ok, "" if ok else f"no {'SOCLA or KSB' if t == 'auto' else NRV_LABELS[t].split(' (')[0]} check valve is made in DN{dn}"
        if sizes is None: return True, ""
        ok = dn in self.sz[sizes]
        return ok, "" if ok else f"not made in DN{dn} (manufacturer range {_range(self.sz[sizes])})"

    def _refresh(self, *_):
        e = getattr(self, "_enabled", {"small_s": True, "small_d": True, "large_s": True, "large_d": True})
        groups = (("small_s", "suction", ("s_iso", "s_str", "s_fs")), ("small_d", "delivery", ("s_div", "s_nrv", "s_fd")),
                  ("large_s", "suction", ("l_iso", "l_str", "l_fs")), ("large_d", "delivery", ("l_div", "l_nrv", "l_fd")))
        for gk, side, keys in groups:
            for k in keys:
                w = getattr(self, k); ok, why = self._avail(k, side)
                w.setEnabled(e[gk] and ok)
                w.setToolTip(w.product + ("" if e[gk] and ok else "\n" + (why if e[gk] else "Not used: this pump connection gets the other branch train.")))
                dn = (self.ctx.get(side) or {}).get("dn")
                w.setText(w.base_text + (f"  (not made in DN{dn})" if (e[gk] and not ok) else ""))
        strainer = self.l_str.isEnabled() and self.l_str.isChecked()
        self.strainer_variant.setEnabled(e["large_s"]); self.strainer_screen.setEnabled(strainer)
        self.nrvt.setEnabled(e["large_d"] and self.l_nrv.isChecked())
        self.iso.setEnabled(e["large_s"] or e["large_d"])
        self.angle.setEnabled(self.cfg.currentData() in ("lever", "gear", "disc", "normal"))

    def _pick_record(self):
        p, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Valve record", "", "JSON (*.json)")
        if p: self.rec.setText(p)

    def result_options(self) -> BoosterOptions:
        variant = self.strainer_variant.currentText()
        # an item that is greyed out because the product does not exist at this DN is saved as OFF
        on = lambda w: w.isChecked() and (w.isEnabled() or not self.ctx)
        return replace(self.o,
            small_suction_isolation_valve=self.s_iso.isChecked(), small_suction_strainer=on(self.s_str), small_flex_suction=on(self.s_fs),
            small_delivery_isolation_valve=self.s_div.isChecked(), delivery_nrv_small=on(self.s_nrv), small_flex_delivery=on(self.s_fd),
            suction_isolation_valve=self.l_iso.isChecked(), delivery_isolation_valve=self.l_div.isChecked(),
            suction_strainer=on(self.l_str), delivery_nrv=on(self.l_nrv), flex_suction=on(self.l_fs), flex_delivery=on(self.l_fd),
            isolation_valve_type=self.iso.currentData(), nrv_type=self.nrvt.currentData(),
            strainer_model="zetkama_821", strainer_variant=variant, strainer_pressure_class=variant.split("-")[-1],
            strainer_screen_code=self.strainer_screen.currentText(), gaskets=self.c_gk.isChecked(),
            butterfly_model=self.bmodel.currentData(), butterfly_config=self.cfg.currentData(), valve_angle_deg=self.angle.value(),
            valve_record=self.rec.text().strip() or None, allow_unverified=self.c_draft.isChecked(),
            bolt_thread_override=None, suction_bolt_thread_override=self.s_bolt_ov.currentData(), delivery_bolt_thread_override=self.d_bolt_ov.currentData(),
            header_connection_flange=self.c_hc.isChecked(), header_blind_flange=self.c_hb.isChecked(), drain_valves=self.c_dr.isChecked(),
            vessel_litres=int(self.ves.currentText()), chassis=self.c_ch.isChecked(), mock_panel=self.c_panel.isChecked(),
            chassis_rhs=tuple(self.rhs.currentData()), pump_gap_mm=self.gap.value(), branch_stub_mm=self.stub.value(),
            delivery_spool_mm=self.spool.value(), header_overhang_mm=self.over.value())
