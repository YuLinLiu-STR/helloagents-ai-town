# API 文档（API）

- Base URL：同源（生产 `https://你的域名`，本地 `http://127.0.0.1:8000`）
- 所有 REST 接口返回统一信封：

```json
{ "success": true, "data": { }, "error": null }
```

```json
{ "success": false, "data": null, "error": { "code": "NPC_NOT_FOUND", "message": "未找到指定角色" } }
```

- 需要会话的接口通过 Cookie `neon_session`（HttpOnly、SameSite=Lax、生产 Secure）识别；缺失 / 过期返回 `401 SESSION_REQUIRED`。
- 写操作（POST / DELETE）需要同源 `Origin` / `Referer`（开发环境白名单 `PUBLIC_ORIGIN` 与 localhost 端口；生产环境缺失来源头时要求 `X-Requested-With: neon-town`），跨站返回 `403 ORIGIN_NOT_ALLOWED`。
- 交互式文档（非生产环境）：`GET /api/docs`，OpenAPI：`GET /api/openapi.json`。

## 1. 接口清单

| 方法 | 地址 | 会话 | 说明 |
|---|---|---|---|
| GET | `/api/health` | 否 | 健康检查 |
| POST | `/api/v1/sessions` | 否（可续期） | 创建或恢复会话，写入 Cookie |
| DELETE | `/api/v1/sessions/current` | 是 | 删除当前会话及其全部私人数据 |
| GET | `/api/v1/world` | 否 | 世界状态快照（同时会恢复空闲暂停的世界） |
| GET | `/api/v1/world/events` | 否 | 当前公共事件 + 历史事件记录 |
| GET | `/api/v1/world/stats` | 否 | 世界统计（观察模式用） |
| GET | `/api/v1/npcs` | 否 | 全部 NPC 资料 + 公共状态 |
| GET | `/api/v1/npcs/{id}` | 否 | 单个 NPC 详情（含日程与快捷回复） |
| GET | `/api/v1/npcs/{id}/inspector` | 可选 | Agent 观察器数据 |
| GET | `/api/v1/npcs/{id}/memories` | 可选 | 公共记忆 + 当前会话私人记忆 |
| GET | `/api/v1/npcs/{id}/schedule` | 否 | NPC 今日日程及状态 |
| POST | `/api/v1/dialogue` | 是 | 发送对话（去重、限流、LLM / Demo） |
| GET | `/api/v1/dialogue/{npc_id}` | 是 | 当前会话与某 NPC 的对话历史 |
| GET | `/api/v1/relationships` | 可选 | NPC 间公共关系 + 当前会话玩家关系 |
| POST | `/api/v1/interactions` | 是 | 赠礼 / 摸 Pixel / 打招呼 |
| GET | `/api/v1/messages` | 是 | 手机消息（系统、NPC 主动消息） |
| GET | `/api/v1/tasks` | 是 | 个人任务 |
| GET | `/api/v1/news` | 否 | 小镇新闻 + 最新日报 |
| GET | `/api/v1/diaries` | 可选 | NPC 日记（公共 + 当前会话私人） |
| WS | `/ws/world` | 可选 | 世界实时同步（仅公共信息） |

## 2. 健康检查

`GET /api/health`

```json
{
  "success": true,
  "data": {
    "status": "ok", "app": "NeonTown", "version": "1.0.0",
    "time": "2026-12-20T13:58:28.167328+00:00", "db": "ok", "world_ready": true,
    "ai_mode": "demo", "ai_status": "Demo Mode", "llm_enabled": false,
    "helloagents_installed": true, "helloagents_version": "1.0.0", "world_mode": "shared_demo"
  },
  "error": null
}
```

## 3. 会话

### POST /api/v1/sessions

请求体（可选）：`{ "nickname": "阿明" }`（≤16 字）

- 携带有效 Cookie 时恢复会话（`resumed: true`，刷新过期时间）；过期则清理旧数据并新建。
- 新建会话时写入欢迎消息（系统 + 夏葵）、3 个初始任务（和一位居民打个招呼 / 去猫咪咖啡厅看看 / 观察小镇的日常）。

```json
{
  "success": true,
  "data": {
    "session_id": "s_2c0e23a4f5b8486b94e0", "nickname": "阿明", "resumed": false,
    "expires_at": "2026-12-21T13:58:28.310635+00:00", "ttl_hours": 24,
    "player": { "scene_id": "town", "x": 784.0, "y": 836.0, "energy": 80, "credit": 120 },
    "privacy": {
      "chat_retention": "私人对话与记忆随会话保存，24 小时后自动清理。",
      "third_party": "启用真实大模型时，对话内容会发送至配置的第三方模型服务。",
      "disclaimer": "AI 生成内容可能存在错误，请勿输入真实身份等敏感信息。"
    }
  },
  "error": null
}
```

响应头：`Set-Cookie: neon_session=<token>; HttpOnly; SameSite=Lax; Path=/; Max-Age=86400[; Secure]`

### DELETE /api/v1/sessions/current

删除当前会话的对话、私人记忆、关系、消息、任务、私人日记、去重记录，并清除 Cookie。`data: {"deleted": true}`

## 4. 世界

### GET /api/v1/world

```json
{
  "success": true,
  "data": {
    "revision": 1258, "day": 3, "hour": 18, "minute": 42,
    "weather": "light_rain", "weather_label": "小雨", "next_weather": "cloudy",
    "period": "evening", "paused": false, "time_scale": 60,
    "ai_status": "Demo Mode", "ai_mode": "demo",
    "npcs": [
      { "id": "zero", "name": "林零", "scene_id": "office",
        "position": { "x": 320.0, "y": 192.0 }, "action": "work", "action_label": "工作",
        "target_id": "desk_zero", "emotion": "focused", "facing": "down", "speech": "" }
    ],
    "active_events": [
      { "id": "power_outage", "name": "区域停电", "announcement": "检测到区域性供电异常。",
        "icon": "power", "effects": { "lighting_multiplier": 0.35, "disable_neon": true }, "remaining_minutes": 12 }
    ]
  },
  "error": null
}
```

`period`：`dawn / morning / afternoon / sunset / evening / night`。

### GET /api/v1/world/stats

```json
{
  "success": true,
  "data": {
    "residents": 7, "working": 2, "moving": 1, "resting": 2, "socializing": 1, "other": 1,
    "active_events": 0, "weather": "cloudy", "weather_label": "多云",
    "day": 2, "hour": 9, "minute": 26, "actions_today": 18, "social_today": 3, "dialogues_today": 5,
    "ai_status": "Demo Mode", "ai_mode": "demo", "online_visitors": 1, "llm_enabled": false
  },
  "error": null
}
```

### GET /api/v1/world/events

```json
{
  "success": true,
  "data": {
    "active": [ { "id": "music_show", "name": "酒吧演出", "announcement": "今晚 MOON 酒吧有 Echo 的现场演出，灯光已经亮起来了。", "icon": "music", "effects": { "bar_show": true }, "remaining_minutes": 35 } ],
    "events": [
      { "id": 3, "event_id": "coffee_broken", "name": "咖啡机故障", "status": "ended",
        "announcement": "咖啡厅的咖啡机似乎出了点故障，正在等待维修。",
        "game_day": 1, "start_time": "19:05", "end_time": "19:45", "start_minute": 2585, "end_minute": 2625,
        "started_at": "2026-12-20T13:12:01+00:00", "ended_at": "2026-12-20T13:13:22+00:00", "icon": "coffee" }
    ]
  },
  "error": null
}
```

## 5. NPC

### GET /api/v1/npcs

```json
{
  "success": true,
  "data": {
    "npcs": [
      {
        "profile": {
          "id": "zero", "name": "林零", "english_name": "Zero", "age": 25, "occupation": "AI工程师",
          "theme_color": "#00F5FF", "traits": ["理性", "内向", "工作狂", "不擅长表达感情", "对技术充满热情"],
          "likes": ["黑咖啡", "编程", "雨天", "机械猫"], "dislikes": ["无意义的会议", "被打断工作", "过度热情的陌生人"],
          "goals": ["完成新的人工智能实验", "开发具有长期记忆的机器人", "找到能够理解自己的朋友"],
          "speech_style": "简短、理性、偶尔毒舌", "is_robot": false, "is_cat": false,
          "home": "apartment", "workplace": "office", "greeting": "有什么事吗？我正在调试一个模型。",
          "quick_replies": ["聊聊工作", "请你喝黑咖啡", "最近怎么样", "离开"]
        },
        "state": {
          "scene_id": "town", "scene_name": "霓虹小镇 · 主街", "position": { "x": 704.0, "y": 772.0 },
          "action": "free_time", "action_label": "自由活动", "target_id": "plaza_bench_01",
          "emotion": "neutral", "goal": "完成新的人工智能实验", "reason": "日程 18:00：自由活动",
          "decision_source": "schedule", "energy": 70.6, "hunger": 37.0, "stress": 46.6,
          "happiness": 60.0, "social_need": 30.0, "money": 3280.0
        }
      }
    ],
    "revision": 42
  },
  "error": null
}
```

### GET /api/v1/npcs/{id}

返回 `{profile, state, schedule, quick_replies}`。

### GET /api/v1/npcs/{id}/inspector

携带 Cookie 时包含该会话的私人记忆与 `player_relationship`；不带 Cookie 只返回公共部分。

```json
{
  "success": true,
  "data": {
    "npc_id": "zero", "name": "林零", "english_name": "Zero", "occupation": "AI工程师",
    "theme_color": "#00F5FF", "online": true,
    "profile": { }, "state": { },
    "schedule": [
      { "time": "07:30", "action": "wake_up", "action_label": "起床", "location": "sleep_zero",
        "location_name": "林零的房间", "scene_id": "apartment", "status": "done" },
      { "time": "18:00", "action": "free_time", "action_label": "自由活动", "location": "plaza_bench_01",
        "location_name": "广场长椅", "scene_id": "town", "status": "current" }
    ],
    "memories": [
      { "id": 12, "scope": "private", "npc_id": "zero", "memory_type": "semantic",
        "content": "玩家喜欢喝拿铁。", "importance": 6, "emotion": "neutral",
        "tags": ["dialogue", "preference"], "game_day": 1, "created_at": "2026-12-20T13:20:01+00:00" }
    ],
    "relationships": [
      { "source_id": "zero", "target_id": "rain", "target_name": "小雨", "affection": 62, "trust": 55,
        "respect": 70, "familiarity": 66, "conflict": 4, "level": "好朋友", "level_index": 4,
        "interactions_count": 0, "last_interaction_at": null }
    ],
    "player_relationship": { "source_id": "zero", "target_id": "player", "target_name": "玩家", "affection": 36, "trust": 24, "respect": 39, "familiarity": 21, "conflict": 2, "level": "认识", "level_index": 1, "interactions_count": 2, "last_interaction_at": "..." },
    "actions": [
      { "time": "第1天 19:00", "action": "free_time", "label": "自由活动", "status": "completed", "status_label": "完成", "summary": "完成自由活动（广场长椅）", "scene_id": "town" }
    ],
    "reason": "日程 18:00：自由活动", "decision_source": "schedule",
    "today_actions": 1, "memory_count": 4
  },
  "error": null
}
```

### GET /api/v1/npcs/{id}/memories

`{ "npc_id": "zero", "public": [Memory...], "private": [Memory...] }`（无 Cookie 时 `private` 为空数组）。

### GET /api/v1/npcs/{id}/schedule

`{ "npc_id": "zero", "day": 1, "current_time": "18:30", "schedule": [ {time, action, action_label, location, location_name, scene_id, status} ] }`，`status ∈ done / current / next / upcoming`。

## 6. 对话

### POST /api/v1/dialogue

```json
{ "request_id": "2c79420c-9d76-4511-b776-f6240106b9b0", "npc_id": "zero", "message": "今天的工作顺利吗？" }
```

- `request_id`：8–64 字符，同一会话内唯一；重放返回首次响应，不重复计费 / 加好感 / 写记忆。
- `message`：1–`MAX_MESSAGE_LENGTH`（默认 300）字符；超长返回 `400 MESSAGE_TOO_LONG`。

响应：

```json
{
  "success": true,
  "data": {
    "npc_id": "zero", "reply": "还好，刚解决一个困扰我两天的问题。", "emotion": "calm",
    "relationship": { "affection": 36, "trust": 28, "respect": 40, "familiarity": 22, "conflict": 2, "level": "认识" },
    "changes": { "affection": 2, "trust": 1, "respect": 0, "familiarity": 2, "conflict": 0 },
    "source": "llm", "memory_saved": false, "degraded": false
  },
  "error": null
}
```

- `source`：`llm`（真实大模型）或 `demo`（演示规则回复）。
- `degraded`：`true` 表示已启用大模型但本次调用失败 / 输出非法 / 超时并回退到演示回复。

错误码：`NPC_NOT_FOUND`(404)、`EMPTY_MESSAGE`/`MESSAGE_TOO_LONG`(400)、`RATE_LIMITED`(429，`error.retry_after` 秒)、`SESSION_REQUIRED`(401)、`INVALID_REQUEST`(422)、`ORIGIN_NOT_ALLOWED`(403)。

### GET /api/v1/dialogue/{npc_id}

```json
{
  "success": true,
  "data": {
    "npc_id": "zero",
    "messages": [
      { "role": "user", "content": "我叫小星，我最喜欢喝拿铁。", "emotion": "neutral", "source": "player", "created_at": "...", "game_time": "第1天 18:31" },
      { "role": "assistant", "content": "小星。记住了。我是林零。喝拿铁？我记下了。…", "emotion": "neutral", "source": "demo", "created_at": "...", "game_time": "第1天 18:31" }
    ]
  },
  "error": null
}
```

## 7. 关系与互动

### GET /api/v1/relationships

```json
{
  "success": true,
  "data": {
    "npcs": [ { "id": "zero", "name": "林零", "occupation": "AI工程师", "theme_color": "#00F5FF" } ],
    "public": [
      { "source_id": "zero", "target_id": "rain", "target_name": "小雨", "affection": 62, "trust": 55, "respect": 70,
        "familiarity": 66, "conflict": 4, "level": "好朋友", "level_index": 4, "interactions_count": 0,
        "last_interaction_at": null, "source_name": "林零", "source_color": "#00F5FF", "target_color": "#FF8FD1" }
    ],
    "player": [
      { "source_id": "zero", "target_id": "player", "target_name": "玩家", "affection": 36, "trust": 24, "respect": 39,
        "familiarity": 21, "conflict": 2, "level": "认识", "level_index": 1, "interactions_count": 2,
        "last_interaction_at": "...", "npc_id": "zero", "npc_name": "林零", "npc_color": "#00F5FF" }
    ],
    "has_session": true
  },
  "error": null
}
```

### POST /api/v1/interactions

```json
{ "type": "give_gift", "npc_id": "zero", "item": "黑咖啡" }
```

- `type`：`give_gift`（`item` ∈ 咖啡 / 黑咖啡 / 拿铁 / 小鱼干 / 花 / 玻璃弹珠 / 饼干 / 汽水 / 礼物；Pixel 只接受 小鱼干 / 玻璃弹珠 / 礼物）、`pet`（仅 Pixel）、`quick_action`（打招呼）、`talk_hint`（仅返回快捷回复列表）。
- 响应：

```json
{
  "success": true,
  "data": {
    "npc_id": "zero", "type": "give_gift", "reply": "给我的？……谢了。黑咖啡，刚好需要。", "emotion": "happy",
    "relationship": { "affection": 39, "trust": 25, "respect": 40, "familiarity": 22, "conflict": 2, "level": "认识" },
    "changes": { "affection": 3, "trust": 1, "respect": 0, "familiarity": 1, "conflict": 0 },
    "memory_saved": true, "source": "demo"
  },
  "error": null
}
```

错误码：`INVALID_ITEM`、`INVALID_INTERACTION`、`NPC_NOT_FOUND`。

## 8. 手机 / 任务 / 新闻 / 日记

### GET /api/v1/messages

```json
{
  "success": true,
  "data": {
    "messages": [
      { "id": 4, "npc_id": "zero", "sender_name": "林零", "kind": "initiative",
        "content": "刚才聊的事我想了一下。……谢谢。下次有事可以来找我。", "read": false,
        "game_day": 1, "game_time": "18:32", "created_at": "..." }
    ],
    "unread": 3
  },
  "error": null
}
```

`kind`：`system`（系统 / 欢迎 / 任务通知）、`initiative`（NPC 主动消息）、`chat`。

### GET /api/v1/tasks

```json
{
  "success": true,
  "data": {
    "tasks": [
      { "id": 3, "task_key": "greet_resident", "title": "和一位居民打个招呼", "description": "走近任何一位居民，按 E 交谈。",
        "status": "done", "progress": 100, "game_day": 1, "created_at": "..." }
    ]
  },
  "error": null
}
```

### GET /api/v1/news

```json
{
  "success": true,
  "data": {
    "news": [
      { "id": 8, "category": "日报", "title": "霓虹小镇日报 · 第2天", "summary": "新的一天开始了，今日天气：多云。",
        "content": "NEON DAILY · 霓虹小镇日报\n第2天\n\n【城市】新的一天开始了，居民们陆续出门。\n\n今日天气：多云",
        "event_id": null, "game_day": 2, "created_at": "..." }
    ],
    "daily": { "id": 8, "category": "日报", "title": "霓虹小镇日报 · 第2天", "summary": "...", "content": "..." },
    "today": { "day": 2, "weekday": "星期二", "weather_label": "多云" }
  },
  "error": null
}
```

### GET /api/v1/diaries

`{ "diaries": [ { "id", "npc_id", "npc_name", "scope": "public"|"private", "content", "game_day", "created_at" } ] }`

## 9. WebSocket `/ws/world`

- 握手校验 `Origin`（同源或白名单；生产环境缺失 Origin 拒绝）；可选 Cookie 用于识别会话（仅用于在线统计，不推送任何私人数据）。
- 连接成功后立即收到：

```json
{ "type": "world.snapshot", "revision": 42, "data": { "world": { ...同 GET /api/v1/world... }, "stats": { ...同 /api/v1/world/stats... } } }
{ "type": "system.status", "revision": 42, "data": { "ai_status": "Demo Mode", "ai_mode": "demo", "paused": false, "online": 1 } }
```

- 客户端可发送：`{"type":"ping","t":123}`（服务端回 `system.heartbeat` 带 `pong:true`）、`{"type":"sync"}`（服务端重发 `world.snapshot`）。

| type | data 字段 | 触发 |
|---|---|---|
| `world.snapshot` | `world`, `stats` | 连接 / `sync` |
| `world.time` | `day, hour, minute, period, weather` | 每 tick |
| `world.weather` | `weather, weather_label, next_weather, previous?` | 天气变化 / 事件覆盖与恢复 |
| `world.event_started` | `id, name, announcement, icon, effects, remaining_minutes` | 事件开始 |
| `world.event_ended` | `id, name` | 事件结束 |
| `npc.action` | `npc_id, action, action_label, target_id, scene_id, emotion, reason, source, position?, from_scene?` | 动作开始 / 到达 / 完成 / 取消 / 场景切换 |
| `npc.position` | `npcs: [{id, scene_id, x, y, facing, action}]` | 每 tick 合并推送 |
| `npc.emotion` | `npc_id, emotion` | 情绪变化 |
| `npc.speech` | `npc_id, name, text, duration_ms, kind` | NPC 自动交流台词 |
| `system.heartbeat` | `t, revision`（响应 ping 时带 `pong:true`） | 每 15 秒 / 回应 ping |
| `system.status` | `ai_status, ai_mode, paused, online` | 暂停 / 恢复 / 连接变化 |

**公共 WebSocket 绝不推送**：私人对话、私人记忆、关系数值、手机消息、任务、其他游客的任何数据。

## 10. 错误码一览

| code | HTTP | 含义 |
|---|---|---|
| `SESSION_REQUIRED` | 401 | 会话不存在或已过期 |
| `ORIGIN_NOT_ALLOWED` / `ORIGIN_REQUIRED` | 403 | 跨站写请求 / 缺少来源校验 |
| `NPC_NOT_FOUND` | 404 | NPC 不存在 |
| `NOT_FOUND` | 404 | 路由不存在 |
| `INVALID_REQUEST` | 422 | 请求体校验失败 |
| `MESSAGE_TOO_LONG` / `EMPTY_MESSAGE` | 400 | 消息超长 / 为空 |
| `RATE_LIMITED` | 429 | 超过会话 / IP 限流（`error.retry_after`） |
| `INVALID_ITEM` / `INVALID_INTERACTION` | 400 | 交互参数不合法 |
| `PAYLOAD_TOO_LARGE` | 413 | 请求体超过 64KB |
| `NETWORK_ERROR` / `BAD_RESPONSE` | — | 客户端本地错误（非后端返回） |
| `INTERNAL_ERROR` | 500 | 未捕获异常（不返回堆栈） |
