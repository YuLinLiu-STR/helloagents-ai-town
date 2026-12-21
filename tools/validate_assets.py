"""校验 Godot 项目引用的资源是否齐全、尺寸是否符合规范。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "helloagents-ai-town"
ASSETS = GAME / "assets"

REQUIRED = {
    "characters": (["zero", "rain", "chen", "summer", "m07", "echo", "pixel", "player", "player_motion"], (320, 192)),
    "portraits": (["zero", "rain", "chen", "summer", "m07", "echo", "pixel", "player"], (128, 128)),
    "tilesets": (["town_bg", "town_glow", "office_bg", "office_glow", "cafe_bg", "cafe_glow", "apartment_bg",
                  "apartment_glow", "bar_bg", "bar_glow"], None),
    "effects": (["light_radial", "rain_drop", "spark"], None),
    "ui": (["title_sky", "title_far", "title_near", "icon"], None),
    "fonts": (["zpix"], None),
    "audio/bgm": (["bgm_town", "bgm_indoor", "bgm_cafe", "bgm_bar"], None),
    "audio/ambient": (["ambient_street", "ambient_office", "ambient_cafe", "ambient_room", "ambient_bar"], None),
    "audio/sfx": (["sfx_click", "sfx_open", "sfx_close", "sfx_talk", "sfx_coin", "sfx_error", "sfx_step", "sfx_breath"], None),
}
EXPECTED_SIZES = {
    "player_motion": (512, 192),
    "town_bg": (2048, 1536), "town_glow": (2048, 1536),
    "office_bg": (960, 640), "cafe_bg": (832, 576), "apartment_bg": (640, 448), "bar_bg": (832, 576),
}


def main() -> int:
    errors = []
    checked = 0
    for folder, (names, size) in REQUIRED.items():
        for name in names:
            if folder == "fonts":
                p = ASSETS / folder / f"{name}.ttf"
            elif folder.startswith("audio"):
                p = ASSETS / folder / f"{name}.wav"
            else:
                p = ASSETS / folder / f"{name}.png"
            if not p.exists() or p.stat().st_size == 0:
                errors.append(f"缺失资源: {p.relative_to(ROOT)}")
                continue
            checked += 1
            if p.suffix == ".png":
                with Image.open(p) as im:
                    if name not in EXPECTED_SIZES and size and im.size != size:
                        errors.append(f"尺寸不符: {p.name} {im.size} != {size}")
                    if name in EXPECTED_SIZES and im.size != EXPECTED_SIZES[name]:
                        errors.append(f"尺寸不符: {p.name} {im.size} != {EXPECTED_SIZES[name]}")
    # 布局中引用的场景图片
    layout = json.loads((GAME / "data" / "town_layout.json").read_text(encoding="utf-8"))
    for sid, sc in layout["scenes"].items():
        img = GAME / sc["image"]
        if not img.exists():
            errors.append(f"场景 {sid} 引用的图片不存在: {sc['image']}")
    # 脚本中引用的 res:// 资源
    import re
    refs = set()
    for gd in GAME.rglob("*.gd"):
        text = gd.read_text(encoding="utf-8")
        for m in re.findall(r'res://[A-Za-z0-9_./\-]+', text):
            if "%" in m or m.endswith("/"):
                continue
            refs.add(m)
    for ref in sorted(refs):
        if ref.endswith(".gd") or ref.endswith(".tscn"):
            continue
        p = GAME / ref.replace("res://", "")
        if not p.exists() and not (GAME / (ref.replace("res://", "") + ".import")).exists():
            # 动态拼接的路径跳过
            if any(x in ref for x in ("portraits/", "characters/", "tilesets/")):
                continue
            errors.append(f"脚本引用缺失: {ref}")
    print(f"validate_assets: checked {checked} files, {len(errors)} errors")
    for e in errors:
        print("  ERROR:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
