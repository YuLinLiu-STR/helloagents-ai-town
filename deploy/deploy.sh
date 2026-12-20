#!/usr/bin/env bash
# NEON TOWN 一键部署脚本（Docker Compose）
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

info() { echo "[deploy] $*"; }
warn() { echo "[deploy] WARN: $*" >&2; }
fail() { echo "[deploy] ERROR: $*" >&2; exit 1; }

# 1) Docker
command -v docker >/dev/null 2>&1 || fail "未安装 Docker。请先安装 Docker Engine / Docker Desktop。"
docker info >/dev/null 2>&1 || fail "Docker 守护进程未运行，请先启动 Docker。"
info "Docker 可用: $(docker --version)"

# 2) Docker Compose
if docker compose version >/dev/null 2>&1; then
  DC="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  DC="docker-compose"
else
  fail "未找到 Docker Compose Plugin（docker compose）。"
fi
info "Compose 可用: $($DC version | head -n 1)"

# 3) 环境变量
if [ ! -f .env ]; then
  fail "缺少 .env 文件。请先执行：cp .env.example .env，并修改 SITE_ADDRESS / PUBLIC_ORIGIN 等配置。"
fi
set -a; # shellcheck disable=SC1091
. ./.env; set +a
[ -n "${SITE_ADDRESS:-}" ] || fail ".env 中缺少 SITE_ADDRESS"
[ -n "${PUBLIC_ORIGIN:-}" ] || fail ".env 中缺少 PUBLIC_ORIGIN"
info "站点地址: $SITE_ADDRESS  (PUBLIC_ORIGIN=$PUBLIC_ORIGIN)"

# 4) 端口检查
COMPOSE_FILES="-f compose.yaml"
if command -v ss >/dev/null 2>&1; then
  if ss -ltn 2>/dev/null | grep -qE ':(80|443)\s'; then
    warn "检测到 80/443 端口已被占用（可能已有 Nginx / 宝塔 / 其他服务）。"
    warn "不会覆盖现有配置。请改用本机端口模式：docker compose -f compose.yaml -f compose.local.yaml up -d --build"
    warn "然后由现有反向代理把域名转发到 127.0.0.1:18080。"
    if [ "${NEON_ALLOW_PORT_CONFLICT:-0}" != "1" ]; then
      fail "端口冲突，已停止部署（如确认由本脚本接管 80/443，可设置 NEON_ALLOW_PORT_CONFLICT=1 重试）。"
    fi
  fi
fi

# 5) Web 导出资源
if [ ! -s build/web/index.html ] || [ ! -s build/web/index.wasm ] || [ ! -s build/web/index.pck ]; then
  warn "build/web 缺少 Web 导出产物，尝试自动构建…"
  if bash tools/export_web.sh; then
    info "Web 导出完成。"
  else
    fail "Web 构建失败：请安装 Godot 4.x 与 Export Templates 后执行 make build-web，或将发布包解压到 build/web/。"
  fi
fi
info "Web 资源: $(du -sh build/web | cut -f1)"

# 6) 校验 compose 配置
$DC -f compose.yaml config -q || fail "compose.yaml 配置校验失败"
info "compose 配置校验通过"

# 7) 构建并启动
info "构建并启动容器…"
$DC -f compose.yaml up -d --build

# 8) 等待健康检查
info "等待后端健康检查…"
HEALTH_URL="http://127.0.0.1:${NEON_HTTP_PORT:-80}/api/health"
OK=0
for i in $(seq 1 40); do
  if curl -fsS --max-time 3 "$HEALTH_URL" 2>/dev/null | grep -q '"status":"ok"'; then OK=1; break; fi
  sleep 2
done
if [ "$OK" != "1" ]; then
  $DC -f compose.yaml ps || true
  $DC -f compose.yaml logs --tail=40 backend || true
  fail "健康检查未通过：$HEALTH_URL"
fi
info "健康检查通过: $HEALTH_URL"

# 9) 检查首页与 WASM
BASE="http://127.0.0.1:${NEON_HTTP_PORT:-80}"
curl -fsS --max-time 5 "$BASE/" | grep -qi "<html" || fail "首页检查失败"
CT="$(curl -fsSI --max-time 5 "$BASE/index.wasm" | tr -d '\r' | awk -F': ' 'tolower($1)=="content-type"{print $2}' | head -n 1)"
case "$CT" in
  application/wasm*) info "WASM 资源 Content-Type: $CT" ;;
  *) warn "index.wasm Content-Type 为 '$CT'（预期 application/wasm）" ;;
esac

# 10) 完成
echo
info "部署完成！"
info "访问地址: ${PUBLIC_ORIGIN:-http://localhost}"
info "常用命令: $DC -f compose.yaml ps | logs -f backend | down"
