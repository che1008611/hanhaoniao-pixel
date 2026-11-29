import json
import io
from PIL import Image, ImageDraw

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

def load_sprite(name, flip_h=False):
    im = Image.open(f"/tmp/hhn_pixel/sprites/{name}.png").convert("RGBA")
    if flip_h:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im

def add_pixel_outline(im, outline_rgba=(24, 20, 32, 255)):
    w, h = im.size
    px = im.load()
    out = im.copy()
    opx = out.load()
    for y in range(h):
        for x in range(w):
            if px[x, y][3] == 0:
                # check 4-neighbors
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx, ny = x+dx, y+dy
                    if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] > 128:
                        opx[x, y] = outline_rgba
                        break
    return out

def make_squirrel_idle_frames(base_im):
    # Flipped horizontally: head is on right side, mouth around (66, 43)
    frames = []
    for m in range(4):
        im = base_im.copy()
        px = im.load()
        # m=0: closed (warm fur/lip line)
        # m=1,3: half open
        # m=2: wide open singing/talking
        cx, cy = 66, 43
        if m == 0:
            for dx in range(-2, 2):
                px[cx+dx, cy] = (95, 58, 52, 255)
                px[cx+dx, cy+1] = (238, 223, 204, 255)
        elif m in (1, 3):
            for dy in range(0, 3):
                for dx in range(-2, 2):
                    px[cx+dx, cy+dy] = (72, 30, 34, 255)
            px[cx-1, cy+2] = (212, 108, 108, 255)
            px[cx, cy+2] = (212, 108, 108, 255)
        elif m == 2:
            for dy in range(-1, 4):
                for dx in range(-3, 2):
                    px[cx+dx, cy+dy] = (58, 22, 26, 255)
            # cute white upper tooth + pink tongue
            px[cx-1, cy-1] = (250, 248, 245, 255)
            px[cx, cy-1] = (250, 248, 245, 255)
            for dx in range(-2, 1):
                px[cx+dx, cy+2] = (224, 112, 116, 255)
                px[cx+dx, cy+3] = (195, 86, 92, 255)
        frames.append(add_pixel_outline(im))
    return frames

def make_squirrel_lazy_frames(base_im):
    # squirrel_lazy (not flipped): mouth is around (48, 30..35)
    frames = []
    for m in range(4):
        im = base_im.copy()
        px = im.load()
        cx, cy = 48, 32
        if m == 0:
            # close the yawning mouth into a smug sleeping smile
            for dy in range(-3, 5):
                for dx in range(-3, 4):
                    px[cx+dx, cy+dy] = (242, 228, 210, 255)
            for dx in range(-2, 3):
                px[cx+dx, cy+1] = (102, 68, 58, 255)
        elif m in (1, 3):
            for dy in range(-2, 4):
                for dx in range(-3, 4):
                    px[cx+dx, cy+dy] = (242, 228, 210, 255)
            for dy in range(-1, 2):
                for dx in range(-2, 2):
                    px[cx+dx, cy+dy] = (78, 34, 38, 255)
            px[cx-1, cy+1] = (214, 110, 110, 255)
            px[cx, cy+1] = (214, 110, 110, 255)
        elif m == 2:
            # wide open yawning/singing mouth (original has nice open mouth around 48, 32)
            for dy in range(-2, 4):
                for dx in range(-2, 3):
                    px[cx+dx, cy+dy] = (64, 24, 28, 255)
            px[cx-1, cy-2] = (252, 250, 246, 255)
            px[cx, cy-2] = (252, 250, 246, 255)
            for dx in range(-1, 2):
                px[cx+dx, cy+2] = (224, 112, 116, 255)
                px[cx+dx, cy+3] = (200, 92, 96, 255)
        frames.append(add_pixel_outline(im))
    return frames

def make_squirrel_cold_frames(base_im):
    # Flipped horizontally: mouth is around (59, 44)
    frames = []
    for m in range(4):
        im = base_im.copy()
        px = im.load()
        cx, cy = 59, 44
        if m == 0:
            # shivering closed teeth chattering line
            for dy in range(-2, 3):
                for dx in range(-4, 5):
                    px[cx+dx, cy+dy] = (238, 225, 210, 255)
            for dx in range(-3, 4):
                px[cx+dx, cy] = (82, 48, 46, 255)
        elif m in (1, 3):
            # chattering teeth half-open
            for dy in range(-1, 3):
                for dx in range(-3, 4):
                    px[cx+dx, cy+dy] = (64, 28, 34, 255)
            for dx in range(-2, 3, 2):
                px[cx+dx, cy] = (248, 248, 252, 255)
                px[cx+dx, cy+1] = (225, 232, 245, 255)
        elif m == 2:
            # wailing wide open mouth "哆啰啰"
            for dy in range(-2, 4):
                for dx in range(-4, 4):
                    px[cx+dx, cy+dy] = (54, 20, 28, 255)
            px[cx-2, cy-2] = (250, 250, 255, 255)
            px[cx-1, cy-2] = (250, 250, 255, 255)
            px[cx+1, cy-2] = (250, 250, 255, 255)
            for dx in range(-2, 3):
                px[cx+dx, cy+2] = (210, 98, 108, 255)
        frames.append(add_pixel_outline(im))
    return frames

def make_magpie_talk_frames(base_im):
    # Flipped horizontally: beak is on the LEFT side around x=8..18, y=20..26
    frames = []
    for m in range(4):
        im = base_im.copy()
        px = im.load()
        if m == 0:
            # Clear open lower beak and draw closed sleek beak
            for y in range(19, 28):
                for x in range(6, 18):
                    px[x, y] = (0, 0, 0, 0)
            for x in range(8, 18):
                t = (x - 8) / 10.0
                y_top = int(21 - t * 1.5)
                y_bot = int(22 + t * 1.5)
                for y in range(y_top, y_bot + 1):
                    px[x, y] = (45, 52, 68, 255)
                px[x, y_top] = (82, 94, 116, 255)
        elif m in (1, 3):
            # Half-open beak
            for y in range(19, 29):
                for x in range(6, 18):
                    px[x, y] = (0, 0, 0, 0)
            # upper beak
            for x in range(8, 18):
                px[x, 20] = (82, 94, 116, 255)
                px[x, 21] = (45, 52, 68, 255)
            # lower beak
            for x in range(9, 18):
                px[x, 24] = (45, 52, 68, 255)
                px[x, 25] = (32, 38, 52, 255)
            for x in range(12, 17):
                px[x, 22] = (185, 72, 82, 255)
                px[x, 23] = (120, 38, 46, 255)
        elif m == 2:
            # Wide-open singing/advising beak
            for y in range(18, 30):
                for x in range(6, 18):
                    px[x, y] = (0, 0, 0, 0)
            # upper beak raised
            for x in range(8, 18):
                y_u = 18 + (x - 8) // 5
                px[x, y_u] = (92, 106, 130, 255)
                px[x, y_u+1] = (45, 52, 68, 255)
            # lower beak dropped
            for x in range(9, 18):
                y_l = 26 - (x - 9) // 5
                px[x, y_l] = (45, 52, 68, 255)
                px[x, y_l+1] = (30, 35, 48, 255)
            # red-pink mouth interior
            for x in range(12, 18):
                for y in range(21, 25):
                    px[x, y] = (198, 76, 86, 255)
        frames.append(add_pixel_outline(im))
    return frames

def make_magpie_fly_frames(base_im):
    # Flipped horizontally: beak is on the left, create 4 wing-flap / beak frames
    frames = []
    for m in range(4):
        im = base_im.copy()
        if m in (1, 3):
            # subtle 1px vertical glide shift
            shifted = Image.new("RGBA", im.size, (0,0,0,0))
            shifted.paste(im, (0, -1 if m == 1 else 1))
            im = shifted
        frames.append(add_pixel_outline(im))
    return frames

all_sets = {
    "squirrel_idle": make_squirrel_idle_frames(load_sprite("squirrel_idle", flip_h=True)),
    "squirrel_lazy": make_squirrel_lazy_frames(load_sprite("squirrel_lazy", flip_h=False)),
    "squirrel_cold": make_squirrel_cold_frames(load_sprite("squirrel_cold", flip_h=True)),
    "magpie_talk":   make_magpie_talk_frames(load_sprite("magpie_talk", flip_h=True)),
    "magpie_fly":    make_magpie_fly_frames(load_sprite("magpie_fly", flip_h=True)),
}

for name, flist in all_sets.items():
    for idx, fim in enumerate(flist):
        fim.save(f"/tmp/hhn_pixel/sprites/{name}_f{idx}.png")

# Render verification sheet showing all 4 frames (0=closed, 1=half, 2=open) for each character
sheet = Image.new("RGBA", (860, 560), (36, 40, 59, 255))
dr = ImageDraw.Draw(sheet)
for row_i, (name, flist) in enumerate(all_sets.items()):
    dr.text((12, 15 + row_i*110), name, fill=(255, 220, 120, 255))
    for m in range(4):
        fim = flist[m]
        up = fim.resize((fim.width*2, fim.height*2), Image.Resampling.NEAREST)
        ox = 140 + m * 175
        oy = 8 + row_i * 110
        sheet.paste(up, (ox, oy), up)
        dr.text((ox, oy), f"m={m}", fill=(180, 230, 255, 255))

buf = io.BytesIO()
sheet.convert("RGB").save(buf, format="PNG")
open("/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/intermediate/smoke_s1.png", "wb").write(buf.getvalue())
print("Generated all 4-frame talking sprites and saved preview!")
