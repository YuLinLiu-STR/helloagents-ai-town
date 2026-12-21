# 最终交付报告（FINAL REPORT）

项目：**NEON TOWN · 霓虹小镇**（HelloAgents-AI-Town）v1.0.0  
交付日期：2026-12-20  
交付形态：可本地运行、已导出 Web 版本并可在浏览器访问、附带完整服务器部署配置的 AI 像素社会模拟项目。

---

## 1. 已完成功能

### 1.1 客户端（Godot 4.8 / GDScript / Compatibility / WebGL2 单线程）
- **启动页**：三层视差像素城市天际线（天空 / 远景 / 近景霓虹建筑）、动态雨丝、NEON TOWN + 霓虹小镇标题、PLAY / OBSERVE / 项目介绍、真实 `/api/health` 状态（AI Online / Demo Mode / Reconnecting）、49 个资源的真实线程加载进度、首次点击初始化音频。
- **小镇主街** 2048×1536：10 栋原创建筑（公寓、AI 研究中心、NEON TECH、诊所、猫咪咖啡厅、便利店、MOON 酒吧、维修店、地铁站、旧城区）、两条商业街、中央广场喷泉与长椅、城市运河与两座石桥、滨河木栈道、街灯 / 行道树 / 广告牌 / 售货机 / 红绿灯 / 电缆 / 花坛等街道细节；夜间霓虹发光叠加层 + 30+ 动态点光源。
- **4 个可进入室内场景**：NEON TECH 办公室、猫咪咖啡厅、玩家公寓 302、MOON 地下酒吧（独立背景 + 发光层 + 灯光布置 + 可查看物体）。
- **玩家**：八方向移动、Shift 奔跑、可行走区域 + 家具阻挡碰撞与贴墙滑动、平滑摄像机跟随、脚步音效；对话 / 面板期间正确锁定输入。
- **NPC 表现**：7 位居民独立精灵表（4 方向 × 待机 4 帧 + 行走 6 帧）、位置插值、名字标签、情绪、头顶气泡、观察模式行为标签、点击 / 双击检测。
- **昼夜与天气**：五时段色调 + 天气修正 + 事件修正（停电照明 ×0.35、霓虹熄灭）；小雨 / 大雨粒子与地面湿润氛围；低性能模式可一键关闭动态灯光 / 辉光 / 雨滴。
- **HUD**：日期时间、天气、地点、ENERGY、CREDIT、小地图（实时玩家 / 居民 / 事件）、PLAY ↔ OBSERVE 切换、连接状态、交互提示、Toast、公共事件横幅、底部六宫格菜单；移动端虚拟摇杆与触摸交互按钮。
- **AI 对话界面 NEURAL LINK**：头像、姓名 / 职业、心情、关系等级与好感 / 信任、消息气泡、中文输入（IME）、Enter 发送、发送中禁用、逐字显示与点击跳过、快捷回复、`✓ 已记住`、`AI 生成 / Demo 回复` 来源标识、模型降级提示、限流 / 网络错误提示、Esc 关闭。
- **Agent 观察器**：状态 / 记忆 / 日程 / 关系 / 行为记录五个标签页，3 秒自动刷新，展示决策方式、原因、属性条、私人 + 公共记忆、日程进度、多维关系、真实行为日志；不暴露提示词 / 推理 / 密钥。
- **上帝观察模式**：自由摄像机（拖动 / 滚轮缩放 / WASD 平移 / 边界钳制）、居民列表、选中卡片、跟随（含跨场景）、实时 WORLD STATUS 统计、LIVE EVENTS、关系 / 事件 / Agent / 自动巡游入口；自动镜头巡游 7 镜头循环，手动操作暂停、再点恢复。
- **手机 NEON OS**：消息、地图、好友、任务、新闻、设置六个真实功能应用（无空按钮）。
- **社会关系面板**：玩家与各居民的多维关系卡 + 居民之间关系网络图（实线粗细 = 好感，红色虚线 = 矛盾）。
- **事件面板 / 设置面板**：活跃事件 + 历史记录；音量、低性能模式、AI 状态、重新开始 / 清除我的数据、隐私说明。
- **网络层**：同源 HTTP 连接池、桌面端手动 Cookie、WebSocket 实时同步、1→2→4→8→16→30 秒重连退避、重连后全量同步、5 秒后 HTTP 轮询降级、心跳、统计轮询、断线期间本地仍可移动。

### 1.2 后端（FastAPI / Python 3.12 / SQLAlchemy 2.x async / SQLite）
- **世界引擎**：1 现实秒 = 1 游戏分钟（可配），初始第 1 天 18:30 晴转小雨；天气马尔可夫转移；8 个动态事件（条件 / 冷却 / 互斥 / 效果 / 恢复 / 新闻 / 任务 / 记忆）；空闲暂停与自动恢复；60 秒定时存档；重启恢复不补算、单调度实例。
- **NPC 自主行为**：7 位居民 30+ 种动作；完整日程 + 生理需求 + 事件反应三层优先级；全栅格导航图 Dijkstra 寻路与跨场景多段行程；目标占用检查、寻路失败 / 动作取消 / 动作失败处理；公共自动交流（26 段情境对话库、气泡排队推送、双向关系与公共记忆）。
- **Agent 系统**：真实 `hello-agents==1.0.0` SDK 适配（`HelloAgentsLLM.invoke`）+ HTTP 直连降级；9 个受限工具；感知 / 规划 / 对话 / 反思模块；4 份提示词模板。
- **对话服务**：请求去重、会话与 IP 限流、按意图检索私人记忆、真实 LLM 或人格化 Mock、输出结构校验、规则结算关系 / 记忆 / 对话 / 主动消息。
- **长期记忆**：评分公式（relevance 0.45 + importance 0.30 + recency 0.15 + emotion 0.10）、Top-5、去重合并、100 条上限淘汰、私人 / 公共隔离。
- **社会关系**：五维属性、六档等级、信号规则区间、每日 ±20 上限、重复衰减、方向性；42 条初始公共关系。
- **成本与安全**：每日请求 / 输入 / 输出 token 三重预算 + 并发预留、并发信号量、超时与重试统计、单价可选（未配置不显示费用）；Cookie 会话（HttpOnly / SameSite=Lax / 生产 Secure / 24h 过期清理）、同源写校验、WS Origin 校验、64KB 请求体上限、统一错误信封、日志默认不记录聊天内容。
- **API**：§26.2 清单全部 20 个接口（含额外 `GET /api/v1/diaries`、`GET /api/v1/world/stats`），统一 `{success,data,error}` 信封；`/ws/world` 支持全部 12 种消息类型。

### 1.3 原创资源
- 8 套精灵表、8 张头像、5 张场景背景 + 5 张发光层、标题三层视差图、特效贴图、应用图标；4 首 BGM、5 条环境音、7 个音效；全部由 `tools/art/` 程序化生成（约 15 秒可全部重建），无第三方商业素材。
- 中文像素字体 Zpix（SIL OFL 1.1），并配置了项目主题以保证 Web 端中文正常渲染。

### 1.4 工程与部署
- `backend/Dockerfile`（python:3.12-slim、非 root uid 10001、/data 卷、单 worker）、`compose.yaml`（backend + caddy:2.8.4-alpine + healthcheck + 日志轮转）、`compose.local.yaml`（80/443 被占用时仅监听 127.0.0.1:18080）、`deploy/Caddyfile`（自动 HTTPS、gzip/zstd、WASM/PCK MIME、缓存策略、安全响应头）。
- `deploy/deploy.sh`（10 步检查与部署）、`update.sh`、`backup.sh`（SQLite Online Backup API 一致性备份 + 保留 14 份）、`restore.sh`（备份 → 停止 → 恢复 → 启动 → 健康检查）。
- `tools/export_web.sh`（Godot / 版本 / 模板 / 预设 / 资源 / 导入 / 导出 / 产物校验，失败非零退出）、`tools/browser_check.py`（真实 Chrome CDP 验证）、`tools/validate_assets.py`、`tools/validate_data.py`、`tools/fetch_web_templates.py`。
- 文档：README、AGENTS、DEVELOPMENT、PROGRESS、LICENSE、docs/ARCHITECTURE、API、GAME_DESIGN、DEPLOYMENT、ASSETS、TESTING、TROUBLESHOOTING、FINAL_REPORT。

---

## 2. 未完成功能 / 未验证项

| 项目 | 状态 | 说明 |
|---|---|---|
| Docker 容器实际构建与启动 | 未测试 | 本机沙箱安全策略阻止 `wsl.exe`，Docker Desktop 无法启动；`docker compose config -q` 已通过（两份 compose 文件），Dockerfile 与脚本已静态审查 |
| `deploy.sh` / `update.sh` / `backup.sh` / `restore.sh` 实际执行 | 未测试 | 依赖运行中的容器；逻辑使用 SQLite 一致性备份 API |
| 真实大模型在线联调 | 已测试（DeepSeek） | 2026-12-21 以 `deepseek-chat` 实测：12 次对话全部 `source=llm`、0 降级，平均 0.68s；多轮记忆写入/回忆由模型完成；其他厂商接口未实测 |
| 公网域名 + Caddy 自动 HTTPS | 未测试 | 无服务器与域名；Caddyfile 按规范提供 |
| Firefox / Safari / Edge / 移动端浏览器 | 未测试 | 仅验证桌面 Chrome（无头 + SwiftShader WebGL2）与桌面 Godot 窗口 |
| 移动端真机触控 | 未测试 | 虚拟摇杆、触摸交互按钮、触摸检测、自适应布局已实现 |
| 自动巡游完整 7 镜头录制、摄像机拖动 / 缩放自动化断言 | 已知限制 | 功能已实现并接入 UI，自动化流程未逐项断言 |
| 性能压测（帧率 / 首屏 / 并发 / 内存） | 未测试 | 仅有体积数据（约 40MB）与主观流畅度 |
| 无大模型时的 NPC 复杂规划 LLM 建议 | 未实现（可选功能） | 规划以规则为主，`planner.validate_llm_plan` 已预留校验入口；规范中该项为「可选」 |
| 低频 LLM 自动交流 | 未实现（可选） | 自动交流使用 26 段情境对话库；规范要求「模型预算不足时使用情境对话库」 |
| NPC 日记 / 日报的 LLM 生成 | 部分实现 | 接口与生成逻辑存在（`reflection.py` 规则生成，`/api/v1/diaries` 可查），每日 0 点写入逻辑为新闻日报；未在每日切换时批量写 NPC 日记（`NPCAgentImpl.reflect()` 可随时生成） |
| 手机「音乐」「钱包」「关于」等未实现应用 | 按规范不显示 | 未实现的 App 不显示为空按钮（设置入口在手机内跳转设置面板） |
| `objects/*.tscn`（chair / computer / coffee_machine / vending_machine） | 未单独建场景文件 | 交互为数据驱动（`town_layout.json` 中的 spot 与描述），家具绘制在场景背景中；`scenes/objects/` 目录保留 |

---

## 3. 项目目录说明

```text
├── AGENTS.md / DEVELOPMENT.md / PROGRESS.md / README.md / LICENSE / .env.example / .gitignore
├── compose.yaml / compose.local.yaml / Makefile
├── backend/                 FastAPI 后端（app/、data/、prompts/、tests/、requirements*.txt、Dockerfile）
├── helloagents-ai-town/     Godot 4.8 客户端（autoload/、scenes/、scripts/、resources/、shaders/、data/、assets/）
├── deploy/                  Caddyfile、deploy.sh、update.sh、backup.sh、restore.sh
├── tools/                   art/（美术音频生成器）、gen_data.py、export_web.sh、browser_check.py、fetch_web_templates.py、validate_*.py
├── build/web/               Web 导出产物（index.html / index.js / index.wasm / index.pck 等，约 40MB）
├── dist/neon-town-web-1.0.0.zip   Web 发布包（15.6MB 压缩，已入库）
└── docs/                    ARCHITECTURE / API / GAME_DESIGN / DEPLOYMENT / ASSETS / TESTING / TROUBLESHOOTING / FINAL_REPORT + screenshots/
```

各目录职责详见 `README.md` 与 `docs/ARCHITECTURE.md`。

---

## 4. 技术版本

| 组件 | 版本 |
|---|---|
| Godot Engine | 4.8.stable.official.6b1d9928d（Compatibility / OpenGL 3.3；Web 导出为单线程 WebGL2 / Emscripten 6.0.12） |
| Python | 3.12.10（Docker 镜像 `python:3.12-slim`） |
| FastAPI / Starlette | 0.115.6 / 0.41.3 |
| Uvicorn | 0.34.0（standard） |
| Pydantic / pydantic-settings | 2.10.4 / 2.7.0 |
| SQLAlchemy / aiosqlite | 2.0.36 / 0.20.0 |
| httpx / websockets | 0.28.1 / 17.4 |
| PyYAML | 6.0.2 |
| hello-agents | 1.0.0（真实 PyPI 包，`HelloAgentsLLM`） |
| pytest / pytest-asyncio | 8.3.4 / 0.25.0 |
| Pillow | 11.1.0（仅素材生成工具使用） |
| Caddy | 2.8.4-alpine |
| 字体 | Zpix v3.3.0（SIL OFL 1.1） |
| 数据库 | SQLite（WAL、busy_timeout 5000） |

---

## 5. 实际执行的测试

1. `cd backend && ../.venv/Scripts/python.exe -m pytest -q` —— 连续执行两次完整套件。
2. `python tools/validate_data.py` 与 `python tools/validate_assets.py`。
3. `godot --headless --path helloagents-ai-town --import`（资源导入，51 项）。
4. `godot --headless --path helloagents-ai-town --quit-after 5`（GDScript 编译 / 启动检查）。
5. 桌面窗口运行（NVIDIA OpenGL 3.3）：`godot --path helloagents-ai-town --resolution 1280x720 -- --autoshot=<dir>`，自动完成 24 步真实操作并保存截图。
6. `GODOT_BIN=... bash tools/export_web.sh`（Web 导出，多次执行用于验证字体修复）。
7. 本地启动 uvicorn（`127.0.0.1:8000`，托管 `build/web`），`python tools/browser_check.py <dir> http://127.0.0.1:8000/` 用真实 Chrome（无头 + SwiftShader WebGL2）加载并模拟点击 / 键盘，共执行 3 轮。
8. `docker compose -f compose.yaml config -q` 与 `-f compose.yaml -f compose.local.yaml config -q`。
9. 尝试启动 Docker Desktop 验证容器构建 —— 被沙箱安全策略拦截（`wsl.exe` 被禁止），未执行容器构建。

## 6. 测试结果

| 测试 | 结果 | 关键数据 |
|---|---|---|
| 后端自动化测试 | **37 passed**（完整运行） | 约 55–90 秒；覆盖 API / 会话 / 隔离 / 去重 / 限流 / 记忆 / 关系 / 世界模拟 / 事件 / 持久化 / WebSocket / LLM 路径与降级 / 预算 |
| 数据校验 | **0 errors** | 7 角色、8 事件、26 社交对话、5 场景导航图连通 |
| 资源校验 | **0 errors** | 50 个资源文件 |
| Godot 导入 / 编译 | **通过** | 无 SCRIPT ERROR / Parse Error |
| 桌面自动流程 | **通过** | 24 张真实运行截图 |
| Web 导出 | **通过** | 约 40MB（wasm 31MB、pck 9.8MB、js 277KB） |
| Chrome 浏览器实测 | **通过** | canvas → 标题（中文正常）→ PLAY → 同源会话 / 世界 / WS 已连接 → 键盘移动 → 手机（消息 / 好友 / 新闻）→ 关系 → 事件；console 仅 3 条 SwiftShader 性能警告，无脚本错误；`browser_report.json` `ok: true` |
| Docker Compose 配置 | **通过** | `docker compose config -q`（标准与 local 覆盖） |
| Docker 容器运行 | **未测试** | 沙箱阻止 WSL，守护进程不可用 |

完整用例表、验收标准对照、性能数据与未测试项见 [TESTING.md](TESTING.md)。

## 7. Web 构建结果

```text
build/web/
├── index.html                      5.4 KB
├── index.js                      277 KB
├── index.wasm                     31 MB   (32,012,415 bytes, application/wasm)
├── index.pck                     6.6 MB   (6,724,960 bytes；含 zpix.ttf 4.68MB 未压缩字体)
├── index.png / index.icon.png / index.apple-touch-icon.png
├── index.audio.worklet.js / index.audio.position.worklet.js
└── 总计约 40 MB（合并版新增标题页贴图后略超 40MB 软目标）
```

- 预设：`name="Web"`、`variant/thread_support=false`、`variant/extensions_support=false`、`export_filter="all_resources"`、`include_filter="data/*.json"`、`html/canvas_resize_policy=2`。
- 另提供发布包 `dist/neon-town-web-1.0.0.zip`（15.6MB，已纳入仓库）。
- 构建命令：`GODOT_BIN=<godot> bash tools/export_web.sh` 或 `make build-web`；失败时返回非零退出码。

## 8. 实际运行截图

- 桌面版（Godot 4.8 真实窗口运行）：`docs/screenshots/desktop/`
  - `01_title` 标题页；`02_town_play` 小镇主街（18:46，居民在广场）；`03_town_walk` 按键移动后；`04_dialogue_open` 对话打开；`05_dialogue_reply` 回复与逐字显示；`06_dialogue_memory` 记忆写入（✓ 已记住）；`07–10_inspector_*` Agent 观察器四个标签；`11_relationships` 关系网络；`12_phone_messages` 手机消息（含 NPC 主动消息）；`13_phone_news` 日报与新闻；`14_phone_tasks` 任务；`15_phone_map` 地图；`16_events` 事件面板；`17_settings` 设置；`18_observe_overview` 观察模式全景与统计；`19_observe_follow` 跟随居民；`20_observe_inspector` 观察模式打开观察器；`21_scene_cafe / office / bar / apartment` 四个室内场景。
- Web 版（真实 Chrome 无头 WebGL2）：`docs/screenshots/web/`
  - `web_01_title`（中文正常、Demo Mode · 7 Residents、资源加载完成）；`web_02_after_play`（进入游戏，HUD / 小地图 / 已连接）；`web_03_after_walk`；`web_04_phone_messages`；`web_05_phone_friends`；`web_06_phone_news`；`web_07_relationships`；`web_08_events`；`browser_report.json`。

## 9. 当前项目运行命令

```bash
# 后端（本地开发）
cd backend
DATABASE_URL="sqlite+aiosqlite:///./data/town.db" APP_ENV=development DEBUG=true SESSION_COOKIE_SECURE=false \
../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 浏览器访问 Web 版（后端同源托管 build/web）
#   http://127.0.0.1:8000/

# 桌面版（Godot）
godot --path helloagents-ai-town

# 测试 / 校验 / 导出 / 部署
cd backend && ../.venv/Scripts/python.exe -m pytest -q
python tools/validate_data.py && python tools/validate_assets.py
GODOT_BIN=<godot> bash tools/export_web.sh
python tools/browser_check.py <输出目录> http://127.0.0.1:8000/
```

## 10. 服务器部署步骤

1. 准备 Ubuntu 22.04/24.04 服务器（2 核 4G 推荐），安装 Docker Engine、Docker Compose Plugin、Git；域名解析到服务器 IP；安全组放行 80/443。
2. `git clone <仓库> /opt/neon-town && cd /opt/neon-town`。
3. `cp .env.example .env`，修改 `SITE_ADDRESS=你的域名`、`PUBLIC_ORIGIN=https://你的域名`；按需填写 `LLM_*`（不填为 Demo 模式）；生产保持 `APP_ENV=production`、`DEBUG=false`、`SESSION_COOKIE_SECURE=true`。
4. 构建 Web：`make build-web`（需 Godot 4.x + Export Templates），或将 `dist/neon-town-web-1.0.0.zip` 解压到 `build/web/`。
5. `docker compose config -q` → `docker compose up -d --build`（或 `bash deploy/deploy.sh`）。
6. `docker compose ps`、`docker compose logs -f backend`、`curl https://你的域名/api/health`。
7. 已有 Nginx / 宝塔占用 80/443 时：`docker compose -f compose.yaml -f compose.local.yaml up -d --build`（仅监听 `127.0.0.1:18080`），由现有反代转发 `/api/`、`/ws/`（需 Upgrade 头）与 `/`；不改动现有服务配置。
8. 运维：`bash deploy/update.sh` 更新；`bash deploy/backup.sh` 一致性备份；`bash deploy/restore.sh <备份文件>` 恢复；`docker compose restart` 后世界从最近存档恢复。

详细步骤与 Nginx 示例见 [DEPLOYMENT.md](DEPLOYMENT.md)。

## 11. 环境变量说明

完整清单与默认值见 `.env.example` 与 [DEPLOYMENT.md](DEPLOYMENT.md) 第 5 节。要点：

- **应用**：`APP_NAME`、`APP_ENV`、`DEBUG`、`SITE_ADDRESS`（Caddy 站点地址）、`PUBLIC_ORIGIN`（同源白名单）。
- **数据库**：`DATABASE_URL`（容器 `sqlite+aiosqlite:////data/town.db`；本地 `sqlite+aiosqlite:///./data/town.db`）。
- **LLM**：`LLM_ENABLED`、`LLM_PROVIDER`、`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`、`LLM_TEMPERATURE`、`LLM_MAX_TOKENS`、`LLM_TIMEOUT_SECONDS`、`LLM_MAX_CONCURRENCY`、可选 `LLM_INPUT_PRICE_PER_MILLION` / `LLM_OUTPUT_PRICE_PER_MILLION`。
- **成本 / 限流**：`LLM_DAILY_REQUEST_LIMIT`(300)、`LLM_DAILY_INPUT_TOKEN_LIMIT`(400000)、`LLM_DAILY_OUTPUT_TOKEN_LIMIT`(80000)、`SESSION_CHAT_PER_MINUTE`(6)、`SESSION_CHAT_PER_HOUR`(50)、`IP_CHAT_PER_MINUTE`(12)、`MAX_MESSAGE_LENGTH`(300)。
- **世界**：`WORLD_MODE`、`WORLD_TIME_SCALE`(60)、`WORLD_TICK_INTERVAL_SECONDS`(1)、`WORLD_PAUSE_WHEN_IDLE`(true)、`WORLD_IDLE_TIMEOUT_SECONDS`(300)、`WORLD_SAVE_INTERVAL_SECONDS`(60)、`NPC_SOCIAL_INTERVAL_SECONDS`(180)、`NPC_PLAN_INTERVAL_SECONDS`(300)；另有初始时间 / 天气、事件与天气检查间隔、NPC 速度、行为保留天数等可选项（`backend/app/config.py`）。
- **会话**：`SESSION_TTL_HOURS`(24)、`SESSION_COOKIE_SECURE`(生产 true)。
- **日志**：`LOG_LEVEL`、`LOG_CHAT_CONTENT`(false)。

## 12. 已知问题

1. **容器未实际运行**：沙箱阻止 `wsl.exe`，Docker Desktop 后端启动后退出；`docker compose up --build`、健康检查、`deploy.sh`、`backup.sh`、`restore.sh` 的真实执行未验证（配置已通过 `docker compose config -q`）。
2. **真实大模型未联调**：无 API Key；LLM 路径仅通过桩适配器单测。不同兼容服务的 JSON 遵循度可能不同，必要时调整 `prompts/dialogue.txt` 或 `validate_dialogue_output()`。
3. **浏览器兼容性仅测桌面 Chrome（无头 SwiftShader）**：未测 Edge / Firefox / Safari / 移动端；Web 版在软件渲染下 UI 响应偏慢，不代表真实 GPU 设备表现。
4. **移动端触控未真机验证**。
5. **字体未子集化 / 贴图未压缩**：为保证 Web 中文显示，`zpix.ttf` 未压缩进入 pck（4.68MB），叠加合并版新增标题页贴图后 pck 为 9.8MB、整体约 40MB，略超 40MB 软目标。
6. **NPC 日记未在每日切换时批量写入**：`reflection.py` 与 `NPCAgentImpl.reflect()`、`/api/v1/diaries` 已可用；每日 0 点目前写入小镇日报新闻。
7. **自动巡游 / 摄像机拖动缩放未做自动化断言**，仅有代码实现与界面接入。
8. **性能指标未压测**（首屏、帧率、并发 10 人、P95、内存）。
9. **NPC 自动交流与事件为真实时间冷却驱动**：演示中若想更频繁看到社交 / 事件，可降低 `NPC_SOCIAL_INTERVAL_SECONDS`、`WORLD_EVENT_CHECK_SECONDS`。
10. **桌面端仅 Windows 实测**；`build/web` 已随仓库提供，但未提交 Git（工作区未初始化 Git 仓库）。

## 13. 后续扩展建议

1. **部署验证**：在允许 Docker 的 Linux 服务器上完成一次完整部署、HTTPS、备份恢复与 `docker compose restart` 演练。
2. **真实模型接入**：配置兼容服务后回归人格 / 记忆 / 隔离测试；可把 `planner.validate_llm_plan` 接入低频复杂情境规划（如事件后的临时计划），并把 NPC 日记 / 日报改为可选 LLM 生成（带预算与校验）。
3. **体积与性能**：对 `zpix.ttf` 做子集化（仅保留用到的字符）或改用 WOFF2；按场景拆分资源包；首屏优先加载标题资源、进入游戏后再加载室内背景。
4. **内容扩展**：新增居民 / 建筑 / 室内 / 事件均为数据驱动（`tools/gen_data.py` + `tools/art/layout.py` + 生成器），可继续扩展 AI 研究中心、诊所、地铁站内部场景与更多居民。
5. **玩法扩展**：玩家任务系统增加更多可完成目标与奖励（信用点）、NPC 委托、更多礼物与偏好匹配、机械猫收集闪亮物品的小事件。
6. **可观测性**：接入结构化日志与简单指标（tick 耗时、WS 连接数、LLM 用量日汇总展示在观察模式中）。
7. **多语言**：当前为简体中文；如需英文，可抽出 UI 文案表并为字体增加拉丁字形优化。

---

### 交付物清单对照（规范 §37）

| 交付物 | 状态 |
|---|---|
| Godot 完整源代码 | ✅ `helloagents-ai-town/` |
| Python 完整源代码 | ✅ `backend/` |
| NPC 配置文件 | ✅ `backend/data/characters/*.yaml`（7 份） |
| 原创角色美术 | ✅ 8 套精灵表 + 8 张头像（`tools/art/generate_characters.py`） |
| 原创地图资源 | ✅ 小镇 2048×1536 + 4 个室内（`generate_town.py` / `generate_interiors.py`） |
| UI 资源 | ✅ 标题视差三层、图标、特效贴图（`generate_effects.py`） |
| 音效与授权说明 | ✅ 4 BGM + 5 环境音 + 7 音效；`docs/ASSETS.md` |
| 数据库初始化 | ✅ `init_db()` + 迁移表 + 初始世界 / 新闻 / 关系 / 记忆 |
| HelloAgents 适配器 | ✅ `backend/app/agents/helloagents_adapter.py`（真实 `hello-agents==1.0.0`） |
| Mock 演示模式 | ✅ `backend/app/services/mock_llm.py` + 7 份人格语料 |
| Web 导出配置 | ✅ `export_presets.cfg`（Web，单线程） |
| Web 构建脚本 | ✅ `tools/export_web.sh` / `make build-web` |
| Web 部署包 | ✅ `build/web/` + `dist/neon-town-web-1.0.0.zip` |
| Dockerfile / compose.yaml / Caddyfile / .env.example | ✅ |
| deploy.sh / update.sh / backup.sh / restore.sh | ✅（未实际运行，见已知问题） |
| README.md / AGENTS.md / DEVELOPMENT.md / PROGRESS.md | ✅ |
| API.md / DEPLOYMENT.md / ASSETS.md / TESTING.md | ✅ `docs/` |
| 实际运行截图 | ✅ `docs/screenshots/desktop`（24）+ `docs/screenshots/web`（8） |
| 已知问题清单 | ✅ 本报告第 12 节、`PROGRESS.md` |
| 最终测试报告 | ✅ `docs/TESTING.md` + 本报告 |
