#!/usr/bin/env bash
# story-motion-studio 一键隔离安装脚本（macOS / Linux）
# 所有代码、专属软件依赖（.venv / node_modules）与缓存（.cache）严格归类在同一根目录，
# 不污染全局 Python / npm，随时可用 uninstall.sh 一键 0 残留彻底卸载。
#
# 用法：
#   curl -fsSL https://raw.githubusercontent.com/yangmuye814/story-motion-studio/main/install.sh | bash
set -euo pipefail

REPO_URL="https://github.com/yangmuye814/story-motion-studio.git"
SKILL_NAME="story-motion-studio"
BASE_DIR="${STORY_MOTION_HOME:-$HOME/.agents/skills/$SKILL_NAME}"

echo ""
echo "================================================================"
echo "  story-motion-studio · AI 视频制作技能一键隔离安装 (macOS / Linux)"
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
  echo "-> [1/4] 检测到已安装，正在更新代码与素材: $BASE_DIR"
  git -C "$BASE_DIR" pull --ff-only origin main
elif [ -e "$BASE_DIR" ]; then
  echo "[WARN ] 目标路径已存在且非 Git 仓库: $BASE_DIR，跳过克隆并直接补齐隔离依赖。"
else
  echo "-> [1/4] 正在克隆完整技能与离线素材库到: $BASE_DIR"
  git clone --depth 1 "$REPO_URL" "$BASE_DIR"
fi

CANONICAL_DIR="$(cd "$BASE_DIR" && pwd -P)"

echo "-> [2/4] 注册 Agent 技能链接 (Claude Code / Codex / Cursor)..."
MANAGED_LINKS=()
if [ -L "$BASE_DIR" ]; then
  MANAGED_LINKS+=("$BASE_DIR")
fi

for LINK_PATH in \
  "$HOME/.claude/skills/$SKILL_NAME" \
  "$HOME/.codex/skills/$SKILL_NAME" \
  "$HOME/.cursor/skills/$SKILL_NAME"
do
  mkdir -p "$(dirname "$LINK_PATH")"
  if [ -L "$LINK_PATH" ]; then
    LINK_REAL="$(cd "$LINK_PATH" 2>/dev/null && pwd -P || true)"
    if [ "$LINK_REAL" = "$CANONICAL_DIR" ]; then
      echo "  [LINK] 已就绪: $LINK_PATH"
      MANAGED_LINKS+=("$LINK_PATH")
    else
      echo "  [SKIP] 已有其他链接: $LINK_PATH"
    fi
  elif [ -e "$LINK_PATH" ]; then
    echo "  [SKIP] 已存在独立目录: $LINK_PATH"
  else
    ln -s "$CANONICAL_DIR" "$LINK_PATH"
    echo "  [LINK] 已关联: $LINK_PATH -> $CANONICAL_DIR"
    MANAGED_LINKS+=("$LINK_PATH")
  fi
done

echo ""
echo "-> [3/4] 在技能目录内安装隔离软件运行时 (.venv + node_modules) 与专属缓存 (.cache)..."
set +e
"$PY_BIN" "$CANONICAL_DIR/studio/engine/doctor.py" --install
DOC_EXIT=$?
set -e

echo "-> [4/4] 写入安装归类清单 (.install-manifest.json)..."
LINKS_JOINED=""
if [ "${#MANAGED_LINKS[@]}" -gt 0 ]; then
  LINKS_JOINED="$(printf '%s\n' "${MANAGED_LINKS[@]}")"
fi

"$PY_BIN" - "$CANONICAL_DIR" "$BASE_DIR" "$LINKS_JOINED" <<'PYEOF'
import datetime, json, os, sys
canon, entry, links_raw = sys.argv[1], sys.argv[2], sys.argv[3]
links = [l for l in links_raw.splitlines() if l.strip()]
manifest = {
    "skillName": "story-motion-studio",
    "installedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "platform": sys.platform,
    "installDir": canon,
    "entryDir": entry,
    "categories": {
        "agentLinks": links,
        "runtimes": [
            os.path.join(canon, ".venv"),
            os.path.join(canon, "studio", "runtime", "node_modules"),
        ],
        "caches": [
            os.path.join(canon, ".cache"),
            os.path.join(canon, "studio", "build"),
            os.path.join(canon, "studio", "out"),
            os.path.join(canon, "studio", "engine", "__pycache__"),
        ],
        "skillRoot": canon,
    },
}
with open(os.path.join(canon, ".install-manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
PYEOF

echo ""
echo "================================================================"
if [ "$DOC_EXIT" -eq 0 ]; then
  echo "  安装全部完成！所有代码、依赖与缓存均已隔离归类，零全局污染"
else
  echo "  技能已安装，部分本机环境（如 Chrome/Node）请按上方提示补齐"
fi
echo "  安装目录: $CANONICAL_DIR"
echo "  隔离环境: .venv (Python/ffmpeg) · studio/runtime/node_modules · .cache"
echo '  使用示例: 在任意 Agent 中输入视频内容并调用 story-motion-studio 技能'
echo "  一键卸载: curl -fsSL https://raw.githubusercontent.com/yangmuye814/story-motion-studio/main/uninstall.sh | bash"
echo "================================================================"
