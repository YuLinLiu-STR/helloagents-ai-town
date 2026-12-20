"""NEON TOWN 调色板与像素绘制辅助函数。"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFilter

# 设计规范配色
BG = "#101426"
PANEL = "#171D34"
DARK_PURPLE = "#17132D"
BUILDING_DARK = "#243457"
BUILDING_LIGHT = "#45587B"
NEON_CYAN = "#00F5FF"
NEON_PINK = "#FF4FA3"
NEON_PURPLE = "#A66CFF"
NEON_GREEN = "#65F7AD"
WARM_YELLOW = "#FFD166"
TEXT_PRIMARY = "#E4ECFF"
TEXT_SECONDARY = "#91A2C6"
DANGER = "#FF647C"
ORANGE = "#FFB86B"


def rgb(color) -> tuple[int, int, int]:
    if isinstance(color, tuple):
        return color[:3]
    c = color.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def rgba(color, alpha: int = 255) -> tuple[int, int, int, int]:
    r, g, b = rgb(color)
    return r, g, b, alpha


def mix(c1, c2, t: float) -> tuple[int, int, int]:
    a, b = rgb(c1), rgb(c2)
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def shade(color, amount: float) -> tuple[int, int, int]:
    """amount > 0 提亮，< 0 压暗。"""
    if amount >= 0:
        return mix(color, (255, 255, 255), amount)
    return mix(color, (8, 10, 22), -amount)


def new_rgba(size, color=(0, 0, 0, 0)) -> Image.Image:
    return Image.new("RGBA", size, color)


def d_rect(d: ImageDraw.ImageDraw, box, color, alpha: int = 255):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    d.rectangle([x0, y0, x1, y1], fill=rgba(color, alpha))


def d_px(d: ImageDraw.ImageDraw, x, y, color, alpha: int = 255):
    d.point((int(x), int(y)), fill=rgba(color, alpha))


def d_line(d: ImageDraw.ImageDraw, pts, color, width: int = 1, alpha: int = 255):
    d.line([(int(round(px)), int(round(py))) for px, py in pts], fill=rgba(color, alpha), width=width)


def d_ellipse(d: ImageDraw.ImageDraw, box, color, alpha: int = 255):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    d.ellipse([x0, y0, x1, y1], fill=rgba(color, alpha))


def d_poly(d: ImageDraw.ImageDraw, pts, color, alpha: int = 255):
    d.polygon([(int(round(px)), int(round(py))) for px, py in pts], fill=rgba(color, alpha))


def add_glow(base: Image.Image, draw_fn, blur: float = 5.0, gain: float = 1.0) -> Image.Image:
    """在 base 上叠加一层发光：draw_fn(glow_img, glow_draw) 在独立透明层绘制后模糊、提亮、叠加。"""
    glow = new_rgba(base.size)
    gd = ImageDraw.Draw(glow, "RGBA")
    draw_fn(glow, gd)
    blurred = glow.filter(ImageFilter.GaussianBlur(blur))
    if gain != 1.0:
        r, g, b, a = blurred.split()
        a = a.point(lambda v: min(255, int(v * gain)))
        blurred = Image.merge("RGBA", (r, g, b, a))
    out = base.copy()
    out.alpha_composite(blurred)
    out.alpha_composite(glow)
    return out


def glow_layer(size, draw_fn, blur: float = 4.0, gain: float = 1.3) -> Image.Image:
    """生成独立的发光图层（用于客户端叠加）。"""
    layer = new_rgba(size)
    ld = ImageDraw.Draw(layer, "RGBA")
    draw_fn(layer, ld)
    blurred = layer.filter(ImageFilter.GaussianBlur(blur))
    if gain != 1.0:
        r, g, b, a = blurred.split()
        a = a.point(lambda v: min(255, int(v * gain)))
        blurred = Image.merge("RGBA", (r, g, b, a))
    out = new_rgba(size)
    out.alpha_composite(blurred)
    out.alpha_composite(layer)
    return out


def light_pool(layer, cx: float, cy: float, radius: float, color, alpha: int = 70):
    """在发光层上画一个柔和的椭圆光池（layer 可以是 Image 或 ImageDraw）。"""
    if not isinstance(layer, Image.Image):
        layer = layer._image
    tmp = new_rgba(layer.size)
    td = ImageDraw.Draw(tmp, "RGBA")
    for i in range(5, 0, -1):
        r = radius * i / 5
        td.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62], fill=rgba(color, int(alpha * (0.24 + 0.12 * (5 - i)))))
    tmp = tmp.filter(ImageFilter.GaussianBlur(max(2.0, radius / 7)))
    layer.alpha_composite(tmp)


# ---------------------------------------------------------------------------
# 5x7 像素字体（大写字母 + 数字 + 符号）
# ---------------------------------------------------------------------------
FONT_5X7: dict[str, list[str]] = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
}


def text_width(text: str, scale: int = 1, spacing: int = 1) -> int:
    return len(text) * (5 + spacing) * scale - spacing * scale


def draw_text(d: ImageDraw.ImageDraw, x: int, y: int, text: str, color, scale: int = 1, spacing: int = 1,
              alpha: int = 255, shadow=None, align: str = "left"):
    text = text.upper()
    w = text_width(text, scale, spacing)
    if align == "center":
        x = x - w // 2
    elif align == "right":
        x = x - w
    for pass_idx in range(2 if shadow else 1):
        ox = x + (scale if pass_idx == 0 and shadow else 0)
        oy = y + (scale if pass_idx == 0 and shadow else 0)
        col = shadow if (shadow and pass_idx == 0) else color
        cx = ox
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7["?"])
            for gy, row in enumerate(glyph):
                for gx, cell in enumerate(row):
                    if cell == "#":
                        d.rectangle([cx + gx * scale, oy + gy * scale, cx + gx * scale + scale - 1, oy + gy * scale + scale - 1],
                                    fill=rgba(col, alpha))
            cx += (5 + spacing) * scale
    return w


def draw_text_vertical(d: ImageDraw.ImageDraw, x: int, y: int, text: str, color, scale: int = 1, alpha: int = 255):
    cy = y
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7["?"])
        for gy, row in enumerate(glyph):
            for gx, cell in enumerate(row):
                if cell == "#":
                    d.rectangle([x + gx * scale, cy + gy * scale, x + gx * scale + scale - 1, cy + gy * scale + scale - 1],
                                fill=rgba(color, alpha))
        cy += 9 * scale
