#!/usr/bin/env bash
# story-motion-studio 一键安装脚本（macOS / Linux）
# 用法：
#   curl -fsSL https://raw.githubusercontent.com/yangmuye814/story-motion-studio/main/install.sh | bash
set -euo pipefail

REPO_URL="https://github.com/yangmuye814/story-motion-studio.git"
SKILL_NAME="story-motion-studio"
BASE_DIR="${STORY_MOTION_HOME:-$HOME/.agents/skills/$SKILL_NAME}"

echo ""
echo "================================================================"
echo "  story-motion-studio · AI 视频制作技能一键安装 (macOS / Linux)"
echo "================================================================"

if ! command -v git >/dev/null 2>&1; then
  echo "[ERROR] 未检测到 git，请先安装 git。" >&2
  exit 1
fi

PY_BIN=""
if command -v python3 >/dev/null 2>&1; then
  PY_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PY_BIN="python"
else
  echo "[ERROR] 未检测到 Python 3.10+，请先安装 Python。" >&2
  exit 1
fi

if ! command -v node >/dev/null 2>&1; then
  echo "[WARN ] 未检测到 Node.js 18+（逐帧渲染需要），建议安装：https://nodejs.org/"
fi

mkdir -p "$(dirname "$BASE_DIR")"

if [ -d "$BASE_DIR/.git" ]; then
  echo "-> 检测到已安装，正在拉取最新版本: $BASE_DIR"
  git -C "$BASE_DIR" pull --ff-only origin main
elif [ -e "$BASE_DIR" ]; then
  echo "[WARN ] 目标路径已存在且非 Git 仓库: $BASE_DIR，跳过克隆并直接体检依赖。"
else
  echo "-> 正在克隆完整技能与离线素材库到: $BASE_DIR"
  git clone --depth 1 "$REPO_URL" "$BASE_DIR"
fi

CANONICAL_DIR="$(cd "$BASE_DIR" && pwd -P)"

for LINK_PATH in \
  "$HOME/.claude/skills/$SKILL_NAME" \
  "$HOME/.codex/skills/$SKILL_NAME" \
  "$HOME/.cursor/skills/$SKILL_NAME"
do
  mkdir -p "$(dirname "$LINK_PATH")"
  if [ -L "$LINK_PATH" ] || [ -e "$LINK_PATH" ]; then
    echo "  [LINK] 已存在: $LINK_PATH"
  else
    ln -s "$CANONICAL_DIR" "$LINK_PATH"
    echo "  [LINK] 已关联: $LINK_PATH -> $CANONICAL_DIR"
  fi
done

echo ""
echo "-> 正在安装渲染依赖并执行全项环境体检 (doctor.py --install)..."
set +e
"$PY_BIN" "$CANONICAL_DIR/studio/engine/doctor.py" --install
DOC_EXIT=$?
set -e

echo ""
echo "================================================================"
if [ "$DOC_EXIT" -eq 0 ]; then
  echo "  安装全部完成！现在可以在任意 Agent 中调用 story-motion-studio"
else
  echo "  技能已安装，部分本机环境（如 Chrome/Node）请按上方提示补齐"
fi
echo "  技能路径: $CANONICAL_DIR"
echo '  用法示例: "使用 story-motion-studio 技能，把这段内容做成 30 秒科普视频，先给我选合适的模板"'
echo "  在线画廊: https://yangmuye814.github.io/story-motion-studio/"
echo "================================================================"
