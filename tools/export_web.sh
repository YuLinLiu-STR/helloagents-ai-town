#!/usr/bin/env bash
# NEON TOWN Web 导出脚本：检查 Godot / 模板 / 导出预设 / 资源，然后导出到 build/web。
# 用法：
#   bash tools/export_web.sh
#   GODOT_BIN=/path/to/godot bash tools/export_web.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_DIR="$ROOT/helloagents-ai-town"
OUT_DIR="$ROOT/build/web"
MIN_SIZE_KB=400

fail() { echo "[export_web] ERROR: $*" >&2; exit 1; }
info() { echo "[export_web] $*"; }

# 1) 查找 Godot 可执行文件
GODOT="${GODOT_BIN:-}"
if [ -z "$GODOT" ]; then
  for cand in godot godot4 godot4.8 "/d/tools/godot/Godot_v4.8-stable_win64_console.exe"; do
    if command -v "$cand" >/dev/null 2>&1; then GODOT="$(command -v "$cand")"; break; fi
    if [ -x "$cand" ]; then GODOT="$cand"; break; fi
  done
fi
[ -n "$GODOT" ] || fail "未找到 Godot 可执行文件。请安装 Godot 4.x 或设置 GODOT_BIN 环境变量。"
[ -x "$GODOT" ] || command -v "$GODOT" >/dev/null 2>&1 || fail "Godot 不可执行: $GODOT"
info "Godot: $GODOT"

# 2) 检查 Godot 版本
VERSION_RAW="$("$GODOT" --version 2>/dev/null | head -n 1 | tr -d '\r')"
info "版本: $VERSION_RAW"
case "$VERSION_RAW" in
  4.*) ;;
  *) fail "需要 Godot 4.x，当前为: $VERSION_RAW" ;;
esac
VERSION_SHORT="$(echo "$VERSION_RAW" | sed -E 's/^([0-9]+\.[0-9]+(\.[0-9]+)?\.[a-z0-9]+).*/\1/')"
info "模板目录版本: $VERSION_SHORT"

# 3) 检查 Export Templates
TPL_CANDIDATES=(
  "${GODOT_TEMPLATES_DIR:-}"
  "$HOME/.local/share/godot/export_templates/$VERSION_SHORT"
  "$HOME/Library/Application Support/Godot/export_templates/$VERSION_SHORT"
  "${APPDATA:-}/Godot/export_templates/$VERSION_SHORT"
)
TPL_DIR=""
for d in "${TPL_CANDIDATES[@]}"; do
  if [ -n "$d" ] && [ -d "$d" ]; then TPL_DIR="$d"; break; fi
done
[ -n "$TPL_DIR" ] || fail "未找到 Godot 导出模板目录（版本 $VERSION_SHORT）。请在编辑器中安装 Export Templates，或把模板解压到 ~/.local/share/godot/export_templates/$VERSION_SHORT/"
if [ ! -f "$TPL_DIR/web_nothreads_release.zip" ] && [ ! -f "$TPL_DIR/web_release.zip" ]; then
  fail "模板目录 $TPL_DIR 中缺少 Web 导出模板（web_nothreads_release.zip / web_release.zip）"
fi
info "模板: $TPL_DIR"

# 4) 检查导出预设
[ -f "$PROJECT_DIR/export_presets.cfg" ] || fail "缺少 export_presets.cfg"
grep -q 'name="Web"' "$PROJECT_DIR/export_presets.cfg" || fail "export_presets.cfg 中缺少名为 Web 的导出预设"
grep -q 'variant/thread_support=false' "$PROJECT_DIR/export_presets.cfg" || info "提示：Web 预设未显式关闭线程支持"

# 5) 检查关键资源
for f in project.godot scenes/main.tscn assets/fonts/zpix.ttf assets/tilesets/town_bg.png data/town_layout.json; do
  [ -e "$PROJECT_DIR/$f" ] || fail "缺少项目资源: $f"
done

# 6) 导入资源
mkdir -p "$OUT_DIR"
info "导入项目资源…"
"$GODOT" --headless --path "$PROJECT_DIR" --import >/tmp/neon_import.log 2>&1 || {
  tail -n 30 /tmp/neon_import.log >&2; fail "Godot 资源导入失败"; }
if grep -qE "SCRIPT ERROR|Parse Error" /tmp/neon_import.log; then
  grep -E "SCRIPT ERROR|Parse Error" /tmp/neon_import.log >&2; fail "存在 GDScript 编译错误"; fi

# 7) 导出 Web
info "导出 Web 版本到 $OUT_DIR …"
rm -f "$OUT_DIR"/index.html "$OUT_DIR"/index.js "$OUT_DIR"/index.wasm "$OUT_DIR"/index.pck "$OUT_DIR"/index.audio.worklet.js "$OUT_DIR"/index.audio.position.worklet.js "$OUT_DIR"/index.icon.png "$OUT_DIR"/index.apple-touch-icon.png
set +e
"$GODOT" --headless --path "$PROJECT_DIR" --export-release "Web" "$OUT_DIR/index.html" >/tmp/neon_export.log 2>&1
EXPORT_CODE=$?
set -e
if [ $EXPORT_CODE -ne 0 ]; then
  tail -n 40 /tmp/neon_export.log >&2
  fail "Web 导出失败（退出码 $EXPORT_CODE）"
fi

# 8) 检查导出结果
for f in index.html index.js index.wasm index.pck; do
  [ -s "$OUT_DIR/$f" ] || { tail -n 30 /tmp/neon_export.log >&2; fail "导出产物缺失: build/web/$f"; }
done
WASM_KB=$(du -k "$OUT_DIR/index.wasm" | cut -f1)
PCK_KB=$(du -k "$OUT_DIR/index.pck" | cut -f1)
[ "$WASM_KB" -ge "$MIN_SIZE_KB" ] || fail "index.wasm 大小异常（${WASM_KB}KB）"
info "导出完成:"
ls -lh "$OUT_DIR" | sed 's/^/[export_web]   /'
TOTAL_KB=$(du -sk "$OUT_DIR" | cut -f1)
info "产物总大小: $((TOTAL_KB / 1024)) MB (wasm ${WASM_KB}KB, pck ${PCK_KB}KB)"
if [ "$TOTAL_KB" -gt 40960 ]; then info "警告：产物超过 40MB 目标"; fi
exit 0
