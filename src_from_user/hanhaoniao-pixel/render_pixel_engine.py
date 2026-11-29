import os, sys, math, json, io
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Logical resolution: 270 x 480 (upscaled x4 with NEAREST to 1080 x 1920)
LW, LH = 270, 480
PW, PH = 1080, 1920
FPS = 30
DURATION = 186.23
TOTAL_FRAMES = int(round(DURATION * FPS)) # 5587
LEAD = 0.18

FONT_PATH = "/tmp/handover_pkg/01-projects/aianswer/assets/fusion-pixel-12px-proportional-zh_hans.otf.woff2"
FONT_12 = ImageFont.truetype(FONT_PATH, 12)
FONT_24 = ImageFont.truetype(FONT_PATH, 24)

with open("/tmp/hhn_collage/rms.json", "r") as f:
    raw_rms = json.load(f)
    RMS_DATA = raw_rms["rms"] if isinstance(raw_rms, dict) else raw_rms

# Clean vocal cues ONLY (zero meta-labels, zero persistent interlude subtitles!)
CUES = [
    (8.8,   15.3,  "narr",     "山脚下一堵石崖，崖上有一道缝",             None),
    (15.3,  22.5,  "narr",     "寒号鸟把这道缝，当作自己的窝",             "我的小窝~"),
    (22.5,  29.1,  "narr",     "石崖前有一条河，河边一棵大杨树",           None),
    (29.1,  36.3,  "narr",     "杨树上住着喜鹊，面对面成了邻居",           "你好呀邻居！"),
    (36.3,  44.5,  "narr",     "几阵秋风，树叶落尽，冬天快要到了",         None),
    (45.2,  52.0,  "narr",     "有一天天气晴朗，喜鹊一早飞出去",           None),
    (52.0,  58.6,  "narr",     "东寻西找衔回枯草，忙着做窝准备过冬",       "衔草筑窝+1"),
    (58.6,  65.5,  "narr",     "寒号鸟却整天出去玩，累了就回来睡觉",       "呼噜~Zzz"),
    (65.5,  73.0,  "magpie",   "“寒号鸟，别睡了！天气暖和，赶快做窝！”",   "别睡啦！快做窝！"),
    (73.0,  76.5,  "narr",     "寒号鸟躺在崖缝里说：",                     None),
    (76.5,  83.2,  "squirrel", "“傻喜鹊，不要吵！太阳高照，正好睡觉！”",   "太阳高照，正好睡觉~"),
    (83.6,  89.8,  "narr",     "冬天说到就到，寒风刮着，喜鹊住在温暖的窝里", None),
    (89.8,  93.4,  "narr",     "寒号鸟冻得直打哆嗦：",                     "好冷呀…"),
    (93.4,  101.2, "squirrel", "“哆啰啰，哆啰啰，寒风冻死我，明天就做窝！”", "寒风冻死我！明天做窝！"),
    # 101.2 - 109.5s: Flute interlude -> NO SUBTITLE! Pure visual spectacle
    (109.5, 116.5, "narr",     "第二天清早风停了，太阳暖暖像春天",         None),
    (116.5, 119.5,  "narr",    "喜鹊来到崖缝前劝他：",                     None),
    (119.5, 124.0, "magpie",   "“趁天晴，快做窝！现在懒惰，将来难过！”",   "趁天晴，快做窝！"),
    (124.0, 126.8, "narr",     "寒号鸟伸伸懒腰答道：",                     None),
    (126.8, 134.0, "squirrel", "“傻喜鹊，别啰嗦！天气暖和，得过且过！”",   "天气暖和，得过且过~"),
    (134.4, 140.5, "narr",     "寒冬腊月，大雪纷飞！北风像狮子一样狂吼",   None),
    (140.5, 144.3, "narr",     "崖缝里冷得像冰窖！",                       None),
    (144.3, 147.4, "narr",     "寒号鸟重复着哀号：",                       None),
    (147.4, 155.5, "squirrel", "“哆啰啰，哆啰啰，寒风冻死我，明天就做窝…”", "哆啰啰…明天就做窝…"),
    # 155.5 - 160.6s: Whistle interlude -> NO SUBTITLE! Pure snow-dawn visual spectacle
    (160.6, 167.0, "narr",     "天亮了，太阳出来了，喜鹊在枝头呼唤寒号鸟", "寒号鸟？你在哪？"),
    (167.0, 174.2, "narr",     "可是，寒号鸟已经在夜里……",                 None),
    (174.2, 182.5, "narr",     "冻死了。",                                 None),
]

SPRITES = {}
for name in ["squirrel_idle", "squirrel_lazy", "squirrel_cold", "magpie_talk", "magpie_fly"]:
    SPRITES[name] = [Image.open(f"/tmp/hhn_pixel/sprites/{name}_f{m}.png").convert("RGBA") for m in range(4)]

BAYER4 = np.array([
    [ 0,  8,  2, 10],
    [12,  4, 14,  6],
    [ 3, 11,  1,  9],
    [15,  7, 13,  5]
], dtype=np.float32) / 16.0

def hash2(x, y):
    n = int(x) * 374761393 + int(y) * 668265263
    n = (n ^ (n >> 13)) * 1274126177
    return ((n ^ (n >> 16)) & 0x7fffffff) / float(0x7fffffff)

def lerp(a, b, t):
    t = max(0.0, min(1.0, float(t)))
    return a + (b - a) * t

def lerp_rgb(c1, c2, t):
    t = max(0.0, min(1.0, float(t)))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )

def ease_out_back(x):
    x = max(0.0, min(1.0, float(x)))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)

THEMES = {
    "autumn_warm": (
        (36, 64, 126), (114, 144, 186), (248, 196, 132),
        (74, 92, 136), (92, 114, 84),
        (52, 114, 156), (28, 72, 108),
        (114, 138, 64), (68, 90, 42),
        0.0, 0.0
    ),
    "autumn_wind": (
        (54, 68, 114), (158, 118, 126), (242, 158, 102),
        (86, 82, 116), (116, 94, 68),
        (60, 100, 136), (34, 64, 94),
        (138, 118, 54), (88, 74, 34),
        0.0, 0.15
    ),
    "sunny_build": (
        (42, 98, 176), (116, 174, 224), (254, 226, 162),
        (82, 116, 156), (108, 132, 78),
        (60, 138, 186), (34, 92, 138),
        (128, 148, 68), (80, 100, 44),
        0.0, 0.0
    ),
    "winter_night": (
        (12, 18, 44), (26, 42, 84), (58, 84, 132),
        (30, 44, 80), (40, 56, 90),
        (22, 46, 82), (12, 26, 54),
        (78, 98, 130), (44, 60, 90),
        0.58, 0.90
    ),
    "false_spring": (
        (54, 108, 176), (136, 184, 222), (252, 216, 152),
        (94, 124, 162), (114, 128, 108),
        (72, 140, 184), (44, 94, 134),
        (154, 164, 138), (102, 114, 88),
        0.28, 0.0
    ),
    "blizzard": (
        (8, 12, 30), (20, 30, 56), (44, 60, 92),
        (24, 34, 60), (34, 46, 74),
        (18, 32, 60), (10, 18, 40),
        (144, 164, 194), (92, 112, 144),
        0.95, 1.0
    ),
    "snow_dawn": (
        (46, 66, 120), (136, 138, 180), (250, 194, 144),
        (114, 128, 166), (144, 158, 190),
        (68, 108, 154), (42, 74, 114),
        (216, 226, 242), (164, 180, 210),
        1.0, 0.08
    ),
}

def get_blended_theme(t):
    kf = [
        (0.0,   "autumn_warm"),
        (35.0,  "autumn_warm"),
        (40.0,  "autumn_wind"),
        (45.5,  "sunny_build"),
        (82.5,  "sunny_build"),
        (85.0,  "winter_night"),
        (102.0, "winter_night"),
        (109.5, "false_spring"),
        (133.5, "false_spring"),
        (135.8, "blizzard"),
        (155.5, "blizzard"),
        (161.0, "snow_dawn"),
        (186.3, "snow_dawn"),
    ]
    for i in range(len(kf) - 1):
        t0, k0 = kf[i]
        t1, k1 = kf[i+1]
        if t <= t1:
            u = (t - t0) / max(0.001, t1 - t0)
            a, b = THEMES[k0], THEMES[k1]
            return (
                lerp_rgb(a[0], b[0], u),
                lerp_rgb(a[1], b[1], u),
                lerp_rgb(a[2], b[2], u),
                lerp_rgb(a[3], b[3], u),
                lerp_rgb(a[4], b[4], u),
                lerp_rgb(a[5], b[5], u),
                lerp_rgb(a[6], b[6], u),
                lerp_rgb(a[7], b[7], u),
                lerp_rgb(a[8], b[8], u),
                lerp(a[9], b[9], u),
                lerp(a[10], b[10], u),
            )
    return THEMES["snow_dawn"]

def get_rms_at(t):
    idx = min(len(RMS_DATA) - 1, max(0, int(t * FPS)))
    return RMS_DATA[idx]

def get_mouth_state(t_video, role):
    t_aud = t_video - LEAD
    if t_aud < 0:
        return 0
    active_role = None
    for s, e, r, txt, bub in CUES:
        if s - 0.15 <= t_aud <= e + 0.05:
            active_role = r
            if abs(t_aud - s) < 0.12 and r == role:
                return 2
            break
    if active_role != role:
        return 0
    idx = min(len(RMS_DATA) - 1, max(0, int(t_aud * FPS)))
    rms = RMS_DATA[idx]
    if rms < 0.10:
        return 0
    elif rms < 0.26:
        return 1 if (idx // 2) % 2 == 0 else 3
    else:
        step = (idx // 2) % 4
        return [2, 1, 2, 3][step]

Y_GRID, X_GRID = np.mgrid[0:LH, 0:LW]
BAYER_TILE = np.tile(BAYER4, (LH // 4 + 1, LW // 4 + 1))[:LH, :LW]
X_ARR = np.arange(LW)
FAR_MTN_Y = (112 - 28 * np.sin(X_ARR * 0.032 + 0.4) - 14 * np.cos(X_ARR * 0.085) - 6 * np.sin(X_ARR * 0.19)).astype(np.int32)
MID_MTN_Y = (156 - 20 * np.sin(X_ARR * 0.045 + 1.8) - 10 * np.cos(X_ARR * 0.11)).astype(np.int32)

def draw_pixel_text(dr, x, y, text, font, fill, outline=(20, 16, 28, 255), shadow=None, align="center"):
    bbox = dr.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    tx = int(x - tw // 2) if align == "center" else (int(x - tw) if align == "right" else int(x))
    ty = int(y)
    if shadow:
        dr.text((tx + 1, ty + 1), text, font=font, fill=shadow)
        dr.text((tx + 2, ty + 2), text, font=font, fill=shadow)
    if outline:
        for ox, oy in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,-1),(-1,1),(1,1)):
            dr.text((tx + ox, ty + oy), text, font=font, fill=outline)
    dr.text((tx, ty), text, font=font, fill=fill)

def draw_pixel_star(dr, cx, cy, r, col, shine_col=(255, 255, 240, 255)):
    cx, cy, r = int(cx), int(cy), int(r)
    if r <= 1:
        dr.point((cx, cy), fill=shine_col)
        for dx, dy in ((-1,0),(1,0),(0,-1),(0,1)):
            dr.point((cx+dx, cy+dy), fill=col)
    else:
        dr.line([(cx - r, cy), (cx + r, cy)], fill=col)
        dr.line([(cx, cy - r), (cx, cy + r)], fill=col)
        dr.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=shine_col)

def draw_pixel_note(dr, cx, cy, col):
    # Cute 5x6 pixel musical eighth-note (♪)
    cx, cy = int(cx), int(cy)
    dr.rectangle([cx - 2, cy + 1, cx, cy + 3], fill=col)
    dr.line([(cx, cy + 2), (cx, cy - 3)], fill=col)
    dr.line([(cx + 1, cy - 3), (cx + 3, cy - 1)], fill=col)

def draw_pixel_heart(dr, cx, cy, col):
    cx, cy = int(cx), int(cy)
    pts = [(-1,-1),(1,-1),(-2,0),(-1,0),(0,0),(1,0),(2,0),(-1,1),(0,1),(1,1),(0,2)]
    for dx, dy in pts:
        dr.point((cx + dx, cy + dy), fill=col)

def draw_pixel_bubble(dr, cx, cy, text, accent_col, tail_dir="down_left"):
    bbox = dr.textbbox((0, 0), text, font=FONT_12)
    tw = bbox[2] - bbox[0]
    bw = tw + 14
    bh = 20
    bx = max(4, min(LW - bw - 4, int(cx - bw // 2)))
    by = max(6, int(cy - bh // 2))
    dr.rectangle([bx + 2, by + 2, bx + bw + 1, by + bh + 1], fill=(18, 14, 26, 200))
    dr.rectangle([bx + 1, by, bx + bw - 1, by + bh], fill=(24, 20, 34, 255))
    dr.rectangle([bx, by + 1, bx + bw, by + bh - 1], fill=(24, 20, 34, 255))
    dr.rectangle([bx + 1, by + 1, bx + bw - 1, by + bh - 1], fill=accent_col)
    dr.rectangle([bx + 2, by + 2, bx + bw - 2, by + bh - 2], fill=(252, 246, 232, 255))
    tx = bx + 16 if "left" in tail_dir else bx + bw - 16
    for i in range(4):
        dr.line([(tx - (3-i), by + bh + i), (tx + (3-i), by + bh + i)], fill=(252, 246, 232, 255))
        dr.point((tx - (4-i), by + bh + i), fill=(24, 20, 34, 255))
        dr.point((tx + (4-i), by + bh + i), fill=(24, 20, 34, 255))
    draw_pixel_text(dr, bx + bw // 2, by + 4, text, FONT_12, fill=(32, 24, 42, 255), outline=None)

def render_frame_logical(t):
    theme = get_blended_theme(t)
    sky_top, sky_mid, sky_hor, mtn_far, mtn_mid, wat_top, wat_bot, bnk_top, bnk_bot, snow_amt, night_amt = theme
    rms_now = get_rms_at(t)

    # 1. BAYER-DITHERED SKY, AURORA, WATER & FOREGROUND ARRAY
    rgb = np.zeros((LH, LW, 3), dtype=np.uint8)
    sky_h = 215
    u_sky = np.clip(Y_GRID[:sky_h, :] / float(sky_h), 0.0, 1.0)
    u_dith = np.clip(np.floor(u_sky * 14.0 + BAYER_TILE[:sky_h, :] - 0.5) / 14.0, 0.0, 1.0)
    for c in range(3):
        top_half = sky_top[c] + (sky_mid[c] - sky_top[c]) * np.clip(u_dith * 2.0, 0.0, 1.0)
        bot_half = sky_mid[c] + (sky_hor[c] - sky_mid[c]) * np.clip((u_dith - 0.5) * 2.0, 0.0, 1.0)
        rgb[:sky_h, :, c] = np.where(u_dith < 0.5, top_half, bot_half).astype(np.uint8)

    # Shimmering Pixel Aurora Borealis in winter night / dawn transitions (night_amt > 0.25)
    if night_amt > 0.25:
        aur_y = 38 + 10 * np.sin(X_GRID[:110, :] * 0.045 + t * 1.2) + 5 * np.cos(X_GRID[:110, :] * 0.11 - t * 0.8)
        aur_dist = np.abs(Y_GRID[:110, :] - aur_y)
        aur_mask = (aur_dist < 14) & ((BAYER_TILE[:110, :] + (1.0 - aur_dist / 14.0)) > 0.72)
        aur_str = min(1.0, (night_amt - 0.2) * 1.3) * 0.55
        aur_cols = (48, 228, 196)
        for c in range(3):
            rgb[:110, :, c] = np.where(
                aur_mask,
                np.clip(rgb[:110, :, c] * (1.0 - aur_str) + aur_cols[c] * aur_str, 0, 255),
                rgb[:110, :, c]
            ).astype(np.uint8)

    # Blizzard lightning flash (t = 136..154s)
    lightning_flash = 0.0
    if 135.5 <= t <= 154.5:
        for lt_t in (137.2, 141.0, 145.6, 150.2):
            dt = t - lt_t
            if 0.0 <= dt <= 0.35:
                lightning_flash = max(lightning_flash, math.exp(-dt * 12.0) * (1.0 if int(dt * 45) % 2 == 0 else 0.3))
    if lightning_flash > 0.02:
        rgb[:sky_h, :] = np.clip(rgb[:sky_h, :].astype(np.float32) + lightning_flash * 140.0, 0, 255).astype(np.uint8)

    # 2. CELESTIAL SUN & MOON (Drawn BEFORE mountains so they rise/set behind peaks with zero overlap!)
    im = Image.fromarray(rgb, mode="RGB").convert("RGBA")
    dr = ImageDraw.Draw(im)

    if night_amt < 0.52:
        # Sun rises as night_amt -> 0, sets behind mountains at night_amt = 0.52
        sun_u = max(0.0, min(1.0, (0.52 - night_amt) / 0.52))
        sun_x = 135
        sun_y = int(52 + (1.0 - sun_u) * 85 + 3 * math.sin(t * 0.2))
        ray_overlay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        r_dr = ImageDraw.Draw(ray_overlay)
        for k in range(12):
            ang = k * (math.pi / 6.0) + t * 0.22
            rx1 = sun_x + int(math.cos(ang - 0.08) * 160)
            ry1 = sun_y + int(math.sin(ang - 0.08) * 160)
            rx2 = sun_x + int(math.cos(ang + 0.08) * 160)
            ry2 = sun_y + int(math.sin(ang + 0.08) * 160)
            r_dr.polygon([(sun_x, sun_y), (rx1, ry1), (rx2, ry2)], fill=(255, 232, 140, int(34 * sun_u)))
        for rad, alpha in ((34, 38), (25, 72), (17, 140), (12, 255)):
            r_dr.ellipse([sun_x - rad, sun_y - rad, sun_x + rad, sun_y + rad], fill=(255, 238, 158, int(alpha * sun_u)))
        r_dr.ellipse([sun_x - 8, sun_y - 8, sun_x + 8, sun_y + 8], fill=(255, 252, 228, int(255 * sun_u)))
        im.alpha_composite(ray_overlay)
        dr = ImageDraw.Draw(im)

    if night_amt >= 0.45:
        # Twinkling Pixel Stars & True Transparent Crescent Moon
        moon_vis = max(0.0, min(1.0, (night_amt - 0.45) / 0.45))
        star_alpha = int(moon_vis * 255)
        for si in range(42):
            sx = int(hash2(si, 11) * (LW - 16)) + 8
            sy = int(hash2(si, 23) * 95) + 6
            twinkle = 0.5 + 0.5 * math.sin(t * (3.0 + (si % 5)) + si)
            if twinkle > 0.62:
                draw_pixel_star(dr, sx, sy, 2 if si % 6 == 0 else 1, (200, 228, 255, int(star_alpha * twinkle)), (255, 255, 255, star_alpha))
        mx = 135
        my = int(46 + (1.0 - moon_vis) * 75)
        moon_layer = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        m_dr = ImageDraw.Draw(moon_layer)
        m_dr.ellipse([mx - 20, my - 20, mx + 20, my + 20], fill=(160, 210, 255, int(45 * moon_vis)))
        m_dr.ellipse([mx - 11, my - 11, mx + 11, my + 11], fill=(244, 250, 255, star_alpha))
        m_dr.ellipse([mx - 4, my - 13, mx + 14, my + 7], fill=(0, 0, 0, 0))
        im.alpha_composite(moon_layer)
        dr = ImageDraw.Draw(im)

    if lightning_flash > 0.2:
        lx, ly = 132, 6
        for seg in range(7):
            nx = lx + int(math.sin(seg * 2.3 + t * 10) * 12)
            ny = ly + 15
            dr.line([(lx, ly), (nx, ny)], fill=(210, 238, 255, 255), width=3)
            dr.line([(lx, ly), (nx, ny)], fill=(255, 255, 255, 255), width=1)
            lx, ly = nx, ny

    # Convert back to numpy to composite Mountains, River, and Bank cleanly over lower sky/sun/moon
    rgb = np.array(im.convert("RGB"))

    # Far mountains y: FAR_MTN_Y .. 215
    far_mask = (Y_GRID >= FAR_MTN_Y[None, :]) & (Y_GRID < 215)
    snow_line_far = FAR_MTN_Y[None, :] + int(10 + snow_amt * 28) + (BAYER_TILE * 6).astype(np.int32)
    far_snow_mask = far_mask & (Y_GRID < snow_line_far) & ((snow_amt > 0.08) | (Y_GRID < FAR_MTN_Y[None, :] + 7))
    for c in range(3):
        rgb[:, :, c] = np.where(far_mask, mtn_far[c], rgb[:, :, c])
        snow_c = int(lerp(mtn_far[c], 244, 0.68 + 0.28 * snow_amt))
        rgb[:, :, c] = np.where(far_snow_mask, snow_c, rgb[:, :, c])

    # Mid mountains y: MID_MTN_Y .. 312
    mid_mask = (Y_GRID >= MID_MTN_Y[None, :]) & (Y_GRID < 312)
    snow_line_mid = MID_MTN_Y[None, :] + int(snow_amt * 40) + (BAYER_TILE * 8).astype(np.int32)
    mid_snow_mask = mid_mask & (Y_GRID < snow_line_mid) & (snow_amt > 0.15)
    for c in range(3):
        shade = np.clip((Y_GRID - MID_MTN_Y[None, :]) / 90.0, 0.0, 1.0)
        col_c = (mtn_mid[c] * (1.0 - 0.28 * shade)).astype(np.uint8)
        rgb[:, :, c] = np.where(mid_mask, col_c, rgb[:, :, c])
        snow_c = int(lerp(mtn_mid[c], 240, 0.78 * snow_amt))
        rgb[:, :, c] = np.where(mid_snow_mask, snow_c, rgb[:, :, c])

    # River region y: 310..418
    wat_y0, wat_y1 = 310, 418
    u_wat = np.clip((Y_GRID[wat_y0:wat_y1, :] - wat_y0) / float(wat_y1 - wat_y0), 0.0, 1.0)
    u_wd = np.clip(np.floor(u_wat * 8.0 + BAYER_TILE[wat_y0:wat_y1, :] - 0.5) / 8.0, 0.0, 1.0)
    for c in range(3):
        rgb[wat_y0:wat_y1, :, c] = (wat_top[c] + (wat_bot[c] - wat_top[c]) * u_wd).astype(np.uint8)

    # Foreground riverbank y: 416..480
    bnk_y0 = 416
    u_bnk = np.clip((Y_GRID[bnk_y0:, :] - bnk_y0) / float(LH - bnk_y0), 0.0, 1.0)
    u_bd = np.clip(np.floor(u_bnk * 6.0 + BAYER_TILE[bnk_y0:, :] - 0.5) / 6.0, 0.0, 1.0)
    for c in range(3):
        rgb[bnk_y0:, :, c] = (bnk_top[c] + (bnk_bot[c] - bnk_top[c]) * u_bd).astype(np.uint8)

    im = Image.fromarray(rgb, mode="RGB").convert("RGBA")
    dr = ImageDraw.Draw(im)

    # Distant Pixel Pine Trees along Mid Mountain ridge
    for pi in range(9):
        px_tree = 96 + pi * 18
        if 122 <= px_tree <= 144:
            continue # leave gap for waterfall
        py_tree = int(MID_MTN_Y[min(LW-1, px_tree)])
        p_col = (195, 218, 240, 255) if snow_amt > 0.45 else (48, 76, 56, 255)
        for tier in range(3):
            tw = 3 + tier * 2
            ty = py_tree - 10 + tier * 4
            dr.polygon([(px_tree, ty - 4), (px_tree - tw, ty), (px_tree + tw, ty)], fill=p_col)

    # 3. DISTANT PIXEL WATERFALL (x: 126..140, y: 156..310) -> Freezes in Winter!
    wf_x0, wf_x1 = 128, 138
    dr.rectangle([wf_x0 - 2, 156, wf_x1 + 2, 310], fill=(48, 62, 80, 255))
    for wy in range(156, 310, 2):
        for wx in range(wf_x0, wf_x1):
            if snow_amt > 0.5:
                c_wf = (205, 236, 255, 255) if (wx + wy) % 3 == 0 else (136, 184, 224, 255)
            else:
                phase = int(wy - t * 48 + (wx % 3) * 5) % 12
                c_wf = (232, 250, 255, 255) if phase < 4 else ((136, 206, 240, 255) if phase < 8 else (82, 152, 198, 255))
            dr.point((wx, wy), fill=c_wf)
            dr.point((wx, wy + 1), fill=c_wf)
    if snow_amt < 0.6:
        for mi in range(9):
            mx = wf_x0 - 5 + mi * 2 + int(math.sin(t * 8 + mi) * 2)
            my = 307 + int(abs(math.cos(t * 6 + mi)) * 4)
            dr.rectangle([mx, my, mx + 2, my + 2], fill=(238, 252, 255, 220))

    # 4. AUDIO-REACTIVE SHIMMERING RIVER REFLECTIONS & FLOATING LEAVES / ICE FLOES
    # Shimmering sun/moon column reflection at x=135 and golden nest reflection at x=206
    for wy in range(313, 414, 3):
        u_w = (wy - 313) / 101.0
        shimmer = int((6 + rms_now * 14 + 4 * math.sin(wy * 0.25 - t * 5.0)) * (1.0 - 0.3 * u_w))
        cx_ref = 135 + int(2 * math.sin(wy * 0.18 + t * 3.0))
        ref_col = (195, 228, 255, 165) if night_amt > 0.4 else (255, 232, 152, 185)
        dr.line([(cx_ref - shimmer, wy), (cx_ref + shimmer, wy)], fill=ref_col)
        # Golden nest reflection in winter
        if t >= 83.6 and t < 160.0 and wy < 385:
            nx_ref = 206 + int(2 * math.cos(wy * 0.2 + t * 4.0))
            nw_ref = int(5 + rms_now * 8)
            dr.line([(nx_ref - nw_ref, wy), (nx_ref + nw_ref, wy)], fill=(255, 198, 88, 155))

    for wy in range(316, 412, 6):
        depth_u = (wy - 316) / 96.0
        for ri in range(7):
            rx = int((ri * 42 + wy * 1.7 + t * (14 + depth_u * 10) * (0.2 if snow_amt > 0.6 else 1.0)) % (LW + 20)) - 10
            rw = int(8 + depth_u * 10 + 3 * math.sin(t * 4 + ri + wy))
            r_col = (215, 240, 255, 210) if snow_amt > 0.4 else (255, 240, 188, 200)
            dr.line([(rx, wy), (rx + rw, wy)], fill=r_col)
            if (ri + wy) % 3 == 0:
                dr.point((rx + rw // 2, wy - 1), fill=(255, 255, 255, 245))

    # Drifting Ice Floes in winter (snow_amt > 0.4) or Floating Red Maple Leaves in autumn
    for fi in range(6):
        fx = int((fi * 48 + t * (6.0 if snow_amt > 0.4 else 16.0)) % (LW + 16)) - 8
        fy = 328 + (fi % 3) * 26 + int(math.sin(t * 2 + fi) * 2)
        if snow_amt > 0.4:
            dr.polygon([(fx - 6, fy), (fx, fy - 2), (fx + 7, fy), (fx + 2, fy + 2)], fill=(228, 242, 255, 230))
        else:
            dr.rectangle([fx - 2, fy - 1, fx + 2, fy + 1], fill=(228, 92, 42, 240))

    # 5. LEFT STONE CLIFF & CREVICE CAVE (x: 0..108, y: 112..328)
    cliff_dark  = (46, 42, 54, 255)
    cliff_mid   = (74, 68, 82, 255)
    cliff_light = (106, 98, 112, 255)
    cliff_hi    = (138, 128, 142, 255)
    for cy in range(112, 328):
        edge_x = int(102 + 5 * math.sin(cy * 0.09) + 3 * math.cos(cy * 0.23))
        if 170 <= cy <= 258:
            edge_x = max(edge_x, 98)
        dr.line([(0, cy), (edge_x, cy)], fill=cliff_mid)
        if (cy + int(3 * math.sin(cy * 0.15))) % 14 < 3:
            dr.line([(0, cy), (edge_x - 3, cy)], fill=cliff_dark)
        elif (cy + 5) % 19 < 2:
            dr.line([(4, cy), (edge_x - 6, cy)], fill=cliff_light)
        dr.point((edge_x, cy), fill=(24, 20, 32, 255))
        dr.point((edge_x - 1, cy), fill=cliff_hi)
        dr.point((edge_x - 2, cy), fill=cliff_light)

    # Cliff Top Cap + Hanging Autumn Vines / Frost Vines
    cap_col = (238, 246, 255, 255) if snow_amt > 0.25 else (136, 154, 68, 255)
    for cx in range(0, 102):
        cy_top = int(112 + 2 * math.sin(cx * 0.18))
        dr.line([(cx, cy_top - 3), (cx, cy_top + 2)], fill=cap_col)
        dr.point((cx, cy_top - 4), fill=(24, 20, 32, 255))
    # Hanging pixel vines along upper cliff (x = 14, 34, 58, 82)
    for vi, vx in enumerate((14, 36, 62, 84)):
        v_len = 16 + (vi % 2) * 10
        sway = int(math.sin(t * 2.5 + vi) * 2)
        v_col = (176, 218, 248, 230) if snow_amt > 0.35 else (218, 86, 46, 240)
        for vy in range(114, 114 + v_len, 3):
            dr.rectangle([vx + sway * (vy - 114) // 16, vy, vx + 2 + sway * (vy - 114) // 16, vy + 2], fill=v_col)

    # Recessed Cliff Crevice Cave (x: 8..94, y: 170..256)
    dr.rounded_rectangle([6, 166, 96, 260], radius=10, fill=(34, 30, 42, 255), outline=(22, 18, 28, 255))
    cave_bg = (20, 26, 46, 255) if snow_amt > 0.35 else (28, 22, 32, 255)
    dr.rounded_rectangle([10, 170, 92, 256], radius=8, fill=cave_bg)
    dr.line([(20, 175), (32, 192), (26, 210)], fill=(14, 12, 20, 255))
    dr.line([(72, 176), (64, 195), (76, 212)], fill=(14, 12, 20, 255))

    if snow_amt > 0.3:
        n_icicles = int(6 + snow_amt * 6)
        for ii in range(n_icicles):
            ix = 14 + ii * 7
            ih = int((5 + (ii % 3) * 4) * snow_amt)
            dr.polygon([(ix - 2, 170), (ix + 2, 170), (ix, 170 + ih)], fill=(190, 232, 255, 240))
            dr.line([(ix, 170), (ix, 170 + ih - 1)], fill=(240, 252, 255, 255))
        dr.rectangle([12, 248, 90, 255], fill=(185, 222, 248, int(220 * snow_amt)))
        # Glowing cyan ice-crystal clusters in corners when t >= 134s ("崖缝冷得像冰窖")
        if t >= 134.0:
            for cx_i, cy_i in ((14, 246), (86, 246), (14, 178), (86, 178)):
                draw_pixel_star(dr, cx_i, cy_i, 3, (130, 225, 255, 240))

    # 6. RIGHT GIANT POPLAR TREE, LANTERN & WARM GOLDEN NEST
    mound_col = (228, 238, 252, 255) if snow_amt > 0.35 else (112, 134, 62, 255)
    dr.ellipse([148, 294, 278, 342], fill=mound_col, outline=(24, 20, 32, 255))

    # Cute Wooden Pixel Lantern Post on the riverbank (x=162, y=274..304) -> glows warmly at night!
    dr.line([(162, 274), (162, 304)], fill=(72, 48, 34, 255), width=3)
    dr.line([(156, 274), (168, 274)], fill=(72, 48, 34, 255), width=2)
    if night_amt > 0.2 or t >= 83.6:
        # Warm glowing lantern halo
        l_rad = 12 + int(2 * math.sin(t * 6.0))
        lan_im = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        l_dr = ImageDraw.Draw(lan_im)
        l_dr.ellipse([158 - l_rad, 280 - l_rad, 158 + l_rad, 280 + l_rad], fill=(255, 196, 78, 70))
        l_dr.ellipse([158 - 6, 280 - 6, 158 + 6, 280 + 6], fill=(255, 224, 118, 150))
        im.alpha_composite(lan_im)
        dr = ImageDraw.Draw(im)
    dr.rectangle([156, 276, 160, 283], fill=(255, 232, 140, 255), outline=(32, 24, 38, 255))

    trunk_dark = (58, 42, 34, 255)
    trunk_mid  = (88, 64, 48, 255)
    trunk_hi   = (118, 88, 66, 255)
    for ty in range(150, 308):
        w_spread = int(max(0, (ty - 250) * 0.22))
        tx0 = 204 - w_spread + int(2 * math.sin(ty * 0.08))
        tx1 = 226 + w_spread + int(2 * math.sin(ty * 0.08))
        dr.line([(tx0, ty), (tx1, ty)], fill=trunk_mid)
        dr.line([(tx0, ty), (tx0 + 4, ty)], fill=trunk_hi)
        dr.line([(tx1 - 4, ty), (tx1, ty)], fill=trunk_dark)
        dr.point((tx0 - 1, ty), fill=(24, 20, 32, 255))
        dr.point((tx1 + 1, ty), fill=(24, 20, 32, 255))

    branches = [
        [(208, 228), (186, 218), (166, 212)],
        [(214, 195), (188, 174), (168, 158)],
        [(220, 188), (242, 168), (258, 148)],
        [(215, 162), (202, 132), (188, 108)],
        [(218, 162), (232, 130), (246, 106)],
    ]
    for br in branches:
        dr.line(br, fill=(24, 20, 32, 255), width=7)
        dr.line(br, fill=trunk_mid, width=5)
        dr.line(br, fill=trunk_hi, width=2)
        if snow_amt > 0.3:
            for p0, p1 in zip(br[:-1], br[1:]):
                dr.line([(p0[0], p0[1]-2), (p1[0], p1[1]-2)], fill=(238, 246, 255, int(250 * snow_amt)), width=2)

    leaf_retention = 1.0 if t < 36.0 else max(0.0, 1.0 - (t - 36.0) / 8.5)
    canopy_blobs = [
        (172, 148, 22), (194, 126, 26), (222, 122, 28), (246, 142, 22),
        (182, 104, 22), (212, 96, 26),  (238, 108, 22), (206, 148, 24),
    ]
    if leaf_retention > 0.05:
        for bi, (bx, by, brad) in enumerate(canopy_blobs):
            r_cur = int(brad * (0.35 + 0.65 * leaf_retention))
            if r_cur < 4:
                continue
            sway_x = int(math.sin(t * 2.5 + bi) * (3.0 if t >= 36.0 else 1.0))
            c_shd = (158, 92, 32, 255) if t > 22.0 else (68, 108, 44, 255)
            c_mid = (224, 152, 46, 255) if t > 22.0 else (106, 154, 58, 255)
            c_hi  = (252, 202, 78, 255) if t > 22.0 else (154, 196, 82, 255)
            dr.ellipse([bx + sway_x - r_cur - 1, by - r_cur - 1, bx + sway_x + r_cur + 1, by + r_cur + 1], fill=(24, 20, 32, 255))
            dr.ellipse([bx + sway_x - r_cur, by - r_cur, bx + sway_x + r_cur, by + r_cur], fill=c_shd)
            dr.ellipse([bx + sway_x - r_cur + 2, by - r_cur + 1, bx + sway_x + r_cur - 2, by + r_cur - 3], fill=c_mid)
            dr.ellipse([bx + sway_x - r_cur + 5, by - r_cur + 3, bx + sway_x + r_cur - 5, by + r_cur - 7], fill=c_hi)
            # Dappled pixel leaf texture sparkles inside canopy
            for d_i in range(4):
                dx = bx + sway_x + int(math.cos(d_i * 1.7 + bi) * (r_cur * 0.5))
                dy = by + int(math.sin(d_i * 1.7 + bi) * (r_cur * 0.5))
                dr.rectangle([dx, dy, dx+2, dy+1], fill=(255, 232, 130, 255))

    # Golden Woven Magpie Nest + Warm Hearth Shield
    nest_prog = 0.35 if t < 45.2 else (min(1.0, 0.35 + 0.65 * (t - 45.2) / 13.0) if t < 58.6 else 1.0)
    nx_c, ny_c = 206, 226
    nw = int(26 + 14 * nest_prog)
    nh = int(10 + 8 * nest_prog)

    if t >= 83.6 and t < 160.0:
        aura_pulse = int(4 + 3 * math.sin(t * 4.5))
        aura_im = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        a_dr = ImageDraw.Draw(aura_im)
        for ar, a_al in ((nw + 16 + aura_pulse, 36), (nw + 10 + aura_pulse, 72), (nw + 4, 115)):
            a_dr.ellipse([nx_c - ar, ny_c - ar // 2 - 10, nx_c + ar, ny_c + ar // 2 + 4], fill=(255, 196, 78, a_al))
        # Orbiting golden warmth stars & hearts around the warm nest
        for oi in range(6):
            o_ang = t * 2.2 + oi * (math.pi / 3.0)
            ox = nx_c + int(math.cos(o_ang) * (nw + 10))
            oy = ny_c - 6 + int(math.sin(o_ang) * 14)
            if oi % 2 == 0:
                draw_pixel_star(a_dr, ox, oy, 2, (255, 225, 100, 230))
            else:
                draw_pixel_heart(a_dr, ox, oy, (255, 128, 138, 220))
        im.alpha_composite(aura_im)
        dr = ImageDraw.Draw(im)

    dr.ellipse([nx_c - nw - 1, ny_c - nh - 1, nx_c + nw + 1, ny_c + nh + 1], fill=(24, 20, 32, 255))
    dr.ellipse([nx_c - nw, ny_c - nh, nx_c + nw, ny_c + nh], fill=(156, 104, 42, 255))
    dr.ellipse([nx_c - nw + 2, ny_c - nh + 2, nx_c + nw - 2, ny_c + nh - 2], fill=(208, 152, 64, 255))
    for ti in range(-nw + 5, nw - 4, 5):
        dr.line([(nx_c + ti - 3, ny_c - nh + 4), (nx_c + ti + 3, ny_c + nh - 4)], fill=(244, 198, 96, 255))
        dr.line([(nx_c + ti + 3, ny_c - nh + 4), (nx_c + ti - 3, ny_c + nh - 4)], fill=(128, 82, 30, 255))
    dr.ellipse([nx_c - nw + 6, ny_c - nh + 2, nx_c + nw - 6, ny_c - 1], fill=(92, 56, 24, 255))

    # 7. FOREGROUND SWAYING PIXEL REEDS / CATTAILS & STEPPING STONES (y: 396..438)
    for r_side, rx_base in ((-1, 14), (1, 228)):
        for ri in range(6):
            rx = rx_base + ri * 6
            ry_bot = 424 + (ri % 2) * 4
            ry_top = ry_bot - (20 + (ri % 3) * 5)
            sway = int(math.sin(t * 3.2 + ri * 0.8) * (4 if t >= 83.6 else 2))
            stem_col = (190, 212, 236, 255) if snow_amt > 0.5 else (168, 148, 68, 255)
            dr.line([(rx, ry_bot), (rx + sway, ry_top)], fill=stem_col, width=1)
            # Cattail head (蒲棒)
            head_col = (238, 246, 255, 255) if snow_amt > 0.5 else (112, 68, 36, 255)
            dr.rectangle([rx + sway - 1, ry_top + 2, rx + sway + 1, ry_top + 7], fill=head_col)

    # 8. PIXEL CHARACTERS WITH 4-FRAME LIP-SYNC & MUSICAL NOTE FOUNTAIN
    sq_mouth = get_mouth_state(t, "squirrel")
    sq_bob = -1 if sq_mouth in (1, 2, 3) and int(t * 12) % 2 == 0 else 0
    sq_shiver = 0
    if t < 58.6:
        sq_pose = "squirrel_idle"
    elif t < 83.6:
        sq_pose = "squirrel_lazy"
    elif t < 109.5:
        sq_pose = "squirrel_cold"
        sq_shiver = 1 if int(t * 20) % 2 == 0 else -1
    elif t < 134.4:
        sq_pose = "squirrel_lazy"
    elif t < 160.6:
        sq_pose = "squirrel_cold"
        sq_shiver = 2 if int(t * 25) % 2 == 0 else -2
    else:
        sq_pose = "squirrel_cold"
        sq_mouth = 0

    sq_im = SPRITES[sq_pose][sq_mouth]
    if t >= 160.6:
        r, g, b, a = sq_im.split()
        r = r.point(lambda v: int(v * 0.55 + 70))
        g = g.point(lambda v: int(v * 0.65 + 80))
        b = b.point(lambda v: min(255, int(v * 0.85 + 100)))
        sq_im = Image.merge("RGBA", (r, g, b, a))

    sq_x = 10 + sq_shiver
    sq_y = 171 + sq_bob
    im.paste(sq_im, (sq_x, sq_y), sq_im)

    if t >= 160.6:
        dr.ellipse([14, 236, 90, 256], fill=(228, 240, 255, 235))
        dr.ellipse([22, 240, 82, 255], fill=(245, 250, 255, 255))

    mg_mouth = get_mouth_state(t, "magpie")
    mg_bob = -1 if mg_mouth in (1, 2, 3) and int(t * 12) % 2 == 0 else 0

    if 29.0 <= t < 34.5:
        u_fly = (t - 29.0) / 5.5
        mg_pose = "magpie_fly"
        mg_x = int(lerp(215, 148, math.sin(u_fly * math.pi)))
        mg_y = int(lerp(158, 136, math.sin(u_fly * math.pi)) + 4 * math.sin(t * 10))
        mg_frame = int(t * 10) % 4
    elif 45.2 <= t < 58.6:
        cycle = (t - 45.2) % 4.4
        if cycle < 2.6:
            mg_pose = "magpie_fly"
            u_f = cycle / 2.6
            mg_x = int(lerp(118, 172, 0.5 - 0.5 * math.cos(u_f * math.pi * 2)))
            mg_y = int(132 + 12 * math.sin(u_f * math.pi * 2))
            mg_frame = int(t * 12) % 4
        else:
            mg_pose = "magpie_talk"
            mg_x, mg_y = 168, 156 + mg_bob
            mg_frame = mg_mouth
    elif 116.5 <= t < 124.2:
        mg_pose = "magpie_talk"
        mg_x, mg_y = 116, 152 + mg_bob
        mg_frame = mg_mouth
    else:
        mg_pose = "magpie_talk"
        mg_x, mg_y = 168, 156 + mg_bob
        mg_frame = mg_mouth

    mg_im = SPRITES[mg_pose][mg_frame]
    im.paste(mg_im, (mg_x, mg_y), mg_im)

    # Musical Note & Star Fountain whenever Magpie or Squirrel sings!
    if mg_mouth > 0 or sq_mouth > 0:
        sp_x = (mg_x + 8) if mg_mouth > 0 else (sq_x + 68)
        sp_y = (mg_y + 12) if mg_mouth > 0 else (sq_y + 36)
        n_col = (140, 232, 255, 240) if mg_mouth > 0 else (255, 214, 102, 240)
        for ni in range(3):
            np_u = ((t * 1.4 + ni * 0.33) % 1.0)
            nx_n = sp_x + int((14 if sq_mouth > 0 else -14) * np_u + 4 * math.sin(t * 6 + ni))
            ny_n = sp_y - int(np_u * 28)
            draw_pixel_note(dr, nx_n, ny_n, n_col)

    # Nest-building twig & pixel progress gauge (45.2..58.6s)
    if 45.2 <= t < 58.6:
        dr.line([(mg_x + 4, mg_y + 16), (mg_x + 20, mg_y + 12)], fill=(248, 204, 82, 255), width=2)
        for sp_i in range(6):
            ang = t * 4.5 + sp_i * 1.05
            spx = nx_c + int(math.cos(ang) * 26)
            spy = ny_c - 10 + int(math.sin(ang) * 14)
            draw_pixel_star(dr, spx, spy, 2, (255, 224, 96, 255))
        # Cute pixel nest progress bar under the nest (x: 176..236, y: 244..250)
        dr.rectangle([175, 243, 237, 251], fill=(24, 20, 32, 230), outline=(248, 204, 88, 255))
        bar_w = int(58 * nest_prog)
        dr.rectangle([177, 245, 177 + bar_w, 249], fill=(116, 232, 112, 255))

    # 9. WEATHER & SEASONAL PARTICLE SPECTACLES
    # (A) Autumn Leaf Vortex (t < 46s)
    if t < 46.0:
        n_leaves = 48 if t >= 36.0 else 16
        wind_vx = 44.0 if t >= 36.0 else 14.0
        for li in range(n_leaves):
            seed_x = hash2(li, 101) * LW
            seed_y = hash2(li, 202) * LH
            lx = int((seed_x - t * wind_vx + 12 * math.sin(t * 3.5 + li)) % LW)
            ly = int((seed_y + t * (24.0 + (li % 5) * 4.5)) % 425)
            l_col = (248, 176, 52, 255) if li % 3 == 0 else ((224, 88, 42, 255) if li % 3 == 1 else (245, 212, 84, 255))
            dr.rectangle([lx, ly, lx + 3, ly + 2], fill=l_col)
            dr.point((lx + 1, ly - 1), fill=(255, 232, 128, 255))

    # (B) Golden Sun-Motes & Butterfly (45.2..83.2s and 109.5..134.0s)
    if (45.2 <= t < 83.2) or (109.5 <= t < 134.0):
        for mi in range(24):
            mx = int((hash2(mi, 303) * LW + t * 6.0 + 6 * math.sin(t * 2 + mi)) % LW)
            my = int((hash2(mi, 404) * 300 + 20 - t * 8.0) % 300) + 15
            if (int(t * 4) + mi) % 3 != 0:
                draw_pixel_star(dr, mx, my, 2 if mi % 6 == 0 else 1, (255, 236, 140, 230))
        if 58.6 <= t < 65.0:
            bx = int(114 + 20 * math.sin(t * 3.5))
            by = int(192 + 12 * math.cos(t * 5.0))
            wing_w = 4 if int(t * 15) % 2 == 0 else 2
            dr.rectangle([bx - wing_w, by - 3, bx + wing_w, by + 3], fill=(255, 172, 68, 255))
            dr.rectangle([bx - wing_w + 1, by - 2, bx + wing_w - 1, by + 2], fill=(255, 228, 118, 255))
            dr.line([(bx, by - 4), (bx, by + 4)], fill=(32, 24, 42, 255))

    # (C) Lazy Sleep Zzz (61..83.2s and 124..134s)
    if (61.0 <= t < 83.2) or (124.0 <= t < 134.0):
        for zi in range(3):
            prog = ((t * 0.7 + zi * 0.33) % 1.0)
            zx = int(76 + prog * 24 + 3 * math.sin(t * 4 + zi))
            zy = int(172 - prog * 36)
            z_al = int((1.0 - prog) * 255)
            draw_pixel_text(dr, zx, zy, "Z", FONT_12, fill=(255, 236, 130, z_al), outline=(24, 20, 32, z_al))

    # (D) Winter Cold Wind Ribbons & Shiver Sparks (83.6..101.2s and 134.4..155.5s)
    if (83.6 <= t < 101.2) or (134.4 <= t < 155.5):
        is_blizzard = (t >= 134.4)
        n_streaks = 28 if is_blizzard else 16
        for wi in range(n_streaks):
            wx = int((hash2(wi, 505) * (LW + 60) - t * (150 if is_blizzard else 90)) % (LW + 60)) - 30
            wy = int(hash2(wi, 606) * 390) + 20
            wlen = 28 if is_blizzard else 18
            w_col = (210, 238, 255, 200) if is_blizzard else (168, 214, 248, 165)
            dr.line([(wx, wy), (wx + wlen, wy + (3 if is_blizzard else 1))], fill=w_col)
        for si in range(5):
            sx = 12 + si * 18 + (2 if int(t * 18) % 2 == 0 else -2)
            sy = 162 - (si % 2) * 5
            dr.line([(sx, sy), (sx + 6, sy - 3)], fill=(160, 228, 255, 240))

    # (E) Multi-Layer Parallax Snowfall (t >= 84.0s)
    if t >= 84.0:
        if 134.4 <= t < 156.0:
            n_snow, vx_snow, vy_snow = 105, -58.0, 72.0
        elif 109.5 <= t < 134.4:
            n_snow, vx_snow, vy_snow = 12, -6.0, 16.0
        else:
            n_snow, vx_snow, vy_snow = 44, -14.0, 28.0
        for fi in range(n_snow):
            depth = 0.5 + 0.5 * (fi % 3) / 2.0
            fx = int((hash2(fi, 707) * LW + t * vx_snow * depth + 6 * math.sin(t * 2.5 + fi)) % LW)
            fy = int((hash2(fi, 808) * 435 + t * vy_snow * depth) % 435)
            if depth > 0.8:
                draw_pixel_star(dr, fx, fy, 1, (220, 238, 255, 245), (255, 255, 255, 255))
            else:
                dr.point((fx, fy), fill=(215, 232, 250, 210))

    # (F) Act 6 Dawn Calling Sound-Rings & Ascending Starlight Ribbon (t >= 160.6s)
    if 160.6 <= t < 167.5:
        for ri in range(3):
            rp = ((t * 0.85 + ri * 0.33) % 1.0)
            rad = int(10 + rp * 60)
            r_al = int((1.0 - rp) * 225)
            dr.arc([mg_x - rad, mg_y + 14 - rad, mg_x + rad, mg_y + 14 + rad], start=135, end=225, fill=(255, 232, 132, r_al), width=1)
    if t >= 167.0:
        for mi in range(18):
            mp = ((t * 0.25 + mi * 0.055) % 1.0)
            mx = int(48 + math.sin(t * 2.0 + mi * 1.7) * 26)
            my = int(235 - mp * 155)
            m_al = int(math.sin(mp * math.pi) * 240)
            draw_pixel_star(dr, mx, my, 2 if mi % 4 == 0 else 1, (190, 232, 255, m_al), (255, 250, 224, m_al))

    # 10. NON-OVERLAPPING PIXEL SPEECH BUBBLES
    for s, e, r, txt, bub in CUES:
        if s <= t <= e and bub:
            u_in = ease_out_back(min(1.0, (t - s) / 0.25))
            if u_in > 0.1:
                if r == "magpie" or "邻居" in bub or "筑窝" in bub or "你在哪" in bub:
                    draw_pixel_bubble(dr, 198, int(118 - (1.0 - u_in) * 8), bub, (92, 184, 232, 255), tail_dir="down_right")
                else:
                    draw_pixel_bubble(dr, 68, int(128 - (1.0 - u_in) * 8), bub, (242, 168, 72, 255), tail_dir="down_left")
            break

    # 11. OPENING TITLE SCROLL BANNER + GOLDEN FIREWORKS (ONLY ONCE during t = 0.8s .. 6.2s)
    if 0.8 <= t <= 6.2:
        u_title = min(1.0, (t - 0.8) / 0.6) if t < 5.4 else max(0.0, (6.2 - t) / 0.8)
        ty_off = int((1.0 - ease_out_back(u_title)) * -24)
        bx0, by0, bx1, by1 = 38, 22 + ty_off, 232, 92 + ty_off
        dr.rectangle([bx0 + 3, by0 + 3, bx1 + 3, by1 + 3], fill=(18, 14, 26, int(190 * u_title)))
        dr.rectangle([bx0, by0, bx1, by1], fill=(42, 28, 24, int(255 * u_title)), outline=(248, 204, 92, int(255 * u_title)))
        dr.rectangle([bx0 + 3, by0 + 3, bx1 - 3, by1 - 3], fill=(248, 238, 214, int(255 * u_title)), outline=(186, 68, 52, int(255 * u_title)))
        dr.rectangle([bx0 - 4, by0 - 3, bx0 + 2, by1 + 3], fill=(138, 76, 36, int(255 * u_title)), outline=(24, 20, 32, int(255 * u_title)))
        dr.rectangle([bx1 - 2, by0 - 3, bx1 + 4, by1 + 3], fill=(138, 76, 36, int(255 * u_title)), outline=(24, 20, 32, int(255 * u_title)))
        draw_pixel_text(dr, 122, by0 + 12, "寒 号 鸟", FONT_24, fill=(42, 24, 22, int(255 * u_title)), outline=None, shadow=(218, 178, 110, int(255 * u_title)))
        dr.rectangle([182, by0 + 13, 218, by0 + 31], fill=(198, 48, 42, int(255 * u_title)), outline=(24, 20, 32, int(255 * u_title)))
        draw_pixel_text(dr, 200, by0 + 16, "寓言", FONT_12, fill=(255, 246, 230, int(255 * u_title)), outline=None)
        draw_pixel_text(dr, 135, by0 + 46, "民间经典音乐剧", FONT_12, fill=(112, 68, 46, int(255 * u_title)), outline=None)
        for si in range(16):
            ang = si * (math.pi / 8.0) + t * 1.6
            sx = 135 + int(math.cos(ang) * (108 + 6 * math.sin(t * 4 + si)))
            sy = 56 + ty_off + int(math.sin(ang) * 44)
            draw_pixel_star(dr, sx, sy, 2, (255, 224, 96, int(255 * u_title)))

    # 12. CLEAN BOTTOM LYRICS (ONLY when a vocal cue is active! Zero meta-labels, hidden in interludes!)
    for s, e, r, txt, bub in CUES:
        if s <= t <= e:
            alpha = min(1.0, (t - s) / 0.15, (e - t) / 0.15)
            if alpha > 0.05:
                al_i = int(alpha * 255)
                bbox = dr.textbbox((0, 0), txt, font=FONT_12)
                tw = bbox[2] - bbox[0]
                pad_x = 8
                bx0 = max(4, 135 - tw // 2 - pad_x)
                bx1 = min(LW - 4, 135 + tw // 2 + pad_x)
                dr.rectangle([bx0, 441, bx1, 463], fill=(18, 16, 28, int(alpha * 170)), outline=(248, 212, 118, int(alpha * 165)))
                t_col = (255, 248, 230, al_i) if r == "narr" else ((172, 236, 255, al_i) if r == "magpie" else (255, 220, 138, al_i))
                draw_pixel_text(dr, 135, 446, txt, FONT_12, fill=t_col, outline=(18, 14, 24, al_i))
            break

    return im.convert("RGB")

if __name__ == "__main__":
    test_times = [
        (3.0,   "/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/intermediate/smoke_s1.png"),
        (32.0,  "/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/intermediate/smoke_s2.png"),
        (54.0,  "/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/intermediate/smoke_s3.png"),
        (96.0,  "/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/intermediate/smoke_s4.png"),
        (105.0, "/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/intermediate/smoke_s5.png"),
        (149.0, "/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/intermediate/smoke_s6.png"),
    ]
    for t_val, out_path in test_times:
        im_log = render_frame_logical(t_val)
        im_hd = im_log.resize((PW, PH), Image.Resampling.NEAREST)
        buf = io.BytesIO()
        im_hd.save(buf, format="PNG")
        open(out_path, "wb").write(buf.getvalue())
        print(f"Rendered upgraded smoke frame t={t_val}s -> {out_path}")
