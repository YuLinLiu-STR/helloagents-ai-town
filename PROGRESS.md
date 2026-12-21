# 开发进度（PROGRESS）

## 当前阶段

Phase 5 已完成（Web 优化、部署配置、文档与验收）；容器实际启动因本机沙箱限制未能执行，详见「已知问题」。

## 已完成

### Phase 0：项目初始化与技术验证
- [x] 检查工作区与工具链（Python 3.12.10、Godot 4.8-stable、Docker 29.7.2 CLI、Git 2.56）
- [x] 确认真实 HelloAgents 接口（`hello-agents==1.0.0`：`HelloAgentsLLM.invoke()` → `LLMResponse`）
- [x] 创建项目目录（backend / helloagents-ai-town / deploy / tools / docs）
- [x] 配置 Python 虚拟环境并锁定依赖版本（`backend/requirements.txt`）
- [x] FastAPI 健康检查 `/api/health`
- [x] SQLite 异步初始化、WAL、busy_timeout、版本迁移表
- [x] 配置管理 `app/config.py`（全部环境变量生效）
- [x] Godot 基础场景与资源导入
- [x] Web 导出验证（Godot 4.8，单线程，约 40MB）
- [x] 浏览器请求后端验证（真实 Chrome：会话、世界、WebSocket、面板 API）
- [x] Docker Compose / Dockerfile / Caddyfile / .env.example（`docker compose config -q` 通过）

### Phase 1：高质量像素游戏场景
- [x] 美术调色板（`tools/art/palette.py`，遵循规范配色）
- [x] 原创像素美术：7 位居民 + 玩家精灵表（32×48，4 方向 × 待机 4 帧 / 行走 6 帧）、8 张 128×128 头像
- [x] 启动页面（视差天际线、雨滴、动态霓虹、真实资源加载进度、AI 状态）
- [x] 小镇主街 2048×1536（10 栋建筑、两条商业街、广场喷泉、运河与两座桥、旧城区、地铁站、街灯 / 行道树 / 广告牌 / 售货机 / 电缆）
- [x] 室内场景：NEON TECH 办公室、猫咪咖啡厅、玩家公寓、MOON 地下酒吧（含家具、发光层、动态灯光）
- [x] 行走 / 待机动画、玩家八方向移动、碰撞滑动（可行走区域 + 家具阻挡）
- [x] 摄像机平滑跟随与边界限制
- [x] 场景切换（淡入淡出、出生点、出口提示）
- [x] 昼夜系统（CanvasModulate 五时段 + 天气修正 + 事件修正）
- [x] 霓虹辉光叠加层 + PointLight2D 动态灯光
- [x] 雨天气效果（CPUParticles2D 雨滴，随摄像机移动）
- [x] HUD（时间 / 天气 / 地点 / 能量 / 信用点 / 小地图 / 模式切换 / 快捷菜单 / 交互提示 / 事件横幅）
- [x] 程序化原创 BGM ×4、环境音 ×5、音效 ×7
- [x] 桌面运行截图 24 张（`docs/screenshots/desktop/`）

### Phase 2：AI NPC 对话
- [x] HelloAgents 适配器（真实 SDK + HTTP 直连降级）
- [x] 大模型接口（OpenAI 兼容，httpx）
- [x] 角色人格配置（7 份 YAML：人格五维、特质、喜恶、目标、说话风格、日程、Mock 语料）
- [x] 玩家游客会话（HttpOnly + SameSite=Lax Cookie，24h 过期清理）
- [x] NPC 交互检测（距离检测 + `[E] 交谈` 提示）
- [x] 对话界面 NEURAL LINK（头像、心情、关系、逐字显示、点击跳过、快捷回复、输入法友好、防重复提交）
- [x] 自由输入、短期上下文（最近 10 条）
- [x] 长期记忆（关键词 / 标签检索、评分公式、Top-5、去重合并、100 条上限、会话隔离）
- [x] 好感度变化（多维关系、信号规则、每日上限、重复衰减、方向性）
- [x] AI 服务状态（AI Online / Demo Mode / Reconnecting）
- [x] Mock 模式（人格化回复、记忆复述、姓名 / 偏好 / 赠礼提取、不友好检测）
- [x] 调用额度限制（会话分钟 / 小时、IP 分钟、全站每日请求 / 输入 / 输出 token、并发信号量）
- [x] 请求去重（`request_id` 唯一约束 + 重放返回原响应）
- [x] NPC 主动消息（满足关系与互动条件、4 小时冷却）

### Phase 3：自主世界模拟
- [x] 世界时间（1 现实秒 = 1 游戏分钟，初始第 1 天 18:30 晴转小雨）
- [x] 天气控制（clear / cloudy / light_rain / heavy_rain 马尔可夫转移 + 事件覆盖）
- [x] NPC 日程（7 位居民完整日程，跨场景执行）
- [x] NPC 基础属性（精力 / 饥饿 / 压力 / 幸福 / 社交需求 / 金钱）
- [x] 行为优先级（事件 → 生理需求 → 日程 → 自由活动）
- [x] NPC 自动移动（全栅格导航图 Dijkstra 路径、跨场景多段行程、位置平滑插值）
- [x] 建筑跨场景逻辑（门 → 室内 → 室内点位；离开室内回小镇）
- [x] 家具 / 点位交互（工作、喝咖啡、用餐、阅读、休息、充电、演奏、开会、查看等）
- [x] NPC 自动交流（同场景距离判定、对话库、气泡推送、公共关系 + 公共记忆、全局冷却）
- [x] WebSocket（world.snapshot / world.time / world.weather / world.event_started / world.event_ended / npc.action / npc.position / npc.emotion / npc.speech / system.heartbeat / system.status）
- [x] 网络重连（1/2/4/8/16/30 秒退避 + 重连后重新同步 + HTTP 轮询降级）
- [x] 世界状态持久化（world_state / npc_states / 事件 / 记忆 / 关系 / 动作日志；重启恢复）
- [x] 空闲世界暂停（无访客 300 秒后保存并暂停，有访问自动恢复）
- [x] Agent 观察器（状态 / 记忆 / 日程 / 关系 / 行为记录，3 秒自动刷新）
- [x] 行为记录（开始 / 完成 / 失败 / 取消 / 中断，写入 npc_actions）

### Phase 4：观察模式与特色展示
- [x] PLAY / OBSERVE 模式切换（不重置世界状态）
- [x] 自由观察摄像机（鼠标拖动、滚轮缩放 0.8–3.4、WASD 平移、点击 NPC）
- [x] 点击 NPC 查看状态、双击打开 Agent 面板
- [x] 跟随指定 NPC、跨场景跟随（进入建筑自动切换场景）
- [x] 世界状态实时统计（居民 / 工作 / 移动 / 休息 / 交流 / 事件 / 今日行动 / 今日社交 / AI 服务）
- [x] 实时公共事件记录（LIVE EVENTS + 历史事件面板）
- [x] 自动镜头巡游（全景 → 跟随移动居民 → 进入建筑 → 观察工作 → 交流 → Agent 面板 → 社会关系 → 全景；手动操作暂停、再次点击恢复）
- [x] Agent 状态可视化（HUD 状态、头顶名字 / 情绪 / 行为标签、气泡、观察器）
- [x] 玩家公寓、地下酒吧、手机系统、社会关系网络图、动态世界事件 ×8、小镇日报、NPC 日记、机械猫互动、个人任务、特殊动作（演奏 / 睡眠 / 充电 / 修理等）
- [x] NPC 日记接口（公共 / 私人隔离）与日报接口

### Phase 5：Web 优化与服务器部署
- [x] Web 资源优化（约 40MB：wasm 31MB + pck 9.8MB + js 277KB）
- [x] Web 资源加载进度（真实 `ResourceLoader.load_threaded_request` 进度）
- [x] 桌面 Chrome 实测通过（WebGL2 / 单线程，`tools/browser_check.py`）
- [x] 移动端基本支持（虚拟摇杆、触摸交互按钮、触摸检测、自适应布局）——未在真机测试
- [x] 网络重连与 HTTP 轮询降级
- [x] API 限流、成本控制、数据清理（过期会话 300 秒维护任务、行为记录保留 7 天）
- [x] 健康检查
- [x] Docker 镜像 / Docker Compose / Caddyfile / HTTPS 配置（配置校验通过，容器构建未能在本机执行）
- [x] 一键部署、备份、恢复、自动更新脚本
- [x] 自动化测试（37 个用例全部通过）
- [x] 项目 README、AGENTS、DEVELOPMENT、docs/*
- [x] 最终验收报告（docs/FINAL_REPORT.md）

## 正在进行

- （无）

## 待完成 / 后续可做

- [ ] 在可运行 Docker 的 Linux 服务器上实际执行 `docker compose up -d --build`、HTTPS 证书签发与备份恢复演练（本机沙箱阻止 WSL，Docker 守护进程无法启动）
- [ ] 使用真实大模型 API Key 进行线上对话质量回归（已用桩适配器验证完整 LLM 路径与降级）
- [ ] Firefox / Safari / Edge / Android Chrome / iOS Safari 浏览器兼容性测试
- [ ] 移动端真机触控体验调优
- [ ] 性能指标压测（首屏加载、帧率、并发 10 人、P95 延迟）

## 测试记录

| 测试项目 | 状态 | 说明 |
|---|---|---|
| 后端 pytest（37 用例） | 已通过 | 完整运行 37 passed（约 55–90 秒） |
| 数据配置校验 `validate_data.py` | 已通过 | 7 角色 / 8 事件 / 26 社交对话 / 0 errors；所有场景导航图连通 |
| 资源校验 `validate_assets.py` | 已通过 | 50 个资源文件，0 errors |
| Godot 资源导入 `--import` | 已通过 | 无 SCRIPT ERROR / Parse Error |
| Godot 无头启动检查 | 已通过 | `--headless --quit-after 5` 无错误输出 |
| 桌面端完整流程（autopilot） | 已通过 | 24 张真实运行截图，含移动、对话、记忆、观察器、手机、关系、观察模式、4 个室内场景 |
| Godot Web 导出 | 已通过 | `tools/export_web.sh` 成功，约 40MB（wasm 31MB / pck 9.8MB） |
| Chrome 无头 Web 实测 | 已通过 | 标题 → PLAY → 移动 → 手机（消息 / 好友 / 新闻）→ 关系 → 事件，console 无脚本错误 |
| Docker Compose 配置校验 | 已通过 | `compose.yaml` 与 `compose.local.yaml` 合并后 `docker compose config -q` 通过 |
| Docker 容器构建与启动 | 未测试 | 本机沙箱阻止 `wsl.exe`，Docker Desktop 无法启动 |
| 真实大模型调用 | 未测试（需密钥） | 已用桩适配器验证 LLM 合法输出 / 非法输出降级 / 超时降级 / 预算并发 |
| HTTPS / 域名 / Caddy 证书 | 未测试 | 无公网服务器与域名 |
| 备份 / 恢复脚本 | 未测试 | 依赖 Docker 容器运行；逻辑使用 SQLite Online Backup API |
| 其他浏览器与移动端 | 未测试 | 仅验证桌面 Chrome（无头 SwiftShader）与桌面 Godot 窗口 |

## 已知问题

1. 本机无法启动 Docker 守护进程（沙箱安全策略阻止 WSL），因此容器构建、启动、备份 / 恢复脚本未实际执行；配置与脚本已按规范编写并通过 `docker compose config` 校验。
2. 未配置真实大模型密钥，`AI Online` 模式仅通过桩适配器完成单元级验证，未做真实服务联调。
3. Web 版在无头 Chrome 的软件渲染（SwiftShader）下 UI 响应偏慢（属测试环境限制）；硬件 GPU 浏览器未实测帧率。
4. 移动端虚拟摇杆与触摸交互按钮已实现，但未在真机验证。
5. 天气 / 事件 / 社交按真实时间冷却，连续快速推进时间的调试需注意测试隔离（见 `AGENTS.md`）。
6. `build/web/index.pck` 中字体未压缩（4.68MB）以规避 Web 字体加载问题；若需进一步压缩体积，可改用字体子集化工具。
7. 观察模式下若手动在居民列表中点击位于其他场景的居民，会切换到对应场景并跟随；自动巡游的「跟随进入建筑」依赖 NPC 实时移动，若居民长时间不动，镜头会停留至下一镜头。

## 当前运行方式

```bash
# 后端（本地开发）
cd backend
DATABASE_URL="sqlite+aiosqlite:///./data/town.db" APP_ENV=development SESSION_COOKIE_SECURE=false \
../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 浏览器打开 http://127.0.0.1:8000/（Web 版，同源）
# 或运行桌面版：godot --path helloagents-ai-town
# 测试：cd backend && ../.venv/Scripts/python.exe -m pytest -q
```

## 下一步计划

1. 在 Linux 服务器上用真实域名执行 `bash deploy/deploy.sh`，验证 Caddy 自动 HTTPS、容器健康检查、`backup.sh` / `restore.sh`。
2. 配置真实大模型，回归 36.1 人格测试与 36.2 / 36.3 记忆与隔离测试的在线版本。
3. 视需要引入字体子集化与更细的 Web 资源分包，进一步压缩首屏加载时间。
4. 增加更多居民 / 建筑 / 事件（数据驱动扩展），并评估将 LLM 规划建议接入 NPC 复杂情境决策。
