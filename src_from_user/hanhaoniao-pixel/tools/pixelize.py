#!/usr/bin/env python3
"""
把图片转换成像素画：去除外围背景 -> 缩小 -> 限制颜色 -> 输出透明 PNG 和可复制的像素代码网页。

用法:
  python3 pixelize.py INPUT.png OUT_DIR [--size 256] [--colors 48] [--name pixel_art]
                      [--bg-tol 14] [--bg-min 150] [--bg-max 232] [--top-clear 0.17]

参数说明:
  --size       像素网格边长（128 / 256 / 384 ...）
  --colors     调色板颜色数（最多 62）
  --bg-tol     背景判定：RGB 最大差值小于该值视为灰色
  --bg-min/max 背景亮度范围（白色头饰通常高于 bg-max，会被保留）
  --top-clear  图片顶部多少比例内的浅灰色也视为背景（用于清理呆毛圈内的灰色）
"""
import argparse, json, os
from collections import deque
from PIL import Image

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

def build(input_path, out_dir, size, colors, name, bg_tol, bg_min, bg_max, top_clear):
    src = Image.open(input_path).convert("RGB")
    N = size
    small = src.resize((N, N), Image.LANCZOS)
    px = small.load()

    def is_bg(c):
        r, g, b = c
        return max(r, g, b) - min(r, g, b) < bg_tol and bg_min < max(r, g, b) < bg_max

    # 1) 从边缘及顶部浅灰区域开始做泛洪填充，得到背景遮罩
    mask = [[False] * N for _ in range(N)]
    dq = deque()
    def seed(x, y):
        if is_bg(px[x, y]) and not mask[y][x]:
            mask[y][x] = True
            dq.append((x, y))
    for x in range(N):
        seed(x, 0); seed(x, N - 1)
    for y in range(N):
        seed(0, y); seed(N - 1, y)
    for y in range(int(N * top_clear)):
        for x in range(N):
            seed(x, y)
    while dq:
        x, y = dq.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < N and 0 <= ny < N and not mask[ny][nx] and is_bg(px[nx, ny]):
                mask[ny][nx] = True
                dq.append((nx, ny))

    # 2) 只用前景像素来量化颜色
    fg = [px[x, y] for y in range(N) for x in range(N) if not mask[y][x]]
    sample = Image.new("RGB", (len(fg), 1))
    sample.putdata(fg)
    pal_img = sample.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = pal_img.getpalette()[: colors * 3]
    palette = ["#%02x%02x%02x" % tuple(pal[i * 3: i * 3 + 3]) for i in range(colors)]
    q = small.quantize(palette=pal_img, dither=Image.Dither.NONE)

    rows = []
    for y in range(N):
        rows.append("".join("." if mask[y][x] else CHARS[q.getpixel((x, y))] for x in range(N)))

    os.makedirs(out_dir, exist_ok=True)

    # 3) 透明 PNG
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    op = out.load()
    for y in range(N):
        for x in range(N):
            if rows[y][x] != ".":
                c = palette[CHARS.index(rows[y][x])]
                op[x, y] = (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), 255)
    out.resize((N * 2, N * 2), Image.NEAREST).save(os.path.join(out_dir, f"{name}_transparent.png"))

    # 4) 像素代码 JSON（方便 API 或其他程序使用）
    with open(os.path.join(out_dir, f"{name}_data.json"), "w", encoding="utf-8") as f:
        json.dump({"size": N, "palette": palette, "chars": CHARS[:colors], "rows": rows},
                  f, ensure_ascii=False)
    return palette, rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("out_dir")
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--colors", type=int, default=48)
    ap.add_argument("--name", default="pixel_art")
    ap.add_argument("--bg-tol", type=int, default=14)
    ap.add_argument("--bg-min", type=int, default=150)
    ap.add_argument("--bg-max", type=int, default=232)
    ap.add_argument("--top-clear", type=float, default=0.17)
    a = ap.parse_args()
    assert a.colors <= len(CHARS), "颜色数不能超过 62"
    palette, rows = build(a.input, a.out_dir, a.size, a.colors, a.name,
                          a.bg_tol, a.bg_min, a.bg_max, a.top_clear)
    print(f"done: {a.size}x{a.size}, {len(palette)} colors -> {a.out_dir}")
