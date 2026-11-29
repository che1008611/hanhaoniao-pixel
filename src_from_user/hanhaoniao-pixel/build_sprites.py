import json
from collections import deque
from PIL import Image, ImageDraw
import numpy as np

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

SOURCES = {
    "squirrel_idle": "/working_dir/c_9c9afe1e11a015c6/user_uploaded_files/ttl=63d/user_uploaded/image_4b2904.jpg",
    "squirrel_lazy": "/working_dir/c_9c9afe1e11a015c6/user_uploaded_files/ttl=63d/tool_generated/watermarked_img_12327960184587882061.jpg",
    "squirrel_cold": "/working_dir/c_9c9afe1e11a015c6/user_uploaded_files/ttl=63d/tool_generated/watermarked_img_10808017595390607628.jpg",
    "magpie_fly":    "/working_dir/c_9c9afe1e11a015c6/user_uploaded_files/ttl=63d/user_uploaded/image_4b7ab8.jpg",
    "magpie_talk":   "/working_dir/c_9c9afe1e11a015c6/user_uploaded_files/ttl=63d/tool_generated/watermarked_img_6233441194353744380.jpg",
}

def strip_bg_and_crop(path, crop_Bottom_pct=0.92):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    # Crop bottom 8% if tool_generated to avoid watermark in corner
    if "tool_generated" in path:
        im = im.crop((0, 0, w, int(h * crop_Bottom_pct)))
        w, h = im.size
    px = im.load()
    def is_bg(r, g, b):
        mx, mn = max(r, g, b), min(r, g, b)
        # white or light gray background
        return (mx - mn) < 22 and mx >= 215
    bg = [[False]*w for _ in range(h)]
    q = deque()
    for x in range(w):
        for y in (0, h-1):
            if is_bg(*px[x, y]):
                bg[y][x] = True; q.append((x, y))
    for y in range(h):
        for x in (0, w-1):
            if not bg[y][x] and is_bg(*px[x, y]):
                bg[y][x] = True; q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            nx, ny = x+dx, y+dy
            if 0 <= nx < w and 0 <= ny < h and not bg[ny][nx]:
                if is_bg(*px[nx, ny]):
                    bg[ny][nx] = True; q.append((nx, ny))
    # Find tight bounding box of non-bg
    ys, xs = np.where(~np.array(bg))
    x0, x1 = max(0, int(xs.min()) - 8), min(w, int(xs.max()) + 9)
    y0, y1 = max(0, int(ys.min()) - 8), min(h, int(ys.max()) + 9)
    rgba = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rpx = rgba.load()
    for y in range(h):
        for x in range(w):
            if not bg[y][x]:
                r, g, b = px[x, y]
                rpx[x, y] = (r, g, b, 255)
    cropped = rgba.crop((x0, y0, x1, y1))
    # Pad to square
    cw, ch = cropped.size
    side = max(cw, ch)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(cropped, ((side - cw)//2, (side - ch)//2))
    return sq

def pixelize_rgba(sq_rgba, size=88, n_colors=48):
    # Resize using BOX (area average) for clean anti-gap downsampling, then threshold alpha
    small = sq_rgba.resize((size, size), Image.Resampling.BOX)
    spx = small.load()
    fg_rgb = Image.new("RGB", (size, size), (255, 0, 255))
    fpx = fg_rgb.load()
    mask = [[False]*size for _ in range(size)]
    for y in range(size):
        for x in range(size):
            r, g, b, a = spx[x, y]
            if a >= 110:
                mask[y][x] = True
                fpx[x, y] = (r, g, b)
    q_im = fg_rgb.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal_raw = q_im.getpalette()[:n_colors*3]
    qpx = q_im.load()
    used = {}
    for y in range(size):
        for x in range(size):
            if not mask[y][x]:
                continue
            ci = qpx[x, y]
            rgb = tuple(pal_raw[ci*3 : ci*3+3])
            if rgb == (255, 0, 255):
                continue
            used[rgb] = used.get(rgb, 0) + 1
    colors = sorted(used.keys(), key=lambda c: -(c[0]*299 + c[1]*587 + c[2]*114))
    palette = [f"#{r:02x}{g:02x}{b:02x}" for r, g, b in colors]
    idx_map = {c: i for i, c in enumerate(colors)}
    rows = []
    out_rgba = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    opx = out_rgba.load()
    for y in range(size):
        row = []
        for x in range(size):
            if not mask[y][x]:
                row.append(".")
            else:
                ci = qpx[x, y]
                rgb = tuple(pal_raw[ci*3 : ci*3+3])
                if rgb not in idx_map:
                    best = min(colors, key=lambda c: sum((a-b)**2 for a, b in zip(c, rgb)))
                    rgb = best
                row.append(CHARS[idx_map[rgb]])
                opx[x, y] = (*rgb, 255)
        rows.append("".join(row))
    return {"width": size, "height": size, "palette": palette, "chars": CHARS[:len(palette)], "rows": rows}, out_rgba

for name, path in SOURCES.items():
    sq = strip_bg_and_crop(path)
    sz = 84 if "squirrel" in name else 76
    data, out_im = pixelize_rgba(sq, size=sz, n_colors=48)
    with open(f"/tmp/hhn_pixel/sprites/{name}_data.json", "w") as f:
        json.dump(data, f, ensure_ascii=False)
    out_im.save(f"/tmp/hhn_pixel/sprites/{name}.png")
    print(f"{name}: {sz}x{sz}, {len(data['palette'])} colors")
