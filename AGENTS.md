# AGENTS.md — 给 AI 开发者的仓库约定

本文件面向后续接手本项目的 AI Coding Agent。开始修改前请先读完本文件和 `docs/ARCHITECTURE.md`。

## 1. 项目一句话

Godot 4.8（GDScript）像素赛博小镇客户端 + FastAPI（Python 3.12）后端；后端是**权威世界状态**，客户端只做表现与输入；无 API Key 也必须能完整演示。

## 2. 硬性约束（不要破坏）

1. **不虚构 HelloAgents 接口**：真实依赖是 PyPI `hello-agents==1.0.0`，适配层在 `backend/app/agents/helloagents_adapter.py`，使用 `HelloAgentsLLM(model, api_key, base_url, temperature, max_tokens, timeout).invoke(messages)`（返回 `LLMResponse.content / usage / latency_ms`）。SDK 不可用时才走同接口的 HTTP 直连。
2. **后端单 Worker**：世界引擎（`WorldEngine`）是进程内单例，靠 asyncio 循环推进时间。不要用多 worker 启动（`--workers 1`），否则会重复推进世界 / 重复调用模型。
3. **游客隔离**：所有私人数据（`memories`、`conversations`、`relationships`、`messages`、`player_tasks`、`npc_diaries` 私人日记、`processed_requests`）都必须带 `session_id`，查询必须带 `session_id`。公共 WebSocket **只能**推送公共信息；禁止把私人记忆、私人对话、`api_key`、系统提示词、模型原始输出放进任何公共接口或 WS。
4. **模型不能直接改世界**：LLM 只产出结构化信号（`reply/emotion/memory_candidate/relationship_signal/suggested_action`），必须经 `validate_dialogue_output()` 校验；关系数值由 `relationship_system.apply_signal()` 规则计算；记忆候选由 `memory_manager` 规则落库；行为建议只做参考，实际行为由 `npc_system.decide()` 规则决定。
5. **预算与限流**：模型调用必须走 `LLMService.generate()`（并发信号量、超时、每日请求 / 输入 / 输出 token 预算预留与结算、失败重试计入统计）。不要绕过它直接调 `adapter.chat()`。聊天限流在 `DialogueService._check_rate_limits()`（会话分钟 / 小时、IP 分钟）。
6. **请求去重**：`POST /api/v1/dialogue` 以 `(session_id, request_id)` 唯一约束去重，重放返回已存响应，不重复计费 / 加好感 / 写记忆。
7. **数据驱动**：角色在 `backend/data/characters/*.yaml`，事件在 `backend/data/events/*.yaml`，地点 / 导航图在 `backend/data/locations/locations.yaml`（由 `tools/art/layout.py` 生成），社交对话库在 `backend/data/dialogue_fallback/social.yaml`。改布局请改 `tools/art/layout.py` 后运行 `python tools/art/generate_all.py --only layout`，不要手改生成物。
8. **客户端字体**：中文像素字体必须同时满足两处，否则 Web 版中文会变成方块：
   - `project.godot` 的 `[gui] theme/custom="res://resources/themes/default_theme.tres"`（主题内 `default_font` 指向 `res://assets/fonts/zpix.ttf`）；
   - `autoload/game_manager.gd` 里 `ThemeDB.fallback_font = load("res://assets/fonts/zpix.ttf")`。
   仅设置 `ThemeDB.fallback_font` 在 Web 导出中**不足以**渲染 CJK（实测会显示 hex 方块）。
9. **Web 导出**：`variant/thread_support=false`（单线程）、Compatibility 渲染器、WebGL2。客户端不得包含 API Key、数据库凭据或服务器私有配置；客户端 API 地址必须同源推导（`NetworkManager._detect_base_url()`），不要硬编码 `localhost`。
10. **不伪造测试结果 / Agent 记录**：所有观察器数据来自真实世界状态；`docs/TESTING.md` 中未执行的测试必须写「未测试」。

## 3. 目录速查

| 位置 | 职责 |
|---|---|
| `backend/app/simulation/world_engine.py` | 世界主循环 `tick()`、分钟推进、天气 / 事件 / 社交检查、持久化、广播 |
| `backend/app/simulation/npc_system.py` | NPC 状态机、日程、需求、寻路路线（跨场景多段）、动作完成 / 取消 / 失败、占用检查 |
| `backend/app/simulation/event_system.py` | 事件条件、冷却、互斥、效果应用与恢复 |
| `backend/app/agents/dialogue.py` | 对话主流程：去重 → 限流 → 记忆检索 → LLM / Mock → 校验 → 关系 / 记忆 / 对话落库 → 主动消息 |
| `backend/app/services/mock_llm.py` | 人格化演示回复（意图识别、记忆复述、赠礼、关系信号） |
| `backend/app/services/llm_service.py` | 预算 `BudgetManager` + `LLMService` |
| `backend/app/memory/` | 评分公式（relevance 0.45 / importance 0.30 / recency 0.15 / emotion 0.10）、Top-5 检索、去重合并、上限淘汰 |
| `backend/app/api/` | 路由（统一 `{success,data,error}` 信封）；`websocket.py` 为 `/ws/world` |
| `helloagents-ai-town/autoload/` | 6 个全局单例：EventBus、GameManager、AudioManager、NetworkManager、WorldState、SceneManager |
| `helloagents-ai-town/scripts/world/world_scene.gd` | 场景基类：背景 / 辉光 / 昼夜 / 灯光 / 雨 / NPC 同步 / 交互检测 / 摄像机模式 |
| `helloagents-ai-town/scripts/npc/npc.gd` | NPC 表现层：位置插值、动画、名字、气泡、点击（观察模式） |
| `helloagents-ai-town/scripts/ui/*.gd` | HUD / 对话 / 观察器 / 观察模式 / 手机 / 关系 / 事件 / 设置 / 标题页 |
| `helloagents-ai-town/scripts/camera/` | 观察摄像机、自动巡游（跨场景跟随、真实状态驱动） |
| `helloagents-ai-town/scripts/autopilot.gd` | 开发验收：`-- --autoshot=<dir>` 真实操作并截图 |
| `tools/art/` | 全部原创素材生成器（调色板、5x7 像素字体、角色、地图、室内、特效、音频） |

## 4. 修改后的验证清单

```bash
# 后端
cd backend && pytest -q                     # 期望 36 passed
python tools/validate_data.py               # 期望 0 errors
python tools/validate_assets.py             # 期望 0 errors

# Godot 脚本编译检查（无头跑 5 帧，不应出现 SCRIPT ERROR / Parse Error）
godot --headless --path helloagents-ai-town --quit-after 5

# 桌面端自动流程 + 截图
godot --path helloagents-ai-town --resolution 1280x720 -- --autoshot=<dir>

# Web 导出 + 真实浏览器验证
GODOT_BIN=<godot> bash tools/export_web.sh
python tools/browser_check.py <dir> http://127.0.0.1:8000/
```

## 5. 代码风格

- Python：类型标注 + `from __future__ import annotations`；异步 SQLAlchemy 2.x；新增配置必须进 `app/config.py` 并同步 `.env.example`。
- GDScript：静态类型尽量显式（`var x: bool = ...` 避免 `:=` 推断 Variant 报错）；UI 统一用 `UIKit` 工厂；新面板继承 `Control`，在 `_ready` 中 `UIKit.full_rect(self)`；需要刷新的面板自己在 `_process` 里限频刷新，不要每帧请求后端。
- 数据库改动：更新 `models.py` 并在 `connection.py` 的 `MIGRATIONS` 追加版本，保持向后兼容。
- 新增公共 WS 消息类型时同步更新 `WorldState.apply_message()`、`docs/API.md` 与 `docs/ARCHITECTURE.md`。

## 6. 已知坑位

- `HTTPRequest.request()` 在 Godot 4.8 只有 4 个参数，超时用 `http.timeout = 秒` 属性设置。
- 桌面端 Godot 不会自动保存 Cookie：`NetworkManager._store_cookie_from_headers()` 解析 `Set-Cookie` 并在后续请求手动带 `Cookie` 头；Web 端由浏览器处理，不要尝试读取 `Set-Cookie`。
- 桌面端 `_input` 不能作为变量名（与虚函数冲突）。
- Web 端 `JavaScriptBridge` 仅在 Web 存在，统一用 `Engine.has_singleton("JavaScriptBridge")` + `Engine.get_singleton(...).call("eval", ...)`。
- 字体导入 `compress=false`（`assets/fonts/zpix.ttf.import`），压缩字体数据在部分 Web 环境加载异常；未压缩后 pck 仍控制在 40MB 目标内。
- 强制推进时间的测试里，公共事件与社交是随机 / 冷却驱动的：测试需要显式隔离（清空 `event_system.events` 或设置 `world.last_social_at`）。
- `SceneManager.change_scene()` 是异步淡入淡出，调用方不要并发触发；`switching` 标志会拦截重入。
