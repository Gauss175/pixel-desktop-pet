# Part of Pixel Desktop Pet. Copyright (C) 2026 Pixel Desktop Pet contributors.
# Licensed GPL-3.0-only. Derived from Pixel Companion / Obsidian Prism; see NOTICE.
# Modified: 2026-12-22.
import os, random, math, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pet
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QRect

app = QApplication.instance() or QApplication([])
stage = pet.Stage(app, sim=True, screens=[QRect(0, 0, 1600, 900)])
w = stage.world
now = time.monotonic()
p, t = w.pets[0], w.pets[1]
w.pets = [p, t]
for q in (p, t):
    q.dragging = False; q.stacked_on = None; q.state = "idle"
    q.state_until = now + 100.0; q.then_state = None
    q.vx = q.vy = 0.0; q.action = ""; q.next_act = now + 100.0
p.x, t.x = 500.0, 650.0
p.y = t.y = 900.0

orig = random.random
random.random = lambda: 0.0
ok = w.random_action(p, now)
random.random = orig
print("leap started:", ok, p.state, round(p.vy,1), round(p.vx,1), "target halfw", t.w, "target h", t.y - t.top)
assert ok and p.state == "jump" and p.vy < -300

stacked_at = None
for i in range(180):
    now += 1 / 60
    w.step(1 / 60, now)
    if p.stacked_on is t and stacked_at is None:
        stacked_at = i
print("stacked on target at frame:", stacked_at, "y", round(p.y,1), t.snapshot()["state"])
assert p.stacked_on is t, ("did not land on target", p.snapshot(), t.snapshot())

# hop-off: make the stack timer expire
now += 1 / 60
p.stack_until = now
w.step(1 / 60, now)
print("after hop_off:", p.snapshot()["state"], "stacked:", p.stacked_on is not None)
assert p.stacked_on is None
for i in range(180):
    now += 1 / 60
    w.step(1 / 60, now)
print("after landing:", p.snapshot()["state"], round(p.x,1), round(p.y,1), "stacked:", p.stacked_on is not None)
assert p.stacked_on is None and abs(p.y - 900.0) < 1.0, p.snapshot()

# full selftest
pet.selftest()
print("ALL OK")
