#Requires -Version 5.1
<#
.SYNOPSIS
  story-motion-studio 一键安装脚本（Windows PowerShell）
  自动克隆/更新完整技能仓库（含全部模板、字体、JS 运行时与 1,503 个离线素材）、
  注册到 ~/.agents/skills 并链接至 Claude Code / Codex / Cursor 技能目录，
  同时自动运行 doctor.py --install 补齐 Python 与 Node 渲染依赖。

.EXAMPLE
  irm https://raw.githubusercontent.com/yangmuye814/story-motion-studio/main/install.ps1 | iex
#>

$ErrorActionPreference = "Stop"

$RepoUrl   = "https://github.com/yangmuye814/story-motion-studio.git"
$SkillName = "story-motion-studio"
$BaseDir   = if ($env:STORY_MOTION_HOME) { $env:STORY_MOTION_HOME } else { Join-Path $env:USERPROFILE ".agents\skills\$SkillName" }

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  story-motion-studio · AI 视频制作技能一键安装 (Windows)" -ForegroundColor Cyan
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
    Write-Host "-> 检测到已安装，正在拉取最新版本: $BaseDir" -ForegroundColor Green
    git -C $BaseDir pull --ff-only origin main
} elseif (Test-Path $BaseDir) {
    $item = Get-Item $BaseDir -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        Write-Host "-> 检测到已有技能链接 ($BaseDir)，正在更新目标仓库..." -ForegroundColor Green
        git -C $BaseDir pull --ff-only origin main
    } else {
        Write-Host "[WARN ] 目标目录已存在且非 Git 仓库: $BaseDir，跳过克隆并直接体检依赖。" -ForegroundColor Yellow
    }
} else {
    Write-Host "-> 正在克隆完整技能与离线素材库到: $BaseDir" -ForegroundColor Green
    git clone --depth 1 $RepoUrl $BaseDir
}

# Resolve real canonical target path (in case BaseDir itself is a junction on developer machines)
$realTarget = (Get-Item $BaseDir -Force).Target
if ($realTarget) {
    if ($realTarget -is [Array]) { $realTarget = $realTarget[0] }
    $CanonicalDir = $realTarget
} else {
    $CanonicalDir = (Resolve-Path $BaseDir).Path
}

# 3. Link into common Agent skill directories (Junction needs NO admin rights on Windows)
$LinkDirs = @(
    (Join-Path $env:USERPROFILE ".claude\skills\$SkillName"),
    (Join-Path $env:USERPROFILE ".codex\skills\$SkillName"),
    (Join-Path $env:USERPROFILE ".cursor\skills\$SkillName")
)

foreach ($linkPath in $LinkDirs) {
    $linkParent = Split-Path -Parent $linkPath
    if (-not (Test-Path $linkParent)) {
        New-Item -ItemType Directory -Force -Path $linkParent | Out-Null
    }
    if (Test-Path $linkPath) {
        $resolved = (Resolve-Path $linkPath).Path
        if ($resolved -ieq $CanonicalDir) {
            Write-Host "  [LINK] 已就绪: $linkPath" -ForegroundColor DarkGray
            continue
        }
        $li = Get-Item $linkPath -Force
        if ($li.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            Write-Host "  [LINK] 已有链接: $linkPath" -ForegroundColor DarkGray
        } else {
            Write-Host "  [SKIP] 已存在独立目录: $linkPath" -ForegroundColor DarkGray
        }
    } else {
        New-Item -ItemType Junction -Path $linkPath -Target $CanonicalDir | Out-Null
        Write-Host "  [LINK] 已关联: $linkPath -> $CanonicalDir" -ForegroundColor Green
    }
}

# 4. Install Python & Node rendering dependencies + run full doctor check
Write-Host ""
Write-Host "-> 正在安装渲染依赖并执行全项环境体检 (doctor.py --install)..." -ForegroundColor Green
& $pyCmd.Source (Join-Path $CanonicalDir "studio\engine\doctor.py") --install
$docExit = $LASTEXITCODE

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
if ($docExit -eq 0) {
    Write-Host "  安装全部完成！现在可以在任意 Agent 中调用 story-motion-studio" -ForegroundColor Green
} else {
    Write-Host "  技能已安装，部分本机环境（如 Chrome/Node）请按上方提示补齐" -ForegroundColor Yellow
}
Write-Host "  技能路径: $CanonicalDir" -ForegroundColor Gray
Write-Host "  用法示例: 直接对 Claude Code / Codex / Cursor / Antigravity 说：" -ForegroundColor White
Write-Host '    "使用 story-motion-studio 技能，把这段内容做成 30 秒科普视频，先给我选合适的模板"' -ForegroundColor Cyan
Write-Host "  在线画廊: https://yangmuye814.github.io/story-motion-studio/" -ForegroundColor Gray
Write-Host "================================================================" -ForegroundColor Cyan
