import io
from PIL import Image, ImageDraw
from build_talking_sprites import load_sprite, add_pixel_outline, make_squirrel_idle_frames, make_magpie_fly_frames

def make_squirrel_lazy_frames_v2(base_im):
    # Original yawning mouth is at x=44..48, y=23..29
    frames = []
    for m in range(4):
        im = base_im.copy()
        px = im.load()
        cx, cy = 46, 26
        # First clear the original open mouth area (x=43..49, y=22..30) with cream fur color
        for y in range(22, 31):
            for x in range(43, 50):
                px[x, y] = (239, 224, 203, 255)
        if m == 0:
            # Closed smug sleeping smile
            for dx in range(-2, 3):
                px[cx+dx, cy] = (96, 62, 54, 255)
        elif m in (1, 3):
            # Half open mouth
            for dy in range(-1, 2):
                for dx in range(-2, 2):
                    px[cx+dx, cy+dy] = (74, 30, 34, 255)
            px[cx-1, cy+1] = (214, 108, 108, 255)
            px[cx, cy+1] = (214, 108, 108, 255)
        elif m == 2:
            # Wide open yawning/singing mouth
            for dy in range(-3, 3):
                for dx in range(-2, 2):
                    px[cx+dx, cy+dy] = (58, 22, 26, 255)
            px[cx-1, cy-3] = (252, 250, 246, 255)
            px[cx, cy-3] = (252, 250, 246, 255)
            for dx in range(-1, 2):
                px[cx+dx, cy+1] = (224, 112, 116, 255)
                px[cx+dx, cy+2] = (200, 92, 96, 255)
        frames.append(add_pixel_outline(im))
    return frames

def make_squirrel_cold_frames_v2(base_im):
    # Flipped horizontally: pink nose is at (59, 32), mouth is at x=55..61, y=36..39
    frames = []
    for m in range(4):
        im = base_im.copy()
        px = im.load()
        cx, cy = 58, 37
        # Clear original mouth (x=54..62, y=35..40) with cream fur
        for y in range(35, 40):
            for x in range(54, 62):
                px[x, y] = (236, 222, 205, 255)
        if m == 0:
            # Shivering closed line
            for dx in range(-3, 3):
                px[cx+dx, cy] = (82, 48, 46, 255)
        elif m in (1, 3):
            # Chattering teeth half-open
            for dy in range(-1, 2):
                for dx in range(-3, 3):
                    px[cx+dx, cy+dy] = (58, 24, 30, 255)
            for dx in (-2, 0, 2):
                px[cx+dx, cy] = (248, 250, 255, 255)
        elif m == 2:
            # Wailing wide open mouth "哆啰啰"
            for dy in range(-2, 3):
                for dx in range(-3, 3):
                    px[cx+dx, cy+dy] = (52, 18, 26, 255)
            px[cx-2, cy-2] = (250, 250, 255, 255)
            px[cx-1, cy-2] = (250, 250, 255, 255)
            px[cx+1, cy-2] = (250, 250, 255, 255)
            for dx in range(-2, 2):
                px[cx+dx, cy+1] = (214, 102, 110, 255)
                px[cx+dx, cy+2] = (188, 78, 86, 255)
        frames.append(add_pixel_outline(im))
    return frames

def make_magpie_talk_frames_v2(base_im):
    # Flipped horizontally: eye is around (21, 13), beak is at x=9..18, y=11..18
    frames = []
    for m in range(4):
        im = base_im.copy()
        px = im.load()
        # Clear original open beak area x=8..18, y=10..19
        for y in range(10, 20):
            for x in range(8, 18):
                px[x, y] = (0, 0, 0, 0)
        if m == 0:
            # Closed sleek beak
            for x in range(9, 18):
                y_top = 13 - (x - 9) // 5
                for y in range(y_top, 16):
                    px[x, y] = (46, 54, 70, 255)
                px[x, y_top] = (92, 104, 128, 255)
        elif m in (1, 3):
            # Half-open beak
            for x in range(9, 18):
                px[x, 12] = (92, 104, 128, 255)
                px[x, 13] = (46, 54, 70, 255)
            for x in range(10, 18):
                px[x, 16] = (46, 54, 70, 255)
                px[x, 17] = (32, 38, 52, 255)
            for x in range(13, 18):
                px[x, 14] = (195, 76, 86, 255)
                px[x, 15] = (145, 48, 58, 255)
        elif m == 2:
            # Wide-open beak advising loudly
            for x in range(9, 18):
                px[x, 11] = (98, 112, 136, 255)
                px[x, 12] = (46, 54, 70, 255)
            for x in range(10, 18):
                px[x, 17] = (46, 54, 70, 255)
                px[x, 18] = (32, 38, 52, 255)
            for x in range(12, 18):
                for y in range(13, 17):
                    px[x, y] = (206, 82, 92, 255)
        frames.append(add_pixel_outline(im))
    return frames

all_sets = {
    "squirrel_idle": make_squirrel_idle_frames(load_sprite("squirrel_idle", flip_h=True)),
    "squirrel_lazy": make_squirrel_lazy_frames_v2(load_sprite("squirrel_lazy", flip_h=False)),
    "squirrel_cold": make_squirrel_cold_frames_v2(load_sprite("squirrel_cold", flip_h=True)),
    "magpie_talk":   make_magpie_talk_frames_v2(load_sprite("magpie_talk", flip_h=True)),
    "magpie_fly":    make_magpie_fly_frames(load_sprite("magpie_fly", flip_h=True)),
}

for name, flist in all_sets.items():
    for idx, fim in enumerate(flist):
        fim.save(f"/tmp/hhn_pixel/sprites/{name}_f{idx}.png")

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
print("Updated v2 talking sprites!")
