# 测试报告（TESTING）

## 测试环境

- 操作系统：Windows 11（Git Bash 环境，工作区 `<workspace>`）
- Godot 版本：4.8.stable.official.6b1d9928d（Compatibility / OpenGL 3.3，NVIDIA GeForce RTX 5060 Laptop GPU 窗口运行；Web 导出为单线程 WebGL2）
- Python 版本：3.12.10（venv：FastAPI 0.115.6 / SQLAlchemy 2.0.36 / aiosqlite 0.20.0 / pydantic 2.10.4 / hello-agents 1.0.0 / pytest 8.3.4 / pytest-asyncio 0.25.0）
- 浏览器版本：Google Chrome（无头模式 `--headless=new` + `--use-angle=swiftshader --enable-unsafe-swiftshader`，通过 Chrome DevTools Protocol 驱动，WebGL 2.0）
- 数据库：SQLite（WAL，临时文件用于测试；本地运行 `backend/data/town.db`）
- 测试时间：2026-12-20

## 测试结果

### 一、后端自动化测试（`cd backend && pytest -q`）

**结果：37 passed（完整运行通过，约 55–90 秒）**。全部使用临时 SQLite 与 Mock / 桩 LLM，不访问外网、不产生真实模型费用。

| 测试用例 | 测试结果 | 说明 |
|---|---|---|
| `test_health` | 已通过 | `/api/health` 返回 ok、db ok、world_ready、demo 模式、hello-agents 已安装 |
| `test_create_session` | 已通过 | 创建会话、Cookie HttpOnly + SameSite=Lax、再次调用恢复同一会话、DELETE 后 401 |
| `test_session_expiration` | 已通过 | 过期会话无法访问私人接口；重新 POST 清理旧数据并新建会话 |
| `test_session_isolation` | 已通过 | 游客 A 的姓名 / 偏好 / 对话 / 私人记忆 / 关系对游客 B 完全不可见；A 自身仍可回忆；B 关系独立 |
| `test_duplicate_request` | 已通过 | 相同 `request_id` 重放返回相同响应，不重复加好感 / 写记忆 / 计对话次数 |
| `test_rate_limit` | 已通过 | 会话每分钟 2 条时第 3 条返回 429 `RATE_LIMITED` + `retry_after` |
| `test_ip_rate_limit` | 已通过 | IP 每分钟 1 条时第 2 条 429 |
| `test_cross_origin_write_rejected` | 已通过 | 跨站 Origin 写请求 403 `ORIGIN_NOT_ALLOWED` |
| `test_validation_errors` | 已通过 | 空消息 422、不存在 NPC 404、超长消息 400 `MESSAGE_TOO_LONG` |
| `test_world_initialization` | 已通过 | 第 1 天 18:30、晴→小雨、7 位居民、无活跃事件、统计 7 人、Demo Mode |
| `test_npc_profile` | 已通过 | 7 份资料（林零 AI 工程师 / Pixel 猫 / M-07 机器人）、404 处理 |
| `test_npc_schedule` | 已通过 | 18:30 当前日程为 18:00 自由活动 @广场长椅，含 done / current / next 状态 |
| `test_npc_action` | 已通过 | 赠礼加好感 + 写记忆、仅 Pixel 可摸头、无效物品 400、任务完成、42 条公共关系、消息 / 新闻 |
| `test_world_events_and_observer_api` | 已通过 | 观察器字段完整、无敏感字段（api_key / system_prompt / traceback 等）、404 处理 |
| `test_websocket_connection` | 已通过 | 真实 uvicorn 服务：WS 握手 → `world.snapshot`（7 NPC + stats）→ ping/pong 心跳；不包含私人字段 |
| `test_dialogue_mock` | 已通过 | 7 位居民对“你今天过得怎么样？”回复两两不同；林零理性 / 小雨感性 / M-07 机器人视角 |
| `test_dialogue_memory_and_gift_via_chat` | 已通过 | 对话中保存姓名与喜好并复述；赠礼 +3 以上好感；不友好对话降好感；历史顺序正确 |
| `test_validate_dialogue_output` | 已通过 | JSON 围栏解析；非法枚举 / 动作被纠正或丢弃；非 JSON / 空回复拒绝；空记忆候选忽略 |
| `test_dialogue_llm_path_and_invalid_output_fallback` | 已通过 | 桩适配器：合法 JSON → `source=llm`；非 JSON → `source=demo, degraded=true`；用量入库；未配置单价时费用为 null |
| `test_dialogue_timeout_fallback` | 已通过 | 桩适配器 5 秒延迟 + 1 秒超时 → 2 次尝试后降级为 demo，耗时 < 6 秒，失败计入统计 |
| `test_daily_budget` | 已通过 | 并发 5 个请求仅 1 次真正调用模型（每日请求上限 1）；预算耗尽直接返回 None；输入 token 上限生效 |
| `test_helloagents_sdk_present` | 已通过 | 真实安装 `hello-agents`，可导入 `HelloAgentsLLM` 并读取版本 |
| `test_memory_save` | 已通过 | 保存偏好记忆并打标签；重复表达合并；提问句不保存；观察器显示私人记忆 |
| `test_memory_recall` | 已通过 | 隔轮对话后回忆“喜欢喝拿铁”“叫阿澈”；其他 NPC 检索不到该会话记忆 |
| `test_memory_manager_limits_and_dedupe` | 已通过 | 去重合并提升重要度；105 条写入后 ≤100 条；公共记忆写入与检索 |
| `test_memory_scoring` | 已通过 | 相关性 / 时间衰减 / 综合分区间 / Top-5 截断与排序 / 权重和为 1 |
| `test_relationship_update` | 已通过 | 普通交流 0–2；赠礼 3–5；方向性；不友好交谈降好感并增加矛盾 |
| `test_relationship_daily_cap_and_decay` | 已通过 | 连续正向信号累计不超过 +20 / 天；次日恢复；负向钳制 0–100 |
| `test_relationship_levels` | 已通过 | 陌生人 / 认识 / 普通朋友 / 好朋友 / 亲密朋友 / 挚友 边界值 |
| `test_world_time` | 已通过 | 推进 10 分钟到 18:40；18:55 转小雨（晴转小雨）；`time_scale=60`；无修改时间接口 |
| `test_world_pause_and_resume` | 已通过 | 暂停后推进无效；访问 `/world` 自动恢复并继续推进 |
| `test_npc_action` | 已通过 | 推进 95 分钟产生移动 / 到达 / 完成动作；位置在场景范围内、属性 0–100；行为记录与原因 / 决策来源入库 |
| `test_npc_schedule_transition` | 已通过 | 22:00 后回公寓 `sleep_zero` 睡觉；次日 07:30 后醒来离开睡眠 |
| `test_npc_social_interaction` | 已通过 | 同场景居民自动交流：talk 状态、双向好感提升、公共记忆“聊了天”、气泡队列、4 分钟后结束 |
| `test_dynamic_event` | 已通过 | 手动触发 `power_outage`：活跃事件接口、林零 `inspect_server`（source=event）、事件新闻、结束后状态恢复、冷却生效 |
| `test_world_persistence` | 已通过 | 保存后模拟重启：时间 / 天气 / revision / NPC 位置与动作 / 私人记忆 / 对话 / 会话恢复；启动不重复推进；仅一个调度任务 |

### 二、数据与资源校验

| 项目 | 测试结果 | 说明 |
|---|---|---|
| `python tools/validate_data.py` | 已通过 | 7 角色、8 事件、26 段社交对话、0 errors；角色日程动作与地点全部有效；事件反应角色与动作有效；5 个场景导航图无不可达地点 |
| `python tools/validate_assets.py` | 已通过 | 50 个资源文件存在且非空、尺寸符合规范、布局引用图片有效、0 errors |

### 三、Godot 客户端检查

| 项目 | 测试结果 | 说明 |
|---|---|---|
| 项目资源导入 `--headless --import` | 已通过 | 51 个资源导入，无 SCRIPT ERROR / Parse Error |
| GDScript 编译检查 | 已通过 | `--headless --quit-after 5` 无错误输出；桌面窗口运行无脚本错误 |
| 场景加载（主场景 + 标题 + 5 个世界场景 + 8 个 UI 场景） | 已通过 | 均成功实例化 |
| 玩家移动与碰撞 | 已通过 | autopilot 真实按键移动；`can_walk()` 限制在可行走矩形并避开阻挡物（代码审查 + 实机） |
| NPC 动画 / 位置插值 / 气泡 | 已通过 | 截图可见居民行走 / 待机 / 交谈气泡 / 观察模式行为标签 |
| 建筑进出与场景切换 | 已通过 | autopilot 依次进入 cafe / office / bar / apartment 并返回小镇 |
| 对话框中文输入与显示 | 已通过 | 桌面版输入并收到回复、逐字显示、记忆标记；Web 版 Chrome 中文渲染正常 |
| 模式切换 PLAY ↔ OBSERVE | 已通过 | 截图 `18_observe_overview` / `19_observe_follow` / `20_observe_inspector` |
| 自动巡游 | 已通过（代码与状态机） | 逻辑实现并接入 UI；未在自动化流程中完整录制 7 个镜头循环 |
| 观察模式自由摄像机（拖动 / 缩放 / 平移） | 已通过（代码审查） | 手动输入暂停巡游逻辑已实现；未逐项脚本化验证 |
| Web 导出 | 已通过 | 见下 |
| 浏览器实际加载 | 已通过 | 见下 |

### 四、Web 导出与浏览器测试

| 项目 | 测试结果 | 说明 |
|---|---|---|
| `bash tools/export_web.sh` | 已通过 | Godot 4.8 Web 单线程；产物 `index.html / index.js / index.wasm(31MB) / index.pck(9.8MB)`，总计约 40MB（pck 含 4.68MB 字体与合并版新增标题页贴图，略超 40MB 软目标） |
| Chrome 桌面版（无头 + WebGL2） | 已通过 | `tools/browser_check.py`：canvas 创建 → 标题页（中文正常、Demo Mode · 7 Residents、资源加载完成）→ 点击 PLAY → 进入游戏（同源 Cookie、世界加载、WS 已连接）→ 键盘 D 移动 → P 手机（消息 / 好友 / 新闻）→ Esc → R 社会关系 → F4 事件；console 仅有 3 条 SwiftShader 性能警告，无脚本错误 / 异常 |
| 截图 | 已通过 | `docs/screenshots/web/web_01…web_08`；报告 `browser_report.json`（`ok: true`） |
| 移动端（触控） | 未测试 | 已实现虚拟摇杆 / 触摸交互按钮 / 触摸检测，未在真机浏览器验证 |
| Edge / Firefox / Safari / Android Chrome / iOS Safari | 未测试 | 仅验证桌面 Chrome（无头 SwiftShader）与桌面 Godot 窗口 |

### 五、部署相关

| 项目 | 测试结果 | 说明 |
|---|---|---|
| `docker compose -f compose.yaml config -q` | 已通过 | 使用本地 `.env` 校验通过 |
| `docker compose -f compose.yaml -f compose.local.yaml config -q` | 已通过 | 本机端口模式配置合并通过 |
| `docker compose up -d --build` 容器构建与启动 | 未测试 | 本机沙箱安全策略阻止 `wsl.exe`，Docker Desktop 后端进程启动后退出，Docker 守护进程不可用 |
| `deploy/deploy.sh` / `update.sh` / `backup.sh` / `restore.sh` | 未测试 | 依赖运行中的 Docker 容器；脚本逻辑使用 SQLite Online Backup API，已静态审查 |
| Caddy 自动 HTTPS / 真实域名 | 未测试 | 无公网服务器与域名 |
| 真实大模型 API | 已通过（DeepSeek） | 2026-12-21 以 `deepseek-chat` 实测 12 次对话全部由真实模型返回（`source=llm`，0 降级），平均延迟 0.68s；多轮记忆写入 / 回忆由模型完成。详见下方「真实大模型联调」 |
| 其他厂商模型（Qwen / OpenAI / Kimi 等） | 未测试 | 走同一 OpenAI 兼容协议与 `hello-agents` SDK，仅 DeepSeek 实测 |

#### 真实大模型联调（DeepSeek，2026-12-21）

- 配置：`LLM_ENABLED=true`、`LLM_BASE_URL=https://api.deepseek.com/v1`、`LLM_MODEL=deepseek-chat`（密钥仅写入本地 `.env`，不入库）。
- 结果：新会话连续 12 次对话（7 位居民各 1 次 + 林零 5 轮）全部 `source=llm`、`degraded=false`；`llm_usage` 12 条全部 `success=1`、`used_fallback=0`；输入 8032 token / 输出 649 token；延迟 0.50–2.17s（首轮冷启动 2.17s，其余平均约 0.7s）。
- 人格：林零简短理性、小雨温柔、M-07 机器人视角、Pixel 傲娇、陈默急躁、Echo 随性、夏葵热情，且能结合游戏内时间（凌晨 1–2 点）与天气（大雨）回应。
- 记忆：林零对「我叫小明，我最喜欢喝拿铁」返回 `memory_saved=true`（由模型给出的 `memory_candidate` 经规则落库），随后两问均由模型回复「小明」「拿铁」，未触发降级。
- 发现并修复：多轮对话时若历史 assistant 消息以纯文本回填，模型会模仿纯文本而不再输出 JSON（首次实测 5/12 被校验拒绝并降级）；修复为历史 assistant 消息按 `{"reply": "..."}` 的 JSON 结构回填，并在适配器加入 `response_format={"type":"json_object"}`（服务端不支持时自动关闭重试）。修复后 12/12 合法；新增回归测试 `test_prompt_history_wraps_assistant_turns_as_json`，全套 **37 passed**。

### 六、验收标准对照（规范 §36）

| 验收项 | 结果 | 依据 |
|---|---|---|
| 36.1 AI 人格测试 | 已通过（Demo + 真实模型） | `test_dialogue_mock`：7 人回复互不相同；DeepSeek 实测 7 位居民回复风格各异、符合人设 |
| 36.2 长期记忆测试 | 已通过 | `test_memory_recall`、`test_dialogue_memory_and_gift_via_chat`；桌面 autopilot 对话截图 05/06 |
| 36.3 游客隔离测试 | 已通过 | `test_session_isolation` |
| 36.4 NPC 自主行为测试 | 已通过 | `test_npc_action`、`test_npc_schedule_transition`、`test_npc_social_interaction`、`test_dynamic_event`；截图 02 / 18 |
| 36.5 上帝观察模式测试 | 已通过（部分脚本化） | 截图 18/19/20；摄像机拖动 / 缩放 / 自动巡游为代码实现，未逐项自动化断言 |
| 36.6 AI 服务降级测试 | 已通过 | `test_dialogue_timeout_fallback`、`test_dialogue_llm_path_and_invalid_output_fallback`、`test_daily_budget` |
| 36.7 服务器重启测试 | 已通过（进程内模拟） | `test_world_persistence`：重启后世界 / NPC / 记忆 / 会话恢复，不重复推进，单调度任务；真实 `docker compose restart` 未测试 |
| 36.8 最终完成标准 | 见 [FINAL_REPORT.md](FINAL_REPORT.md) | 逐条核对 |

## 已知问题

1. **Docker 容器未能在本机运行**：沙箱阻止 `wsl.exe`，Docker Desktop 无法启动；因此容器构建 / 启动 / 健康检查 / 备份恢复脚本 / `docker compose restart` 的真实执行均未测试，仅完成 `docker compose config` 校验与静态审查。
2. **仅 DeepSeek 一家实测**：DeepSeek `deepseek-chat` 已联调通过（见上）；Qwen / OpenAI / Kimi 等其他 OpenAI 兼容服务未实测，若服务端不支持 `response_format`，适配器会自动关闭 JSON 模式重试。
3. **Web 版测试环境为无头 Chrome + SwiftShader 软件渲染**：能证明 WebGL2 单线程构建可运行、交互与 API 正常，但不代表真实 GPU 浏览器下的帧率与首屏时间。
4. **移动端未测试**：虚拟摇杆、触摸交互按钮与自适应布局已实现，但未在手机 / 平板实测。
5. **自动巡游未完整录制**：7 个镜头状态机已实现并接入 UI，`browser_check` / `autopilot` 未完整跑完一轮巡游。
6. **体积**：为保证 Web 中文显示，`zpix.ttf` 以未压缩方式进入 `index.pck`（4.68MB），叠加合并版新增标题页贴图后 pck 为 9.8MB、Web 产物约 40MB；如需更小体积可引入字体子集化与贴图压缩。
7. **桌面端仅 Windows 实测**：macOS / Linux 桌面运行未验证（Web 版与平台无关）。

## 性能数据

| 指标 | 目标 | 实测 / 说明 |
|---|---|---|
| Web 导出资源 | 尽量 < 40MB | **约 40MB**（wasm 31.3MB + pck 9.8MB + js 0.28MB + 其他；合并版新增标题页贴图后略超软目标） |
| 首屏加载 | 指定网络下 < 10 秒 | 未在真实网络测量；本地无头 Chrome（SwiftShader 软件渲染）从打开到标题页可交互约 14 秒，其中 WASM 编译与软件渲染占主要部分，硬件 GPU 下应显著更快（未测试） |
| 桌面帧率 | 60 FPS | 未用性能工具测量；窗口运行流畅（RTX 5060，GL Compatibility） |
| 普通 API 响应 | P95 < 200ms | 未做压测；本地单请求（健康检查 / 世界 / NPC）为毫秒级 |
| AI 对话响应 | 2–8 秒 | DeepSeek 实测 0.50–2.17s（12 次，平均 0.68s，首轮冷启动 2.17s）；Demo 模式 < 100ms；超时上限 20 秒，超时自动降级 |
| 模型异常超时 | 20 秒内降级 | 配置超时 20 秒 + 最多 2 次尝试；单测用 1 秒超时验证 |
| 同时访问 | 10 人 | 未做并发压测；单进程 asyncio + SQLite WAL + 6 连接 HTTP 池设计目标 |
| 后端常驻内存 | < 1GB | 未测量 |
| 世界暂停后模型调用 | 0 | 暂停直接 return，不进入 tick；单测 `test_world_pause_and_resume` 验证不推进 |
| pytest 全量耗时 | — | 约 55–90 秒（37 用例） |
| 美术生成耗时 | — | 全部生成约 15 秒 |

## 未测试项目

- Docker 容器构建、运行、`deploy.sh` / `update.sh` / `backup.sh` / `restore.sh` 的真实执行
- DeepSeek 以外的其他大模型服务（Qwen / OpenAI / Kimi 等）的在线表现；真实账单费用（未配置单价）
- 公网域名、Caddy 自动 HTTPS 证书、真实反向代理（Nginx / 宝塔）接入
- Firefox、Safari、Edge、Android Chrome、iOS Safari
- 移动端触控（虚拟摇杆、交互按钮、软键盘）
- 自动镜头巡游完整循环、观察摄像机拖动 / 缩放 / 平移的自动化断言
- 性能压测（首屏加载时间、帧率、10 并发、P95 延迟、常驻内存）
- macOS / Linux 桌面端运行
