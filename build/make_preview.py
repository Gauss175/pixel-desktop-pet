"""Generate docs/preview.png: a clean row of all seven mascots (no screenshots).

Part of Pixel Desktop Pet (GPL-3.0-only). Run: python build/make_preview.py
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont
from PySide6.QtWidgets import QApplication

root = Path(__file__).resolve().parent.parent
assets = root / "assets"
app = QApplication.instance() or QApplication(sys.argv)

names = [
    ("Clawd", "main_clawd_idle_0.png"),
    ("Cat", "main_cat_idle_0.png"),
    ("Dragon", "main_dragon_idle_0.png"),
    ("Whale", "main_whale_idle_0.png"),
    ("Cowboy", "mini_cowboy_base.png"),
    ("Shades", "mini_shades_base.png"),
    ("Wizard", "mini_wizard_base.png"),
]
scale = 3
cell_w, gap = 150, 10
height = 240
width = gap + len(names) * (cell_w + gap)
img = QImage(width, height, QImage.Format_ARGB32)
img.fill(QColor("#f5f6fa"))
p = QPainter(img)
p.setRenderHint(QPainter.SmoothPixmapTransform, False)
p.setFont(QFont("Segoe UI", 14))
for i, (label, fn) in enumerate(names):
    pm = QImage(str(assets / fn))
    if pm.isNull():
        continue
    w, h = pm.width() * scale, pm.height() * scale
    x = gap + i * (cell_w + gap) + (cell_w - w) // 2
    y = height - 50 - h
    p.drawImage(QRectF(x, y, w, h), pm)
    p.setPen(QColor("#333333"))
    p.drawText(QRectF(gap + i * (cell_w + gap), height - 42, cell_w, 30), Qt.AlignCenter, label)
p.end()
out = root / "docs" / "preview.png"
out.parent.mkdir(exist_ok=True)
img.save(str(out))
print("wrote", out, out.stat().st_size, "bytes", img.width(), "x", img.height())
