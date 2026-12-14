#!/usr/bin/env bash
# story-motion-studio 一键彻底卸载脚本（macOS / Linux）
# 按 4 大类精准清理与本技能相关的全部代码、隔离软件运行时、缓存临时文件与 Agent 注册链接，做到 0 残留。
#
# 用法：
#   curl -fsSL https://raw.githubusercontent.com/yangmuye814/story-motion-studio/main/uninstall.sh | bash
#   bash ~/.agents/skills/story-motion-studio/uninstall.sh --cache-only   # 仅清缓存与依赖，保留代码
set -euo pipefail

CACHE_ONLY=0
for arg in "$@"; do
  if [ "$arg" = "--cache-only" ]; then
    CACHE_ONLY=1
  fi
done

# 先切到用户主目录，防止 cwd 占用即将删除的目录
cd "$HOME"

SKILL_NAME="story-motion-studio"
ENTRY_DIR="${STORY_MOTION_HOME:-$HOME/.agents/skills/$SKILL_NAME}"

KNOWN_LINKS=(
  "$ENTRY_DIR"
  "$HOME/.claude/skills/$SKILL_NAME"
  "$HOME/.codex/skills/$SKILL_NAME"
  "$HOME/.cursor/skills/$SKILL_NAME"
)

INSTALL_DIR=""
MANIFEST_PATH=""

for cand in "${KNOWN_LINKS[@]}"; do
  if [ -e "$cand" ]; then
    real="$(cd "$cand" 2>/dev/null && pwd -P || true)"
    if [ -n "$real" ] && [ -f "$real/.install-manifest.json" ]; then
      INSTALL_DIR="$real"
      MANIFEST_PATH="$real/.install-manifest.json"
      break
    elif [ -z "$INSTALL_DIR" ] && [ -n "$real" ] && [ -f "$real/SKILL.md" ]; then
      INSTALL_DIR="$real"
    fi
  fi
done

echo ""
echo "================================================================"
echo "  story-motion-studio · 一键归类彻底卸载 (macOS / Linux)"
echo "================================================================"

if [ -z "$INSTALL_DIR" ]; then
  echo "[INFO] 未检测到已安装的 story-motion-studio 技能目录。"
  for lp in "${KNOWN_LINKS[@]}"; do
    if [ -L "$lp" ]; then
      rm -f "$lp"
      echo "  [DEL ] 已清理残留失效软链: $lp"
    fi
  done
  echo "  当前系统已干净，无需清理。"
  exit 0
fi

TOTAL_SIZE="$(du -sh "$INSTALL_DIR" 2>/dev/null | awk '{print $1}' || echo 'unknown')"
echo "检测到安装目录: $INSTALL_DIR (总占用约 $TOTAL_SIZE)"
echo ""

# [Category 1/4] 专属隔离软件运行时 (.venv / node_modules)
echo "-> [1/4] 清理专属隔离软件运行时（Python .venv/ffmpeg + studio/runtime/node_modules）..."
for p in "$INSTALL_DIR/.venv" "$INSTALL_DIR/studio/runtime/node_modules"; do
  if [ -e "$p" ]; then
    rm -rf "$p"
    echo "  [DEL ] $p"
  fi
done

# [Category 2/4] 专属缓存与临时渲染产物 (.cache / build / out / __pycache__ / puppeteer temp)
echo "-> [2/4] 清理专属缓存与临时渲染产物（.cache / build / out / __pycache__）..."
for p in \
  "$INSTALL_DIR/.cache" \
  "$INSTALL_DIR/studio/build" \
  "$INSTALL_DIR/studio/out" \
  "$INSTALL_DIR/studio/engine/__pycache__"
do
  if [ -e "$p" ]; then
    rm -rf "$p"
    echo "  [DEL ] $p"
  fi
done

TMP_ROOT="${TMPDIR:-/tmp}"
for tp in "$TMP_ROOT"/puppeteer_dev_chrome_profile-*; do
  if [ -e "$tp" ]; then
    rm -rf "$tp"
    echo "  [DEL ] $tp"
  fi
done

find "$INSTALL_DIR" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
find "$INSTALL_DIR" -name "*.pyc" -type f -delete 2>/dev/null || true

if [ "$CACHE_ONLY" -eq 1 ]; then
  echo ""
  echo "✓ [--cache-only] 已清空全部隔离依赖与缓存，技能代码本体已保留: $INSTALL_DIR"
  exit 0
fi

# [Category 3/4] Agent 技能注册链接
echo "-> [3/4] 移除 Agent 技能注册链接 (Claude Code / Codex / Cursor / Agents)..."
for lp in "${KNOWN_LINKS[@]}"; do
  if [ -L "$lp" ]; then
    target="$(cd "$lp" 2>/dev/null && pwd -P || true)"
    if [ "$target" = "$INSTALL_DIR" ] || [ -z "$target" ]; then
      rm -f "$lp"
      echo "  [DEL ] $lp"
    fi
  fi
done

# 同时清理清单里记录的其他软链
if [ -n "$MANIFEST_PATH" ] && [ -f "$MANIFEST_PATH" ] && command -v python3 >/dev/null 2>&1; then
  python3 - "$MANIFEST_PATH" <<'PYEOF'
import json, os, sys
try:
    m = json.load(open(sys.argv[1], encoding="utf-8"))
    for lp in m.get("categories", {}).get("agentLinks", []):
        if os.path.islink(lp):
            os.unlink(lp)
            print(f"  [DEL ] {lp}")
except Exception:
    pass
PYEOF
fi

# [Category 4/4] 技能本体代码、模板与离线素材目录
echo "-> [4/4] 删除技能本体代码、模板与全部离线素材目录..."
if [ -d "$INSTALL_DIR" ]; then
  rm -rf "$INSTALL_DIR"
  echo "  [DEL ] $INSTALL_DIR"
fi

echo ""
echo "================================================================"
echo "  卸载完成！与 story-motion-studio 相关的代码、隔离软件、缓存与链接已全部清零"
echo "  （本机全局 Python、Node.js、Chrome/Edge 及其他项目均未受任何影响）"
echo "================================================================"
