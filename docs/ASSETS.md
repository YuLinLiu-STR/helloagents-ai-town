# 美术与音频资源说明（ASSETS）

本项目**不使用任何第三方商业游戏素材**。所有像素美术、头像、背景、特效贴图、背景音乐、环境音与音效均为原创，由 `tools/art/` 下的 Python（Pillow + 标准库 `wave`）脚本程序化生成并保存在 `helloagents-ai-town/assets/` 中；正常游戏运行时不依赖 Python。

## 1. 原创资源生成器

| 脚本 | 产物 |
|---|---|
| `tools/art/palette.py` | 调色板（规范配色）、明暗 / 混合、5×7 像素字体（A–Z 0–9 符号）、辉光与光池辅助 |
| `tools/art/layout.py` | 场景布局单一数据源 → `backend/data/locations/locations.yaml`、`helloagents-ai-town/data/town_layout.json` |
| `tools/art/generate_characters.py` | 7 位居民 + 玩家精灵表（`characters/*.png`）、128×128 头像（`portraits/*.png`） |
| `tools/art/generate_town.py` | 小镇主街 2048×1536（`tilesets/town_bg.png`）与夜间发光层（`tilesets/town_glow.png`） |
| `tools/art/generate_interiors.py` | 4 个室内场景背景 + 发光层（`office / cafe / apartment / bar`） |
| `tools/art/generate_effects.py` | 径向光贴图、雨滴、火花、标题页三层视差天际线、应用图标 |
| `tools/art/generate_audio.py` | BGM ×4、环境音 ×5、音效 ×7（WAV，22050Hz 单声道 16bit） |
| `tools/art/generate_all.py` | 一键重新生成全部（`--only` 可只生成部分） |
| `tools/gen_data.py` | 角色 / 事件 / NPC 初始关系 / 社交对话库 YAML |

重新生成：`python tools/art/generate_all.py`（约 15 秒）。

## 2. 美术规格

| 类别 | 规格 | 说明 |
|---|---|---|
| 基础世界视口 | 640×360（1280×720 逻辑画布 × 摄像机 zoom 2.0） | 最近邻过滤、像素吸附、整数倍观感 |
| 瓦片 / 世界坐标 | 32×32 px | 小镇 64×48 瓦片 = 2048×1536 px |
| 角色精灵 | 32×48 / 帧，10 列 × 4 行 = 320×192 / 角色 | 行：down / left / right / up；列 0–3 待机（4fps），4–9 行走（9fps） |
| 头像 | 128×128 | 64×64 逻辑绘制后最近邻放大 2 倍 |
| 小镇背景 | 2048×1536 | 含 10 栋建筑、道路、广场、运河、桥、街灯、树、广告牌等 |
| 室内背景 | 960×640（办公室）/ 832×576（咖啡厅、酒吧）/ 640×448（公寓） | 每张配同尺寸 `*_glow.png` 叠加发光层 |
| 特效贴图 | 256×256 径向光、4×14 雨滴、9×9 火花 | `effects/` |
| 标题背景 | 640×360 × 3 层（sky / far / near）+ 预览图 | 近景层自带霓虹发光合成 |

### 配色（遵循设计规范）
`#101426` 深色背景、`#171D34` UI 面板、`#17132D` 夜间、`#243457` / `#45587B` 建筑阴影 / 高光、`#00F5FF` 霓虹青、`#FF4FA3` 霓虹粉、`#A66CFF` 霓虹紫、`#65F7AD` 霓虹绿、`#FFD166` 暖黄、`#E4ECFF` / `#91A2C6` 文字、`#FF647C` 危险、`#FFB86B` 橙。

### 角色造型区分
| 角色 | 发色 / 发型 | 服装与配饰 | 主题色 |
|---|---|---|---|
| 林零 | 银白短发 | 黑色科技外套 + 青色发光拉链与耳机 | `#00F5FF` |
| 小雨 | 粉紫长发 | 浅色宽松外套 + 内搭粉 + 电子绘图板 | `#FF8FD1` |
| 陈默 | 黑色短发 | 深蓝西装 + 领带 + 电子眼镜（琥珀反光） | `#FFD166` |
| 夏葵 | 棕橙盘发 + 发带 | 米色围裙 | `#FFB86B` |
| M-07 | 白色机械头 + 天线 | 屏幕脸（青色眼睛）+ 胸口指示灯 | `#65F7AD` |
| Echo | 紫色挑染刺猬头 | 黑夹克 + 紫色饰边 + 电子吉他 | `#A66CFF` |
| Pixel | 黑色机械猫 | 蓝色发光眼睛与发光尾尖、粉色内耳 | `#4DA8FF` |
| 玩家 | 深紫短发 | 蓝紫外套 + 黄色围巾 + 背包带 | `#FFD166` |

## 3. 音频

全部为程序化合成（正弦 / 三角 / 锯齿 / 滤波噪声），无采样素材：

| 文件 | 时长 | 用途 |
|---|---|---|
| `bgm/bgm_town.wav` | ~20s 循环 | 小镇主街（96 BPM，Am–F–C–G 琶音 + 贝斯 + 鼓） |
| `bgm/bgm_cafe.wav` | ~23s 循环 | 猫咪咖啡厅（84 BPM，爵士七和弦） |
| `bgm/bgm_indoor.wav` | ~20s 循环 | 办公室 / 公寓（72 BPM，舒缓 pad） |
| `bgm/bgm_bar.wav` | ~17s 循环 | 地下酒吧（112 BPM，小调合成器 + 鼓） |
| `ambient/ambient_street.wav` | ~9s 循环 | 街道雨声 / 车流 |
| `ambient/ambient_office.wav` | ~8s 循环 | 办公室设备低鸣 + 提示音 |
| `ambient/ambient_cafe.wav` | ~9s 循环 | 咖啡厅人声底噪 + 杯碟声 |
| `ambient/ambient_room.wav` | ~8s 循环 | 公寓安静底噪 + 钟摆 |
| `ambient/ambient_bar.wav` | ~9s 循环 | 酒吧低频底噪 + 节拍 |
| `sfx/sfx_click.wav` `sfx_open.wav` `sfx_close.wav` `sfx_talk.wav` `sfx_coin.wav` `sfx_error.wav` `sfx_step.wav` | 0.03–0.25s | 按钮、开 / 关面板、对话、事件提示、错误、脚步 |

## 4. 字体（第三方，开源授权）

| 名称 | 作者 | 来源 | 许可证 | 修改 | 署名要求 |
|---|---|---|---|---|---|
| Zpix（最像素）`zpix.ttf` v3.3.0 | SolidZORO | https://github.com/SolidZORO/zpix-pixel-font | SIL Open Font License 1.1 | 未修改字形；Godot 导入为 `compress=false`（`assets/fonts/zpix.ttf.import`），并在 `resources/themes/default_theme.tres` 中设为默认字体 | 无需在游戏界面署名；再分发需保留许可证文本，不得单独出售字体 |

- 字体覆盖简体中文、拉丁字母、数字与常用符号；12px 网格像素字形，在 12/16/24px 等字号下清晰可读。
- 许可证全文：https://github.com/SolidZORO/zpix-pixel-font/blob/master/LICENSE （SIL OFL 1.1）。如后续替换字体，请同步更新 `docs/ASSETS.md`。

## 5. 资源规模

| 目录 | 体积 | 文件数 |
|---|---|---|
| `characters/` | 80 KB | 8 张精灵表 |
| `portraits/` | 68 KB | 8 张头像 |
| `tilesets/` | 748 KB | 10 张（5 背景 + 5 发光层） |
| `effects/` | 30 KB | 3 张 |
| `ui/` | 196 KB | 5 张（标题三层、预览、图标） |
| `fonts/` | 4.5 MB | `zpix.ttf`（4.68 MB 原始文件） |
| `audio/bgm` | 3.4 MB | 4 |
| `audio/ambient` | 1.8 MB | 5 |
| `audio/sfx` | 83 KB | 7 |
| **合计** | **约 10.9 MB** | 50 个资源文件 |

Web 导出后：`index.wasm` 31 MB（引擎运行时）、`index.pck` 6.6 MB（含未压缩字体 4.68 MB、纹理与音频采样）、`index.js` 277 KB；总计约 37 MB，低于 40 MB 目标。

## 6. 校验

```bash
python tools/validate_assets.py     # 检查 50 个资源文件存在、非空、尺寸符合规格、布局引用有效
python tools/validate_data.py       # 检查角色 / 事件 / 对话库 / 导航图连通性
```

当前结果：`validate_assets: checked 50 files, 0 errors`；`validate_data: 7 characters, 8 events, 26 social dialogues, 0 errors`。

## 7. 截图

- `docs/screenshots/desktop/`：24 张，桌面版 Godot 4.8 实际运行（`scripts/autopilot.gd` 自动操作）截取。
- `docs/screenshots/web/`：8 张 + `browser_report.json`，真实 Chrome 无头（WebGL2 / SwiftShader）加载 `build/web` 并模拟点击 / 键盘后截取。
