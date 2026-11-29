#!/usr/bin/env python3
"""
给像素角色加说话动画：生成 张嘴 / 半开 / 闭嘴 / 半开 四帧，输出可播放的 HTML 和帧数据 JSON。
依赖 pixel-art 的 pixelize.py 生成的 *_data.json（或直接传入同样结构的 JSON）。

用法:
  python3 talking.py DATA_JSON OUT_DIR [--name pixel_talking]
                     [--mouth-cx 0.504] [--mouth-cy 0.770]
                     [--mouth-rw 0.137] [--mouth-rh 0.035] [--skin-x 0.5] [--skin-y 0.82]
                     [--frame-ms 160]

参数说明（均为相对于图片宽/高的比例，0~1）:
  --mouth-cx/cy  嘴部中心位置
  --mouth-rw/rh  嘴部可活动区域的半宽、半高
  --skin-x/y     取一个皮肤颜色用于覆盖嘴部的采样点（选脸颊或下巴附近）
"""
import argparse, json, os

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

def lum(h):
    r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
    return 0.3 * r + 0.59 * g + 0.11 * b

def build(data, out_dir, name, mcx, mcy, mrw, mrh, skin_x, skin_y, frame_ms):
    N = data["size"]
    palette = list(data["palette"])
    rows = data["rows"]
    # 把行字符串转回索引网格，透明用 None
    idx = [[None if ch == "." else CHARS.index(ch) for ch in r] for r in rows]

    dark = min(range(len(palette)), key=lambda i: lum(palette[i]))
    palette.append("#e0606e")          # 舌头颜色
    red = len(palette) - 1
    # 字符表与像素数据的索引对齐：字符 i 对应调色板索引 i
    chars = CHARS
    skin = idx[int(N * skin_y)][int(N * skin_x)]

    cx, cy = mcx * N, mcy * N
    rw, rh = mrw * N, mrh * N
    x0, x1 = int(cx - rw), int(cx + rw)
    y0, y1 = int(cy - rh), int(cy + rh)

    def make(kind):
        g = [row[:] for row in idx]
        for y in range(y0, y1):
            for x in range(x0, x1):
                g[y][x] = skin
        if kind == "open":
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if ((x - cx) / rw) ** 2 + ((y - cy) / (rh * 0.9)) ** 2 <= 1:
                        g[y][x] = dark
            for y in range(int(cy + rh * 0.25), int(cy + rh * 0.8)):
                for x in range(int(cx - rw * 0.55), int(cx + rw * 0.55)):
                    if ((x - cx) / (rw * 0.55)) ** 2 + ((y - (cy + rh * 0.5)) / (rh * 0.35)) ** 2 <= 1:
                        g[y][x] = red
        elif kind == "half":
            for y in range(y0, y1):
                for x in range(x0, x1):
                    if ((x - cx) / (rw * 0.75)) ** 2 + ((y - (cy + rh * 0.3)) / (rh * 0.45)) ** 2 <= 1:
                        g[y][x] = dark
        elif kind == "closed":
            ly = int(cy + rh * 0.3)
            for x in range(int(cx - rw * 0.7), int(cx + rw * 0.7)):
                g[ly][x] = dark
                g[ly + 1][x] = dark
        return g

    shift = max(1, N // 128)
    frames = []
    for kind, dy in [("open", 0), ("half", -shift), ("closed", 0), ("half", -shift)]:
        g = make(kind)
        fr = []
        for y in range(N):
            yy = y - dy
            if not (0 <= yy < N):
                fr.append("." * N)
                continue
            fr.append("".join("." if g[yy][x] is None else chars[g[yy][x]] for x in range(N)))
        frames.append(fr)

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, f"{name}_frames.json"), "w", encoding="utf-8") as f:
        json.dump({"size": N, "palette": palette, "chars": chars, "frames": frames, "frame_ms": frame_ms},
                  f, ensure_ascii=False)

    frames_js = ",\n  ".join("[" + ", ".join(f'"{r}"' for r in fr) + "]" for fr in frames)
    pal_js = ",\n    ".join(f'"{c}"' for c in palette)
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>像素角色 · 说话动画</title>
<style>
  body {{ margin:0; font-family: system-ui, sans-serif; background:#1e1e2e; color:#eee; display:flex; flex-direction:column; align-items:center; padding:24px; gap:16px; }}
  canvas {{ image-rendering: pixelated; width:640px; height:640px; max-width:90vw; max-height:90vw; border-radius:8px;
           background:#fff; }}
  .controls {{ display:flex; gap:12px; align-items:center; }}
  button {{ padding:10px 22px; border:0; border-radius:8px; background:#7aa2f7; color:#111; cursor:pointer; font-weight:700; font-size:15px; }}
</style></head>
<body>
<canvas id="c" width="{N}" height="{N}"></canvas>
<div class="controls"><button id="play">▶ 播放</button>
<label>速度 <input id="speed" type="range" min="60" max="400" value="{frame_ms}"></label></div>
<script>
const palette = [
    {pal_js}
];
const chars = "{chars}";
const frames = [
  {frames_js}
];
const N = {N};
const ctx = document.getElementById('c').getContext('2d');
let cur = 0, timer = null, playing = false;
function draw(fr) {{
  ctx.clearRect(0, 0, N, N);
  fr.forEach((row, y) => {{ for (let x = 0; x < N; x++) {{
    if (row[x] === '.') continue;
    ctx.fillStyle = palette[chars.indexOf(row[x])];
    ctx.fillRect(x, y, 1, 1);
  }} }});
}}
function setPlaying(on) {{
  playing = on;
  document.getElementById('play').textContent = on ? '⏸ 暂停' : '▶ 播放';
  clearInterval(timer);
  if (on) timer = setInterval(() => {{ draw(frames[cur]); cur = (cur + 1) % frames.length; }},
                              +document.getElementById('speed').value);
}}
document.getElementById('play').onclick = () => setPlaying(!playing);
draw(frames[0]);
</script></body></html>"""
    with open(os.path.join(out_dir, f"{name}.html"), "w", encoding="utf-8") as f:
        f.write(html)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("data_json")
    ap.add_argument("out_dir")
    ap.add_argument("--name", default="pixel_talking")
    ap.add_argument("--mouth-cx", type=float, default=0.504)
    ap.add_argument("--mouth-cy", type=float, default=0.770)
    ap.add_argument("--mouth-rw", type=float, default=0.137)
    ap.add_argument("--mouth-rh", type=float, default=0.035)
    ap.add_argument("--skin-x", type=float, default=0.5)
    ap.add_argument("--skin-y", type=float, default=0.82)
    ap.add_argument("--frame-ms", type=int, default=160)
    a = ap.parse_args()
    data = json.load(open(a.data_json, encoding="utf-8"))
    build(data, a.out_dir, a.name, a.mouth_cx, a.mouth_cy, a.mouth_rw,
          a.mouth_rh, a.skin_x, a.skin_y, a.frame_ms)
    print(f"done -> {a.out_dir}/{a.name}.html")
