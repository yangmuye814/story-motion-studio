#!/usr/bin/env python3
"""跨平台环境一键体检 & 自动补齐脚本（Windows / macOS / Linux）。

用法：
    python studio/engine/doctor.py            # 只体检，不改动环境
    python studio/engine/doctor.py --install  # 自动 pip install -r requirements.txt + npm install
"""
import importlib.util
import os
import platform
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
REPO = os.path.dirname(STUDIO)
RUNTIME = os.path.join(STUDIO, "runtime")
VENV_DIR = os.path.join(REPO, ".venv")
CACHE_DIR = os.path.join(REPO, ".cache")


def venv_python():
    for rel in (os.path.join("Scripts", "python.exe"), os.path.join("bin", "python")):
        p = os.path.join(VENV_DIR, rel)
        if os.path.exists(p):
            return p
    return None


def isolated_env():
    env = os.environ.copy()
    pip_cache = os.path.join(CACHE_DIR, "pip")
    npm_cache = os.path.join(CACHE_DIR, "npm")
    pup_cache = os.path.join(CACHE_DIR, "puppeteer")
    for d in (pip_cache, npm_cache, pup_cache):
        os.makedirs(d, exist_ok=True)
    env["PIP_CACHE_DIR"] = pip_cache
    env["npm_config_cache"] = npm_cache
    env["PUPPETEER_CACHE_DIR"] = pup_cache
    return env


def run_cmd(cmd, cwd=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=180)
        return r.returncode == 0, (r.stdout or r.stderr).strip()
    except Exception as e:
        return False, str(e)


def install_deps():
    env = isolated_env()
    req = os.path.join(REPO, "requirements.txt")
    # 在技能目录下创建独立 .venv，不污染本机全局 Python，便于一键彻底卸载
    vpy = venv_python()
    if not vpy:
        print(f"-> 创建独立 Python 隔离环境 ({VENV_DIR})...")
        subprocess.run([sys.executable, "-m", "venv", VENV_DIR], check=False)
        vpy = venv_python()
    target_py = vpy or sys.executable
    if os.path.exists(req):
        print(f"-> 安装 Python 依赖到隔离环境 ({target_py})...")
        subprocess.run([target_py, "-m", "pip", "install", "--disable-pip-version-check", "-r", req], env=env, check=False)
    npm = shutil.which("npm")
    if npm and os.path.exists(os.path.join(RUNTIME, "package.json")):
        print(f"-> 安装 Node 依赖到技能目录 ({RUNTIME})...")
        subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=RUNTIME, env=env, check=False)


def check_all():
    print(f"story-motion-studio 环境体检  ({platform.system()} {platform.release()})")
    print("-" * 64)
    ok_all = True

    def report(name, ok, detail, fix=None):
        nonlocal ok_all
        mark = "OK  " if ok else "FAIL"
        print(f"  [{mark}] {name:<18s} {detail}")
        if not ok:
            ok_all = False
            if fix:
                print(f"         修复: {fix}")

    # 1. Python version
    py_ok = sys.version_info >= (3, 10)
    report("Python >= 3.10", py_ok, f"{sys.version.split()[0]} ({sys.executable})",
           "请安装 Python 3.10+")

    # 2. numpy (优先检查隔离 .venv，若无则回退当前 Python)
    vpy = venv_python()
    if vpy:
        np_ok, _ = run_cmd([vpy, "-c", "import numpy"])
        np_detail = f"已装入隔离环境 ({vpy})" if np_ok else f"隔离环境缺 numpy ({vpy})"
    else:
        np_ok = importlib.util.find_spec("numpy") is not None
        np_detail = "已安装（全局 Python，可用 --install 切至隔离 .venv）" if np_ok else "未安装"
    report("Python numpy", np_ok, np_detail,
           "python studio/engine/doctor.py --install")

    # 3. Node.js
    node = shutil.which("node")
    if node:
        n_ok, n_ver = run_cmd([node, "-v"])
        major = int(n_ver.lstrip("v").split(".")[0]) if n_ok and n_ver.startswith("v") else 0
        report("Node.js >= 18", major >= 18, f"{n_ver} ({node})", "请安装 Node.js 18+")
    else:
        report("Node.js >= 18", False, "未找到 node", "请安装 Node.js 18+ 并加入 PATH")

    # 4. puppeteer-core
    pup_dir = os.path.join(RUNTIME, "node_modules", "puppeteer-core")
    pup_ok = os.path.isdir(pup_dir)
    report("puppeteer-core", pup_ok, pup_dir if pup_ok else "未安装",
           "cd studio/runtime && npm install")

    # 5. ffmpeg (via build.py resolution)
    sys.path.insert(0, HERE)
    import build as B
    ff = B.ffmpeg_exe()
    ff_found = os.path.exists(ff) or bool(shutil.which(ff))
    report("ffmpeg", ff_found, ff if ff_found else "未找到",
           "pip install imageio-ffmpeg 或安装系统 ffmpeg 并设置 MG_FFMPEG")

    # 6. Chrome / Edge / Chromium via deps.mjs
    if node:
        c_ok, c_out = run_cmd([
            node, "-e",
            "import('./deps.mjs').then(d=>console.log(d.CHROME))"
        ], cwd=RUNTIME)
        chrome_path = c_out.splitlines()[-1].strip() if c_ok and c_out else ""
        ch_found = bool(chrome_path) and (os.path.exists(chrome_path) or bool(shutil.which(chrome_path)))
        report("Chrome / Edge", ch_found, chrome_path if ch_found else f"未找到 ({chrome_path})",
               "安装 Chrome / Edge / Chromium，或设置环境变量 MG_CHROME=/path/to/chrome")
    else:
        report("Chrome / Edge", False, "跳过（缺 Node.js）")

    # 7. Bundled offline runtime assets (font + GSAP + Three.js)
    font_ok = os.path.exists(os.path.join(RUNTIME, "fonts", "NotoSansSC-VF.ttf"))
    gsap_ok = os.path.exists(os.path.join(RUNTIME, "gsap.min.js"))
    three_ok = os.path.exists(os.path.join(RUNTIME, "three.min.js"))
    report("内置离线运行时", font_ok and gsap_ok and three_ok,
           "NotoSansSC 字体 + GSAP + Three.js 完整就绪" if (font_ok and gsap_ok and three_ok) else "缺少内置字体或 JS 库",
           "确认完整拉取了 studio/runtime/ 目录")

    # 8. Pre-baked 3D frames & photorealistic fast_launch assets (no Blender required)
    assets_root = os.path.join(STUDIO, "assets")
    total_assets = 0
    if os.path.isdir(assets_root):
        for _, _, files in os.walk(assets_root):
            total_assets += sum(1 for f in files if f.lower().endswith((".jpg", ".jpeg", ".png")))
    report("预烘焙 3D 与实拍素材", total_assets >= 1500, f"{total_assets} 个离线素材（12 套 Blender 3D + 快闪摄影卡，免装 Blender）",
           "确认完整拉取了 studio/assets/ 目录")

    # 9. Optional Blender
    bl = shutil.which("blender") or next(
        (p for p in [
            r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
            r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
            "/Applications/Blender.app/Contents/MacOS/Blender",
            "/usr/bin/blender",
        ] if os.path.exists(p)),
        None,
    )
    print(f"  [OPT ] {'Blender 3D':<18s} {bl if bl else '未安装（可选：仅重塑全新 3D 模型时需要）'}")
    print("-" * 64)
    if ok_all:
        print("✓ 全部必需环境就绪！下一步：")
        print("    cd studio && python engine/compose_v3.py content/v3_pi05.json")
    else:
        print("✗ 存在缺失项，可先运行：python studio/engine/doctor.py --install")
    return 0 if ok_all else 1


if __name__ == "__main__":
    if "--install" in sys.argv:
        install_deps()
    sys.exit(check_all())
