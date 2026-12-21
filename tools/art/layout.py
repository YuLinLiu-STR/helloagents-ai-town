"""NEON TOWN 场景布局单一数据源。

后端导航图、美术生成脚本、Godot 客户端碰撞/交互数据全部由本文件派生。
修改布局后运行 `python tools/art/generate_all.py --layout-only` 可重新生成：
  - backend/data/locations/locations.yaml
  - helloagents-ai-town/data/town_layout.json
"""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path

TILE = 32
ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------
# 小镇建筑（像素坐标，2048 x 1536）
# ---------------------------------------------------------------------------
TOWN_W, TOWN_H = 2048, 1536

BUILDINGS = [
    {
        "id": "apartment", "name": "居民公寓", "en": "APARTMENT",
        "rect": (128, 96, 416, 352), "door": (272, 352),
        "available": True, "target_scene": "apartment", "style": "apartment",
        "sign": "公寓", "sign_color": "#FFD166", "accent": "#5B6FA8",
    },
    {
        "id": "ai_lab", "name": "AI研究中心", "en": "AI LAB",
        "rect": (576, 96, 928, 352), "door": (752, 352),
        "available": False, "target_scene": None, "style": "lab",
        "sign": "AI LAB", "sign_color": "#A66CFF", "accent": "#6C5CE7",
    },
    {
        "id": "office", "name": "NEON TECH 科技公司", "en": "NEON TECH",
        "rect": (1184, 64, 1600, 384), "door": (1392, 384),
        "available": True, "target_scene": "office", "style": "office",
        "sign": "NEON TECH", "sign_color": "#00F5FF", "accent": "#2E4A7D",
    },
    {
        "id": "clinic", "name": "赛博诊所", "en": "CLINIC",
        "rect": (128, 544, 384, 768), "door": (256, 768),
        "available": False, "target_scene": None, "style": "clinic",
        "sign": "CLINIC", "sign_color": "#65F7AD", "accent": "#2F6F6A",
    },
    {
        "id": "cafe", "name": "猫咪咖啡厅", "en": "CAT CAFE",
        "rect": (1216, 544, 1600, 768), "door": (1408, 768),
        "available": True, "target_scene": "cafe", "style": "cafe",
        "sign": "CAT CAFE", "sign_color": "#FFD166", "accent": "#B45F4D",
    },
    {
        "id": "store", "name": "便利商店", "en": "24H STORE",
        "rect": (128, 992, 384, 1216), "door": (256, 1216),
        "available": False, "target_scene": None, "style": "store",
        "sign": "24H", "sign_color": "#65F7AD", "accent": "#3B7D5E",
    },
    {
        "id": "bar", "name": "MOON 地下酒吧", "en": "MOON BAR",
        "rect": (608, 992, 992, 1216), "door": (800, 1216),
        "available": True, "target_scene": "bar", "style": "bar",
        "sign": "MOON BAR", "sign_color": "#FF4FA3", "accent": "#4B2E6B",
    },
    {
        "id": "repair", "name": "机械维修店", "en": "REPAIR",
        "rect": (1280, 992, 1600, 1216), "door": (1440, 1216),
        "available": False, "target_scene": None, "style": "repair",
        "sign": "REPAIR", "sign_color": "#FFD166", "accent": "#6B5A3E",
    },
    {
        "id": "metro", "name": "地铁车站", "en": "METRO",
        "rect": (256, 1440, 608, 1536), "door": (432, 1440),
        "available": False, "target_scene": None, "style": "metro",
        "sign": "METRO", "sign_color": "#00F5FF", "accent": "#3A4A6B",
    },
    {
        "id": "oldtown", "name": "旧城区", "en": "OLD TOWN",
        "rect": (1088, 1440, 1760, 1536), "door": (1424, 1440),
        "available": False, "target_scene": None, "style": "oldtown",
        "sign": "OLD TOWN", "sign_color": "#FFB86B", "accent": "#5A4A5E",
    },
]

# 小镇可行走区域（瓦片矩形，含首尾）
TOWN_WALK_TILES = [
    (2, 11, 62, 16),     # 北部商业街
    (16, 16, 32, 24),    # 中央广场
    (2, 24, 62, 30),     # 霓虹主干道
    (2, 38, 62, 39),     # 滨河步道（第三排建筑门前）
    (20, 38, 24, 43),    # 运河桥（西）
    (44, 38, 48, 43),    # 运河桥（东）
    (2, 43, 62, 44),     # 南街
    (1, 11, 3, 44),      # 西侧巷道
    (60, 11, 62, 44),    # 东侧巷道
]

TOWN_TREES = [(120, 470), (470, 470), (930, 470), (1110, 470), (1700, 470), (1880, 470),
                                  (90, 900), (520, 900), (860, 900), (1150, 900), (1640, 900), (1880, 900),
                                  (110, 1290), (1050, 1290), (1620, 1290), (1880, 1290)]
TOWN_LAMPS = [(180, 512), (520, 512), (980, 512), (1700, 512), (420, 928), (900, 928), (1200, 928), (1680, 928),
                 (300, 1280), (1100, 1280), (1650, 1280)]
TOWN_PLANTERS = [(180, 380), (460, 380), (1050, 380), (1680, 380), (1880, 700), (70, 700), (760, 1420), (1700, 1420)]
TOWN_FLOWERBEDS = ((560, 560), (980, 560), (560, 760), (980, 760))

# 小镇额外碰撞体（阻挡玩家但不阻挡可行走区域判定的装饰物）
TOWN_BLOCKERS = [
    (742, 650, 826, 696),    # 广场喷泉
    (754, 644, 814, 706),
    (676, 712, 732, 748),    # 长椅 1
    (840, 712, 896, 748),    # 长椅 2
    # 只围住道具落地的部分，保留树冠和灯罩下面的通道。
    *((x - 10, y - 6, x + 10, y + 3) for x, y in TOWN_TREES),
    *((x - 7, y - 16, x + 7, y - 10) for x, y in TOWN_LAMPS),
    *((x - 18, y - 12, x + 18, y + 4) for x, y in TOWN_PLANTERS),
    *((x, y, x + 40, y + 28) for x, y in TOWN_FLOWERBEDS),
    *((x, 755, x + 14, 768) for x in (630, 920)),
    *((x, y - 20, x + 30, y) for x, y in [(1620, 500), (340, 940), (980, 1240)]),
    *((x - 3, y - 6, x + 3, y) for x, y in [(532, 900), (1020, 900), (1030, 500),
                                             (560, 452), (1330, 470), (840, 900), (1300, 1240)]),
]

# 小镇地点（像素坐标）
TOWN_SPOTS = [
    # 建筑门前
    ("apartment_front", "公寓门口", 272, 404, ["door"]),
    ("ai_lab_front", "AI研究中心门口", 752, 404, ["door"]),
    ("office_front", "NEON TECH 门口", 1392, 436, ["door"]),
    ("clinic_front", "诊所门口", 256, 812, ["door"]),
    ("cafe_front", "猫咪咖啡厅门口", 1408, 812, ["door"]),
    ("store_front", "便利商店门口", 256, 1256, ["door"]),
    ("bar_front", "MOON 酒吧门口", 800, 1256, ["door"]),
    ("repair_front", "维修店门口", 1440, 1256, ["door"]),
    ("metro_front", "地铁站门口", 432, 1412, ["door"]),
    ("oldtown_front", "旧城区入口", 1424, 1412, ["door"]),
    # 广场与街道
    ("plaza_center", "中央广场", 784, 772, ["social", "wander"]),
    ("plaza_bench_01", "广场长椅", 704, 772, ["sit", "wander", "social"]),
    ("plaza_bench_02", "广场长椅", 868, 772, ["sit", "wander", "social"]),
    ("north_street_01", "北部商业街", 600, 452, ["wander"]),
    ("north_street_02", "北部商业街", 1100, 452, ["wander"]),
    ("main_street_01", "霓虹主干道", 1010, 860, ["wander"]),
    ("main_street_02", "霓虹主干道", 500, 860, ["wander"]),
    ("boardwalk_01", "滨河步道", 500, 1248, ["wander"]),
    ("boardwalk_02", "滨河步道", 1040, 1248, ["wander"]),
    ("canal_bridge_01", "运河桥", 704, 1320, ["wander"]),
    ("canal_bridge_02", "运河桥", 1472, 1320, ["wander"]),
    ("oldtown_plaza", "旧城区广场", 1300, 1412, ["wander"]),
]

# ---------------------------------------------------------------------------
# 室内场景
# ---------------------------------------------------------------------------
INTERIORS = {
    "office": {
        "name": "NEON TECH 科技公司",
        "en": "NEON TECH OFFICE",
        "size": (960, 640),
        "wall_h": 112,
        "image": "assets/tilesets/office_bg.png",
        "walk": [(32, 120, 928, 632)],
        "blockers": [
            (48, 124, 176, 232),     # 服务器机柜
            (620, 150, 900, 270),    # 全息会议桌
            (64, 340, 240, 412),     # 工位 zero
            (280, 340, 456, 412),    # 工位 rain
            (496, 340, 672, 412),    # 工位 chen
            (712, 340, 888, 412),    # 工位 research
            (700, 500, 900, 560),    # 沙发
            (600, 480, 660, 548),    # 咖啡机
            (552, 486, 592, 540),    # 饮水机
            (640, 596, 720, 624),    # 公告板
            (100, 598, 180, 624),    # 白板架
            (400, 590, 436, 624),    # 考勤机
        ],
        "spots": [
            ("office_exit", "公司大门", 480, 600, ["door", "exit"]),
            ("server_rack", "服务器机柜", 112, 268, ["work", "inspect"]),
            ("meeting_01", "会议桌 · 左", 664, 306, ["meeting", "sit"]),
            ("meeting_02", "会议桌 · 中", 760, 306, ["meeting", "sit"]),
            ("meeting_03", "会议桌 · 右", 856, 306, ["meeting", "sit"]),
            ("desk_zero", "03号工位 · 林零", 152, 448, ["work", "sit"]),
            ("desk_rain", "05号工位 · 小雨", 368, 448, ["work", "sit"]),
            ("desk_chen", "01号工位 · 陈默", 584, 448, ["work", "sit"]),
            ("desk_research", "07号工位 · AI研究", 800, 448, ["work", "sit"]),
            ("sofa_office_01", "休息区沙发 · 左", 744, 590, ["rest", "sit"]),
            ("sofa_office_02", "休息区沙发 · 右", 858, 590, ["rest", "sit"]),
            ("coffee_machine_01", "咖啡机", 630, 580, ["coffee"]),
            ("water_cooler", "饮水机", 572, 572, ["drink", "social"]),
            ("whiteboard", "白板", 90, 500, ["discuss", "inspect"]),
            ("bulletin_board", "公告板", 680, 580, ["inspect"]),
            ("attendance", "考勤机", 418, 580, ["inspect"]),
            ("office_center", "办公室过道", 480, 500, ["wander"]),
        ],
    },
    "cafe": {
        "name": "猫咪咖啡厅",
        "en": "CAT CAFE",
        "size": (832, 576),
        "wall_h": 96,
        "image": "assets/tilesets/cafe_bg.png",
        "walk": [(32, 104, 800, 560)],
        "blockers": [
            (64, 200, 320, 262),     # 吧台
            (420, 180, 500, 260),    # 桌 1
            (600, 180, 680, 260),    # 桌 2
            (420, 360, 500, 440),    # 桌 3
            (600, 360, 680, 440),    # 桌 4
            (716, 470, 788, 540),    # 猫窝
            (690, 108, 760, 150),    # 窗边置物架
        ],
        "spots": [
            ("cafe_exit", "咖啡厅大门", 416, 540, ["door", "exit"]),
            ("summer_work", "吧台后 · 夏葵的位置", 192, 176, ["work", "barista"]),
            ("counter_01", "吧台前", 192, 294, ["coffee", "social"]),
            ("coffee_pickup", "取餐处", 352, 286, ["coffee"]),
            ("table_cafe_01", "窗边座位 1", 460, 292, ["eat", "sit"]),
            ("table_cafe_02", "窗边座位 2", 640, 292, ["eat", "sit"]),
            ("table_cafe_03", "大厅座位 3", 460, 472, ["eat", "sit"]),
            ("table_cafe_04", "大厅座位 4", 640, 472, ["eat", "sit"]),
            ("cat_bed", "猫窝旁", 752, 452, ["cat", "rest"]),
            ("cafe_window", "落地窗边", 722, 220, ["wander", "sit"]),
        ],
    },
    "apartment": {
        "name": "玩家公寓",
        "en": "APARTMENT 302",
        "size": (640, 448),
        "wall_h": 80,
        "image": "assets/tilesets/apartment_bg.png",
        "walk": [(32, 88, 608, 432)],
        "blockers": [
            (40, 110, 176, 240),     # 床
            (480, 110, 600, 196),    # 书桌
            (300, 116, 424, 196),    # 沙发
            (40, 320, 200, 380),     # 厨房台面
        ],
        "spots": [
            ("apartment_exit", "公寓门口", 320, 420, ["door", "exit"]),
            ("sleep_apartment", "床边", 108, 268, ["sleep", "rest"]),
            ("sleep_zero", "林零的房间", 108, 268, ["sleep", "home"]),
            ("sleep_rain", "小雨的房间", 156, 296, ["sleep", "home"]),
            ("sleep_chen", "陈默的房间", 84, 300, ["sleep", "home"]),
            ("sleep_summer", "夏葵的房间", 214, 288, ["sleep", "home"]),
            ("sleep_m07", "M-07 的充电位", 258, 250, ["sleep", "home"]),
            ("sleep_echo", "Echo 的房间", 452, 250, ["sleep", "home"]),
            ("desk_apartment", "书桌", 540, 224, ["read", "work", "sit"]),
            ("sofa_apartment", "沙发", 362, 224, ["rest", "sit"]),
            ("kitchen", "厨房", 120, 406, ["eat", "coffee"]),
            ("apartment_window", "窗边", 250, 130, ["wander"]),
        ],
    },
    "bar": {
        "name": "MOON 地下酒吧",
        "en": "MOON UNDERGROUND BAR",
        "size": (832, 576),
        "wall_h": 96,
        "image": "assets/tilesets/bar_bg.png",
        "walk": [(32, 104, 800, 560)],
        "blockers": [
            (500, 100, 800, 200),    # 舞台
            (64, 200, 320, 262),     # 吧台
            (380, 340, 460, 420),    # 桌 1
            (580, 360, 660, 440),    # 桌 2
            (60, 400, 140, 480),     # 音响
        ],
        "spots": [
            ("bar_exit", "酒吧门口", 416, 544, ["door", "exit"]),
            ("stage_01", "舞台中央", 650, 238, ["music", "work"]),
            ("bar_counter", "吧台前", 192, 294, ["coffee", "drink", "social"]),
            ("bartender_work", "吧台后", 192, 176, ["work"]),
            ("table_bar_01", "卡座 1", 420, 452, ["eat", "sit"]),
            ("table_bar_02", "卡座 2", 620, 472, ["eat", "sit"]),
            ("bar_center", "舞池", 470, 290, ["wander", "social"]),
        ],
    },
}

# 门：场景内出口与小镇入口对应
DOORS = {
    "town": [
        {"id": "door_apartment", "name": "居民公寓", "target_scene": "apartment",
         "target_spot": "apartment_exit", "pos": (272, 352), "rect": (240, 330, 304, 360), "available": True},
        {"id": "door_office", "name": "NEON TECH", "target_scene": "office",
         "target_spot": "office_exit", "pos": (1392, 384), "rect": (1360, 360, 1424, 392), "available": True},
        {"id": "door_cafe", "name": "猫咪咖啡厅", "target_scene": "cafe",
         "target_spot": "cafe_exit", "pos": (1408, 768), "rect": (1376, 744, 1440, 776), "available": True},
        {"id": "door_bar", "name": "MOON 酒吧", "target_scene": "bar",
         "target_spot": "bar_exit", "pos": (800, 1216), "rect": (768, 1192, 832, 1224), "available": True},
        {"id": "door_ai_lab", "name": "AI研究中心", "target_scene": None, "target_spot": None,
         "pos": (752, 352), "rect": (720, 328, 784, 360), "available": False},
        {"id": "door_clinic", "name": "赛博诊所", "target_scene": None, "target_spot": None,
         "pos": (256, 768), "rect": (224, 744, 288, 776), "available": False},
        {"id": "door_store", "name": "便利商店", "target_scene": None, "target_spot": None,
         "pos": (256, 1216), "rect": (224, 1192, 288, 1224), "available": False},
        {"id": "door_repair", "name": "机械维修店", "target_scene": None, "target_spot": None,
         "pos": (1440, 1216), "rect": (1408, 1192, 1472, 1224), "available": False},
        {"id": "door_metro", "name": "地铁车站", "target_scene": None, "target_spot": None,
         "pos": (432, 1440), "rect": (400, 1416, 464, 1444), "available": False},
    ],
    "office": [
        {"id": "exit_office", "name": "离开公司", "target_scene": "town",
         "target_spot": "office_front", "pos": (480, 632), "rect": (440, 600, 520, 640), "available": True},
    ],
    "cafe": [
        {"id": "exit_cafe", "name": "离开咖啡厅", "target_scene": "town",
         "target_spot": "cafe_front", "pos": (416, 576), "rect": (376, 540, 456, 576), "available": True},
    ],
    "apartment": [
        {"id": "exit_apartment", "name": "离开公寓", "target_scene": "town",
         "target_spot": "apartment_front", "pos": (320, 448), "rect": (280, 412, 360, 448), "available": True},
    ],
    "bar": [
        {"id": "exit_bar", "name": "离开酒吧", "target_scene": "town",
         "target_spot": "bar_front", "pos": (416, 576), "rect": (376, 540, 456, 576), "available": True},
    ],
}

SCENE_NAMES = {
    "town": "霓虹小镇 · 主街",
    "office": "NEON TECH 科技公司",
    "cafe": "猫咪咖啡厅",
    "apartment": "玩家公寓 302",
    "bar": "MOON 地下酒吧",
}

SPAWN_POINTS = {
    "town": (784, 836),
    "office": (480, 596),
    "cafe": (416, 532),
    "apartment": (320, 412),
    "bar": (416, 536),
}

# 场景环境（供客户端/后端使用）
SCENE_ENV = {
    "town": {"indoor": False, "music": "bgm_town", "ambient": "ambient_street"},
    "office": {"indoor": True, "music": "bgm_indoor", "ambient": "ambient_office"},
    "cafe": {"indoor": True, "music": "bgm_cafe", "ambient": "ambient_cafe"},
    "apartment": {"indoor": True, "music": "bgm_indoor", "ambient": "ambient_room"},
    "bar": {"indoor": True, "music": "bgm_bar", "ambient": "ambient_bar"},
}

# 像素美术（夜景）中窗户/霓虹发光点，用于客户端生成动态灯光
TOWN_LIGHTS = [
    (272, 300, "#FFD166", 1.6), (200, 210, "#FFD166", 1.2), (350, 210, "#FFD166", 1.2),
    (700, 210, "#A66CFF", 1.6), (820, 250, "#A66CFF", 1.2),
    (1300, 200, "#00F5FF", 1.8), (1480, 200, "#00F5FF", 1.4), (1392, 300, "#00F5FF", 1.3),
    (220, 660, "#65F7AD", 1.4), (330, 620, "#65F7AD", 1.1),
    (1340, 660, "#FFD166", 1.6), (1500, 640, "#FFD166", 1.2),
    (200, 1100, "#65F7AD", 1.3), (330, 1080, "#65F7AD", 1.1),
    (760, 1090, "#FF4FA3", 1.8), (900, 1100, "#FF4FA3", 1.2),
    (1340, 1090, "#FFD166", 1.3), (1500, 1080, "#FFD166", 1.1),
    (432, 1490, "#00F5FF", 1.5), (1300, 1490, "#FFB86B", 1.2), (1600, 1480, "#FFB86B", 1.1),
    # 街灯
    (180, 500, "#FFD166", 1.8), (520, 500, "#FFD166", 1.8), (980, 500, "#FFD166", 1.8), (1700, 500, "#FFD166", 1.8),
    (420, 900, "#FFD166", 1.8), (900, 900, "#FFD166", 1.8), (1200, 900, "#FFD166", 1.8), (1680, 900, "#FFD166", 1.8),
    (300, 1300, "#FFD166", 1.8), (1100, 1300, "#FFD166", 1.8), (1650, 1300, "#FFD166", 1.8),
]


# ---------------------------------------------------------------------------
# 图结构生成
# ---------------------------------------------------------------------------
def _tiles_from_rects(rects):
    tiles = set()
    for x0, y0, x1, y1 in rects:
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                tiles.add((tx, ty))
    return tiles


def _build_graph(walk_px, walk_tiles, spots):
    """在可行走瓦片上生成完整栅格导航图，并把 spots 接入图中。

    walk_px: list[(x0,y0,x1,y1)] 像素矩形（仅用于签名一致性）
    walk_tiles: set[(tx,ty)] 可行走瓦片（小镇）
    spots: list[(id, name, x, y, tags)]
    返回 nodes: {id: (x, y)}, edges: [(a, b, w)], spot_links
    """
    nodes = {}
    tile_to_node = {}
    nid = 0
    for (tx, ty) in sorted(walk_tiles):
        nid += 1
        key = f"n{nid}"
        tile_to_node[(tx, ty)] = key
        nodes[key] = (tx * TILE + TILE // 2, ty * TILE + TILE // 2)

    edges = []
    seen = set()

    def add(a, b, w):
        if a == b:
            return
        k = (a, b) if a < b else (b, a)
        if k in seen:
            return
        seen.add(k)
        edges.append((k[0], k[1], round(w, 1)))

    for (tx, ty), key in tile_to_node.items():
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            other = (tx + dx, ty + dy)
            if other not in tile_to_node:
                continue
            if dx and dy:
                if (tx + dx, ty) not in tile_to_node or (tx, ty + dy) not in tile_to_node:
                    continue
            add(key, tile_to_node[other], ((dx * TILE) ** 2 + (dy * TILE) ** 2) ** 0.5)

    spot_links = {}
    for sid, _n, sx, sy, _tags in spots:
        best_key, best_d = None, 1e18
        for key, (nx, ny) in nodes.items():
            d = (nx - sx) ** 2 + (ny - sy) ** 2
            if d < best_d:
                best_d, best_key = d, key
        if best_key:
            nodes[sid] = (int(sx), int(sy))
            spot_links[sid] = best_key
            add(sid, best_key, max(best_d ** 0.5, 1.0))
    return nodes, edges, spot_links


def _rasterize_px_walk(walk_px, blocked_px):
    """把像素级可行走矩形按瓦片中心栅格化，扣除 blocked 矩形。"""
    tiles = set()
    for x0, y0, x1, y1 in walk_px:
        for ty in range(int(y0 // TILE), int((y1 - 1) // TILE) + 1):
            for tx in range(int(x0 // TILE), int((x1 - 1) // TILE) + 1):
                cx, cy = tx * TILE + TILE // 2, ty * TILE + TILE // 2
                if x0 <= cx < x1 and y0 <= cy < y1:
                    blocked = False
                    for bx0, by0, bx1, by1 in blocked_px:
                        if bx0 <= cx < bx1 and by0 <= cy < by1:
                            blocked = True
                            break
                    if not blocked:
                        tiles.add((tx, ty))
    return tiles


def _grid_edges_for_px_scene(walk_px, blocked_px, spots):
    """室内：1 格步长的完整栅格图（室内较小），支持精确寻路。"""
    walk_tiles = _rasterize_px_walk(walk_px, blocked_px)
    # 允许 spots 所在瓦片即使中心落在 blocker 内也作为节点（spot 本身在 blocker 外）
    nodes = {}
    tile_to_node = {}
    nid = 0
    for (tx, ty) in sorted(walk_tiles):
        nid += 1
        key = f"n{nid}"
        tile_to_node[(tx, ty)] = key
        nodes[key] = (tx * TILE + TILE // 2, ty * TILE + TILE // 2)
    edges = []
    seen = set()

    def add(a, b, w):
        k = (a, b) if a < b else (b, a)
        if k in seen:
            return
        seen.add(k)
        edges.append((k[0], k[1], round(w, 1)))

    for (tx, ty), key in tile_to_node.items():
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            other = (tx + dx, ty + dy)
            if other not in tile_to_node:
                continue
            if dx and dy:
                if (tx + dx, ty) not in tile_to_node or (tx, ty + dy) not in tile_to_node:
                    continue
            add(key, tile_to_node[other], ((dx * TILE) ** 2 + (dy * TILE) ** 2) ** 0.5)

    for sid, _n, sx, sy, _tags in spots:
        # 找最近节点（欧氏距离）
        best_key, best_d = None, 1e18
        for key, (nx, ny) in nodes.items():
            if nx == sx and ny == sy:
                continue
            d = (nx - sx) ** 2 + (ny - sy) ** 2
            if d < best_d:
                best_d, best_key = d, key
        if best_key:
            nodes[sid] = (int(sx), int(sy))
            add(sid, best_key, max(best_d ** 0.5, 1.0))
    return nodes, edges


def build_all():
    scenes = {}
    # ---- town ----
    town_walk_px = [(x0 * TILE, y0 * TILE, (x1 + 1) * TILE, (y1 + 1) * TILE) for x0, y0, x1, y1 in TOWN_WALK_TILES]
    town_walk_tiles = _tiles_from_rects(TOWN_WALK_TILES)
    town_spots = list(TOWN_SPOTS)
    nodes, edges, _ = _build_graph(town_walk_px, town_walk_tiles, town_spots)
    scenes["town"] = {
        "id": "town", "name": SCENE_NAMES["town"], "indoor": False,
        "size": [TOWN_W, TOWN_H], "image": "assets/tilesets/town_bg.png",
        "walk": town_walk_px, "blockers": TOWN_BLOCKERS,
        "spots": [{"id": s, "name": n, "pos": [x, y], "tags": t} for s, n, x, y, t in town_spots],
        "doors": DOORS["town"], "spawn": list(SPAWN_POINTS["town"]),
        "nodes": nodes, "edges": edges,
    }
    # ---- interiors ----
    for sid, sc in INTERIORS.items():
        spots = sc["spots"]
        nodes, edges = _grid_edges_for_px_scene(sc["walk"], sc["blockers"], spots)
        scenes[sid] = {
            "id": sid, "name": sc["name"], "indoor": True,
            "size": list(sc["size"]), "image": sc["image"], "wall_h": sc["wall_h"],
            "walk": [list(r) for r in sc["walk"]], "blockers": [list(r) for r in sc["blockers"]],
            "spots": [{"id": s, "name": n, "pos": [x, y], "tags": t} for s, n, x, y, t in spots],
            "doors": DOORS[sid], "spawn": list(SPAWN_POINTS[sid]),
            "nodes": nodes, "edges": edges,
        }
    return scenes


def write_outputs(scenes=None):
    scenes = scenes or build_all()
    # 1) backend YAML
    import yaml
    out_yaml = ROOT / "backend" / "data" / "locations" / "locations.yaml"
    out_yaml.parent.mkdir(parents=True, exist_ok=True)
    doc = {"tile_size": TILE, "scenes": {}}
    for sid, sc in scenes.items():
        doc["scenes"][sid] = {
            "id": sid, "name": sc["name"], "indoor": sc["indoor"], "size": sc["size"],
            "spawn": sc["spawn"],
            "spots": {s["id"]: {"name": s["name"], "pos": s["pos"], "tags": s["tags"]} for s in sc["spots"]},
            "doors": [{"id": d["id"], "name": d["name"], "target_scene": d["target_scene"],
                       "target_spot": d["target_spot"], "pos": list(d["pos"]), "available": d["available"]}
                      for d in sc["doors"]],
            "nodes": {k: list(v) for k, v in sc["nodes"].items()},
            "edges": [list(e) for e in sc["edges"]],
        }
    out_yaml.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")

    # 2) Godot JSON
    out_json = ROOT / "helloagents-ai-town" / "data" / "town_layout.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    gdoc = {
        "tile_size": TILE,
        "town_size": [TOWN_W, TOWN_H],
        "buildings": [
            {"id": b["id"], "name": b["name"], "en": b["en"], "rect": list(b["rect"]), "door": list(b["door"]),
             "available": b["available"], "target_scene": b["target_scene"], "sign": b["sign"],
             "sign_color": b["sign_color"], "accent": b["accent"], "style": b["style"]}
            for b in BUILDINGS
        ],
        "lights": [{"pos": [x, y], "color": c, "scale": s} for x, y, c, s in TOWN_LIGHTS],
        "scenes": {},
        "env": SCENE_ENV,
    }
    for sid, sc in scenes.items():
        gdoc["scenes"][sid] = {
            "id": sid, "name": sc["name"], "indoor": sc["indoor"], "size": sc["size"],
            "image": sc["image"], "wall_h": sc.get("wall_h", 0),
            "walk": [list(r) for r in sc["walk"]], "blockers": [list(r) for r in sc["blockers"]],
            "spots": sc["spots"], "doors": sc["doors"], "spawn": sc["spawn"],
        }
    out_json.write_text(json.dumps(gdoc, ensure_ascii=False, indent=1), encoding="utf-8")
    return out_yaml, out_json


def check_connectivity(scenes=None):
    """返回各场景导航图连通性报告。"""
    scenes = scenes or build_all()
    report = {}
    for sid, sc in scenes.items():
        adj = {k: [] for k in sc["nodes"]}
        for a, b, _w in sc["edges"]:
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
        spot_ids = [s["id"] for s in sc["spots"]]
        start = spot_ids[0]
        seen = {start}
        q = deque([start])
        while q:
            u = q.popleft()
            for v in adj.get(u, []):
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        unreachable = [s for s in spot_ids if s not in seen]
        report[sid] = {"nodes": len(sc["nodes"]), "edges": len(sc["edges"]),
                       "spots": len(spot_ids), "unreachable": unreachable}
    return report


if __name__ == "__main__":
    sc = build_all()
    print(json.dumps(check_connectivity(sc), ensure_ascii=False, indent=1))
    write_outputs(sc)
