"""生成四个室内场景背景（办公室 / 咖啡厅 / 公寓 / 酒吧）与发光层。"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import layout
from palette import (NEON_CYAN, NEON_GREEN, NEON_PINK, NEON_PURPLE, ORANGE, WARM_YELLOW, d_ellipse, d_line,
                     d_poly, d_px, d_rect, draw_text, draw_text_vertical, light_pool, mix, new_rgba, rgba, shade,
                     text_width)
from generate_town import (ac_unit, cable, neon_sign, pipe, wall_texture, window)

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "helloagents-ai-town" / "assets" / "tilesets"
rng = random.Random(7788)


# ---------------------------------------------------------------------------
# 通用室内构件
# ---------------------------------------------------------------------------
def floor_rect(d, rect, base, tile=32, line_col=None, alternate=None):
    x0, y0, x1, y1 = rect
    d_rect(d, rect, base)
    lc = line_col or shade(base, -0.18)
    for ty, y in enumerate(range(y0, y1, tile)):
        for tx, x in enumerate(range(x0, x1, tile)):
            if alternate and (tx + ty) % 2 == 0:
                d_rect(d, (x + 1, y + 1, min(x + tile - 2, x1), min(y + tile - 2, y1)), alternate)
            d_line(d, [(x, y), (x, min(y + tile, y1))], lc, 1)
            d_line(d, [(x, y), (min(x + tile, x1), y)], lc, 1)
            if rng.random() < 0.12:
                d_px(d, x + rng.randint(3, tile - 3), y + rng.randint(3, tile - 3), shade(base, 0.12))


def wood_floor(d, rect, base, plank_h=12):
    x0, y0, x1, y1 = rect
    d_rect(d, rect, base)
    for i, y in enumerate(range(y0, y1, plank_h)):
        col = shade(base, rng.uniform(-0.06, 0.06))
        d_rect(d, (x0, y, x1, min(y + plank_h - 1, y1)), col)
        d_line(d, [(x0, y), (x1, y)], shade(base, -0.25), 1)
        off = (i % 2) * 48
        for x in range(x0 + off, x1, 96):
            d_line(d, [(x, y), (x, y + plank_h)], shade(base, -0.2), 1)
            if rng.random() < 0.3:
                d_line(d, [(x + 8, y + 4), (x + 30, y + 4)], shade(base, 0.12), 1)


def wall_band(d, gd, rect, base, trim, panel_h=16):
    x0, y0, x1, y1 = rect
    wall_texture(d, rect, base, "panel", seed=3)
    d_rect(d, (x0, y1 - 6, x1, y1), trim)
    d_rect(d, (x0, y1 - 8, x1, y1 - 6), shade(trim, 0.3))
    d_rect(d, (x0, y0, x1, y0 + 4), "#0A0D1A", 200)


def plant(d, gd, x, y, scale=1.0, pot="#7A4A3E", leaf="#2F6B4A"):
    pw = int(22 * scale)
    ph = int(18 * scale)
    d_rect(d, (x - pw // 2, y - ph, x + pw // 2, y), pot)
    d_rect(d, (x - pw // 2, y - ph, x - pw // 2 + 4, y), shade(pot, 0.25))
    d_rect(d, (x - pw // 2 - 2, y - ph - 3, x + pw // 2 + 2, y - ph + 1), shade(pot, 0.15))
    for k in range(5):
        ang = -math.pi / 2 + (k - 2) * 0.42
        lx = x + math.cos(ang) * 20 * scale
        ly = y - ph - 4 + math.sin(ang) * 22 * scale
        d_ellipse(d, (lx - 8 * scale, ly - 7 * scale, lx + 8 * scale, ly + 7 * scale), leaf)
        d_ellipse(d, (lx - 5 * scale, ly - 5 * scale, lx + 3 * scale, ly + 2 * scale), shade(leaf, 0.22))
    d_line(d, [(x, y - ph), (x, y - ph - 26 * scale)], "#3E7A5A", 2)


def pendant_lamp(d, gd, x, top, drop, color=WARM_YELLOW, r=12):
    d_line(d, [(x, top), (x, top + drop)], "#1A2036", 2)
    ly = top + drop
    d_poly(d, [(x - r, ly + r), (x + r, ly + r), (x + 5, ly), (x - 5, ly)], "#3A4668")
    d_ellipse(d, (x - r + 2, ly + r - 2, x + r - 2, ly + r + 5), "#FFF3C4")
    gd.ellipse([x - r, ly + r - 4, x + r, ly + r + 10], fill=rgba(color, 190))
    light_pool(gd, x, ly + 34, r * 5.2, color, 52)


def monitor(d, gd, x, y, w=36, h=24, color=NEON_CYAN, seed=0):
    r = random.Random(seed)
    d_rect(d, (x - 2, y - 2, x + w + 2, y + h + 2), "#0D1120")
    d_rect(d, (x, y, x + w, y + h), "#16233F")
    d_rect(d, (x, y, x + w, y + 3), mix(color, "#16233F", 0.45))
    # 代码行
    for row in range(4):
        ly = y + 6 + row * 4
        lw = r.randint(8, w - 10)
        d_line(d, [(x + 4, ly), (x + 4 + lw, ly)], color, 1, 200)
        if r.random() < 0.6:
            d_line(d, [(x + 6, ly + 1), (x + 6 + lw // 2, ly + 1)], mix(color, "#FFFFFF", 0.4), 1, 140)
    gd.rectangle([x, y, x + w, y + h], fill=rgba(color, 100))
    # 支架
    d_rect(d, (x + w // 2 - 3, y + h + 2, x + w // 2 + 3, y + h + 8), "#2A3350")
    d_rect(d, (x + w // 2 - 9, y + h + 8, x + w // 2 + 9, y + h + 11), "#3A4668")


def mug(d, x, y, color="#E4ECFF"):
    d_rect(d, (x, y - 8, x + 7, y), color)
    d_rect(d, (x, y - 8, x + 7, y - 6), shade(color, 0.2))
    d_rect(d, (x + 7, y - 6, x + 10, y - 2), color)
    d_rect(d, (x + 2, y - 8, x + 5, y - 7), "#5A3A2A")


def chair(d, x, y, color="#3A4668", facing="up"):
    # 俯视/侧视混合的椅子
    d_rect(d, (x, y - 26, x + 24, y), shade(color, -0.35))
    d_rect(d, (x + 2, y - 24, x + 22, y - 18), color)
    d_rect(d, (x + 2, y - 24, x + 22, y - 22), shade(color, 0.25))
    d_rect(d, (x + 2, y - 12, x + 22, y - 2), shade(color, 0.08))
    d_rect(d, (x + 2, y - 12, x + 22, y - 10), shade(color, 0.3))
    for px in (x + 2, x + 20):
        d_rect(d, (px, y - 2, px + 2, y + 2), "#1A2036")


def round_table(d, x, y, r=36, top="#8A6A4A", cloth=None, items=True):
    # 阴影
    d_ellipse(d, (x - r + 4, y - r * 0.6 + 10, x + r + 4, y + r * 0.6 + 14), "#0A0D1A", 110)
    # 桌腿
    d_rect(d, (x - 4, y - 2, x + 4, y + r * 0.55 + 8), "#3A2E3A")
    d_rect(d, (x - 14, y + r * 0.55 + 6, x + 14, y + r * 0.55 + 11), "#2E2432")
    # 桌面
    d_ellipse(d, (x - r, y - r * 0.62, x + r, y + r * 0.62), shade(top, -0.35))
    d_ellipse(d, (x - r + 2, y - r * 0.62 - 2, x + r - 2, y + r * 0.62 - 4), top)
    d_ellipse(d, (x - r + 6, y - r * 0.62 - 4, x + r - 10, y - r * 0.62 + 8), shade(top, 0.22))
    if cloth:
        d_ellipse(d, (x - r + 10, y - r * 0.3, x + r - 10, y + r * 0.5), cloth)
    if items:
        mug(d, x - 12, y + 2, "#E4ECFF")
        d_ellipse(d, (x + 6, y - 8, x + 24, y + 6), "#E8EEF8")
        d_ellipse(d, (x + 9, y - 5, x + 21, y + 3), "#D9A46B")
        d_px(d, x + 15, y - 2, "#FF8FD1")


def rug(d, x0, y0, x1, y1, c1="#4A3A5E", c2="#5E4A78", c3="#8A6AA8"):
    d_rect(d, (x0, y0, x1, y1), c1)
    d_rect(d, (x0 + 4, y0 + 4, x1 - 4, y1 - 4), c2)
    d_rect(d, (x0 + 8, y0 + 8, x1 - 8, y1 - 8), c1)
    for x in range(x0 + 12, x1 - 8, 14):
        for y in range(y0 + 12, y1 - 8, 14):
            if (x + y) % 28 == 0:
                d_rect(d, (x, y, x + 3, y + 3), c3)
    # 流苏
    for x in range(x0 + 2, x1 - 2, 6):
        d_line(d, [(x, y1), (x, y1 + 4)], c3, 1)
        d_line(d, [(x, y0 - 4), (x, y0)], c3, 1)


# ---------------------------------------------------------------------------
# 办公室
# ---------------------------------------------------------------------------
def draw_office():
    W, H = 960, 640
    img = Image.new("RGBA", (W, H), (16, 20, 38, 255))
    glow = new_rgba((W, H))
    d = ImageDraw.Draw(img, "RGBA")
    gd = ImageDraw.Draw(glow, "RGBA")

    # 地板
    floor_rect(d, (0, 112, W, H), "#242E4C", 32, alternate="#27324F")
    # 中央地毯通道
    d_rect(d, (300, 300, 700, 600), "#2A3658", 120)
    # 墙
    wall_band(d, gd, (0, 0, W, 112), "#1E2742", "#2E3C60")
    d_rect(d, (0, 104, W, 109), NEON_CYAN)
    gd.rectangle([0, 103, W, 110], fill=rgba(NEON_CYAN, 150))
    # 墙面顶部灯带
    for lx in (120, 360, 600, 840):
        d_rect(d, (lx - 36, 6, lx + 36, 12), "#E4ECFF")
        gd.rectangle([lx - 38, 4, lx + 38, 14], fill=rgba("#CFF8FF", 170))
        light_pool(gd, lx, 60, 90, "#9FE8FF", 34)

    # 公司招牌
    neon_sign(d, gd, 404, 26, "NEON TECH", NEON_CYAN, 3)
    # 墙面数据屏
    d_rect(d, (36, 26, 200, 92), "#0F1730")
    d_rect(d, (40, 30, 196, 88), "#16284E")
    for k in range(10):
        bh = 8 + (k * 11) % 34
        d_rect(d, (48 + k * 14, 82 - bh, 56 + k * 14, 82), mix(NEON_CYAN, NEON_PURPLE, k / 10))
    d_line(d, [(44, 52), (192, 52)], "#3A5A8E", 1)
    gd.rectangle([40, 30, 196, 88], fill=rgba(NEON_CYAN, 46))
    draw_text(d, 44, 34, "MODEL TRAIN 87%", "#9FE8FF", 1)
    # 时钟
    d_ellipse(d, (820, 24, 880, 84), "#0E1626")
    d_ellipse(d, (824, 28, 876, 80), "#DCE6F8")
    d_line(d, [(850, 54), (850, 38)], "#1A2238", 2)
    d_line(d, [(850, 54), (862, 60)], "#1A2238", 2)
    d_px(d, 850, 54, NEON_PINK)

    # 服务器机柜 (48..176, 124..232)
    sx0, sy0, sx1, sy1 = 48, 124, 176, 232
    d_rect(d, (sx0 - 4, sy0 - 4, sx1 + 4, sy1 + 4), "#0D1120")
    d_rect(d, (sx0, sy0, sx1, sy1), "#26304C")
    d_rect(d, (sx0, sy0, sx1, sy0 + 6), "#3A4A70")
    d_rect(d, (sx0, sy0, sx0 + 5, sy1), "#34415F")
    for row in range(5):
        ry = sy0 + 12 + row * 19
        d_rect(d, (sx0 + 10, ry, sx1 - 8, ry + 14), "#161E34")
        d_rect(d, (sx0 + 12, ry + 2, sx1 - 10, ry + 4), "#2E3C5E")
        for k in range(6):
            col = [NEON_GREEN, NEON_CYAN, NEON_GREEN, NEON_PINK, NEON_GREEN, "#FFD166"][(k + row) % 6]
            on = (k + row * 2) % 3 != 0
            d_px(d, sx0 + 16 + k * 8, ry + 9, col if on else "#25304A")
            if on:
                gd.rectangle([sx0 + 15 + k * 8, ry + 8, sx0 + 17 + k * 8, ry + 10], fill=rgba(col, 220))
        for k in range(3):
            d_line(d, [(sx1 - 34, ry + 6 + k * 3), (sx1 - 14, ry + 6 + k * 3)], "#3A4A6C", 1)
    cable(d, [(sx0 + 20, sy0), (sx0 + 34, 112)], "#0B0F1C", 5)
    cable(d, [(sx0 + 60, sy0), (sx0 + 70, 112)], "#0B0F1C", 6)
    draw_text(d, (sx0 + sx1) // 2, sy0 - 18, "SERVER", "#9FE8FF", 1, align="center")

    # 全息会议桌 (620..900, 150..270)
    tx0, ty0, tx1, ty1 = 620, 150, 900, 270
    for cx in (650, 730, 810, 870):
        chair(d, cx - 4, ty0 - 4, "#3A4A78")
    d_ellipse(d, (tx0, ty0 + 4, tx1, ty1 + 10), "#0A0D1A", 130)
    d_rect(d, (tx0, ty0 + 12, tx1, ty1), "#1A2440")
    d_rect(d, (tx0 + 6, ty0 + 16, tx1 - 6, ty1 - 8), "#232F52")
    d_rect(d, (tx0 + 6, ty0 + 16, tx1 - 6, ty0 + 20), "#3A4A78")
    d_ellipse(d, (tx0 + 20, ty0 + 14, tx1 - 20, ty1 - 14), "#1E2A4C")
    d_ellipse(d, (tx0 + 34, ty0 + 22, tx1 - 34, ty1 - 22), "#243560")
    # 全息投影：底座 + 光锥 + 悬浮环
    cx, cy = (tx0 + tx1) // 2, (ty0 + ty1) // 2
    d_ellipse(d, (cx - 26, cy - 10, cx + 26, cy + 10), "#0E1626")
    d_ellipse(d, (cx - 18, cy - 6, cx + 18, cy + 6), NEON_CYAN)
    for i, (rx, ry, yy) in enumerate(((46, 12, -26), (34, 9, -42), (22, 6, -54))):
        d_ellipse(d, (cx - rx, cy + yy - ry, cx + rx, cy + yy + ry), mix(NEON_CYAN, NEON_PURPLE, i / 3), 150)
        gd.ellipse([cx - rx, cy + yy - ry, cx + rx, cy + yy + ry], fill=rgba(mix(NEON_CYAN, NEON_PURPLE, i / 3), 120), outline=rgba(NEON_CYAN, 220))
    gd.polygon([(cx - 20, cy), (cx + 20, cy), (cx + 52, cy - 70), (cx - 52, cy - 70)], fill=rgba(NEON_CYAN, 40))
    gd.rectangle([cx - 18, cy - 8, cx + 18, cy + 6], fill=rgba(NEON_CYAN, 170))
    light_pool(gd, cx, cy - 10, 90, NEON_CYAN, 50)
    draw_text(d, cx, ty1 + 16, "HOLO MEETING", "#7FD8E8", 1, align="center")

    # 四张工位
    desks = [
        (64, 340, 240, 412, "ZERO", NEON_CYAN, "zero"),
        (280, 340, 456, 412, "RAIN", NEON_PINK, "rain"),
        (496, 340, 672, 412, "CHEN", WARM_YELLOW, "chen"),
        (712, 340, 888, 412, "AI LAB", NEON_PURPLE, "research"),
    ]
    for i, (dx0, dy0, dx1, dy1, label, col, key) in enumerate(desks):
        # 椅子（桌子后方）
        chair(d, (dx0 + dx1) // 2 - 12, dy0 - 4, "#3E4C78")
        # 桌体
        d_rect(d, (dx0, dy0 + 6, dx1 + 4, dy1 + 8), "#0A0D1A", 110)
        d_rect(d, (dx0, dy0, dx1, dy1), "#3A4A70")
        d_rect(d, (dx0, dy0, dx1, dy0 + 6), "#5A70A0")
        d_rect(d, (dx0, dy0 + 6, dx0 + 5, dy1), "#4A5C88")
        d_rect(d, (dx1 - 6, dy0, dx1, dy1), "#2A3654")
        d_rect(d, (dx0, dy1 - 8, dx1, dy1), "#26304C")
        # 桌腿
        d_rect(d, (dx0 + 4, dy1, dx0 + 10, dy1 + 6), "#1A2238")
        d_rect(d, (dx1 - 10, dy1, dx1 - 4, dy1 + 6), "#1A2238")
        # 显示器
        monitor(d, gd, dx0 + 18, dy0 - 34, 40, 26, col, seed=i)
        # 键盘 + 鼠标
        d_rect(d, (dx0 + 74, dy0 + 20, dx0 + 124, dy0 + 32), "#1E2842")
        for k in range(6):
            d_line(d, [(dx0 + 78 + k * 8, dy0 + 23), (dx0 + 78 + k * 8, dy0 + 29)], "#3E4E74", 1)
        d_ellipse(d, (dx0 + 134, dy0 + 22, dx0 + 144, dy0 + 30), "#1E2842")
        # 杯子与便签
        mug(d, dx0 + 150, dy0 + 18, col)
        d_rect(d, (dx0 + 100, dy0 + 6, dx0 + 120, dy0 + 18), "#FFE9A8")
        d_line(d, [(dx0 + 104, dy0 + 10), (dx0 + 116, dy0 + 10)], "#B99A4A", 1)
        # 小盆栽
        d_rect(d, (dx0 + 12, dy0 + 14, dx0 + 26, dy0 + 28), "#7A4A3E")
        d_ellipse(d, (dx0 + 8, dy0 + 2, dx0 + 30, dy0 + 20), "#2F6B4A")
        d_px(d, dx0 + 16, dy0 + 8, "#3E8A62")
        # 名牌
        d_rect(d, (dx1 - 52, dy1 - 8, dx1 - 6, dy1 + 2), "#16203A")
        draw_text(d, dx1 - 29, dy1 - 6, label, col, 1, align="center")
        # 工位下方的抽屉柜
        d_rect(d, (dx0 + 8, dy1 + 6, dx0 + 40, dy1 + 20), "#2E3C60")
        d_rect(d, (dx0 + 8, dy1 + 12, dx0 + 40, dy1 + 13), "#1E2842")
        d_rect(d, (dx0 + 8, dy1 + 18, dx0 + 40, dy1 + 19), "#1E2842")

    # 休息区沙发 (700..900, 500..560)
    rug(d, 680, 470, 920, 612, "#2A3658", "#33426C", "#5A78B8")
    sx0, sy0, sx1, sy1 = 700, 500, 900, 560
    d_rect(d, (sx0 + 4, sy1, sx1 + 4, sy1 + 8), "#0A0D1A", 120)
    d_rect(d, (sx0, sy0, sx1, sy1), "#3A4E7E")
    d_rect(d, (sx0, sy0, sx1, sy0 + 14), "#4E68A0")
    d_rect(d, (sx0, sy0 + 14, sx0 + 18, sy1), "#44609A")
    d_rect(d, (sx1 - 18, sy0 + 14, sx1, sy1), "#44609A")
    d_rect(d, (sx0 + 18, sy1 - 14, sx1 - 18, sy1), "#32446E")
    for cx in (sx0 + 40, sx0 + 110, sx0 + 162):
        d_rect(d, (cx, sy0 + 10, cx + 46, sy0 + 44), "#5C7AB8")
        d_rect(d, (cx, sy0 + 10, cx + 46, sy0 + 14), "#7C98D0")
    d_rect(d, (sx0 + 96, sy0 + 6, sx0 + 130, sy0 + 30), NEON_PINK, 200)  # 抱枕
    d_rect(d, (sx0 + 100, sy0 + 8, sx0 + 126, sy0 + 12), "#FF9AD5")

    # 咖啡机 (600..660, 480..548)
    cx0, cy0, cx1, cy1 = 600, 480, 660, 548
    d_rect(d, (cx0, cy0, cx1, cy1), "#1E2842")
    d_rect(d, (cx0 + 4, cy0 + 4, cx1 - 4, cy0 + 30), "#3A4668")
    d_rect(d, (cx0 + 8, cy0 + 8, cx1 - 8, cy0 + 14), "#C9D3E6")
    d_rect(d, (cx0 + 10, cy0 + 18, cx1 - 10, cy0 + 22), NEON_GREEN)
    d_rect(d, (cx0 + 12, cy0 + 34, cx1 - 12, cy0 + 48), "#0E1626")
    d_rect(d, (cx0 + 16, cy0 + 44, cx0 + 28, cy0 + 58), "#E4ECFF")
    d_rect(d, (cx0 + 18, cy0 + 46, cx0 + 26, cy0 + 48), "#5A3A2A")
    d_rect(d, (cx1 - 26, cy0 + 38, cx1 - 14, cy0 + 48), "#E4ECFF")
    gd.rectangle([cx0 + 8, cy0 + 6, cx1 - 8, cy0 + 24], fill=rgba(WARM_YELLOW, 70))
    gd.rectangle([cx0 + 10, cy0 + 17, cx1 - 10, cy0 + 23], fill=rgba(NEON_GREEN, 140))
    draw_text(d, (cx0 + cx1) // 2, cy0 - 16, "COFFEE", "#FFE9A8", 1, align="center")

    # 饮水机 (552..592, 486..540)
    wx0, wy0, wx1, wy1 = 552, 486, 592, 540
    d_rect(d, (wx0 + 6, wy0 - 6, wx1 - 6, wy0 + 14), "#7FC8F8", 200)
    d_rect(d, (wx0 + 8, wy0 - 4, wx0 + 14, wy0 + 10), "#BFE9FF", 220)
    d_rect(d, (wx0, wy0 + 10, wx1, wy1), "#DCE6F8")
    d_rect(d, (wx0, wy0 + 10, wx0 + 5, wy1), "#F4F8FF")
    d_rect(d, (wx1 - 5, wy0 + 10, wx1, wy1), "#A9B7CC")
    d_rect(d, (wx0 + 8, wy0 + 24, wx0 + 18, wy0 + 30), "#3A78C8")
    d_rect(d, (wx0 + 22, wy0 + 24, wx0 + 32, wy0 + 30), "#C83A5A")
    gd.rectangle([wx0 + 6, wy0 - 6, wx1 - 6, wy0 + 12], fill=rgba("#7FC8F8", 60))

    # 白板 (100..180, 598..624) 与公告板 (640..720, 596..624) 与考勤机 (400..436, 590..624)
    bx0, by0, bx1, by1 = 100, 598, 180, 624
    d_rect(d, (bx0, by0 - 10, bx1, by1 - 8), "#E8EEF8")
    d_rect(d, (bx0, by0 - 10, bx1, by0 - 8), "#B9C6DC")
    d_line(d, [(bx0 + 8, by0 - 2), (bx0 + 30, by0 - 2)], NEON_PINK, 1)
    d_line(d, [(bx0 + 36, by0 - 2), (bx0 + 62, by0 - 2)], "#3A78C8", 1)
    d_line(d, [(bx0 + 8, by0 + 4), (bx0 + 40, by0 + 4)], "#3A78C8", 1)
    d_line(d, [(bx0 + 10, by1 - 2), (bx0 + 10, by1 + 2)], "#5A6A8C", 2)
    d_line(d, [(bx1 - 10, by1 - 2), (bx1 - 10, by1 + 2)], "#5A6A8C", 2)
    draw_text(d, (bx0 + bx1) // 2, by0 - 24, "WHITEBOARD", "#91A2C6", 1, align="center")

    bx0, by0, bx1, by1 = 640, 596, 720, 624
    d_rect(d, (bx0, by0 - 8, bx1, by1), "#7A5A3E")
    d_rect(d, (bx0 + 4, by0 - 4, bx1 - 4, by1 - 4), "#9A7650")
    for k, col in enumerate(("#FFE9A8", "#BFE9FF", "#FFB8D8", "#C8F7D8")):
        nx = bx0 + 8 + k * 16
        ny = by0 - 2 + (k % 2) * 8
        d_rect(d, (nx, ny, nx + 12, ny + 12), col)
        d_px(d, nx + 6, ny + 2, "#C85A5A")
    draw_text(d, (bx0 + bx1) // 2, by0 - 22, "NOTICE", "#91A2C6", 1, align="center")

    ax0, ay0, ax1, ay1 = 400, 590, 436, 624
    d_rect(d, (ax0, ay0, ax1, ay1), "#2E3A5E")
    d_rect(d, (ax0 + 3, ay0 + 4, ax1 - 3, ay0 + 18), "#16223E")
    d_rect(d, (ax0 + 6, ay0 + 7, ax1 - 6, ay0 + 14), NEON_GREEN, 220)
    gd.rectangle([ax0 + 6, ay0 + 7, ax1 - 6, ay0 + 14], fill=rgba(NEON_GREEN, 130))
    d_rect(d, (ax0 + 8, ay0 + 22, ax1 - 8, ay0 + 26), "#5A6A8C")
    draw_text(d, (ax0 + ax1) // 2, ay0 - 14, "CHECK IN", "#91A2C6", 1, align="center")

    # 门口地垫
    d_rect(d, (430, 612, 530, 636), "#1A2440")
    draw_text(d, 480, 620, "EXIT", "#91A2C6", 1, align="center")

    # 盆栽与装饰
    plant(d, gd, 30, 300, 1.1)
    plant(d, gd, 930, 470, 1.15)
    plant(d, gd, 500, 132, 0.9)
    plant(d, gd, 596, 300, 0.8)
    # 墙面贴纸
    d_rect(d, (240, 28, 380, 92), "#16223E")
    d_rect(d, (244, 32, 376, 88), "#1E2E52")
    draw_text(d, 310, 40, "AI TOWN", NEON_PINK, 2, align="center")
    draw_text(d, 310, 60, "PROJECT 07", "#9FE8FF", 1, align="center")
    draw_text(d, 310, 72, "BUILD A LIVING WORLD", "#5E7EB0", 1, align="center")

    return img, glow, "office"


# ---------------------------------------------------------------------------
# 猫咪咖啡厅
# ---------------------------------------------------------------------------
def draw_cafe():
    W, H = 832, 576
    img = Image.new("RGBA", (W, H), (16, 20, 38, 255))
    glow = new_rgba((W, H))
    d = ImageDraw.Draw(img, "RGBA")
    gd = ImageDraw.Draw(glow, "RGBA")

    wood_floor(d, (0, 96, W, H), "#4A3A4E", 14)
    # 中央圆地毯
    rug(d, 330, 290, 560, 470, "#3E3252", "#5A3F62", "#D98AB8")
    d_ellipse(d, (372, 310, 518, 450), "#4A3A5E")
    d_ellipse(d, (392, 326, 498, 434), "#5A466E")

    # 墙
    wall_band(d, gd, (0, 0, W, 96), "#5A3E42", "#C9A46B")
    # 砖墙纹理覆盖
    for row, y in enumerate(range(8, 88, 8)):
        off = (row % 2) * 8
        for x in range(off, W, 16):
            if rng.random() < 0.4:
                d_rect(d, (x, y, x + 14, y + 6), shade("#5A3E42", rng.uniform(-0.08, 0.08)))
    # 墙裙
    d_rect(d, (0, 74, W, 92), "#7A5A44")
    d_rect(d, (0, 74, W, 77), "#A07A56")
    for x in range(0, W, 32):
        d_line(d, [(x, 77), (x, 92)], "#5A3E30", 1)
    # 顶部木梁
    for x in range(0, W, 104):
        d_rect(d, (x, 0, x + 10, 10), "#3E2A2E")

    # 后墙置物架（杯子、罐子、咖啡袋）
    d_rect(d, (40, 22, 330, 28), "#3E2A2E")
    d_rect(d, (40, 26, 330, 29), "#8A6A4A")
    for k in range(12):
        cx = 52 + k * 23
        col = ["#E4ECFF", "#FFD166", "#FF8FD1", "#65F7AD", "#A66CFF"][k % 5]
        if k % 3 == 0:
            d_rect(d, (cx, 8, cx + 12, 22), "#B07A4A")
            d_rect(d, (cx, 8, cx + 12, 11), "#D9A46B")
            d_rect(d, (cx + 2, 14, cx + 10, 20), "#FFE9A8")
        else:
            d_rect(d, (cx, 12, cx + 10, 22), col)
            d_rect(d, (cx + 2, 10, cx + 8, 12), shade(col, 0.2))
            d_rect(d, (cx + 10, 15, cx + 13, 19), col)

    # 菜单黑板
    d_rect(d, (360, 12, 470, 74), "#2A1E22")
    d_rect(d, (364, 16, 466, 70), "#1E2A26")
    draw_text(d, 415, 20, "MENU", "#FFE9A8", 1, align="center")
    for k, (name, col) in enumerate((("LATTE", "#FFB8D8"), ("MOCHA", "#FFD166"), ("CAKE", "#65F7AD"))):
        draw_text(d, 372, 32 + k * 11, name, col, 1)
        draw_text(d, 452, 32 + k * 11, "8", "#E4ECFF", 1, align="right")

    # 招牌 CAT CAFE
    neon_sign(d, gd, 500, 20, "CAT CAFE", WARM_YELLOW, 2)

    # 右侧街景窗（猫窝上方墙面）
    d_rect(d, (680, 12, 800, 72), "#1A2036")
    d_rect(d, (684, 16, 796, 68), "#1B2A4A")
    d_rect(d, (684, 16, 796, 34), "#243A62")
    for k in range(5):
        bx = 690 + k * 22
        bh = 14 + (k * 13) % 22
        d_rect(d, (bx, 66 - bh, bx + 16, 66), "#16223E")
        for wy in range(66 - bh + 4, 64, 6):
            d_px(d, bx + 4, wy, WARM_YELLOW if (k + wy) % 3 else "#16223E")
            d_px(d, bx + 10, wy, WARM_YELLOW if (k + wy) % 4 else "#16223E")
    d_line(d, [(740, 16), (740, 68)], "#3E2A2E", 3)
    d_line(d, [(684, 42), (796, 42)], "#3E2A2E", 2)
    gd.rectangle([684, 16, 796, 68], fill=rgba("#FFD166", 36))

    # 吧台 (64..320, 200..262)
    cx0, cy0, cx1, cy1 = 64, 200, 320, 262
    d_rect(d, (cx0 + 6, cy1, cx1 + 8, cy1 + 8), "#0A0D1A", 120)
    d_rect(d, (cx0, cy0, cx1, cy1), "#7A4A3E")
    d_rect(d, (cx0, cy0, cx1, cy0 + 10), "#C9A46B")
    d_rect(d, (cx0, cy0, cx1, cy0 + 3), "#E8C88A")
    d_rect(d, (cx0, cy0 + 10, cx1, cy0 + 14), "#5A3428")
    # 吧台前木条装饰
    for x in range(cx0 + 8, cx1 - 4, 20):
        d_rect(d, (x, cy0 + 18, x + 14, cy1 - 6), "#6A3E34")
        d_rect(d, (x, cy0 + 18, x + 14, cy0 + 20), "#8A5A4A")
    d_rect(d, (cx0, cy1 - 6, cx1, cy1), "#4A2C26")
    # 吧台设备：咖啡机、收银机、甜点柜、杯塔
    # 咖啡机
    d_rect(d, (232, 158, 300, 206), "#2A3048")
    d_rect(d, (236, 162, 296, 172), "#C9D3E6")
    d_rect(d, (240, 176, 292, 184), "#1A2036")
    d_rect(d, (244, 186, 258, 200), "#E4ECFF")
    d_rect(d, (246, 188, 256, 190), "#5A3A2A")
    d_rect(d, (272, 186, 286, 200), "#E4ECFF")
    d_rect(d, (274, 188, 284, 190), "#D9A46B")
    d_rect(d, (242, 164, 290, 168), NEON_GREEN)
    gd.rectangle([236, 162, 296, 186], fill=rgba(WARM_YELLOW, 60))
    gd.rectangle([240, 176, 292, 184], fill=rgba(NEON_GREEN, 100))
    # 甜点柜
    d_rect(d, (110, 170, 200, 202), "#1E2A3E")
    d_rect(d, (114, 174, 196, 198), "#BFE9F8", 190)
    for k, col in enumerate(("#FFD166", "#FF8FD1", "#A66CFF", "#65F7AD")):
        bx = 120 + k * 19
        d_rect(d, (bx, 184, bx + 14, 196), col)
        d_rect(d, (bx, 182, bx + 14, 185), "#FFF3D8")
        d_px(d, bx + 7, 181, "#C85A5A")
    d_line(d, [(156, 174), (156, 198)], "#1E2A3E", 2)
    gd.rectangle([114, 174, 196, 198], fill=rgba("#BFE9F8", 70))
    # 收银机
    d_rect(d, (76, 176, 104, 202), "#3A4668")
    d_rect(d, (80, 168, 100, 182), "#1A2438")
    d_rect(d, (82, 170, 98, 178), NEON_GREEN, 200)
    gd.rectangle([82, 170, 98, 178], fill=rgba(NEON_GREEN, 100))
    # 杯塔
    for k in range(4):
        d_rect(d, (304, 190 - k * 5, 318, 196 - k * 5), "#E4ECFF")
    # 吧台前高脚凳
    for sx in (100, 160, 220, 280):
        d_ellipse(d, (sx - 12, cy1 + 2, sx + 12, cy1 + 12), "#7A4A3E")
        d_rect(d, (sx - 2, cy1 + 8, sx + 2, cy1 + 30), "#3A2A2E")
        d_ellipse(d, (sx - 10, cy1 + 28, sx + 10, cy1 + 34), "#3A2A2E")
    # 夏葵工作区地垫（吧台后）
    d_rect(d, (120, 128, 264, 164), "#3E4A5E", 150)
    draw_text(d, 192, 138, "BARISTA", "#C9D3E6", 1, align="center")

    # 四张桌子
    round_table(d, 460, 216, 38, "#8A6A4A", cloth="#E8D9C0")
    round_table(d, 640, 216, 38, "#8A6A4A", cloth="#F2D9E4")
    round_table(d, 460, 396, 38, "#8A6A4A", cloth="#E8D9C0")
    round_table(d, 640, 396, 38, "#8A6A4A", cloth="#F2D9E4")
    # 椅子
    for tx, ty in ((460, 216), (640, 216), (460, 396), (640, 396)):
        chair(d, tx - 62, ty - 14, "#7A5A4A")
        chair(d, tx + 38, ty - 14, "#7A5A4A")
        chair(d, tx - 12, ty + 36, "#7A5A4A")

    # 窗边置物架 (690..760, 108..150)
    d_rect(d, (686, 108, 764, 148), "#5A3A2E")
    d_rect(d, (686, 108, 764, 112), "#8A5A3E")
    d_rect(d, (690, 120, 760, 124), "#7A4A3A")
    d_rect(d, (690, 134, 760, 138), "#7A4A3A")
    for k, col in enumerate(("#FF8FD1", "#65F7AD", "#FFD166", "#A66CFF")):
        px = 696 + k * 16
        d_rect(d, (px, 112, px + 10, 122), "#D9A46B")
        d_ellipse(d, (px - 2, 104, px + 12, 116), col)
        d_px(d, px + 4, 106, "#3E8A62")
    for k in range(4):
        jx = 694 + k * 16
        d_rect(d, (jx, 126, jx + 10, 136), ["#BFE9FF", "#FFD9A0", "#FFB8D8", "#C8F7D8"][k])
    plant(d, gd, 724, 146, 0.75, "#D98A6B", "#3E8A62")

    # 猫窝区 (716..788, 470..540)
    d_ellipse(d, (712, 480, 792, 548), "#5A3F62")
    d_ellipse(d, (720, 486, 784, 540), "#8A6AA8")
    d_ellipse(d, (732, 494, 772, 532), "#C9A8E0")
    d_ellipse(d, (742, 502, 762, 524), "#E8D8F4")
    # 猫碗
    d_ellipse(d, (716, 448, 748, 464), "#E4ECFF")
    d_ellipse(d, (720, 450, 744, 460), "#FFD166")
    draw_text(d, 732, 466, "PIXEL", "#FFE9A8", 1, align="center")
    # 玩具球
    d_ellipse(d, (790, 500, 804, 514), NEON_CYAN)
    d_px(d, 795, 504, "#FFFFFF")
    # 猫爪印地垫
    for i, (px, py) in enumerate(((380, 520), (400, 530), (360, 534))):
        d_ellipse(d, (px - 4, py - 3, px + 4, py + 3), "#8A6AA8", 150)
        d_px(d, px - 4, py - 6, "#8A6AA8")
        d_px(d, px, py - 7, "#8A6AA8")
        d_px(d, px + 4, py - 6, "#8A6AA8")

    # 门口
    d_rect(d, (366, 536, 466, 572), "#3A2A2E")
    d_rect(d, (372, 542, 460, 566), "#5A3F44")
    draw_text(d, 416, 548, "WELCOME", "#FFE9A8", 1, align="center")
    # 门铃
    d_ellipse(d, (416, 528, 428, 540), "#FFD166")
    gd.ellipse([416, 528, 428, 540], fill=rgba("#FFD166", 200))

    # 吊灯
    for lx in (110, 250, 420, 580, 740):
        pendant_lamp(d, gd, lx, 0, 40 if lx not in (110, 740) else 26, WARM_YELLOW, 13)
    # 角落盆栽
    plant(d, gd, 34, 540, 1.1)
    plant(d, gd, 804, 420, 1.05)
    plant(d, gd, 600, 132, 0.8)

    return img, glow, "cafe"


# ---------------------------------------------------------------------------
# 公寓
# ---------------------------------------------------------------------------
def draw_apartment():
    W, H = 640, 448
    img = Image.new("RGBA", (W, H), (16, 20, 38, 255))
    glow = new_rgba((W, H))
    d = ImageDraw.Draw(img, "RGBA")
    gd = ImageDraw.Draw(glow, "RGBA")

    wood_floor(d, (0, 80, W, H), "#4B3B4E", 14)
    # 墙
    wall_band(d, gd, (0, 0, W, 80), "#2E3352", "#3E466E")
    for x in range(0, W, 24):
        d_line(d, [(x, 4), (x, 74)], "#343A5C", 1)
    # 顶部灯带
    d_rect(d, (0, 0, W, 4), "#3A4268")

    # 窗（城市夜景）
    wx0, wy0, wx1, wy1 = 236, 12, 404, 70
    d_rect(d, (wx0 - 5, wy0 - 5, wx1 + 5, wy1 + 5), "#141A2E")
    d_rect(d, (wx0, wy0, wx1, wy1), "#121E3A")
    for i in range(wy1 - wy0):
        col = mix("#101C38", "#2A3A6E", i / (wy1 - wy0))
        d_line(d, [(wx0, wy0 + i), (wx1, wy0 + i)], col, 1)
    # 星星与月亮
    for _ in range(16):
        d_px(d, rng.randint(wx0 + 4, wx1 - 4), rng.randint(wy0 + 4, wy0 + 26), "#E4ECFF")
    d_ellipse(d, (wx1 - 34, wy0 + 8, wx1 - 18, wy0 + 24), "#FFF3C4")
    d_ellipse(d, (wx1 - 29, wy0 + 7, wx1 - 13, wy0 + 21), "#121E3A")
    gd.ellipse([wx1 - 34, wy0 + 8, wx1 - 18, wy0 + 24], fill=rgba("#FFF3C4", 90))
    # 城市天际线
    r = random.Random(11)
    bx = wx0 + 2
    while bx < wx1 - 8:
        bw = r.randint(12, 24)
        bh = r.randint(14, 34)
        d_rect(d, (bx, wy1 - bh, min(bx + bw, wx1), wy1), "#0E1830")
        for wy in range(wy1 - bh + 4, wy1 - 4, 6):
            for wx in range(bx + 3, min(bx + bw, wx1) - 3, 5):
                if r.random() < 0.55:
                    col = r.choice([WARM_YELLOW, NEON_CYAN, NEON_PINK, NEON_PURPLE])
                    d_px(d, wx, wy, col)
                    if r.random() < 0.3:
                        gd.point((wx, wy), fill=rgba(col, 160))
        bx += bw + 2
    d_line(d, [(wx0 + 84, wy0), (wx0 + 84, wy1)], "#141A2E", 3)
    d_line(d, [(wx0, wy0 + 30), (wx1, wy0 + 30)], "#141A2E", 2)
    # 窗帘
    for cx, cw in ((wx0 - 12, 18), (wx1 - 6, 18)):
        d_rect(d, (cx, wy0 - 8, cx + cw, wy1 + 10), "#7A4A6E")
        for k in range(3):
            d_line(d, [(cx + 4 + k * 5, wy0 - 8), (cx + 4 + k * 5, wy1 + 10)], "#5A3452", 1)
    d_rect(d, (wx0 - 16, wy0 - 12, wx1 + 16, wy0 - 7), "#3A4668")
    d_rect(d, (wx0 - 6, wy1 + 6, wx1 + 6, wy1 + 11), "#C9A46B")

    # 床 (40..176, 110..240)
    bx0, by0, bx1, by1 = 40, 110, 176, 240
    d_rect(d, (bx0 + 4, by1, bx1 + 6, by1 + 8), "#0A0D1A", 120)
    d_rect(d, (bx0, by0, bx1, by0 + 26), "#5A4A78")       # 床头板
    d_rect(d, (bx0, by0, bx1, by0 + 5), "#7A6A9E")
    d_rect(d, (bx0, by0 + 22, bx1, by1), "#3E3A5E")       # 床架
    d_rect(d, (bx0 + 4, by0 + 24, bx1 - 4, by1 - 4), "#E4E0F0")  # 床垫
    d_rect(d, (bx0 + 4, by0 + 24, bx1 - 4, by0 + 30), "#FFFFFF")
    # 枕头
    d_rect(d, (bx0 + 12, by0 + 28, bx0 + 56, by0 + 46), "#F4F0FF")
    d_rect(d, (bx0 + 14, by0 + 30, bx0 + 54, by0 + 34), "#FFFFFF")
    # 被子（青紫色 + 图案）
    d_rect(d, (bx0 + 4, by0 + 62, bx1 - 4, by1 - 4), "#3A4A7E")
    d_rect(d, (bx0 + 4, by0 + 62, bx1 - 4, by0 + 70), "#5A6AAE")
    for k in range(0, 120, 22):
        d_rect(d, (bx0 + 14 + k, by0 + 84, bx0 + 24 + k, by0 + 94), "#5A78B8", 160)
    d_rect(d, (bx0 + 4, by1 - 14, bx1 - 4, by1 - 4), "#2E3C68")
    # 床头柜 + 台灯
    d_rect(d, (182, 186, 214, 222), "#5A4A6E")
    d_rect(d, (182, 186, 214, 190), "#7A6A8E")
    d_rect(d, (190, 200, 206, 204), "#C9A46B")
    d_rect(d, (194, 170, 202, 186), "#3A4668")
    d_poly(d, [(186, 170), (210, 170), (204, 154), (192, 154)], "#FFE9A8")
    gd.ellipse([186, 152, 210, 172], fill=rgba(WARM_YELLOW, 190))
    light_pool(gd, 198, 180, 70, WARM_YELLOW, 55)

    # 书桌 (480..600, 110..196)
    dx0, dy0, dx1, dy1 = 480, 110, 600, 196
    d_rect(d, (dx0, dy0, dx1, dy0 + 8), "#8A6A52")
    d_rect(d, (dx0, dy0, dx1, dy0 + 3), "#B08A6A")
    d_rect(d, (dx0 + 4, dy0 + 8, dx0 + 12, dy1), "#5A4438")
    d_rect(d, (dx1 - 12, dy0 + 8, dx1 - 4, dy1), "#5A4438")
    d_rect(d, (dx0 + 40, dy0 + 30, dx1 - 8, dy1), "#3E3040")  # 抽屉柜
    d_rect(d, (dx0 + 40, dy0 + 30, dx1 - 8, dy0 + 34), "#5A4A5A")
    for k in range(2):
        d_rect(d, (dx0 + 50, dy0 + 44 + k * 22, dx0 + 70, dy0 + 48 + k * 22), "#C9A46B")
    # 笔记本电脑
    d_rect(d, (dx0 + 14, dy0 - 26, dx0 + 62, dy0 + 4), "#2A3048")
    d_rect(d, (dx0 + 17, dy0 - 23, dx0 + 59, dy0 + 1), "#16223E")
    for row in range(4):
        d_line(d, [(dx0 + 21, dy0 - 18 + row * 5), (dx0 + 21 + 16 + (row * 7) % 18, dy0 - 18 + row * 5)], NEON_CYAN, 1, 200)
    d_rect(d, (dx0 + 10, dy0 + 2, dx0 + 66, dy0 + 8), "#4A5878")
    gd.rectangle([dx0 + 17, dy0 - 23, dx0 + 59, dy0 + 1], fill=rgba(NEON_CYAN, 80))
    # 台灯
    d_rect(d, (dx1 - 30, dy0 - 14, dx1 - 24, dy0 + 4), "#3A4668")
    d_poly(d, [(dx1 - 40, dy0 - 14), (dx1 - 14, dy0 - 14), (dx1 - 20, dy0 - 30), (dx1 - 34, dy0 - 30)], "#FFE9A8")
    gd.ellipse([dx1 - 40, dy0 - 32, dx1 - 14, dy0 - 12], fill=rgba(WARM_YELLOW, 180))
    light_pool(gd, dx1 - 27, dy0, 64, WARM_YELLOW, 50)
    # 书堆与笔筒
    for k, col in enumerate(("#C85A5A", "#4A78C8", "#65A87A")):
        d_rect(d, (dx0 + 70, dy0 - 8 - k * 6, dx0 + 96, dy0 - 3 - k * 6), col)
    d_rect(d, (dx0 + 100, dy0 - 14, dx0 + 112, dy0 + 2), "#3A4668")
    for k in range(3):
        d_line(d, [(dx0 + 103 + k * 3, dy0 - 14), (dx0 + 102 + k * 4, dy0 - 24)], ["#FFD166", "#FF8FD1", "#65F7AD"][k], 1)
    # 椅子
    chair(d, 520, 208, "#4A5A88")

    # 沙发 (300..424, 116..196)
    sx0, sy0, sx1, sy1 = 300, 116, 424, 196
    d_rect(d, (sx0 + 4, sy1, sx1 + 4, sy1 + 8), "#0A0D1A", 120)
    d_rect(d, (sx0, sy0, sx1, sy1), "#6A4A6E")
    d_rect(d, (sx0, sy0, sx1, sy0 + 16), "#8A6A92")
    d_rect(d, (sx0, sy0 + 16, sx0 + 18, sy1), "#7A5A82")
    d_rect(d, (sx1 - 18, sy0 + 16, sx1, sy1), "#7A5A82")
    d_rect(d, (sx0 + 18, sy1 - 18, sx1 - 18, sy1), "#5A3E60")
    for cx in (sx0 + 24, sx0 + 64):
        d_rect(d, (cx, sy0 + 12, cx + 36, sy0 + 50), "#9A7AA8")
        d_rect(d, (cx, sy0 + 12, cx + 36, sy0 + 16), "#B89AC8")
    d_rect(d, (sx0 + 88, sy0 + 8, sx0 + 114, sy0 + 34), "#FF8FD1", 220)  # 抱枕
    d_rect(d, (sx0 + 92, sy0 + 10, sx0 + 110, sy0 + 14), "#FFB8E0")

    # 厨房台面 (40..200, 320..380)
    kx0, ky0, kx1, ky1 = 40, 320, 200, 380
    d_rect(d, (kx0, ky0, kx1, ky0 + 8), "#DCE2F0")
    d_rect(d, (kx0, ky0, kx1, ky0 + 3), "#FFFFFF")
    d_rect(d, (kx0, ky0 + 8, kx1, ky1), "#5A5A7E")
    for x in range(kx0 + 8, kx1 - 8, 40):
        d_rect(d, (x, ky0 + 14, x + 34, ky1 - 8), "#6A6A92")
        d_rect(d, (x + 12, ky0 + 20, x + 22, ky0 + 23), "#C9A46B")
    d_rect(d, (kx0, ky1 - 6, kx1, ky1), "#3A3A58")
    # 水槽
    d_rect(d, (52, ky0 - 4, 100, ky0 + 8), "#9AA6C0")
    d_rect(d, (56, ky0 - 2, 96, ky0 + 6), "#3A4668")
    d_line(d, [(76, ky0 - 4), (76, ky0 - 22), (90, ky0 - 22), (90, ky0 - 12)], "#C9D3E6", 3)
    # 灶台 + 锅 + 水壶
    d_rect(d, (116, ky0 - 2, 168, ky0 + 8), "#2A2E44")
    d_ellipse(d, (122, ky0 - 10, 148, ky0 + 4), "#3A4668")
    d_ellipse(d, (126, ky0 - 8, 144, ky0), "#C85A3E")
    d_rect(d, (154, ky0 - 14, 172, ky0 + 4), "#C9D3E6")
    d_rect(d, (160, ky0 - 18, 166, ky0 - 14), "#8A96B0")
    d_line(d, [(172, ky0 - 8), (180, ky0 - 10)], "#C9D3E6", 2)
    gd.rectangle([116, ky0 - 2, 168, ky0 + 6], fill=rgba("#FF7A59", 60))
    # 上方搁板
    d_rect(d, (40, 276, 200, 282), "#5A4438")
    d_rect(d, (40, 276, 200, 278), "#8A6A52")
    for k, col in enumerate(("#FFD166", "#FF8FD1", "#65F7AD", "#A66CFF", "#E4ECFF")):
        jx = 50 + k * 30
        d_rect(d, (jx, 258, jx + 14, 276), col)
        d_rect(d, (jx, 254, jx + 14, 258), "#3A4668")
    # 冰箱贴纸（墙上装饰）
    d_rect(d, (470, 250, 520, 290), "#2A3350")
    d_rect(d, (474, 254, 516, 286), "#3A4668")
    draw_text(d, 495, 262, "NEON", NEON_PINK, 1, align="center")
    draw_text(d, 495, 272, "TOWN", NEON_CYAN, 1, align="center")

    # 墙上海报
    d_rect(d, (60, 16, 140, 68), "#3A2E50")
    d_rect(d, (64, 20, 136, 64), "#5A4A8E")
    d_ellipse(d, (88, 26, 112, 50), "#FFD166")
    d_ellipse(d, (94, 30, 112, 48), "#5A4A8E")
    draw_text(d, 100, 52, "DREAM", "#FFE9A8", 1, align="center")
    d_rect(d, (450, 16, 520, 54), "#2A3350")
    d_rect(d, (454, 20, 516, 50), "#3E4A6E")
    draw_text(d, 485, 28, "HOME", "#9FE8FF", 1, align="center")
    draw_text(d, 485, 38, "302", NEON_PINK, 1, align="center")

    # 地毯与门垫
    rug(d, 250, 250, 400, 330, "#3E3252", "#4E4068", "#D98AB8")
    d_rect(d, (282, 414, 358, 440), "#3A3048")
    draw_text(d, 320, 422, "302", "#FFE9A8", 1, align="center")

    # 植物
    plant(d, gd, 30, 290, 0.95)
    plant(d, gd, 608, 250, 1.05)
    plant(d, gd, 228, 128, 0.7, "#D98A6B", "#3E8A62")

    return img, glow, "apartment"


# ---------------------------------------------------------------------------
# 地下酒吧
# ---------------------------------------------------------------------------
def draw_bar():
    W, H = 832, 576
    img = Image.new("RGBA", (W, H), (16, 20, 38, 255))
    glow = new_rgba((W, H))
    d = ImageDraw.Draw(img, "RGBA")
    gd = ImageDraw.Draw(glow, "RGBA")

    # 地板：菱形格纹
    d_rect(d, (0, 96, W, H), "#221C38")
    for ty in range(0, H, 32):
        for tx in range(-32, W, 32):
            if (tx // 32 + ty // 32) % 2 == 0:
                d_poly(d, [(tx + 16, ty), (tx + 32, ty + 16), (tx + 16, ty + 32), (tx, ty + 16)], "#2A2244")
    for ty in range(96, H, 64):
        d_line(d, [(0, ty), (W, ty)], "#1A1630", 1)
    # 舞台前的紫色光晕
    light_pool(gd, 650, 250, 150, NEON_PURPLE, 50)

    # 墙
    wall_band(d, gd, (0, 0, W, 96), "#2A1F3E", "#4A3468")
    for row, y in enumerate(range(8, 90, 8)):
        off = (row % 2) * 8
        for x in range(off, W, 16):
            if rng.random() < 0.35:
                d_rect(d, (x, y, x + 14, y + 6), shade("#2A1F3E", rng.uniform(-0.1, 0.1)))
    # 墙顶舞台桁架
    d_rect(d, (0, 0, W, 6), "#1A1428")
    for x in range(0, W, 32):
        d_line(d, [(x, 0), (x + 16, 6)], "#3A2E54", 1)
        d_line(d, [(x + 16, 0), (x, 6)], "#3A2E54", 1)

    # 霓虹月亮 + MOON BAR
    mx, my = 64, 48
    d_ellipse(d, (mx - 24, my - 24, mx + 24, my + 24), NEON_PINK)
    d_ellipse(d, (mx - 12, my - 26, mx + 32, my + 18), "#2A1F3E")
    gd.ellipse([mx - 24, my - 24, mx + 24, my + 24], fill=rgba(NEON_PINK, 170))
    light_pool(gd, mx, my, 70, NEON_PINK, 45)
    neon_sign(d, gd, 110, 22, "MOON BAR", NEON_PINK, 3)

    # 海报
    for k, (px, col) in enumerate(((420, NEON_CYAN), (470, WARM_YELLOW))):
        d_rect(d, (px, 18, px + 40, 74), "#12101E")
        d_rect(d, (px + 3, 21, px + 37, 71), "#2A2444")
        d_ellipse(d, (px + 10, 28, px + 30, 48), col)
        d_ellipse(d, (px + 15, 33, px + 25, 43), "#2A2444")
        draw_text(d, px + 20, 54, "LIVE", col, 1, align="center")
        draw_text(d, px + 20, 63, "FRI", "#91A2C6", 1, align="center")

    # 舞台 (500..800, 100..200)
    stx0, sty0, stx1, sty1 = 500, 100, 800, 200
    d_rect(d, (stx0, sty0, stx1, sty1), "#1A1428")
    d_rect(d, (stx0, sty0, stx1, sty0 + 10), "#3A2E54")
    d_rect(d, (stx0, sty0, stx1, sty0 + 3), "#5A4680")
    d_rect(d, (stx0, sty1 - 12, stx1, sty1), "#2E2448")
    # 舞台地板木纹
    for x in range(stx0 + 6, stx1, 24):
        d_line(d, [(x, sty0 + 10), (x, sty1 - 12)], "#2A2244", 1)
    # 舞台边缘霓虹
    d_rect(d, (stx0, sty1 - 4, stx1, sty1), NEON_PURPLE)
    gd.rectangle([stx0, sty1 - 6, stx1, sty1 + 2], fill=rgba(NEON_PURPLE, 170))
    # 舞台灯架
    for lx, col in ((540, NEON_PINK), (610, NEON_CYAN), (690, NEON_PURPLE), (760, NEON_PINK)):
        d_rect(d, (lx - 8, sty0 - 16, lx + 8, sty0 - 6), "#3A2E54")
        d_ellipse(d, (lx - 6, sty0 - 6, lx + 6, sty0 + 4), col)
        gd.ellipse([lx - 8, sty0 - 8, lx + 8, sty0 + 6], fill=rgba(col, 200))
        gd.polygon([(lx - 6, sty0 + 2), (lx + 6, sty0 + 2), (lx + 34, sty0 + 110), (lx - 34, sty0 + 110)], fill=rgba(col, 28))
    # 音箱
    for sx in (stx0 + 10, stx1 - 50):
        d_rect(d, (sx, sty0 + 14, sx + 40, sty1 - 6), "#141020")
        d_ellipse(d, (sx + 8, sty0 + 22, sx + 32, sty0 + 46), "#2A2444")
        d_ellipse(d, (sx + 14, sty0 + 28, sx + 26, sty0 + 40), "#4A3A6E")
        d_ellipse(d, (sx + 12, sty0 + 56, sx + 28, sty0 + 72), "#2A2444")
        d_ellipse(d, (sx + 16, sty0 + 60, sx + 24, sty0 + 68), NEON_PINK, 180)
        gd.ellipse([sx + 16, sty0 + 60, sx + 24, sty0 + 68], fill=rgba(NEON_PINK, 120))
    # 麦克风架
    d_line(d, [(650, 240), (650, 190)], "#8A96B0", 2)
    d_ellipse(d, (644, 238, 656, 244), "#3A4668")
    d_rect(d, (646, 182, 654, 192), "#1A2036")
    d_line(d, [(650, 196), (662, 214), (676, 216)], "#0E1220", 1)
    # 吉他架（舞台侧）
    d_line(d, [(742, 190), (752, 160)], "#5B3FA8", 3)
    d_rect(d, (738, 148, 752, 160), "#2A1F44")
    d_rect(d, (744, 176, 764, 196), "#7B4FD6")
    d_rect(d, (750, 182, 756, 188), NEON_PURPLE)
    draw_text(d, 650, 206, "ECHO", "#C9A8FF", 1, align="center")

    # 吧台 (64..320, 200..262)
    bx0, by0, bx1, by1 = 64, 200, 320, 262
    d_rect(d, (bx0 + 6, by1, bx1 + 8, by1 + 8), "#0A0D1A", 130)
    d_rect(d, (bx0, by0, bx1, by1), "#2A1F3E")
    d_rect(d, (bx0, by0, bx1, by0 + 10), "#3E2E5C")
    d_rect(d, (bx0, by0, bx1, by0 + 3), "#6A4E9E")
    d_rect(d, (bx0, by0 + 10, bx1, by0 + 14), NEON_PURPLE)
    gd.rectangle([bx0, by0 + 9, bx1, by0 + 15], fill=rgba(NEON_PURPLE, 130))
    for x in range(bx0 + 8, bx1 - 4, 22):
        d_rect(d, (x, by0 + 18, x + 16, by1 - 8), "#33264E")
        d_rect(d, (x, by0 + 18, x + 16, by0 + 20), "#4A386E")
    d_rect(d, (bx0, by1 - 6, bx1, by1), "#1E1632")
    # 酒瓶架（吧台后墙）
    for shelf_y in (118, 152):
        d_rect(d, (bx0 + 4, shelf_y, bx1 - 4, shelf_y + 4), "#3E2E5C")
        d_rect(d, (bx0 + 4, shelf_y, bx1 - 4, shelf_y + 1), "#6A4E9E")
        gd.rectangle([bx0 + 4, shelf_y - 2, bx1 - 4, shelf_y + 4], fill=rgba(NEON_PURPLE, 60))
        for k in range(14):
            bx = bx0 + 12 + k * 17
            col = ["#FF8FD1", "#65F7AD", "#FFD166", "#A66CFF", "#00F5FF", "#FF647C"][(k + shelf_y) % 6]
            h = 20 + (k * 5) % 8
            d_rect(d, (bx, shelf_y - h, bx + 8, shelf_y), mix(col, "#1A1428", 0.45))
            d_rect(d, (bx + 2, shelf_y - h - 6, bx + 6, shelf_y - h), mix(col, "#1A1428", 0.3))
            d_rect(d, (bx + 2, shelf_y - h + 6, bx + 6, shelf_y - h + 12), "#FFE9A8", 200)
            gd.rectangle([bx + 2, shelf_y - h + 4, bx + 6, shelf_y - h + 14], fill=rgba(col, 70))
    # 吧台上的杯子与酒瓶
    for k, col in enumerate(("#FF8FD1", "#65F7AD", "#FFD166")):
        bx = 90 + k * 22
        d_rect(d, (bx, 178, bx + 8, 200), mix(col, "#1A1428", 0.3))
        d_rect(d, (bx + 2, 170, bx + 6, 178), mix(col, "#1A1428", 0.2))
        gd.rectangle([bx + 1, 174, bx + 7, 198], fill=rgba(col, 70))
    d_rect(d, (236, 184, 258, 200), "#C9D3E6", 160)
    d_rect(d, (240, 180, 254, 186), "#FF8FD1", 200)
    # 高脚凳
    for sx in (100, 160, 220, 280):
        d_ellipse(d, (sx - 12, by1 + 2, sx + 12, by1 + 12), "#4A3468")
        d_rect(d, (sx - 2, by1 + 8, sx + 2, by1 + 30), "#2A1F3E")
        d_ellipse(d, (sx - 10, by1 + 28, sx + 10, by1 + 34), "#2A1F3E")
    draw_text(d, 192, 138, "BARTENDER", "#9A86C8", 1, align="center")

    # 卡座桌
    round_table(d, 420, 380, 36, "#4A3468", cloth="#2E2448")
    round_table(d, 620, 400, 36, "#4A3468", cloth="#2E2448")
    for tx, ty in ((420, 380), (620, 400)):
        # 桌上蜡烛
        d_rect(d, (tx - 3, ty - 14, tx + 3, ty - 2), "#E8D9C0")
        d_ellipse(d, (tx - 3, ty - 22, tx + 3, ty - 14), "#FFD166")
        gd.ellipse([tx - 8, ty - 26, tx + 8, ty - 10], fill=rgba(WARM_YELLOW, 160))
        light_pool(gd, tx, ty - 6, 48, WARM_YELLOW, 42)
        chair(d, tx - 56, ty - 10, "#3E2E5C")
        chair(d, tx + 32, ty - 10, "#3E2E5C")

    # 大音响 (60..140, 400..480)
    ax0, ay0, ax1, ay1 = 60, 400, 140, 480
    d_rect(d, (ax0, ay0, ax1, ay1), "#141020")
    d_rect(d, (ax0, ay0, ax1, ay0 + 5), "#3A2E54")
    d_ellipse(d, (ax0 + 14, ay0 + 14, ax0 + 66, ay0 + 66), "#241C3A")
    d_ellipse(d, (ax0 + 24, ay0 + 24, ax0 + 56, ay0 + 56), "#3A2E54")
    d_ellipse(d, (ax0 + 32, ay0 + 32, ax0 + 48, ay0 + 48), "#5A4680")
    gd.ellipse([ax0 + 30, ay0 + 30, ax0 + 50, ay0 + 50], fill=rgba(NEON_PURPLE, 70))

    # 入口
    d_rect(d, (366, 536, 466, 572), "#12101E")
    d_rect(d, (372, 542, 460, 566), "#2A1F3E")
    draw_text(d, 416, 548, "MOON BAR", NEON_PINK, 1, align="center")
    d_poly(d, [(408, 516), (424, 516), (416, 504)], NEON_PINK)
    gd.polygon([(408, 516), (424, 516), (416, 504)], fill=rgba(NEON_PINK, 160))

    # 吊灯（少量暖光，保持暗调）
    for lx in (420, 620):
        pendant_lamp(d, gd, lx, 0, 46, NEON_PURPLE, 10)

    # 装饰霓虹灯管
    for k, col in enumerate((NEON_CYAN, NEON_PINK)):
        d_line(d, [(bx0 + 8, 92 + k * 0), (bx1 - 8, 92)], col, 2)
    gd.line([(bx0 + 8, 92), (bx1 - 8, 92)], fill=rgba(NEON_CYAN, 130), width=4)

    return img, glow, "bar"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for fn in (draw_office, draw_cafe, draw_apartment, draw_bar):
        img, glow, name = fn()
        soft = glow.filter(ImageFilter.GaussianBlur(2.0))
        final = new_rgba(glow.size)
        final.alpha_composite(soft)
        final.alpha_composite(glow)
        img.convert("RGB").save(OUT_DIR / f"{name}_bg.png")
        final.save(OUT_DIR / f"{name}_glow.png")
        print("interior", name, img.size)


if __name__ == "__main__":
    main()
