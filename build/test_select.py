# Part of Pixel Desktop Pet. Copyright (C) 2026 Pixel Desktop Pet contributors.
# Licensed GPL-3.0-only. Derived from Pixel Companion / Obsidian Prism; see NOTICE.
# Modified: 2026-12-22.
"""Offscreen check of click-vs-drag selection behaviour."""
import os, time, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pet
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QRect, QPoint, Qt
from PySide6.QtTest import QTest

app = QApplication([])
stage = pet.Stage(app, sim=True, screens=[QRect(0, 0, 1600, 900)])
stage.setGeometry(0, 0, 1600, 900)
stage.show()

def reset(world, pets, now):
    world.pets = list(pets)
    for p in pets:
        p.dragging = False
        p.stacked_on = None
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.knock_cd = -10.0
        p.squash = 0.0
        p.squash_v = 0.0
        p.drag_travel = 0.0
        p.drag_start_t = -10.0
    stage.press_pet = None
    stage.press_pos = None
    stage.drag_pet = None

world = stage.world
now = time.monotonic()
a, b, r = world.pets[0], world.pets[1], world.pets[2]
reset(world, [a, b, r], now)
a.x, a.y = 500.0, 900.0
b.x, b.y = 700.0, 900.0
r.x, r.y = 700.0, b.top
r.stacked_on = b
r.rel_x = 0.0

def gpos(p, dx=0.0, dy=0.0):
    return QPoint(int(round(p.x + dx - stage.origin.x())), int(round((p.top + p.y) / 2 - stage.origin.y())))

# 1) plain click on a pet = petting, no pickup, no collision
bumps = world.stats["bumps"]; knocks = world.stats["knocks"]
QTest.mouseClick(stage, Qt.LeftButton, Qt.NoModifier, gpos(a))
print("after click:", a.state, "dragging:", a.dragging, "press:", stage.press_pet)
assert a.state in ("pet", "happy") and not a.dragging
assert world.stats["bumps"] == bumps and world.stats["knocks"] == knocks

# 2) press on pet a, tiny 2px jitter, release -> still a tap, pet not moved
px = gpos(a)
QTest.mousePress(stage, Qt.LeftButton, Qt.NoModifier, px)
QTest.mouseMove(stage, px + QPoint(2, 1))
QTest.mouseRelease(stage, Qt.LeftButton, Qt.NoModifier, px + QPoint(2, 1))
print("after jitter:", a.state, "dragging:", a.dragging, "x:", a.x)
assert a.state in ("pet", "happy") and not a.dragging and abs(a.x - 500.0) < 0.01
assert world.stats["knocks"] == knocks

# 3) press then small move past 6px begins a real drag, slow drag does not knock
QTest.mousePress(stage, Qt.LeftButton, Qt.NoModifier, px)
QTest.mouseMove(stage, px + QPoint(30, 0))
print("drag begins:", stage.drag_pet is a, "dragging:", a.dragging)
assert stage.drag_pet is a and a.dragging
QTest.mouseMove(stage, px + QPoint(60, 0))
QTest.mouseMove(stage, px + QPoint(90, 0))
print("after slow move:", "knocks:", world.stats["knocks"], "travel:", round(a.drag_travel, 1))
assert world.stats["knocks"] == knocks, world.stats
QTest.mouseRelease(stage, Qt.LeftButton, Qt.NoModifier, px + QPoint(90, 0))

# 4) real fast slam: drag a onto b quickly in one jump -> b dizzy
reset(world, [a, b, r], time.monotonic())
a.x, a.y = 500.0, 900.0
b.x, b.y = 700.0, 900.0
r.x, r.y = 700.0, b.top
r.stacked_on = b
r.rel_x = 0.0
knocks = world.stats["knocks"]
px = gpos(a)
QTest.mousePress(stage, Qt.LeftButton, Qt.NoModifier, px)
time.sleep(0.16)
QTest.mouseMove(stage, px + QPoint(20, 0))
time.sleep(0.16)
QTest.mouseMove(stage, px + QPoint(120, 0))
time.sleep(0.03)
QTest.mouseMove(stage, px + QPoint(180, 0))
for _ in range(4):
    now = time.monotonic()
    world.step(1 / 60, now)
print("slam: knocks", world.stats["knocks"], "b.state", b.state, "r.stacked", r.stacked_on)
assert world.stats["knocks"] == knocks + 1, world.stats
assert b.state == "dizzy" and r.stacked_on is None
QTest.mouseRelease(stage, Qt.LeftButton, Qt.NoModifier, px + QPoint(180, 0))

# 5) side-by-side pick: touching pets, click on the overlap near either centre
reset(world, [a, b], time.monotonic())
a.x, a.y = 500.0, 900.0
b.x, b.y = 500.0 + a.w + b.w - 6.0, 900.0
mid_y = int((a.top + a.y) / 2)
for gx, expect in ((a.x + a.w + 4.0, b), (b.x - b.w - 2.0, a)):
    got = stage.pet_at(int(round(gx)), mid_y)
    print("pick at", gx, "->", got.kind, "expect", expect.kind)
    assert got is expect
print("test_select OK")
