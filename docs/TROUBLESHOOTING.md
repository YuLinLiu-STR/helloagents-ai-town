# 故障排查（TROUBLESHOOTING）

## 1. Web 版相关

### 中文显示为带十六进制数字的方块（tofu）
**原因**：Godot Web 导出不提供系统字体回退；仅设置 `ThemeDB.fallback_font` 在 Web 构建中不足以渲染 CJK。
**已修复方案**（本仓库已实现，勿回退）：
1. `helloagents-ai-town/resources/themes/default_theme.tres` 定义 `default_font = res://assets/fonts/zpix.ttf`；
2. `project.godot` 中 `[gui] theme/custom="res://resources/themes/default_theme.tres"`；
3. `autoload/game_manager.gd` 仍保留 `ThemeDB.fallback_font` 设置；
4. `assets/fonts/zpix.ttf.import` 中 `compress=false`；
5. 修改后必须重新执行 `tools/export_web.sh` 并确认 `index.pck` 包含新字体（约 6.6MB）。

### 页面加载失败 / 一直黑屏
- 必须通过 HTTP(S) 访问，不能 `file://` 直接打开 `index.html`。
- 单线程构建不需要 `Cross-Origin-Isolation` / `SharedArrayBuffer` 响应头；如果浏览器控制台提示缺少该特性，说明误用了多线程模板，请确认 `export_presets.cfg` 中 `variant/thread_support=false` 并重新导出。
- 确认 `index.wasm` 的 `Content-Type: application/wasm`（Caddy 配置已处理；后端本地托管由 Starlette 自动设置）。

### 游戏能进但接口 401 / 无法发送对话
- 生产环境必须 HTTPS + `SESSION_COOKIE_SECURE=true`；若用 HTTP 访问则把 `SESSION_COOKIE_SECURE=false`。
- 前端必须与 API 同源（通过 Caddy 或本地后端托管）；跨端口跨源时 `SameSite=Lax` Cookie 不会发送。
- 检查 `PUBLIC_ORIGIN` 是否与浏览器地址栏完全一致（含协议与端口）。

### 浏览器里 WebSocket 一直「重连中…」随后变「轮询同步」
- 反代未转发 `Upgrade` / `Connection` 头（见 `docs/DEPLOYMENT.md` 第 4 节 Nginx 示例）。
- 后端不可用时会自动退化为每 4 秒 HTTP 轮询，不会崩溃；恢复后自动重连并 `sync` 全量世界状态。

### 资源加载进度卡住
- 标题页进度来自 `ResourceLoader.load_threaded_request` 的真实状态；若 `LOAD_LIST` 中某路径不存在会被视为已完成。检查是否误删了 `assets/` 下文件（`python tools/validate_assets.py`）。

## 2. 桌面版 Godot 相关

### 桌面版能进入游戏但发送对话返回「会话不存在或已过期」
- 桌面端 `HTTPRequest` 不会自动保存 Cookie：`NetworkManager._store_cookie_from_headers()` 依赖响应头 `Set-Cookie`。若后端被改为不返回该头或经过会剥离该头的代理，桌面端会丢失会话。
- 本地开发请直接连接 `http://127.0.0.1:8000`（不要经过 HTTPS 反代 + `SESSION_COOKIE_SECURE=true`）。

### 桌面版连接地址不对
- 默认 `http://127.0.0.1:8000`；可在 `project.godot` 增加 `neon/api_base="http://..."` 覆盖。Web 版永远使用 `window.location.origin`。

### 脚本编译错误 / 场景打不开
```bash
godot --headless --path helloagents-ai-town --import 2>&1 | grep -E "SCRIPT ERROR|Parse Error"
godot --headless --path helloagents-ai-town --quit-after 5
```
常见原因：
- `var x := ...` 从 Variant 推断类型失败 → 显式写类型（如 `var active: bool = str(k) == _tab`）。
- 变量名与内置虚函数冲突（如 `_input`）→ 改名。
- 在非 Web 平台直接写 `JavaScriptBridge.eval(...)` → 用 `Engine.has_singleton("JavaScriptBridge")` + `Engine.get_singleton("JavaScriptBridge").call("eval", ...)`。

### 字体在桌面正常、在 Web 变方块
见 1.1；桌面有系统字体回退，容易掩盖问题，请始终以 Chrome 实测为准。

## 3. Web 导出相关

### `tools/export_web.sh` 报找不到模板
- 模板目录：Linux `~/.local/share/godot/export_templates/<版本>`、macOS `~/Library/Application Support/Godot/export_templates/<版本>`、Windows `%APPDATA%/Godot/export_templates/<版本>`；版本形如 `4.8.stable`（取 `godot --version` 前三段）。
- 可在 Godot 编辑器「编辑器 → 管理导出模板」安装；或只缺 Web 部分时运行 `python tools/fetch_web_templates.py`（通过 HTTP Range 从官方 `.tpz` 中仅提取 `web_*.zip` 与 `version.txt`，需要网络可访问 GitHub Release；本机网络不稳定时可重复运行，脚本会跳过已下载文件）。
- 导出预设 `name="Web"` 且 `variant/thread_support=false` 必须存在。

### 导出产物过大或 wasm 缺失
- 正常产物：`index.html`、`index.js`、`index.wasm`（约 31MB）、`index.pck`（约 6.6MB）、`index.png`、`index.icon.png`、`index.apple-touch-icon.png`、`index.audio.worklet.js`、`index.audio.position.worklet.js`。
- 若 `index.pck` 明显偏小（如 < 1MB），说明字体或资源未导入，请先 `--headless --import`。

## 4. 后端相关

### 启动报 `index ix_sessions_expires_at already exists`
- 旧数据库结构冲突；删除 `backend/data/town.db*` 重新初始化，或确认使用当前版本 `models.py`。

### `database is locked`
- SQLite 已启用 WAL 与 `busy_timeout=5000`；请确保只运行一个后端进程（单 worker），不要同时用多个终端启动同一数据库的 uvicorn。

### 世界时间不走了
- 设计行为：`WORLD_PAUSE_WHEN_IDLE=true` 且无 WebSocket 连接、超过 `WORLD_IDLE_TIMEOUT_SECONDS`（默认 300 秒）没有任何请求时会暂停并保存；打开页面或调用任意 API 即自动恢复。
- 本地测试可设置 `WORLD_PAUSE_WHEN_IDLE=false`。

### NPC 不社交 / 不触发事件
- NPC 社交全局冷却默认 180 秒（现实时间），且需要同一场景内有对话库匹配的配对；事件检查默认每 20 秒一次、概率触发、事件间至少间隔 45 游戏分钟、受时间窗 / 天气 / 星期 / 冷却天数限制。可用 `NPC_SOCIAL_INTERVAL_SECONDS`、`WORLD_EVENT_CHECK_SECONDS` 调低加速演示。
- 演示环境若想更快看到社交，可把 `NPC_SOCIAL_INTERVAL_SECONDS` 设为 `45`。

### 对话返回 `source: "demo"` 但已配置 LLM
- 检查 `/api/health` 的 `llm_enabled` 是否为 true（需要 `LLM_ENABLED=true` 且 `LLM_API_KEY / LLM_BASE_URL / LLM_MODEL` 均非空）。
- 查看后端日志：`HelloAgents SDK 调用失败，尝试 HTTP 直连` / `LLM 调用失败` / `LLM 输出格式异常` / `LLM 预算不足`。
- 超出每日预算（默认 300 次 / 40 万输入 token / 8 万输出 token）会静默降级为 demo，次日（UTC 0 点）重置。
- 响应中 `degraded=true` 表示启用过 LLM 但本次失败回退。

### 本地直接运行读取了 Docker 的 `.env`
- 仓库根目录 `.env` 面向 Docker（`DATABASE_URL=sqlite+aiosqlite:////data/town.db`）。本地运行时用环境变量覆盖：`DATABASE_URL="sqlite+aiosqlite:///./data/town.db"`，或直接删除 / 修改 `.env`。

## 5. Docker / 部署相关

### Docker Desktop 启动失败（本机开发）
- 本机测试环境沙箱阻止 `wsl.exe`，Docker Desktop 无法启动；这不是项目问题。可在允许 WSL 的机器上使用 Docker，或改用本地方式运行。

### `docker compose` 提示 `.env` 不存在
`cp .env.example .env` 并按实际域名修改。

### 容器健康检查失败
- `docker compose logs --tail=100 backend`；
- 确认 `.env` 中 `DATABASE_URL` 指向 `/data/town.db`（4 个斜杠：`sqlite+aiosqlite:////data/town.db`）；
- 确认数据卷 `town_data` 可写（镜像内以 uid 10001 运行）。

### 端口 80/443 被占用
使用 `docker compose -f compose.yaml -f compose.local.yaml up -d --build`（仅监听 `127.0.0.1:18080`），由现有反向代理接入；`deploy/deploy.sh` 检测到端口占用时也会给出提示并停止，不会覆盖现有服务。

## 6. 测试相关

### 测试偶发失败
- 世界模拟测试涉及随机事件 / 社交冷却：`test_npc_schedule_transition` 显式清空事件并设置 `last_social_at`；新增类似测试请同样隔离随机性。
- 每个测试模块使用独立临时数据库（`tests/conftest.py::app_client`）；不要在测试之间共享全局 engine 状态。
- 运行 `cd backend && ../.venv/Scripts/python.exe -m pytest -q` 应得到 `36 passed`。

### 浏览器验证脚本（`tools/browser_check.py`）失败
- 需要本机安装 Chrome（`C:\Program Files\Google\Chrome\Application\chrome.exe`）或 Edge；
- 需要后端已启动并托管 `build/web`（`http://127.0.0.1:8000/`）；
- 无头 Chrome 使用 SwiftShader 软件渲染，速度较慢：脚本已为标题加载（14s）、进入游戏（18s）、手机面板（5s）等预留等待；机器较慢时可适当加大 `asyncio.sleep`；
- 端口 `9333` 被占用时修改脚本顶部 `PORT`。
