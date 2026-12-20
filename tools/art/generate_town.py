"""生成霓虹小镇主街背景（2048x1536）与夜间发光叠加层。"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import layout
from palette import (BG, DARK_PURPLE, NEON_CYAN, NEON_GREEN, NEON_PINK, NEON_PURPLE, ORANGE, WARM_YELLOW,
                     d_ellipse, d_line, d_poly, d_px, d_rect, draw_text, draw_text_vertical, glow_layer, light_pool,
                     mix, new_rgba, rgba, shade, text_width)

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "helloagents-ai-town" / "assets" / "tilesets"
W, H = layout.TOWN_W, layout.TOWN_H
T = 32
rng = random.Random(20261220)


# ---------------------------------------------------------------------------
# 通用地面
# ---------------------------------------------------------------------------
def speckle(d, x0, y0, x1, y1, base, n, spread=0.08):
    for _ in range(n):
        x = rng.randint(x0, x1 - 1)
        y = rng.randint(y0, y1 - 1)
        c = shade(base, rng.uniform(-spread, spread))
        d.point((x, y), fill=rgba(c, 255))


def draw_ground(img: Image.Image, d: ImageDraw.ImageDraw):
    # 基础沥青
    d_rect(d, (0, 0, W, H), "#141A2C")
    # 各街区地块（建筑后方的地面）
    for tx0, ty0, tx1, ty1, col in [
        (0, 0, 63, 10, "#1B2238"), (0, 17, 63, 23, "#1B2238"), (0, 31, 63, 37, "#1A2035"),
        (0, 45, 63, 47, "#1A2035"),
    ]:
        d_rect(d, (tx0 * T, ty0 * T, (tx1 + 1) * T, (ty1 + 1) * T), col)

    # 道路（沥青，略深）
    roads = [(2, 12, 62, 15), (2, 25, 62, 28), (2, 43, 62, 44), (1, 11, 3, 44), (60, 11, 62, 44)]
    for x0, y0, x1, y1 in roads:
        d_rect(d, (x0 * T, y0 * T, (x1 + 1) * T, (y1 + 1) * T), "#1A2036")
        speckle(d, x0 * T, y0 * T, (x1 + 1) * T, (y1 + 1) * T, "#1A2036", 260)

    # 人行道（浅色石砖）
    sidewalks = [(2, 11, 62, 11), (2, 16, 62, 16), (2, 24, 62, 24), (2, 29, 62, 30), (2, 37, 62, 38)]
    for x0, y0, x1, y1 in sidewalks:
        d_rect(d, (x0 * T, y0 * T, (x1 + 1) * T, (y1 + 1) * T), "#2B3552")
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                if rng.random() < 0.35:
                    d_rect(d, (tx * T + 1, ty * T + 1, tx * T + T - 2, ty * T + T - 2), shade("#2B3552", rng.uniform(-0.06, 0.08)))
        # 砖缝
        for tx in range(x0, x1 + 2):
            d_line(d, [(tx * T, y0 * T), (tx * T, (y1 + 1) * T)], "#222B45", 1)
        for ty in range(y0, y1 + 2):
            d_line(d, [(x0 * T, ty * T), ((x1 + 1) * T, ty * T)], "#222B45", 1)
        # 路缘高光
        d_line(d, [(x0 * T, y0 * T), ((x1 + 1) * T, y0 * T)], "#3D4A6E", 1)

    # 车道标线
    for y in (13 * T + 14, 27 * T + 8):
        for x in range(3 * T, 62 * T, 64):
            if 16 * T <= x <= 32 * T and y > 20 * T:
                continue
            d_rect(d, (x, y, x + 30, y + 3), "#C9A54A")
    # 斑马线：广场两侧、主干道
    for x0 in (16 * T, 30 * T):
        for i in range(6):
            d_rect(d, (x0 + i * 14, 25 * T + 6, x0 + i * 14 + 7, 29 * T - 6), "#8E9BB8", 175)
    for x0 in (22 * T, 42 * T):
        for i in range(5):
            d_rect(d, (x0 + i * 12, 12 * T + 8, x0 + i * 12 + 6, 16 * T - 4), "#8E9BB8", 165)
    # 停车位/箭头
    for x in (700, 1000, 1560):
        d_poly(d, [(x, 880), (x + 14, 880), (x + 14, 900), (x + 22, 900), (x + 7, 916), (x - 8, 900), (x, 900)], "#5E6B8A", 130)

    # 中央广场（铺装 + 环形花纹）
    px0, py0, px1, py1 = 16 * T, 16 * T, 33 * T, 25 * T
    d_rect(d, (px0, py0, px1, py1), "#2E3A58")
    for ty in range(16, 25):
        for tx in range(16, 33):
            col = "#33405F" if (tx + ty) % 2 == 0 else "#2C3854"
            d_rect(d, (tx * T + 1, ty * T + 1, tx * T + T - 2, ty * T + T - 2), col)
    cx, cy = 784, 672
    for r, col in ((196, "#3B4A70"), (170, "#2A3552"), (120, "#3A486C"), (84, "#2C3856")):
        d_ellipse(d, (cx - r, cy - r * 0.72, cx + r, cy + r * 0.72), col)
        d_ellipse(d, (cx - r + 3, cy - r * 0.72 + 3, cx + r - 3, cy + r * 0.72 - 3), "#33405F")
    # 花坛（广场四角）
    for fx, fy in ((560, 560), (980, 560), (560, 760), (980, 760)):
        d_rect(d, (fx, fy, fx + 40, fy + 28), "#3A4666")
        d_rect(d, (fx + 4, fy + 4, fx + 36, fy + 24), "#2A5A4A")
        for _ in range(10):
            hx = rng.randint(fx + 6, fx + 34)
            hy = rng.randint(fy + 6, fy + 22)
            d_px(d, hx, hy, rng.choice(["#FF8FD1", "#FFD166", "#A66CFF", "#65F7AD"]))
            d_px(d, hx, hy - 1, "#3E8A62")

    # 滨河木栈道
    bx0, by0, bx1, by1 = 2 * T, 38 * T, 63 * T, 40 * T
    d_rect(d, (bx0, by0, bx1, by1), "#3F3450")
    for y in range(by0, by1, 8):
        d_line(d, [(bx0, y), (bx1, y)], "#2E2740", 1)
        for x in range(bx0 + (y // 8 % 2) * 16, bx1, 32):
            d_line(d, [(x, y), (x, y + 8)], "#2E2740", 1)
    d_line(d, [(bx0, by0), (bx1, by0)], "#5A4A6E", 2)

    # 运河水面
    cx0, cy0, cx1, cy1 = 0, 40 * T, W, 43 * T
    d_rect(d, (cx0, cy0, cx1, cy1), "#11324A")
    for i in range(0, cy1 - cy0, 6):
        t = i / (cy1 - cy0)
        col = mix("#11324A", "#1C5A78", 0.35 + 0.25 * math.sin(t * math.pi))
        d_rect(d, (cx0, cy0 + i, cx1, cy0 + i + 5), col)
    for _ in range(260):
        wx = rng.randint(0, W - 1)
        wy = rng.randint(cy0 + 4, cy1 - 4)
        wl = rng.randint(6, 22)
        d_line(d, [(wx, wy), (wx + wl, wy)], rng.choice(["#2C7DA0", "#3B97B8", "#1F6786"]), 1, 200)
    # 河岸石墙
    d_rect(d, (0, cy0 - 4, W, cy0 + 4), "#4A5678")
    d_rect(d, (0, cy1 - 4, W, cy1 + 4), "#3D4868")
    for x in range(0, W, 24):
        d_line(d, [(x, cy0 - 4), (x, cy0 + 4)], "#37425F", 1)
        d_line(d, [(x + 12, cy1 - 4), (x + 12, cy1 + 4)], "#2E3854", 1)
    # 护栏（河岸边）
    for x in range(0, W, 48):
        if 20 * T - 8 <= x <= 25 * T or 44 * T - 8 <= x <= 49 * T:
            continue
        d_rect(d, (x, 37 * T + 22, x + 3, 38 * T), "#5A678C")
    for x0, x1 in ((0, 20 * T - 8), (25 * T, 44 * T - 8), (49 * T, W)):
        d_line(d, [(x0, 37 * T + 24), (x1, 37 * T + 24)], "#6B7AA3", 2)

    # 运河桥（石桥 + 桥栏）
    for bx0 in (20 * T, 44 * T):
        bx1 = bx0 + 5 * T
        d_rect(d, (bx0, 38 * T, bx1, 43 * T), "#3A4566")
        for y in range(38 * T, 43 * T, 16):
            d_line(d, [(bx0, y), (bx1, y)], "#2C3654", 1)
        for x in range(bx0 + 16, bx1, 32):
            d_line(d, [(x, 38 * T), (x, 43 * T)], "#2C3654", 1)
        # 桥栏
        for side_y in (38 * T, 43 * T - 4):
            d_rect(d, (bx0, side_y - 3, bx1, side_y + 3), "#586A94")
            for x in range(bx0, bx1 + 1, 24):
                d_rect(d, (x, side_y - 8, x + 4, side_y + 6), "#6E80AC")
                d_px(d, x + 1, side_y - 8, "#93A6D0")
        # 桥灯
        for lx in (bx0 + 8, bx1 - 12):
            d_rect(d, (lx, 37 * T + 6, lx + 4, 38 * T + 8), "#3A4566")
            d_rect(d, (lx - 2, 37 * T + 2, lx + 6, 37 * T + 7), "#FFE9A8")

    # 老城区前地砖
    d_rect(d, (34 * T, 43 * T, 55 * T, 45 * T), "#3A3550")
    for ty in range(43, 45):
        for tx in range(34, 55):
            d_rect(d, (tx * T + 1, ty * T + 1, tx * T + T - 2, ty * T + T - 2), "#403A58" if (tx + ty) % 2 else "#352F4C")

    # 井盖、水洼
    for mx, my in ((420, 884), (1260, 470), (1620, 860), (360, 1380)):
        d_ellipse(d, (mx - 12, my - 8, mx + 12, my + 8), "#2A314A")
        d_ellipse(d, (mx - 9, my - 6, mx + 9, my + 6), "#232942")
        for k in range(-6, 7, 4):
            d_line(d, [(mx + k, my - 5), (mx + k, my + 5)], "#333B57", 1)
    for px, py, pw in ((300, 460, 44), (880, 880, 56), (1500, 470, 40), (1180, 1380, 50), (620, 1200, 36)):
        d_ellipse(d, (px - pw // 2, py - 7, px + pw // 2, py + 7), "#2A3A5E", 150)
        d_ellipse(d, (px - pw // 2 + 6, py - 4, px + pw // 2 - 10, py + 2), "#3C5480", 120)


# ---------------------------------------------------------------------------
# 建筑构件
# ---------------------------------------------------------------------------
def wall_texture(d, rect, base, style="panel", seed=1):
    x0, y0, x1, y1 = rect
    r = random.Random(seed)
    d_rect(d, rect, base)
    if style == "brick":
        bh = 8
        for row, y in enumerate(range(y0, y1, bh)):
            off = (row % 2) * 8
            d_line(d, [(x0, y), (x1, y)], shade(base, -0.18), 1)
            for x in range(x0 + off, x1, 16):
                d_line(d, [(x, y), (x, min(y1, y + bh))], shade(base, -0.12), 1)
                if r.random() < 0.25:
                    d_rect(d, (x + 1, y + 1, min(x + 15, x1), min(y + bh - 1, y1)), shade(base, r.uniform(-0.07, 0.07)))
    elif style == "panel":
        for y in range(y0 + 24, y1, 24):
            d_line(d, [(x0, y), (x1, y)], shade(base, -0.2), 1)
            d_line(d, [(x0, y + 1), (x1, y + 1)], shade(base, 0.08), 1)
        for x in range(x0 + 32, x1, 48):
            d_line(d, [(x, y0), (x, y1)], shade(base, -0.12), 1)
    elif style == "metal":
        for y in range(y0, y1, 6):
            d_line(d, [(x0, y), (x1, y)], shade(base, -0.12), 1)
        for x in range(x0 + 10, x1, 24):
            d_px(d, x, y0 + 6, shade(base, 0.35))
            d_px(d, x, y1 - 6, shade(base, 0.35))
    elif style == "wood":
        for x in range(x0, x1, 10):
            d_line(d, [(x, y0), (x, y1)], shade(base, -0.15), 1)
            d_line(d, [(x + 1, y0), (x + 1, y1)], shade(base, 0.06), 1)
    # 统一的光照：左上亮、右下暗
    d_rect(d, (x0, y0, x1, y0 + 3), shade(base, 0.22))
    d_rect(d, (x0, y0, x0 + 3, y1), shade(base, 0.12))
    d_rect(d, (x1 - 4, y0, x1, y1), shade(base, -0.28))
    d_rect(d, (x0, y1 - 5, x1, y1), shade(base, -0.32))


def window(d, gd, x, y, w, h, lit=False, color=WARM_YELLOW, frame="#141A2E", curtain=True, seed=0):
    r = random.Random(seed)
    d_rect(d, (x - 3, y - 3, x + w + 3, y + h + 3), frame)
    d_rect(d, (x - 2, y - 2, x + w + 2, y + h + 2), shade(frame, 0.18))
    if lit:
        top = mix(color, "#FFFFFF", 0.25)
        d_rect(d, (x, y, x + w, y + h), color)
        d_rect(d, (x, y, x + w, y + h // 3), top)
        # 室内剪影：窗帘 / 人影 / 植物
        if curtain and r.random() < 0.7:
            cw = r.randint(4, max(5, w // 3))
            d_rect(d, (x, y, x + cw, y + h), shade(color, -0.25), 220)
            d_rect(d, (x + w - cw, y, x + w, y + h), shade(color, -0.25), 220)
        if r.random() < 0.35:
            sx = x + r.randint(w // 3, max(w // 3 + 1, w - 6))
            d_rect(d, (sx, y + h // 2, sx + 4, y + h), shade(color, -0.5), 180)
            d_ellipse(d, (sx - 1, y + h // 2 - 5, sx + 5, y + h // 2 + 1), shade(color, -0.5), 180)
        if r.random() < 0.3:
            d_rect(d, (x + 4, y + h - 6, x + 8, y + h), shade(color, -0.45), 200)
            d_px(d, x + 5, y + h - 8, "#2F6B4A")
            d_px(d, x + 7, y + h - 9, "#3E8A62")
        gd.rectangle([x, y, x + w, y + h], fill=rgba(color, 90))
    else:
        d_rect(d, (x, y, x + w, y + h), "#1B2A48")
        d_rect(d, (x, y, x + w, y + h // 2), "#22375C")
        # 玻璃反光斜纹
        for k in range(0, w + h, 7):
            if k < w:
                d_line(d, [(x + k, y), (x + k + min(h, w - k), y + min(h, w - k))], "#31507E", 1, 120)
            else:
                d_line(d, [(x + w, y + k - w), (x + w - min(h, k - w + 4), y + k - w + min(h, k - w + 4))], "#31507E", 1, 90)
        if r.random() < 0.3:
            d_rect(d, (x + 2, y + h - 8, x + w - 2, y + h - 2), "#2C4A6E", 180)
    # 窗框十字
    d_line(d, [(x + w // 2, y), (x + w // 2, y + h)], frame, 2)
    d_line(d, [(x, y + h // 2), (x + w, y + h // 2)], frame, 2)
    # 窗台
    d_rect(d, (x - 4, y + h + 2, x + w + 4, y + h + 5), shade(frame, 0.3))
    d_rect(d, (x - 4, y + h + 5, x + w + 4, y + h + 6), "#0D1120", 200)


def neon_sign(d, gd, x, y, text, color, scale=2, vertical=False, plate="#12162A", pad=5):
    if vertical:
        w = 5 * scale + pad * 2
        h = len(text) * 9 * scale - 4 * scale + pad * 2
    else:
        w = text_width(text, scale) + pad * 2
        h = 7 * scale + pad * 2
    # 背板
    d_rect(d, (x - 2, y - 2, x + w + 2, y + h + 2), "#0A0D1A", 220)
    d_rect(d, (x, y, x + w, y + h), plate)
    d_rect(d, (x, y, x + w, y + 1), shade(color, -0.4))
    d_rect(d, (x, y + h - 1, x + w, y + h), shade(color, -0.55))
    if vertical:
        draw_text_vertical(d, x + pad, y + pad, text, mix(color, "#FFFFFF", 0.55), scale)
        draw_text_vertical(gd, x + pad, y + pad, text, color, scale)
    else:
        draw_text(d, x + pad, y + pad, text, mix(color, "#FFFFFF", 0.55), scale, shadow=shade(color, -0.6))
        draw_text(gd, x + pad, y + pad, text, color, scale)
    # 招牌光晕
    gd.rectangle([x - 3, y - 3, x + w + 3, y + h + 3], fill=rgba(color, 46))
    return w, h


def ac_unit(d, x, y, w=28, h=20):
    d_rect(d, (x, y, x + w, y + h), "#55617F")
    d_rect(d, (x, y, x + w, y + 2), "#7B89A8")
    d_rect(d, (x + 2, y + 3, x + w - 2, y + h - 2), "#3C4763")
    cx, cy = x + w // 2, y + h // 2 + 1
    r = min(w, h) // 2 - 4
    d_ellipse(d, (cx - r, cy - r, cx + r, cy + r), "#252D45")
    for a in range(0, 360, 45):
        rad = math.radians(a)
        d_line(d, [(cx, cy), (cx + math.cos(rad) * r, cy + math.sin(rad) * r)], "#4A5876", 1)
    d_ellipse(d, (cx - 2, cy - 2, cx + 2, cy + 2), "#141A2B")


def pipe(d, pts, color="#4E5B7C", width=3):
    d_line(d, pts, shade(color, -0.4), width + 2)
    d_line(d, pts, color, width)
    d_line(d, [(px - 1, py - 1) for px, py in pts], shade(color, 0.3), 1)
    for px, py in (pts[0], pts[-1]):
        d_rect(d, (px - width, py - width, px + width, py + width), "#2B334D")


def cable(d, pts, color="#0E1220", sag=6):
    """两点之间画一条下垂的电缆。"""
    (x0, y0), (x1, y1) = pts
    prev = (x0, y0)
    for i in range(1, 21):
        t = i / 20
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t + math.sin(t * math.pi) * sag
        d_line(d, [prev, (x, y)], color, 1)
        prev = (x, y)


def door(d, gd, cx, bottom, w=34, h=54, color="#3A4668", lit=True, glow_color=WARM_YELLOW, sign_text=None):
    x0, x1 = cx - w // 2, cx + w // 2
    y0 = bottom - h
    # 门框
    d_rect(d, (x0 - 5, y0 - 6, x1 + 5, bottom), "#10141F")
    d_rect(d, (x0 - 3, y0 - 4, x1 + 3, bottom), "#4B5878")
    # 门体
    d_rect(d, (x0, y0, x1, bottom), color)
    d_rect(d, (x0, y0, x0 + 3, bottom), shade(color, 0.22))
    d_rect(d, (x1 - 3, y0, x1, bottom), shade(color, -0.25))
    # 玻璃窗
    if lit:
        d_rect(d, (x0 + 6, y0 + 6, x1 - 6, y0 + h // 2 + 4), mix(glow_color, "#FFFFFF", 0.25))
        d_rect(d, (x0 + 6, y0 + 6, x1 - 6, y0 + 12), mix(glow_color, "#FFFFFF", 0.5))
        gd.rectangle([x0 + 6, y0 + 6, x1 - 6, y0 + h // 2 + 4], fill=rgba(glow_color, 120))
        d_line(d, [(cx, y0 + 6), (cx, y0 + h // 2 + 4)], "#20283E", 2)
    else:
        d_rect(d, (x0 + 6, y0 + 6, x1 - 6, y0 + h // 2 + 4), "#1D2B48")
        d_rect(d, (x0 + 6, y0 + 6, x1 - 6, y0 + 12), "#2A3F66")
    # 把手与台阶
    d_rect(d, (x1 - 9, y0 + h // 2 + 10, x1 - 6, y0 + h // 2 + 16), "#D9B96B")
    d_rect(d, (x0 - 10, bottom - 4, x1 + 10, bottom + 2), "#3B4564")
    d_rect(d, (x0 - 10, bottom - 4, x1 + 10, bottom - 3), "#5E6C92")
    if sign_text:
        draw_text(d, cx, y0 - 18, sign_text, "#0E1322", 1, align="center", shadow=None)
    return (x0, y0, x1, bottom)


def roof_trim(d, rect, color):
    x0, y0, x1, y1 = rect
    d_rect(d, (x0 - 6, y0 - 8, x1 + 6, y0 + 4), shade(color, -0.1))
    d_rect(d, (x0 - 6, y0 - 8, x1 + 6, y0 - 6), shade(color, 0.35))
    d_rect(d, (x0 - 6, y0 + 2, x1 + 6, y0 + 4), shade(color, -0.35))
    # 女儿墙垛口
    for x in range(x0 - 6, x1 + 6, 24):
        d_rect(d, (x, y0 - 14, x + 12, y0 - 8), shade(color, -0.05))
        d_rect(d, (x, y0 - 14, x + 12, y0 - 13), shade(color, 0.3))


def antenna(d, x, y, h=40, color="#7B89A8", light=NEON_PINK):
    d_line(d, [(x, y), (x, y - h)], color, 2)
    d_line(d, [(x - 8, y - h + 10), (x + 8, y - h + 10)], color, 2)
    d_line(d, [(x - 5, y - h + 20), (x + 5, y - h + 20)], color, 2)
    d_rect(d, (x - 2, y - h - 3, x + 2, y - h + 1), light)


def water_tank(d, x, y, w=34, h=26):
    d_rect(d, (x, y, x + w, y + h), "#4E5A78")
    d_rect(d, (x, y, x + w, y + 3), "#6C7A9E")
    d_rect(d, (x, y + h - 4, x + w, y + h), "#333D58")
    for k in range(0, w, 8):
        d_line(d, [(x + k, y + 3), (x + k, y + h - 4)], "#3B4664", 1)
    d_line(d, [(x + 4, y + h), (x + 4, y + h + 8)], "#333D58", 2)
    d_line(d, [(x + w - 4, y + h), (x + w - 4, y + h + 8)], "#333D58", 2)


def awning(d, x0, x1, y, h=14, c1="#E8D9B8", c2="#C85A5A"):
    n = max(3, (x1 - x0) // 14)
    w = (x1 - x0) / n
    for i in range(n):
        col = c1 if i % 2 == 0 else c2
        ax0, ax1 = x0 + i * w, x0 + (i + 1) * w
        d_poly(d, [(ax0, y), (ax1, y), (ax1 + 3, y + h), (ax0 + 3, y + h)], col)
        d_line(d, [(ax0 + 3, y + h), (ax1 + 3, y + h)], shade(col, -0.35), 2)
    d_rect(d, (x0 - 2, y - 3, x1 + 6, y + 1), "#2A314A")


# ---------------------------------------------------------------------------
# 各建筑外观
# ---------------------------------------------------------------------------
def draw_building(img: Image.Image, glow: Image.Image, b: dict):
    x0, y0, x1, y1 = b["rect"]
    d = ImageDraw.Draw(img, "RGBA")
    gd = ImageDraw.Draw(glow, "RGBA")
    style = b["style"]
    accent = b["accent"]
    sign_col = b["sign_color"]
    w, h = x1 - x0, y1 - y0
    door_x, door_y = b["door"]
    seed = hash(b["id"]) % 10000

    # 建筑投影
    d_rect(d, (x0 + 10, y1 - 2, x1 + 18, y1 + 14), "#0A0D1A", 140)
    d_rect(d, (x0 + 4, y1, x1 + 8, y1 + 8), "#0A0D1A", 110)

    # ------------------------------------------------------------------
    if style == "apartment":
        base = "#4A4668"
        wall_texture(d, (x0, y0 + 18, x1, y1), base, "brick", seed)
        roof_trim(d, (x0, y0, x1, y1), "#3A3658")
        # 屋顶设施
        water_tank(d, x0 + 30, y0 - 40)
        ac_unit(d, x1 - 70, y0 - 26)
        antenna(d, x1 - 30, y0 - 10, 34, light=NEON_PINK)
        # 阳台（2 层）
        for fy in (y0 + 96, y0 + 170):
            d_rect(d, (x0 + 14, fy + 36, x0 + 122, fy + 42), "#2E2A48")
            for rx in range(x0 + 16, x0 + 122, 8):
                d_line(d, [(rx, fy + 14), (rx, fy + 36)], "#6A6788", 1)
            d_rect(d, (x0 + 14, fy + 12, x0 + 122, fy + 15), "#6A6788")
            # 阳台植物
            for px in (x0 + 22, x0 + 104):
                d_rect(d, (px, fy + 28, px + 10, fy + 36), "#7A4A3E")
                d_ellipse(d, (px - 2, fy + 18, px + 12, fy + 32), "#2F6B4A")
                d_px(d, px + 3, fy + 22, "#3E8A62")
                d_px(d, px + 7, fy + 20, "#FF8FD1" if rng.random() < 0.5 else "#65F7AD")
        # 窗户
        cols = 3
        for row, wy in enumerate((y0 + 42, y0 + 116, y0 + 190)):
            for col in range(cols):
                wx = x0 + 24 + col * 88
                if col == 1 and row == 2:
                    continue
                lit = (row * 3 + col + seed) % 4 != 0
                window(d, gd, wx, wy, 44, 50, lit=lit, color=WARM_YELLOW, seed=seed + row * 7 + col)
        # 晾衣绳
        cable(d, [(x0 + 130, y0 + 92), (x1 - 16, y0 + 104)], "#D9D2E8", 8)
        for k, col in enumerate(("#FF8FD1", "#E4ECFF", "#65F7AD")):
            cx = x0 + 150 + k * 22
            d_rect(d, (cx, y0 + 96 + k * 2, cx + 12, y0 + 114 + k * 2), col)
        # 空调外机
        ac_unit(d, x1 - 44, y0 + 128, 30, 22)
        ac_unit(d, x0 + 12, y0 + 252, 30, 22)
        # 入口
        awning(d, door_x - 34, door_x + 34, y0 + h - 78, 12, "#E8D9B8", "#C85A5A")
        door(d, gd, door_x, y1, 36, 58, "#3E3A5E", lit=True, glow_color=WARM_YELLOW)
        neon_sign(d, gd, x0 + 22, y0 + 6, "APARTMENT", sign_col, 2)
        # 门牌
        d_rect(d, (door_x + 22, y1 - 58, door_x + 44, y1 - 44), "#D9C89A")
        draw_text(d, door_x + 24, y1 - 56, "302", "#2A2438", 1)

    # ------------------------------------------------------------------
    elif style == "lab":
        base = "#2A3558"
        wall_texture(d, (x0, y0 + 20, x1, y1), base, "panel", seed)
        roof_trim(d, (x0, y0, x1, y1), "#1F2846")
        # 圆顶与雷达
        d_ellipse(d, (x0 + 40, y0 - 40, x0 + 150, y0 + 24), "#3A4A7A")
        d_ellipse(d, (x0 + 52, y0 - 34, x0 + 138, y0 + 10), "#4E64A0")
        d_ellipse(d, (x0 + 70, y0 - 28, x0 + 100, y0 - 2), "#7FA6E8", 170)
        antenna(d, x0 + 190, y0 - 10, 46, light=NEON_PURPLE)
        # 紫色霓虹横条
        d_rect(d, (x0 + 10, y0 + 84, x1 - 10, y0 + 88), NEON_PURPLE)
        gd.rectangle([x0 + 10, y0 + 84, x1 - 10, y0 + 88], fill=rgba(NEON_PURPLE, 170))
        d_rect(d, (x0 + 10, y0 + 182, x1 - 10, y0 + 185), "#6C5CE7")
        # 全息大屏
        d_rect(d, (x0 + 24, y0 + 104, x0 + 150, y0 + 168), "#0F1730")
        d_rect(d, (x0 + 27, y0 + 107, x0 + 147, y0 + 165), "#1C2E5E")
        for k in range(8):
            bh = 8 + (k * 7 + seed) % 26
            d_rect(d, (x0 + 34 + k * 14, y0 + 160 - bh, x0 + 42 + k * 14, y0 + 160), mix(NEON_CYAN, NEON_PURPLE, k / 8))
        d_line(d, [(x0 + 30, y0 + 132), (x0 + 144, y0 + 132)], "#4E7AE8", 1)
        gd.rectangle([x0 + 27, y0 + 107, x0 + 147, y0 + 165], fill=rgba(NEON_PURPLE, 70))
        # 圆形舷窗
        for k, wy in enumerate((y0 + 104, y0 + 172)):
            for col in range(3):
                wx = x0 + 180 + col * 46
                lit = (col + k) % 2 == 0
                d_ellipse(d, (wx - 3, wy - 3, wx + 37, wy + 37), "#101830")
                d_ellipse(d, (wx, wy, wx + 34, wy + 34), NEON_PURPLE if lit else "#233A66")
                d_ellipse(d, (wx + 5, wy + 5, wx + 29, wy + 29), "#5B7FE0" if lit else "#16264A")
                d_ellipse(d, (wx + 9, wy + 9, wx + 17, wy + 16), "#A9C2FF" if lit else "#28406E", 200)
                if lit:
                    gd.ellipse([wx, wy, wx + 34, wy + 34], fill=rgba(NEON_PURPLE, 110))
        # 入口
        door(d, gd, door_x, y1, 36, 58, "#2A3A68", lit=True, glow_color=NEON_CYAN)
        d_rect(d, (door_x - 28, y1 - 72, door_x + 28, y1 - 62), "#1A2444")
        neon_sign(d, gd, x0 + 36, y0 + 22, "AI LAB", sign_col, 3)
        # 管道
        pipe(d, [(x0 + 8, y0 + 30), (x0 + 8, y1 - 12)], "#4A5A86", 3)
        pipe(d, [(x1 - 12, y0 + 30), (x1 - 12, y1 - 12)], "#4A5A86", 3)

    # ------------------------------------------------------------------
    elif style == "office":
        base = "#25365E"
        wall_texture(d, (x0, y0 + 26, x1, y1), base, "panel", seed)
        roof_trim(d, (x0, y0, x1, y1), "#1B2A4C")
        # 玻璃幕墙主体
        gx0, gy0, gx1, gy1 = x0 + 26, y0 + 78, x1 - 26, y1 - 86
        d_rect(d, (gx0 - 4, gy0 - 4, gx1 + 4, gy1 + 4), "#0E1830")
        cols, rows = 8, 5
        cw = (gx1 - gx0) / cols
        ch = (gy1 - gy0) / rows
        for r in range(rows):
            for c in range(cols):
                wx0 = int(gx0 + c * cw) + 2
                wy0 = int(gy0 + r * ch) + 2
                wx1 = int(gx0 + (c + 1) * cw) - 2
                wy1 = int(gy0 + (r + 1) * ch) - 2
                lit = ((r * 3 + c * 5 + seed) % 5) not in (0, 3)
                if lit:
                    col = NEON_CYAN if (r + c) % 3 else "#8FF6FF"
                    d_rect(d, (wx0, wy0, wx1, wy1), mix(col, "#16325E", 0.55))
                    d_rect(d, (wx0, wy0, wx1, wy0 + (wy1 - wy0) // 3), mix(col, "#16325E", 0.3))
                    gd.rectangle([wx0, wy0, wx1, wy1], fill=rgba(col, 70))
                else:
                    d_rect(d, (wx0, wy0, wx1, wy1), "#16284A")
                    d_rect(d, (wx0, wy0, wx1, wy0 + 5), "#1F3762")
                    d_line(d, [(wx0 + 3, wy0 + 8), (wx0 + 12, wy0 + 2)], "#2B4A7C", 1, 130)
                # 玻璃反光
                d_line(d, [(wx0 + 4, wy1 - 3), (wx0 + 14, wy0 + 3)], "#5FA8D8", 1, 50)
        # 玻璃幕墙竖向金属框
        for c in range(cols + 1):
            x = int(gx0 + c * cw)
            d_line(d, [(x, gy0 - 4), (x, gy1 + 4)], "#3D5A8C", 2)
        # 大楼侧边霓虹灯带
        d_rect(d, (x0 + 10, y0 + 30, x0 + 15, y1 - 12), NEON_CYAN)
        gd.rectangle([x0 + 8, y0 + 30, x0 + 17, y1 - 12], fill=rgba(NEON_CYAN, 160))
        d_rect(d, (x1 - 16, y0 + 30, x1 - 11, y1 - 12), NEON_PINK)
        gd.rectangle([x1 - 17, y0 + 30, x1 - 10, y1 - 12], fill=rgba(NEON_PINK, 150))
        # 顶部招牌
        neon_sign(d, gd, x0 + 60, y0 + 14, "NEON TECH", sign_col, 4)
        # 屋顶
        antenna(d, x0 + 40, y0 - 8, 54, light=NEON_CYAN)
        antenna(d, x1 - 50, y0 - 8, 38, light=NEON_PINK)
        d_rect(d, (x0 + 80, y0 - 26, x0 + 130, y0 - 8), "#33456E")
        d_rect(d, (x0 + 80, y0 - 26, x0 + 130, y0 - 23), "#5570A8")
        # 入口雨棚
        d_rect(d, (door_x - 54, y1 - 86, door_x + 54, y1 - 80), "#1B2A4C")
        d_rect(d, (door_x - 48, y1 - 80, door_x + 48, y1 - 78), NEON_CYAN)
        gd.rectangle([door_x - 48, y1 - 81, door_x + 48, y1 - 77], fill=rgba(NEON_CYAN, 150))
        door(d, gd, door_x, y1, 42, 62, "#2E4A7D", lit=True, glow_color=NEON_CYAN)
        # 门前立柱
        for px in (door_x - 56, door_x + 52):
            d_rect(d, (px, y1 - 80, px + 6, y1), "#3A5280")
            d_rect(d, (px, y1 - 80, px + 2, y1), "#5C78AC")

    # ------------------------------------------------------------------
    elif style == "clinic":
        base = "#3A5568"
        wall_texture(d, (x0, y0 + 18, x1, y1), base, "panel", seed)
        roof_trim(d, (x0, y0, x1, y1), "#2A4052")
        # 顶部玻璃带
        for c in range(5):
            window(d, gd, x0 + 24 + c * 44, y0 + 34, 32, 26, lit=(c % 2 == 0), color=NEON_GREEN, seed=seed + c)
        # 绿色十字标志
        cx, cy = x0 + 58, y0 + 98
        d_rect(d, (cx - 10, cy - 24, cx + 10, cy + 24), "#123A34")
        d_rect(d, (cx - 4, cy - 16, cx + 4, cy + 16), NEON_GREEN)
        d_rect(d, (cx - 14, cy - 6, cx + 14, cy + 6), NEON_GREEN)
        gd.rectangle([cx - 14, cy - 16, cx + 14, cy + 16], fill=rgba(NEON_GREEN, 110))
        # 医疗灯带
        d_rect(d, (x0 + 96, y0 + 90, x1 - 16, y0 + 93), NEON_GREEN)
        gd.rectangle([x0 + 96, y0 + 90, x1 - 16, y0 + 93], fill=rgba(NEON_GREEN, 140))
        # 大窗
        for c in range(3):
            window(d, gd, x0 + 100 + c * 48, y0 + 108, 38, 46, lit=(c != 1), color="#BFF7E0", seed=seed + c)
        # 入口
        awning(d, door_x - 32, door_x + 32, y0 + h - 80, 10, "#DCEAE6", "#3FA88A")
        door(d, gd, door_x, y1, 38, 58, "#2F5A5E", lit=True, glow_color=NEON_GREEN)
        neon_sign(d, gd, x0 + 14, y0 + 6, "CLINIC", sign_col, 2)
        ac_unit(d, x1 - 40, y0 + 176, 26, 20)

    # ------------------------------------------------------------------
    elif style == "cafe":
        base = "#6A4A4E"
        wall_texture(d, (x0, y0 + 20, x1, y1), base, "brick", seed)
        roof_trim(d, (x0, y0, x1, y1), "#4E3640")
        # 屋顶招牌与猫耳装饰
        d_poly(d, [(x0 + 60, y0 - 8), (x0 + 70, y0 - 26), (x0 + 82, y0 - 8)], "#3E2C36")
        d_poly(d, [(x0 + 100, y0 - 8), (x0 + 112, y0 - 26), (x0 + 122, y0 - 8)], "#3E2C36")
        d_ellipse(d, (x0 + 150, y0 - 30, x0 + 210, y0 + 20), "#3E2C36")
        # 大橱窗（暖光）
        wx0, wy0, wx1, wy1 = x0 + 24, y0 + 86, x0 + 164, y0 + 168
        d_rect(d, (wx0 - 4, wy0 - 4, wx1 + 4, wy1 + 4), "#2A1E26")
        d_rect(d, (wx0, wy0, wx1, wy1), "#FFD166")
        d_rect(d, (wx0, wy0, wx1, wy0 + 26), "#FFE7A8")
        # 窗内：吊灯、桌椅剪影、猫
        for lx in (wx0 + 30, wx0 + 70, wx0 + 110):
            d_line(d, [(lx, wy0), (lx, wy0 + 14)], "#5A3A2A", 1)
            d_ellipse(d, (lx - 8, wy0 + 12, lx + 8, wy0 + 26), "#FFF3C4")
        d_rect(d, (wx0 + 8, wy1 - 28, wx0 + 44, wy1 - 22), "#7A4A3E")
        d_rect(d, (wx0 + 22, wy1 - 22, wx0 + 28, wy1), "#5A3428")
        d_rect(d, (wx0 + 84, wy1 - 28, wx0 + 120, wy1 - 22), "#7A4A3E")
        d_rect(d, (wx0 + 98, wy1 - 22, wx0 + 104, wy1), "#5A3428")
        # 猫剪影
        d_ellipse(d, (wx0 + 64, wy1 - 22, wx0 + 84, wy1 - 6), "#3E2C36")
        d_ellipse(d, (wx0 + 68, wy1 - 32, wx0 + 82, wy1 - 18), "#3E2C36")
        d_poly(d, [(wx0 + 68, wy1 - 30), (wx0 + 70, wy1 - 38), (wx0 + 74, wy1 - 31)], "#3E2C36")
        d_poly(d, [(wx0 + 76, wy1 - 31), (wx0 + 80, wy1 - 38), (wx0 + 82, wy1 - 30)], "#3E2C36")
        d_px(d, wx0 + 72, wy1 - 26, NEON_CYAN)
        d_px(d, wx0 + 78, wy1 - 26, NEON_CYAN)
        gd.rectangle([wx0, wy0, wx1, wy1], fill=rgba(WARM_YELLOW, 110))
        # 橱窗格栅
        for k in range(1, 4):
            d_line(d, [(wx0 + k * 35, wy0), (wx0 + k * 35, wy1)], "#2A1E26", 3)
        d_line(d, [(wx0, wy0 + 26), (wx1, wy0 + 26)], "#2A1E26", 2)
        # 遮阳篷
        awning(d, wx0 - 8, wx1 + 8, y0 + 70, 16, "#F2E3C6", "#D9705E")
        # 右侧小窗与门
        window(d, gd, x1 - 84, y0 + 96, 48, 52, lit=True, color=WARM_YELLOW, seed=seed + 3)
        awning(d, door_x - 38, door_x + 38, y0 + h - 84, 14, "#F2E3C6", "#D9705E")
        door(d, gd, door_x, y1, 40, 60, "#5A3A34", lit=True, glow_color=WARM_YELLOW)
        neon_sign(d, gd, x0 + 190, y0 + 20, "CAT CAFE", sign_col, 3)
        # 门口花盆与猫爪印
        for px in (door_x - 58, door_x + 52):
            d_rect(d, (px, y1 - 24, px + 16, y1 - 4), "#7A4A3E")
            d_ellipse(d, (px - 4, y1 - 44, px + 20, y1 - 20), "#2F6B4A")
            d_ellipse(d, (px + 1, y1 - 50, px + 9, y1 - 40), "#3E8A62")
            d_px(d, px + 4, y1 - 46, "#FF8FD1")
            d_px(d, px + 12, y1 - 44, "#FFD166")
        ac_unit(d, x0 + 10, y0 + 190, 28, 20)

    # ------------------------------------------------------------------
    elif style == "store":
        base = "#2F4A56"
        wall_texture(d, (x0, y0 + 20, x1, y1), base, "panel", seed)
        roof_trim(d, (x0, y0, x1, y1), "#223642")
        # 玻璃门面
        gx0, gy0, gx1, gy1 = x0 + 16, y0 + 100, x1 - 16, y1 - 20
        d_rect(d, (gx0 - 4, gy0 - 4, gx1 + 4, gy1 + 4), "#10202A")
        d_rect(d, (gx0, gy0, gx1, gy1), "#BFEFD8")
        d_rect(d, (gx0, gy0, gx1, gy0 + 24), "#E4FFF2")
        # 货架
        for row in range(3):
            sy = gy0 + 34 + row * 34
            d_rect(d, (gx0 + 6, sy, gx1 - 6, sy + 4), "#5E8E7E")
            for k in range(10):
                bx = gx0 + 10 + k * 20
                col = ["#FF8FD1", "#FFD166", "#65F7AD", "#A66CFF", "#FF647C", "#00F5FF"][(k + row) % 6]
                d_rect(d, (bx, sy - 16, bx + 12, sy - 1), col)
                d_rect(d, (bx, sy - 16, bx + 12, sy - 13), shade(col, 0.3))
        gd.rectangle([gx0, gy0, gx1, gy1], fill=rgba("#BFF7E0", 90))
        for k in range(1, 4):
            d_line(d, [(gx0 + k * (gx1 - gx0) // 4, gy0), (gx0 + k * (gx1 - gx0) // 4, gy1)], "#10202A", 3)
        awning(d, gx0 - 8, gx1 + 8, gy0 - 20, 16, "#E4F2EA", "#3FA88A")
        neon_sign(d, gd, x0 + 24, y0 + 24, "24H", sign_col, 4)
        draw_text(d, x1 - 70, y0 + 40, "STORE", "#BFEFD8", 2)
        # 门外自动售货机（左侧）
        vx, vy = x0 - 34, y1 - 76
        d_rect(d, (vx, vy, vx + 28, y1), "#1E2A44")
        d_rect(d, (vx + 3, vy + 4, vx + 25, vy + 44), "#BFE9FF")
        for k in range(3):
            for j in range(3):
                d_rect(d, (vx + 6 + j * 6, vy + 8 + k * 11, vx + 10 + j * 6, vy + 15 + k * 11), ["#FF647C", "#FFD166", "#65F7AD"][(k + j) % 3])
        d_rect(d, (vx + 4, vy + 50, vx + 24, vy + 62), "#0E1626")
        gd.rectangle([vx + 3, vy + 4, vx + 25, vy + 44], fill=rgba("#BFE9FF", 80))

    # ------------------------------------------------------------------
    elif style == "bar":
        base = "#33284E"
        wall_texture(d, (x0, y0 + 20, x1, y1), base, "brick", seed)
        roof_trim(d, (x0, y0, x1, y1), "#251C3C")
        # 月牙霓虹
        mx, my = x0 + 56, y0 + 62
        d_ellipse(d, (mx - 22, my - 22, mx + 22, my + 22), NEON_PINK)
        d_ellipse(d, (mx - 10, my - 24, mx + 30, my + 16), "#33284E")
        gd.ellipse([mx - 22, my - 22, mx + 22, my + 22], fill=rgba(NEON_PINK, 150))
        # 霓虹文字
        neon_sign(d, gd, x0 + 96, y0 + 36, "MOON BAR", sign_col, 3)
        # 砖墙上的霓虹灯管
        for k, col in enumerate((NEON_PURPLE, NEON_CYAN, NEON_PINK)):
            d_line(d, [(x0 + 20, y0 + 112 + k * 16), (x1 - 20, y0 + 112 + k * 16)], col, 2)
            gd.line([(x0 + 20, y0 + 112 + k * 16), (x1 - 20, y0 + 112 + k * 16)], fill=rgba(col, 150), width=4)
        # 窗户（暗紫色）
        for c in range(3):
            window(d, gd, x0 + 34 + c * 72, y0 + 164, 46, 42, lit=(c == 1), color=NEON_PURPLE, frame="#150F24", seed=seed + c)
        # 入口：向下的楼梯 + 门廊
        d_rect(d, (door_x - 46, y1 - 78, door_x + 46, y1), "#1A1328")
        for k in range(4):
            d_rect(d, (door_x - 40 + k * 4, y1 - 20 - k * 12, door_x + 40 - k * 4, y1 - 10 - k * 12), "#3A2C58")
        d_rect(d, (door_x - 46, y1 - 84, door_x + 46, y1 - 74), "#4B2E6B")
        d_rect(d, (door_x - 46, y1 - 80, door_x + 46, y1 - 78), NEON_PINK)
        gd.rectangle([door_x - 46, y1 - 84, door_x + 46, y1 - 76], fill=rgba(NEON_PINK, 140))
        draw_text(d, door_x, y1 - 96, "UNDERGROUND", NEON_PINK, 1, align="center")
        # 霓虹箭头
        d_poly(d, [(door_x - 6, y1 - 68), (door_x + 6, y1 - 68), (door_x, y1 - 58)], NEON_PINK)
        # 门口立牌
        d_rect(d, (door_x - 74, y1 - 40, door_x - 52, y1 - 4), "#1E1732")
        d_rect(d, (door_x - 72, y1 - 38, door_x - 54, y1 - 22), "#3B2A5E")
        draw_text(d, door_x - 70, y1 - 36, "LIVE", NEON_CYAN, 1)
        ac_unit(d, x1 - 44, y0 + 176, 28, 20)

    # ------------------------------------------------------------------
    elif style == "repair":
        base = "#4A463E"
        wall_texture(d, (x0, y0 + 20, x1, y1), base, "metal", seed)
        roof_trim(d, (x0, y0, x1, y1), "#33302B")
        # 卷帘门
        gx0, gy0, gx1, gy1 = x0 + 22, y0 + 96, x0 + 196, y1 - 16
        d_rect(d, (gx0 - 4, gy0 - 4, gx1 + 4, gy1 + 4), "#1A1A1C")
        d_rect(d, (gx0, gy0, gx1, gy1), "#6B6656")
        for y in range(gy0 + 4, gy1, 8):
            d_line(d, [(gx0, y), (gx1, y)], "#4A463A", 2)
            d_line(d, [(gx0, y + 2), (gx1, y + 2)], "#8A846E", 1)
        d_rect(d, (gx0, gy1 - 8, gx1, gy1), "#33302B")
        # 黄黑警示条
        for x in range(gx0, gx1, 16):
            d_poly(d, [(x, gy0 - 12), (x + 8, gy0 - 12), (x + 14, gy0 - 2), (x + 6, gy0 - 2)], WARM_YELLOW)
            d_poly(d, [(x + 8, gy0 - 12), (x + 16, gy0 - 12), (x + 22, gy0 - 2), (x + 14, gy0 - 2)], "#1A1A1C")
        # 齿轮标志
        cx, cy = x1 - 58, y0 + 66
        for a in range(0, 360, 45):
            rad = math.radians(a)
            gx, gy = cx + math.cos(rad) * 20, cy + math.sin(rad) * 20
            d_ellipse(d, (gx - 5, gy - 5, gx + 5, gy + 5), WARM_YELLOW)
        d_ellipse(d, (cx - 18, cy - 18, cx + 18, cy + 18), WARM_YELLOW)
        d_ellipse(d, (cx - 7, cy - 7, cx + 7, cy + 7), "#33302B")
        gd.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=rgba(WARM_YELLOW, 90))
        neon_sign(d, gd, x0 + 210, y0 + 36, "REPAIR", sign_col, 3)
        # 门口工具箱
        d_rect(d, (x0 + 206, y1 - 30, x0 + 252, y1 - 4), "#C85A3E")
        d_rect(d, (x0 + 206, y1 - 30, x0 + 252, y1 - 26), "#E87A5E")
        d_rect(d, (x0 + 222, y1 - 38, x0 + 236, y1 - 30), "#8A3A2A")
        # 门
        door(d, gd, door_x, y1, 32, 54, "#5A5446", lit=True, glow_color=WARM_YELLOW)
        pipe(d, [(x1 - 14, y0 + 20), (x1 - 14, y1 - 10)], "#6E6A5A", 4)

    # ------------------------------------------------------------------
    elif style == "metro":
        base = "#2A3A5C"
        wall_texture(d, (x0, y0 + 14, x1, y1), base, "panel", seed)
        # 顶部结构（矮建筑）
        d_rect(d, (x0 - 10, y0 - 6, x1 + 10, y0 + 16), "#3A4E7A")
        d_rect(d, (x0 - 10, y0 - 6, x1 + 10, y0 - 2), "#5A74AC")
        # 入口（向下楼梯）
        ex0, ex1 = door_x - 58, door_x + 58
        d_rect(d, (ex0, y0 + 26, ex1, y1), "#0F1628")
        for k in range(6):
            d_rect(d, (ex0 + 6 + k * 3, y0 + 40 + k * 14, ex1 - 6 - k * 3, y0 + 52 + k * 14), "#2A3A5C")
            d_rect(d, (ex0 + 6 + k * 3, y0 + 40 + k * 14, ex1 - 6 - k * 3, y0 + 42 + k * 14), "#455C8C")
        # 扶手
        d_line(d, [(ex0 - 4, y0 + 26), (ex0 + 22, y1)], "#6E86B8", 3)
        d_line(d, [(ex1 + 4, y0 + 26), (ex1 - 22, y1)], "#6E86B8", 3)
        # 地铁标志
        d_ellipse(d, (x0 + 26, y0 - 34, x0 + 62, y0 + 2), NEON_CYAN)
        d_ellipse(d, (x0 + 32, y0 - 28, x0 + 56, y0 - 4), "#16304A")
        draw_text(d, x0 + 44, y0 - 24, "M", NEON_CYAN, 2, align="center")
        gd.ellipse([x0 + 26, y0 - 34, x0 + 62, y0 + 2], fill=rgba(NEON_CYAN, 120))
        neon_sign(d, gd, door_x - 60, y0 - 38, "METRO", sign_col, 3)
        # 指示牌
        d_rect(d, (x1 - 120, y0 + 40, x1 - 16, y0 + 86), "#12233E")
        draw_text(d, x1 - 112, y0 + 46, "LINE 1", NEON_CYAN, 1)
        draw_text(d, x1 - 112, y0 + 58, "OLDTOWN", "#9FE8FF", 1)
        draw_text(d, x1 - 112, y0 + 70, "PLAZA", "#9FE8FF", 1)
        gd.rectangle([x1 - 120, y0 + 40, x1 - 16, y0 + 86], fill=rgba(NEON_CYAN, 40))

    # ------------------------------------------------------------------
    elif style == "oldtown":
        # 一排老房子（三种屋顶）
        seg_w = w // 3
        cols = [("#5A4658", "#3E2F42"), ("#4E4A66", "#36304A"), ("#6A4A52", "#4A323C")]
        for i in range(3):
            sx0, sx1 = x0 + i * seg_w, x0 + (i + 1) * seg_w - 4
            wall, roof = cols[i]
            wall_texture(d, (sx0, y0 + 30, sx1, y1), wall, "brick", seed + i)
            # 斜屋顶（瓦片）
            d_poly(d, [(sx0 - 4, y0 + 34), (sx0 + seg_w // 2, y0 - 6), (sx1 + 4, y0 + 34)], roof)
            for k in range(4):
                yy = y0 + 4 + k * 8
                d_line(d, [(sx0 + 6 + k * 6, yy), (sx1 - 6 - k * 6, yy)], shade(roof, 0.16), 1)
            # 烟囱
            d_rect(d, (sx0 + seg_w - 30, y0 - 14, sx0 + seg_w - 18, y0 + 12), shade(roof, -0.1))
            # 窗与门
            window(d, gd, sx0 + 14, y0 + 50, 30, 34, lit=True, color=WARM_YELLOW, seed=seed + i * 3)
            window(d, gd, sx0 + 56, y0 + 50, 30, 34, lit=(i % 2 == 0), color=ORANGE, seed=seed + i * 5)
            d_rect(d, (sx0 + 24, y1 - 40, sx0 + 44, y1), "#2E2234")
            d_rect(d, (sx0 + 24, y1 - 40, sx0 + 27, y1), "#4A3A52")
            # 灯笼
            lx, ly = sx0 + seg_w - 22, y1 - 44
            d_line(d, [(lx, ly - 10), (lx, ly)], "#2E2234", 1)
            d_ellipse(d, (lx - 6, ly, lx + 6, ly + 14), "#FF7A59")
            gd.ellipse([lx - 8, ly - 2, lx + 8, ly + 16], fill=rgba("#FF7A59", 150))
        neon_sign(d, gd, door_x - 40, y0 - 34, "OLD TOWN", sign_col, 2)


# ---------------------------------------------------------------------------
# 街道设施
# ---------------------------------------------------------------------------
def street_lamp(d, gd, x, y, h=70, color=WARM_YELLOW):
    # 灯柱
    d_rect(d, (x - 3, y - h, x + 3, y), "#3A4668")
    d_rect(d, (x - 3, y - h, x - 1, y), "#586A94")
    d_rect(d, (x - 7, y - 6, x + 7, y), "#2A3350")
    # 灯臂
    d_rect(d, (x - 12, y - h - 2, x + 12, y - h + 3), "#3A4668")
    d_rect(d, (x - 14, y - h - 1, x + 14, y - h + 1), "#6C7EA8")
    # 灯头
    d_rect(d, (x - 9, y - h + 3, x + 9, y - h + 9), "#FFE9A8")
    d_rect(d, (x - 9, y - h + 9, x + 9, y - h + 11), "#B99A4A")
    gd.rectangle([x - 10, y - h + 2, x + 10, y - h + 11], fill=rgba(color, 200))
    light_pool(gd, x, y - 8, 86, color, 60)


def tree(d, x, y, h=56, seed=0):
    r = random.Random(seed)
    d_rect(d, (x - 4, y - h * 0.45, x + 4, y), "#3A2E3E")
    d_rect(d, (x - 4, y - h * 0.45, x - 2, y), "#54425A")
    # 树冠（多个圆叠加）
    cy = y - h * 0.72
    blobs = [(-12, 6, 18), (10, 4, 18), (0, -8, 22), (-4, 10, 16), (8, 12, 14)]
    for bx, by, br in blobs:
        d_ellipse(d, (x + bx - br, cy + by - br, x + bx + br, cy + by + br), "#21405A")
    for bx, by, br in blobs:
        d_ellipse(d, (x + bx - br + 3, cy + by - br + 2, x + bx + br - 4, cy + by + br - 6), "#2E5A6E")
    for _ in range(14):
        px = x + r.randint(-22, 22)
        py = cy + r.randint(-20, 14)
        d_px(d, px, py, r.choice(["#3E8A8A", "#65F7AD", "#2E6E7A"]))
    # 花盆/树池
    d_rect(d, (x - 14, y - 4, x + 14, y + 4), "#3A4668")
    d_rect(d, (x - 14, y - 4, x + 14, y - 2), "#5C6C94")


def bench(d, x, y, w=52):
    d_rect(d, (x, y - 14, x + w, y - 10), "#7A5A4A")
    d_rect(d, (x, y - 14, x + w, y - 13), "#A07A62")
    d_rect(d, (x, y - 4, x + w, y), "#7A5A4A")
    d_rect(d, (x, y - 4, x + w, y - 3), "#A07A62")
    for px in (x + 4, x + w - 8):
        d_rect(d, (px, y - 14, px + 4, y + 2), "#3A4668")
    for px in (x + 6, x + w // 2 - 2, x + w - 10):
        d_line(d, [(px, y - 13), (px, y - 5)], "#3A4668", 1)


def trash_bin(d, x, y):
    d_rect(d, (x, y - 16, x + 14, y), "#3A5668")
    d_rect(d, (x, y - 16, x + 14, y - 13), "#5C86A0")
    d_rect(d, (x + 4, y - 12, x + 10, y - 8), "#1A2438")
    d_rect(d, (x - 1, y - 18, x + 15, y - 15), "#2A3E50")


def vending(d, x, y, color=NEON_PINK):
    d_rect(d, (x, y - 52, x + 30, y), "#1E2A44")
    d_rect(d, (x + 3, y - 48, x + 27, y - 14), "#BFE9FF")
    for k in range(3):
        for j in range(3):
            d_rect(d, (x + 6 + j * 7, y - 45 + k * 10, x + 11 + j * 7, y - 38 + k * 10),
                   ["#FF647C", "#FFD166", "#65F7AD", "#A66CFF"][(k + j) % 4])
    d_rect(d, (x + 4, y - 10, x + 26, y - 2), "#0E1626")
    d_rect(d, (x + 6, y - 8, x + 24, y - 6), color)
    d_rect(d, (x, y - 54, x + 30, y - 50), color)


def billboard(d, gd, x, y, w=96, h=56, kind="holo"):
    d_rect(d, (x + w // 2 - 3, y + h, x + w // 2 + 3, y + h + 34), "#2A3350")
    d_rect(d, (x - 3, y - 3, x + w + 3, y + h + 3), "#0D1122")
    d_rect(d, (x, y, x + w, y + h), "#1A2444")
    if kind == "holo":
        # 全息广告：渐变条 + 几何图形 + 文字
        for i in range(h):
            col = mix(NEON_PURPLE, NEON_CYAN, i / h)
            d_line(d, [(x + 2, y + i), (x + w - 2, y + i)], shade(col, -0.45), 1)
        d_ellipse(d, (x + 10, y + 8, x + 34, y + 32), NEON_PINK)
        d_ellipse(d, (x + 18, y + 16, x + 30, y + 28), "#1A2444")
        draw_text(d, x + 42, y + 10, "NEON", "#FFFFFF", 2)
        draw_text(d, x + 42, y + 28, "TOWN", NEON_CYAN, 2)
        draw_text(d, x + 8, y + h - 14, "LIVE YOUR NIGHT", "#FFE9A8", 1)
        gd.rectangle([x, y, x + w, y + h], fill=rgba(NEON_PURPLE, 90))
        gd.rectangle([x + 10, y + 8, x + 34, y + 32], fill=rgba(NEON_PINK, 100))
    else:
        draw_text(d, x + 8, y + 8, "MOON", NEON_PINK, 2)
        draw_text(d, x + 8, y + 26, "BAR", NEON_PINK, 2)
        draw_text(d, x + 8, y + 44, "TONIGHT", "#FFD166", 1)
        gd.rectangle([x, y, x + w, y + h], fill=rgba(NEON_PINK, 70))


def traffic_light(d, gd, x, y):
    d_rect(d, (x - 2, y - 56, x + 2, y), "#3A4668")
    d_rect(d, (x - 7, y - 78, x + 7, y - 50), "#161C2E")
    d_rect(d, (x - 5, y - 76, x + 5, y - 66), "#FF647C")
    d_rect(d, (x - 5, y - 64, x + 5, y - 54), "#FFD166")
    gd.rectangle([x - 5, y - 76, x + 5, y - 66], fill=rgba("#FF647C", 130))
    gd.rectangle([x - 5, y - 64, x + 5, y - 54], fill=rgba("#FFD166", 110))


def draw_props(img: Image.Image, glow: Image.Image):
    d = ImageDraw.Draw(img, "RGBA")
    gd = ImageDraw.Draw(glow, "RGBA")

    # 行道树
    for i, (tx, ty) in enumerate([(120, 470), (470, 470), (930, 470), (1110, 470), (1700, 470), (1880, 470),
                                  (90, 900), (520, 900), (860, 900), (1150, 900), (1640, 900), (1880, 900),
                                  (110, 1290), (1050, 1290), (1620, 1290), (1880, 1290)]):
        tree(d, tx, ty, 54, seed=i)

    # 街灯（与 layout.TOWN_LIGHTS 中街灯位置对应）
    for x, y in [(180, 512), (520, 512), (980, 512), (1700, 512), (420, 928), (900, 928), (1200, 928), (1680, 928),
                 (300, 1280), (1100, 1280), (1650, 1280)]:
        street_lamp(d, gd, x, y - 10, 74)

    # 广场：喷泉 + 长椅
    cx, cy = 784, 672
    d_ellipse(d, (cx - 46, cy - 28, cx + 46, cy + 34), "#3B4A70")
    d_ellipse(d, (cx - 42, cy - 26, cx + 42, cy + 30), "#2A5A78")
    d_ellipse(d, (cx - 38, cy - 24, cx + 38, cy + 26), "#2C86A8")
    d_ellipse(d, (cx - 30, cy - 20, cx + 30, cy + 20), "#3FA8C8")
    # 喷泉柱与水花
    d_rect(d, (cx - 8, cy - 44, cx + 8, cy + 8), "#5C6C94")
    d_rect(d, (cx - 8, cy - 44, cx - 4, cy + 8), "#8696BE")
    d_ellipse(d, (cx - 22, cy - 58, cx + 22, cy - 40), "#6E80AC")
    d_ellipse(d, (cx - 16, cy - 56, cx + 16, cy - 44), "#9FE8FF")
    for k in range(8):
        ang = k / 8 * math.tau
        d_line(d, [(cx, cy - 56), (cx + math.cos(ang) * 20, cy - 46 + math.sin(ang) * 6)], "#BFF4FF", 1)
    gd.ellipse([cx - 38, cy - 24, cx + 38, cy + 26], fill=rgba(NEON_CYAN, 60))
    gd.ellipse([cx - 18, cy - 58, cx + 18, cy - 40], fill=rgba("#9FE8FF", 110))
    light_pool(gd, cx, cy, 110, NEON_CYAN, 45)

    bench(d, 676, 748, 56)
    bench(d, 840, 748, 56)
    trash_bin(d, 630, 768)
    trash_bin(d, 920, 768)

    # 沿街自动售货机
    vending(d, 1620, 500, NEON_PINK)
    vending(d, 340, 940, NEON_CYAN)
    vending(d, 980, 1240, NEON_GREEN)

    # 广告牌
    billboard(d, gd, 1090, 900, 96, 56, "holo")
    billboard(d, gd, 600, 940, 88, 54, "moon")

    # 红绿灯
    traffic_light(d, gd, 532, 900)
    traffic_light(d, gd, 1020, 900)
    traffic_light(d, gd, 1030, 500)

    # 旧城区装饰：水井 / 摊位
    d_rect(d, (1250, 1470, 1290, 1510), "#4A5678")
    d_ellipse(d, (1250, 1462, 1290, 1482), "#5E6C92")
    d_ellipse(d, (1256, 1466, 1284, 1478), "#16223E")
    d_rect(d, (1262, 1440, 1266, 1470), "#3A4668")
    d_rect(d, (1274, 1440, 1278, 1470), "#3A4668")
    d_rect(d, (1258, 1434, 1282, 1440), "#7A4A3E")

    # 花坛与灌木（街道边）
    for bx, by in [(180, 380), (460, 380), (1050, 380), (1680, 380), (1880, 700), (70, 700), (760, 1420), (1700, 1420)]:
        d_rect(d, (bx - 18, by - 12, bx + 18, by + 4), "#3A4668")
        d_rect(d, (bx - 16, by - 10, bx + 16, by + 2), "#2A5A4A")
        d_ellipse(d, (bx - 14, by - 22, bx + 2, by - 6), "#2F6B4A")
        d_ellipse(d, (bx - 2, by - 24, bx + 14, by - 8), "#3E8A62")
        for _ in range(6):
            d_px(d, bx + rng.randint(-12, 12), by - rng.randint(8, 22), rng.choice(["#FF8FD1", "#FFD166", "#A66CFF"]))

    # 电缆（街灯之间）
    cable(d, [(180, 512 - 84), (520, 512 - 84)], "#0B0F1C", 10)
    cable(d, [(520, 512 - 84), (980, 512 - 84)], "#0B0F1C", 12)
    cable(d, [(980, 512 - 84), (1700, 512 - 84)], "#0B0F1C", 12)
    cable(d, [(420, 928 - 84), (900, 928 - 84)], "#0B0F1C", 12)
    cable(d, [(900, 928 - 84), (1200, 928 - 84)], "#0B0F1C", 10)
    cable(d, [(300, 1280 - 84), (1100, 1280 - 84)], "#0B0F1C", 12)

    # 路牌
    for sx, sy, label, col in [(560, 452, "PLAZA", NEON_CYAN), (1330, 470, "NEON TECH", NEON_CYAN),
                               (840, 900, "MOON BAR", NEON_PINK), (1300, 1240, "CANAL", "#9FE8FF")]:
        d_rect(d, (sx - 2, sy - 34, sx + 2, sy), "#3A4668")
        d_rect(d, (sx - 28, sy - 52, sx + 28, sy - 34), "#16223E")
        d_rect(d, (sx - 28, sy - 52, sx + 28, sy - 51), col)
        draw_text(d, sx, sy - 47, label, col, 1, align="center")

    # 高架电缆塔 / 机械装置（右上方）
    d_rect(d, (1930, 300, 1958, 380), "#3A4668")
    d_rect(d, (1930, 300, 1958, 304), "#5C6C94")
    d_rect(d, (1936, 316, 1952, 328), "#0E1626")
    d_rect(d, (1938, 318, 1942, 322), NEON_GREEN)
    d_rect(d, (1946, 318, 1950, 322), NEON_PINK)
    gd.rectangle([1936, 316, 1952, 328], fill=rgba(NEON_GREEN, 50))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (W, H), (16, 20, 38, 255))
    glow = new_rgba((W, H))
    d = ImageDraw.Draw(img, "RGBA")
    draw_ground(img, d)
    for b in layout.BUILDINGS:
        draw_building(img, glow, b)
    draw_props(img, glow)

    # 发光层柔化，形成霓虹辉光
    soft = glow.filter(ImageFilter.GaussianBlur(2.2))
    final_glow = new_rgba((W, H))
    final_glow.alpha_composite(soft)
    final_glow.alpha_composite(glow)

    img.convert("RGB").save(OUT_DIR / "town_bg.png")
    final_glow.save(OUT_DIR / "town_glow.png")
    print("town generated:", img.size)


if __name__ == "__main__":
    main()
