# Part of Pixel Desktop Pet. Copyright (C) 2026 Pixel Desktop Pet contributors.
# Licensed GPL-3.0-only. Derived from Pixel Companion / Obsidian Prism; see NOTICE.
# Modified: 2026-12-22.
"""Build a square .ico from the Clawd sprite (no external deps, uses Qt)."""
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QSize, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter

app = QGuiApplication(sys.argv)
root = Path(__file__).resolve().parent.parent
src = QImage(str(root / "assets" / "main_clawd_idle_0.png"))
w, h = src.width(), src.height()
minx, miny, maxx, maxy = w, h, 0, 0
for y in range(h):
    for x in range(w):
        if src.pixelColor(x, y).alpha() > 40:
            minx, miny = min(minx, x), min(miny, y)
            maxx, maxy = max(maxx, x), max(maxy, y)
crop = src.copy(minx, miny, maxx - minx + 1, maxy - miny + 1)
size = 64
canvas = QImage(size, size, QImage.Format_ARGB32)
canvas.fill(Qt.transparent)
p = QPainter(canvas)
p.setRenderHint(QPainter.SmoothPixmapTransform, False)
target = QSize(size - 8, size - 8)
scaled = crop.scaled(target, Qt.KeepAspectRatio, Qt.FastTransformation)
p.drawImage((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
p.end()
ba = QByteArray()
buf = QBuffer(ba)
buf.open(QIODevice.WriteOnly)
canvas.save(buf, "PNG")
buf.close()
png = bytes(ba)
ico = bytearray()
ico += struct.pack("<HHH", 0, 1, 1)
ico += struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(png), 22)
ico += png
out = root / "build" / "icon.ico"
out.write_bytes(ico)
print("wrote", out, len(ico), "bytes")
