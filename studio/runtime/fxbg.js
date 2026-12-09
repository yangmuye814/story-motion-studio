/* ============================================================
   fxbg.js — WebGL2 弥散纸光背景
   为什么用自己的 shader 而不是 CSS 渐变：
   CSS 的 radial-gradient 是静止的、边界可循的；真噪点 + 低频流动才让画面「有空气」。
   已实测 chrome-headless-shell 走 SwiftShader 可正常出图（WebGL2 可用，WebGPU 不可用）。

   用法：
     const bg = FXBG.attach(document.getElementById('bg'));
     tl.eventCallback('onUpdate', () => bg.render(tl.time()));
   时间由时间轴给，所以任意 seek 都得到同一帧。
   ============================================================ */
(function (g) {
  const VS = `#version 300 es
in vec2 p;
void main(){ gl_Position = vec4(p, 0.0, 1.0); }`;

  const FS = `#version 300 es
precision highp float;
uniform vec2 R;
uniform float T;
uniform vec3 PAPER_A;   // 顶
uniform vec3 PAPER_B;   // 底
uniform vec3 TINT_1;    // 主弥散（紫）
uniform vec3 TINT_2;    // 副弥散（青）
uniform vec3 TINT_3;    // 环境（藕）
uniform float INTENSITY;
out vec4 O;

float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float noise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
             mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float fbm(vec2 p){
  float a = 0.5, s = 0.0;
  for (int i = 0; i < 3; i++){
    s += a * noise(p);
    p *= 2.07;
    a *= 0.5;
  }
  return s;
}

void main(){
  vec2 uv = gl_FragCoord.xy / R;
  vec2 p = uv;
  p.x *= R.x / R.y;

  /* 纸底：上白下淡，纵向极缓的明度差就是「纸」 */
  vec3 col = mix(PAPER_A, PAPER_B, smoothstep(0.0, 1.0, uv.y));

  /* 三团弥散：位置随时间极慢漂移，幅度小于 7%，读作「光在呼吸」而不是「东西在动」 */
  float n1 = fbm(p * 1.55 + vec2(T * 0.042, -T * 0.028));
  float n2 = fbm(p * 2.15 - vec2(T * 0.031, T * 0.022) + 5.0);

  vec2 c1 = vec2(0.20, 0.88) + 0.05 * vec2(sin(T * 0.21), cos(T * 0.17));
  vec2 c2 = vec2(0.88, 0.10) + 0.06 * vec2(cos(T * 0.19), sin(T * 0.23));
  vec2 c3 = vec2(0.60, 0.74) + 0.07 * vec2(sin(T * 0.13 + 2.0), cos(T * 0.11));

  float g1 = exp(-5.2 * dot(p - c1, p - c1)) * (0.55 + 0.45 * n1);
  float g2 = exp(-4.6 * dot(p - c2, p - c2)) * (0.50 + 0.50 * n2);
  float g3 = exp(-9.0 * dot(p - c3, p - c3)) * 0.52;

  col = mix(col, TINT_1, clamp(g1 * 0.20 * INTENSITY, 0.0, 1.0));
  col = mix(col, TINT_2, clamp(g2 * 0.13 * INTENSITY, 0.0, 1.0));
  col = mix(col, TINT_3, clamp(g3 * 0.17 * INTENSITY, 0.0, 1.0));

  /* 细网格：只做参照系，压到几乎看不见 */
  vec2 gf = abs(fract(uv * vec2(76.0, 43.0)) - 0.5);
  float line = smoothstep(0.455, 0.5, max(gf.x, gf.y));
  col = mix(col, vec3(0.78, 0.73, 0.87), line * 0.045);

  /* 颗粒：每帧稳定的 hash，不用随机数，保证 seek 一致 */
  float grain = hash(uv * R * 0.5 + fract(T * 0.37) * 137.0);
  col += (grain - 0.5) * 0.010;

  /* 四周提白：亮色版的「暗角」是变白，不是变黑 */
  float vig = smoothstep(0.10, 0.72, length((uv - 0.5) * vec2(1.0, 0.90)));
  col = mix(col, vec3(1.0), vig * 0.40);

  O = vec4(col, 1.0);
}`;

  function hex(h) {
    return [parseInt(h.slice(1, 3), 16) / 255,
            parseInt(h.slice(3, 5), 16) / 255,
            parseInt(h.slice(5, 7), 16) / 255];
  }

  const FXBG = {};

  FXBG.attach = function (canvas, opt) {
    opt = opt || {};
    const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, preserveDrawingBuffer: true });
    if (!gl) { canvas.style.display = 'none'; return { render: function () {}, ok: false }; }

    const mk = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    const pr = gl.createProgram();
    gl.attachShader(pr, mk(gl.VERTEX_SHADER, VS));
    gl.attachShader(pr, mk(gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(pr));
    gl.useProgram(pr);

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(pr, 'p');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    const U = {
      R: gl.getUniformLocation(pr, 'R'),
      T: gl.getUniformLocation(pr, 'T'),
      A: gl.getUniformLocation(pr, 'PAPER_A'),
      B: gl.getUniformLocation(pr, 'PAPER_B'),
      C1: gl.getUniformLocation(pr, 'TINT_1'),
      C2: gl.getUniformLocation(pr, 'TINT_2'),
      C3: gl.getUniformLocation(pr, 'TINT_3'),
      I: gl.getUniformLocation(pr, 'INTENSITY')
    };

    gl.uniform3fv(U.A, hex(opt.paperA || '#ffffff'));
    gl.uniform3fv(U.B, hex(opt.paperB || '#f8f3fe'));
    gl.uniform3fv(U.C1, hex(opt.tint1 || '#d8c8f4'));
    gl.uniform3fv(U.C2, hex(opt.tint2 || '#cfe6e8'));
    gl.uniform3fv(U.C3, hex(opt.tint3 || '#f6ecfb'));
    gl.uniform1f(U.I, opt.intensity != null ? opt.intensity : 1.0);

    let lastT = -1;
    return {
      ok: true,
      render: function (t) {
        if (Math.abs(t - lastT) < 1e-5) return;
        lastT = t;
        gl.viewport(0, 0, canvas.width, canvas.height);
        gl.uniform2f(U.R, canvas.width, canvas.height);
        gl.uniform1f(U.T, t);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
    };
  };

  g.FXBG = FXBG;
})(window);
