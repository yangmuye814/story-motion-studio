#Requires -Version 5.1
<#
.SYNOPSIS
  story-motion-studio 一键隔离安装脚本（Windows PowerShell）
  所有相关文件严格按 4 大类归拢在同一根目录，并记录到 .install-manifest.json，
  不污染全局 Python / npm，随时可用 uninstall.ps1 一键 0 残留彻底卸载。

  4 大类归类结构：
    1. 技能代码与离线素材 : <INSTALL_DIR>\ (模板、引擎、字体、1,503 个离线 3D/摄影素材)
    2. 专属隔离软件运行时 : <INSTALL_DIR>\.venv\ (Python numpy + imageio-ffmpeg) + studio\runtime\node_modules\
    3. 专属缓存与临时产物 : <INSTALL_DIR>\.cache\ (pip/npm/puppeteer 缓存) + studio\build\ + studio\out\ + __pycache__
    4. Agent 技能注册链接 : ~/.claude/skills/、~/.codex/skills/、~/.cursor/skills/ 联接

.EXAMPLE
  irm https://raw.githubusercontent.com/yangmuye814/story-motion-studio/main/install.ps1 | iex
#>

$ErrorActionPreference = "Stop"

$RepoUrl   = "https://github.com/yangmuye814/story-motion-studio.git"
$SkillName = "story-motion-studio"
$BaseDir   = if ($env:STORY_MOTION_HOME) { $env:STORY_MOTION_HOME } else { Join-Path $env:USERPROFILE ".agents\skills\$SkillName" }

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  story-motion-studio · AI 视频制作技能一键隔离安装 (Windows)" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

# 1. Check prerequisites
$gitCmd = Get-Command git -ErrorAction SilentlyContinue
if (-not $gitCmd) {
    Write-Host "[ERROR] 未检测到 git，请先安装 Git for Windows: https://git-scm.com/download/win" -ForegroundColor Red
    exit 1
}

$pyCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pyCmd) { $pyCmd = Get-Command py -ErrorAction SilentlyContinue }
if (-not $pyCmd) {
    Write-Host "[ERROR] 未检测到 Python 3.10+，请先安装: https://www.python.org/downloads/" -ForegroundColor Red
    exit 1
}

$nodeCmd = Get-Command node -ErrorAction SilentlyContinue
if (-not $nodeCmd) {
    Write-Host "[WARN ] 未检测到 Node.js 18+（逐帧渲染需要），建议安装: https://nodejs.org/" -ForegroundColor Yellow
}

# 2. Clone or update primary skill directory (~/.agents/skills/story-motion-studio)
$parentDir = Split-Path -Parent $BaseDir
if (-not (Test-Path $parentDir)) {
    New-Item -ItemType Directory -Force -Path $parentDir | Out-Null
}

if (Test-Path (Join-Path $BaseDir ".git")) {
    Write-Host "-> [1/4] 检测到已安装，正在更新代码与素材: $BaseDir" -ForegroundColor Green
    git -C $BaseDir pull --ff-only origin main
} elseif (Test-Path $BaseDir) {
    $item = Get-Item $BaseDir -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        Write-Host "-> [1/4] 检测到已有技能链接 ($BaseDir)，正在更新目标仓库..." -ForegroundColor Green
        git -C $BaseDir pull --ff-only origin main
    } else {
        Write-Host "[WARN ] 目标目录已存在且非 Git 仓库: $BaseDir，跳过克隆并直接补齐隔离依赖。" -ForegroundColor Yellow
    }
} else {
    Write-Host "-> [1/4] 正在克隆完整技能与离线素材库到: $BaseDir" -ForegroundColor Green
    git clone --depth 1 $RepoUrl $BaseDir
}

# Resolve canonical real path
$realTarget = (Get-Item $BaseDir -Force).Target
if ($realTarget) {
    if ($realTarget -is [Array]) { $realTarget = $realTarget[0] }
    $CanonicalDir = $realTarget
} else {
    $CanonicalDir = (Resolve-Path $BaseDir).Path
}

# 3. Link into common Agent skill directories (Junction needs NO admin rights on Windows)
Write-Host "-> [2/4] 注册 Agent 技能链接 (Claude Code / Codex / Cursor)..." -ForegroundColor Green
$LinkCandidates = @(
    (Join-Path $env:USERPROFILE ".claude\skills\$SkillName"),
    (Join-Path $env:USERPROFILE ".codex\skills\$SkillName"),
    (Join-Path $env:USERPROFILE ".cursor\skills\$SkillName")
)

$ManagedLinks = @()
if ((Get-Item $BaseDir -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
    $ManagedLinks += $BaseDir
}

foreach ($linkPath in $LinkCandidates) {
    $linkParent = Split-Path -Parent $linkPath
    if (-not (Test-Path $linkParent)) {
        New-Item -ItemType Directory -Force -Path $linkParent | Out-Null
    }
    if (Test-Path $linkPath) {
        $li = Get-Item $linkPath -Force
        $resolved = (Resolve-Path $linkPath).Path
        if ($resolved -ieq $CanonicalDir) {
            Write-Host "  [LINK] 已就绪: $linkPath" -ForegroundColor DarkGray
            if ($li.Attributes -band [IO.FileAttributes]::ReparsePoint) { $ManagedLinks += $linkPath }
            continue
        }
        if ($li.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            Write-Host "  [SKIP] 已有其他链接: $linkPath" -ForegroundColor DarkGray
        } else {
            Write-Host "  [SKIP] 已存在独立目录: $linkPath" -ForegroundColor DarkGray
        }
    } else {
        New-Item -ItemType Junction -Path $linkPath -Target $CanonicalDir | Out-Null
        Write-Host "  [LINK] 已关联: $linkPath -> $CanonicalDir" -ForegroundColor Green
        $ManagedLinks += $linkPath
    }
}

# 4. Install isolated Python (.venv) & Node (studio/runtime/node_modules) + isolated .cache
Write-Host ""
Write-Host "-> [3/4] 在技能目录内安装隔离软件运行时 (.venv + node_modules) 与专属缓存 (.cache)..." -ForegroundColor Green
& $pyCmd.Source (Join-Path $CanonicalDir "studio\engine\doctor.py") --install
$docExit = $LASTEXITCODE

# 5. Write structured 4-category install manifest for exact zero-trace uninstall
Write-Host "-> [4/4] 写入安装归类清单 (.install-manifest.json)..." -ForegroundColor Green
$ManifestPath = Join-Path $CanonicalDir ".install-manifest.json"
$Manifest = [ordered]@{
    skillName    = $SkillName
    installedAt  = (Get-Date).ToString("o")
    platform     = "windows"
    installDir   = $CanonicalDir
    entryDir     = $BaseDir
    categories   = [ordered]@{
        agentLinks = $ManagedLinks
        runtimes   = @(
            (Join-Path $CanonicalDir ".venv"),
            (Join-Path $CanonicalDir "studio\runtime\node_modules")
        )
        caches     = @(
            (Join-Path $CanonicalDir ".cache"),
            (Join-Path $CanonicalDir "studio\build"),
            (Join-Path $CanonicalDir "studio\out"),
            (Join-Path $CanonicalDir "studio\engine\__pycache__")
        )
        skillRoot  = $CanonicalDir
    }
}
$Manifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $ManifestPath -Encoding UTF8

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
if ($docExit -eq 0) {
    Write-Host "  安装全部完成！所有代码、依赖与缓存均已隔离归类，零全局污染" -ForegroundColor Green
} else {
    Write-Host "  技能已安装，部分本机环境（如 Chrome/Node）请按上方提示补齐" -ForegroundColor Yellow
}
Write-Host "  安装目录: $CanonicalDir" -ForegroundColor Gray
Write-Host "  隔离环境: .venv (Python/ffmpeg) · studio\runtime\node_modules · .cache" -ForegroundColor Gray
Write-Host "  使用示例: 在任意 Agent 中输入你的视频内容并调用 story-motion-studio 技能" -ForegroundColor White
Write-Host "  一键卸载: irm https://raw.githubusercontent.com/yangmuye814/story-motion-studio/main/uninstall.ps1 | iex" -ForegroundColor DarkYellow
Write-Host "================================================================" -ForegroundColor Cyan
