# 系统架构（ARCHITECTURE）

## 1. 总览

```text
┌──────────────────────────── 浏览器 / 桌面客户端（Godot 4.8 Web 导出 / 桌面）────────────────────────────┐
│  TitleScreen ──▶ Main ──▶ WorldScene（town / office / cafe / apartment / bar）                          │
│                         │      ├─ Player（CharacterBody2D，自定义可行走区域碰撞 + Camera2D 跟随）        │
│                         │      ├─ NPC × N（位置插值、动画、名字、气泡、观察模式点击）                    │
│                         │      └─ DayNightModulate + Glow(ADD) + PointLight2D + Rain(CPUParticles2D)     │
│                         └─ UI：HUD / DialogueUI / AgentInspector / ObserverUI / PhoneUI / RelationshipUI│
│                                  EventsUI / SettingsUI / Minimap / TitleScreen                          │
│  单例：EventBus · GameManager · AudioManager · NetworkManager(HTTP 池 + WS + 重连 + 轮询) · WorldState · SceneManager │
└───────────────▲───────────────────────────────────────────────┬──────────────────────────────────────────┘
                │ HTTPS 同源（Cookie: neon_session, HttpOnly, SameSite=Lax）      │ WSS /ws/world（公共事件）
┌───────────────┴──────────────────────── Caddy（静态 /srv + 反代 /api/* /ws/*）───────────────────────────┐
│                                             │                                                          │
│  FastAPI（单 Worker，uvicorn）                                                                          │
│   ├─ api/  health · sessions · world · npcs · dialogue · relationships · events · websocket             │
│   ├─ dependencies：Cookie 会话解析、写操作同源校验、客户端 IP                                             │
│   ├─ agents/  DialogueService（去重/限流/记忆/LLM 或 Mock/校验/结算）、AgentManager、HelloAgentsAdapter、工具、反思 │
│   ├─ simulation/ WorldEngine（asyncio tick）· NPCSystem · EventSystem · WeatherSystem · LocationGraph · RelationshipSystem │
│   ├─ memory/  MemoryManager · retrieval · scoring                                                       │
│   ├─ services/ LLMService + BudgetManager · MockLLM · RateLimiter · SessionService · BroadcastService     │
│   └─ database/ SQLAlchemy 2.x async + aiosqlite（WAL、busy_timeout=5000、UTC）                           │
│                                             │                                                          │
│                                       SQLite /data/town.db（Docker volume: town_data）                   │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────┘
                                             │（仅当 LLM_ENABLED 且配置齐全）
                                   OpenAI 兼容接口（经 hello-agents SDK 或 HTTP 直连）
```

- **权威状态在后端**：NPC 的场景、坐标、动作、动作剩余时长、属性、日程全部由 `WorldEngine` 维护；客户端只做插值、动画、气泡与 UI。
- **共享展示世界 + 独立游客会话**：世界状态、天气、事件、NPC 行为与 NPC 间关系全局共享；私人对话、私人记忆、玩家-NPC 关系、消息、任务、私人日记按 `session_id` 隔离。
- **世界循环**：`WorldEngine._tick_loop()` 每 `WORLD_TICK_INTERVAL_SECONDS`（默认 1 秒）调用 `tick(dt)`；按 `WORLD_TIME_SCALE`（默认 60）把现实时间换算成游戏分钟（1 秒 = 1 游戏分钟），每游戏分钟调用 `_step_minute()`。

## 2. 世界引擎

### 2.1 单个游戏分钟（`_step_minute`）

1. 时间 +1 分钟；跨日时重置今日统计、写入「小镇日报」新闻。
2. 若到达 `weather_until_minute` → `_change_weather()`：按马尔可夫转移选择 `next_weather` 并计算下一次切换时间；广播 `world.weather`；写天气新闻。事件覆盖天气期间顺延。
3. `NPCSystem.step(world, npcs, active_event, events, speed, memory_cb)`：对每个 NPC：
   - 需求更新（睡眠 / 休息 / 充电 / 工作 / 自由活动 / 交谈等不同速率，属性钳制 0–100）；
   - 高优先级打断：公共事件反应优先于当前动作；日程切换会取消非睡眠动作（含移动中的动作）；
   - 移动：沿 `route`（可多段，每段 `{scene, points, transition_to?, arrive_spot?}`）按 `npc_speed_px_per_tick`（默认 26px）推进，段间处理「离开室内 → 小镇门口 → 目标建筑门口 → 室内」切换场景；
   - 到达后进入 `pending_action`，记录 `npc_actions`（started）、`today_action_count`、`actions_today`；
   - 动作倒计时结束 → `_complete_action`：应用效果（吃 / 咖啡 / 休息 / 睡眠 / 充电 / 工作…）、记录 completed、必要时写公共记忆；
   - 空闲 → `decide()`：事件反应 → 日程切换 → 生理需求（精力 <15 休息 / 机器人充电；饥饿 >80 进食；压力 >85 休息）→ 继续日程（`wake_up` 结束后转为自由活动）→ `free_time`；
   - 派生情绪（sleepy / tired / stressed / hungry / focused / happy / sad / neutral / aloof / curious…），变化时广播 `npc.emotion`。
4. 追加 `world.time` 与合并后的 `npc.position` 消息。
5. `tick()` 收尾：`revision += 1`，按顺序广播 outbox（`npc.action` / `npc.emotion` 按 NPC 合并；`world.time` / `npc.position` / 天气 / 事件），发送排队的社交气泡 `npc.speech`，批量落库行为日志、公共记忆与新闻；按 `WORLD_SAVE_INTERVAL_SECONDS`（默认 60 秒）保存世界与全部 NPC 状态；每 15 秒广播 `system.heartbeat`。

### 2.2 动作与地点

- `ACTION_SPOTS`：动作 → 候选地点列表（同场景优先），`CHARACTER_SPOT_PREFS` 为每个角色覆盖（例如各自的睡眠点 `sleep_zero` / `sleep_rain` …、Pixel 的 `cat_bed`）。
- 目标占用：`is_spot_occupied()` 检查其他 NPC 的 `target_id / pending_target_id`；被占用则顺延候选；全部占用时退化为空闲闲逛点；无可用地点记录 failed 并回到 idle。
- 寻路：`LocationGraph.find_path()` 在完整栅格导航图（8 邻域）上做 Dijkstra，从起点连到最近 4 个图节点；`NPCSystem.plan_route()` 生成跨场景多段路线。
- 动作持续时间：`sleep` 睡到下一次日程切换（按到达时间计算）；`work/meeting/read/attend_meeting/use_computer` 取「动作默认时长」与「距下一次日程切换的分钟数」的较小值；其余按 `ACTION_DURATIONS`。`free_time` 默认 30 分钟，结束后按日程重新选择（因此居民会不断在广场、咖啡馆、河岸之间走动）。

### 2.3 天气与事件

- `WeatherSystem`：四态马尔可夫转移，夜间偏雨，持续时间 35–105 游戏分钟（带随机抖动）。初始世界：第 1 天 18:30 `clear`，`next_weather=light_rain`，25 游戏分钟后转小雨。
- `EventSystem`：8 个 YAML 事件（`coffee_broken / urgent_meeting / sudden_rain / music_show / lost_cat / low_battery / power_outage / new_coffee`）。检查项：时间窗（支持跨午夜）、天气条件、星期条件、冷却天数、与当前事件互斥、距上一事件结束至少 45 游戏分钟；每次检查（默认 20 秒现实时间）以 0.45 概率按权重触发。
- 事件效果：`weather_override`（记录并恢复原天气与切换时间）、`lighting_multiplier`、`disable_neon` 等由客户端 `_compute_environment()` 读取 `WorldState.active_events[].effects` 应用；`lost_cat` 会为所有会话写入个人任务与系统消息；事件会写 `world_events` 与 `world_news`、向反应角色写入公共记忆。
- 事件状态持久化：启动时 `_restore_events()` 读取 `world_events`，恢复未结束事件（若离线期间已到期则直接结束并写入冷却）。

### 2.4 空闲暂停

`tick()` 开头检查：`WORLD_PAUSE_WHEN_IDLE=true`、无 WebSocket 连接、且 `now - last_activity > WORLD_IDLE_TIMEOUT_SECONDS` → `pause()`（保存并广播 `system.status`）。任何 API 请求（`get_optional_session` / 世界与 NPC 路由）或 WS 消息调用 `touch_activity()` 自动恢复。暂停期间不推进时间、不调用模型、不产生 NPC 行为。

### 2.5 持久化与清理

- 表：`sessions`、`world_state`（单行 id=1）、`npc_states`、`npc_actions`、`memories`、`relationships`、`conversations`、`world_events`、`messages`、`player_tasks`、`world_news`、`llm_usage`、`processed_requests`、`npc_diaries`、`schema_migrations`。
- 索引：`memories(session_id, npc_id, created_at)`、`relationships(session_id, source_id, target_id)` 唯一、`conversations(session_id, npc_id, created_at)`、`npc_actions(npc_id, created_at)`、`llm_usage(created_at)`、`processed_requests(session_id, request_id)` 唯一、`sessions(expires_at)`。
- 维护任务每 300 秒：清理过期会话（级联删除私人数据）与超过 `WORLD_ACTION_RETENTION_DAYS`（默认 7 天）的行为记录。
- 重启恢复：`initialize()` 读取 `world_state` 与 `npc_states`；不会在启动时补算离线时间，也不会创建第二个调度循环（`start()` 幂等）。

## 3. Agent 系统

### 3.1 组成（`agents/`）

| 模块 | 职责 |
|---|---|
| `helloagents_adapter.py` | 探测真实 `hello_agents` 包（记录版本）；`HelloAgentsAdapter.chat()` 优先在线程池中调用 `HelloAgentsLLM.invoke()`，失败回退 `httpx` 直连 `/chat/completions`；统一返回 `LLMResult` |
| `tools.py` | 9 个固定参数的只读 / 受限工具：`get_current_time`、`get_weather`、`get_location`、`get_nearby_npcs`、`get_public_events`、`recall_memory`、`get_relationship`、`suggest_action`、`create_memory_candidate`；`ACTION_WHITELIST` 白名单 |
| `perception.py` | 把权威世界状态裁剪为该 NPC 可感知的局部信息（时间 / 天气 / 地点 / 附近 NPC / 公共事件 / 自身状态） |
| `planner.py` | 规则规划说明 `rule_planner.explain()`；`validate_llm_plan()` 校验模型建议（白名单 + 合法地点） |
| `dialogue.py` | 对话主流程（见 3.2）、`validate_dialogue_output()`、`DialogueService.history()`、主动消息 |
| `npc_agent.py` / `agent_manager.py` | `NPCAgentImpl` 实现 `perceive / plan / chat / social_interact / reflect / get_public_state`；`AgentManager` 懒加载并持有 7 个 Agent |
| `reflection.py` | 基于真实记忆与行为生成 NPC 日记与小镇日报文本 |
| `base_agent.py` | 抽象接口 `BaseNPCAgent` |

### 3.2 一次对话的完整流程（`DialogueService.send`）

1. 校验 NPC 存在、消息非空且 ≤ `MAX_MESSAGE_LENGTH`（300）。
2. 去重查询：`processed_requests(session_id, request_id)` 命中则直接返回缓存响应。
3. 限流：会话每分钟 6、每小时 50、IP 每分钟 12（内存滑动窗口，超限返回 429 + `retry_after`）。
4. 读取上下文（短事务）：最近 10 条对话、按意图筛选的私人记忆（问名字 → 过滤 `name` 标签 / “名字”；问喜好 → `preference/like` 标签 / “喜欢”；否则关键词 + 标签检索 Top-5）、当前关系（不存在则以默认值创建）、世界状态与感知。
5. 生成（**不持有数据库事务**）：
   - `LLM_ENABLED` 且配置齐全 → 组装 `prompts/dialogue.txt` 提示词（角色档案、人格五维、说话风格、世界环境、身体情绪、关系、相关记忆、最近对话、规则 12 条 + JSON 输出格式）→ `LLMService.generate()`（并发信号量 3、超时 20s、最多 2 次尝试、预算预留）→ `validate_dialogue_output()`；
   - 任意失败（未启用 / 预算不足 / 超时 / 异常 / 输出非法）→ `MockLLM.generate_dialogue()`，`source="demo"`，失败过则 `degraded=true`。
6. 结算（短事务）：`apply_signal()` 按信号计算多维关系变化（规则、每日上限 ±20、1 小时内重复正向信号减半、数值钳制 0–100）；记忆候选经规则过滤后由 `memory_manager.add_private()` 去重合并保存；写入 user / assistant 两条 `conversations`；`world.dialogues_today += 1`；完成「和一位居民打个招呼」等任务；满足条件（好感 ≥20、有新记忆或好感 +2、4 小时冷却）写一条 NPC 主动消息；保存 `processed_requests`（唯一约束冲突时回滚并返回已存响应）。
7. 返回 `{npc_id, reply, emotion, relationship, changes, source, memory_saved, degraded}`。

### 3.3 Mock（Demo）模式

`MockLLM` 用正则意图识别覆盖：询问记忆（“还记得 / 知道我喜欢…”）、自我介绍姓名、喜好 / 厌恶、赠礼（“请你喝… / 送你… / 给…”）、关心近况、工作、咖啡、天气、音乐、猫、感谢、自我介绍、爱好、食物、告别、问候、不友好、提供帮助、机器人 / 情感话题；每个角色有独立语料（`CHARACTERS[].mock`），回复长度受 `speech.max_characters` 限制。事实类输入（名字 / 喜好 / 厌恶 / 赠礼）会生成 1–2 条记忆候选，后续“还记得…”会以角色口吻复述记忆（如林零：“记得。你喜欢喝拿铁。”）。所有 Mock 回复在响应中标记 `source="demo"`，界面显示“Demo 回复”。

## 4. 记忆系统

- 作用域：`private`（带 `session_id`，按 NPC 隔离）与 `public`（`session_id="public"`，世界事件 / 社交 / 初始公共记忆）。
- 评分公式（`memory/scoring.py`）：

```text
Score = relevance × 0.45 + importance × 0.30 + recency × 0.15 + emotional_intensity × 0.10
```

  - `relevance`：查询与记忆（含标签）的中文二元组 / 英文单词集合覆盖率 × 0.8 + 精确率 × 0.2；无交集为 0（不返回无关记忆）。
  - `importance`：1–10 归一化。
  - `recency`：半衰期 72 小时的指数衰减。
  - `emotional_intensity`：情绪强度表 × 0.6 + 重要度 × 0.4。
- 限制：每次检索最多 5 条；最近对话上下文最多 10 条（提示词中最多 6 条）；单游客单 NPC 私人记忆最多 100 条，超出淘汰重要度最低且最旧者；公共记忆上限 80；重复 / 高度相似内容（二元组重合 ≥85%）合并；不保存提问句或模型猜测。

## 5. 关系系统

- 五维：`affection`（好感）、`trust`（信任）、`respect`（尊重）、`familiarity`（熟悉）、`conflict`（矛盾），0–100。
- 等级：0–19 陌生人、20–39 认识、40–59 普通朋友、60–79 好朋友、80–94 亲密朋友、95–100 挚友。
- 信号 → 规则区间：`neutral`（好感 0–1）、`friendly`（1–2）、`sharing`（1–3）、`gift`（3–5）、`deep`（5–10）、`cold`（-3 – -1）、`conflict`（-8 – -3）。模型只能给信号；每日好感变化上限 ±20；短时间重复同信号正向增益减半；方向性（`source_id → target_id`）；`session_id="public"` 存放 NPC 间公共关系（初始 42 条来自 `npc_relations.yaml`），游客关系存放在各自 `session_id` 下（`source_id=npc_id, target_id="player"`）。
- 互动入口：对话（信号来自 LLM / Mock）、`POST /api/v1/interactions`（赠礼 / 摸 Pixel / 打招呼）、NPC 自动交流（双向 `friendly`）。

## 6. 大模型接入与成本控制

- 配置：`LLM_ENABLED`、`LLM_PROVIDER`、`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`、`LLM_TEMPERATURE`、`LLM_MAX_TOKENS`、`LLM_TIMEOUT_SECONDS`、`LLM_MAX_CONCURRENCY`、可选的输入 / 输出每百万 token 单价（未配置时不显示任何费用数字，`estimated_cost=null`）。
- 预算（`BudgetManager`，`asyncio.Lock` 保护）：调用前估算输入 token（CJK 字 ≈1 token，其他 4 字符 ≈1 token）+ 最大输出 token，检查「今日已用 + 已预留」是否超过 `LLM_DAILY_REQUEST_LIMIT`（300）/ `LLM_DAILY_INPUT_TOKEN_LIMIT`（400000）/ `LLM_DAILY_OUTPUT_TOKEN_LIMIT`（80000），通过则预留；结算时释放预留并写入实际用量；每次尝试（含超时 / 失败 / 重试）都写一条 `llm_usage`。
- 调用时机：只有玩家对话会同步调用 LLM；NPC 移动、动画、日程、需求、寻路、昼夜、天气、普通社交（情境对话库）均不调用；空闲暂停后模型调用为 0。自动社交预留为低频（默认使用对话库；如需可扩展为低频 LLM 生成）。

## 7. 安全设计

| 面 | 措施 |
|---|---|
| 密钥 | 仅后端 `.env`；客户端无任何密钥；`.env` 已加入 `.gitignore` |
| 会话 | 随机 256-bit token，仅存 SHA-256 哈希；Cookie `HttpOnly` + `SameSite=Lax` + 生产 `Secure`；24 小时过期并级联清理 |
| CSRF / 跨站 | 所有写操作（POST / DELETE）校验 `Origin` / `Referer` 白名单或同 Host；生产环境缺失来源头时要求 `X-Requested-With: neon-town`；WebSocket 握手校验 `Origin`（生产环境缺失则拒绝） |
| 输入 | Pydantic v2 校验（长度、类型、枚举）；请求体上限 64KB（413）；消息长度上限 300 |
| 模型输出 | 结构化 JSON 解析 + 字段白名单 / 枚举 / 长度裁剪；动作白名单；非法输出丢弃并降级 |
| 模型权限 | 工具只读且仅限本会话 / 本 NPC 数据；不提供命令执行、SQL、文件、配置访问；模型不能改公共世界、货币、关系数值 |
| 隐私 | 日志默认不记录聊天内容（`LOG_CHAT_CONTENT=false` 时仅记录长度）；公共 WS 只广播公共信息；观察器不返回提示词、推理过程、密钥、内部配置、其他游客数据；不要求真实身份 |
| 错误处理 | 统一 `{success:false,error:{code,message}}` 信封；未捕获异常返回 500 通用文案，不暴露堆栈；模型 / WS / 后端短时不可用均不导致客户端崩溃 |

## 8. 客户端架构

### 8.1 单例

| 单例 | 职责 |
|---|---|
| `EventBus` | 40+ 信号：世界快照 / 时间 / 天气 / NPC 位置 / 动作 / 情绪 / 语音 / 事件 / 连接状态 / 模式 / 场景 / 对话状态 / 交互提示 / Toast / 面板调度 / 自动巡游… |
| `GameManager` | 模式（title / play / observe）、玩家场景与坐标、对话打开标志、跟随 / 选中 NPC、自动巡游状态、低性能模式、音量、设置持久化（`user://settings.cfg`）、默认字体 |
| `AudioManager` | 首次用户点击后初始化；BGM / 环境音循环（`AudioStreamWAV.LOOP_FORWARD`）、音效播放池；按场景切换（town→bgm_town+ambient_street，cafe→bgm_cafe+ambient_cafe，bar→bgm_bar+ambient_bar，office/apartment→bgm_indoor+…） |
| `NetworkManager` | HTTPRequest 连接池（6 个并发）；桌面端手动 Cookie；`ensure_session / api_get / api_post / api_delete`；WebSocketPeer 轮询、重连退避（1→2→4→8→16→30 秒）、重连后 `sync` + 重新拉取世界状态与统计、断线 5 秒后启用 4 秒 HTTP 轮询降级、12 秒心跳、5 秒统计轮询 |
| `WorldState` | 公共世界快照、NPC 字典、统计、角色资料、活跃事件、实时事件流；`apply_message()` 处理所有 WS 类型并转发 EventBus；按 revision 更新；`load_characters / refresh_world / refresh_stats / load_recent_events` |
| `SceneManager` | 读取 `data/town_layout.json`；场景切换（0.22s 淡出 → 实例化 → 0.28s 淡入）；`spot_pos / scene_size / door_targeting`；防重入 `switching` |

### 8.2 渲染与光照

- 基础分辨率 1280×720 逻辑画布，`canvas_items` 拉伸、`expand` 宽高比；世界摄像机 `zoom = 2.0`（等价 640×360 世界视口），纹理最近邻过滤。
- 背景 `Sprite2D`（PNG）+ 发光叠加层 `Sprite2D`（`CanvasItemMaterial`：`BLEND_MODE_ADD` + `LIGHT_MODE_UNSHADED`，避免被 CanvasModulate 压暗）+ `CanvasModulate` 昼夜色调 + 每个场景 8–30 个 `PointLight2D`（径向渐变贴图，`BLEND_MODE_ADD`）。
- 环境计算 `WorldScene._compute_environment()`：
  - 室外：05–07 清晨冷色 (0.80,0.84,1.0) / 07–16 日间 (1,1,1) / 16–18 夕阳 (1.0,0.86,0.74) / 18–20 黄昏 (0.68,0.60,0.92) / 20–05 夜景 (0.44,0.48,0.82)；辉光强度 0.16 → 0.95；
  - 室内：日间 (0.97,0.96,1.0) / 傍晚偏紫 / 夜晚 (0.76,0.76,0.92)；
  - 天气：多云 ×(0.92,0.93,0.98)，小雨 ×(0.84,0.88,0.97) 且辉光 +0.12，大雨 ×(0.72,0.78,0.93) 且辉光 +0.2；
  - 事件：`lighting_multiplier` 乘到色调，`disable_neon` 使辉光 ×0.12（停电时霓虹熄灭，只剩路灯与应急灯）。
  - 每秒按 `lerp(delta * 1.8)` 平滑过渡。
- 雨：`CPUParticles2D`（雨滴贴图，倾斜方向 (0.12, 1)，速度 420–540，随摄像机移动），小雨 140 滴 / 大雨 320 滴；低性能模式关闭雨滴、辉光与动态灯光。
- Y-Sort：背景 / 辉光 / 灯光 / 天气在 `YSort` 节点之前，玩家与 NPC 作为 `YSort`（`y_sort_enabled=true`）子节点按脚底 y 排序。

### 8.3 交互检测

`WorldScene._update_interaction()` 每 0.1 秒在 PLAY 模式且无对话框时计算最近可交互对象并发出 `EventBus.interaction_changed`：
- NPC：距离 ≤ 58px → `[E] 与 {name} 交谈` → 打开 DialogueUI；
- 门：距门中心（+14y）≤ 52px → 可进入显示 `[E] 进入 {name}`（室内出口为 `[E] 离开 {name}`），未开放显示 `[E] 查看 {name}` → Toast「该区域暂未开放」；
- 室内物体：距离 ≤ 44px 的带标签 spot → `[E] 查看 {name}` → 展示描述文本。

### 8.4 观察模式与自动巡游

- `observer_camera.gd`：`Camera2D`，缩放 0.8–3.4，滚轮缩放、左/中/右键拖动（超过 8px 判定为拖动）、WASD/方向键平移、跟随目标平滑插值、边界钳制；任何手动操作发出 `manual_input`。
- `auto_tour.gd`：7 个镜头 `OVERVIEW → FOLLOW_MOVING → FOLLOW_INSIDE → WATCH_WORK → SOCIAL → INSPECTOR → RELATIONS`，每个 9 秒；优先选择正在发生对应行为的居民并避免连续同一人；目标居民进入其他场景时调用 `SceneManager.change_scene()` 继续跟随；`INSPECTOR` / `RELATIONS` 通过 EventBus 打开真实面板；手动操作时 `GameManager.set_auto_tour(true, true)` 暂停，再点「自动巡游」恢复。

## 9. 数据流示例：游客对林零说“我叫小星，我最喜欢喝拿铁。”

1. 客户端 `DialogueUI._send()` 生成 `request_id` → `POST /api/v1/dialogue`。
2. 后端校验会话 Cookie、同源、参数；去重；限流。
3. `MockLLM` 识别 `name=小星`、`like=喝拿铁` → 返回 `reply="小星。记住了。我是林零。喝拿铁？我记下了。…"`、`relationship_signal="sharing"`、两个记忆候选。
4. `apply_signal` 计算关系增量并写库；`memory_manager` 保存两条私人记忆（`session_id=S, npc_id=zero`）；写两条对话；触发主动消息；保存 `processed_requests`。
5. 响应返回客户端：气泡逐字显示，顶部显示“✓ 已记住”“Demo 回复”，关系标签更新。
6. 之后同一会话问“你还记得我喜欢喝什么吗？”→ 意图识别 → 过滤 `preference/like` 记忆 → 命中“玩家喜欢喝拿铁。”→ 回复“记得。你喜欢喝拿铁。”；另一位游客（不同 `session_id`）问同样的问题则检索不到任何记忆。
