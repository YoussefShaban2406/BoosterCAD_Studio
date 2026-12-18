"""Writes the UI icon set (SVG) and the application icon (PNG + multi-size ICO). Run once after editing the drawings.
usage: python scripts/make_ui_assets.py"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "src" / "boostercad" / "ui" / "assets" / "icons"
LINE = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{d}</svg>'
LINE_ICONS = {   # toolbar line icons (own drawings)
    "new": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/><path d="M12 11v6M9 14h6"/>',
    "open": '<path d="M3 6h6l2 2h10v11H3z"/><path d="M3 11h18"/>',
    "save": '<path d="M5 3h11l3 3v15H5z"/><path d="M8 3v5h7V3"/><rect x="8" y="13" width="8" height="6"/>',
    "import": '<circle cx="10" cy="14" r="5"/><circle cx="10" cy="14" r="1.5"/><path d="M15 14h4M19 11v6"/><path d="M8 9V5h4v4"/><path d="M17 3v5M14.5 5.5L17 8l2.5-2.5"/>',
    "ports": '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
    "calculate": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8"/><path d="M8 12h.01M12 12h.01M16 12h.01M8 16h.01M12 16h.01M16 16h.01"/>',
    "options": '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
    "generate": '<path d="M12 2.5l8.5 4.8v9.4L12 21.5l-8.5-4.8V7.3z"/><path d="M12 21.5V12M20.5 7.3L12 12 3.5 7.3"/>',
    "regenerate": '<path d="M20 11a8 8 0 0 0-14.5-4.5L4 8"/><path d="M4 3.5V8h4.5"/><path d="M4 13a8 8 0 0 0 14.5 4.5L20 16"/><path d="M20 20.5V16h-4.5"/>',
    "drawings": '<rect x="3" y="3" width="18" height="18" rx="1"/><path d="M13 21v-5h8"/><path d="M6 13l4-6 4 6z"/>',
    "export": '<path d="M12 3v12"/><path d="M7 8l5-5 5 5"/><path d="M5 13v7h14v-7"/>',
    "components": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    "fit": '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    "iso": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/>',
    "front": '<rect x="5" y="5" width="14" height="14" rx="1"/><path d="M5 12h14"/>',
    "top": '<rect x="5" y="5" width="14" height="14" rx="1"/><circle cx="12" cy="12" r="3"/>',
    "side": '<rect x="7" y="5" width="10" height="14" rx="1"/><path d="M12 5v14"/>',
    "labels": '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.2"/>',
    "stop": '<rect x="6" y="6" width="12" height="12" rx="1.5"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    "chevron-down": '<path d="M6 9l6 6 6-6"/>',
    "chevron-up": '<path d="M6 15l6-6 6 6"/>',
}
SOLID = {   # options-dialog section icons, coloured like the reference picture
    "info": '<circle cx="12" cy="12" r="10" fill="#3d8bfd"/><rect x="11" y="10" width="2" height="7" rx="1" fill="#fff"/><circle cx="12" cy="7" r="1.3" fill="#fff"/>',
    "pump": ('<rect x="8" y="1.5" width="8" height="3" rx="1" fill="#3d8bfd"/><rect x="10.5" y="4" width="3" height="3" fill="#3d8bfd"/>'
             '<circle cx="12" cy="13" r="7.5" fill="#3d8bfd"/><circle cx="12" cy="13" r="3.4" fill="#1c2230"/><circle cx="12" cy="13" r="1.6" fill="#3d8bfd"/>'
             '<rect x="2" y="18.5" width="5" height="4" rx="1" fill="#3d8bfd"/><rect x="17" y="18.5" width="5" height="4" rx="1" fill="#3d8bfd"/>'),
    "drop": '<path d="M12 2.5C9 7 6 10.5 6 14.5a6 6 0 0 0 12 0C18 10.5 15 7 12 2.5z" fill="#3d8bfd"/>',
    "arrow-up": '<path d="M12 3l7 7h-4.5v11h-5V10H5z" fill="#22c55e"/>',
    "gear": ('<path fill="#9aa6b8" d="M10.3 2h3.4l.5 2.6a7.7 7.7 0 0 1 1.9.8l2.2-1.5 2.4 2.4-1.5 2.2c.35.6.6 1.2.8 1.9l2.6.5v3.4l-2.6.5a7.7 7.7 0 0 1-.8 1.9l1.5 2.2-2.4 2.4-2.2-1.5a7.7 7.7 0 0 1-1.9.8l-.5 2.6h-3.4l-.5-2.6a7.7 7.7 0 0 1-1.9-.8l-2.2 1.5-2.4-2.4 1.5-2.2a7.7 7.7 0 0 1-.8-1.9L2 13.7v-3.4l2.6-.5c.2-.7.45-1.3.8-1.9L3.9 5.7l2.4-2.4 2.2 1.5c.6-.35 1.2-.6 1.9-.8z"/>'
             '<circle cx="12" cy="12" r="3.6" fill="#1c2230"/>'),
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="#ffffff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
    "combo-arrow": '<path d="M6 9l6 6 6-6" fill="none" stroke="#d7dce5" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
    "combo-arrow-disabled": '<path d="M6 9l6 6 6-6" fill="none" stroke="#5b6372" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
}
APP_ICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
            '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f7df6"/><stop offset="1" stop-color="#1650b8"/></linearGradient></defs>'
            '<rect x="8" y="8" width="240" height="240" rx="48" fill="url(#g)"/>'
            '<rect x="40" y="150" width="176" height="22" rx="6" fill="#dbe7ff"/>'           # manifold
            '<rect x="66" y="96" width="18" height="56" fill="#dbe7ff"/><rect x="119" y="96" width="18" height="56" fill="#dbe7ff"/><rect x="172" y="96" width="18" height="56" fill="#dbe7ff"/>'
            '<circle cx="75" cy="88" r="22" fill="#ffffff"/><circle cx="128" cy="88" r="22" fill="#ffffff"/><circle cx="181" cy="88" r="22" fill="#ffffff"/>'
            '<circle cx="75" cy="88" r="8" fill="#1f63d6"/><circle cx="128" cy="88" r="8" fill="#1f63d6"/><circle cx="181" cy="88" r="8" fill="#1f63d6"/>'
            '<path d="M128 182v34" stroke="#22c55e" stroke-width="16" stroke-linecap="round"/><path d="M104 206l24 26 24-26" fill="#22c55e"/>'
            '</svg>')


def main():
    from PySide6 import QtWidgets, QtSvg, QtGui, QtCore
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    ICONS.mkdir(parents=True, exist_ok=True)
    for name, d in LINE_ICONS.items():
        (ICONS / f"{name}.svg").write_text(LINE.format(c="#d7dce5", d=d), encoding="utf-8")
    for name, d in SOLID.items():
        (ICONS / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{d}</svg>', encoding="utf-8")
    (ICONS / "app.svg").write_text(APP_ICON, encoding="utf-8")
    r = QtSvg.QSvgRenderer(QtCore.QByteArray(APP_ICON.encode()))
    pngs = []
    for s in (16, 24, 32, 48, 64, 128, 256):
        img = QtGui.QImage(s, s, QtGui.QImage.Format_ARGB32); img.fill(0)
        p = QtGui.QPainter(img); p.setRenderHint(QtGui.QPainter.Antialiasing); r.render(p); p.end()
        f = ICONS.parent / f"app_{s}.png"; img.save(str(f)); pngs.append(f)
    from PIL import Image
    big = Image.open(pngs[-1])
    out = ROOT / "packaging" / "boostercad.ico"
    big.save(out, sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    print("icons:", len(LINE_ICONS) + len(SOLID), "app icon:", out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
