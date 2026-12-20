#!/usr/bin/env bash
# 从备份文件恢复数据库（SQLite 一致性恢复）
# 用法：bash deploy/restore.sh ./backups/town-backup-20260101-120000.db
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
DC="docker compose"; docker compose version >/dev/null 2>&1 || DC="docker-compose"
FILE="${1:-}"
[ -n "$FILE" ] || { echo "用法: bash deploy/restore.sh <备份文件.db>" >&2; exit 1; }
[ -s "$FILE" ] || { echo "备份文件不存在或为空: $FILE" >&2; exit 1; }
echo "[restore] 备份当前数据到 backups/pre-restore-$(date +%Y%m%d-%H%M%S).db …"
bash deploy/backup.sh || true

echo "[restore] 上传备份文件到容器…"
$DC -f compose.yaml cp "$FILE" backend:/data/restore.db

echo "[restore] 停止后端并恢复数据库…"
$DC -f compose.yaml stop backend
$DC -f compose.yaml run --rm --no-deps backend python - <<'PY'
import os, sqlite3
dst_path = os.environ.get("DATABASE_URL", "sqlite+aiosqlite:////data/town.db").split("///")[-1]
src = sqlite3.connect("/data/restore.db")
dst = sqlite3.connect(dst_path)
with dst:
    src.backup(dst)
dst.execute("PRAGMA wal_checkpoint(TRUNCATE)")
dst.close(); src.close()
os.remove("/data/restore.db")
print("restore ok ->", dst_path)
PY
$DC -f compose.yaml start backend
echo "[restore] 等待健康检查…"
for i in $(seq 1 30); do
  if curl -fsS --max-time 3 "http://127.0.0.1:${NEON_HTTP_PORT:-80}/api/health" 2>/dev/null | grep -q '"status":"ok"'; then
    echo "[restore] 恢复完成，服务健康。"; exit 0
  fi
  sleep 2
done
echo "[restore] ERROR: 服务未恢复健康，请查看日志" >&2; exit 1
