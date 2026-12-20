#!/usr/bin/env bash
# SQLite 一致性备份：使用 SQLite Online Backup API（而非直接复制运行中的 WAL 主文件）
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
DC="docker compose"; docker compose version >/dev/null 2>&1 || DC="docker-compose"
mkdir -p backups
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="backups/town-backup-${STAMP}.db"

echo "[backup] 在容器内执行 SQLite 一致性备份…"
$DC -f compose.yaml exec -T backend python - <<'PY'
import os, sqlite3, sys
src_path = os.environ.get("DATABASE_URL", "sqlite+aiosqlite:////data/town.db").split("///")[-1]
dst_path = "/data/backup_tmp.db"
if os.path.exists(dst_path):
    os.remove(dst_path)
src = sqlite3.connect(src_path)
dst = sqlite3.connect(dst_path)
with dst:
    src.backup(dst)
dst.close(); src.close()
print("backup ok:", src_path, "->", dst_path, os.path.getsize(dst_path), "bytes")
PY
$DC -f compose.yaml cp backend:/data/backup_tmp.db "$OUT"
$DC -f compose.yaml exec -T backend rm -f /data/backup_tmp.db
echo "[backup] 已保存: $OUT ($(du -h "$OUT" | cut -f1))"
# 保留最近 14 份
ls -1t backups/town-backup-*.db 2>/dev/null | tail -n +15 | xargs -r rm -f
