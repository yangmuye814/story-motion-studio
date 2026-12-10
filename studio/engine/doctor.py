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


def run_cmd(cmd, cwd=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=180)
        return r.returncode == 0, (r.stdout or r.stderr).strip()
    except Exception as e:
        return False, str(e)


def install_deps():
    req = os.path.join(REPO, "requirements.txt")
    if os.path.exists(req):
        print("-> 安装 Python 依赖 (requirements.txt)...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", req], check=False)
    npm = shutil.which("npm")
    if npm and os.path.exists(os.path.join(RUNTIME, "package.json")):
        print("-> 安装 Node 依赖 (studio/runtime/package.json)...")
        subprocess.run([npm, "install"], cwd=RUNTIME, check=False)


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

    # 2. numpy
    np_ok = importlib.util.find_spec("numpy") is not None
    report("Python numpy", np_ok, "已安装（用于物理 Foley 配乐合成）" if np_ok else "未安装",
           "pip install -r requirements.txt")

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

    # 7. Pre-baked 3D frames (no Blender required)
    frames_dir = os.path.join(STUDIO, "assets", "pi05_3d")
    fcount = len([f for f in os.listdir(frames_dir) if f.endswith(".jpg")]) if os.path.isdir(frames_dir) else 0
    report("预烘焙 3D 序列帧", fcount >= 150, f"{fcount} 帧（无需装 Blender 即可直接出片）",
           "确认已完整拉取 studio/assets/pi05_3d/")

    # 8. Optional Blender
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
