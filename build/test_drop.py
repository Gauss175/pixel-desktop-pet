# Part of Pixel Desktop Pet. Copyright (C) 2026 Pixel Desktop Pet contributors.
# Licensed GPL-3.0-only. Derived from Pixel Companion / Obsidian Prism; see NOTICE.
# Modified: 2026-12-22.
import os, sys, time, math, random
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pet
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QRect

app = QApplication.instance() or QApplication(sys.argv)
assets = pet.Assets()
rects = [QRect(0, 0, 1600, 900)]

def scenario(name, setup, steps=600):
    world = pet.World(assets, rects, 0.0)
    a, b = world.pets[0], world.pets[1]
    world.pets = [a, b]  # isolate: only two pets
    setup(world, a, b)
    now = 0.0
    bump_times = []
    prev_bumps = world.stats["bumps"]
    states = {}
    for i in range(steps):
        now += 1 / 60
        world.step(1 / 60, now)
        if world.stats["bumps"] != prev_bumps:
            bump_times.append(round(now, 2))
            prev_bumps = world.stats["bumps"]
    print(f"[{name}] bumps={len(bump_times)} at {bump_times[:16]}")
    print("   a:", a.snapshot())
    print("   b:", b.snapshot())

def base(world, a, b):
    # make both passive: no AI, no walk
    for p in (a, b):
        p.state = "idle"
        p.state_until = 1e9
        p.vx = 0.0
    b.x = 800
    b.y = 900

def s1(world, a, b):
    base(world, a, b)
    a.x = 800
    a.y = 900 - b.h - 220
    a.vy = 800

def s2(world, a, b):
    base(world, a, b)
    a.x = 800
    a.y = 900 - b.h - 10
    a.vy = 600

def s3(world, a, b):
    base(world, a, b)
    a.x = 810
    a.y = 900 - b.h - 150
    a.vy = 700

def s4(world, a, b):
    # b walks right slowly, a dropped on it from height
    base(world, a, b)
    b.state = "walk"; b.facing = 1; b.vx = pet.WALK_SPEED[b.kind]; b.state_until = 1e9
    a.x = 800
    a.y = 900 - b.h - 200
    a.vy = 700

def s5(world, a, b):
    # drop a onto b with horizontal velocity (throw)
    base(world, a, b)
    a.x = 700
    a.y = 900 - b.h - 180
    a.vx = 300
    a.vy = 700

scenario("drop-vertical-220", s1)
scenario("drop-low-10", s2)
scenario("drop-offset-10", s3)
scenario("drop-on-walker", s4)
scenario("throw-onto", s5)
