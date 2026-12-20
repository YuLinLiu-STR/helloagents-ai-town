#!/usr/bin/env bash
# 更新部署：拉取代码 → 备份数据库 → 可选重建 Web → 重新构建并启动 → 健康检查
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
DC="docker compose"; docker compose version >/dev/null 2>&1 || DC="docker-compose"

echo "[update] 1/5 备份数据库…"
bash deploy/backup.sh || echo "[update] WARN: 备份失败（首次部署可忽略）"

echo "[update] 2/5 拉取代码…"
if [ -d .git ]; then git pull --ff-only || echo "[update] WARN: git pull 失败，继续使用当前代码"; else echo "[update] 非 git 仓库，跳过"; fi

if [ "${NEON_REBUILD_WEB:-0}" = "1" ]; then
  echo "[update] 3/5 重新导出 Web…"
  bash tools/export_web.sh
else
  echo "[update] 3/5 跳过 Web 重建（设置 NEON_REBUILD_WEB=1 可启用）"
fi

echo "[update] 4/5 重新构建并启动容器…"
$DC -f compose.yaml up -d --build

echo "[update] 5/5 等待健康检查…"
for i in $(seq 1 40); do
  if curl -fsS --max-time 3 "http://127.0.0.1:${NEON_HTTP_PORT:-80}/api/health" 2>/dev/null | grep -q '"status":"ok"'; then
    echo "[update] 完成，服务健康。"; exit 0
  fi
  sleep 2
done
$DC -f compose.yaml logs --tail=40 backend || true
echo "[update] ERROR: 健康检查未通过" >&2; exit 1
