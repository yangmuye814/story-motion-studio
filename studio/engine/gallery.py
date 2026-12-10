#!/usr/bin/env python3
"""动效目录生成器：把 scenes/ 里的每个实例按两套皮肤各装配一份，
连同元数据一起吐到 gallery/，供 gallery/index.html 直接播放。

    python engine/gallery.py

产物：
    gallery/preview/<场景>__<皮肤>.html   可独立打开的整页（相对路径已改写）
    gallery/data.json                      目录元数据

为什么另存一份而不是直接 iframe build/：
build/ 里的产物引用 ../runtime/，而 gallery/preview/ 深了一层，
不改写路径字体和 GSAP 都会 404。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402

ROOT = B.ROOT
SCENES = os.path.join(ROOT, "scenes")
GAL = os.path.join(ROOT, "gallery")
PREV = os.path.join(GAL, "preview")
THEME_IDS = [t["id"] for t in B.REG.get("themes", [])] or ["paper-violet", "dark-2d"]

# 注入到每个预览页末尾。作用只有一个：让外面的目录页能控制播放头。
# 关键点是**不能**用 gsap.globalTimeline——模板把时间线注册进 window.__timelines
# 并全程 pause，靠 render_cdp.mjs 逐帧 tl.time(t) 驱动。预览也必须照这个方式走，
# 否则页面停在第 0 帧（元素全 opacity:0），看起来就是一张白纸。
BRIDGE = """
<script>
(function () {
  var host = window.parent, solo = host === window;
  var DUR = __DUR__, t = 0, playing = true, speed = 1, last = 0, TLS = null;

  function send(m) {
    if (solo) return;
    m.__sm = 'gallery';
    try { host.postMessage(m, '*'); } catch (e) {}
  }
  function seek(x) { for (var k in TLS) { var tl = TLS[k]; tl.pause(); tl.time(x, false); } }

  function loop(now) {
    if (playing) {
      if (!last) last = now;
      t += Math.min(0.25, (now - last) / 1000) * speed;
      if (t >= DUR) { t = DUR; playing = false; send({ cmd: 'end' }); }
      seek(t);
    }
    last = now;
    requestAnimationFrame(loop);
  }

  function boot(n) {
    TLS = window.__timelines;
    if (!TLS || !Object.keys(TLS).length) {
      if ((n || 0) < 60) return setTimeout(function () { boot((n || 0) + 1); }, 50);
      return;
    }
    seek(0);
    send({ cmd: 'ready', dur: DUR });
    requestAnimationFrame(loop);
    setInterval(function () {
      send({ cmd: 'tick', t: t, paused: !playing, dur: DUR });
    }, 100);
  }

  window.addEventListener('message', function (e) {
    var d = e.data || {};
    if (d.__sm !== 'gallery' || !d.cmd) return;
    if (d.cmd === 'pause') playing = false;
    else if (d.cmd === 'play') { if (t >= DUR - 0.05) t = 0; playing = true; last = 0; }
    else if (d.cmd === 'seek') { playing = false; t = Math.max(0, Math.min(DUR, d.t || 0)); seek(t); }
    else if (d.cmd === 'speed') speed = d.v || 1;
    else if (d.cmd === 'reset') { t = 0; seek(0); }
  });

  if (document.readyState === 'complete') boot(0);
  else window.addEventListener('load', function () { boot(0); });
})();
</script>
"""



def scene_files():
    return sorted(f for f in os.listdir(SCENES) if f.endswith(".json"))


def main():
    os.makedirs(PREV, exist_ok=True)
    items, skipped = [], []

    for fn in scene_files():
        path = os.path.join(SCENES, fn)
        with open(path, encoding="utf-8") as f:
            scene = json.load(f)
        stype = scene.get("shot")
        spec = B.BY_TYPE.get(stype)
        if not spec or spec.get("status") == "planned" or "file" not in spec:
            skipped.append((fn, stype))
            continue

        stem = os.path.splitext(fn)[0]
        payload = {k: v for k, v in scene.items() if k != "shot"}
        variants = {}
        dur = None

        for theme in THEME_IDS:
            rel, name, d = B.build_from_payload(stype, payload, "%s" % stem, theme_name=theme)
            dur = d
            src = os.path.join(ROOT, rel)
            with open(src, encoding="utf-8") as f:
                html = f.read()
            # preview 深一层，所有 ../runtime/ 补一层
            html = html.replace('"../runtime/', '"../../runtime/').replace(
                "'../runtime/", "'../../runtime/")
            if "</body>" in html:
                html = html.replace("</body>", (BRIDGE.replace("__DUR__", "%.2f" % dur)) + "</body>")
            else:
                html += BRIDGE.replace("__DUR__", "%.2f" % dur)
            out = os.path.join(PREV, "%s__%s.html" % (stem, theme))
            with open(out, "w", encoding="utf-8") as f:
                f.write(html)
            variants[theme] = "preview/%s__%s.html" % (stem, theme)

        parts = payload.get("title") or ["", "", ""]
        if isinstance(parts, str):
            parts = [parts, "", ""]
        parts = (list(parts) + ["", "", ""])[:3]

        items.append({
            "id": stem,
            "type": stype,
            "genre": spec.get("genre") or "explainer",
            "typeName": spec.get("title") or stype,
            "title": "".join(parts).strip(),
            "titleParts": parts,
            "mechanism": spec.get("mechanism", ""),
            "bestFor": spec.get("best_for", []),
            "badFor": spec.get("bad_for", []),
            "relations": spec.get("relations", []),
            "dur": round(float(dur or spec.get("dur") or 0), 2),
            "source": "scenes/" + fn,
            "variants": variants,
        })

    data = {
        "generated": __import__("datetime").date.today().isoformat(),
        "canvas": B.REG.get("canvas", {"width": 1920, "height": 1080, "fps": 30}),
        "genres": B.REG.get("genres", []),
        "motions": B.REG.get("motions", []),
        "fxModules": B.REG.get("fx_modules", []),
        "themes": B.REG.get("themes", []),
        "types": [{"type": s["type"], "genre": s.get("genre") or "explainer",
                   "name": s.get("title") or s["type"],
                   "status": s.get("status"), "dur": s.get("dur")}
                  for s in B.REG["shots"]],
        "items": items,
    }
    with open(os.path.join(GAL, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    print("目录 %d 个实例 / %d 套皮肤 → gallery/" % (len(items), len(THEME_IDS)))
    if skipped:
        print("跳过 %d 个（类型未就绪）: %s" % (
            len(skipped), ", ".join("%s(%s)" % s for s in skipped)))


if __name__ == "__main__":
    main()
