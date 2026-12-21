# 部署文档（DEPLOYMENT）

## 1. 服务器要求

| 资源 | 最低 | 推荐 |
|---|---|---|
| CPU | 1 核 | 2 核 |
| 内存 | 2GB | 4GB |
| 硬盘 | 10GB | 20–40GB |
| 带宽 | 5Mbps | 10–20Mbps |
| GPU | 不需要 | 不需要 |
| 系统 | Ubuntu 22.04 | Ubuntu 24.04 LTS |

需要安装：Docker Engine、Docker Compose Plugin、Git。游戏画面在访客浏览器中运行，服务器只负责静态文件、FastAPI、NPC 模拟、SQLite 与（可选的）云端大模型请求。

## 2. 架构与端口

```text
Internet ──HTTPS(443)/HTTP(80)──▶ Caddy (caddy:2.8.4-alpine)
                                   ├─ /api/*  → reverse_proxy backend:8000
                                   ├─ /ws/*   → reverse_proxy backend:8000
                                   └─ /*      → file_server /srv（= ./build/web 只读挂载）
backend（FastAPI，单 worker，仅 expose 8000，不对外发布）──▶ /data/town.db（volume town_data）
```

- 第一版**保持 1 个 uvicorn worker**，避免多 worker 重复推进世界时间、重复执行 NPC 行为或重复调用大模型。
- 后端 8000 端口不发布到公网，只通过 Caddy 反代。
- `compose.yaml` 中 Caddy 镜像固定为 `caddy:2.8.4-alpine`，后端基础镜像 `python:3.12-slim`。

## 3. 首次部署步骤

```bash
# 1) 获取代码
cd /opt
git clone <项目仓库地址> neon-town
cd neon-town

# 2) 配置环境变量
cp .env.example .env
nano .env
```

必须修改：

```env
SITE_ADDRESS=town.example.com            # 你的真实域名（Caddy 自动申请 HTTPS 证书）
PUBLIC_ORIGIN=https://town.example.com   # 与访问地址完全一致
```

生产环境保持：

```env
APP_ENV=production
DEBUG=false
SESSION_COOKIE_SECURE=true
DATABASE_URL=sqlite+aiosqlite:////data/town.db
```

如需真实大模型：

```env
LLM_ENABLED=true
LLM_BASE_URL=https://你的模型服务地址/v1
LLM_API_KEY=你的API密钥
LLM_MODEL=你的模型名称
```

已实测可用的 DeepSeek 配置（OpenAI 兼容；适配器会请求 JSON 模式，服务端不支持时自动关闭并重试）：

```env
LLM_ENABLED=true
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=sk-你的密钥
LLM_MODEL=deepseek-chat
```

不配置则自动为 Demo 模式。

```bash
# 3) 构建 Web 游戏（二选一）
make build-web                     # 需要本机 Godot 4.x + Export Templates（见 DEVELOPMENT.md）
# 或者：使用随仓库提供的 Web 发布包
unzip dist/neon-town-web-1.0.0.zip -d build/web

# 4) 校验并启动
docker compose config -q           # 不要把展开后的配置（含密钥）写入公开日志
docker compose up -d --build
# 或者一键：bash deploy/deploy.sh

# 5) 检查
docker compose ps
docker compose logs -f backend
curl https://town.example.com/api/health
```

### 域名与 HTTPS
1. 域名 A/AAAA 记录解析到服务器公网 IP；
2. 云服务器安全组放行 80、443（HTTP-01 验证与跳转需要 80）；
3. Caddy 自动申请与续期证书；
4. 浏览器访问 `https://town.example.com`。

## 4. 服务器已有其他服务（80/443 被占用）

如果服务器上已有 Nginx / 宝塔面板 / Caddy 占用 80 或 443，**不要覆盖现有配置**。使用本机端口覆盖文件，仅监听 `127.0.0.1:18080`，由现有反向代理接入：

```bash
docker compose -f compose.yaml -f compose.local.yaml up -d --build
# 访问本机验证
curl http://127.0.0.1:18080/api/health
```

现有 Nginx 增加一个站点（示例）：

```nginx
server {
    listen 443 ssl http2;
    server_name town.example.com;
    # ssl_certificate ...; ssl_certificate_key ...;

    location /api/ { proxy_pass http://127.0.0.1:18080; proxy_set_header Host $host; proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for; proxy_set_header X-Forwarded-Proto $scheme; }
    location /ws/  { proxy_pass http://127.0.0.1:18080; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_set_header Host $host; proxy_read_timeout 3600s; }
    location /     { proxy_pass http://127.0.0.1:18080; proxy_set_header Host $host; proxy_set_header X-Forwarded-Proto $scheme; }
}
```

此时 `.env` 中 `PUBLIC_ORIGIN=https://town.example.com`（与浏览器访问来源一致即可通过同源校验；`SESSION_COOKIE_SECURE=true` 必须配合 HTTPS 使用）。

## 5. 环境变量说明

完整模板见 `.env.example`。

### Application
| 变量 | 默认 | 说明 |
|---|---|---|
| `APP_NAME` | NeonTown | 应用名 |
| `APP_ENV` | production | `production` 时关闭 `/api/docs`、启用严格来源校验、隐藏内部错误 |
| `DEBUG` | false | 调试标志 |
| `SITE_ADDRESS` | town.example.com | Caddy 站点地址（`Caddyfile` 使用 `{$SITE_ADDRESS}`） |
| `PUBLIC_ORIGIN` | https://town.example.com | 允许的同源 Origin（REST / WS / CORS） |

### Database
| `DATABASE_URL` | sqlite+aiosqlite:////data/town.db | 容器内数据卷 `/data`；本地开发改为 `sqlite+aiosqlite:///./data/town.db` |

### LLM 与成本
| 变量 | 默认 | 说明 |
|---|---|---|
| `LLM_ENABLED` | false | 总开关 |
| `LLM_PROVIDER` | openai_compatible | OpenAI 兼容协议 |
| `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` | — | 三项齐全且启用才为 AI Online |
| `LLM_TEMPERATURE` / `LLM_MAX_TOKENS` / `LLM_TIMEOUT_SECONDS` / `LLM_MAX_CONCURRENCY` | 0.75 / 256 / 20 / 3 | 生成与并发参数 |
| `LLM_INPUT_PRICE_PER_MILLION` / `LLM_OUTPUT_PRICE_PER_MILLION` | 未设置 | 仅在配置后于用量统计中给出估算费用，未配置不显示虚构费用 |
| `LLM_DAILY_REQUEST_LIMIT` / `LLM_DAILY_INPUT_TOKEN_LIMIT` / `LLM_DAILY_OUTPUT_TOKEN_LIMIT` | 300 / 400000 / 80000 | 全站每日预算（最高优先级，并发预留） |
| `SESSION_CHAT_PER_MINUTE` / `SESSION_CHAT_PER_HOUR` / `IP_CHAT_PER_MINUTE` | 6 / 50 / 12 | 对话限流 |
| `MAX_MESSAGE_LENGTH` | 300 | 单条消息最大字符数 |

### 世界模拟与会话
| 变量 | 默认 | 说明 |
|---|---|---|
| `WORLD_MODE` | shared_demo | 共享展示世界 |
| `WORLD_TIME_SCALE` | 60 | 现实 1 秒 = 游戏 60 秒 |
| `WORLD_TICK_INTERVAL_SECONDS` | 1 | tick 间隔 |
| `WORLD_PAUSE_WHEN_IDLE` / `WORLD_IDLE_TIMEOUT_SECONDS` | true / 300 | 无访客 300 秒后暂停并保存 |
| `WORLD_SAVE_INTERVAL_SECONDS` | 60 | 世界存档间隔 |
| `NPC_SOCIAL_INTERVAL_SECONDS` | 180 | NPC 公共社交全局最小间隔（现实秒） |
| `NPC_PLAN_INTERVAL_SECONDS` | 300 | 规划间隔（预留配置） |
| `SESSION_TTL_HOURS` | 24 | 会话有效期与私人数据保留时间 |
| `SESSION_COOKIE_SECURE` | true | 生产必须 true（HTTPS） |
| `LOG_LEVEL` / `LOG_CHAT_CONTENT` | INFO / false | 默认不记录聊天内容 |

## 6. 运维

```bash
docker compose up -d            # 启动
docker compose down             # 停止（保留数据卷）
docker compose restart          # 重启（世界状态从最近存档恢复，不重复推进）
docker compose logs -f          # 日志
docker stats                    # 资源占用
docker compose ps               # 状态（含 healthcheck）
```

### 更新

```bash
bash deploy/update.sh                      # 备份 → git pull → 重新构建并启动 → 健康检查
NEON_REBUILD_WEB=1 bash deploy/update.sh   # 同时重新导出 Web（需 Godot）
```

> 更新 Web 资源时注意浏览器缓存：Caddy 对 `*.wasm *.pck *.js` 设置 `max-age=3600, must-revalidate`，对 `index.html` 设置 `no-cache`，确保旧 JS 与新 WASM/PCK 不长期错配。如需严格版本化，可在 Caddy 中改为按版本目录发布。

### 备份（SQLite 一致性备份）

```bash
bash deploy/backup.sh
# → backups/town-backup-YYYYmmdd-HHMMSS.db（保留最近 14 份）
```

脚本在 backend 容器内使用 Python `sqlite3.Connection.backup()`（SQLite Online Backup API），在 WAL 模式下也能得到一致快照，**不是**直接复制运行中的 `town.db` 主文件。

### 恢复

```bash
bash deploy/restore.sh ./backups/town-backup-20261220-221500.db
```

流程：先自动备份当前数据 → 上传备份文件到容器 `/data/restore.db` → 停止 backend → 使用 `docker compose run --rm --no-deps backend` 以 SQLite backup API 写回 `/data/town.db` 并 `wal_checkpoint(TRUNCATE)` → 启动 backend → 等待健康检查。

## 7. 数据与持久化

- 数据卷：`town_data`（`/data`，含 `town.db`、`town.db-wal`、`town.db-shm`）、`caddy_data`、`caddy_config`。
- 容器重建不会丢失世界存档；`docker compose down -v` 才会删除数据卷。
- 重启后恢复：世界时间 / 天气 / 事件、NPC 位置与状态、公共与私人记忆、关系、未过期会话、LLM 当日用量（`llm_usage` 按 UTC 日期汇总）。
- 过期会话在每次 `POST /sessions`（过期 Cookie）与每 300 秒维护任务中清理；超过 7 天的行为记录自动清理。

## 8. 安全清单

- [x] `.env` 不提交到 Git（`.gitignore`），仅 `.env.example` 入库。
- [x] 大模型密钥只存在于后端环境变量；客户端无任何密钥。
- [x] 后端 8000 不对外发布，只由 Caddy 反代。
- [x] 生产 `DEBUG=false`、`APP_ENV=production`（关闭 API 文档、启用严格同源）。
- [x] 会话 Cookie `HttpOnly + Secure + SameSite=Lax`。
- [x] 写操作同源校验、WebSocket Origin 校验、请求体 64KB 上限、消息 300 字上限。
- [x] 全站模型预算（请求 / 输入 / 输出 token）+ 并发上限 + 超时 + 限流。
- [x] 错误响应不包含堆栈、密钥或配置。
- [x] 备份使用 SQLite 一致性 API；备份文件位于 `backups/`（建议加入异地备份与权限 600）。

## 9. 故障排查（部署相关）

| 现象 | 处理 |
|---|---|
| `docker compose` 报 `.env not found` | `cp .env.example .env` 并填写 |
| Caddy 无法申请证书 | 检查域名解析、安全组 80/443、`SITE_ADDRESS` 是否为真实域名 |
| 页面能开但 API 403 `ORIGIN_NOT_ALLOWED` | `PUBLIC_ORIGIN` 必须与浏览器地址栏来源完全一致（含 https） |
| 登录后接口 401 | 生产必须 HTTPS + `SESSION_COOKIE_SECURE=true`；若临时用 HTTP 测试请设为 false |
| WebSocket 连不上、显示「轮询同步」 | 反代未转发 Upgrade 头；参考第 4 节 Nginx 配置 |
| 健康检查失败 | `docker compose logs --tail=100 backend`；确认 `/data` 可写（容器以 uid 10001 运行） |
| 中文显示为方块 | 确认 `build/web` 来自当前仓库的导出（含 `resources/themes/default_theme.tres` 与 `zpix.ttf`），不要使用旧的 Web 包 |
| 想重置世界 | 停止容器 → 删除数据卷 `docker compose down -v` → 重新 `up -d`（会清空所有存档与会话） |
