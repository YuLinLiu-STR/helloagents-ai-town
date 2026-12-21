# 开发指南（DEVELOPMENT）

## 1. 环境要求

| 组件 | 版本 | 说明 |
|---|---|---|
| Python | 3.12（3.11+ 均可） | 后端与工具脚本 |
| Godot | 4.8-stable（4.4+ 理论可用，未验证） | 客户端与 Web 导出；需安装对应版本 Export Templates |
| 浏览器 | Chrome / Edge（WebGL2） | Web 版运行与验收 |
| Docker | 可选 | 部署验证；本机未运行 Docker 时仍可本地开发 |

本机实测环境：Windows 11、Python 3.12.10、Godot 4.8.stable.official.6b1d9928d、Chrome（headless + SwiftShader WebGL2）、NVIDIA OpenGL 3.3 Compatibility。

## 2. 后端开发

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r backend/requirements-dev.txt     # Linux/macOS 用 .venv/bin/python

cd backend
DATABASE_URL="sqlite+aiosqlite:///./data/town.db" APP_ENV=development DEBUG=true SESSION_COOKIE_SECURE=false \
../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- 交互式 API 文档（仅非生产环境）：`http://127.0.0.1:8000/api/docs`
- 健康检查：`GET /api/health`
- 如果 `build/web/index.html` 存在，后端会把它挂载到 `/`，因此本地直接访问 `http://127.0.0.1:8000/` 就能玩 Web 版（同源 Cookie 正常工作）。
- 仓库根目录的 `.env` 面向 Docker（`DATABASE_URL=.../data/town.db`）。本地直接运行时请用环境变量覆盖数据库路径，或临时修改 `.env`。

### 2.1 测试

```bash
cd backend && ../.venv/Scripts/python.exe -m pytest -q
```

- 37 个用例，全部使用临时 SQLite 文件与 Mock / 桩 LLM，不访问外网、不产生费用。
- 覆盖：健康检查、会话创建 / 恢复 / 过期 / 删除、游客隔离、请求去重、限流、同源校验、参数校验、世界初始化、世界时间、天气切换、暂停恢复、NPC 资料 / 日程 / 动作、NPC 社交、动态事件、世界持久化（重启恢复）、人格差异、记忆保存 / 召回 / 评分 / 上限 / 去重、关系变化 / 方向性 / 每日上限 / 等级、LLM 合法输出路径、非法输出降级、超时降级、每日预算与并发预留、WebSocket 握手 / 快照 / 心跳。
- 测试隔离要点：`tests/conftest.py` 的 `app_client(tmp_path, **env)` 会重置全局单例（settings / engine / llm / rate_limiter / location_graph）并创建独立数据库。

### 2.2 数据与布局生成

```bash
python tools/gen_data.py                        # 角色 / 事件 / NPC 关系 / 社交对话库 → backend/data/**
python tools/art/layout.py                      # 布局 + 导航图 → backend/data/locations/locations.yaml + helloagents-ai-town/data/town_layout.json
python tools/art/generate_all.py                # 全部：layout → data → 角色 → 小镇 → 室内 → 特效 → 音频
python tools/art/generate_all.py --only town    # 只重生成小镇地图
python tools/validate_data.py && python tools/validate_assets.py
```

`tools/art/layout.py` 是场景布局的单一数据源：建筑矩形与门位置、可行走矩形、阻挡物、交互点（spot）、门、NPC 出生点、灯光位置。导航图由可行走瓦片自动生成（完整栅格图 + 8 邻域边），`check_connectivity()` 会报告不可达 spot。

### 2.3 关键配置（`backend/app/config.py`）

所有配置来自环境变量 / `.env`，完整清单见 `.env.example`。常用的开发配置：

| 变量 | 开发建议 | 说明 |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./data/town.db` | Docker 中为 `sqlite+aiosqlite:////data/town.db` |
| `WORLD_TIME_SCALE` | `60` | 1 现实秒 = 1 游戏分钟；设 0 可冻结时间（配合测试） |
| `WORLD_TICK_INTERVAL_SECONDS` | `1` | 世界 tick 间隔 |
| `WORLD_PAUSE_WHEN_IDLE` | `true` | 无访客且超过 `WORLD_IDLE_TIMEOUT_SECONDS` 后暂停并保存；有访问自动恢复 |
| `NPC_SOCIAL_INTERVAL_SECONDS` | `180` | NPC 公共社交全局最小间隔（现实秒） |
| `SESSION_COOKIE_SECURE` | 本地 `false` / 生产 `true` | Cookie Secure 标志（仅 `APP_ENV=production` 时与生产逻辑叠加） |
| `LLM_ENABLED` / `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL` | 默认关闭 | 四项齐全才算 `llm_ready` |

## 3. Godot 客户端开发

```bash
godot --path helloagents-ai-town -e          # 用编辑器打开
godot --path helloagents-ai-town             # 直接运行（桌面版默认连 http://127.0.0.1:8000）
```

- 主场景 `scenes/main.tscn` → `scripts/main.gd`：创建标题页与各 UI 面板，管理面板互斥与全局快捷键。
- 桌面版连接地址：`ProjectSettings` 的 `neon/api_base`（未设置时默认 `http://127.0.0.1:8000`）。Web 版自动使用 `window.location.origin`。
- 场景文件（`.tscn`）都是「根节点 + 脚本」，界面在脚本 `_ready()` 中用 `UIKit` 代码构建，避免手写大量 tscn 节点。
- 角色精灵表：`assets/characters/{id}.png`，10 列 × 4 行（32×48/帧）：行顺序 `down, left, right, up`；列 0-3 待机、4-9 行走。`SheetAnim.build_frames()` 构建 `SpriteFrames`。
- 新增 UI 面板步骤：写 `scripts/ui/xxx.gd`（`extends Control`，`_ready` 中 `UIKit.full_rect(self); visible=false; _build()`，提供 `open()/close()`）→ 在 `scenes/ui/xxx.tscn` 引用脚本 → `scripts/main.gd` 实例化并连接需要的 `EventBus` 信号。
- 新增快捷键：在 `main.gd::_unhandled_input` 增加（对话框打开时直接 return，避免抢输入框按键）。

### 3.1 自动截图（验收用）

```bash
godot --path helloagents-ai-town --resolution 1280x720 -- --autoshot=D:/shots
```

`scripts/autopilot.gd` 会真实走完：标题页 → PLAY → 按键移动 → 与林零对话（含记忆写入）→ Agent 观察器各标签页 → 关系 → 手机各应用 → 事件 → 设置 → OBSERVE 全景 / 跟随 / 观察器 → 4 个室内场景，每步保存 PNG 后退出。仅用于开发验收，不影响正常游玩。

## 4. Web 导出

```bash
export GODOT_BIN=/path/to/godot            # Windows Git Bash 示例：/d/tools/godot/Godot_v4.8-stable_win64_console.exe
bash tools/export_web.sh                   # 或 make build-web
```

脚本依次检查：Godot 可执行文件 → 版本 → Export Templates（`~/.local/share/godot/export_templates/<ver>`、macOS Application Support、Windows `%APPDATA%`、或 `GODOT_TEMPLATES_DIR`）→ `export_presets.cfg` 中存在 `Web` 预设且 `variant/thread_support=false` → 关键资源 → `--headless --import`（出现 `SCRIPT ERROR` 直接失败）→ `--export-release "Web" build/web/index.html` → 校验 `index.html/.js/.wasm/.pck` 存在且大小合理，失败返回非零退出码。

- 模板只缺 Web 部分时可用 `tools/fetch_web_templates.py` 通过 HTTP Range 从官方 `export_templates.tpz` 中仅提取 `web_*.zip`（本机开发时用它避免了下载 1.2GB 完整模板包）。
- 导出产物当前：`index.wasm` ≈ 31MB、`index.pck` ≈ 9.8MB、`index.js` ≈ 277KB，总计约 40MB（合并版新增标题页贴图后）。
- 已导出成品也打包在 `dist/neon-town-web-1.0.0.zip`。

### 4.1 真实浏览器验证

```bash
# 先启动本地后端（托管 build/web）
python tools/browser_check.py D:/shots http://127.0.0.1:8000/
```

脚本用 Chrome DevTools Protocol（`websockets`）驱动无头 Chrome（`--use-angle=swiftshader --enable-unsafe-swiftshader` 软件 WebGL2）：
1. 打开页面，等待 `<canvas>` 出现；
2. 等待加载完成并截图标题页；
3. 点击 PLAY（640, 397），等待进入游戏并截图；
4. 发送键盘 `D` 长按移动、`P` 打开手机、点击「好友」「新闻」、`Esc`、`R` 打开关系、`F4` 打开事件并逐张截图；
5. 收集 console / 异常日志写入 `report.json`。

## 5. 常见开发任务

| 任务 | 改动位置 |
|---|---|
| 新增一位居民 | `tools/gen_data.py` 的 `CHARACTERS` → `gen_data.py`；`tools/art/layout.py` 增加其睡眠 spot；`generate_characters.py` 生成精灵（按 appearance 参数自动绘制）；`WorldState.NPC_ORDER` 与 `layout.TOWN_LIGHTS` 视需要更新；运行 `generate_all.py` |
| 新增动态事件 | `tools/gen_data.py` 的 `EVENTS` → 生成 YAML；`npc_system.ACTION_SPOTS` 补充反应动作的候选地点；`api/world.py` 的 `EVENT_ICONS` 可选 |
| 新增室内场景 | `tools/art/layout.py` 的 `INTERIORS` + `DOORS` + `SCENE_NAMES` + `SPAWN_POINTS`；`generate_interiors.py` 增加绘制函数；`SceneManager.SCENE_PATHS`、`scenes/interiors/xxx.tscn`、`world_scene.INTERIOR_LIGHTS`、`UIKit.SCENE_LABELS`、`AudioManager.SCENE_AUDIO` |
| 调整光照 / 天气表现 | `world_scene.gd::_compute_environment()`；颜色阈值：05-07 清晨、07-16 日间、16-18 夕阳、18-20 黄昏、20-05 夜景；事件 `lighting_multiplier` / `disable_neon` 会乘算 |
| 新增 API | `backend/app/api/` 新建路由并在 `main.py` 注册；统一返回 `ok(data)` / `fail(code,msg)`；写操作调用 `verify_same_origin(request)` |

## 6. 故障排查

见 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)。
