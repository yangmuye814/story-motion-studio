#!/usr/bin/env python3
"""镜头库装配器：场景数据 + 镜头模板 → 可渲染 HTML（可选直接出片）。

    python kit/build.py kit/scenes/budget__opex.json            只生成 HTML
    python kit/build.py kit/scenes/budget__opex.json --render    生成并渲成 mp4
    python kit/build.py --list                                    列出镜头类型

产物写到 hf/_gen_<场景名>.html（与 render_cdp.mjs 同目录，相对路径不用改），
渲染结果写到 out/_gen_<场景名>.mp4。
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # studio/
KIT = os.path.join(ROOT, "engine")
BUILD = os.path.join(ROOT, "build")
RUNTIME = os.path.join(ROOT, "runtime")
os.makedirs(BUILD, exist_ok=True)

with open(os.path.join(KIT, "registry.json"), encoding="utf-8") as f:
    REG = json.load(f)
BY_TYPE = {s["type"]: s for s in REG["shots"]}

THEMES = os.path.join(ROOT, "themes")
DEFAULT_THEME = "paper-violet"

# 令牌名 → 主题 JSON 里的字段。镜头模板只认左边这一列，不认具体色值。
BASE_TOKENS = [
    ("paper", "paper"), ("paper-2", "paper2"), ("panel", "panel"), ("panel-2", "panel2"),
    ("ink", "ink"), ("ink-2", "ink2"), ("ink-3", "ink3"),
    ("muted", "muted"), ("muted-2", "muted2"), ("faint", "faint"),
    ("acc", "acc"), ("acc-l", "accL"), ("acc-d", "accD"), ("sec", "sec"),
    ("warn", "warn"), ("err", "err"),
    ("edge", "edge"), ("hair", "hair"), ("sheen", "sheen"), ("shade", "shade"), ("on-acc", "onAcc"),
    ("glow", "glow"), ("grid", "grid"), ("post", "post"), ("sweep", "sweep"),
]
# 这些基色会被派生出一整套透明度档位：--acc-55 = acc 的 55%
ALPHA_FAMS = ["acc", "sec", "warn", "err", "edge", "hair", "glow", "grid", "post", "sweep", "shade", "panel", "sheen"]


def load_theme(name=None) -> dict:
    name = name or DEFAULT_THEME
    path = name if name.endswith(".json") else os.path.join(THEMES, name + ".json")
    if not os.path.exists(path):
        path = os.path.join(THEMES, name + ".json")
    if not os.path.exists(path):
        raise SystemExit("找不到主题: %s（可选: %s）" % (
            name, ", ".join(sorted(os.path.splitext(f)[0] for f in os.listdir(THEMES)))))
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def theme_css(html: str, theme: dict) -> str:
    """只生成模板真正用到的透明度档位，别塞几百行没人用的变量。"""
    used = sorted(set(re.findall(
        r"var\(--(%s)-(\d{1,3})\)" % "|".join(ALPHA_FAMS), html)))
    out = [":root{"]
    for var, key in BASE_TOKENS:
        val = theme["c"].get(key)
        if val:
            out.append("--%s:%s;" % (var, val))
    out.append("}")
    if used:
        out.append(":root{")
        for fam, a in used:
            out.append("--%s-%s:color-mix(in srgb, var(--%s) %s%%, transparent);"
                       % (fam, a, fam, a))
        out.append("}")
    return '<style id="theme-tokens">' + "".join(out) + "</style>\n"


INJECT_AT = "<script>\n/* ================="


def skill_python() -> str:
    """优先返回仓库自带隔离虚拟环境 <REPO>/.venv 中的 Python，不存在时回退 sys.executable。"""
    repo = os.path.dirname(ROOT)
    for rel in (os.path.join(".venv", "Scripts", "python.exe"), os.path.join(".venv", "bin", "python")):
        p = os.path.join(repo, rel)
        if os.path.exists(p):
            return p
    return sys.executable


def ffmpeg_exe() -> str:
    """ffmpeg 解析顺序：环境变量 → 隔离 .venv → 技能自带 runtime/bin → imageio 附带 → PATH。"""
    repo = os.path.dirname(ROOT)
    cands = [os.environ.get("MG_FFMPEG")]
    # 优先查找仓库专属 .venv 内 imageio-ffmpeg 自带的二进制
    for pat in (
        os.path.join(repo, ".venv", "Lib", "site-packages", "imageio_ffmpeg", "binaries"),
        os.path.join(repo, ".venv", "lib"),
    ):
        if os.path.isdir(pat):
            for dirpath, _, files in os.walk(pat):
                if dirpath.endswith(os.path.join("imageio_ffmpeg", "binaries")):
                    for fn in sorted(files):
                        if fn.startswith("ffmpeg"):
                            cands.append(os.path.join(dirpath, fn))
    cands += [
        os.path.join(RUNTIME, "bin", "ffmpeg.exe"),
        os.path.join(RUNTIME, "bin", "ffmpeg"),
        os.path.join(ROOT, "..", "hf", "bin", "ffmpeg.exe"),
    ]
    try:
        import imageio_ffmpeg
        cands.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    for c in cands:
        if c and os.path.exists(c):
            return c
    return "ffmpeg"


def build_from_payload(stype: str, payload: dict, name: str, theme_name=None,
                       motion_name=None, fx_list=None):
    """类型 + 槽位数据 → build/_gen_<name>.html。返回 (相对路径, name, 时长)。"""
    if stype not in BY_TYPE:
        raise SystemExit("未知镜头类型: %r，可选: %s" % (stype, ", ".join(BY_TYPE)))
    spec = BY_TYPE[stype]
    if spec.get("status") == "planned" or "file" not in spec:
        raise SystemExit("镜头类型 %s 还没有模板文件（status=planned）" % stype)

    tpl_path = os.path.join(ROOT, spec["file"])
    with open(tpl_path, encoding="utf-8") as f:
        html = f.read()


    payload = payload or {}
    # 模板按 [前缀, 高亮, 后缀] 取三段标题，内容少写一段就会在画面上打出 undefined
    for key, n in (("title", 3), ("eyebrow", 2), ("foot", 2)):
        v = payload.get(key)
        if isinstance(v, list) and len(v) < n:
            payload[key] = v + [""] * (n - len(v))
    if html.count(INJECT_AT) != 1:
        raise SystemExit("模板注入点数量异常: %d" % html.count(INJECT_AT))
    theme = load_theme(theme_name or payload.get("theme"))
    motion_id = (motion_name or payload.get("motion")
                 or os.environ.get("STUDIO_MOTION") or "spring")
    if fx_list is None:
        env_fx = os.environ.get("STUDIO_FX")
        if env_fx is not None:
            fx_list = [x.strip() for x in env_fx.split(",") if x.strip()]
        else:
            fx_list = payload.get("fx")
    motion_cfg = {"motion": motion_id}
    if fx_list is not None:
        motion_cfg["fx"] = list(fx_list)

    html = html.replace(
        INJECT_AT,
        "<script>window.SHOT = "
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + ";window.THEME = "
        + json.dumps({"id": theme["id"], "c": theme["c"], "fx": theme.get("fx", {})},
                     ensure_ascii=False, separators=(",", ":"))
        + ";window.MOTION_CFG = "
        + json.dumps(motion_cfg, ensure_ascii=False, separators=(",", ":"))
        + ";window.T = k => (window.THEME.c[k] || '');</script>\n"
        + INJECT_AT,
    )
    extra_head = ""
    if "fx-pack.css" not in html:
        extra_head += '<link rel="stylesheet" href="../runtime/fx-pack.css">\n'
    if "fx.css" not in html:
        extra_head += '<link rel="stylesheet" href="../runtime/fx.css">\n'
    if "fx.js" not in html:
        extra_head += '<script src="../runtime/fx.js"></script>\n'
    if "motion.js" not in html:
        extra_head += '<script src="../runtime/motion.js"></script>\n'
    if stype.startswith("v3_") and "v3_transitions.js" not in html:
        extra_head += '<script src="../runtime/v3_transitions.js"></script>\n'
    html = html.replace("</head>", extra_head + theme_css(html, theme) + "</head>")

    dur = float(payload.get("dur") or spec["dur"])
    out_html = os.path.join(BUILD, "_gen_%s.html" % name)
    old = open(out_html, encoding="utf-8").read() if os.path.exists(out_html) else None
    if old != html:
        with open(out_html, "w", encoding="utf-8") as f:
            f.write(html)

    print("HTML  build/_gen_%s.html  (%s/%s, %ss%s)" % (
        name, stype, theme["id"], dur, "" if old != html else ", 未变化"))
    return os.path.join("build", "_gen_%s.html" % name), name, dur


def build(scene_path: str):
    with open(scene_path, encoding="utf-8") as f:
        scene = json.load(f)
    payload = {k: v for k, v in scene.items() if k != "shot"}
    name = os.path.splitext(os.path.basename(scene_path))[0]
    return build_from_payload(scene.get("shot"), payload, name,
                              theme_name=os.environ.get("STUDIO_THEME"))


def qa(out_html: str, dur: float, name: str, quiet: bool = False) -> bool:
    """跑版面质检。返回 True 表示没有硬缺陷（可以出片）。"""
    # 不传 --to：时长由页面的 data-duration 决定（card 随候选数量变）
    cmd = ["node", os.path.join(KIT, "qa.mjs"),
           "--in", os.path.basename(out_html),
           "--json", "out/qa/%s.json" % name]
    r = subprocess.run(cmd, cwd=KIT, env=dict(os.environ, MG_FFMPEG=ffmpeg_exe()),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    txt = r.stdout.decode("utf-8", "replace")
    if not quiet:
        print(txt.rstrip())
    return r.returncode == 0


def render(out_html: str, name: str, dur: float, quiet: bool = False) -> str:
    mp4 = "_gen_%s.mp4" % name
    cmd = [
        "node", "runtime/render_cdp.mjs",
        "--in", out_html.replace(os.sep, "/"),
        "--out", "out/" + mp4,
        "--fps", str(REG["canvas"]["fps"]),
        "--from", "0",
        "--crf", "17",
    ]
    score = os.path.join(ROOT, "out", "_score_L15.wav")
    if abs(dur - 26) < 0.01 and os.path.exists(score):
        cmd += ["--audio", "../out/_score_L15.wav"]
    print("渲染  " + " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True, env=dict(os.environ, MG_FFMPEG=ffmpeg_exe()),
                   stdout=subprocess.DEVNULL if quiet else None)
    print("MP4   out/" + mp4)
    return os.path.join(ROOT, "out", mp4)


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] in ("-l", "--list"):
        print("%-11s %-6s %-7s %s" % ("类型", "时长", "状态", "机制"))
        for s in REG["shots"]:
            print("%-11s %-6s %-7s %s" % (
                s["type"], str(s.get("dur", "-")) + "s", s.get("status", "-"),
                s["mechanism"][:46]))
        return

    scene = args[0]
    if not os.path.exists(scene):
        scene = os.path.join(KIT, "scenes", os.path.basename(args[0]))
    out_html, name, dur = build(scene)

    if "--qa" in args or "--render" in args:
        ok = qa(out_html, dur, name, quiet=False)
        if not ok and "--force" not in args:
            print("\n质检未过，已拦下渲染。改内容或加 --force 强制出片。")
            raise SystemExit(1)
    if "--render" in args:
        render(out_html, name, dur)


if __name__ == "__main__":
    main()
