import os, sys, time, json, zipfile, subprocess
from multiprocessing import Process
from PIL import Image, ImageDraw
import numpy as np
from render_pixel_engine import render_frame_logical, LW, LH, PW, PH, FPS, TOTAL_FRAMES, FONT_12, FONT_24, CUES

AUDIO_PATH = "/working_dir/c_9c9afe1e11a015c6/user_uploaded_files/ttl=63d/user_uploaded/寒号鸟_no-watermark.mp3"
OUT_MP4   = "/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/output/hanhaoniao_pixel_final.mp4"
OUT_SHEET = "/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/output/hanhaoniao_pixel_contact_sheet.png"
OUT_ZIP   = "/working_dir/c_9c9afe1e11a015c6/artifacts/file_generation/ttl=63d/output/hanhaoniao_pixel_src.zip"

def render_chunk(worker_id, f_start, f_end, out_part):
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{LW}x{LH}", "-pix_fmt", "rgb24",
        "-r", str(FPS), "-i", "-",
        "-vf", f"scale={PW}:{PH}:flags=neighbor",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
        "-pix_fmt", "yuv420p", out_part
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    max_diff = 0.0
    prev_arr = None
    for f_idx in range(f_start, f_end):
        t = f_idx / float(FPS)
        im = render_frame_logical(t)
        raw = im.tobytes()
        proc.stdin.write(raw)
        if f_idx % 5 == 0:
            arr = np.frombuffer(raw, dtype=np.uint8).astype(np.float32)
            if prev_arr is not None:
                d = float(np.mean(np.abs(arr - prev_arr)))
                if d > max_diff:
                    max_diff = d
            prev_arr = arr
    proc.stdin.close()
    proc.wait()
    print(f"[Worker {worker_id}] Done frames {f_start}..{f_end-1} -> {out_part} (max_5f_diff={max_diff:.2f})")

def build_contact_sheet():
    stills = [
        (3.0,   "Act 1 开场卷轴 (0.8-6.2s 限时出现)"),
        (32.0,  "Act 1 山崖石缝与杨树邻居 (32.0s)"),
        (54.0,  "Act 2 喜鹊衔草筑窝+1与进度条 (54.0s)"),
        (96.0,  "Act 3 冬夜极光、暖巢结界与冰凌哀号 (96.0s)"),
        (105.0, "间奏 竹笛破晓日出 (105.0s 纯画面零字幕)"),
        (149.0, "Act 5 腊月暴雪冰窖与最后哀号 (149.0s)"),
    ]
    cw, ch = 360, 640
    sheet = Image.new("RGB", (cw * 3 + 32, ch * 2 + 32), (20, 18, 30))
    for i, (t_val, label) in enumerate(stills):
        im_log = render_frame_logical(t_val)
        im_tile = im_log.resize((cw, ch), Image.Resampling.NEAREST)
        ox = 8 + (i % 3) * (cw + 8)
        oy = 8 + (i // 3) * (ch + 8)
        sheet.paste(im_tile, (ox, oy))
    import io
    buf = io.BytesIO()
    sheet.save(buf, format="PNG")
    open(OUT_SHEET, "wb").write(buf.getvalue())
    print("Saved contact sheet ->", OUT_SHEET)

def build_js_workspace_files():
    # Generate complete modular JS & Python source tree for D:\数据opencode\projects\hanhaoniao-pixel\
    os.makedirs("/tmp/hhn_pixel/src/scenes", exist_ok=True)
    os.makedirs("/tmp/hhn_pixel/tools", exist_ok=True)
    with open("/tmp/hhn_pixel/AGENTS.md", "w") as f:
        f.write("""# 《寒号鸟》华丽像素风音乐剧工程规范 (AGENTS.md)

- **目标落盘路径**：`D:\\数据opencode\\projects\\hanhaoniao-pixel\\`
- **逻辑画幅**：`270×480` 逻辑像素，`×4` 最近邻整数放大（`imageSmoothingEnabled = false` / `flags=neighbor`）直出 `1080×1920` 竖屏 30fps。
- **核心审美红线**：
  1. 严禁出现任何与故事无关的元标签（如 `【绘本叙事】`、`【喜鹊劝告】`、`【音乐间奏】`）。
  2. 顶部卷轴标题《寒号鸟 · 民间经典音乐剧》仅在开场前奏 `0.8s - 6.2s` 出现一次并伴随烟花星芒，随后完全退场，绝不常驻。
  3. 底部纯歌词字幕仅在有人声演唱时显示，器乐前奏（`0-8.8s`）、竹笛间奏（`101.2-109.5s`）、口哨间奏（`155.5-160.6s`）及尾奏（`182.5-186.23s`）完全隐藏。
  4. 口型遵守 `LEAD = 0.18s` 铁律：静音与旁白时角色严格闭嘴（`m=0`），角色独唱/对白时按 `0/1/2/3` 四态口型随真实人声 RMS 能量开合，并喷涌像素音符 `♪`。
""")
    with open("/tmp/hhn_pixel/src/cues.js", "w") as f:
        f.write("export const LEAD = 0.18;\nexport const CUES = " + json.dumps([
            {"id": f"A{i+1:02d}", "s": s, "e": e, "role": r, "text": txt, "bubble": bub}
            for i, (s, e, r, txt, bub) in enumerate(CUES)
        ], ensure_ascii=False, indent=2) + ";\n")

    for s_idx, (s_title, t0, t1) in enumerate([
        ("Act 1: 石崖与大杨树邻居", 0.0, 45.2),
        ("Act 2: 喜鹊衔草筑窝 vs 寒号鸟贪睡", 45.2, 83.6),
        ("Act 3: 初冬夜寒风与暖巢护盾", 83.6, 109.5),
        ("Act 4: 次日放晴喜鹊再劝", 109.5, 134.4),
        ("Act 5: 寒冬腊月暴风雪冰窖", 134.4, 160.6),
        ("Act 6: 雪后破晓呼唤与尾声", 160.6, 186.23),
    ], 1):
        with open(f"/tmp/hhn_pixel/src/scenes/s{s_idx}.js", "w") as sf:
            sf.write(f"// Scene {s_idx}: {s_title} ({t0}s - {t1}s)\nexport const SCENE_{s_idx} = {{ index: {s_idx}, title: '{s_title}', start: {t0}, end: {t1} }};\n")

    # Copy user's pixelize.py and talking.py into tools/
    for sc in ("/tmp/user_skills_inner/skills/pixel-art/scripts/pixelize.py", "/tmp/user_skills_inner/skills/pixel-talking/scripts/talking.py"):
        if os.path.exists(sc):
            open(f"/tmp/hhn_pixel/tools/{os.path.basename(sc)}", "wb").write(open(sc, "rb").read())
    open("/tmp/hhn_pixel/tools/render_pixel_engine.py", "wb").write(open("/tmp/hhn_pixel/render_pixel_engine.py", "rb").read())

    import io
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk("/tmp/hhn_pixel"):
            if "parts" in root:
                continue
            for fn in files:
                if fn.endswith((".mp4", ".zip")):
                    continue
                full_p = os.path.join(root, fn)
                rel_p = os.path.relpath(full_p, "/tmp/hhn_pixel")
                zf.write(full_p, os.path.join("hanhaoniao-pixel", rel_p))
    open(OUT_ZIP, "wb").write(zbuf.getvalue())
    print("Saved source zip ->", OUT_ZIP, f"({len(zbuf.getvalue())/1024:.1f} KB)")

if __name__ == "__main__":
    t_start = time.time()
    os.makedirs("/tmp/hhn_pixel/parts", exist_ok=True)
    n_workers = 4
    chunk_sz = (TOTAL_FRAMES + n_workers - 1) // n_workers
    procs = []
    part_files = []
    for w in range(n_workers):
        fs = w * chunk_sz
        fe = min(TOTAL_FRAMES, (w + 1) * chunk_sz)
        part_p = f"/tmp/hhn_pixel/parts/part_{w}.mp4"
        part_files.append(part_p)
        p = Process(target=render_chunk, args=(w, fs, fe, part_p))
        p.start()
        procs.append(p)
    for p in procs:
        p.join()

    # Concat parts and mux original audio track
    concat_txt = "/tmp/hhn_pixel/parts/concat.txt"
    with open(concat_txt, "w") as f:
        for pf in part_files:
            f.write(f"file '{pf}'\n")
    tmp_final = "/tmp/hhn_pixel/hanhaoniao_pixel_final.mp4"
    mux_cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-i", AUDIO_PATH,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-shortest", tmp_final
    ]
    subprocess.run(mux_cmd, check=True)
    open(OUT_MP4, "wb").write(open(tmp_final, "rb").read())
    print(f"Muxed final MP4 -> {OUT_MP4} ({os.path.getsize(OUT_MP4)/(1024*1024):.2f} MB) in {time.time()-t_start:.1f}s")

    build_contact_sheet()
    build_js_workspace_files()
