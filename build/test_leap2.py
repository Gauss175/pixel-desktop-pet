# Part of Pixel Desktop Pet. Copyright (C) 2026 Pixel Desktop Pet contributors.
# Licensed GPL-3.0-only. Derived from Pixel Companion / Obsidian Prism; see NOTICE.
# Modified: 2026-12-22.
import os, random, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pet
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QRect
app = QApplication.instance() or QApplication([])
stage = pet.Stage(app, sim=True, screens=[QRect(0, 0, 1600, 900)])
w = stage.world
print("boxes:", {k: w.assets.box[k] for k in w.assets.box})
orig = random.random
for dxsign in (1, -1):
    for target_kind in ("clawd", "cat", "whale", "dragon"):
        for jumper_kind in ("cat", "clawd", "whale", "dragon"):
            now = time.monotonic()
            p = pet.Pet(jumper_kind, 500.0, 900.0, w.assets)
            t = pet.Pet(target_kind, 500.0 + dxsign * 160.0, 900.0, w.assets)
            w.pets = [p, t]
            for q in (p, t):
                q.dragging = False; q.stacked_on = None; q.state = "idle"
                q.state_until = now + 100.0; q.then_state = None
                q.vx = q.vy = 0.0; q.action = ""; q.next_act = now + 100.0
            random.random = lambda: 0.0
            ok = w.random_action(p, now)
            random.random = orig
            landed = False
            for i in range(150):
                now += 1 / 60
                w.step(1 / 60, now)
                if p.stacked_on is t:
                    landed = True; break
            # keep stack from being broken by timers for this land test is ok
            print(f"{jumper_kind}->{target_kind} dir={dxsign} dx={abs(t.x-p.x):.0f} ok={ok} landed={landed} frame={i if landed else '-'}")
            assert ok and landed, (jumper_kind, target_kind, dxsign, p.snapshot(), t.snapshot())
print("LEAP MATRIX OK")
