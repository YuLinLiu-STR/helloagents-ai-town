# NEON TOWN · 霓虹小镇

> HelloAgents AI Town — 一个拥有独立人格、长期记忆、自主行为与社会关系的 AI 像素赛博小镇。
>
> **A Living World Powered by AI Agents.**

![标题界面](docs/screenshots/desktop/01_title.png)

## 这是什么

NEON TOWN 是一款可以直接在浏览器里游玩的 2D 像素赛博朋克小镇：7 位居民（6 位人类 / 机器人 + 1 只机械猫 Pixel）由后端世界引擎统一驱动，按照自己的日程工作、喝咖啡、散步、社交，对天气与突发事件做出反应；你可以操控旅行者走进小镇，与居民自由聊天——他们会记住你的名字、喜好与共同经历——也可以切换到 **OBSERVE 观察模式**，以上帝视角看这座小镇自己运转。

- **PLAY 玩家模式**：WASD 移动，按住 Shift 跑步。靠近居民、门或物品后按 E 交互，按 Esc 结束交谈。也可以送礼物、看手机、做任务。
  - 触屏上轻推摇杆步行，推到外圈跑步。耐力按实际跑动距离消耗，步行或停下即可恢复，休息时恢复更快。
  - 耐力耗尽后会喘气并减速，恢复至 30 点就能继续跑。耐力和原有精力单独计算，进出室内会保留耐力。
  - 撞到居民会触发各自的反应。居民和门靠得很近时，可调整面朝方向，按画面中的提示交互。
- **OBSERVE 观察模式**：自由摄像机（拖动 / 滚轮缩放 / WASD 平移）、点击选中居民、跨场景跟随、自动镜头巡游、实时世界统计与公共事件流。
- **Agent 观察器**：查看任一居民的真实状态、记忆（公共 + 仅属于你的私人记忆）、日程、社会关系、行为记录与决策原因。
- **AI 对话**：支持真实大模型（OpenAI 兼容接口，通过真实安装的 `hello-agents` SDK 调用）；没有 API Key 时自动进入 **Demo 模式**，由人格化规则引擎生成回复，并明确标注来源。
- **多游客隔离**：所有游客共享同一座小镇的时间、天气、居民行为与公共事件；私人对话、私人记忆、关系、消息、任务按会话 Cookie 严格隔离。
- **Web 优先**：Godot 4.8 Web 导出（单线程 / Compatibility / WebGL2），同源访问后端，浏览器打开即玩。

| 小镇主街（PLAY） | 观察模式 |
|---|---|
| ![小镇](docs/screenshots/desktop/02_town_play.png) | ![观察模式](docs/screenshots/desktop/18_observe_overview.png) |
| **AI 对话（NEURAL LINK）** | **Agent 观察器** |
| ![对话](docs/screenshots/desktop/05_dialogue_reply.png) | ![观察器](docs/screenshots/desktop/07_inspector_status.png) |
| **社会关系网络** | **手机 NEON OS** |
| ![关系](docs/screenshots/desktop/11_relationships.png) | ![手机](docs/screenshots/desktop/12_phone_messages.png) |
| **猫咪咖啡厅** | **NEON TECH 办公室** |
| ![咖啡厅](docs/screenshots/desktop/21_scene_cafe.png) | ![办公室](docs/screenshots/desktop/21_scene_office.png) |
| **真实 Chrome 中运行的 Web 版** | **Web 版手机与关系面板** |
| ![Web](docs/screenshots/web/web_02_after_play.png) | ![Web 关系](docs/screenshots/web/web_07_relationships.png) |

> 以上截图均为实际运行中的游戏截取：桌面版由 `scripts/autopilot.gd` 真实操作游戏流程后保存（`docs/screenshots/desktop/`），Web 版由 `tools/browser_check.py` 驱动真实 Chrome（WebGL2）加载 `build/web` 并模拟点击/键盘后截取（`docs/screenshots/web/`）。

## 目录结构

```text
.
├── AGENTS.md                 # 给 AI 开发者的仓库约定
├── DEVELOPMENT.md            # 本地开发指南
├── PROGRESS.md               # 分阶段开发进度与测试记录
├── README.md
├── LICENSE                   # MIT（代码）；字体等第三方资源见 docs/ASSETS.md
├── .env.example              # 全部环境变量示例（含说明）
├── compose.yaml              # Docker Compose（backend + caddy）
├── compose.local.yaml        # 80/443 被占用时的本机端口覆盖（127.0.0.1:18080）
├── Makefile
├── backend/                  # FastAPI 后端（Python 3.12）
│   ├── app/
│   │   ├── main.py           # 应用入口 / 生命周期 / 安全中间件
│   │   ├── config.py         # pydantic-settings 配置
│   │   ├── dependencies.py   # 会话、同源校验、错误类型
│   │   ├── api/              # health / sessions / world / npcs / dialogue / relationships / events / websocket
│   │   ├── agents/           # NPCAgent、HelloAgents 适配器、对话、反思、工具、感知、规划
│   │   ├── simulation/       # 世界引擎、NPC 系统、事件系统、天气、时间、地点图、关系系统
│   │   ├── memory/           # 记忆管理、检索、评分
│   │   ├── services/         # LLM 服务与预算、Mock LLM、限流、会话、广播
│   │   ├── database/         # SQLAlchemy 2.x 异步模型、连接、仓储
│   │   └── schemas/          # Pydantic v2 模型
│   ├── data/                 # 角色 / 事件 / 地点图 / 情境对话库（YAML）
│   ├── prompts/              # dialogue / planning / social / reflection 提示词
│   ├── tests/                # pytest 自动化测试（37 个用例）
│   ├── requirements.txt / requirements-dev.txt
│   └── Dockerfile
├── helloagents-ai-town/      # Godot 4.8 客户端（GDScript）
│   ├── project.godot / export_presets.cfg
│   ├── autoload/             # EventBus / GameManager / AudioManager / NetworkManager / WorldState / SceneManager
│   ├── scenes/               # main / boot / world / interiors / characters / effects / ui
│   ├── scripts/              # 玩家、NPC、摄像机、自动巡游、UI、自动截图
│   ├── resources/themes/     # 默认主题（Zpix 中文像素字体，Web 中文显示必需）
│   ├── data/town_layout.json # 场景布局 / 碰撞 / 交互点（由 tools/art/layout.py 生成）
│   └── assets/               # 原创像素美术、头像、字体、BGM/环境音/音效
├── tools/
│   ├── art/                  # 原创美术 / 音频生成器（layout / characters / town / interiors / effects / audio）
│   ├── gen_data.py           # 生成角色 / 事件 / 关系 / 社交对话 YAML
│   ├── export_web.sh         # Godot Web 导出脚本（make build-web）
│   ├── fetch_web_templates.py# 按需从官方 tpz 中提取 Web 模板（开发机辅助）
│   ├── browser_check.py      # 真实 Chrome 无头验证 Web 版本（CDP）
│   ├── validate_assets.py / validate_data.py
├── deploy/                   # Caddyfile / deploy.sh / update.sh / backup.sh / restore.sh
├── build/web/                # Web 导出产物（index.html / .js / .wasm / .pck）
├── dist/neon-town-web-1.0.0.zip  # Web 发布包（可直接解压到 build/web）
└── docs/                     # ARCHITECTURE / API / GAME_DESIGN / DEPLOYMENT / ASSETS / TESTING / TROUBLESHOOTING / FINAL_REPORT + 截图
```

## 快速开始

### 方式 A：本地开发（Windows / macOS / Linux）

前置：Python 3.11 或 3.12（推荐 3.12）、Godot 4.x（仅重新导出 Web 时需要）。

```bash
# 1) 后端依赖
python -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt     # Windows: .venv\Scripts\python.exe ...

# 2) 启动后端（本地开发请覆盖数据库路径；仓库根目录的 .env 面向 Docker）
cd backend
DATABASE_URL="sqlite+aiosqlite:///./data/town.db" APP_ENV=development DEBUG=true \
SESSION_COOKIE_SECURE=false ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 3) 浏览器打开 http://127.0.0.1:8000/  （若 build/web 存在，后端会直接托管 Web 版）
#    或用 Godot 编辑器打开 helloagents-ai-town/ 按 F5 运行桌面版（默认连接 http://127.0.0.1:8000）
```

不配置任何 API Key 时自动以 **Demo 模式** 运行全部功能（对话由人格化规则引擎生成，明确标记为 `demo`）。

### 方式 B：Docker Compose（服务器部署）

```bash
cp .env.example .env          # 修改 SITE_ADDRESS / PUBLIC_ORIGIN（真实域名）与可选的 LLM 配置
make build-web                # 需要 Godot 4.x + Export Templates；或直接把 dist/neon-town-web-1.0.0.zip 解压到 build/web/
docker compose up -d --build  # 或 bash deploy/deploy.sh
curl https://你的域名/api/health
```

80/443 已被其他服务（Nginx / 宝塔等）占用时，使用 `compose.local.yaml`（仅监听 `127.0.0.1:18080`），详见 [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)。

### 启用真实大模型（可选）

```env
LLM_ENABLED=true
LLM_BASE_URL=https://你的OpenAI兼容服务/v1
LLM_API_KEY=sk-...
LLM_MODEL=你的模型名
```

后端通过真实安装的 `hello-agents==1.0.0` 的 `HelloAgentsLLM.invoke()` 调用；若 SDK 调用异常会降级为直接 HTTP 调用同一兼容接口；模型超时、输出格式异常、超出全站每日预算时自动回退到 Demo 回复（响应中 `source="demo"`、`degraded=true`），界面显示 `Demo Mode`。所有调用（含重试）计入 `llm_usage` 表并受每日请求 / 输入 token / 输出 token 三重预算与并发上限约束。

## 常用命令

| 命令 | 说明 |
|---|---|
| `make test` / `cd backend && pytest -q` | 运行后端自动化测试（37 个用例，不调用真实付费模型） |
| `make validate` | 校验美术资源与数据配置（角色日程、事件、对话库、导航连通性） |
| `make art` | 重新生成全部原创像素美术、头像、音频与布局数据 |
| `make build-web` / `bash tools/export_web.sh` | 导出 Godot Web 版本到 `build/web`（可设 `GODOT_BIN=...`） |
| `python tools/browser_check.py <输出目录> <URL>` | 用真实 Chrome（无头 + WebGL2）加载 Web 版并模拟操作 |
| `make up` / `make down` / `make logs` | Docker Compose 启动 / 停止 / 查看日志 |
| `bash deploy/deploy.sh` | 一键部署（检查 Docker、.env、端口、Web 资源、健康检查） |
| `bash deploy/backup.sh` / `bash deploy/restore.sh <file>` | SQLite 一致性备份 / 恢复 |

## 文档索引

- [docs/FINAL_REPORT.md](docs/FINAL_REPORT.md) — 最终交付报告（已完成 / 未完成 / 测试结果 / 已知问题 / 扩展建议）
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — 系统架构、世界引擎、Agent、记忆与关系、安全设计
- [docs/API.md](docs/API.md) — REST / WebSocket 接口说明
- [docs/GAME_DESIGN.md](docs/GAME_DESIGN.md) — 世界观、角色、地图、日程、事件、UI 与交互
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — 服务器部署、HTTPS、运维、备份恢复
- [docs/ASSETS.md](docs/ASSETS.md) — 美术 / 音频 / 字体来源与授权说明
- [docs/TESTING.md](docs/TESTING.md) — 测试环境、结果表、已知问题、未测试项
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — 常见问题排查

## 许可与致谢

- 项目代码：MIT License（见 `LICENSE`）。
- 美术、音乐、音效：全部由 `tools/art/` 脚本程序化生成的原创素材，无第三方商业素材。
- 中文字体：[Zpix 最像素](https://github.com/SolidZORO/zpix-pixel-font)（SIL Open Font License 1.1）。
- 引擎：[Godot Engine 4.8](https://godotengine.org/)（MIT）；智能体框架：[hello-agents 1.0.0](https://pypi.org/project/hello-agents/)。
- 本项目为展示用途，目标并发 1～10 人；AI 生成内容可能存在错误，请勿输入真实身份等敏感信息。
