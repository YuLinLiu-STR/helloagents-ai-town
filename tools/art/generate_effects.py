"""生成特效贴图、标题页视差背景与应用图标。"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from palette import (NEON_CYAN, NEON_GREEN, NEON_PINK, NEON_PURPLE, WARM_YELLOW, d_ellipse, d_line, d_poly, d_px,
                     d_rect, draw_text, mix, new_rgba, rgba, shade)

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "helloagents-ai-town" / "assets"
FX_DIR = ASSETS / "effects"
UI_DIR = ASSETS / "ui"


def make_light_radial(size=256):
    img = new_rgba((size, size))
    px = img.load()
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c) / c
            a = max(0.0, 1.0 - d)
            a = a * a * (3 - 2 * a)
            px[x, y] = (255, 255, 255, int(a * 255))
    img.save(FX_DIR / "light_radial.png")


def make_rain_drop():
    img = new_rgba((4, 14))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(14):
        t = y / 13
        a = int(60 + 180 * t)
        d.line([(1, y), (2, y)], fill=(170, 220, 255, a))
    img.save(FX_DIR / "rain_drop.png")


def make_spark():
    img = new_rgba((9, 9))
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(4, 0), (5, 3), (8, 4), (5, 5), (4, 8), (3, 5), (0, 4), (3, 3)], fill=(255, 255, 255, 255))
    img.save(FX_DIR / "spark.png")


def make_title_layers():
    W, H = 640, 360
    rng = random.Random(4242)
    # ---- 天空 ----
    sky = Image.new("RGBA", (W, H), (16, 20, 38, 255))
    d = ImageDraw.Draw(sky, "RGBA")
    for y in range(H):
        t = y / H
        if t < 0.55:
            col = mix("#0B0E22", "#2A1E52", t / 0.55)
        else:
            col = mix("#2A1E52", "#5A2A5E", (t - 0.55) / 0.45)
        d.line([(0, y), (W, y)], fill=rgba(col, 255))
    # 星星
    for _ in range(140):
        sx, sy = rng.randint(0, W - 1), rng.randint(0, 180)
        b = rng.random()
        d.point((sx, sy), fill=(228, 236, 255, int(90 + 165 * b)))
        if b > 0.92:
            d.point((sx + 1, sy), fill=(200, 220, 255, 120))
    # 月亮
    d_ellipse(d, (500, 40, 564, 104), "#FFE9B8")
    d_ellipse(d, (516, 36, 580, 100), rgba("#2A1E52"))
    d_ellipse(d, (500, 40, 564, 104), "#FFE9B8", 70)
    # 云带
    for i in range(7):
        cy = 70 + i * 22 + rng.randint(-6, 6)
        cx = rng.randint(0, W)
        cw = rng.randint(120, 260)
        d.ellipse((cx - cw // 2, cy - 7, cx + cw // 2, cy + 9), "#3A2E66", 70)
    sky = sky.filter(ImageFilter.GaussianBlur(0.4))
    sky.save(UI_DIR / "title_sky.png")

    # ---- 远景天际线 ----
    far = new_rgba((W, H))
    d = ImageDraw.Draw(far, "RGBA")
    x = -10
    while x < W + 10:
        bw = rng.randint(26, 52)
        bh = rng.randint(50, 120)
        base = H - 70
        d.rectangle([x, base - bh, x + bw, base], fill=rgba("#1A2040"))
        d.rectangle([x, base - bh, x + bw, base - bh + 2], fill=rgba("#2E3A66"))
        for wy in range(base - bh + 8, base - 8, 8):
            for wx in range(x + 4, x + bw - 4, 7):
                if rng.random() < 0.38:
                    col = rng.choice(["#FFD166", "#00F5FF", "#A66CFF", "#FF8FD1"])
                    d.point((wx, wy), fill=rgba(col, 170))
        x += bw + rng.randint(2, 10)
    far.save(UI_DIR / "title_far.png")

    # ---- 近景建筑与霓虹街景 ----
    near = new_rgba((W, H))
    d = ImageDraw.Draw(near, "RGBA")
    glow = new_rgba((W, H))
    gd = ImageDraw.Draw(glow, "RGBA")
    base = H - 44
    # 建筑群
    buildings = [
        (0, 56, 190, "#1B2342", "CAFE", WARM_YELLOW),
        (70, 86, 250, "#232C50", "NEON", NEON_CYAN),
        (168, 70, 200, "#1E2548", "24H", NEON_GREEN),
        (250, 100, 280, "#262E56", "HOTEL", NEON_PINK),
        (360, 74, 220, "#1B2342", "AI LAB", NEON_PURPLE),
        (446, 92, 260, "#232C50", "BAR", NEON_PINK),
        (548, 66, 180, "#1E2548", "METRO", NEON_CYAN),
    ]
    for bx, bw, bh, col, sign, sc in buildings:
        top = base - bh
        d.rectangle([bx, top, bx + bw, base], fill=rgba(col))
        d.rectangle([bx, top, bx + bw, top + 3], fill=rgba(shade(col, 0.3)))
        d.rectangle([bx, top, bx + 3, base], fill=rgba(shade(col, 0.12)))
        d.rectangle([bx + bw - 4, top, bx + bw, base], fill=rgba(shade(col, -0.3)))
        # 窗格
        for wy in range(top + 14, base - 10, 14):
            for wx in range(bx + 10, bx + bw - 12, 16):
                lit = rng.random() < 0.55
                if lit:
                    wc = rng.choice([WARM_YELLOW, WARM_YELLOW, NEON_CYAN, "#FFE9A8"])
                    d.rectangle([wx, wy, wx + 8, wy + 8], fill=rgba(mix(wc, col, 0.25)))
                    gd.rectangle([wx, wy, wx + 8, wy + 8], fill=rgba(wc, 90))
                else:
                    d.rectangle([wx, wy, wx + 8, wy + 8], fill=rgba("#141B34"))
                d.line([(wx, wy + 4), (wx + 8, wy + 4)], fill=rgba("#0E1326"), width=1)
        # 屋顶设备
        if rng.random() < 0.7:
            d.rectangle([bx + 12, top - 12, bx + 34, top], fill=rgba(shade(col, -0.15)))
            d.rectangle([bx + 12, top - 12, bx + 34, top - 10], fill=rgba(shade(col, 0.3)))
        if rng.random() < 0.5:
            ax = bx + bw - 24
            d.line([(ax, top), (ax, top - 26)], fill=rgba("#6A78A0"), width=2)
            d.point((ax, top - 28), fill=rgba(NEON_PINK, 255))
            gd.ellipse([ax - 3, top - 31, ax + 3, top - 25], fill=rgba(NEON_PINK, 220))
        # 霓虹招牌
        tw = len(sign) * 12
        sx = bx + (bw - tw) // 2
        sy = top + 26
        d.rectangle([sx - 6, sy - 4, sx + tw + 2, sy + 16], fill=rgba("#0C1020", 230))
        draw_text(d, sx, sy, sign, mix(sc, "#FFFFFF", 0.55), 2, shadow=shade(sc, -0.5))
        draw_text(gd, sx, sy, sign, sc, 2)
        gd.rectangle([sx - 8, sy - 6, sx + tw + 4, sy + 18], fill=rgba(sc, 40))

    # 街道（底部）
    d.rectangle([0, base, W, H], fill=rgba("#12172C"))
    d.rectangle([0, base, W, base + 4], fill=rgba("#2A3358"))
    # 路面湿润反光
    for i in range(40):
        rx = rng.randint(0, W - 1)
        ry = rng.randint(base + 8, H - 4)
        rl = rng.randint(6, 26)
        col = rng.choice([NEON_CYAN, NEON_PINK, NEON_PURPLE, WARM_YELLOW])
        d.line([(rx, ry), (rx + rl, ry)], fill=rgba(col, rng.randint(30, 80)), width=1)
        gd.line([(rx, ry), (rx + rl, ry)], fill=rgba(col, 60), width=2)
    # 街灯
    for lx in (40, 150, 300, 470, 600):
        d.rectangle([lx - 1, base - 52, lx + 1, base], fill=rgba("#3A4668"))
        d.rectangle([lx - 8, base - 56, lx + 8, base - 50], fill=rgba("#FFE9A8"))
        gd.rectangle([lx - 9, base - 57, lx + 9, base - 49], fill=rgba(WARM_YELLOW, 200))
        gd.ellipse([lx - 34, base - 70, lx + 34, base - 30], fill=rgba(WARM_YELLOW, 40))
    # 雨丝
    for _ in range(220):
        rx, ry = rng.randint(0, W), rng.randint(0, H)
        rl = rng.randint(5, 11)
        d.line([(rx, ry), (rx - 2, ry + rl)], fill=(170, 220, 255, rng.randint(30, 80)), width=1)

    soft = glow.filter(ImageFilter.GaussianBlur(2.2))
    merged = new_rgba((W, H))
    merged.alpha_composite(soft)
    merged.alpha_composite(glow)
    out = new_rgba((W, H))
    out.alpha_composite(near)
    out.alpha_composite(merged)
    out.save(UI_DIR / "title_near.png")

    # 合成预览
    prev = new_rgba((W, H))
    prev.alpha_composite(sky)
    prev.alpha_composite(far)
    prev.alpha_composite(out)
    prev.convert("RGB").save(UI_DIR / "title_preview.png")


def make_app_icon():
    S = 64
    img = new_rgba((S, S), rgba("#101426"))
    d = ImageDraw.Draw(img, "RGBA")
    # 霓虹 N 字 + 猫耳
    d.rectangle([8, 10, 56, 54], fill=rgba("#171D34"))
    d.rectangle([8, 10, 56, 12], fill=rgba(NEON_CYAN))
    d.rectangle([8, 52, 56, 54], fill=rgba(NEON_PINK))
    d.polygon([(14, 16), (18, 8), (24, 16)], fill=rgba("#232A3B"))
    d.polygon([(40, 16), (46, 8), (50, 16)], fill=rgba("#232A3B"))
    d.rectangle([20, 22, 26, 44], fill=rgba(NEON_CYAN))
    d.rectangle([38, 22, 44, 44], fill=rgba(NEON_CYAN))
    d.line([(23, 24), (41, 42)], fill=rgba(NEON_PINK), width=4)
    d.rectangle([28, 28, 36, 34], fill=rgba("#FF4FA3"))
    img.resize((128, 128), Image.NEAREST).save(UI_DIR / "icon.png")


def main():
    FX_DIR.mkdir(parents=True, exist_ok=True)
    UI_DIR.mkdir(parents=True, exist_ok=True)
    make_light_radial()
    make_rain_drop()
    make_spark()
    make_title_layers()
    make_app_icon()
    print("effects & ui generated")


if __name__ == "__main__":
    main()
