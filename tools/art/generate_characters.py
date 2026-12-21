"""生成原创像素角色精灵表（32x48 / 帧，10 帧 × 4 方向）与 128x128 头像。"""
from __future__ import annotations

import math
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

from palette import (NEON_CYAN, NEON_GREEN, NEON_PINK, NEON_PURPLE, WARM_YELLOW, add_glow, d_ellipse, d_line,
                     d_px, d_rect, glow_layer, mix, new_rgba, rgba, shade)

ROOT = Path(__file__).resolve().parents[2]
CHARS_DIR = ROOT / "backend" / "data" / "characters"
OUT_CHARS = ROOT / "helloagents-ai-town" / "assets" / "characters"
OUT_PORTRAITS = ROOT / "helloagents-ai-town" / "assets" / "portraits"

FRAME_W, FRAME_H = 32, 48
COLS, ROWS = 10, 4
DIRS = ["down", "left", "right", "up"]
WALK_LEG = [0, 2, 3, 2, 0, -2]
WALK_ARM = [0, -1, -2, -1, 0, 1]
IDLE_BOB = [0, 1, 1, 0]


def load_characters() -> list[dict]:
    out = []
    for p in sorted(CHARS_DIR.glob("*.yaml")):
        out.append(yaml.safe_load(p.read_text(encoding="utf-8")))
    order = ["zero", "rain", "chen", "summer", "m07", "echo", "pixel"]
    out.sort(key=lambda c: order.index(c["id"]) if c["id"] in order else 99)
    return out


def _dark(color, amount=0.45):
    return shade(color, -amount)


def _light(color, amount=0.3):
    return shade(color, amount)


def draw_shadow(d, cx=16, cy=44):
    d_ellipse(d, (cx - 9, cy, cx + 9, cy + 3), "#0A0C18", 120)


# ---------------------------------------------------------------------------
# 人形角色
# ---------------------------------------------------------------------------
def draw_human_frame(img: Image.Image, ch: dict, direction: str, frame: int, walk: bool) -> None:
    d = ImageDraw.Draw(img, "RGBA")
    ap = ch["appearance"]
    skin = ap.get("skin", "#F0D2BC")
    hair = ap.get("hair", "#333333")
    outfit = ap.get("outfit", "#223355")
    accent = ap.get("accent", NEON_CYAN)
    style = ap.get("hair_style", "short")
    acc = ap.get("accessory", "")
    cid = ch["id"]

    bob = 0 if walk else IDLE_BOB[frame % 4]
    leg = WALK_LEG[frame % 6] if walk else 0
    arm = WALK_ARM[frame % 6] if walk else 0
    cx = 16
    base_y = 45 - bob  # 脚底

    draw_shadow(d, 16, 44)

    # ---- 腿与鞋 ----
    leg_top = base_y - 11
    for side, sx in ((-1, cx - 5), (1, cx + 1)):
        off = leg if side < 0 else -leg
        lift = max(0, off)
        d_rect(d, (sx, leg_top, sx + 3, base_y - 2 - lift), _dark(outfit, 0.55))
        d_rect(d, (sx, leg_top, sx + 1, base_y - 3 - lift), _dark(outfit, 0.35))
        # 鞋
        d_rect(d, (sx - (1 if direction == "right" and side > 0 else 0), base_y - 3 - lift, sx + 4, base_y - lift), "#1A1D2B")
        d_rect(d, (sx, base_y - 3 - lift, sx + 3, base_y - 2 - lift), "#343A52")

    # ---- 躯干 ----
    torso_top = base_y - 24
    torso_bottom = leg_top + 1
    d_rect(d, (cx - 6, torso_top, cx + 5, torso_bottom), outfit)
    # 侧面明暗
    d_rect(d, (cx - 6, torso_top, cx - 5, torso_bottom), _light(outfit, 0.22))
    d_rect(d, (cx + 4, torso_top, cx + 5, torso_bottom), _dark(outfit, 0.3))
    d_rect(d, (cx - 6, torso_bottom - 1, cx + 5, torso_bottom), _dark(outfit, 0.42))

    if cid == "zero":
        # 科技外套：青色发光拉链与领口
        d_rect(d, (cx - 1, torso_top + 2, cx, torso_bottom - 1), accent)
        d_rect(d, (cx - 5, torso_top + 1, cx - 4, torso_top + 5), accent)
        d_rect(d, (cx + 3, torso_top + 1, cx + 4, torso_top + 5), accent)
        d_rect(d, (cx - 6, torso_top, cx + 5, torso_top + 1), _light(outfit, 0.35))
    elif cid == "rain":
        # 宽松浅色外套 + 内搭粉色
        d_rect(d, (cx - 6, torso_top, cx + 5, torso_top + 2), _light(outfit, 0.25))
        d_rect(d, (cx - 1, torso_top + 3, cx + 1, torso_bottom - 1), "#FF9AD5")
        d_rect(d, (cx - 6, torso_top + 2, cx - 5, torso_bottom), _light(outfit, 0.15))
        d_rect(d, (cx + 4, torso_top + 2, cx + 5, torso_bottom), _dark(outfit, 0.18))
    elif cid == "chen":
        # 西装 + 衬衫领带 + 电子眼镜光
        d_rect(d, (cx - 2, torso_top, cx + 1, torso_top + 6), "#E8EEF8")
        d_rect(d, (cx - 1, torso_top + 1, cx, torso_top + 5), accent)
        d_rect(d, (cx - 5, torso_top, cx - 4, torso_bottom), _light(outfit, 0.2))
        d_rect(d, (cx + 3, torso_top, cx + 4, torso_bottom), _dark(outfit, 0.25))
    elif cid == "summer":
        # 米色围裙
        d_rect(d, (cx - 4, torso_top + 3, cx + 3, torso_bottom), "#F2E3C6")
        d_rect(d, (cx - 4, torso_top + 3, cx + 3, torso_top + 4), "#FFD9A0")
        d_rect(d, (cx - 1, torso_top + 6, cx, torso_top + 8), "#D9A46B")
        d_rect(d, (cx - 6, torso_top, cx - 5, torso_bottom), _light(outfit, 0.25))
    elif cid == "echo":
        # 黑色夹克 + 紫色挑染领口 + 斜挎吉他背带
        d_rect(d, (cx - 6, torso_top, cx + 5, torso_top + 1), accent)
        d_rect(d, (cx - 5, torso_top + 1, cx - 4, torso_bottom), accent)
        d_line(d, [(cx + 3, torso_top + 1), (cx - 4, torso_bottom - 1)], "#8A6A3A", 1)
        d_rect(d, (cx - 6, torso_bottom - 2, cx + 5, torso_bottom), _dark(outfit, 0.5))
    elif cid == "m07":
        # 机器人白色机身 + 胸口指示灯
        d_rect(d, (cx - 6, torso_top, cx + 5, torso_bottom), "#DCE5F0")
        d_rect(d, (cx - 6, torso_top, cx - 5, torso_bottom), "#F4F8FF")
        d_rect(d, (cx + 4, torso_top, cx + 5, torso_bottom), "#A9B7CC")
        d_rect(d, (cx - 3, torso_top + 3, cx + 2, torso_top + 7), "#1E2A3D")
        d_rect(d, (cx - 2, torso_top + 4, cx - 1, torso_top + 5), accent)
        d_px(d, cx + 1, torso_top + 5, NEON_PINK)
        d_rect(d, (cx - 6, torso_bottom - 1, cx + 5, torso_bottom), "#8FA0B8")

    # ---- 手臂 ----
    if direction != "up":
        for side, sx in ((-1, cx - 8), (1, cx + 6)):
            swing = arm if side < 0 else -arm
            if direction == "right":
                swing = arm if side > 0 else -arm
            sy = torso_top + 3 + swing
            sleeve = outfit if cid not in ("m07",) else "#DCE5F0"
            d_rect(d, (sx, sy, sx + 1, sy + 7), sleeve)
            d_rect(d, (sx, sy, sx, sy + 7), _light(sleeve, 0.22))
            hand = "#C9D3E6" if cid == "m07" else skin
            d_rect(d, (sx, sy + 8, sx + 1, sy + 9), hand)
            if cid == "zero":
                d_rect(d, (sx, sy + 4, sx + 1, sy + 5), accent)
    else:
        # 背面手臂
        for sx in (cx - 8, cx + 6):
            sleeve = outfit
            d_rect(d, (sx, torso_top + 3, sx + 1, torso_top + 10), _dark(sleeve, 0.12))
            d_rect(d, (sx, torso_top + 11, sx + 1, torso_top + 12), skin)

    # ---- 头部 ----
    head_bottom = torso_top
    head_top = torso_top - 13
    hx0, hx1 = cx - 7, cx + 6

    if direction == "up":
        # 背面：只有头发与后脑勺
        d_rect(d, (hx0, head_top + 2, hx1, head_bottom), hair)
        d_rect(d, (hx0, head_top + 2, hx0 + 1, head_bottom), _light(hair, 0.2))
        d_rect(d, (hx1 - 1, head_top + 2, hx1, head_bottom), _dark(hair, 0.3))
        d_rect(d, (hx0 + 1, head_bottom - 2, hx1 - 1, head_bottom), skin)
        _draw_hair_top(d, ch, hx0, hx1, head_top, direction)
        _draw_accessory_back(d, ch, cx, head_top, head_bottom, torso_top)
    else:
        # 脸
        d_rect(d, (hx0 + 1, head_top + 3, hx1 - 1, head_bottom), skin)
        d_rect(d, (hx0 + 1, head_top + 3, hx0 + 2, head_bottom), _light(skin, 0.25))
        d_rect(d, (hx1 - 2, head_top + 3, hx1 - 1, head_bottom), _dark(skin, 0.18))
        # 头发
        _draw_hair_front(d, ch, hx0, hx1, head_top, head_bottom, direction)
        # 眼睛
        eye_y = head_top + 8
        blink = (not walk) and frame % 4 == 2
        eye_col = "#1B2236"
        if cid == "m07":
            eye_col = accent
        if direction == "right":
            _draw_eye(d, cx + 1, eye_y, eye_col, blink, cid)
        else:
            _draw_eye(d, cx - 3, eye_y, eye_col, blink, cid)
            _draw_eye(d, cx + 2, eye_y, eye_col, blink, cid)
        # 腮红
        if cid in ("rain", "summer"):
            blush = "#FF9BB8"
            if direction == "right":
                d_px(d, cx + 3, eye_y + 3, blush)
            else:
                d_rect(d, (cx - 5, eye_y + 3, cx - 4, eye_y + 3), blush)
                d_rect(d, (cx + 3, eye_y + 3, cx + 4, eye_y + 3), blush)
        # 嘴
        if not blink:
            mx = cx + 2 if direction == "right" else cx
            d_rect(d, (mx - 1, eye_y + 5, mx, eye_y + 5), _dark(skin, 0.5))
        _draw_accessory_front(d, ch, cx, head_top, head_bottom, direction, eye_y)


def _draw_eye(d, x, y, color, blink, cid):
    if blink:
        d_rect(d, (x, y + 1, x + 1, y + 1), color)
    else:
        d_rect(d, (x, y, x + 1, y + 2), color)
        d_px(d, x, y, "#FFFFFF")
        if cid == "m07":
            d_px(d, x + 1, y + 1, "#FFFFFF")


def _draw_hair_top(d, ch, hx0, hx1, top, direction):
    ap = ch["appearance"]
    hair = ap["hair"]
    style = ap.get("hair_style", "short")
    d_rect(d, (hx0, top + 1, hx1, top + 4), hair)
    d_rect(d, (hx0 + 1, top, hx1 - 1, top + 1), hair)
    d_rect(d, (hx0 + 1, top, hx1 - 2, top), _light(hair, 0.25))
    if style == "spiky":
        for sx in (hx0 + 1, hx0 + 5, hx1 - 3, hx1 - 1):
            d_rect(d, (sx, top - 2, sx + 1, top), hair)
            d_px(d, sx, top - 2, NEON_PURPLE)
    elif style == "bun":
        d_ellipse(d, (hx0 + 4, top - 4, hx0 + 10, top + 1), hair)
        d_rect(d, (hx0 + 5, top - 3, hx0 + 7, top - 2), _light(hair, 0.3))
    elif style == "short" and ch["id"] == "zero":
        d_rect(d, (hx0 + 2, top - 1, hx1 - 3, top), hair)
        d_px(d, hx0 + 3, top - 1, _light(hair, 0.35))


def _draw_hair_front(d, ch, hx0, hx1, top, bottom, direction):
    ap = ch["appearance"]
    hair = ap["hair"]
    style = ap.get("hair_style", "short")
    # 顶部与刘海
    d_rect(d, (hx0, top + 1, hx1, top + 4), hair)
    d_rect(d, (hx0 + 1, top, hx1 - 1, top + 1), hair)
    d_rect(d, (hx0 + 1, top, hx1 - 2, top), _light(hair, 0.28))
    d_rect(d, (hx1 - 2, top + 1, hx1, top + 3), _dark(hair, 0.25))
    if style == "short":
        if ch["id"] == "zero":
            # 银白短发：不规则刘海
            d_rect(d, (hx0, top + 4, hx0 + 3, top + 7), hair)
            d_rect(d, (hx1 - 3, top + 4, hx1, top + 7), hair)
            d_rect(d, (hx0 + 4, top + 4, hx0 + 6, top + 5), hair)
            d_rect(d, (hx0 + 2, top - 1, hx1 - 4, top), _light(hair, 0.15))
            d_px(d, hx0 + 3, top - 1, _light(hair, 0.4))
        else:
            d_rect(d, (hx0, top + 4, hx0 + 2, top + 8), hair)
            d_rect(d, (hx1 - 2, top + 4, hx1, top + 8), hair)
            d_rect(d, (hx0 + 3, top + 4, hx1 - 3, top + 5), hair)
    elif style == "long":
        d_rect(d, (hx0 - 1, top + 3, hx0 + 2, bottom + 6), hair)
        d_rect(d, (hx1 - 2, top + 3, hx1 + 1, bottom + 6), hair)
        d_rect(d, (hx0 - 1, top + 6, hx0, bottom + 6), _dark(hair, 0.2))
        d_rect(d, (hx0 + 2, top + 4, hx0 + 4, top + 7), hair)
        d_rect(d, (hx1 - 4, top + 4, hx1 - 2, top + 7), hair)
        d_rect(d, (hx0 + 1, top + 1, hx0 + 4, top + 2), _light(hair, 0.35))
    elif style == "spiky":
        for sx in (hx0, hx0 + 3, hx0 + 6, hx1 - 2):
            d_rect(d, (sx, top - 2, sx + 1, top + 1), hair)
            d_px(d, sx + 1, top - 2, NEON_PURPLE)
            d_px(d, sx, top - 1, NEON_PURPLE)
        d_rect(d, (hx0, top + 4, hx0 + 3, top + 8), hair)
        d_rect(d, (hx1 - 3, top + 4, hx1, top + 8), hair)
        d_rect(d, (hx0 + 4, top + 4, hx0 + 7, top + 6), "#9B7BFF")
    elif style == "bun":
        d_ellipse(d, (hx0 + 4, top - 4, hx0 + 10, top + 1), hair)
        d_rect(d, (hx0 + 5, top - 3, hx0 + 7, top - 2), _light(hair, 0.3))
        d_rect(d, (hx0, top + 4, hx0 + 2, top + 7), hair)
        d_rect(d, (hx1 - 2, top + 4, hx1, top + 7), hair)
        d_rect(d, (hx0 + 3, top + 4, hx0 + 6, top + 5), hair)


def _draw_accessory_front(d, ch, cx, top, bottom, direction, eye_y):
    ap = ch["appearance"]
    acc = ap.get("accessory", "")
    accent = ap.get("accent", NEON_CYAN)
    if acc == "headphones":
        # 蓝色电子耳机：头梁 + 两侧耳罩 + 发光
        d_rect(d, (cx - 7, top + 1, cx - 6, top + 8), "#2F6BFF")
        d_rect(d, (cx + 5, top + 1, cx + 6, top + 8), "#2F6BFF")
        d_rect(d, (cx - 6, top + 7, cx - 4, top + 10), "#1E3FA8")
        d_rect(d, (cx + 3, top + 7, cx + 5, top + 10), "#1E3FA8")
        d_rect(d, (cx - 6, top + 8, cx - 5, top + 9), accent)
        d_rect(d, (cx + 4, top + 8, cx + 5, top + 9), accent)
        d_rect(d, (cx - 4, top - 1, cx + 3, top), "#2F6BFF")
    elif acc == "glasses":
        # 电子眼镜：深色镜框 + 琥珀色反光
        if direction == "right":
            d_rect(d, (cx, eye_y - 1, cx + 4, eye_y - 1), "#10131F")
            d_rect(d, (cx, eye_y + 2, cx + 4, eye_y + 2), "#10131F")
            d_rect(d, (cx + 1, eye_y, cx + 3, eye_y + 1), "#FFD166", 150)
        else:
            for ex in (cx - 4, cx + 1):
                d_rect(d, (ex, eye_y - 1, ex + 3, eye_y - 1), "#10131F")
                d_rect(d, (ex, eye_y + 2, ex + 3, eye_y + 2), "#10131F")
                d_rect(d, (ex, eye_y - 1, ex, eye_y + 2), "#10131F")
                d_rect(d, (ex + 3, eye_y - 1, ex + 3, eye_y + 2), "#10131F")
                d_px(d, ex + 2, eye_y, "#FFD166")
            d_rect(d, (cx - 1, eye_y, cx, eye_y), "#10131F")
    elif acc == "apron":
        # 头巾/发带
        d_rect(d, (cx - 7, top + 3, cx + 6, top + 4), "#FFB86B")
    elif acc == "tablet":
        # 随身的电子绘图板（斜挎在身侧）
        if direction != "up":
            d_rect(d, (cx + 7, 28, cx + 11, 36), "#2B2F45")
            d_rect(d, (cx + 8, 29, cx + 10, 34), "#FFB8E2")
            d_px(d, cx + 9, 30, "#FFFFFF")
    elif acc == "guitar":
        # 电子吉他：斜挎在背后/身侧
        if direction == "up":
            d_line(d, [(cx - 6, 18), (cx + 7, 36)], "#5B3FA8", 2)
            d_rect(d, (cx - 8, 16, cx - 4, 20), "#2A1F44")
            d_rect(d, (cx + 5, 33, cx + 10, 39), "#7B4FD6")
            d_rect(d, (cx + 7, 35, cx + 8, 36), NEON_PURPLE)
        else:
            d_line(d, [(cx + 6, 20), (cx - 6, 38)], "#5B3FA8", 2)
            d_rect(d, (cx + 4, 17, cx + 9, 22), "#2A1F44")
            d_rect(d, (cx - 10, 33, cx - 4, 40), "#7B4FD6")
            d_rect(d, (cx - 8, 35, cx - 6, 37), NEON_PURPLE)
            d_rect(d, (cx - 4, 36, cx - 3, 38), "#D9C8FF")
    elif acc == "scarf":
        # 旅行者的黄色围巾 + 背包带
        d_rect(d, (cx - 6, 21, cx + 5, 24), accent)
        d_rect(d, (cx - 6, 22, cx + 5, 23), "#FFE9A8")
        d_rect(d, (cx + 3, 23, cx + 5, 31), accent)
        d_px(d, cx + 4, 31, "#E8B84A")
        d_rect(d, (cx - 5, 26, cx - 4, 34), "#8A6A3A")
    elif acc == "antenna":
        # 小型机械天线 + 屏幕面部高光
        d_rect(d, (cx - 1, top - 3, cx, top), "#A9B7CC")
        d_rect(d, (cx - 2, top - 5, cx + 1, top - 3), accent)
        if direction != "up":
            d_rect(d, (cx - 6, eye_y - 3, cx + 5, eye_y + 4), "#16202E")
            d_rect(d, (cx - 5, eye_y - 2, cx + 4, eye_y + 3), "#243247")
            # 屏幕上的一行像素表情
            d_rect(d, (cx - 4, eye_y, cx - 3, eye_y + 1), accent)
            d_rect(d, (cx + 2, eye_y, cx + 3, eye_y + 1), accent)


def _draw_accessory_back(d, ch, cx, top, bottom, torso_top):
    ap = ch["appearance"]
    acc = ap.get("accessory", "")
    accent = ap.get("accent", NEON_CYAN)
    if acc == "headphones":
        d_rect(d, (cx - 7, top + 1, cx - 6, top + 8), "#2F6BFF")
        d_rect(d, (cx + 5, top + 1, cx + 6, top + 8), "#2F6BFF")
        d_rect(d, (cx - 4, top - 1, cx + 3, top), "#2F6BFF")
    elif acc == "guitar":
        d_line(d, [(cx - 7, 17), (cx + 7, 38)], "#5B3FA8", 2)
        d_rect(d, (cx - 9, 15, cx - 4, 20), "#2A1F44")
        d_rect(d, (cx + 4, 34, cx + 10, 41), "#7B4FD6")
        d_rect(d, (cx + 6, 36, cx + 8, 38), NEON_PURPLE)
    elif acc == "antenna":
        d_rect(d, (cx - 1, top - 3, cx, top), "#A9B7CC")
        d_rect(d, (cx - 2, top - 5, cx + 1, top - 3), accent)
        d_rect(d, (cx - 5, top + 5, cx + 4, top + 10), "#16202E")
        d_rect(d, (cx - 3, top + 7, cx + 2, top + 8), accent)


# ---------------------------------------------------------------------------
# 机械猫 Pixel
# ---------------------------------------------------------------------------
def draw_cat_frame(img: Image.Image, ch: dict, direction: str, frame: int, walk: bool) -> None:
    d = ImageDraw.Draw(img, "RGBA")
    body = "#232A3B"
    dark = "#141926"
    light = "#3A4560"
    accent = "#4DA8FF"
    bob = 0 if walk else [0, 1, 1, 0][frame % 4]
    step = [0, 2, 3, 2, 0, -2][frame % 6] if walk else 0
    base_y = 44 - bob

    draw_shadow(d, 16, 44)
    # 尾巴（发光尾尖）
    tail_sway = [0, -1, -2, -1, 0, 1][frame % 6]
    if direction == "right":
        pts = [(22, base_y - 8), (26, base_y - 12), (27 + tail_sway, base_y - 18)]
    elif direction == "left":
        pts = [(10, base_y - 8), (6, base_y - 12), (5 + tail_sway, base_y - 18)]
    else:
        pts = [(22, base_y - 7), (26, base_y - 11), (26 + tail_sway, base_y - 17)]
    d_line(d, pts, body, 2)
    tipx, tipy = pts[-1]
    d_rect(d, (tipx - 1, tipy - 1, tipx + 1, tipy + 1), accent)
    d_px(d, tipx, tipy, "#FFFFFF")

    # 身体
    if direction in ("left", "right"):
        d_rect(d, (10, base_y - 12, 22, base_y - 4), body)
        d_rect(d, (10, base_y - 12, 22, base_y - 11), light)
        d_rect(d, (10, base_y - 5, 22, base_y - 4), dark)
    else:
        d_rect(d, (9, base_y - 12, 23, base_y - 4), body)
        d_rect(d, (10, base_y - 13, 22, base_y - 12), light)
        d_rect(d, (10, base_y - 5, 22, base_y - 4), dark)
        # 背部机械纹路
        d_rect(d, (14, base_y - 10, 18, base_y - 9), light)
        d_rect(d, (15, base_y - 9, 17, base_y - 8), accent)

    # 四条腿
    for i, lx in enumerate((10, 14, 19, 22)):
        lift = max(0, step if i % 2 == 0 else -step)
        d_rect(d, (lx, base_y - 4, lx + 2, base_y - lift), dark)
        d_rect(d, (lx, base_y - 1 - lift, lx + 2, base_y - lift), body)
        d_px(d, lx, base_y - lift, accent)

    # 头
    if direction == "up":
        d_rect(d, (10, base_y - 23, 22, base_y - 13), body)
        d_rect(d, (11, base_y - 24, 21, base_y - 23), light)
        # 耳朵
        d_poly = None
        d_rect(d, (10, base_y - 26, 13, base_y - 22), body)
        d_rect(d, (19, base_y - 26, 22, base_y - 22), body)
        d_px(d, 11, base_y - 25, accent)
        d_px(d, 20, base_y - 25, accent)
    elif direction == "right":
        d_rect(d, (14, base_y - 23, 25, base_y - 13), body)
        d_rect(d, (15, base_y - 24, 24, base_y - 23), light)
        d_rect(d, (14, base_y - 26, 17, base_y - 22), body)
        d_rect(d, (21, base_y - 26, 24, base_y - 22), body)
        d_rect(d, (16, base_y - 25, 17, base_y - 24), accent)
        d_rect(d, (22, base_y - 25, 23, base_y - 24), accent)
        # 眼睛
        d_rect(d, (21, base_y - 20, 22, base_y - 19), accent)
        d_px(d, 22, base_y - 20, "#FFFFFF")
        # 鼻口
        d_px(d, 25, base_y - 17, "#FF9AD5")
    else:
        d_rect(d, (10, base_y - 23, 22, base_y - 13), body)
        d_rect(d, (11, base_y - 24, 21, base_y - 23), light)
        # 耳朵
        d_rect(d, (10, base_y - 26, 13, base_y - 22), body)
        d_rect(d, (19, base_y - 26, 22, base_y - 22), body)
        d_rect(d, (11, base_y - 25, 12, base_y - 24), "#FF9AD5")
        d_rect(d, (20, base_y - 25, 21, base_y - 24), "#FF9AD5")
        # 发光眼睛
        blink = (not walk) and frame % 4 == 2
        if blink:
            d_rect(d, (12, base_y - 19, 14, base_y - 19), accent)
            d_rect(d, (18, base_y - 19, 20, base_y - 19), accent)
        else:
            d_rect(d, (12, base_y - 21, 14, base_y - 19), accent)
            d_rect(d, (18, base_y - 21, 20, base_y - 19), accent)
            d_px(d, 13, base_y - 21, "#FFFFFF")
            d_px(d, 19, base_y - 21, "#FFFFFF")
        # 鼻子
        d_px(d, 16, base_y - 17, "#FF9AD5")
        # 胡须
        d_px(d, 9, base_y - 17, light)
        d_px(d, 23, base_y - 17, light)


def make_character_sheet(ch: dict) -> Image.Image:
    sheet = new_rgba((FRAME_W * COLS, FRAME_H * ROWS))
    for row, direction in enumerate(DIRS):
        for col in range(COLS):
            frame_img = new_rgba((FRAME_W, FRAME_H))
            walk = col >= 4
            f = (col - 4) if walk else col
            if ch.get("is_cat"):
                draw_cat_frame(frame_img, ch, direction, f, walk)
            else:
                draw_human_frame(frame_img, ch, direction, f, walk)
            if direction == "left":
                frame_img = frame_img.transpose(Image.FLIP_LEFT_RIGHT)
            sheet.alpha_composite(frame_img, (col * FRAME_W, row * FRAME_H))
    return sheet


# ---------------------------------------------------------------------------
# 头像 128x128（64x64 逻辑绘制后最近邻放大 2 倍）
# ---------------------------------------------------------------------------
def make_portrait(ch: dict) -> Image.Image:
    S = 64
    img = Image.new("RGBA", (S, S), (16, 20, 38, 255))
    d = ImageDraw.Draw(img, "RGBA")
    ap = ch["appearance"]
    theme = rgba(ap.get("theme_color", NEON_CYAN))
    hair = rgba(ap.get("hair", rgba("#333333")))
    skin = rgba(ap.get("skin", rgba("#F0D2BC")))
    outfit = rgba(ap.get("outfit", rgba("#223355")))
    accent = rgba(ap.get("accent", NEON_CYAN))
    cid = ch["id"]

    # 背景：斜向色带 + 网格
    for i in range(-S, S, 8):
        d.line([(i, 0), (i + S, S)], fill=shade(theme, -0.72), width=1)
    d_rect(d, (0, 0, S - 1, S - 1), rgba("#101426"), 40)
    for gy in range(0, S, 8):
        for gx in range(0, S, 8):
            d.px = None
    # 角落装饰
    d_rect(d, (2, 2, 6, 3), theme)
    d_rect(d, (2, 2, 3, 6), theme)
    d_rect(d, (S - 7, S - 4, S - 3, S - 3), theme)
    d_rect(d, (S - 4, S - 7, S - 3, S - 3), theme)

    cx = S // 2

    if ch.get("is_cat"):
        # 机械猫头像
        d_ellipse(d, (10, 26, 54, 58), rgba("#232A3B"))
        d_ellipse(d, (14, 30, 50, 56), rgba("#2A3245"))
        # 耳朵
        for ex in (14, 38):
            d.polygon([(ex, 30), (ex + 5, 16), (ex + 12, 28)], fill=(35, 42, 59, 255))
            d.polygon([(ex + 3, 28), (ex + 6, 20), (ex + 10, 27)], fill=(255, 154, 213, 255))
        # 眼睛
        for ex in (22, 36):
            d_ellipse(d, (ex, 36, ex + 8, 44), accent)
            d_ellipse(d, (ex + 2, 37, ex + 6, 42), rgba("#0E2238"))
            d_rect(d, (ex + 2, 37, ex + 3, 38), rgba("#FFFFFF"))
        # 鼻子与胡须
        d.polygon([(30, 46), (34, 46), (32, 49)], fill=(255, 154, 213, 255))
        for wy in (46, 50):
            d.line([(8, wy), (20, wy + 1)], fill=(90, 104, 130, 255))
            d.line([(44, wy + 1), (56, wy)], fill=(90, 104, 130, 255))
        # 额头发光纹
        d.rectangle([29, 30, 35, 32], fill=accent)
        d.point((32, 31), fill=(255, 255, 255, 255))
    else:
        # 肩膀 / 衣服
        d.ellipse((6, 46, 58, 84), fill=outfit)
        d.rectangle([16, 52, 48, 63], fill=outfit)
        d.rectangle([16, 52, 20, 63], fill=shade(outfit, 0.2))
        # 脖子
        d.rectangle([27, 44, 37, 53], fill=shade(skin, -0.15))
        # 衣领细节
        if cid == "zero":
            d.rectangle([30, 52, 34, 63], fill=accent)
            d.rectangle([20, 50, 24, 60], fill=accent)
            d.rectangle([40, 50, 44, 60], fill=accent)
        elif cid == "rain":
            d.rectangle([28, 52, 36, 63], fill=rgba("#FF9AD5"))
            d.rectangle([12, 50, 22, 63], fill=shade(outfit, 0.12))
        elif cid == "chen":
            d.polygon([(24, 50), (32, 58), (40, 50), (40, 54), (32, 63), (24, 54)], fill=rgba("#E8EEF8"))
            d.rectangle([31, 56, 33, 63], fill=accent)
        elif cid == "summer":
            d.rectangle([20, 52, 44, 63], fill=rgba("#F2E3C6"))
            d.rectangle([20, 52, 44, 54], fill=rgba("#FFD9A0"))
        elif cid == "echo":
            d.rectangle([18, 52, 46, 55], fill=accent)
            d.line([(22, 54), (44, 63)], fill=rgba("#8A6A3A"), width=2)
        elif cid == "m07":
            d.rectangle([10, 48, 54, 63], fill=rgba("#DCE5F0"))
            d.rectangle([24, 54, 40, 60], fill=rgba("#1E2A3D"))
            d.rectangle([27, 56, 30, 58], fill=accent)
            d.point((36, 57), fill=(255, 79, 163, 255))
            d.rectangle([10, 48, 14, 63], fill=rgba("#F4F8FF"))
            d.rectangle([50, 48, 54, 63], fill=rgba("#A9B7CC"))

        # 头部
        face = skin
        if cid == "m07":
            # 机器人头部：圆角矩形 + 屏幕脸
            d.rounded_rectangle([16, 12, 48, 48], radius=8, fill=(220, 229, 240, 255))
            d.rounded_rectangle([18, 12, 30, 20], radius=4, fill=(244, 248, 255, 255))
            d.rounded_rectangle([20, 20, 44, 42], radius=4, fill=(22, 32, 46, 255))
            d.rounded_rectangle([22, 22, 42, 40], radius=3, fill=(36, 50, 71, 255))
            d.rectangle([25, 28, 29, 33], fill=accent)
            d.rectangle([35, 28, 39, 33], fill=accent)
            d.rectangle([26, 29, 27, 30], fill=(255, 255, 255, 255))
            d.rectangle([36, 29, 37, 30], fill=(255, 255, 255, 255))
            d.rectangle([29, 36, 35, 37], fill=accent)
            # 天线
            d.rectangle([31, 5, 33, 12], fill=rgba("#A9B7CC"))
            d.ellipse([29, 2, 35, 8], fill=accent)
            d.point((31, 4), fill=(255, 255, 255, 255))
        else:
            d.rounded_rectangle([18, 14, 46, 48], radius=7, fill=face)
            d.rectangle([18, 16, 20, 46], fill=shade(skin, 0.22))
            d.rectangle([44, 18, 46, 46], fill=shade(skin, -0.14))
            # 眼睛
            eye_col = (27, 34, 54, 255)
            for ex in (24, 36):
                d.rectangle([ex, 30, ex + 5, 35], fill=eye_col)
                d.rectangle([ex + 1, 30, ex + 2, 32], fill=(255, 255, 255, 255))
                d.point((ex + 4, 34), fill=shade(theme, 0.2))
            # 眉毛
            d.rectangle([23, 27, 29, 28], fill=shade(hair, -0.25))
            d.rectangle([35, 27, 41, 28], fill=shade(hair, -0.25))
            # 腮红
            if cid in ("rain", "summer"):
                d.rectangle([21, 38, 25, 39], fill=(255, 155, 184, 255))
                d.rectangle([39, 38, 43, 39], fill=(255, 155, 184, 255))
            # 嘴
            d.rectangle([30, 40, 34, 41], fill=shade(skin, -0.45))
            if cid in ("rain", "summer"):
                d.point((30, 39), fill=shade(skin, -0.45))
                d.point((34, 39), fill=shade(skin, -0.45))

            # 头发
            style = ap.get("hair_style", "short")
            if style == "short":
                d.rounded_rectangle([16, 9, 48, 26], radius=7, fill=hair)
                d.rectangle([16, 24, 22, 36], fill=hair)
                d.rectangle([42, 24, 48, 34], fill=hair)
                d.rectangle([20, 10, 38, 13], fill=shade(hair, 0.3))
                if cid == "zero":
                    d.polygon([(20, 22), (28, 16), (34, 22), (40, 17), (46, 24), (40, 26), (28, 25), (22, 27)], fill=hair)
                    d.polygon([(24, 20), (28, 17), (32, 21)], fill=shade(hair, 0.25))
                else:
                    d.polygon([(18, 24), (26, 20), (34, 24), (42, 20), (46, 25), (40, 27), (28, 25), (20, 28)], fill=hair)
                    d.rectangle([22, 12, 36, 14], fill=shade(hair, 0.2))
            elif style == "long":
                d.rounded_rectangle([14, 8, 50, 28], radius=8, fill=hair)
                d.rounded_rectangle([10, 22, 22, 60], radius=5, fill=hair)
                d.rounded_rectangle([42, 22, 54, 60], radius=5, fill=hair)
                d.rectangle([12, 30, 15, 56], fill=shade(hair, 0.22))
                d.rectangle([49, 30, 52, 56], fill=shade(hair, -0.2))
                d.polygon([(16, 26), (24, 21), (30, 26), (38, 20), (48, 26), (42, 30), (30, 27), (20, 31)], fill=hair)
                d.rectangle([20, 10, 36, 13], fill=shade(hair, 0.35))
                d.point((22, 11), fill=(255, 255, 255, 255))
            elif style == "spiky":
                d.rounded_rectangle([16, 11, 48, 26], radius=6, fill=hair)
                for sx, h in ((16, 8), (24, 11), (33, 12), (42, 9)):
                    d.polygon([(sx, 16), (sx + 5, 16 - h), (sx + 9, 16)], fill=hair)
                    d.polygon([(sx + 2, 14), (sx + 5, 16 - h + 2), (sx + 6, 14)], fill=NEON_PURPLE)
                d.rectangle([16, 24, 23, 36], fill=hair)
                d.rectangle([41, 24, 48, 34], fill=hair)
                d.polygon([(18, 24), (26, 20), (34, 24), (42, 20), (46, 25), (38, 27), (28, 25), (20, 28)], fill=rgba("#7B5CE0"))
                d.polygon([(26, 21), (33, 22), (29, 26)], fill=NEON_PURPLE)
            elif style == "bun":
                d.ellipse([24, 2, 40, 16], fill=hair)
                d.rectangle([27, 5, 32, 8], fill=shade(hair, 0.3))
                d.rounded_rectangle([16, 11, 48, 26], radius=7, fill=hair)
                d.rectangle([16, 24, 22, 34], fill=hair)
                d.rectangle([42, 24, 48, 34], fill=hair)
                d.polygon([(18, 24), (26, 20), (34, 24), (42, 20), (46, 25), (40, 27), (28, 25), (20, 28)], fill=hair)
                d.rectangle([20, 12, 36, 14], fill=shade(hair, 0.28))
                d.rectangle([44, 22, 48, 25], fill=rgba("#FFB86B"))

            # 配饰
            acc = ap.get("accessory", "")
            if acc == "headphones":
                d.rectangle([12, 26, 18, 42], fill=(47, 107, 255, 255))
                d.rectangle([46, 26, 52, 42], fill=(47, 107, 255, 255))
                d.rectangle([14, 30, 16, 38], fill=accent)
                d.rectangle([48, 30, 50, 38], fill=accent)
                d.rectangle([18, 6, 46, 10], fill=(47, 107, 255, 255))
            elif acc == "glasses":
                for ex in (21, 34):
                    d.rectangle([ex, 27, ex + 9, 28], fill=(16, 19, 31, 255))
                    d.rectangle([ex, 36, ex + 9, 37], fill=(16, 19, 31, 255))
                    d.rectangle([ex, 27, ex + 1, 37], fill=(16, 19, 31, 255))
                    d.rectangle([ex + 8, 27, ex + 9, 37], fill=(16, 19, 31, 255))
                    d.rectangle([ex + 2, 29, ex + 6, 30], fill=(255, 209, 102, 255))
                d.rectangle([30, 31, 34, 32], fill=(16, 19, 31, 255))

    return img.resize((128, 128), Image.NEAREST)


PLAYER_CHARACTER = {
    "id": "player", "name": "旅行者", "english_name": "Traveler", "age": 20, "occupation": "新来的访客",
    "appearance": {"sprite": "player", "theme_color": "#FFD166", "hair": "#3A2E52", "hair_style": "short",
                   "outfit": "#2E3A6E", "accent": "#FFD166", "accessory": "scarf", "skin": "#F2D3BC"},
    "traits": ["好奇"], "likes": [], "dislikes": [], "goals": [],
    "speech": {"style": "友好", "max_characters": 100, "greeting": "你好"},
}


def traveler_step(direction: str, frame: int, sprint: bool) -> Image.Image:
    """八帧步态，共用旅行者的发型、配色与脚底锚点。"""
    image = new_rgba((FRAME_W, FRAME_H))
    d = ImageDraw.Draw(image, "RGBA")
    ap = PLAYER_CHARACTER["appearance"]
    skin, coat, scarf = ap["skin"], ap["outfit"], ap["accent"]
    profile = direction in ("right", "left")
    back = direction == "up"
    phase = frame * math.tau / 8
    swing = math.cos(phase)
    bounce = ([1, 0, 1, 2] if sprint else [0, 0, 1, 1])[frame % 4]
    hip = 34 - bounce
    neck = hip - 13
    lean = (2 if sprint else 1) if profile else 0
    cx = 16 + lean
    draw_shadow(d)
    # 侧身步态：落地、支撑、蹬地、回收。两脚相隔半周期。
    feet = ([(6, 0), (2, 0), (-3, 0), (-7, 3), (-8, 6), (-5, 7), (0, 5), (5, 3)]
            if sprint else [(5, 0), (2, 0), (-1, 0), (-4, 0), (-5, 1), (-2, 3), (1, 3), (4, 2)])
    for side in (-1, 1):
        dx, lift = feet[(frame + (4 if side < 0 else 0)) % 8]
        ankle = 43 - lift
        x = 16 + dx if profile else 16 + 3 * side
        start = 16 if profile else x
        knee = round((x + start) / 2) + (1 + lift // 2 if profile else 0)
        points = [(start, hip), (knee, hip + 4), (x, ankle - 1)]
        d_line(d, points, _dark(coat, .52 if side < 0 else .27), 4)
        d_line(d, points, _light(coat, .05), 1)
        d_rect(d, (x - 2, ankle - 1, x + 2 + int(profile), ankle + 2), "#171B32")
        d_rect(d, (x - 1, ankle, x + 2, ankle), "#525D82")
    def running_arm(near: bool) -> None:
        # 侧跑时收肘，远侧手臂由躯干遮挡，避免两只手在胸前重叠。
        a = -swing if near else swing
        sx = cx - 2 if near else cx + 3
        ex = sx - 2 + round(3 * a)
        hx = ex + 4 + round(a)
        hy = neck + 7 - round(2 * a)
        points = [(sx, neck + 3), (ex, neck + 8), (hx, hy)]
        d_line(d, points, _dark(coat, .35), 4)
        d_line(d, points, _light(coat, .2) if near else coat, 3)
        d_rect(d, (hx - 1, hy, hx + 1, hy + 2), skin if near else _dark(skin, .2))

    if profile and sprint:
        running_arm(False)
    # 斜肩、外套与反向摆臂。
    for y in range(14):
        x = cx - round(lean * y / 13)
        d_rect(d, (x - 6, neck + y, x + 5, neck + y), coat)
        d_px(d, x - 6, neck + y, _light(coat, .27))
        d_px(d, x + 5, neck + y, _dark(coat, .32))
    d_rect(d, (10, hip, 21, hip + 1), _dark(coat, .36))
    if profile and sprint:
        running_arm(True)
    else:
        for side in (-1, 1):
            a = -side * swing
            if profile:
                sx = cx - 2 if side == 1 else cx + 3
                ex = sx + round(a * 4) - 1
                hx = ex + 2 + round(a * 2)
                hy = neck + 11 - round(2 * a)
            else:
                sx = cx + side * 7
                ex = sx + side
                hx = ex - side * (3 if sprint else 1)
                hy = neck + (8 if sprint else 11) + round(a * (4 if sprint else 2))
            d_line(d, [(sx, neck + 3), (ex, neck + 8), (hx, hy)], _light(coat, .14), 3)
            d_rect(d, (hx - 1, hy, hx + 1, hy + 2), skin)
    # 围巾尾巴随落脚稍慢一拍。
    if profile:
        end = 2 if sprint else 5
        wave = [0, 1, 2, 1, 0, -1, -2, -1][frame]
        tail = [(cx - 5, neck + 1), (8, neck + 3), (end, neck + (2 if sprint else 7) + wave)]
        d_line(d, tail, "#CE783C", 4)
        d_line(d, tail, scarf, 2)
    else:
        x = cx + 4 + round(1.5 * swing)
        d_line(d, [(cx + 3, neck + 1), (x, neck + 9)], scarf, 3)
    d_rect(d, (cx - 6, neck, cx + 5, neck + 3), scarf)
    d_rect(d, (cx - 6, neck + 1, cx + 5, neck + 2), "#FFE9A8")
    top = neck - 13
    if back:
        d_rect(d, (cx - 7, top + 2, cx + 6, neck - 1), ap["hair"])
        _draw_hair_top(d, PLAYER_CHARACTER, cx - 7, cx + 6, top, "up")
    else:
        d_rect(d, (cx - 6, top + 3, cx + 5, neck - 1), skin)
        _draw_hair_front(d, PLAYER_CHARACTER, cx - 7, cx + 6, top, neck, "right" if profile else "down")
        for eye in ([2] if profile else [-3, 2]):
            _draw_eye(d, cx + eye, top + 8, "#1B2236", False, "player")
        if profile:
            d_rect(d, (cx - 6, top + 5, cx - 3, top + 10), ap["hair"])
            d_rect(d, (cx - 3, top + 9, cx - 2, top + 10), skin)
    return image.transpose(Image.FLIP_LEFT_RIGHT) if direction == "left" else image


def make_traveler_motion() -> None:
    sheet = new_rgba((16 * FRAME_W, 4 * FRAME_H))
    for row, direction in enumerate(DIRS):
        for col in range(16):
            frame = traveler_step(direction, col % 8, col >= 8)
            sheet.alpha_composite(frame, (col * FRAME_W, row * FRAME_H))
    sheet.save(OUT_CHARS / "player_motion.png")


def main():
    OUT_CHARS.mkdir(parents=True, exist_ok=True)
    OUT_PORTRAITS.mkdir(parents=True, exist_ok=True)
    for ch in load_characters():
        sheet = make_character_sheet(ch)
        sheet.save(OUT_CHARS / f"{ch['id']}.png")
        portrait = make_portrait(ch)
        portrait.save(OUT_PORTRAITS / f"{ch['id']}.png")
        print("character", ch["id"], sheet.size, portrait.size)
    # 玩家角色（独立的旅行者造型）
    make_traveler_motion()
    psheet = make_character_sheet(PLAYER_CHARACTER)
    psheet.save(OUT_CHARS / "player.png")
    make_portrait(PLAYER_CHARACTER).save(OUT_PORTRAITS / "player.png")
    print("character player", psheet.size)


if __name__ == "__main__":
    main()
