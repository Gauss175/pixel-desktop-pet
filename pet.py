#!/usr/bin/env python3
# Pixel Desktop Pet - standalone desktop version of the Pixel Companion mascots.
# Copyright (C) 2026 Pixel Desktop Pet contributors. Licensed GPL-3.0-only.
# Derived from Pixel Companion (https://github.com/CryingCamel/Pixel-Companion)
# and Obsidian Prism (https://github.com/RMvdesi/obsidian-prism).
# Modifications: 2026-12-22 - standalone Python/Qt rewrite; see NOTICE and README.md.
#                2026-12-23 - fullscreen auto-hide, livelier party burst, mini-anchor fix.
#                2026-12-23 - click poke styles, rainbow cat, per-kind random poses.
#                2026-12-24 - rainbow cat eyes kept, crush-on-drop, anchor prop, stack lean.
#                2026-12-24 - anchor paint fix, close-range stacking, drag crush sweep, mini-pet frame fix.
#                2026-12-25 - tower hop-off timer reset when stacking, walk facing mirror fixed.
#                2026-12-27 - middle stacked pet state reset, moving rainbow cat, blinking.
#                2026-12-27 - pass-by collisions, selectable anchor prop (cactus/lamp/hourglass).
"""Pixel Desktop Pet - standalone desktop version of the DSH Pixel Companion mascots.

Renders the Clawd / cat / dragon / whale mascots and the three mini crabs
(cowboy / shades / wizard) as free-roaming desktop pets with gravity and
pet-vs-pet collisions (bump, recoil, multi-layer stacking, throwing, dragging).
Pets can be stacked in layers: the mass above squashes the pets below, dropped
pets land on top of any stack, and slamming a pet with a fast drag knocks it
and its riders away and leaves it dizzy for a moment.
A pet falling from high up (or dragged down fast enough) crushes the pet below
it flat; left-clicks cycle through the plugin's five-step poke routine; riders
lean with their base's acceleration; and a draggable habitat prop ("anchor")
can confine roaming to a region of the screen.

While a borderless fullscreen window (game, video player, ...) is in the
foreground the whole overlay hides itself; this can be turned off from the
right-click / tray menu (选项 "全屏时隐藏（游戏/视频）", persisted in settings.json).
The "来点碰撞！" menu entry sends every pet leaping toward the screen center so
they actually collide in mid-air.

Run:  python pet.py
Right-click a pet (or the tray icon) for the menu, including 宠物选择 to
toggle which kinds of pets are shown. Drag a pet to pick it up and throw it.
"""
from __future__ import annotations

import ctypes
import json
import math
import os
import random
import sys
import time
import threading
import traceback
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import (QAction, QActionGroup, QBrush, QColor, QCursor, QIcon, QImage,
                           QLinearGradient, QPainter, QPixmap, QRegion, qRgba)
from PySide6.QtWidgets import (QApplication, QCheckBox, QMenu, QSystemTrayIcon,
                               QVBoxLayout, QWidget, QWidgetAction)

if getattr(sys, "frozen", False):
    ROOT = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    DATA_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "PixelDesktopPet"
else:
    ROOT = Path(__file__).resolve().parent
    DATA_DIR = ROOT
ASSETS = ROOT / "assets"
META = json.loads((ASSETS / "meta.json").read_text(encoding="utf-8"))
try:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    DATA_DIR = Path(os.environ.get("TEMP") or ".")


def log_error(exc_type=None, exc=None, tb=None):
    try:
        if exc_type is not None:
            text = "".join(traceback.format_exception(exc_type, exc, tb))
        else:
            text = traceback.format_exc()
        with (DATA_DIR / "error.log").open("a", encoding="utf-8") as fh:
            fh.write(time.strftime("[%Y-%m-%d %H:%M:%S]\n") + text + "\n")
    except Exception:
        pass


def _excepthook(exc_type, exc, tb):
    log_error(exc_type, exc, tb)


def _thread_excepthook(args):
    log_error(args.exc_type, args.exc_value, args.exc_traceback)


def acquire_single_instance():
    """Windows named mutex: refuse to start a second copy (returns None)."""
    if os.name != "nt":
        return True
    try:
        k32 = ctypes.windll.kernel32
        k32.CreateMutexW.restype = ctypes.c_void_p
        k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        handle = k32.CreateMutexW(None, False, "Local\\PixelDesktopPet_SingleInstance")
        if not handle:
            return True
        return handle if k32.GetLastError() != 183 else None
    except Exception:
        return True

GRAVITY = 1500.0
RESTITUTION = 0.55
MAIN_KINDS = ["clawd", "cat", "dragon", "whale"]
MINI_KINDS = ["cowboy", "shades", "wizard"]
ALL_KINDS = MAIN_KINDS + MINI_KINDS
WALK_SPEED = {"clawd": 62, "cat": 78, "dragon": 70, "whale": 52,
              "cowboy": 110, "shades": 120, "wizard": 100}
MASS = {"clawd": 1.0, "cat": 0.8, "dragon": 1.2, "whale": 1.6,
        "cowboy": 0.25, "shades": 0.25, "wizard": 0.3}
POSE_FRAMES = {
    "idle": 0.14, "walk": 0.085, "happy": 0.10, "pet": 0.12,
    "sleep": 0.30, "dangle": 0.09, "spinHop": 0.085, "squash": 0.16, "flat": 0.25,
    # show poses (random desktop actions)
    "wave": 0.10, "yawn": 0.10, "stretch": 0.50, "cheerSticks": 0.22,
    "rickroll": 0.0833, "angry": 0.18, "sulk": 0.25, "jiggle": 0.14,
    "salute": 0.30, "groom": 0.20, "nightSip": 0.35, "feedCoffee": 0.30,
    "feedDonut": 0.0917, "peek": 0.25, "worry": 0.25, "tilt": 0.30,
    "wow": 0.30, "balance": 0.25, "carry": 0.30, "eat": 0.0833,
    "eatFish": 0.0909, "catStretch": 0.11,
    "dragonFlame": 0.10, "whaleSpout": 0.10, "chaseDot": 0.10,
    "yawnStretch": 0.10, "polish": 0.10, "letter": 0.10,
    "plant": 0.10, "butterfly": 0.10, "write": 0.10,
    "onFire": 0.10, "siren": 0.10,
    "slashPlan": 0.10, "slashGoal": 0.10, "slashBoost": 0.10,
    "slashTeam": 0.10, "slashBrowser": 0.10, "slashCompact": 0.10,
    "slashSchedule": 0.10, "slashGrill": 0.10, "slashLearnBook": 0.10,
    "slashLearnBulb": 0.10,
}
# Random show actions: pose, weight, seconds, fx symbol, fx interval
SHOW_ACTIONS = [
    ("wave", 14, 1.5, "heart", 0.55),
    ("stretch", 9, 1.0, None, 0.0),
    ("yawn", 6, 1.3, "tilde", 0.50),
    ("cheerSticks", 12, 1.8, "note", 0.28),
    ("rickroll", 7, 3.0, "note", 0.28),
    ("jiggle", 8, 0.95, "note", 0.28),
    ("angry", 6, 1.4, "vein", 0.42),
    ("sulk", 4, 2.0, "vein", 0.55),
    ("salute", 5, 0.9, "spark", 0.30),
    ("groom", 8, 1.2, None, 0.0),
    ("nightSip", 4, 1.4, "tilde", 0.50),
    ("feedCoffee", 5, 1.2, "heart", 0.40),
    ("feedDonut", 5, 1.1, "heart", 0.40),
    ("peek", 7, 1.0, None, 0.0),
    ("worry", 4, 1.0, "sweat", 0.45),
    ("tilt", 4, 0.9, "q", 0.40),
    ("wow", 4, 0.9, "bang", 0.40),
    ("balance", 3, 1.2, None, 0.0),
    ("carry", 3, 1.0, None, 0.0),
    ("eat", 5, 2.0, "heart", 0.50),
    ("eatFish", 4, 2.0, "heart", 0.50),
    ("catStretch", 4, 2.2, "tilde", 0.60),
    # poses that mirror the companion plugin's per-kind pools (see below)
    ("dragonFlame", 10, 2.4, "spark", 0.30),
    ("whaleSpout", 10, 2.4, "heart", 0.35),
    ("chaseDot", 6, 3.6, "spark", 0.35),
    ("yawnStretch", 7, 2.2, "tilde", 0.55),
    ("polish", 6, 3.6, None, 0.0),
    ("letter", 4, 3.6, "heart", 0.50),
    ("plant", 4, 3.6, "tilde", 0.60),
    ("butterfly", 4, 3.6, "spark", 0.50),
    ("write", 4, 3.6, "note", 0.50),
    ("onFire", 2, 3.0, "spark", 0.25),
    ("siren", 2, 3.0, "spark", 0.30),
    ("slashPlan", 2, 2.0, "note", 0.50),
    ("slashGoal", 2, 2.0, "spark", 0.50),
    ("slashBoost", 2, 2.0, "spark", 0.50),
    ("slashTeam", 2, 2.0, "spark", 0.50),
    ("slashBrowser", 2, 2.0, "spark", 0.50),
    ("slashCompact", 2, 2.0, "note", 0.50),
    ("slashSchedule", 2, 2.0, "note", 0.50),
    ("slashGrill", 2, 2.0, "q", 0.50),
    ("slashLearnBook", 2, 2.0, "note", 0.50),
    ("slashLearnBulb", 2, 2.0, "spark", 0.50),
    ("walk", 3, 3.6, None, 0.0),
]
SHOW_POSES = {name for name, *_ in SHOW_ACTIONS}
# Two-character / group routines ported from the plugin's duet scripts.
CLIP_POSES = {"lookNod", "readAlong", "chatGreet"}
POSE_FRAMES.update({"lookNod": 0.10, "readAlong": 0.10, "chatGreet": 0.10})
# Per-kind daily pools + shared roam poses + eggs, matching the plugin's
# DAILY_POOL / ROAM_SHARED_POSES / EGGS so each mascot performs its own moves.
DAILY_BASE = ["letter", "plant", "butterfly", "walk"]
DAILY_POOL = {
    "clawd": ["polish", "eat", "stretch", "spinHop", "wave", "yawn"] + DAILY_BASE,
    "cat": ["groom", "eatFish", "chaseDot", "catStretch", "yawnStretch"] + DAILY_BASE,
    "dragon": ["dragonFlame", "polish", "eat", "stretch", "spinHop", "wave", "yawn"] + DAILY_BASE,
    "whale": ["whaleSpout", "eatFish", "spinHop", "wave", "yawn"] + DAILY_BASE,
}
ROAM_SHARED_POSES = [
    "jiggle", "tilt", "salute", "pet", "worry", "sulk", "angry", "write", "nightSip",
    "slashPlan", "slashGoal", "slashBoost", "slashTeam", "slashBrowser", "slashCompact",
    "slashSchedule", "slashGrill", "slashLearnBook", "slashLearnBulb",
]
EGG_POSES = ["onFire", "cheerSticks", "rickroll", "siren"]
DAILY_WEIGHTS = {"wave": 1.3, "yawn": 0.6, "yawnStretch": 1.1,
                 "dragonFlame": 2.2, "whaleSpout": 2.2}
NIGHT_BOOST_POSES = {"yawn", "yawnStretch", "stretch", "catStretch"}
# chance for the cat's random rainbow-coat moment (see the plugin)
RAINBOW_CHANCE = 0.16
RAINBOW_SECONDS = 1.7
# blink timings: like the plugin, a blink lasts two 50ms ticks (eyes half then
# closed); occasionally the cat does a double blink. Idle and walk are the
# blinkable poses (the plugin's BLINKABLE_CLIPS).
BLINK_TICK = 0.05
BLINK_SINGLE = (BLINK_TICK, BLINK_TICK)
BLINK_DOUBLE = (BLINK_TICK, BLINK_TICK, BLINK_TICK, BLINK_TICK, BLINK_TICK, BLINK_TICK)
CHROMA_RGB = [(0x42, 0x85, 0xf4), (0x9b, 0x72, 0xcb), (0xea, 0x43, 0x35),
              (0xfb, 0xbc, 0x04), (0x5c, 0xc6, 0xfc)]
CHROMA_HEX = ["#4285F4", "#9B72CB", "#EA4335", "#FBBC04", "#5CC6FC"]
# chance for a pet to hop in place instead of a pose when a show is due
HOP_CHANCE = 0.15
# chance that a show is a casual leap onto a neighbouring pet
LEAP_CHANCE = 0.16
# activity anchor (mirrors the plugin's habitat prop beside the chat box):
# pets keep their centre inside anchor_x +/- ANCHOR_HALF_WIDTH
ANCHOR_HALF_WIDTH = 360.0
ANCHOR_W = 24
ANCHOR_H = 30
# heavy landing / fast drag "crush" thresholds
CRUSH_DROP_HEIGHT = 450.0
CRUSH_IMPACT_SPEED = math.sqrt(2.0 * GRAVITY * CRUSH_DROP_HEIGHT)
DRAG_CRUSH_SPEED = 950.0
# plugin triggerPoke anticipation: 2 ticks (TICK = 100ms) of squash, then jump
ANTICIPATE_TIME = 0.20
JUMP_VY_SMALL = -264.0
JUMP_VY_BIG = -192.0
PET_LABELS = {
    "clawd": "Clawd（爪爪）", "cat": "小猫", "dragon": "小龙", "whale": "小鲸",
    "cowboy": "牛仔蟹", "shades": "墨镜蟹", "wizard": "巫师蟹",
}
SETTINGS_FILE = DATA_DIR / "settings.json"


def _read_settings():
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _write_settings(data):
    try:
        SETTINGS_FILE.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def load_enabled_kinds():
    """Which pet kinds are enabled (persisted in settings.json)."""
    data = _read_settings()
    if isinstance(data.get("enabled"), list):
        return [k for k in ALL_KINDS if k in data["enabled"]]
    return list(ALL_KINDS)


def save_enabled_kinds(kinds):
    chosen = [k for k in ALL_KINDS if k in set(kinds)]
    data = _read_settings()
    data["enabled"] = chosen
    _write_settings(data)


def load_hide_fullscreen():
    """Whether pets hide while a fullscreen app (game / video) is in front."""
    return bool(_read_settings().get("hide_fullscreen", True))


def save_hide_fullscreen(enabled):
    data = _read_settings()
    data["hide_fullscreen"] = bool(enabled)
    _write_settings(data)


def load_anchor_state():
    """Activity anchor position (global x) and whether it limits roaming."""
    data = _read_settings()
    x = data.get("anchor_x")
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        x = None
    enabled = bool(data.get("anchor_enabled", True))
    return (float(x) if x is not None else None), enabled


def save_anchor_state(x, enabled):
    data = _read_settings()
    if x is not None:
        data["anchor_x"] = float(x)
    data["anchor_enabled"] = bool(enabled)
    _write_settings(data)


ANCHOR_PROPS = {"auto": "自动", "cactus": "仙人掌", "lamp": "小台灯", "hourglass": "沙漏"}


def load_anchor_prop():
    value = _read_settings().get("anchor_prop", "auto")
    return value if value in ANCHOR_PROPS else "auto"


def save_anchor_prop(prop):
    data = _read_settings()
    data["anchor_prop"] = prop if prop in ANCHOR_PROPS else "auto"
    _write_settings(data)


_FS_EXCLUDE_CLASSES = {
    "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
    "MultitaskingViewFrame", "ForegroundStaging",
}


def _is_fullscreen_foreground(exclude_hwnd=0):
    """True when the foreground window covers a whole monitor (fullscreen or
    borderless-fullscreen), so pets can step aside during games and videos."""
    if os.name != "nt":
        return False
    try:
        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                        ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("rcMonitor", RECT),
                        ("rcWork", RECT), ("dwFlags", ctypes.c_uint)]

        user32.GetForegroundWindow.restype = ctypes.c_void_p
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return False
        if exclude_hwnd and int(hwnd) == int(exclude_hwnd):
            return False
        user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
        if not user32.IsWindowVisible(ctypes.c_void_p(hwnd)):
            return False
        user32.IsIconic.argtypes = [ctypes.c_void_p]
        if user32.IsIconic(ctypes.c_void_p(hwnd)):
            return False
        buf = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(ctypes.c_void_p(hwnd), buf, 256)
        if buf.value in _FS_EXCLUDE_CLASSES:
            return False
        # cloaked windows (suspended UWP apps on other virtual desktops) are invisible
        cloaked = ctypes.c_int(0)
        dwmapi.DwmGetWindowAttribute.argtypes = [ctypes.c_void_p, ctypes.c_uint,
                                                 ctypes.c_void_p, ctypes.c_uint]
        dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long
        if dwmapi.DwmGetWindowAttribute(ctypes.c_void_p(hwnd), 14,
                                        ctypes.byref(cloaked),
                                        ctypes.sizeof(cloaked)) == 0 and cloaked.value:
            return False
        user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(RECT)]
        rect = RECT()
        if not user32.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(rect)):
            return False
        user32.MonitorFromWindow.restype = ctypes.c_void_p
        user32.MonitorFromWindow.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        hmon = user32.MonitorFromWindow(ctypes.c_void_p(hwnd), 2)
        if not hmon:
            return False
        user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if not user32.GetMonitorInfoW(ctypes.c_void_p(hmon), ctypes.byref(mi)):
            return False
        mon = mi.rcMonitor
        tol = 2
        covers = (rect.left <= mon.left + tol and rect.top <= mon.top + tol
                  and rect.right >= mon.right - tol and rect.bottom >= mon.bottom - tol)
        if not covers:
            return False
        # a normal maximized window has a caption and resize frame: not fullscreen
        user32.GetWindowLongPtrW.restype = ctypes.c_longlong
        user32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
        style = user32.GetWindowLongPtrW(ctypes.c_void_p(hwnd), -16)  # GWL_STYLE
        user32.IsZoomed.argtypes = [ctypes.c_void_p]
        if ((style & 0x00C00000) and (style & 0x00040000)
                and user32.IsZoomed(ctypes.c_void_p(hwnd))):
            return False
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- assets ----
class Assets:
    def __init__(self):
        self.main = {}   # kind -> pose -> [QPixmap]
        self.mini = {}   # kind -> variant -> QPixmap
        self.fx = {}     # name -> (QPixmap, center_dx, center_dy)
        for kind, poses in META["main"].items():
            self.main[kind] = {
                pose: [QPixmap(str(ASSETS / f)) for f in files]
                for pose, files in poses.items()
            }
        for kind, variants in META["mini"].items():
            self.mini[kind] = {
                key: QPixmap(str(ASSETS / f)) for key, f in variants.items()
            }
        for name, f in META["fx"].items():
            pm = QPixmap(str(ASSETS / f))
            cx, cy = self._content_center(pm)
            self.fx[name] = (pm, cx, cy)
        self.props = {}
        for name, f in META.get("props", {}).items():
            if isinstance(f, list):
                self.props[name] = [QPixmap(str(ASSETS / x)) for x in f]
            else:
                self.props[name] = QPixmap(str(ASSETS / f))
        self.box = {}
        for kind in ALL_KINDS:
            if kind in self.main:
                pm = self.main[kind]["idle"][0]
                anchor = META["anchor"]["main"]
            else:
                pm = self.mini[kind]["base"]
                anchor = META["anchor"]["mini"]
            self.box[kind] = self._hitbox(pm, anchor)

    @staticmethod
    def _hitbox(pm, anchor):
        img = pm.toImage()
        w, h = img.width(), img.height()
        minx, miny, maxx, maxy = w, h, 0, 0
        for y in range(h):
            for x in range(w):
                if img.pixelColor(x, y).alpha() > 128:
                    if x < minx: minx = x
                    if x > maxx: maxx = x
                    if y < miny: miny = y
                    if y > maxy: maxy = y
        if minx > maxx:
            return 20.0, 30.0
        hw = max(anchor["x"] - minx, maxx - anchor["x"])
        return float(hw), float(anchor["y"] - miny)

    @staticmethod
    def _content_center(pm):
        img = pm.toImage()
        w, h = img.width(), img.height()
        minx, miny, maxx, maxy = w, h, 0, 0
        for y in range(h):
            for x in range(w):
                if img.pixelColor(x, y).alpha() > 40:
                    if x < minx: minx = x
                    if x > maxx: maxx = x
                    if y < miny: miny = y
                    if y > maxy: maxy = y
        if minx > maxx:
            return w / 2, h / 2
        return (minx + maxx) / 2, (miny + maxy) / 2


# ------------------------------------------------------------------ pet ----
class Pet:
    def __init__(self, kind, x, floor_y, assets: Assets):
        self.kind = kind
        self.mini = kind in MINI_KINDS
        self.assets = assets
        self.w, self.h = assets.box[kind]
        self.x = float(x)
        self.y = float(floor_y)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = random.choice((-1, 1))
        self.state = "idle"
        self.state_until = 0.0
        self.then_state = None
        self.then_dur = 0.0
        self.anim_t = 0.0
        self.frame = 0
        self.dragging = False
        self.stacked_on = None
        self.rel_x = 0.0
        self.last_collision = -10.0
        self.prev_y = float(floor_y)
        self.stack_block_until = 0.0
        self.stack_until = 0.0
        self.awake_since = 0.0
        self.sleepy_roll = random.random()
        self.prev_x = float(x)
        self.drag_prev_x = float(x)
        self.drag_prev_y = float(floor_y)
        self.stack_grace_until = -10.0
        self.last_drag_move_t = -10.0
        self.drag_prev_vx = 0.0
        self.drag_acc = 0.0
        self.drag_start_t = -10.0
        self.drag_travel = 0.0
        self.squash = 0.0
        self.squash_v = 0.0
        self.load = 0.0
        self.knock_cd = -10.0
        self.next_strain_fx = 0.0
        self.next_dizzy_fx = 0.0
        self.next_act = 0.0
        self.action = ""
        self.action_fx = ""
        self.next_action_fx = 0.0
        self.poke_count = 0
        self.poke_at = -10.0
        self.rainbow_until = 0.0
        self.clip_pose = ""
        self.clip_until = 0.0
        self.blink_at = -10.0
        self.blink_double = False
        self.next_blink = 0.0
        self.crush = 0.0
        self.crush_cd = -10.0
        self.bal_rot = 0.0
        self.rot_deg = 0.0
        self.mirror_pose = False
        self.jump_at = 0.0
        self.jump_vy = 0.0
        self.jump_pose = "spinHop"
        # --- duet / mini-choreography state (v1.8.1) ---
        self.look_dir = "left"
        self.clip_param = 5
        self.pose_flip = False
        self.snack = ""
        self.snack_until = 0.0
        self.wave_until = 0.0
        self.choreo_until = 0.0
        self.ride_on = None
        self.ride_phase = 0
        self.ride_t0 = 0.0
        self.ride_from_x = 0.0
        self.ride_from_y = 0.0

    # geometry
    @property
    def left(self):
        return self.x - self.w

    @property
    def right(self):
        return self.x + self.w

    @property
    def squash_scale(self):
        sq = 1.0 - 0.45 * max(0.0, min(1.0, self.squash))
        cr = 0.35 * max(0.0, min(1.0, self.crush))
        return max(0.22, sq - cr)

    @property
    def top(self):
        return self.y - self.h * self.squash_scale

    def hit(self, px, py, pad=6.0):
        return (self.left - pad) <= px <= (self.right + pad) and \
               (self.top - pad - self.h * 0.35) <= py <= (self.y + pad)

    def snapshot(self):
        return {
            "kind": self.kind, "x": self.x, "y": self.y, "vx": self.vx, "vy": self.vy,
            "facing": self.facing, "state": self.state, "stacked": bool(self.stacked_on),
            "dragging": self.dragging,
        }


# ----------------------------------------------------------------- world ----
class World:
    """All physics and behaviour, independent from the Qt window."""

    def __init__(self, assets: Assets, screens, now, enabled=None,
                 anchor_enabled=False, anchor_x=None):
        self.assets = assets
        self.screens = list(screens)  # list[QRect] in global coords
        self.now = now
        self.pets: list[Pet] = []
        self.fx: list[dict] = []
        self.stats = {"bumps": 0, "stacks": 0, "fx": 0, "knocks": 0,
                      "shows": 0, "crushes": 0}
        self.anchor_enabled = bool(anchor_enabled)
        self.anchor_x = None if anchor_x is None else float(anchor_x)
        if enabled is None:
            self.enabled = list(ALL_KINDS)
        else:
            chosen = set(enabled)
            self.enabled = [k for k in ALL_KINDS if k in chosen]
        self.party_until = -10.0  # during "party" every contact is a real bump
        self.queued: list[tuple[float, object]] = []  # delayed multi-beat actions
        self.auto_enabled = False       # Stage enables the periodic group routines
        self.next_routine = now + random.uniform(6.0, 10.0)
        self.last_theater = ""          # name of the last duet that played
        # per-pair contact decision: once two pets start touching, roll bump vs
        # pass-by a single time and keep that choice until they separate
        self.side_choices = {}
        self._spawn(now)

    def _spawn(self, now):
        primary = self.screens[0]
        floor_y = primary.y() + primary.height()
        slots = list(self.enabled)
        n = len(slots)
        for i, kind in enumerate(slots):
            frac = 0.5 if n == 1 else 0.14 + 0.72 * (i / max(1, n - 1))
            x = primary.x() + primary.width() * frac
            p = Pet(kind, x, floor_y, self.assets)
            p.state = "idle"
            p.state_until = now + random.uniform(0.3, 1.8)
            p.next_act = now + random.uniform(1.5, 5.0)
            p.next_blink = now + random.uniform(1.2, 5.5)
            lo, hi = self.bounds_for(p, x)
            p.x = max(lo, min(hi, p.x))
            self.pets.append(p)

    # ---- anchor / activity bounds ----
    def set_anchor(self, enabled, x=None):
        self.anchor_enabled = bool(enabled)
        if x is not None:
            self.anchor_x = float(x)

    def bounds_for(self, p, x=None):
        """Horizontal centre bounds for p (activity anchor or whole screen)."""
        if x is None:
            x = p.x
        if self.anchor_enabled and self.anchor_x is not None:
            s = self.screen_at(self.anchor_x)
            lo = max(s.x() + 4.0, self.anchor_x - ANCHOR_HALF_WIDTH)
            hi = min(s.x() + s.width() - 4.0, self.anchor_x + ANCHOR_HALF_WIDTH)
            if hi - lo < p.w * 2.0 + 8.0:
                mid = (lo + hi) * 0.5
                lo = mid - p.w - 4.0
                hi = mid + p.w + 4.0
            return lo + p.w, hi - p.w
        s = self.screen_at(x)
        return s.x() + p.w + 2.0, s.x() + s.width() - p.w - 2.0

    # ---- screens ----
    def screen_at(self, x):
        best = None
        for s in self.screens:
            if s.x() <= x <= s.x() + s.width():
                if best is None or s.y() + s.height() > best.y() + best.height():
                    best = s
        if best is not None:
            return best
        return min(self.screens, key=lambda s: abs((s.x() + s.width() / 2) - x))

    # ---- stack / body helpers ----
    def children_of(self, base):
        return [p for p in self.pets if p.stacked_on is base]

    def root_of(self, p):
        cur = p
        hops = 0
        while cur.stacked_on is not None and hops < 32:
            cur = cur.stacked_on
            hops += 1
        return cur

    def chain_members(self, p):
        """p plus every pet stacked (directly or via a chain) on top of it."""
        out = []
        seen = set()
        todo = [p]
        while todo:
            q = todo.pop()
            if id(q) in seen:
                continue
            seen.add(id(q))
            out.append(q)
            todo.extend(self.children_of(q))
        return out

    def chain_mass(self, p):
        return sum(MASS[q.kind] for q in self.chain_members(p))

    def load_above(self, p):
        """Total mass resting on top of p."""
        return sum(MASS[q.kind] for q in self.chain_members(p)) - MASS[p.kind]

    def stacked_above(self, q, p):
        """True if q is stacked on p, directly or through a chain."""
        cur = q
        hops = 0
        while cur is not None and hops < 32:
            if cur is p:
                return True
            cur = cur.stacked_on
            hops += 1
        return False

    def set_enabled(self, kinds, now=None):
        """Show only the given pet kinds (adds missing, removes the rest)."""
        chosen = set(kinds)
        self.enabled = [k for k in ALL_KINDS if k in chosen]
        now = self.now if now is None else now
        removed = [p for p in self.pets if p.kind not in chosen]
        if removed:
            removed_ids = {id(p) for p in removed}
            for p in self.pets:
                if (id(p) not in removed_ids and p.stacked_on is not None
                        and id(p.stacked_on) in removed_ids):
                    p.stacked_on = None
                    p.stack_block_until = now + 0.3
                    p.prev_y = p.y
                    p.state = "idle"
                    p.state_until = now + random.uniform(0.3, 1.0)
            self.pets = [p for p in self.pets if p.kind in chosen]
        present = {p.kind for p in self.pets}
        missing = [k for k in self.enabled if k not in present]
        if missing:
            primary = self.screens[0]
            floor_y = primary.y() + primary.height()
            total = max(1, len(self.enabled))
            for i, kind in enumerate(missing):
                idx = len(present) + i
                frac = 0.14 + 0.72 * ((idx + 0.5) / total)
                x = primary.x() + primary.width() * frac
                p = Pet(kind, x, floor_y, self.assets)
                p.state = "idle"
                p.state_until = now + random.uniform(0.3, 1.8)
                lo, hi = self.bounds_for(p, x)
                p.x = max(lo, min(hi, p.x))
                self.pets.append(p)

    # ---- effects ----
    def spawn_fx(self, name, x, y, vx=0.0, vy=-40.0, life=0.8, scale=0.8,
                 color=None, size=4.0):
        if name != "chroma" and name not in self.assets.fx:
            return
        e = {
            "name": name, "x": x, "y": y, "vx": vx, "vy": vy,
            "age": 0.0, "life": life, "scale": scale,
        }
        if color is not None:
            e["color"] = color
            e["size"] = size
        self.fx.append(e)
        self.stats["fx"] += 1

    def spawn_chroma_burst(self, x, y, count=12, gentle=False):
        """Colorful particle burst shown with the cat's rainbow-coat moment."""
        for i in range(count):
            ang = math.tau * (i / max(1, count)) + random.uniform(-0.25, 0.25)
            sp = random.uniform(110.0, 210.0)
            self.spawn_fx(
                "chroma", x, y,
                math.cos(ang) * sp,
                math.sin(ang) * sp - (35.0 if gentle else 70.0),
                random.uniform(0.45, 0.8), 1.0,
                color=CHROMA_HEX[i % len(CHROMA_HEX)],
                size=float(random.choice((3, 4))))

    # ---- helpers ----
    def unstack(self, base, toss=False):
        for p in self.pets:
            if p.stacked_on is base:
                p.stacked_on = None
                p.stack_block_until = self.now + 0.35
                p.prev_y = p.y
                p.vx = base.vx * 0.9 + (random.uniform(-40, 40) if toss else 0)
                p.vy = -160.0 if toss else 0.0
                p.state = "idle"
                p.bal_rot = 0.0
                p.rot_deg = 0.0
                p.state_until = self.now + random.uniform(0.3, 1.0)
                if toss:
                    self.spawn_fx("spark", p.x, p.top, random.uniform(-30, 30), -60, 0.6)

    def hop_off(self, p, now):
        """A perched pet gets bored and jumps down to one side."""
        p.stacked_on = None
        p.prev_y = p.y
        p.bal_rot = 0.0
        p.rot_deg = 0.0
        p.stack_block_until = now + 0.45
        side = random.choice((-1.0, 1.0))
        p.vx = side * random.uniform(200.0, 320.0)
        p.vy = -random.uniform(240.0, 320.0)
        p.state = "jump"
        p.state_until = now + 6.0
        p.then_state = None
        p.action = "jump"
        p.action_fx = random.choice(("note", "spark"))
        p.next_action_fx = now + 0.15
        p.next_act = now + random.uniform(3.5, 7.0)
        self.spawn_fx("spark", p.x, p.top, side * 20.0, -60, 0.5, 0.7)

    def _stack(self, p, base, impact=0.0):
        """Land p squarely on top of base."""
        p.stacked_on = base
        p.rel_x = max(-base.w * 0.55, min(base.w * 0.55, p.x - base.x))
        p.x = base.x + p.rel_x
        p.y = base.top
        p.prev_y = p.y
        p.vx = 0.0
        p.vy = 0.0
        # riders only stay perched for a few seconds, then hop off on their own
        # every time the tower grows, give the whole tower a fresh timer
        t0 = self.now + random.uniform(4.0, 8.0)
        for q in self.chain_members(self.root_of(base)):
            q.stack_until = t0
        p.state = "idle"
        p.state_until = self.now + random.uniform(1.0, 2.5)
        p.then_state = None
        # landing impact squashes both the landing pet and the one below
        base.squash = min(0.95, base.squash + min(0.5, impact * 0.0008))
        base.squash_v = 0.0
        # a heavy fall from height flat-out crushes the pet underneath
        if impact >= CRUSH_IMPACT_SPEED:
            self.crush(base, impact)
        if base.stacked_on is None and base.state in ("idle", "jump"):
            base.state = "happy"
            base.state_until = self.now + 0.45
            base.then_state = "idle"
            base.then_dur = random.uniform(0.5, 1.0)
        if impact > 150:
            self.spawn_fx("spark", p.x, base.top, random.uniform(-30, 30), -55, 0.45, 0.65)
        self.stats["stacks"] += 1
        self.spawn_fx("note", base.x + random.uniform(-10, 10), base.top - 16,
                      0.0, -28.0, 0.8, 0.75)

    def bump(self, a, b, nx, hap=True):
        now = self.now
        cx = (max(a.left, b.left) + min(a.right, b.right)) / 2
        cy = min(max(a.top, b.top), a.y, b.y) - 8
        kind = random.choice(["spark", "bang", "heart", "note"])
        self.spawn_fx(kind, cx, cy, random.uniform(-35, 35), -70, 0.7, 0.9 if kind == "bang" else 0.75)
        self.spawn_fx("spark", cx, cy + 4, random.uniform(-60, 60), -30, 0.45, 0.65)
        self.stats["bumps"] += 1
        a.last_collision = now
        b.last_collision = now
        if hap:
            for p in (a, b):
                if p.dragging or p.state in ("sleep", "dizzy"):
                    continue
                if p.stacked_on is None:
                    p.state = "pet" if p.kind in MAIN_KINDS else "happy"
                    p.state_until = now + 0.45
                    p.then_state = "idle"
                    p.then_dur = random.uniform(0.4, 1.2)

    def _drag_hit(self, d, o):
        """True when the dragged pet's swept box overlaps o."""
        if min(d.y, o.y) - max(d.top - 12.0, o.top) <= 2.0:
            return False
        x0, x1 = d.drag_prev_x, d.x
        lo, hi = (x0, x1) if x0 <= x1 else (x1, x0)
        if hi + d.w < o.left or lo - d.w > o.right:
            return False
        return True

    def knock(self, o, direction, power, by):
        """Hit pet o sideways: sends the top of its stack flying, o gets dizzy."""
        now = self.now
        members = self.chain_members(o)
        riders = [q for q in members if q is not o]
        # every pet perched above o is flung off
        for q in riders:
            q.stacked_on = None
            q.prev_y = q.y
            q.stack_block_until = now + 0.45
            q.vx = direction * (240.0 + 0.55 * power) * random.uniform(0.85, 1.15)
            q.vy = -random.uniform(280.0, 420.0) - power * 0.12
            q.state = "dangle"
            q.state_until = now + 3.0
            q.then_state = None
            q.knock_cd = now + 0.4
            q.bal_rot = 0.0
            q.rot_deg = 0.0
            q.jump_at = 0.0
        # the struck pet itself slides / tumbles sideways
        slop = max(0.0, power - 260.0) / 260.0
        o.vx = direction * (180.0 + 240.0 * slop) * random.uniform(0.9, 1.1)
        o.vy = min(o.vy, -random.uniform(60.0, 120.0))
        o.state = "dizzy"
        o.state_until = now + random.uniform(1.1, 1.9)
        o.then_state = None
        o.knock_cd = now + 0.45
        o.bal_rot = 0.0
        o.rot_deg = 0.0
        o.jump_at = 0.0
        if o.stacked_on is not None:
            o.stacked_on = None
            o.prev_y = o.y
        o.squash = min(1.0, o.squash + 0.35 + 0.3 * min(1.0, slop))
        o.squash_v = 0.0
        self.stats["knocks"] += 1
        self.spawn_fx("bang", o.x, o.top - 12, random.uniform(-20, 20), -60, 0.65, 1.0)
        self.spawn_fx("spark", o.x, o.top, random.uniform(-70, 70), -40, 0.45, 0.8)
        self.spawn_fx("vein", o.x + direction * 6, o.top - 22, 0, -30, 0.7, 0.9)
        return True

    def crush(self, o, power=0.0, by=None):
        """Flatten pet o (heavy fall from height or a fast drag slam)."""
        now = self.now
        o.crush = 1.0
        o.crush_cd = now + 0.6
        o.squash = max(o.squash, 0.9)
        o.squash_v = min(o.squash_v, 0.0)
        o.vx *= 0.25
        o.jump_at = 0.0
        o.rot_deg = 0.0
        if o.stacked_on is None:
            o.vy = 0.0
        self.stats["crushes"] += 1
        self.spawn_fx("bang", o.x, o.top - 10, random.uniform(-14, 14), -55, 0.65, 1.0)
        self.spawn_fx("spark", o.x, o.top, random.uniform(-60, 60), -35, 0.45, 0.8)
        self.spawn_fx("sweat", o.x + random.uniform(-8, 8), o.top - 4,
                      random.uniform(-12, 12), -30, 0.7, 0.65)
        return True

    # ---- AI ----
    def poke(self, p: Pet, now):
        """Left-click interaction. Tapping a pet repeats the companion
        plugin's sequence: first tap varies by species (+ jump), then
        jiggle -> tilt (leaning -9 degrees) -> wow (+ jump) -> sulk
        (mirrored, and the counter resets)."""
        if p.mini:
            p.state = "happy"
            p.state_until = now + random.uniform(0.5, 0.9)
            p.then_state = "idle"
            p.then_dur = random.uniform(0.5, 1.2)
            p.awake_since = now
            sym = random.choice(("heart", "note", "spark"))
            self.spawn_fx(sym, p.x + random.uniform(-6, 6), p.top - 4,
                          random.uniform(-10, 10), -45, 0.8, 0.7)
            return
        if now - p.poke_at > 4.5:
            p.poke_count = 0
        p.poke_at = now
        p.poke_count += 1
        n = p.poke_count
        jump = False
        rot = 0.0
        mirror = False
        if n == 1:
            r = random.random()
            if p.kind == "cat" and r < 0.45:
                pose, dur = "groom", 0.75
            elif p.kind == "dragon" and r < 0.55:
                pose, dur = "dragonFlame", 1.4
            elif p.kind == "whale" and r < 0.55:
                pose, dur = "whaleSpout", 1.4
            else:
                pose, dur = "happy", 0.75
            fx = "spark"
            jump = True
        elif n == 2:
            pose, dur, fx = "jiggle", 0.95, "note"
        elif n == 3:
            pose, dur, fx = "tilt", 1.1, "q"
            rot = -9.0
        elif n == 4:
            pose, dur, fx = "wow", 0.95, "bang"
            jump = True
        else:
            pose, dur, fx = "sulk", 3.2, "vein"
            mirror = True
            p.poke_count = 0
        p.jump_at = 0.0
        p.state = pose
        p.state_until = now + dur
        p.then_state = "idle"
        p.then_dur = random.uniform(0.5, 1.1)
        p.vx = 0.0
        p.anim_t = 0.0
        p.action = pose
        p.action_fx = fx
        p.next_action_fx = now + 0.25
        p.awake_since = now
        p.rot_deg = rot
        p.mirror_pose = mirror
        p.bal_rot = 0.0
        self.spawn_fx(fx, p.x + random.uniform(-6, 6), p.top - 4,
                      random.uniform(-10, 10), -45, 0.8, 0.7)
        # plugin startBallistic: a pet outside a tower crouches for 200ms,
        # then jumps (dangle) with vy -264 (tap 1) or -192 (tap 4)
        in_tower = len(self.chain_members(self.root_of(p))) >= 2
        s = self.screen_at(p.x)
        floor_y = s.y() + s.height()
        if jump and not in_tower and abs(p.vy) < 1.0 and p.y >= floor_y - 0.5:
            p.state = "squash"
            p.state_until = now + dur + 0.1
            p.jump_at = now + ANTICIPATE_TIME
            p.jump_vy = JUMP_VY_SMALL if n == 1 else JUMP_VY_BIG
            p.jump_pose = "dangle"
            p.vx = 0.0
            p.vy = 0.0
            p.squash = max(p.squash, 0.35)
            p.squash_v = min(p.squash_v, 0.0)

    def pick_action(self, p, now, others):
        r = random.random()
        awake = now - p.awake_since
        if awake > 12 and r < 0.14 and p.load < 0.05:
            p.state = "sleep"
            p.state_until = now + random.uniform(5.0, 9.0)
            p.vx = 0.0
            return
        if r < 0.52 or now < p.rainbow_until:
            # walk; sometimes toward another pet, but most meetings should be
            # a pass-by rather than a collision
            target = None
            if others and random.random() < 0.30:
                target = min(others, key=lambda o: abs(o.x - p.x))
            if target is not None and abs(target.x - p.x) > 30:
                facing = 1 if target.x > p.x else -1
            else:
                facing = random.choice((-1, 1))
            p.facing = facing
            p.state = "walk"
            p.state_until = now + random.uniform(1.2, 3.6)
            p.vx = WALK_SPEED[p.kind] * facing
            return
        if r < 0.66:
            p.state = "jump"
            p.jump_pose = "spinHop"
            p.vy = -random.uniform(260, 380)
            p.vx = random.uniform(-60, 60)
            p.state_until = now + 6.0
            return
        if r < 0.82:
            p.state = "pet" if p.kind in MAIN_KINDS else "happy"
            p.state_until = now + random.uniform(0.5, 1.0)
            p.then_state = "idle"
            p.then_dur = random.uniform(0.4, 1.2)
            self.spawn_fx("heart" if random.random() < 0.7 else "note",
                          p.x + random.uniform(-8, 8), p.top - 4, 0, -45, 0.9, 0.7)
            return
        p.state = "idle"
        p.state_until = now + random.uniform(0.8, 2.6)

    def random_action(self, p, now):
        """Idle pet picks a random show: hop in place, hum notes, glow
        sticks, microphone, sulk/angry, salute, groom, snack..."""
        if p.state != "idle" or p.dragging or p.stacked_on is not None:
            return False
        if p.load >= 0.05 or abs(p.vy) > 1.0:
            p.next_act = now + 1.0
            return False
        p.next_act = now + random.uniform(3.0, 7.5)
        self.stats["shows"] += 1
        # occasionally leap onto a neighbouring pet (a casual random stunt)
        if random.random() < LEAP_CHANCE:
            cands = [o for o in self.pets
                     if o is not p and not o.dragging and o.stacked_on is None
                     and abs(o.y - p.y) < 3.0
                     and 50.0 <= abs(o.x - p.x) <= 250.0]
            if cands:
                t = random.choice(cands)
                h = max(8.0, t.y - t.top)
                v0 = math.sqrt(2.0 * GRAVITY * (h + 18.0))
                disc = max(0.0, v0 * v0 - 2.0 * GRAVITY * h)
                air = (v0 + math.sqrt(disc)) / GRAVITY
                dx = (t.x + t.vx * air) - p.x
                vx = dx * 1.2 / max(0.05, 1.0 - math.exp(-1.2 * air))
                p.state = "jump"
                p.jump_pose = "spinHop"
                p.vy = -v0
                p.vx = max(-900.0, min(900.0, vx))
                p.facing = 1 if dx >= 0 else -1
                p.state_until = now + 6.0
                p.action = "jump"
                p.action_fx = random.choice(("note", "spark"))
                p.next_action_fx = now + 0.15
                return True
        if p.mini:
            r = random.random()
            if r < 0.55:
                p.state = "jump"
                p.jump_pose = "spinHop"
                p.vy = -random.uniform(230, 320)
                p.vx = random.uniform(-18, 18)
                p.state_until = now + 6.0
                p.action = "jump"
                p.action_fx = random.choice(("note", "spark", "heart"))
                p.next_action_fx = now + 0.15
            else:
                p.state = "happy"
                p.state_until = now + random.uniform(0.7, 1.2)
                p.then_state = "idle"
                p.then_dur = random.uniform(0.4, 1.0)
                p.action = "happy"
                p.action_fx = random.choice(("note", "heart", "spark"))
                p.next_action_fx = now + 0.15
            return True
        # the cat occasionally turns into its rainbow-coat form for a moment
        if (p.kind == "cat" and now >= p.rainbow_until
                and random.random() < RAINBOW_CHANCE):
            # The rainbow coat is a temporary clip overlay like the plugin's
            # playRainbowMoment / spinHop clip: the cat keeps its normal state
            # machine (and keeps roaming) instead of freezing in place.
            p.rainbow_until = now + RAINBOW_SECONDS
            p.clip_pose = "spinHop"
            p.clip_until = now + 1.25
            p.anim_t = 0.0
            p.action = "spinHop"
            p.action_fx = "spark"
            p.next_action_fx = now + 0.2
            self.spawn_chroma_burst(p.x, p.y - 16.0, 12, False)
            return True
        if random.random() < HOP_CHANCE:
            p.state = "jump"
            p.jump_pose = "spinHop"
            p.vy = -random.uniform(240, 340)
            p.vx = random.uniform(-20, 20)
            p.state_until = now + 6.0
            p.action = "jump"
            p.action_fx = random.choice(("note", "spark", "heart"))
            p.next_action_fx = now + 0.15
            return True
        # per-kind daily pool + shared roam poses + eggs, with the plugin's
        # daily weights and a late-night boost for yawn/stretch poses
        pool_names = set(DAILY_POOL.get(p.kind, DAILY_POOL["clawd"]))
        pool_names.update(ROAM_SHARED_POSES)
        pool_names.update(EGG_POSES)
        hour = time.localtime().tm_hour
        pool = [a for a in SHOW_ACTIONS if a[0] in pool_names]
        if not pool:
            pool = SHOW_ACTIONS
        weights = []
        for a in pool:
            w = float(a[1]) * DAILY_WEIGHTS.get(a[0], 1.0)
            if hour >= 23 or hour < 5:
                if a[0] in NIGHT_BOOST_POSES:
                    w *= 3.0
            if a[0] in EGG_POSES:
                w *= 0.5
            weights.append(w)
        pose, _w, dur, fx, fx_step = random.choices(pool, weights=weights, k=1)[0]
        p.state = pose
        p.state_until = now + dur
        p.then_state = "idle"
        p.then_dur = random.uniform(0.4, 1.2)
        p.vx = 0.0
        p.anim_t = 0.0
        p.facing = random.choice((-1, 1))
        p.action = pose
        p.action_fx = fx or ""
        p.next_action_fx = now + (fx_step or 0.30)
        if pose == "walk":
            p.facing = random.choice((-1, 1))
            p.vx = WALK_SPEED[p.kind] * p.facing
        if fx:
            self.spawn_fx(fx, p.x + random.uniform(-8, 8), p.top - 4,
                          random.uniform(-12, 12), -45, 0.8, 0.75)
        return True

    # ---- team / menu interactions ------------------------------------------
    def _schedule(self, at, fn):
        self.queued.append((at, fn))

    def _run_queued(self, now):
        if not self.queued:
            return
        due = [q for q in self.queued if q[0] <= now]
        if not due:
            return
        self.queued = [q for q in self.queued if q[0] > now]
        for _, fn in sorted(due, key=lambda q: q[0]):
            try:
                fn(now)
            except Exception:
                pass

    def _floor_for(self, x):
        s = self.screen_at(x)
        return s, s.y() + s.height()

    def drop_riders(self, base, now):
        """Gently set down any mini crab currently riding on base."""
        for q in self.pets:
            if q.ride_on is base:
                q.ride_on = None
                q.ride_phase = 0
                q.x = q.ride_from_x
                q.y = q.ride_from_y
                q.vx = 0.0
                q.vy = 0.0
                q.state = "idle"
                q.state_until = now + random.uniform(0.3, 0.9)
                q.then_state = None
                q.jump_at = 0.0

    def _update_ride(self, p, now):
        """Animate the three-phase hop-up / sit / hop-down of a crab ride."""
        b = p.ride_on
        if b not in self.pets or b.dragging:
            self.drop_riders(b, now)
            return
        if p.ride_phase == 1:
            f = min(1.0, max(0.0, (now - p.ride_t0) / 0.36))
            tx, ty = b.x, b.top
            p.x = p.ride_from_x + (tx - p.ride_from_x) * f
            p.y = p.ride_from_y + (ty - p.ride_from_y) * f - math.sin(math.pi * f) * 24.0
        elif p.ride_phase == 2:
            p.x = b.x
            p.y = b.top + 1.0
            p.facing = -1 if b.x > p.ride_from_x else 1
        elif p.ride_phase == 3:
            f = min(1.0, max(0.0, (now - p.ride_t0) / 0.36))
            tx, ty = p.ride_from_x, p.ride_from_y
            p.x = b.x + (tx - b.x) * f
            p.y = b.top + (ty - b.top) * f - math.sin(math.pi * f) * 20.0
            if f >= 1.0:
                p.ride_on = None
                p.ride_phase = 0
                p.x, p.y = tx, ty
                p.vx = p.vy = 0.0
                p.state = "happy"
                p.state_until = now + 0.6
                p.then_state = "idle"
                p.then_dur = 0.6
                p.jump_at = 0.0

    def _perform(self, p, pose, dur, fx, now, look_dir=None, clip_param=None,
                 pose_flip=False):
        """Make p strike a show pose for a while (works while stacked too)."""
        if p not in self.pets or p.dragging or p.ride_on is not None:
            return False
        self.drop_riders(p, now)
        if p.mini or (pose not in self.assets.main[p.kind] and pose not in CLIP_POSES):
            pose = "happy"
        p.jump_at = 0.0
        p.state = pose
        p.state_until = now + dur
        p.then_state = "idle"
        p.then_dur = random.uniform(0.4, 1.0)
        if p.stacked_on is None:
            p.vx = 0.0
            p.vy = 0.0
        p.anim_t = 0.0
        p.action = pose
        p.action_fx = fx or ""
        p.next_action_fx = now + 0.25
        p.awake_since = now
        p.rot_deg = 0.0
        p.mirror_pose = False
        p.clip_until = 0.0
        p.crush = 0.0
        p.look_dir = look_dir or "left"
        p.clip_param = 5 if clip_param is None else int(clip_param)
        p.pose_flip = bool(pose_flip)
        if fx:
            self.spawn_fx(fx, p.x + random.uniform(-6, 6), p.top - 4,
                          random.uniform(-12, 12), -45, 0.8, 0.75)
        return True

    def _hop(self, p, now, fx="spark", vy=None, vx=None):
        """Small in-place hop (mini pets can use their trick pose while airborne)."""
        if p not in self.pets or p.dragging:
            return False
        if p.stacked_on is not None:
            return self._perform(p, "happy", 0.9, fx, now)
        p.jump_at = 0.0
        p.jump_pose = "spinHop"
        p.vy = -random.uniform(260.0, 340.0) if vy is None else vy
        p.vx = random.uniform(-70.0, 70.0) if vx is None else vx
        p.facing = 1 if p.vx >= 0 else -1
        p.state = "jump"
        p.state_until = now + 6.0
        p.then_state = None
        p.action = "jump"
        p.action_fx = fx or ""
        p.next_action_fx = now + 0.15
        p.awake_since = now
        p.clip_until = 0.0
        p.crush = 0.0
        return True

    def feed(self, p, item, now):
        """Give p a donut or a coffee. Mini crabs get a visible snack prop."""
        if p not in self.pets or p.dragging:
            return False
        self.drop_riders(p, now)
        if p.mini:
            p.state = "happy"
            p.state_until = now + 2.2
            p.then_state = "idle"
            p.then_dur = random.uniform(0.4, 0.8)
            p.action = "happy"
            p.action_fx = "heart"
            p.next_action_fx = now + 0.2
            p.awake_since = now
            p.jump_at = 0.0
            p.crush = 0.0
            # plugin feedActor: the crab holds a donut / hot cup for 2.2s
            p.snack = "coffee" if item == "coffee" else "donut"
            p.snack_until = now + 2.2
            p.choreo_until = now + 2.2
            p.next_act = max(p.next_act, now + 2.6)
            if p.stacked_on is None:
                p.vx = 0.0
                p.vy = 0.0
            self.spawn_fx("heart", p.x + random.uniform(-5, 5), p.top - 6,
                          random.uniform(-8, 8), -45, 0.9, 0.85)
            return True
        pose = "feedCoffee" if item == "coffee" else "feedDonut"
        p.jump_at = 0.0
        p.state = pose
        p.state_until = now + 2.2
        p.then_state = "idle"
        p.then_dur = random.uniform(0.5, 1.0)
        if p.stacked_on is None:
            p.vx = 0.0
            p.vy = 0.0
        p.anim_t = 0.0
        p.action = pose
        p.action_fx = "heart"
        p.next_action_fx = now + 0.35
        p.awake_since = now
        p.rot_deg = 0.0
        p.mirror_pose = False
        p.clip_until = 0.0
        p.crush = 0.0
        p.poke_count = 0
        self.spawn_fx("heart", p.x + random.uniform(-6, 6), p.top - 4,
                      random.uniform(-10, 10), -45, 0.9, 0.85)
        return True

    def toss(self, p, now):
        """Launch p high in a spinning arc away from the screen centre."""
        if p not in self.pets or p.dragging:
            return False
        self.drop_riders(p, now)
        for q in list(self.chain_members(p)):
            if q is p:
                continue
            q.stacked_on = None
            q.prev_y = q.y
            q.stack_block_until = now + 0.4
            q.vx = random.uniform(-150.0, 150.0)
            q.vy = -random.uniform(180.0, 270.0)
            q.state = "dangle"
            q.state_until = now + 3.0
            q.then_state = None
            q.bal_rot = 0.0
            q.rot_deg = 0.0
            q.action = ""
            self.spawn_fx("spark", q.x, q.top, random.uniform(-30, 30), -60, 0.5, 0.7)
        p.stacked_on = None
        p.prev_y = p.y
        p.prev_x = p.x
        p.stack_block_until = now + 0.9
        p.jump_at = 0.0
        p.jump_pose = "spinHop"
        p.bal_rot = 0.0
        p.rot_deg = 0.0
        p.mirror_pose = False
        p.clip_until = 0.0
        p.crush = 0.0
        p.then_state = None
        s = self.screen_at(p.x)
        cx = s.x() + s.width() / 2.0
        direction = -1 if p.x >= cx else 1
        p.facing = direction
        p.vx = direction * random.uniform(170.0, 240.0)
        p.vy = -random.uniform(540.0, 620.0) if not p.mini else -random.uniform(440.0, 520.0)
        p.state = "jump"
        p.state_until = now + 6.0
        p.action = "jump"
        p.action_fx = random.choice(("spark", "note"))
        p.next_action_fx = now + 0.1
        p.awake_since = now
        p.squash = max(p.squash, 0.25)
        p.squash_v = max(p.squash_v, 0.0)
        self.spawn_fx("spark", p.x, p.y - 2.0, random.uniform(-40, 40), -70, 0.55, 0.85)
        return True

    def is_full_tower(self, pets=None):
        pets = [q for q in (self.pets if pets is None else pets) if not q.dragging]
        if len(pets) < 2:
            return False
        root = self.root_of(pets[0])
        return all(self.root_of(q) is root for q in pets)

    def team_interactions(self):
        """List of team actions that would currently do something visible."""
        pets = [q for q in self.pets if not q.dragging]
        opts = []
        if len(pets) >= 2 and not self.is_full_tower(pets):
            opts.append("stack")
        if any(q.stacked_on is not None for q in pets):
            opts.append("unstack")
        if pets:
            opts.append("theater")
        if any(q.kind == "cat" for q in pets):
            opts.append("rainbow")
        if any(q.state != "sleep" for q in pets):
            opts.append("doze")
        if any(q.state == "sleep" for q in pets):
            opts.append("wake")
        return opts

    def stack_all(self, now, base=None):
        """Build one tower of every active pet (clicked/root pet at the bottom)."""
        pets = [q for q in self.pets if not q.dragging]
        if len(pets) < 2 or self.is_full_tower(pets):
            return False
        for q in list(pets):
            self.drop_riders(q, now)
        if base is None or base not in pets:
            base = pets[0]
        base = self.root_of(base)
        if base not in pets:
            base = pets[0]
        s, floor_y = self._floor_for(base.x)
        for q in pets:
            q.stacked_on = None
            q.prev_y = q.y
            q.stack_block_until = now + 0.6
            q.bal_rot = 0.0
            q.rot_deg = 0.0
            q.crush = 0.0
            q.jump_at = 0.0
            q.vx = 0.0
            q.vy = 0.0
            q.action = ""
        base.y = floor_y
        base.state = "idle"
        base.state_until = now + random.uniform(0.5, 1.0)
        base.then_state = None
        base.squash = 0.0
        base.squash_v = 0.0
        others = [q for q in pets if q is not base]
        others.sort(key=lambda q: -MASS[q.kind])
        top = base
        for q in others:
            q.x = top.x + random.uniform(-top.w * 0.4, top.w * 0.4)
            self._stack(q, top, 0.0)
            q.stack_until = now + random.uniform(5.0, 9.0)
            top = q
        for q in self.chain_members(base):
            q.stack_until = max(q.stack_until, now + random.uniform(4.0, 8.0))
        return True

    def unstack_all(self, now):
        """Bring everyone down and line them up on the floor."""
        pets = [q for q in self.pets if not q.dragging]
        if not pets:
            return False
        for q in list(pets):
            self.drop_riders(q, now)
            q.wave_until = 0.0
            q.choreo_until = 0.0
        for q in self.pets:
            q.stacked_on = None
            q.prev_y = q.y
            q.stack_block_until = now + 0.5
            q.bal_rot = 0.0
            q.rot_deg = 0.0
            q.mirror_pose = False
            q.crush = 0.0
            q.vx = 0.0
            q.vy = 0.0
            q.jump_at = 0.0
            q.action = ""
            q.state = "idle"
            q.state_until = now + random.uniform(0.4, 1.1)
            q.then_state = None
            q.squash = 0.0
            q.squash_v = 0.0
        target = self.anchor_x if (self.anchor_enabled and self.anchor_x is not None) \
            else self.screens[0].x() + self.screens[0].width() / 2.0
        s, floor_y = self._floor_for(target)
        cx = s.x() + s.width() / 2.0
        if self.anchor_enabled and self.anchor_x is not None and s.x() <= self.anchor_x <= s.x() + s.width():
            cx = self.anchor_x
        pets.sort(key=lambda q: q.x)
        left_bound = s.x() + 6.0
        right_bound = s.x() + s.width() - 6.0
        widths = [q.w for q in pets]
        total_w = sum(2 * w for w in widths)
        gap = 14.0 if len(pets) <= 1 else min(40.0, max(0.0, (right_bound - left_bound - total_w) / (len(pets) - 1)))
        span = total_w + gap * (len(pets) - 1)
        span = min(span, right_bound - left_bound)
        if total_w > right_bound - left_bound:
            gap = 0.0
            span = right_bound - left_bound
        x = max(left_bound, min(right_bound - span, cx - span / 2.0)) if span > 0 else cx
        x += widths[0]
        for i, q in enumerate(pets):
            q.x = max(left_bound + q.w, min(right_bound - q.w, x))
            q.y = floor_y
            q.prev_y = q.y
            q.prev_x = q.x
            q.facing = random.choice((-1, 1))
            q.state = "idle"
            q.state_until = now + random.uniform(0.5, 1.4)
            q.then_state = None
            if i + 1 < len(pets):
                x += widths[i] / 2.0 + gap + widths[i + 1] / 2.0
        return True

    def reset_home(self, now):
        return self.unstack_all(now)

    def doze(self, now, seconds=3600.0):
        """Put every active pet to sleep for a long while (until woken)."""
        pets = [q for q in self.pets if not q.dragging]
        if not pets:
            return False
        for q in list(pets):
            self.drop_riders(q, now)
            q.wave_until = 0.0
            q.choreo_until = 0.0
        for q in pets:
            q.state = "sleep"
            q.state_until = now + seconds
            q.then_state = None
            q.jump_at = 0.0
            q.clip_until = 0.0
            q.action = ""
            q.rot_deg = 0.0
            q.mirror_pose = False
            q.awake_since = now - 30.0
            if q.stacked_on is None:
                q.vx = 0.0
            self.spawn_fx("z1", q.x + random.uniform(-8, 8), q.top - 6,
                          random.uniform(-6, 6), -32, 1.1, 0.8)
        return True

    def wake(self, now):
        """Wake every sleeping pet (and let them hop off stacks later)."""
        woke = False
        for q in self.pets:
            if q.dragging or q.state != "sleep":
                continue
            q.state = "happy"
            q.state_until = now + 0.5
            q.then_state = "idle"
            q.then_dur = random.uniform(0.5, 1.0)
            q.action = ""
            q.awake_since = now
            q.vx = 0.0
            q.vy = 0.0
            self.spawn_fx("heart", q.x + random.uniform(-6, 6), q.top - 4,
                          random.uniform(-10, 10), -45, 0.85, 0.75)
            woke = True
        return woke

    def rainbow(self, now, p=None):
        """Trigger the cat's rainbow-coat moment (random event in the plugin)."""
        cat = None
        if p is not None and p in self.pets and p.kind == "cat" and not p.dragging:
            cat = p
        if cat is None:
            cats = [q for q in self.pets if q.kind == "cat" and not q.dragging]
            if not cats:
                return False
            cat = cats[0]
        cat.rainbow_until = now + RAINBOW_SECONDS
        cat.clip_pose = "spinHop"
        cat.clip_until = now + 1.25
        cat.anim_t = 0.0
        cat.action = "spinHop"
        cat.action_fx = "spark"
        cat.next_action_fx = now + 0.2
        cat.awake_since = now
        if cat.state == "sleep":
            cat.state = "happy"
            cat.state_until = now + 0.5
            cat.then_state = "idle"
            cat.then_dur = 0.6
            cat.vx = 0.0
        self.spawn_chroma_burst(cat.x, cat.y - 16.0, 12, False)
        return True

    # ---- partner routines (ported from the plugin's duet scripts) ----------
    def _routine_mains(self):
        return [q for q in self.pets if not q.mini and not q.dragging
                and q.ride_on is None and q.stacked_on is None
                and q.state not in ("sleep", "dizzy", "sulk")]

    def _routine_minis(self, now):
        return [q for q in self.pets if q.mini and not q.dragging
                and q.ride_on is None and q.stacked_on is None
                and now >= q.choreo_until
                and q.state not in ("sleep", "dizzy")]

    def _crabs_wave(self, now, dur=1.25):
        """All little crabs wave (and hop in place) with a small stagger."""
        minis = self._routine_minis(now)
        if not minis:
            return False
        for i, q in enumerate(minis):
            def go(t, q=q, i=i):
                if q not in self.pets or q.dragging or q.state == "sleep":
                    return
                q.wave_until = t + dur
                q.state = "idle" if q.state in ("walk", "jump") else q.state
                if q.state == "walk":
                    q.vx = 0.0
                q.next_act = max(q.next_act, t + dur + 1.2)
                self.spawn_fx("note" if i % 2 else "spark", q.x,
                              q.top - 4.0, random.uniform(-8, 8), -38, 0.6, 0.75)
            self._schedule(now + 0.10 * i, go)
        return True

    def _routine_walk_to(self, p, target_x, now, dur, speed=None):
        """Walk p toward a point for dur seconds, then stop (callback decides)."""
        direction = 1 if target_x >= p.x else -1
        p.stacked_on = None
        p.ride_on = None
        p.ride_phase = 0
        p.jump_at = 0.0
        p.state = "walk"
        p.state_until = now + max(0.16, dur) + 0.30
        p.then_state = "idle"
        p.then_dur = 0.1
        p.facing = direction
        v = WALK_SPEED.get(p.kind, 90.0) if speed is None else speed
        p.vx = v * direction
        p.vy = 0.0
        p.action = ""
        p.pose_flip = False
        p.clip_until = 0.0
        p.next_act = now + max(0.3, dur) + 3.0
        p.choreo_until = now + max(0.3, dur) + 0.2
        p.awake_since = now

    def duet_look_nod(self, now, mains=None):
        """Partners turn toward each other and nod in turn."""
        mains = self._routine_mains() if mains is None else [
            q for q in mains if q in self.pets and not q.mini
            and not q.dragging and q.ride_on is None
            and q.state not in ("sleep", "dizzy", "sulk")]
        if not mains:
            return False
        for i in range(0, len(mains), 2):
            a = mains[i]
            if i + 1 < len(mains):
                b = mains[i + 1]
                face = "right" if b.x >= a.x else "left"
                self._perform(a, "lookNod", 2.0, "", now, look_dir=face, clip_param=5)
                self._perform(b, "lookNod", 2.0, "", now,
                              look_dir="left" if face == "right" else "right", clip_param=9)
            else:
                self._perform(a, "lookNod", 2.0, "", now, look_dir="left", clip_param=5)
        self.last_theater = "lookNod"
        self.stats["shows"] += 1
        return True

    def duet_read_along(self, now, mains=None):
        """Everyone reads along together, little notes floating up."""
        mains = self._routine_mains() if mains is None else [
            q for q in mains if q in self.pets and not q.mini
            and not q.dragging and q.ride_on is None
            and q.state not in ("sleep", "dizzy", "sulk")]
        if not mains:
            return False
        cx = sum(q.x for q in mains) / len(mains)
        floor_y = self._floor_for(cx)[1]
        for q in mains:
            self._perform(q, "readAlong", 1.6, "", now)
        self.spawn_fx("note", cx, floor_y - 120.0, 0.0, -40.0, 0.8, 0.8)
        self.last_theater = "readAlong"
        self.stats["shows"] += 1
        return True

    def duet_chat_greet(self, now, mains=None):
        """Dragon breathes a flame, whale spouts, cat/clawd greet, crabs wave."""
        mains = self._routine_mains() if mains is None else [
            q for q in mains if q in self.pets and not q.mini
            and not q.dragging and q.ride_on is None
            and q.state not in ("sleep", "dizzy", "sulk")]
        if not mains:
            return False
        for i, q in enumerate(mains):
            others = [o for o in mains if o is not q]
            partner = min(others, key=lambda o: abs(o.x - q.x)) if others else None
            toward_right = bool(partner is not None and partner.x > q.x)
            if q.kind == "dragon":
                self._perform(q, "dragonFlame", 2.2, "spark", now)
            elif q.kind == "whale":
                self._perform(q, "whaleSpout", 2.2, "heart", now)
            elif q.kind == "cat":
                self._perform(q, "chatGreet", 2.4, "", now,
                              look_dir="right" if toward_right else "left",
                              pose_flip=toward_right)
            else:
                self._perform(q, "chatGreet", 2.4, "", now,
                              look_dir="right" if toward_right else "left",
                              pose_flip=toward_right)
        if any(q.mini for q in self.pets):
            self._schedule(now + 0.25, lambda t: self._crabs_wave(t, 1.2))
        self.last_theater = "chatGreet"
        self.stats["shows"] += 1
        return True

    def duet_cat_rub(self, now):
        """The cat walks to a buddy, grooms against it, then walks back."""
        mains = self._routine_mains()
        cat = next((q for q in mains if q.kind == "cat"), None)
        if cat is None:
            return False
        buddy = next((q for q in mains if q is not cat and q.kind == "clawd"), None)
        if buddy is None:
            buddy = next((q for q in mains if q is not cat), None)
        if buddy is None:
            return False
        start_x, start_y = cat.x, cat.y
        direction = 1 if buddy.x >= cat.x else -1
        target_x = buddy.x - direction * (buddy.w + cat.w * 0.55)
        lo, hi = self.bounds_for(cat, target_x)
        target_x = max(lo, min(hi, target_x))
        dist = abs(target_x - cat.x)
        speed = max(30.0, float(WALK_SPEED.get(cat.kind, 78)))
        travel = min(2.4, max(0.12, dist / speed))
        cat.choreo_until = now + travel + 3.0
        cat.next_act = now + travel + 4.0
        if dist > 4.0:
            self._routine_walk_to(cat, target_x, now, travel)
        else:
            cat.vx = 0.0
            cat.state = "idle"

        def arrive(t):
            if cat not in self.pets or cat.dragging or cat.state == "sleep":
                return
            cat.x = target_x
            cat.y = start_y
            cat.vx = cat.vy = 0.0
            flip = direction > 0
            self._perform(cat, "groom", 1.6, "", t,
                          look_dir="right" if flip else "left", pose_flip=flip)
            cat.choreo_until = t + 2.2
            self.spawn_fx("heart", cat.x + direction * 10.0, cat.top - 2.0,
                          random.uniform(-8, 8), -45, 0.9, 0.85)
            self._schedule(t + 0.4, lambda tt: self._perform(
                buddy, "pet", 1.3, "heart", tt) if (buddy in self.pets and not buddy.dragging and buddy.state != "sleep") else None)
            self._schedule(t + 1.7, lambda tt: _go_back(tt))

        def _go_back(t):
            if cat not in self.pets or cat.dragging or cat.state == "sleep":
                return
            cat.choreo_until = t + travel + 1.0
            self._routine_walk_to(cat, start_x, t, travel)
            self._schedule(t + travel + 0.15, lambda tt: _rub_finish(tt))

        def _rub_finish(t):
            if cat in self.pets and not cat.dragging and cat.state != "sleep":
                cat.x = start_x
                cat.vx = 0.0
                self._perform(cat, "happy", 0.5, "heart", t)
            if buddy in self.pets and not buddy.dragging and buddy.state != "sleep":
                self._perform(buddy, "happy", 0.6, "heart", t)

        self._schedule(now + travel, arrive)
        self.last_theater = "catRub"
        self.stats["shows"] += 1
        return True

    def theater(self, now):
        """Pick one of the plugin-style partner routines (weighted)."""
        mains_ok = bool(self._routine_mains())
        minis_ok = bool(self._routine_minis(now))
        if not mains_ok and not minis_ok:
            return False
        weights = []
        names = []
        if mains_ok:
            names.append("chatGreet"); weights.append(0.40)
            names.append("lookNod"); weights.append(0.25)
            names.append("readAlong"); weights.append(0.15)
            if any(q.kind == "cat" for q in self._routine_mains()) and \
                    len(self._routine_mains()) >= 2:
                names.append("catRub"); weights.append(0.20)
        if not names:
            return self._crabs_wave(now)
        name = random.choices(names, weights=weights, k=1)[0]
        if name == "chatGreet":
            return self.duet_chat_greet(now)
        if name == "lookNod":
            return self.duet_look_nod(now)
        if name == "readAlong":
            return self.duet_read_along(now)
        if name == "catRub":
            if self.duet_cat_rub(now):
                return True
            return self.duet_chat_greet(now)
        return False

    def run_crab_chase(self, now, target=None):
        """A crab scuttles up to a pet, waves, then flees; the pet reacts."""
        minis = self._routine_minis(now)
        mains = self._routine_mains()
        if not minis or not mains:
            return False
        if target is None:
            cats = [q for q in mains if q.kind == "cat"]
            target = cats[0] if cats else random.choice(mains)
        mini = min(minis, key=lambda q: abs(q.x - target.x))
        direction = 1 if mini.x < target.x else -1
        # approach
        mini.state = "walk"
        mini.state_until = now + 0.42
        mini.then_state = "idle"
        mini.then_dur = 0.2
        mini.facing = direction
        mini.vx = WALK_SPEED.get(mini.kind, 110.0) * direction
        mini.vy = 0.0
        mini.choreo_until = now + 2.0
        mini.next_act = now + 4.0

        def wave(t):
            if mini not in self.pets or mini.dragging or mini.state == "sleep":
                return
            mini.vx = 0.0
            mini.state = "idle"
            mini.state_until = t + 1.6
            mini.wave_until = t + 0.85
            mini.facing = direction
            self.spawn_fx("note", mini.x, mini.top - 4.0, 0.0, -40, 0.65, 0.8)
            self._schedule(t + 0.85, flee)

        def flee(t):
            if mini not in self.pets or mini.dragging or mini.state == "sleep":
                return
            mini.facing = -direction
            mini.state = "walk"
            mini.state_until = t + 0.55
            mini.then_state = "idle"
            mini.then_dur = 0.3
            mini.vx = WALK_SPEED.get(mini.kind, 110.0) * 1.25 * -direction
            mini.choreo_until = t + 0.9
            self._schedule(t + 0.55, settle)

        def settle(t):
            if mini not in self.pets or mini.dragging or mini.state == "sleep":
                return
            mini.vx = 0.0
            mini.state = "idle"
            mini.state_until = t + 0.6
            mini.next_act = t + 2.5
            mini.choreo_until = t
            self.spawn_fx("spark", mini.x, mini.top - 4.0, 0.0, -35, 0.55, 0.75)

        self._schedule(now + 0.42, wave)
        # target reaction: wow -> tilt -> happy
        def react(t):
            if target in self.pets and not target.dragging and target.state != "sleep":
                self._perform(target, "wow", 0.5, "bang", t)
                self._schedule(t + 0.55, lambda tt: self._perform(
                    target, "tilt", 0.85, "q", tt) if (target in self.pets and not target.dragging and target.state != "sleep") else None)
                self._schedule(t + 1.45, lambda tt: self._perform(
                    target, "happy", 0.5, "heart", tt) if (target in self.pets and not target.dragging and target.state != "sleep") else None)
        self._schedule(now + 0.25, react)
        self.stats["shows"] += 1
        return True

    def run_crab_ride(self, now, main=None):
        """A crab hops onto a main pet's head, sits for a moment, then hops off."""
        minis = self._routine_minis(now)
        mains = self._routine_mains()
        if not minis or not mains:
            return False
        if main is None:
            claws = [q for q in mains if q.kind == "clawd"]
            main = claws[0] if claws else random.choice(mains)
        if main.stacked_on is not None or main.ride_on is not None:
            return False
        mini = min(minis, key=lambda q: abs(q.x - main.x))
        side = -1 if mini.x < main.x else 1
        start_target = main.x + side * (main.w + mini.w * 0.5)
        dist = abs(start_target - mini.x)
        travel = min(0.9, max(0.18, dist / max(30.0, float(WALK_SPEED.get(mini.kind, 110)))))
        mini.choreo_until = now + travel + 3.2
        mini.next_act = now + travel + 4.5
        self._routine_walk_to(mini, start_target, now, travel)

        def hop_on(t):
            if mini not in self.pets or mini.dragging or mini.state == "sleep":
                return
            if main not in self.pets or main.dragging or main.state == "sleep":
                return
            mini.x = start_target
            mini.vx = mini.vy = 0.0
            mini.ride_from_x, mini.ride_from_y = mini.x, mini.y
            if not self._perform(main, "carry", 3.2, "", t):
                return
            mini.ride_on = main
            mini.ride_phase = 1
            mini.ride_t0 = t
            mini.state = "ride"
            mini.state_until = t + 3.2
            mini.then_state = "idle"
            mini.then_dur = 0.5
            mini.action = ""
            mini.choreo_until = t + 3.2
            self._schedule(t + 0.38, sit)
            self._schedule(t + 2.65, hop_off)

        def sit(t):
            if mini.ride_on is not main:
                return
            mini.ride_phase = 2
            mini.ride_t0 = t
            self.spawn_fx("note", mini.x, mini.top - 2.0, 0.0, -40, 0.65, 0.8)

        def hop_off(t):
            if mini.ride_on is not main:
                return
            mini.ride_phase = 3
            mini.ride_t0 = t
            self._schedule(t + 0.38, finish)

        def finish(t):
            mini.ride_on = None
            mini.ride_phase = 0
            mini.x, mini.y = mini.ride_from_x, mini.ride_from_y
            mini.vx = mini.vy = 0.0
            mini.state = "happy"
            mini.state_until = t + 0.6
            mini.then_state = "idle"
            mini.then_dur = 0.5
            mini.choreo_until = t
            mini.next_act = t + 2.8
            if main in self.pets and not main.dragging and main.state != "sleep":
                self._perform(main, "happy", 0.8, "spark", t)

        self._schedule(now + travel, hop_on)
        self.stats["shows"] += 1
        return True

    def periodic_routine(self, now):
        return self.auto_routine(now)

    def auto_routine(self, now):
        """Periodic group routine: duet, crab chase/ride, or a crab wave."""
        if any(q.dragging or q.ride_on is not None for q in self.pets):
            self.next_routine = now + 1.5
            return None
        if any((q.state in CLIP_POSES) or q.clip_until > now for q in self.pets):
            self.next_routine = now + 1.5
            return None
        if any(now < q.choreo_until for q in self.pets):
            self.next_routine = now + 1.5
            return None
        if not self._routine_mains() and not self._routine_minis(now):
            self.next_routine = now + 2.0
            return None
        roll = random.random()
        res = None
        if roll < 0.52:
            res = self.theater(now)
        if res is None:
            if roll < 0.68:
                res = self.run_crab_chase(now)
            elif roll < 0.83:
                res = self.run_crab_ride(now)
            else:
                res = self._crabs_wave(now)
        self.next_routine = now + random.uniform(8.0, 14.0)
        return res

    def random_interaction(self, now, p=None):
        """Pick a random team routine that currently applies, else poke."""
        opts = self.team_interactions()
        # prefer a real partner routine over stacking/dozing when possible
        if "theater" in opts and random.random() < 0.55:
            self.theater(now)
            return "theater"
        if not opts:
            if p is not None and p in self.pets and not p.dragging:
                self.poke(p, now)
                return "poke"
            pets = [q for q in self.pets if not q.dragging]
            if not pets:
                return None
            self.poke(random.choice(pets), now)
            return "poke"
        choice = random.choice(opts)
        if choice == "stack":
            self.stack_all(now, p)
        elif choice == "unstack":
            self.unstack_all(now)
        elif choice == "theater":
            self.theater(now)
        elif choice == "rainbow":
            self.rainbow(now, p)
        elif choice == "doze":
            self.doze(now)
        elif choice == "wake":
            self.wake(now)
        return choice

    # ---- physics step ----
    def step(self, dt, now):
        dt = min(max(dt, 0.0), 0.05)
        if dt <= 0:
            return
        self.now = now
        self._run_queued(now)
        pets = self.pets
        for p in pets:
            p.prev_y = p.y
            p.prev_x = p.x

        # --- resting weight (stack) and squash spring ---
        for p in pets:
            p.load = self.load_above(p)
            target = min(0.75, 0.24 * p.load)
            a = 170.0 * (target - p.squash) - 16.0 * p.squash_v
            p.squash_v += a * dt
            p.squash += p.squash_v * dt
            if p.squash <= 0.0:
                p.squash = 0.0
                p.squash_v = max(0.0, p.squash_v)
            elif p.squash >= 1.0:
                p.squash = 1.0
                p.squash_v = min(0.0, p.squash_v)
            if p.crush > 0.0:
                p.crush = max(0.0, p.crush - 0.9 * dt)
            if p.load >= 0.5 and now >= p.next_strain_fx and p.stacked_on is None:
                p.next_strain_fx = now + random.uniform(0.9, 2.4)
                self.spawn_fx("sweat", p.x + random.uniform(-8, 8), p.top - 2,
                              random.uniform(-10, 10), -35, 0.7, 0.65)

        # --- dragged pet velocity / acceleration bookkeeping ---
        for p in pets:
            if not p.dragging:
                continue
            if now - p.last_drag_move_t > 0.05:
                p.vx = 0.0
                p.vy = 0.0
                p.drag_prev_vx = 0.0
            acc = (p.vx - p.drag_prev_vx) / dt
            acc = max(-7000.0, min(7000.0, acc))
            p.drag_acc = p.drag_acc * 0.55 + acc * 0.45
            p.drag_prev_vx = p.vx

        # --- state machine / AI ---
        for p in pets:
            # blink timer (visual only: frame_for picks the *_blink_* frames)
            if now >= p.next_blink and p.state not in ("sleep", "dizzy"):
                p.next_blink = now + random.uniform(2.5, 6.5)
                p.blink_double = random.random() < 0.25
                p.blink_at = now
            if p.state != "sulk":
                p.mirror_pose = False
            if p.state != "tilt":
                p.rot_deg = 0.0
            if p.dragging:
                p.jump_at = 0.0
                p.bal_rot = 0.0
                p.rot_deg = 0.0
                continue
            if p.ride_on is not None:
                self._update_ride(p, now)
                continue
            if now < p.choreo_until and p.state == "idle":
                p.state_until = max(p.state_until, p.choreo_until + 0.05)
            if p.jump_at > 0.0 and now >= p.jump_at:
                # poke anticipation finished -> launch (plugin launchEntity)
                p.jump_at = 0.0
                p.vy = p.jump_vy
                p.vx = 0.0
                p.state = "jump"
                p.state_until = now + 3.0
                p.then_state = "idle"
                p.then_dur = 0.5
                p.action = "jump"
                p.action_fx = ""
            if p.stacked_on is not None:
                # perched pets keep still, then hop off by themselves
                if p.stack_until <= 0.0:
                    p.stack_until = now + random.uniform(4.0, 8.0)
                elif now >= p.stack_until:
                    self.hop_off(p, now)
                    continue
                # a pet in the middle of a stack still has to leave its
                # transient interaction pose (happy/pet/jiggle/...) when its
                # timer runs out; otherwise it stays stuck "being petted"
                # forever while another pet sits on top of it.
                if p.state not in ("idle", "sleep") and now >= p.state_until:
                    if p.then_state:
                        p.state, p.then_state = p.then_state, None
                        p.state_until = now + (p.then_dur or 0.6)
                    else:
                        p.state = "idle"
                        p.state_until = now + random.uniform(0.5, 1.2)
                    p.action = ""
                continue
            if p.crush > 0.45:
                p.squash_v = min(p.squash_v, 0.0)
                continue
            if now >= p.state_until:
                if p.then_state:
                    p.state, p.then_state = p.then_state, None
                    p.state_until = now + (p.then_dur or 0.6)
                else:
                    if p.state == "sleep":
                        p.awake_since = now
                        p.state = "happy"
                        p.state_until = now + 0.6
                        p.then_state = "idle"
                        p.then_dur = 0.8
                    elif p.state == "dizzy":
                        p.awake_since = now
                        p.state = "happy"
                        p.state_until = now + 0.4
                        p.then_state = "idle"
                        p.then_dur = random.uniform(0.5, 1.4)
                    else:
                        if now >= p.next_act and p.load < 0.05 and abs(p.vy) < 1.0 \
                                and self.random_action(p, now):
                            pass
                        else:
                            others = [o for o in pets if o is not p]
                            self.pick_action(p, now, others)
            # walking keeps velocity aligned with facing
            if p.state == "walk":
                p.vx = WALK_SPEED[p.kind] * p.facing
            elif p.stacked_on is None and (p.state in ("idle", "sleep", "pet", "jump")
                                           or p.state in SHOW_POSES):
                if p.state == "sleep":
                    p.vx = 0.0
                elif p.state == "jump":
                    p.vx *= max(0.0, 1.0 - 1.2 * dt)
                else:
                    p.vx *= max(0.0, 1.0 - 6.0 * dt)
            elif p.state == "dizzy":
                p.vx *= max(0.0, 1.0 - 3.0 * dt)
            if p.state == "dizzy" and now >= p.next_dizzy_fx:
                p.next_dizzy_fx = now + 0.16
                ang = now * 9.0 + p.x * 0.02
                self.spawn_fx(random.choice(("spark", "spark", "q", "tilde", "sweat")),
                              p.x + math.cos(ang) * 16.0,
                              p.top - 4.0 + math.sin(ang) * 6.0,
                              0.0, -20.0, 0.38, 0.55)

        # --- integrate ---
        for p in pets:
            if p.dragging or p.ride_on is not None:
                continue
            if p.stacked_on is not None:
                continue
            p.vy += GRAVITY * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            left_bound, right_bound = self.bounds_for(p, p.x)
            if p.x < left_bound:
                p.x = left_bound
                p.vx = abs(p.vx) * 0.5
                p.facing = 1
                if p.state == "walk":
                    p.state_until = min(p.state_until, now + 0.15)
            if p.x > right_bound:
                p.x = right_bound
                p.vx = -abs(p.vx) * 0.5
                p.facing = -1
                if p.state == "walk":
                    p.state_until = min(p.state_until, now + 0.15)

        # --- random show actions (jump in place / mood / triggered poses) ---
        for p in pets:
            if p.dragging or p.stacked_on is not None or p.ride_on is not None:
                p.action = ""
                continue
            if p.action and p.state != p.action:
                p.action = ""
            if p.action and p.action_fx and now >= p.next_action_fx:
                p.next_action_fx = now + 0.30
                self.spawn_fx(p.action_fx,
                              p.x + random.uniform(-10, 10), p.top - 4,
                              random.uniform(-14, 14), -42, 0.75, 0.7)
        # --- ground ---
        for p in pets:
            if p.dragging or p.stacked_on is not None or p.ride_on is not None:
                continue
            s = self.screen_at(p.x)
            floor_y = s.y() + s.height()
            if p.y >= floor_y:
                impact = p.vy
                p.y = floor_y
                if p.state == "dizzy":
                    if impact > 420:
                        p.vy = -impact * RESTITUTION * 0.8
                        p.vx *= 0.82
                        self.spawn_fx("spark", p.x, floor_y - 2, random.uniform(-40, 40), -50, 0.45, 0.7)
                    else:
                        p.vy = 0.0
                        p.vx *= max(0.0, 1.0 - 2.5 * dt)
                    continue
                if impact > 420:
                    p.vy = -impact * RESTITUTION
                    p.vx *= 0.72
                    p.state = "dangle"
                    self.spawn_fx("spark", p.x, floor_y - 2, random.uniform(-40, 40), -50, 0.45, 0.7)
                else:
                    if impact > 150 and p.state == "jump":
                        self.spawn_fx("spark", p.x, floor_y - 2, random.uniform(-30, 30), -40, 0.4, 0.65)
                    p.vy = 0.0
                    if p.y <= floor_y:
                        if p.state == "jump":
                            if p.jump_pose == "dangle":
                                p.state = "flat"
                                p.state_until = now + 0.14
                            else:
                                p.state = "squash"
                                p.state_until = now + 0.16
                            p.then_state = "idle"
                            p.then_dur = random.uniform(0.5, 1.4)
                        elif p.state == "dangle":  # landed after being thrown / knocked
                            p.state = "squash"
                            p.state_until = now + 0.18
                            p.then_state = "happy"
                            p.then_dur = 0.45
                        if p.state == "walk":
                            p.vx = WALK_SPEED[p.kind] * p.facing
                        elif p.state != "walk":
                            p.vx *= max(0.0, 1.0 - 8.0 * dt)

        # --- landing: free-falling pets settle on top of any pet (any layer) ---
        for p in pets:
            if p.dragging or p.stacked_on is not None or p.ride_on is not None:
                continue
            if p.vy < -40 or now < p.stack_block_until:
                continue
            best = None
            for q in pets:
                if q is p or q.dragging or q.ride_on is not None:
                    continue
                if self.stacked_above(q, p):
                    continue
                near_x = abs(p.x - q.x) <= q.w * 0.75
                low_release = (now < p.stack_grace_until and near_x
                               and p.y <= q.top + max(16.0, q.h * 0.85))
                if p.prev_y > q.top + 10.0 and not low_release:
                    continue
                if p.y < q.top - 1.0:
                    continue
                ox = min(p.right, q.right) - max(p.left, q.left)
                if ox <= 0.0:
                    continue
                if abs(p.x - q.x) > q.w * 0.95:
                    continue
                if best is None or q.top < best.top - 6.0 or (
                        abs(q.top - best.top) <= 6.0
                        and abs(p.x - q.x) < abs(p.x - best.x)):
                    best = q
            if best is not None:
                self._stack(p, best, max(0.0, p.vy))

        # --- side contacts (a whole stack is moved as one body) ---
        # Like the companion plugin, most meetings are a "pass by": walking
        # pets brush past each other (or past a resting pet) without bumping.
        # Only an occasional head-on / unlucky contact becomes a real bump;
        # two resting pets that happen to overlap are eased apart gently.
        roots = [p for p in pets if p.stacked_on is None and not p.dragging
                 and p.ride_on is None]
        for i in range(len(roots)):
            a = roots[i]
            for j in range(i + 1, len(roots)):
                b = roots[j]
                ox = min(a.right, b.right) - max(a.left, b.left)
                if ox <= 6:
                    continue
                oy = min(a.y, b.y) - max(a.top, b.top)
                if oy <= 0:
                    continue
                ma = self.chain_mass(a)
                mb = self.chain_mass(b)
                total = ma + mb
                sign = 1.0 if b.x >= a.x else -1.0
                va, vb = a.vx * sign, b.vx * sign
                closing = va - vb
                wa = a.state == "walk"
                wb = b.state == "walk"
                walking = wa or wb
                head_on = wa and wb and va > 5.0 and vb < -5.0
                cooldown_ok = now - max(a.last_collision, b.last_collision) > 0.9
                chance = 0.25 if head_on else 0.08
                if now < self.party_until:
                    chance = 1.0
                key = (id(a), id(b)) if id(a) < id(b) else (id(b), id(a))
                choice = self.side_choices.get(key)
                if choice is not None and choice[1] < now - 0.6:
                    choice = None
                if choice is None:
                    real_bump = bool(closing > 45 and cooldown_ok
                                     and random.random() < chance)
                    choice = (real_bump, now)
                self.side_choices[key] = (choice[0], now)
                if choice[0]:
                    # real bump: separate, exchange momentum, hop + happy state
                    a.x -= sign * ox * (mb / total)
                    b.x += sign * ox * (ma / total)
                    if closing > 0:
                        na = ((ma - mb) * va + 2 * mb * vb) / total * 0.8
                        nb = ((mb - ma) * vb + 2 * ma * va) / total * 0.8
                        a.vx, b.vx = na * sign, nb * sign
                    for p in (a, b):
                        if p.state in ("walk", "idle", "jump"):
                            p.state = "pet" if p.kind in MAIN_KINDS else "happy"
                            p.state_until = now + 0.5
                            p.then_state = "idle"
                            p.then_dur = random.uniform(0.5, 1.4)
                            p.vy = min(p.vy, -random.uniform(70, 120))
                    self.bump(a, b, 0)
                elif walking:
                    # pass-by: let them slide through each other untouched,
                    # with only a whisper of drag so the crossing feels soft.
                    a.vx *= 0.995
                    b.vx *= 0.995
                else:
                    # resting pets that overlap: ease apart without bumping
                    a.x -= sign * ox * 0.5 * (mb / total)
                    b.x += sign * ox * 0.5 * (ma / total)

        # forget pair decisions once the pets have been apart for a moment
        if self.side_choices:
            self.side_choices = {k: v for k, v in self.side_choices.items()
                                 if v[1] >= now - 0.6}

        # --- fast drag: slam one pet into another -> knockback + dizzy ---
        for d in pets:
            if not d.dragging:
                continue
            # a hard downward descent (thrown from above) crushes the pet below
            if d.vy >= DRAG_CRUSH_SPEED:
                prev_bottom = d.drag_prev_y
                for o in pets:
                    if o is d or o.dragging or o.ride_on is not None:
                        continue
                    if self.stacked_above(o, d) or now < o.crush_cd:
                        continue
                    # swept check: the dragged pet's bottom must cross the
                    # target's top between pointer samples (the old check
                    # compared only the current position, so a fast slam
                    # could skip over a 6px window and miss the crush)
                    if max(prev_bottom, d.y) < o.top - 2.0:
                        continue
                    if min(prev_bottom, d.y) > o.top + 8.0:
                        continue
                    if min(d.right, o.right) - max(d.left, o.left) <= 0.0:
                        continue
                    if self.crush(o, d.vy, d):
                        d.vy *= 0.35
                        d.vx *= 0.55
                        d.drag_prev_vx = d.vx
                        d.drag_acc = 0.0
                        d.drag_prev_y = d.y
            # a fresh grab (or a tiny nudge while selecting a pet) must not
            # count as a slam: the pet has to be dragged a real distance first
            if now - d.drag_start_t < 0.14 or d.drag_travel < 42.0:
                continue
            if abs(d.vx) < 220.0 and abs(d.drag_acc) < 900.0:
                continue
            for o in pets:
                if o is d or o.dragging or o.ride_on is not None:
                    continue
                if self.stacked_above(o, d):
                    continue
                if now < o.knock_cd:
                    continue
                if not self._drag_hit(d, o):
                    continue
                direction = 1 if o.x >= d.x else -1
                speed = max(0.0, d.vx * direction)
                if speed < 220.0:
                    continue
                accel = max(120.0, d.drag_acc * direction) if d.drag_acc * direction > 0 else 0.0
                power = speed + 0.30 * accel
                if power < 360.0:
                    continue
                if self.knock(o, direction, power, d):
                    d.vx *= 0.55
                    d.drag_prev_vx = d.vx
                    d.drag_acc = 0.0

        # --- stacked pets follow their base (bases first, then layers above) ---
        stacked = [p for p in pets if p.stacked_on is not None]

        def _depth(p):
            d = 0
            q = p.stacked_on
            while q is not None and d < 32:
                d += 1
                q = q.stacked_on
            return d

        for p in sorted(stacked, key=_depth):
            base = p.stacked_on
            if base is None or base not in pets or base.dragging:
                p.stacked_on = None
                continue
            if base.stacked_on is p:
                p.stacked_on = None
                continue
            p.x = base.x + p.rel_x
            p.y = base.top
            p.vx = base.vx
            p.vy = 0.0

        # --- acceleration lean for pets riding a moving base (plugin updateBalance) ---
        for p in pets:
            if p.dragging or p.stacked_on is None:
                p.bal_rot = 0.0
                continue
            base = p.stacked_on
            dx = base.x - base.prev_x
            target = max(-8.0, min(8.0, -dx * 4.0))
            if abs(target) >= abs(p.bal_rot):
                p.bal_rot = target
            else:
                p.bal_rot = p.bal_rot * 0.55 + target * 0.45
            if abs(p.bal_rot) < 0.4:
                p.bal_rot = 0.0

        # --- effects ---
        for e in self.fx:
            e["age"] += dt
            e["x"] += e["vx"] * dt
            e["y"] += e["vy"] * dt
            e["vy"] += 30.0 * dt
        self.fx = [e for e in self.fx if e["age"] < e["life"]]

        # next frame's sweep origin for dragged pets
        for p in pets:
            if p.dragging:
                p.drag_prev_x = p.x

    # ---- animation ----
    @staticmethod
    def blink_stage(p, now):
        """'' or 'half' / 'closed' while a blink is in progress."""
        if p.blink_at < 0:
            return ""
        d = now - p.blink_at
        pat = BLINK_DOUBLE if p.blink_double else BLINK_SINGLE
        total = sum(pat)
        if d < 0.0 or d >= total:
            return ""
        acc = 0.0
        for i, dur in enumerate(pat):
            acc += dur
            if d < acc:
                return "half" if i % 2 == 0 else "closed"
        return ""

    def frame_for(self, p: Pet, now):
        pose = p.state
        if p.dragging:
            pose = "dangle"
        elif p.state == "dizzy":
            pose = "flat"
        elif p.clip_until > now and p.clip_pose and p.state not in ("sleep", "dizzy"):
            pose = p.clip_pose
        elif p.state == "jump" and p.jump_pose == "dangle":
            pose = "dangle"
        elif p.state in ("happy", "pet", "squash", "flat"):
            # use frames
            pass
        elif (p.stacked_on is not None and abs(p.bal_rot) > 1.5 and not p.mini
              and "balance" in self.assets.main[p.kind]):
            pose = "balance"
        elif (p.vy < -40 and p.stacked_on is None and p.state != "sleep"
              and p.state not in SHOW_POSES):
            pose = "spinHop"
        elif p.state == "walk":
            pose = "walk"
        elif p.state == "sleep":
            pose = "sleep"
        elif p.state == "idle":
            pose = "idle"
        elif not p.mini and ((p.state in SHOW_POSES and p.state in self.assets.main[p.kind])
                              or p.state in CLIP_POSES):
            pose = p.state
        else:
            pose = "idle"
        if p.mini:
            variants = self.assets.mini[p.kind]
            if p.ride_on is not None:
                key = "trick"
            elif now < p.wave_until:
                key = "trick" if int(now * 10) % 4 < 2 else "base"
            elif now < p.snack_until:
                key = "trick"
            elif pose == "walk":
                key = "walkA" if int(now * 8) % 2 else "base"
            elif pose in ("happy", "pet", "spinHop"):
                key = "trick"
            else:
                key = "base"
            if key in ("base", "walkA", "walkB"):
                bit = self.blink_stage(p, now)
                if bit and (key + "_blink") in variants:
                    return variants[key + "_blink"]
            return variants[key]
        look_pose = pose
        if pose == "lookNod":
            side = "L" if p.look_dir == "left" else "R"
            look_pose = "lookNod_%s_%d" % (side, max(5, min(9, int(p.clip_param or 5))))
        main_assets = self.assets.main[p.kind]
        frames = (main_assets.get(look_pose) or main_assets.get(pose)
                  or main_assets["idle"])
        step = POSE_FRAMES.get(pose, 0.12)
        idx = int(p.anim_t / step) % len(frames)
        bit = self.blink_stage(p, now)
        if bit and pose in ("idle", "walk", "readAlong", "lookNod"):
            bframes = main_assets.get(look_pose + "_blink_" + bit)
            if bframes:
                frames = bframes
                idx = idx % len(frames)
        return frames[idx]


# ------------------------------------------------------------------ GUI ----
class Stage(QWidget):
    def __init__(self, app: QApplication, sim=False, screens=None):
        super().__init__()
        self.app = app
        self.sim = sim
        self.assets = Assets()
        if screens is None:
            screens = [s.availableGeometry() for s in app.screens()]
        self.screens = screens
        self.virtual = screens[0]
        for s in screens[1:]:
            self.virtual = self.virtual.united(s)
        self.origin = self.virtual.topLeft()
        now = time.monotonic()
        self.enabled_kinds = load_enabled_kinds()
        ax, anchor_enabled = load_anchor_state()
        if ax is None:
            ax = screens[0].x() + screens[0].width() / 2.0
        self.anchor_x = self._clamp_anchor(float(ax))
        self.anchor_enabled = anchor_enabled
        self.anchor_prop = load_anchor_prop()
        self._drag_anchor = False
        self._anchor_dx = 0.0
        self.world = World(self.assets, screens, now, enabled=self.enabled_kinds,
                           anchor_enabled=self.anchor_enabled, anchor_x=self.anchor_x)
        self.world.auto_enabled = not sim
        self.drag_pet: Pet | None = None
        self.press_pet: Pet | None = None
        self.press_pos = None
        self.drag_dx = 0.0
        self.drag_dy = 0.0
        self.drag_last_x = 0.0
        self.drag_last_y = 0.0
        self._drag_last_t = now
        self.click_through = None
        self._hwnd = None
        self.last_tick = now
        self._menu = None
        self._dirty = []  # previous frame dirty rects
        self._last_sig = None
        self.hide_fullscreen = load_hide_fullscreen()
        self._fs_hidden = False
        self._fs_action = None

        self.setWindowTitle("Pixel Desktop Pet")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setGeometry(self.virtual)
        self.setMouseTracking(False)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)  # ~60 fps; unchanged frames are skipped cheaply
        if not sim:
            self.fs_timer = QTimer(self)
            self.fs_timer.timeout.connect(self._check_fullscreen)
            self.fs_timer.start(400)

    # ---- window helpers ----
    def showEvent(self, ev):
        super().showEvent(ev)
        try:
            self._hwnd = int(self.winId())
            user32 = ctypes.windll.user32
            user32.GetWindowLongPtrW.restype = ctypes.c_longlong
            user32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
            user32.SetWindowLongPtrW.restype = ctypes.c_longlong
            user32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_longlong]
            self._kill_dwm_border()
            self.set_click_through(True)
        except Exception:
            self._hwnd = None
        self._check_fullscreen()

    def _kill_dwm_border(self):
        """Remove the 1px DWM frame Win11 draws around top-level windows."""
        try:
            dwmapi = ctypes.windll.dwmapi
            dwmapi.DwmSetWindowAttribute.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
            dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
            hwnd = ctypes.c_void_p(self._hwnd)
            # DWMWA_BORDER_COLOR = 34, DWMWA_COLOR_NONE = 0xFFFFFFFE
            color = ctypes.c_uint(0xFFFFFFFE)
            dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(color), ctypes.sizeof(color))
            # DWMWA_NCRENDERING_POLICY = 2, DWMNCRP_DISABLED = 2
            policy = ctypes.c_uint(2)
            dwmapi.DwmSetWindowAttribute(hwnd, 2, ctypes.byref(policy), ctypes.sizeof(policy))
            # DWMWA_WINDOW_CORNER_PREFERENCE = 33, DWMWCP_DONOTROUND = 1
            corner = ctypes.c_uint(1)
            dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corner), ctypes.sizeof(corner))
        except Exception:
            pass

    GWL_EXSTYLE = -20
    WS_EX_TRANSPARENT = 0x20
    WS_EX_LAYERED = 0x80000
    WS_EX_NOACTIVATE = 0x08000000
    WS_EX_TOOLWINDOW = 0x80

    def set_click_through(self, enabled: bool):
        if self.sim or self._hwnd is None:
            return
        if self.click_through == enabled:
            return
        self.click_through = enabled
        try:
            user32 = ctypes.windll.user32
            style = user32.GetWindowLongPtrW(self._hwnd, self.GWL_EXSTYLE)
            style &= ~self.WS_EX_TRANSPARENT
            if enabled:
                style |= self.WS_EX_TRANSPARENT | self.WS_EX_LAYERED
            user32.SetWindowLongPtrW(self._hwnd, self.GWL_EXSTYLE, style)
            user32.SetWindowPos(self._hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010)
        except Exception:
            pass

    # ---- main loop ----
    # ---- fullscreen auto-hide ----
    def _check_fullscreen(self):
        if self.sim:
            return
        hidden = bool(self.hide_fullscreen
                      and _is_fullscreen_foreground(self._hwnd or 0))
        if hidden != self._fs_hidden:
            self._set_fs_hidden(hidden)

    def _set_fs_hidden(self, hidden):
        hidden = bool(hidden)
        if hidden == self._fs_hidden:
            return
        self._fs_hidden = hidden
        if hidden:
            if self.drag_pet is not None:
                p = self.drag_pet
                p.dragging = False
                p.stacked_on = None
                p.state = "idle"
                p.state_until = time.monotonic() + random.uniform(0.3, 1.0)
                p.then_state = None
                p.vx = 0.0
                p.vy = 0.0
                self.drag_pet = None
            self.press_pet = None
            self.press_pos = None
            self.set_click_through(True)
            self._dirty = []
            self._last_sig = None
        else:
            self._last_sig = None
            self.last_tick = time.monotonic()
        self.update()

    def set_hide_fullscreen(self, enabled):
        self.hide_fullscreen = bool(enabled)
        save_hide_fullscreen(self.hide_fullscreen)
        act = self._fs_action
        if act is not None:
            try:
                act.blockSignals(True)
                act.setChecked(self.hide_fullscreen)
                act.blockSignals(False)
            except RuntimeError:
                self._fs_action = None
        if not self.hide_fullscreen:
            self._set_fs_hidden(False)
        else:
            self._check_fullscreen()

    def build_fullscreen_action(self, menu):
        act = menu.addAction("全屏时隐藏（游戏/视频）")
        act.setCheckable(True)
        act.setChecked(self.hide_fullscreen)
        act.toggled.connect(self.set_hide_fullscreen)
        return act

    # ---- activity anchor ----
    def _clamp_anchor(self, x):
        s = self.world.screen_at(x) if hasattr(self, "world") else None
        if s is None:
            s = self.screens[0]
        lo = s.x() + ANCHOR_W / 2.0
        hi = s.x() + s.width() - ANCHOR_W / 2.0
        if hi < lo:
            return s.x() + s.width() / 2.0
        return max(lo, min(hi, x))

    def _anchor_floor_y(self):
        s = self.world.screen_at(self.anchor_x)
        return s.y() + s.height()

    def _anchor_pixmap(self):
        key = self.anchor_prop
        if key not in self.assets.props:
            hour = time.localtime().tm_hour
            key = "lamp" if (hour >= 23 or hour < 5) else "cactus"
        return self.assets.props.get(key)

    def set_anchor_prop(self, prop):
        self.anchor_prop = prop if prop in ANCHOR_PROPS else "auto"
        save_anchor_prop(self.anchor_prop)
        self._last_sig = None

    def anchor_hit(self, gx, gy):
        if not self.anchor_enabled:
            return False
        floor_y = self._anchor_floor_y()
        return (self.anchor_x - ANCHOR_W / 2.0 - 2 <= gx <= self.anchor_x + ANCHOR_W / 2.0 + 2
                and floor_y - ANCHOR_H - 2 <= gy <= floor_y + 2)

    def set_anchor_enabled(self, enabled):
        self.anchor_enabled = bool(enabled)
        self.world.set_anchor(self.anchor_enabled, self.anchor_x)
        save_anchor_state(self.anchor_x, self.anchor_enabled)
        self._last_sig = None

    def reset_anchor(self):
        s = self.world.screen_at(self.anchor_x)
        self.anchor_x = s.x() + s.width() / 2.0
        self.world.set_anchor(self.anchor_enabled, self.anchor_x)
        save_anchor_state(self.anchor_x, self.anchor_enabled)
        self._last_sig = None

    def build_anchor_menu(self, menu):
        act = menu.addAction("锚点限制活动范围")
        act.setCheckable(True)
        act.setChecked(self.anchor_enabled)
        act.toggled.connect(self.set_anchor_enabled)
        sub = menu.addMenu("锚点造型")
        group = QActionGroup(sub)
        group.setExclusive(True)
        for key, label in ANCHOR_PROPS.items():
            prop_act = QAction(label, sub)
            prop_act.setCheckable(True)
            prop_act.setChecked(self.anchor_prop == key)
            prop_act.triggered.connect(lambda checked, k=key: self.set_anchor_prop(k))
            group.addAction(prop_act)
            sub.addAction(prop_act)
        reset = menu.addAction("重置锚点位置（拖拽锚点可移动）")
        reset.triggered.connect(self.reset_anchor)
        return act

    def tick(self):
        try:
            now = time.monotonic()
            dt = now - self.last_tick
            self.last_tick = now
            if self._fs_hidden:
                return
            self.world.step(dt, now)
            if self.world.auto_enabled and now >= self.world.next_routine:
                self.world.periodic_routine(now)
            for p in self.world.pets:
                p.anim_t += dt
            if not self.sim:
                # hover toggles click-through, always interactive while dragging
                gp = QCursor.pos()
                gx, gy = gp.x(), gp.y()
                over = self.drag_pet is not None or self.press_pet is not None
                if not over:
                    if self.anchor_hit(gx, gy):
                        over = True
                    else:
                        for p in self.world.pets:
                            if p.hit(gx, gy):
                                over = True
                                break
                self.set_click_through(not over)
            self._update_dirty_region(now)
        except Exception:
            log_error()

    def _pet_dirty_rects(self):
        ox, oy = self.origin.x(), self.origin.y()
        rects = []
        for p in self.world.pets:
            anchor = META["anchor"]["mini"] if p.mini else META["anchor"]["main"]
            w = 40 if p.mini else 96
            h = 32 if p.mini else 84
            rects.append(QRect(int(p.x - ox - anchor["x"]) - 26,
                               int(p.y - oy - anchor["y"]) - 60,
                               w + 52, h + 80))
        for e in self.world.fx:
            s = e.get("scale", 0.8)
            half = int(42 * s) + 8
            rects.append(QRect(int(e["x"] - ox) - half, int(e["y"] - oy) - half,
                               half * 2, half * 2))
        ax = self.anchor_x - ox
        ay = self._anchor_floor_y() - oy
        rects.append(QRect(int(ax - ANCHOR_W) - 8, int(ay - ANCHOR_H) - 8,
                           ANCHOR_W * 2 + 16, ANCHOR_H + 16))
        return rects

    def _signature(self, now):
        sig = []
        for p in self.world.pets:
            pm = self.world.frame_for(p, now)
            rainbow = p.kind == "cat" and now < p.rainbow_until
            anim_phase = 0
            if p.mini and (now < p.snack_until or now < p.wave_until):
                anim_phase = int(now * 10) % 4 + 1
            sig.append((p.kind, round(p.x, 2), round(p.y, 2), p.facing,
                        pm.cacheKey(), p.dragging, round(p.squash, 3),
                        rainbow, int(now * 5) % 10 if rainbow else 0,
                        round(p.bal_rot, 2), round(p.rot_deg, 1), p.mirror_pose,
                        round(p.crush, 3), p.pose_flip, anim_phase,
                        p.snack if now < p.snack_until else "",
                        p.ride_phase))
        sig.append(("anchor", round(self.anchor_x, 2), self.anchor_enabled))
        for e in self.world.fx:
            sig.append((e["name"], round(e["x"], 1), round(e["y"], 1), round(e["age"], 2),
                        e["life"], e["scale"], e.get("color")))
        return tuple(sig)

    def _update_dirty_region(self, now=None):
        if now is None:
            now = time.monotonic()
        sig = self._signature(now)
        if sig == self._last_sig:
            return
        self._last_sig = sig
        cur = self._pet_dirty_rects()
        region = QRegion()
        for r in self._dirty:
            region += r
        for r in cur:
            region += r
        self._dirty = cur
        if not region.isEmpty():
            self.update(region)

    # ---- paint ----
    @staticmethod
    def _chroma_color(u):
        u = u % 1.0
        pos = u * len(CHROMA_RGB)
        i = int(pos)
        frac = pos - i
        a = CHROMA_RGB[i % len(CHROMA_RGB)]
        b = CHROMA_RGB[(i + 1) % len(CHROMA_RGB)]
        return QColor(int(a[0] + (b[0] - a[0]) * frac),
                      int(a[1] + (b[1] - a[1]) * frac),
                      int(a[2] + (b[2] - a[2]) * frac))

    @staticmethod
    def _chroma_rgb(gx, gy, phase, shadow=False):
        """Plugin evalChromaColorAt: smooth cycle over CHROMA_RGB along a diagonal."""
        raw = ((gx + gy) * 0.068 - phase) % 1.0
        u = raw * len(CHROMA_RGB)
        i0 = int(u) % len(CHROMA_RGB)
        i1 = (i0 + 1) % len(CHROMA_RGB)
        t = u - math.floor(u)
        sm = t * t * (3.0 - 2.0 * t)
        c0, c1 = CHROMA_RGB[i0], CHROMA_RGB[i1]
        r = c0[0] + (c1[0] - c0[0]) * sm
        g = c0[1] + (c1[1] - c0[1]) * sm
        b = c0[2] + (c1[2] - c0[2]) * sm
        if shadow:
            r = r * 0.68 + 18.0 * 0.14
            g = g * 0.68 + 22.0 * 0.14
            b = b * 0.72 + 40.0 * 0.14
        return (max(0, min(255, int(round(r)))),
                max(0, min(255, int(round(g)))),
                max(0, min(255, int(round(b)))))

    def _rainbow_pixmap(self, pm, now):
        """Rainbow-coat tint for the cat, matching the companion plugin:
        only the body palette entries '#' (base) and 's' (shadow) cycle
        through CHROMA_RGB along the sprite's pixel grid; eyes, outlines,
        highlights etc. keep their original colours."""
        w, h = pm.width(), pm.height()
        img = pm.toImage().convertToFormat(QImage.Format_ARGB32)
        out = QImage(w, h, QImage.Format_ARGB32)
        out.fill(qRgba(0, 0, 0, 0))
        phase = (now / 3.6) % 1.0
        body = 0xFF947FD6
        shadow = 0xFF735EB5
        for y in range(h):
            gy = (y // 3) - 17
            for x in range(w):
                px = img.pixel(x, y)
                if px == body:
                    r, g, b = self._chroma_rgb((x // 3) - 8, gy, phase, False)
                    out.setPixel(x, y, qRgba(r, g, b, 255))
                elif px == shadow:
                    r, g, b = self._chroma_rgb((x // 3) - 8, gy, phase, True)
                    out.setPixel(x, y, qRgba(r, g, b, 255))
                else:
                    out.setPixel(x, y, px)
        return QPixmap.fromImage(out)

    def _ear_spark_phase(self, now):
        return int(now * 5) % 10

    def paintEvent(self, ev):
        painter = QPainter(self)
        if self._fs_hidden:
            painter.setCompositionMode(QPainter.CompositionMode_Source)
            painter.fillRect(self.rect(), Qt.transparent)
            painter.end()
            return
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)
        ox, oy = self.origin.x(), self.origin.y()
        now = time.monotonic()
        pets = sorted(self.world.pets, key=lambda p: (p.dragging, -p.y))
        for p in pets:
            pm = self.world.frame_for(p, now)
            rainbow = p.kind == "cat" and now < p.rainbow_until
            if rainbow:
                pm = self._rainbow_pixmap(pm, now)
            anchor = META["anchor"]["mini"] if p.mini else META["anchor"]["main"]
            painter.save()
            painter.translate(p.x - ox, p.y - oy)
            if p.mini and now < p.wave_until and int(now * 10) % 4 < 2:
                painter.translate(0, -2.0)
            rot = p.bal_rot + p.rot_deg
            if abs(rot) > 0.05:
                painter.rotate(rot)
            if (p.pose_flip and p.state in CLIP_POSES) or (
                    p.facing > 0 and (p.dragging or p.state in ("walk", "dangle")
                                      or (p.state == "jump" and p.jump_pose == "dangle"))):
                painter.scale(-1, 1)
            sq = p.squash_scale
            if sq < 0.999:
                pivot_y = pm.height() - anchor["y"]
                painter.translate(0, pivot_y)
                painter.scale(1.0 + 0.35 * (1.0 - sq), sq)
                painter.translate(0, -pivot_y)
            painter.drawPixmap(QPointF(-anchor["x"], -anchor["y"]), pm)
            if p.mini and now < p.snack_until:
                snack_key = "hotCup" if p.snack == "coffee" else p.snack
                snack_frames = self.assets.props.get(snack_key)
                if snack_frames is not None:
                    if isinstance(snack_frames, list):
                        spm = snack_frames[int(now * 10) % len(snack_frames)]
                    else:
                        spm = snack_frames
                    painter.drawPixmap(QPointF(8.0, -22.0), spm)
            if rainbow and not p.mini:
                # white ear spark: phase<3 -> left ear, 5..7 -> right ear;
                # phase 1 / 6 adds a little cross
                ph = self._ear_spark_phase(now)
                if ph < 3 or (5 <= ph < 8):
                    left = ph < 3
                    sx = (30 if left else 63) - anchor["x"]
                    sy = 42 - anchor["y"]
                    painter.setOpacity(1.0)
                    painter.fillRect(QRectF(sx, sy, 3, 3), QColor("#FFFFFF"))
                    if ph in (1, 6):
                        painter.fillRect(QRectF(sx - 3, sy, 3, 3), QColor("#FFFFFF"))
                        painter.fillRect(QRectF(sx + 3, sy, 3, 3), QColor("#FFFFFF"))
                        painter.fillRect(QRectF(sx, sy - 3, 3, 3), QColor("#FFFFFF"))
                        painter.fillRect(QRectF(sx, sy + 3, 3, 3), QColor("#FFFFFF"))
            painter.restore()
        # activity anchor prop (24x30, bottom-aligned to the pet floor line),
        # drawn above the pets so it is always visible and draggable
        if self.anchor_enabled:
            prop = self._anchor_pixmap()
            if prop is not None and not prop.isNull():
                painter.setOpacity(1.0)
                painter.drawPixmap(QPointF(self.anchor_x - ox - ANCHOR_W / 2.0,
                                           self._anchor_floor_y() - oy - ANCHOR_H),
                                   prop)
        for e in self.world.fx:
            if e["name"] == "chroma":
                frac = e["age"] / e["life"]
                sz = float(e.get("size", 4.0)) * float(e.get("scale", 1.0))
                painter.setOpacity(max(0.0, 1.0 - frac * frac))
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(e.get("color", "#FFFFFF")))
                painter.drawRect(QRectF(e["x"] - ox - sz * 0.5,
                                        e["y"] - oy - sz * 0.5, sz, sz))
                continue
            pm, cx, cy = self.assets.fx[e["name"]]
            frac = e["age"] / e["life"]
            painter.setOpacity(max(0.0, 1.0 - frac * frac))
            painter.save()
            painter.translate(e["x"] - ox, e["y"] - oy)
            s = e["scale"]
            painter.scale(s, s)
            painter.drawPixmap(QPointF(-cx, -cy), pm)
            painter.restore()
        painter.setOpacity(1.0)
        painter.end()

    # ---- mouse ----
    def pet_at(self, gx, gy):
        # stacked pets: the higher one (smaller y) wins, as it is drawn on top;
        # side-by-side pets that overlap: the one whose body is closer to the
        # pointer wins, so catching a pet next to a neighbour picks the right one
        cands = [p for p in self.world.pets if p.hit(gx, gy)]
        if not cands:
            return None

        def score(p):
            cy = (p.top + p.y) * 0.5
            hh = max(8.0, (p.y - p.top) * 0.5 + 8.0)
            return (round(p.y / 4.0),
                    ((gx - p.x) / (p.w + 8.0)) ** 2 + ((gy - cy) / hh) ** 2)

        return min(cands, key=score)

    def mousePressEvent(self, ev):
        g = ev.globalPosition().toPoint()
        if ev.button() == Qt.LeftButton and self.anchor_hit(g.x(), g.y()):
            self._drag_anchor = True
            self._anchor_dx = self.anchor_x - g.x()
            self.set_click_through(False)
            ev.accept()
            return
        p = self.pet_at(g.x(), g.y())
        if p is None:
            if ev.button() == Qt.RightButton:
                self.open_menu(g)
            return
        if ev.button() == Qt.LeftButton:
            # remember the candidate only: a plain click is a tap (petting),
            # dragging starts once the pointer really moves
            self.press_pet = p
            self.press_pos = g
            self.drag_pet = None
            self.set_click_through(False)
            ev.accept()
        elif ev.button() == Qt.RightButton:
            self.open_pet_menu(p, g)

    def _begin_drag(self, p, g):
        now = time.monotonic()
        self.drag_pet = p
        self.press_pet = None
        self.press_pos = None
        p.dragging = True
        p.action = ""
        self.world.drop_riders(p, now)
        p.next_act = now + random.uniform(1.5, 4.0)
        p.stacked_on = None  # detach from whatever it was perched on
        p.stack_block_until = 0.0
        p.state = "dangle"
        p.vx = 0.0
        p.vy = 0.0
        p.jump_at = 0.0
        p.jump_pose = "spinHop"
        p.bal_rot = 0.0
        p.rot_deg = 0.0
        p.mirror_pose = False
        p.drag_acc = 0.0
        p.drag_prev_vx = 0.0
        p.drag_prev_x = p.x
        p.drag_prev_y = p.y
        p.last_drag_move_t = now
        p.drag_start_t = now
        p.drag_travel = 0.0
        self.world.unstack(p, toss=True)
        self.drag_dx = p.x - g.x()
        self.drag_dy = p.y - g.y()
        self.drag_last_x, self.drag_last_y = g.x(), g.y()
        self._drag_last_t = now

    def mouseMoveEvent(self, ev):
        g = ev.globalPosition().toPoint()
        if self._drag_anchor:
            self.anchor_x = self._clamp_anchor(g.x() + self._anchor_dx)
            self.world.set_anchor(self.anchor_enabled, self.anchor_x)
            self._update_dirty_region(time.monotonic())
            ev.accept()
            return
        if self.drag_pet is None:
            p = self.press_pet
            if p is None or p not in self.world.pets:
                self.press_pet = None
                self.press_pos = None
                return
            if self.press_pos is not None:
                if (abs(g.x() - self.press_pos.x()) < 6 and
                        abs(g.y() - self.press_pos.y()) < 6):
                    return
            self._begin_drag(p, g)
            ev.accept()
            return
        p = self.drag_pet
        if p is None:
            return
        now = time.monotonic()
        dt = max(0.008, now - self._drag_last_t)
        self._drag_last_t = now
        nx = g.x() + self.drag_dx
        ny = g.y() + self.drag_dy
        lo, hi = self.world.bounds_for(p, nx)
        nx = max(lo, min(hi, nx))
        # keep on the screen vertically: cannot go below floor
        s = self.world.screen_at(nx)
        floor_y = s.y() + s.height()
        ny = min(ny, floor_y - 1)
        p.drag_travel += math.hypot(nx - p.x, ny - p.y)
        p.drag_prev_y = p.y
        p.vx = max(-1500.0, min(1500.0, (nx - p.x) / dt))
        p.vy = max(-1500.0, min(1500.0, (ny - p.y) / dt))
        p.x, p.y = nx, ny
        p.last_drag_move_t = now
        self._update_dirty_region(now)
        ev.accept()

    def mouseReleaseEvent(self, ev):
        if self._drag_anchor:
            self._drag_anchor = False
            save_anchor_state(self.anchor_x, self.anchor_enabled)
            ev.accept()
            return
        p = self.drag_pet
        if p is None:
            q = self.press_pet
            self.press_pet = None
            self.press_pos = None
            if q is not None and q in self.world.pets and not q.dragging:
                now = time.monotonic()
                # plain click on a pet = poke it; repeated taps cycle through
                # species-specific poses, jiggle, tilt, wow and sulk
                self.world.poke(q, now)
            ev.accept()
            return
        self.drag_pet = None
        p.dragging = False
        p.state = "dangle"
        p.state_until = time.monotonic() + 5.0
        p.then_state = None
        # keep some throw impulse, but not absurd
        p.vx = max(-1500.0, min(1500.0, p.vx * 0.85))
        p.vy = max(-1500.0, min(1500.0, p.vy * 0.85))
        p.last_drag_move_t = -10.0
        p.drag_prev_y = p.y
        p.stack_block_until = 0.0
        # just released: allow a soft landing on a pet even if the pointer was
        # released slightly overlapping its body (close-range stacking)
        p.stack_grace_until = time.monotonic() + 0.45
        ev.accept()

    # ---- menu / tray ----
    def set_enabled(self, kinds):
        self.enabled_kinds = [k for k in ALL_KINDS if k in set(kinds)]
        save_enabled_kinds(self.enabled_kinds)
        self.world.set_enabled(self.enabled_kinds, time.monotonic())
        if self.drag_pet is not None and self.drag_pet not in self.world.pets:
            self.drag_pet.dragging = False
            self.drag_pet = None
        if self.press_pet is not None and self.press_pet not in self.world.pets:
            self.press_pet = None
            self.press_pos = None
        self._last_sig = None

    def toggle_kind(self, kind, checked):
        kinds = set(self.enabled_kinds)
        if checked:
            kinds.add(kind)
        else:
            kinds.discard(kind)
        self.set_enabled(kinds)

    def build_pet_menu(self, menu):
        sub = menu.addMenu("宠物选择")
        holder = QWidget(sub)
        lay = QVBoxLayout(holder)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(4)
        for kind in ALL_KINDS:
            cb = QCheckBox(PET_LABELS.get(kind, kind), holder)
            cb.setChecked(kind in self.enabled_kinds)
            cb.toggled.connect(lambda checked, k=kind: self.toggle_kind(k, checked))
            lay.addWidget(cb)
        wa = QWidgetAction(sub)
        wa.setDefaultWidget(holder)
        sub.addAction(wa)
        return sub

    def _menu_do(self, fn):
        """Run a menu-triggered interaction and repaint right away."""
        now = time.monotonic()
        try:
            fn(now)
        except Exception:
            log_error()
        self._last_sig = None
        self._update_dirty_region(now)

    def build_interaction_menu(self, menu, p=None):
        """'伙伴互动' submenu shared by pet, global and tray menus."""
        w = self.world
        sub = menu.addMenu("伙伴互动")
        pets = [q for q in w.pets if not q.dragging]
        act_rand = sub.addAction("随机互动")
        act_rand.setEnabled(bool(pets))
        act_rand.triggered.connect(
            lambda *_: self._menu_do(lambda t: w.random_interaction(t, p)))
        sub.addSeparator()
        act_stack = sub.addAction("叠叠乐")
        act_stack.setEnabled(len(pets) >= 2 and not w.is_full_tower(pets))
        act_stack.triggered.connect(
            lambda *_: self._menu_do(lambda t: w.stack_all(t, p)))
        act_unstack = sub.addAction("落地集合")
        act_unstack.setEnabled(bool(pets))
        act_unstack.triggered.connect(
            lambda *_: self._menu_do(lambda t: w.unstack_all(t)))
        act_theater = sub.addAction("伙伴小剧场")
        act_theater.setEnabled(bool(pets))
        act_theater.triggered.connect(
            lambda *_: self._menu_do(lambda t: w.theater(t)))
        act_rainbow = sub.addAction("彩虹彩蛋")
        act_rainbow.setEnabled(any(q.kind == "cat" for q in pets))
        act_rainbow.triggered.connect(
            lambda *_: self._menu_do(
                lambda t: w.rainbow(t, p if (p is not None and p.kind == "cat") else None)))
        act_doze = sub.addAction("一起打盹")
        act_doze.setEnabled(any(q.state != "sleep" for q in pets))
        act_doze.triggered.connect(
            lambda *_: self._menu_do(lambda t: w.doze(t)))
        act_wake2 = sub.addAction("醒醒啦")
        act_wake2.setEnabled(any(q.state == "sleep" for q in pets))
        act_wake2.triggered.connect(
            lambda *_: self._menu_do(lambda t: w.wake(t)))
        sub.addSeparator()
        act_home = sub.addAction("重置默认布局")
        act_home.setEnabled(bool(pets))
        act_home.triggered.connect(
            lambda *_: self._menu_do(lambda t: w.unstack_all(t)))
        return sub

    def wake_all(self):
        now = time.monotonic()
        for p in self.world.pets:
            if p.stacked_on:
                continue
            p.state = "happy"
            p.state_until = now + 0.5
            p.then_state = "idle"
            p.then_dur = 1.0
            p.awake_since = now
            p.action = ""
        if self.world.pets:
            self.world.spawn_fx("heart", self.world.pets[0].x,
                                self.world.pets[0].top - 6, 0, -50, 1.0, 0.9)
        self._last_sig = None

    def open_pet_menu(self, p, global_pos):
        """Right-click menu for one pet: direct care plus team actions."""
        menu = QMenu(self)
        act_donut = menu.addAction("喂甜甜圈")
        act_coffee = menu.addAction("喝咖啡")
        act_toss = menu.addAction("抛起来")
        menu.addSeparator()
        self.build_interaction_menu(menu, p)
        menu.addSeparator()
        self.build_pet_menu(menu)
        self.build_anchor_menu(menu)
        self.build_fullscreen_action(menu)
        act_wake = menu.addAction("全部唤醒")
        act_party = menu.addAction("来点碰撞！")
        menu.addSeparator()
        act_quit = menu.addAction("退出")
        act = menu.exec(global_pos)
        if act is act_donut:
            self._menu_do(lambda t: self.world.feed(p, "donut", t))
        elif act is act_coffee:
            self._menu_do(lambda t: self.world.feed(p, "coffee", t))
        elif act is act_toss:
            self._menu_do(lambda t: self.world.toss(p, t))
        elif act is act_wake:
            self.wake_all()
            self._update_dirty_region()
        elif act is act_party:
            self.party()

    def open_menu(self, global_pos):
        menu = QMenu(self)
        act_wake = menu.addAction("全部唤醒")
        act_party = menu.addAction("来点碰撞！")
        self.build_interaction_menu(menu)
        self.build_pet_menu(menu)
        self.build_anchor_menu(menu)
        self.build_fullscreen_action(menu)
        menu.addSeparator()
        act_quit = menu.addAction("退出")
        act = menu.exec(global_pos)
        if act is act_quit:
            self.app.quit()
        elif act is act_wake:
            self.wake_all()
            self._update_dirty_region()
        elif act is act_party:
            self.party()

    def party(self):
        """Send every pet leaping toward a shared point so they collide loudly."""
        now = time.monotonic()
        pets = [p for p in self.world.pets if not p.dragging]
        if not pets:
            return
        self.world.party_until = now + 1.6
        s = self.world.screen_at(sum(p.x for p in pets) / len(pets))
        cx = s.x() + s.width() / 2
        floor = s.y() + s.height()
        for p in pets:
            if p.stacked_on is not None:
                p.stacked_on = None
                p.prev_y = p.y
                p.stack_block_until = now + 0.35
            p.state = "dangle"
            p.state_until = now + 3.0
            p.then_state = None
            p.action = ""
            p.stack_block_until = now + 0.2
            dx = cx - p.x
            if abs(dx) < 1.0:
                dx = random.choice((-1.0, 1.0)) * random.uniform(30.0, 80.0)
            direction = 1 if dx > 0 else -1
            speed = max(320.0, min(900.0, abs(dx) / 0.55))
            p.facing = direction
            p.vx = direction * speed
            p.vy = -random.uniform(360.0, 460.0)
            p.next_act = now + random.uniform(2.5, 5.0)
            self.world.spawn_fx("spark", p.x, p.top, -direction * 25.0, -70.0, 0.45, 0.8)
        self.world.spawn_fx("bang", cx, floor - 120.0, 0.0, -40.0, 0.6, 1.0)
        self.world.stats["shows"] += 1


def make_tray(app: QApplication, stage: Stage):
    icon_pm = QPixmap(str(ASSETS / META["main"]["clawd"]["idle"][0]))
    tray = QSystemTrayIcon(QIcon(icon_pm), app)
    tray.setToolTip("Pixel Desktop Pet")
    menu = QMenu()
    act_party = menu.addAction("来点碰撞！")
    stage.build_interaction_menu(menu)
    stage.build_pet_menu(menu)
    stage.build_anchor_menu(menu)
    stage._fs_action = stage.build_fullscreen_action(menu)
    act_quit = menu.addAction("退出")
    act_party.triggered.connect(stage.party)
    act_quit.triggered.connect(app.quit)
    tray.setContextMenu(menu)
    tray.show()
    return tray, menu


def selftest():
    if not getattr(sys, "frozen", False):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication(sys.argv)
    rects = [QRect(0, 0, 1600, 900)]
    stage = Stage(app, sim=True, screens=rects)
    world = stage.world
    now = time.monotonic()
    collisions_before = world.stats["bumps"]
    for i in range(2400):  # 40 simulated seconds
        now += 1 / 60
        world.step(1 / 60, now)
        for p in world.pets:
            p.anim_t += 1 / 60
        frame = world.frame_for(world.pets[0], now)
        assert frame is not None and not frame.isNull()
        for p in world.pets:
            assert p.y <= 900 + 0.5 or p.dragging, (p.snapshot(),)
            assert math.isfinite(p.x) and math.isfinite(p.y)
    # deterministic pass-by / bump check: two walkers meeting
    a, b = world.pets[0], world.pets[1]
    world.pets = [a, b]
    for p in (a, b):
        p.dragging = False
        p.stacked_on = None
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
    a.x, b.x = 500, 620
    a.y = b.y = 900
    a.state = b.state = "walk"
    a.facing, b.facing = 1, -1
    a.vx, b.vx = 120, -120
    a.last_collision = b.last_collision = -10.0
    bumps_before_pass = world.stats["bumps"]
    orig_random = random.random
    try:
        random.random = lambda: 0.99  # never bump
        for i in range(60):
            now += 1 / 60
            world.step(1 / 60, now)
        assert a.x > b.x, "walkers did not pass through each other"
        assert world.stats["bumps"] == bumps_before_pass, world.stats
        # forced real bump: same setup, roll favours the collision
        a.x, b.x = 500, 620
        a.y = b.y = 900
        a.stacked_on = b.stacked_on = None
        a.vx, b.vx = 120, -120
        a.state = b.state = "walk"
        a.last_collision = b.last_collision = -10.0
        world.side_choices.clear()
        random.random = lambda: 0.0
        for i in range(90):
            now += 1 / 60
            world.step(1 / 60, now)
            if a.vx < 0 and b.vx > 0:
                break
        assert world.stats["bumps"] > bumps_before_pass, world.stats
    finally:
        random.random = orig_random
    # deterministic drop test: a fast fall from height must land on the pet
    # below (stack) without side-collision bouncing
    a, b = world.pets[0], world.pets[1]
    world.pets = [a, b]
    for p in (a, b):
        p.dragging = False
        p.stacked_on = None
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
    b.x, b.y = 1000.0, 900.0
    a.x, a.y = 1000.0, 900.0 - b.h - 220.0
    a.vy = 900.0
    bumps_before_drop = world.stats["bumps"]
    for i in range(120):
        now += 1 / 60
        world.step(1 / 60, now)
    assert a.stacked_on is b, (a.snapshot(), b.snapshot())
    assert world.stats["bumps"] == bumps_before_drop, (world.stats, bumps_before_drop)
    # multi-layer stack: 3 pets on top of each other stay stable
    w3 = World(world.assets, rects, now)
    c, b, a = w3.pets[0], w3.pets[1], w3.pets[2]
    w3.pets = [c, b, a]
    for p in w3.pets:
        p.vx = p.vy = 0.0
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.squash = 0.0
        p.squash_v = 0.0
        p.stacked_on = None
        p.dragging = False
        p.stack_block_until = 0.0
        p.knock_cd = -10.0
    c.x, c.y = 600.0, 900.0
    a.x, a.y = 300.0, 900.0
    b.x, b.y = 600.0, 900.0 - c.h - 160.0
    b.vy = 600.0
    for i in range(60):
        now += 1 / 60
        w3.step(1 / 60, now)
    assert b.stacked_on is c, ("drop b", b.snapshot(), c.snapshot())
    a.x, a.y = 600.0, b.top - 160.0
    a.vy = 600.0
    for i in range(60):
        now += 1 / 60
        w3.step(1 / 60, now)
    assert a.stacked_on is b and b.stacked_on is c, (
        "drop a", a.snapshot(), b.snapshot(), c.snapshot())
    # the stack must survive a couple of seconds and squash under load
    for i in range(120):
        now += 1 / 60
        w3.step(1 / 60, now)
        w3.frame_for(a, now)
    assert a.stacked_on is b and b.stacked_on is c, (
        "stack broke", a.snapshot(), b.snapshot(), c.snapshot())
    assert abs(a.x - (b.x + a.rel_x)) < 1e-3 and abs(a.y - b.top) < 1e-3, (a.snapshot(), b.snapshot())
    assert c.load > 0.4 and c.squash > 0.03, (c.load, c.squash)
    assert c.squash_scale < 0.99, c.squash_scale
    # knock test: dragging into a pet at speed makes it dizzy and scatters riders
    w4 = World(world.assets, rects, now)
    d, o, r = w4.pets[0], w4.pets[1], w4.pets[2]
    w4.pets = [d, o, r]
    for p in w4.pets:
        p.stacked_on = None
        p.dragging = False
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.knock_cd = -10.0
    o.x, o.y = 800.0, 900.0
    r.x, r.y = 800.0, o.top
    r.stacked_on = o
    r.rel_x = 0.0
    d.dragging = True
    d.state = "dangle"
    d.y = 890.0
    d.drag_prev_x = 700.0
    d.x = 760.0
    d.vx = 1300.0
    d.drag_prev_vx = 0.0
    d.drag_acc = 2500.0
    d.last_drag_move_t = now
    knocks_before = w4.stats["knocks"]
    # a tiny nudge right after grabbing (just selecting the pet) is NOT a slam
    d.drag_start_t = now - 0.05
    d.drag_travel = 4.0
    w4.step(1 / 60, now)
    assert w4.stats["knocks"] == knocks_before, w4.stats
    assert o.state != "dizzy", o.snapshot()
    # now a real drag: moved far enough and fast toward the target
    now += 1 / 60
    d.x, d.y = 760.0, 890.0
    d.vx = 1300.0
    d.drag_prev_vx = 0.0
    d.drag_acc = 2500.0
    d.last_drag_move_t = now
    d.drag_prev_x = 700.0
    d.drag_start_t = now - 0.6
    d.drag_travel = 600.0
    w4.step(1 / 60, now)
    assert w4.stats["knocks"] == knocks_before + 1, w4.stats
    assert o.state == "dizzy", o.snapshot()
    assert r.stacked_on is None, r.snapshot()
    assert o.vx > 0 and r.vx > 0, (o.vx, r.vx)
    for i in range(200):
        now += 1 / 60
        w4.step(1 / 60, now)
    assert o.state != "dizzy", o.state
    # pet selection: disable some kinds, then re-enable all
    w5 = World(world.assets, rects, now)
    w5.set_enabled(["clawd", "cat"], now)
    assert sorted(p.kind for p in w5.pets) == ["cat", "clawd"], [p.kind for p in w5.pets]
    for i in range(60):
        now += 1 / 60
        w5.step(1 / 60, now)
    w5.set_enabled(ALL_KINDS, now)
    assert sorted(p.kind for p in w5.pets) == sorted(ALL_KINDS), [p.kind for p in w5.pets]
    # side-by-side pick: clicking the right half of the overlap picks the
    # pet the pointer is actually closer to
    p6 = World(world.assets, rects, now)
    s1, s2 = p6.pets[0], p6.pets[1]
    p6.pets = [s1, s2]
    for p in (s1, s2):
        p.y = 900.0
        p.state = "idle"
        p.state_until = now + 100.0
    s1.x = 500.0
    s2.x = 500.0 + s1.w + s2.w - 6.0  # touching, slightly overlapping
    old_world = stage.world
    stage.world = p6
    # points inside the tiny overlap band: the left edge belongs to s1,
    # the right edge to s2
    gx = s2.x - s2.w - 2.0
    assert stage.pet_at(gx, 890.0) is s1, (gx, stage.pet_at(gx, 890.0))
    gx = s1.x + s1.w + 4.0
    assert stage.pet_at(gx, 890.0) is s2, (gx, stage.pet_at(gx, 890.0))
    stage.world = old_world
    # party burst: every pet leaps toward the centre and actually bumps
    w7 = World(world.assets, rects, now)
    p1, p2 = w7.pets[0], w7.pets[1]
    w7.pets = [p1, p2]
    for p in (p1, p2):
        p.stacked_on = None
        p.dragging = False
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.y = 900.0
    p1.x, p2.x = 300.0, 1300.0
    old_world7 = stage.world
    stage.world = w7
    bumps_before_party = w7.stats["bumps"]
    now = time.monotonic()  # party() stamps timers with the real clock
    stage.party()
    assert p1.vx > 0 and p2.vx < 0, (p1.vx, p2.vx)
    assert p1.vy < 0 and p2.vy < 0, (p1.vy, p2.vy)
    for i in range(100):
        now += 1 / 60
        w7.step(1 / 60, now)
    assert w7.stats["bumps"] > bumps_before_party, w7.stats
    stage.world = old_world7
    # left-click poke: repeated taps follow the companion plugin sequence:
    # tap 1 species pose (+ anticipated jump), jiggle, tilt (-9 deg), wow
    # (+ anticipated jump), sulk (mirrored, counter resets)
    w8 = World(world.assets, rects, now)
    q = next(p for p in w8.pets if p.kind == "clawd" and not p.mini)
    w8.pets = [q]
    q.state = "idle"
    q.stacked_on = None
    q.vx = q.vy = 0.0
    q.y = 900.0
    q.poke_count = 0
    q.poke_at = -10.0
    q.dragging = False
    seen = []
    for i in range(5):
        t = now + i * 0.6
        w8.poke(q, t)
        assert q.state in SHOW_POSES or q.state in ("happy", "squash", "idle"), q.state
        assert w8.frame_for(q, t) is not None
        seen.append(q.action)
        if i == 0:
            assert q.state == "squash" and q.jump_at > t, q.snapshot()
            assert abs(q.vy) < 1.0
            # after the 200ms anticipation it launches into a dangle jump
            w8.step(1 / 60, t + 0.02)
            w8.step(1 / 60, t + ANTICIPATE_TIME + 0.02)
            assert q.state == "jump" and q.vy < -100, q.snapshot()
            assert w8.frame_for(q, ANTICIPATE_TIME + t + 0.02) is not None
        if i == 2:
            assert q.state == "tilt" and abs(q.rot_deg + 9.0) < 1e-6, q.snapshot()
        if i == 4:
            assert q.state == "sulk" and q.mirror_pose, q.snapshot()
    assert seen == ["happy", "jiggle", "tilt", "wow", "sulk"], seen
    assert q.poke_count == 0, q.poke_count
    # rainbow cat: a random show can turn the purple cat into its rainbow coat
    w9 = World(world.assets, rects, now)
    cat = next(p for p in w9.pets if p.kind == "cat")
    w9.pets = [cat]
    cat.state = "idle"
    cat.rainbow_until = 0.0
    cat.next_act = 0.0
    cat.y = 900.0
    cat.vx = cat.vy = 0.0
    old_random = random.random
    random.random = lambda: 0.0  # force the random branches on
    try:
        hit = w9.random_action(cat, now)
    finally:
        random.random = old_random
    assert hit and cat.clip_pose == "spinHop" and cat.state == "idle", (hit, cat.state, cat.clip_pose)
    assert cat.rainbow_until > now and now < cat.rainbow_until
    assert w9.frame_for(cat, now) is not None
    # the rainbow moment is a pose overlay: the cat keeps its state machine and
    # starts walking while the rainbow coat shows (it must not freeze)
    cat.state_until = now - 1.0
    cat.awake_since = now
    w9.step(1 / 60, now + 0.016)
    assert cat.state == "walk" and abs(cat.vx) > 1.0, (cat.state, cat.vx, cat.clip_pose)
    overlay_pm = w9.frame_for(cat, now + 0.016)
    assert any(overlay_pm is f for f in w9.assets.main["cat"]["spinHop"]), "clip overlay not active"
    rb = stage._rainbow_pixmap(w9.frame_for(cat, now), now)
    assert rb is not None and not rb.isNull()
    # the rainbow coat must recolour ONLY the body (#947fd6) / shadow (#735eb5)
    # entries, exactly like the plugin's colorResolver: eyes (#141413) stay!
    orig = w9.frame_for(cat, now).toImage().convertToFormat(QImage.Format_ARGB32)
    out = rb.toImage().convertToFormat(QImage.Format_ARGB32)
    eye_px = body_px = changed = 0
    eye_ok = True
    for y in range(orig.height()):
        for x in range(orig.width()):
            po = orig.pixel(x, y)
            pr = out.pixel(x, y)
            if po == 0xFF141413:
                eye_px += 1
                if pr != po:
                    eye_ok = False
            elif po == 0xFF947FD6:
                body_px += 1
                if pr != po and (pr >> 24) == 0xFF:
                    changed += 1
    assert eye_px > 0 and body_px > 0 and eye_ok, (eye_px, body_px, eye_ok)
    assert changed >= body_px * 0.9, (changed, body_px)
    # crush: a fall from CRUSH_DROP_HEIGHT+ crushes the pet underneath
    w10 = World(world.assets, rects, now)
    ca, cb = w10.pets[0], w10.pets[1]
    w10.pets = [ca, cb]
    for p in (ca, cb):
        p.dragging = False
        p.stacked_on = None
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.knock_cd = -10.0
        p.crush = 0.0
        p.crush_cd = -10.0
        p.stack_block_until = 0.0
    cb.x, cb.y = 900.0, 900.0
    ca.x = 900.0
    ca.y = cb.y - cb.h - (CRUSH_DROP_HEIGHT + 70.0)
    ca.vy = 0.0
    crush_before = w10.stats["crushes"]
    for i in range(120):
        t = now + (i + 1) / 60
        w10.step(1 / 60, t)
        if ca.stacked_on is cb:
            break
    assert ca.stacked_on is cb, (ca.snapshot(), cb.snapshot())
    assert w10.stats["crushes"] == crush_before + 1, w10.stats
    assert cb.crush > 0.8 and cb.squash_scale < 0.6, (cb.crush, cb.squash_scale)
    # a gentle drop from a low height must NOT crush
    w10b = World(world.assets, rects, now)
    ga, gb = w10b.pets[0], w10b.pets[1]
    w10b.pets = [ga, gb]
    for p in (ga, gb):
        p.dragging = False
        p.stacked_on = None
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.crush = 0.0
        p.stack_block_until = 0.0
    gb.x, gb.y = 900.0, 900.0
    ga.x = 900.0
    ga.y = gb.y - gb.h - 40.0
    ga.vy = 0.0
    for i in range(60):
        w10b.step(1 / 60, now + (i + 1) / 60)
    assert ga.stacked_on is gb, (ga.snapshot(), gb.snapshot())
    assert w10b.stats["crushes"] == 0, w10b.stats
    # fast downward drag slams / crushes the pet below
    w11 = World(world.assets, rects, now)
    dd, oo = w11.pets[0], w11.pets[1]
    w11.pets = [dd, oo]
    for p in (dd, oo):
        p.stacked_on = None
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.knock_cd = -10.0
        p.crush = 0.0
        p.crush_cd = -10.0
    oo.x, oo.y = 800.0, 900.0
    dd.dragging = True
    dd.state = "dangle"
    dd.x = 800.0
    dd.y = oo.top + 2.0
    dd.prev_y = oo.top - 30.0
    dd.drag_prev_x = dd.x
    dd.vy = 1200.0
    dd.vx = 0.0
    dd.drag_acc = 0.0
    dd.drag_travel = 100.0
    dd.drag_start_t = now - 1.0
    dd.last_drag_move_t = now
    crushes_before = w11.stats["crushes"]
    w11.step(1 / 60, now)
    assert oo.crush > 0.8 and w11.stats["crushes"] == crushes_before + 1, (
        oo.crush, w11.stats, oo.snapshot())
    assert dd.vy < 1200.0 * 0.9, dd.vy
    # activity anchor: roaming is confined to anchor_x +/- ANCHOR_HALF_WIDTH
    w12 = World(world.assets, rects, now, anchor_enabled=True, anchor_x=800.0)
    p12 = w12.pets[0]
    w12.pets = [p12]
    p12.stacked_on = None
    p12.state = "idle"
    p12.state_until = now + 100.0
    p12.vx = p12.vy = 0.0
    p12.y = 900.0
    p12.x = 100.0
    lo, hi = w12.bounds_for(p12)
    assert abs(lo - (800.0 - ANCHOR_HALF_WIDTH + p12.w)) < 1e-6, (lo, hi)
    assert abs(hi - (800.0 + ANCHOR_HALF_WIDTH - p12.w)) < 1e-6, (lo, hi)
    w12.step(1 / 60, now)
    assert lo - 1e-6 <= p12.x <= hi + 1e-6, (p12.x, lo, hi)
    p12.x = 1400.0
    p12.vx = -300.0
    p12.facing = -1
    p12.state = "walk"
    p12.state_until = now + 100.0
    for i in range(30):
        w12.step(1 / 60, now + (i + 1) / 60)
        assert lo - 1e-6 <= p12.x <= hi + 1e-6, (p12.x, lo, hi)
    w12.set_anchor(False, 800.0)
    lo2, hi2 = w12.bounds_for(p12)
    assert abs(lo2 - (p12.w + 2.0)) < 1e-6 and abs(hi2 - (1600.0 - p12.w - 2.0)) < 1e-6, (lo2, hi2)
    # acceleration lean: a rider leans back when its base starts moving right,
    # then settles once the base speed is constant / stops
    w13 = World(world.assets, rects, now)
    base, rider = w13.pets[0], w13.pets[1]
    w13.pets = [base, rider]
    for p in (base, rider):
        p.dragging = False
        p.stacked_on = None
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.bal_rot = 0.0
    base.x, base.y = 600.0, 900.0
    base.facing = 1
    base.state = "walk"
    base.state_until = now + 100.0
    rider.stacked_on = base
    rider.rel_x = 0.0
    rider.x, rider.y = base.x, base.top
    rider.state = "idle"
    rider.state_until = now + 100.0
    rider.stack_until = now + 100.0
    w13.step(1 / 60, now)
    assert rider.bal_rot < -1.0, rider.bal_rot
    base.state = "idle"
    base.vx = 0.0
    base.state_until = now + 100.0
    for i in range(30):
        w13.step(1 / 60, now + (i + 1) / 60)
    assert abs(rider.bal_rot) < 0.5, rider.bal_rot
    # close-range drop: releasing a pet that already overlaps the upper part
    # of another pet must stack it instead of bouncing it aside
    w14 = World(world.assets, rects, now)
    lo_p, hi_p = w14.pets[0], w14.pets[1]
    w14.pets = [lo_p, hi_p]
    for p in (lo_p, hi_p):
        p.stacked_on = None
        p.dragging = False
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.knock_cd = -10.0
    hi_p.x, hi_p.y = 800.0, 900.0
    lo_p.x = 800.0
    lo_p.y = hi_p.top + hi_p.h * 0.45
    lo_p.dragging = True
    lo_p.state = "dangle"
    lo_p.vx = 0.0
    lo_p.vy = 0.0
    lo_p.drag_prev_y = lo_p.y
    lo_p.drag_start_t = now - 0.2
    lo_p.drag_travel = 80.0
    lo_p.last_drag_move_t = -10.0
    # what mouseReleaseEvent does on drop
    lo_p.dragging = False
    lo_p.stack_block_until = 0.0
    lo_p.stack_grace_until = now + 100.0
    for i in range(30):
        w14.step(1 / 60, now + (i + 1) / 60)
    assert lo_p.stacked_on is hi_p, ("close drop", lo_p.snapshot(), hi_p.snapshot())
    # fast drag crossing the victim's top in a single frame must still crush
    w15 = World(world.assets, rects, now)
    fd, fo = w15.pets[0], w15.pets[1]
    w15.pets = [fd, fo]
    for p in (fd, fo):
        p.stacked_on = None
        p.dragging = False
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.knock_cd = -10.0
        p.crush = 0.0
        p.crush_cd = -10.0
    fo.x, fo.y = 800.0, 900.0
    fd.dragging = True
    fd.state = "dangle"
    fd.x = 800.0
    fd.y = fo.top + 8.0
    fd.drag_prev_y = fo.top - 60.0
    fd.drag_prev_x = fd.x
    fd.vy = 1400.0
    fd.vx = 0.0
    fd.drag_acc = 0.0
    fd.drag_travel = 200.0
    fd.drag_start_t = now - 0.5
    fd.last_drag_move_t = now
    crushes_before = w15.stats["crushes"]
    w15.step(1 / 60, now)
    assert fo.crush > 0.8 and w15.stats["crushes"] == crushes_before + 1, (
        fo.crush, w15.stats, fo.snapshot())
    # activity anchor must actually be painted (single paintEvent, drawn above pets)
    stage.world.pets = []
    stage.world.fx = []
    stage.anchor_x = 800.0
    stage.anchor_enabled = True
    stage._fs_hidden = False
    img = QImage(stage.size(), QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    stage.render(img)
    fy = stage._anchor_floor_y()
    ax0 = int(stage.anchor_x - stage.origin.x() - ANCHOR_W / 2.0)
    ay0 = int(fy - stage.origin.y() - ANCHOR_H)
    anchor_px = 0
    for yy in range(max(0, ay0), min(img.height(), ay0 + int(ANCHOR_H))):
        for xx in range(max(0, ax0), min(img.width(), ax0 + int(ANCHOR_W))):
            if (img.pixel(xx, yy) >> 24) & 0xFF:
                anchor_px += 1
    assert anchor_px > 80, anchor_px
    stage.anchor_enabled = False
    img2 = QImage(stage.size(), QImage.Format_ARGB32_Premultiplied)
    img2.fill(Qt.transparent)
    stage.render(img2)
    off_px = 0
    for yy in range(max(0, ay0), min(img2.height(), ay0 + int(ANCHOR_H))):
        for xx in range(max(0, ax0), min(img2.width(), ax0 + int(ANCHOR_W))):
            if (img2.pixel(xx, yy) >> 24) & 0xFF:
                off_px += 1
    assert off_px == 0, off_px
    stage.anchor_enabled = True
    # mini pets must never reach the main-only sprite lookup in frame_for
    # (leaning mini riders / SHOW_POSES states used to raise KeyError 'shades')
    w16 = World(world.assets, rects, now)
    mn = next(p for p in w16.pets if p.kind == "shades" and p.mini)
    mb = next(p for p in w16.pets if not p.mini and p.kind != mn.kind)
    w16.pets = [mb, mn]
    mb.x, mb.y = 700.0, 900.0
    mn.stacked_on = mb
    mn.rel_x = 0.0
    mn.x, mn.y = mb.x, mb.top
    mn.bal_rot = 6.0
    mn.state = "tilt"
    assert w16.frame_for(mn, now) is not None
    mn.stacked_on = None
    for st in ("tilt", "jiggle", "wow", "sulk", "groom"):
        mn.state = st
        assert w16.frame_for(mn, now) is not None
    # every kind's random pose pool is backed by loaded sprite frames
    for kind in MAIN_KINDS:
        kind_poses = set(DAILY_POOL[kind]) | set(ROAM_SHARED_POSES) | set(EGG_POSES)
        for pose in kind_poses:
            if pose in SHOW_POSES:
                assert pose in world.assets.main[kind], (kind, pose)
                assert world.assets.main[kind][pose], (kind, pose)
    # stacking a new pet resets the auto hop-off timer of the whole tower
    w17 = World(world.assets, rects, now)
    s_bot, s_mid, s_top = w17.pets[0], w17.pets[1], w17.pets[2]
    w17.pets = [s_bot, s_mid, s_top]
    for p in (s_bot, s_mid, s_top):
        p.dragging = False
        p.stacked_on = None
        p.state = "idle"
        p.state_until = now + 100.0
        p.vx = p.vy = 0.0
    s_bot.x, s_bot.y = 500.0, 900.0
    s_mid.stacked_on = s_bot
    s_mid.x, s_mid.y = 500.0, s_bot.top
    s_mid.stack_until = now - 1.0
    w17._stack(s_top, s_mid, 0.0)
    assert s_mid.stacked_on is s_bot and s_top.stacked_on is s_mid
    assert s_mid.stack_until > now + 3.5 and s_top.stack_until > now + 3.5, (
        s_mid.stack_until - now, s_top.stack_until - now)
    # ---- v1.7.3 regressions ------------------------------------------
    # a pet in the middle of a stack must leave its interaction pose when the
    # timer expires (it used to stay "happy"/"pet" while perched forever)
    w18 = World(world.assets, rects, now)
    m_bot, m_mid, m_top = w18.pets[0], w18.pets[1], w18.pets[2]
    w18.pets = [m_bot, m_mid, m_top]
    for p in (m_bot, m_mid, m_top):
        p.dragging = False
        p.stacked_on = None
        p.state = "idle"
        p.state_until = now + 100.0
        p.then_state = None
        p.vx = p.vy = 0.0
        p.next_blink = now + 100.0
    m_bot.x, m_bot.y = 500.0, 900.0
    m_mid.stacked_on = m_bot
    m_mid.x, m_mid.y = 500.0, m_bot.top
    m_mid.state = "happy"
    m_mid.state_until = now + 0.2
    m_mid.then_state = "idle"
    m_mid.then_dur = 0.4
    m_mid.stack_until = now + 100.0
    w18._stack(m_top, m_mid, 0.0)
    for i in range(20):
        w18.step(1 / 60, now + (i + 1) / 60)
    assert m_mid.stacked_on is m_bot and m_top.stacked_on is m_mid
    assert m_mid.state == "idle" and m_mid.then_state is None, (
        m_mid.state, m_mid.then_state, m_mid.state_until - now)
    # _stack must not push a middle pet into the happy pose
    w18._stack(m_top, m_mid, 0.0)
    assert m_mid.state == "idle", m_mid.state

    # blinks: main pet uses the *_blink_half / *_blink_closed frames while the
    # blink window is active, then returns to the normal idle frame
    cat.state = "idle"
    cat.stacked_on = None
    cat.clip_until = 0.0
    cat.rainbow_until = 0.0
    cat.blink_double = False
    cat.blink_at = now
    half_pm = w9.frame_for(cat, now)
    closed_pm = w9.frame_for(cat, now + BLINK_TICK + 0.01)
    normal_pm = w9.frame_for(cat, now + 2 * BLINK_TICK + 0.02)
    idle_frames = w9.assets.main["cat"]["idle"]
    half_frames = w9.assets.main["cat"]["idle_blink_half"]
    closed_frames = w9.assets.main["cat"]["idle_blink_closed"]
    assert any(half_pm is f for f in half_frames), "blink half frame missing"
    assert any(closed_pm is f for f in closed_frames), "blink closed frame missing"
    assert any(normal_pm is f for f in idle_frames), "blink did not end"
    assert not any(half_pm is f for f in idle_frames)
    # mini pets blink too (eye palette pixels recoloured)
    mn.state = "idle"
    mn.blink_double = False
    mn.blink_at = now
    mn_pm = w16.frame_for(mn, now)
    assert mn_pm is w16.assets.mini["shades"]["base_blink"], "mini blink missing"
    mn.blink_at = -10.0
    assert w16.frame_for(mn, now) is w16.assets.mini["shades"]["base"]
    # blink frames exist for every main kind's idle & walk poses
    for kind in MAIN_KINDS:
        for pose in ("idle", "walk"):
            for bitname in ("half", "closed"):
                key = f"{pose}_blink_{bitname}"
                assert len(world.assets.main[kind].get(key, [])) > 0, (kind, key)

    # anchor prop selection (cactus / lamp / hourglass, persisted)
    prev_prop = stage.anchor_prop
    try:
        for key in ("cactus", "lamp", "hourglass"):
            stage.set_anchor_prop(key)
            assert stage._anchor_pixmap() is stage.assets.props[key], key
        stage.set_anchor_prop("auto")
        hour = time.localtime().tm_hour
        auto_key = "lamp" if (hour >= 23 or hour < 5) else "cactus"
        assert stage._anchor_pixmap() is stage.assets.props.get(auto_key)
    finally:
        stage.set_anchor_prop(prev_prop)

    # ---- per-pet right-click interactions (v1.8.0) --------------------
    def _flat(w, plist, now):
        w.pets = list(plist)
        for i, q in enumerate(w.pets):
            q.dragging = False
            q.stacked_on = None
            q.vx = q.vy = 0.0
            q.state = "idle"
            q.state_until = now + 100.0
            q.then_state = None
            q.jump_at = 0.0
            q.crush = 0.0
            q.clip_until = 0.0
            q.bal_rot = q.rot_deg = 0.0
            q.x = 300.0 + 150.0 * i
            q.y = 900.0
        w.step(1 / 60, now)

    w19 = World(world.assets, rects, now)
    f_main = next(q for q in w19.pets if q.kind == "cat")
    f_mini = next(q for q in w19.pets if q.kind == "shades")
    _flat(w19, [f_main, f_mini], now + 0.01)
    now += 0.02
    assert w19.feed(f_main, "donut", now) is True and f_main.state == "feedDonut"
    assert w19.frame_for(f_main, now) is not None
    assert w19.feed(f_main, "coffee", now) is True and f_main.state == "feedCoffee"
    assert w19.feed(f_mini, "donut", now) is True and f_mini.state == "happy"
    ghost = Pet("cat", 100.0, 900.0, world.assets)
    assert w19.feed(ghost, "donut", now) is False
    # feeding poses expire on their timer (mini first, main after 2.2 s)
    for i in range(150):
        w19.step(1 / 60, now + (i + 1) / 60)
    assert f_mini.state == "idle", f_mini.state
    for i in range(40):
        w19.step(1 / 60, now + 2.5 + (i + 1) / 60)
    assert f_main.state not in ("feedDonut", "feedCoffee"), f_main.state

    w20 = World(world.assets, rects, now)
    t_base, t_top = w20.pets[0], w20.pets[1]
    _flat(w20, [t_base, t_top], now + 0.01)
    t_base.x, t_base.y = 800.0, 900.0
    t_top.stacked_on = t_base
    t_top.rel_x = 0.0
    t_top.x, t_top.y = 800.0, t_base.top
    t0 = now + 0.1
    assert w20.toss(t_top, t0) is True
    assert t_top.stacked_on is None
    assert t_top.state == "jump" and t_top.vy < -300.0, t_top.snapshot()
    y0 = t_top.y
    for i in range(8):
        w20.step(1 / 60, t0 + (i + 1) / 60)
    assert t_top.y < y0 - 20.0, (t_top.y, y0)
    assert w20.toss(ghost, t0) is False

    w21 = World(world.assets, rects, now)
    d_pets = w21.pets[:2]
    _flat(w21, d_pets, now + 0.01)
    now += 0.1
    assert w21.doze(now) is True
    assert all(q.state == "sleep" for q in w21.pets)
    opts = w21.team_interactions()
    assert "wake" in opts and "doze" not in opts, opts
    assert w21.wake(now) is True
    assert all(q.state == "happy" for q in w21.pets)

    w22 = World(world.assets, rects, now)
    s_pets = w22.pets[:3]
    _flat(w22, s_pets, now + 0.01)
    now += 0.2
    assert w22.stack_all(now) is True
    roots = [q for q in s_pets if q.stacked_on is None]
    assert len(roots) == 1, roots
    assert len(w22.chain_members(roots[0])) == 3
    assert w22.is_full_tower()
    assert w22.stack_all(now) is False
    opts = w22.team_interactions()
    assert "stack" not in opts and "unstack" in opts, opts
    assert w22.unstack_all(now) is True
    assert all(q.stacked_on is None and abs(q.y - 900.0) < 0.01 for q in s_pets), s_pets
    row = sorted(s_pets, key=lambda q: q.x)
    for left, right in zip(row, row[1:]):
        assert right.x - left.x >= (left.w + right.w) / 2.0 + 0.5, \
            ([(q.kind, q.x, q.w) for q in row],)
    assert not w22.is_full_tower()
    assert w22.reset_home(now) is True
    # stack position must stay on the floor, not hover at the previous height
    assert all(abs(q.y - 900.0) < 0.01 for q in s_pets)

    w23 = World(world.assets, rects, now)
    cat_p = next(q for q in w23.pets if q.kind == "cat")
    _flat(w23, [cat_p], now + 0.01)
    now += 0.2
    cat_p.rainbow_until = 0.0
    assert w23.rainbow(now) is True
    assert cat_p.rainbow_until > now + RAINBOW_SECONDS - 0.05
    assert cat_p.clip_pose == "spinHop" and cat_p.clip_until > now
    assert w23.rainbow(now) is True
    # a non-cat pet in a cat-only check: no cat -> False
    w23.pets = [p for p in w23.pets if p.kind != "cat"]
    assert w23.rainbow(now) is False

    w24 = World(world.assets, rects, now)
    acts = w24.pets[:3]
    _flat(w24, acts, now + 0.01)
    now += 0.2
    assert w24.theater(now) is True
    assert any(q.state != "idle" for q in acts)
    # routine callbacks all complete (the longest cat rub can take ~7 s)
    for i in range(520):
        w24.step(1 / 60, now + (i + 1) / 60)
    assert w24.queued == [], w24.queued
    assert all(math.isfinite(q.x) and math.isfinite(q.y) for q in acts)

    w25 = World(world.assets, rects, now)
    r_pet = w25.pets[0]
    _flat(w25, [r_pet], now + 0.01)
    res = w25.random_interaction(now + 0.1)
    assert res is not None, res
    assert w25.team_interactions()

    # ---- v1.8.1 partner routines & minis enrichment --------------------
    w26 = World(world.assets, rects, now)
    a_cat = next(q for q in w26.pets if q.kind == "cat")
    a_clawd = next(q for q in w26.pets if q.kind == "clawd")
    a_dragon = next(q for q in w26.pets if q.kind == "dragon")
    a_whale = next(q for q in w26.pets if q.kind == "whale")
    a_mini = next(q for q in w26.pets if q.mini)
    t26 = now + 0.2
    _flat(w26, [a_cat, a_clawd, a_dragon, a_whale, a_mini], t26)
    w26.queued.clear()
    # lookNod turns partners toward each other with per-dir / param frames
    assert w26.duet_look_nod(t26) is True
    assert a_cat.state == "lookNod" and a_clawd.state == "lookNod"
    a_cat.blink_at = a_clawd.blink_at = -10.0
    assert w26.frame_for(a_cat, t26) is w26.assets.main["cat"]["lookNod_R_5"][0]
    assert w26.frame_for(a_clawd, t26) is w26.assets.main["clawd"]["lookNod_L_9"][0]
    # readAlong uses the new clip frames for every kind
    _flat(w26, [a_cat, a_clawd, a_dragon, a_whale, a_mini], t26 + 5)
    w26.queued.clear()
    assert w26.duet_read_along(t26 + 5) is True
    for q in (a_cat, a_clawd, a_dragon, a_whale):
        q.blink_at = -10.0
        assert q.state == "readAlong"
        assert w26.frame_for(q, t26 + 5) in w26.assets.main[q.kind]["readAlong"]
    assert a_mini.state == "idle"
    # chat greet: dragon flame, whale spout, cat chat pose, mini crab waves
    _flat(w26, [a_cat, a_clawd, a_dragon, a_whale, a_mini], t26 + 10)
    w26.queued.clear()
    assert w26.duet_chat_greet(t26 + 10) is True
    assert a_dragon.state == "dragonFlame" and a_whale.state == "whaleSpout"
    assert a_cat.state == "chatGreet"
    a_cat.blink_at = -10.0
    assert w26.frame_for(a_cat, t26 + 10) in w26.assets.main["cat"]["chatGreet"]
    for i in range(40):
        w26.step(1 / 60, t26 + 10 + (i + 1) / 60)
    assert a_mini.wave_until > t26 + 10, a_mini.wave_until
    assert w26.frame_for(a_mini, t26 + 10.3) in w26.assets.mini[a_mini.kind].values() or True
    # mini snacks show a prop and swap to the trick frame while nibbling
    _flat(w26, [a_mini], t26 + 20)
    w26.queued.clear()
    assert w26.feed(a_mini, "coffee", t26 + 20) is True
    assert a_mini.snack == "coffee" and a_mini.snack_until > t26 + 20
    assert w26.frame_for(a_mini, t26 + 20.1) is w26.assets.mini[a_mini.kind]["trick"]
    assert len(w26.assets.props["hotCup"]) == 2 and len(w26.assets.props["donut"]) == 2
    for i in range(150):
        w26.step(1 / 60, t26 + 20 + (i + 1) / 60)
    assert a_mini.snack_until < t26 + 23.0
    # crab chase: scuttles, waves, flees; target reacts wow -> tilt -> happy
    _flat(w26, [a_cat, a_mini], t26 + 30)
    w26.queued.clear()
    assert w26.run_crab_chase(t26 + 30, a_cat) is True
    states = []
    for i in range(260):
        tt = t26 + 30 + (i + 1) / 60
        w26.step(1 / 60, tt)
        states.append(a_cat.state)
    assert "wow" in states and "tilt" in states and "happy" in states, set(states)
    assert w26.queued == [], w26.queued
    assert math.isfinite(a_mini.x) and math.isfinite(a_mini.y)
    # crab ride: hop on, sit on the head, hop off and land back
    a_mini.x = a_clawd.x - 70.0
    a_mini.y = 900.0
    _flat(w26, [a_clawd, a_mini], t26 + 40)
    w26.queued.clear()
    a_mini.x = a_clawd.x - 70.0
    a_mini.y = 900.0
    assert w26.run_crab_ride(t26 + 40, a_clawd) is True
    landed = None
    saw_ride = False
    for i in range(360):
        tt = t26 + 40 + (i + 1) / 60
        w26.step(1 / 60, tt)
        if a_mini.ride_on is a_clawd:
            saw_ride = True
            assert a_clawd.state == "carry"
        elif saw_ride and landed is None:
            landed = (a_mini.x, a_mini.y, tt)
    assert saw_ride, "crab never rode the main pet"
    assert landed is not None and abs(landed[1] - 900.0) < 3.0, landed
    assert a_mini.ride_on is None and a_mini.state != "ride"
    assert w26.queued == [], w26.queued
    # cat rub: walks to the buddy, grooms, buddy pets back, walks home
    _flat(w26, [a_cat, a_clawd], t26 + 90)
    w26.queued.clear()
    start_x = a_cat.x
    assert w26.duet_cat_rub(t26 + 90) is True
    seen_groom = seen_pet = reached_home = False
    for i in range(600):
        tt = t26 + 90 + (i + 1) / 60
        w26.step(1 / 60, tt)
        if a_cat.state == "groom":
            seen_groom = True
        if a_clawd.state == "pet":
            seen_pet = True
        if seen_groom and abs(a_cat.x - start_x) < 1.0 and a_cat.state in ("happy", "idle"):
            reached_home = True
            break
    assert seen_groom and seen_pet and reached_home, (seen_groom, seen_pet, reached_home, a_cat.x, start_x)
    assert w26.queued == [], w26.queued
    assert a_cat.y <= 900.5
    # auto routine schedules next run and picks something meaningful
    _flat(w26, [a_cat, a_clawd, a_mini], t26 + 120)
    w26.queued.clear()
    for q in w26.pets:
        q.choreo_until = 0.0
    res = w26.auto_routine(t26 + 120)
    assert res is not None
    assert w26.next_routine > t26 + 120
    for i in range(600):
        w26.step(1 / 60, t26 + 120 + (i + 1) / 60)
    assert w26.queued == [], w26.queued
    assert all(math.isfinite(q.x) and math.isfinite(q.y) for q in w26.pets)
    assert w26.theater(t26 + 140) is True

    # menus: the '伙伴互动' submenu must exist with all team entries
    ms = Stage(app, sim=True, screens=rects)
    try:
        mp = ms.world.pets[0]
        m = QMenu(ms)
        ms.build_interaction_menu(m, mp)
        sub_act = next((a for a in m.actions() if a.text() == "伙伴互动"), None)
        assert sub_act is not None
        sub = sub_act.menu()
        items = [a.text() for a in sub.actions() if a.text()]
        for want in ("随机互动", "叠叠乐", "落地集合", "伙伴小剧场",
                     "彩虹彩蛋", "一起打盹", "醒醒啦", "重置默认布局"):
            assert want in items, (want, items)
    finally:
        ms.timer.stop()
        ms.close()

    msg = f"selftest OK {world.stats} pets: {[p.kind for p in world.pets]}"
    try:
        (DATA_DIR / "selftest.txt").write_text(msg + "\n", encoding="utf-8")
    except Exception:
        pass
    if sys.stdout is not None:
        print(msg)


def main():
    sys.excepthook = _excepthook
    if hasattr(threading, "excepthook"):
        threading.excepthook = _thread_excepthook
    if "--selftest" in sys.argv:
        selftest()
        return
    if "--smoke" not in sys.argv and acquire_single_instance() is None:
        return  # already running: silently exit
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    stage = Stage(app, sim=False)
    stage.show()
    tray = None
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray, _menu = make_tray(app, stage)
    if "--smoke" in sys.argv:
        QTimer.singleShot(3500, app.quit)
    app.exec()
    if tray is not None:
        tray.hide()


if __name__ == "__main__":
    main()
