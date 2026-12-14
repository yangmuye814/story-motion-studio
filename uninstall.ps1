#Requires -Version 5.1
<#
.SYNOPSIS
  story-motion-studio 一键彻底卸载脚本（Windows PowerShell）
  按 4 大类精准清理与本技能相关的全部代码、隔离软件运行时、缓存临时文件与 Agent 注册链接，做到 0 残留。

.PARAMETER CacheOnly
  仅清理缓存、临时渲染产物与隔离依赖（.cache / .venv / node_modules / build / out），保留技能代码本体。

.EXAMPLE
  # 远程一键彻底卸载（删除全部 4 大类，0 残留）
  irm https://raw.githubusercontent.com/yangmuye814/story-motion-studio/main/uninstall.ps1 | iex

.EXAMPLE
  # 本地仅清理缓存与依赖，保留代码
  powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.agents\skills\story-motion-studio\uninstall.ps1" -CacheOnly
#>
param(
    [switch]$CacheOnly
)

$ErrorActionPreference = "Stop"

# 先切到用户主目录，避免当前工作目录锁住即将删除的技能文件夹
Set-Location -LiteralPath $env:USERPROFILE

$SkillName = "story-motion-studio"
$EntryDir  = if ($env:STORY_MOTION_HOME) { $env:STORY_MOTION_HOME } else { Join-Path $env:USERPROFILE ".agents\skills\$SkillName" }

$KnownLinkPaths = @(
    $EntryDir,
    (Join-Path $env:USERPROFILE ".claude\skills\$SkillName"),
    (Join-Path $env:USERPROFILE ".codex\skills\$SkillName"),
    (Join-Path $env:USERPROFILE ".cursor\skills\$SkillName")
) | Select-Object -Unique

function Get-FolderSizeMB([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return 0 }
    try {
        $item = Get-Item -LiteralPath $Path -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { return 0 }
        if (-not $item.PSIsContainer) { return [math]::Round($item.Length / 1MB, 2) }
        $sum = (Get-ChildItem -LiteralPath $Path -Recurse -Force -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum
        if (-not $sum) { return 0 }
        return [math]::Round($sum / 1MB, 2)
    } catch { return 0 }
}

function Remove-SafePath([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $false }
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        # 安全卸载目录联接/符号链接，绝不递归删除链接指向的目标内容
        [System.IO.Directory]::Delete($Path, $false)
        return $true
    }
    try {
        Remove-Item -LiteralPath $Path -Recurse -Force -ErrorAction Stop
    } catch {
        # 兜底处理深层 node_modules 或只读 .git/objects
        if ($item.PSIsContainer) {
            cmd /c "rmdir /s /q `"$Path`"" 2>$null | Out-Null
        } else {
            cmd /c "del /f /q `"$Path`"" 2>$null | Out-Null
        }
    }
    return (-not (Test-Path -LiteralPath $Path))
}

# 1. 自动发现真实安装目录与 .install-manifest.json
$InstallDir = $null
$Manifest   = $null
foreach ($cand in $KnownLinkPaths) {
    if (Test-Path -LiteralPath $cand) {
        $resolved = (Resolve-Path -LiteralPath $cand).Path
        $mPath = Join-Path $resolved ".install-manifest.json"
        if (Test-Path -LiteralPath $mPath) {
            try {
                $Manifest = Get-Content -LiteralPath $mPath -Raw -Encoding UTF8 | ConvertFrom-Json
                $InstallDir = $Manifest.installDir
                break
            } catch {}
        }
        if (-not $InstallDir -and (Test-Path -LiteralPath (Join-Path $resolved "SKILL.md"))) {
            $InstallDir = $resolved
        }
    }
}

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  story-motion-studio · 一键归类彻底卸载 (Windows)" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan

if (-not $InstallDir) {
    Write-Host "[INFO] 未检测到已安装的 story-motion-studio 技能目录。" -ForegroundColor Yellow
    $cleanedAny = $false
    foreach ($lp in $KnownLinkPaths) {
        if (Test-Path -LiteralPath $lp) {
            if (Remove-SafePath $lp) {
                Write-Host "  [DEL ] 已清理残留入口: $lp" -ForegroundColor Green
                $cleanedAny = $true
            }
        }
    }
    if (-not $cleanedAny) {
        Write-Host "  当前系统已干净，无需清理。" -ForegroundColor Green
    }
    exit 0
}

# 汇总 4 大类清理目标
$AgentLinks = @()
if ($Manifest -and $Manifest.categories -and $Manifest.categories.agentLinks) {
    $AgentLinks += @($Manifest.categories.agentLinks)
}
foreach ($lp in $KnownLinkPaths) {
    if (Test-Path -LiteralPath $lp) {
        $li = Get-Item -LiteralPath $lp -Force
        if ($li.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            $t = $li.Target
            if ($t -is [Array]) { $t = $t[0] }
            if ($t -ieq $InstallDir) { $AgentLinks += $lp }
        }
    }
}
$AgentLinks = $AgentLinks | Where-Object { $_ } | Select-Object -Unique

$RuntimePaths = @(
    (Join-Path $InstallDir ".venv"),
    (Join-Path $InstallDir "studio\runtime\node_modules")
)

$CachePaths = @(
    (Join-Path $InstallDir ".cache"),
    (Join-Path $InstallDir "studio\build"),
    (Join-Path $InstallDir "studio\out"),
    (Join-Path $InstallDir "studio\engine\__pycache__")
)

# 同时探测系统临时目录中 Puppeteer 渲染遗留的浏览器临时配置文件夹
$TempPupDirs = @()
if ($env:TEMP -and (Test-Path -LiteralPath $env:TEMP)) {
    $TempPupDirs = @(Get-ChildItem -LiteralPath $env:TEMP -Directory -Filter "puppeteer_dev_chrome_profile-*" -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
}

# 展示 4 大类体积概览
$rtMB    = ($RuntimePaths | ForEach-Object { Get-FolderSizeMB $_ } | Measure-Object -Sum).Sum
$cacheMB = (($CachePaths + $TempPupDirs) | ForEach-Object { Get-FolderSizeMB $_ } | Measure-Object -Sum).Sum
$totalMB = Get-FolderSizeMB $InstallDir

Write-Host "检测到安装目录: $InstallDir (总占用约 $totalMB MB)" -ForegroundColor White
Write-Host ""

# [Category 1/4] 专属隔离软件运行时 (.venv / node_modules)
Write-Host "-> [1/4] 清理专属隔离软件运行时（约 $rtMB MB：Python .venv/ffmpeg + node_modules）..." -ForegroundColor Green
foreach ($p in $RuntimePaths) {
    if (Test-Path -LiteralPath $p) {
        Remove-SafePath $p | Out-Null
        Write-Host "  [DEL ] $p" -ForegroundColor DarkGray
    }
}

# [Category 2/4] 专属缓存与临时渲染产物 (.cache / build / out / __pycache__ / puppeteer temp)
Write-Host "-> [2/4] 清理专属缓存与临时渲染产物（约 $cacheMB MB）..." -ForegroundColor Green
foreach ($p in ($CachePaths + $TempPupDirs)) {
    if (Test-Path -LiteralPath $p) {
        Remove-SafePath $p | Out-Null
        Write-Host "  [DEL ] $p" -ForegroundColor DarkGray
    }
}
# 清理目录下所有零散 .pyc / __pycache__
if (Test-Path -LiteralPath $InstallDir) {
    Get-ChildItem -LiteralPath $InstallDir -Recurse -Force -Include "__pycache__","*.pyc" -ErrorAction SilentlyContinue | ForEach-Object {
        Remove-SafePath $_.FullName | Out-Null
    }
}

if ($CacheOnly) {
    Write-Host ""
    Write-Host "✓ [-CacheOnly] 已清空全部隔离依赖与缓存，技能代码本体已保留: $InstallDir" -ForegroundColor Green
    Write-Host "  下次使用时运行 doctor.py --install 即可重新恢复隔离环境。" -ForegroundColor Gray
    exit 0
}

# [Category 3/4] Agent 技能注册链接
Write-Host "-> [3/4] 移除 Agent 技能注册链接 (Claude Code / Codex / Cursor / Agents)..." -ForegroundColor Green
foreach ($lp in $AgentLinks) {
    if (Test-Path -LiteralPath $lp) {
        Remove-SafePath $lp | Out-Null
        Write-Host "  [DEL ] $lp" -ForegroundColor DarkGray
    }
}

# [Category 4/4] 技能本体代码、模板与离线素材目录
Write-Host "-> [4/4] 删除技能本体代码、模板与全部离线素材目录..." -ForegroundColor Green
if (Test-Path -LiteralPath $InstallDir) {
    $ok = Remove-SafePath $InstallDir
    if ($ok) {
        Write-Host "  [DEL ] $InstallDir" -ForegroundColor DarkGray
    } else {
        Write-Host "  [WARN] 部分文件可能正被其他进程占用（如本地画廊 http.server），请关闭后重试删除: $InstallDir" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  卸载完成！与 story-motion-studio 相关的代码、隔离软件、缓存与链接已全部清零" -ForegroundColor Green
Write-Host "  （本机全局 Python、Node.js、Chrome/Edge 及其他项目均未受任何影响）" -ForegroundColor Gray
Write-Host "================================================================" -ForegroundColor Cyan
