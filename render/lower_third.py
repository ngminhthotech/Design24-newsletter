"""Băng chữ (lower third) bật lên lần lượt, kiểu popup bùng nổ, đè lên video avatar AI.

Avatar AI (Topview) vẽ lại chữ trong ảnh nên chữ bị méo (tên thành chữ vô nghĩa). Cách sửa:
che vùng băng chữ bằng bản làm mờ của ảnh gốc ngay từ khung đầu, rồi cho từng mảng chữ cắt từ
ảnh gốc (chữ sắc nét) bật lên lần lượt: tên, khung "Quá trình công tác", từng dòng, khung
"Tham gia giảng dạy tại", từng logo. Mỗi lần bật: phóng to vượt rồi nảy về, lóe sáng, vòng sóng và tia lửa.

  python3 render/lower_third.py <ảnh gốc.png> <avatar.mp4> <ra.mp4> [--layout layout.json]

Bố cục (toạ độ trên ảnh gốc) mặc định là bộ ảnh "Nguyen-Hoai-Anh_20-trang-phuc" (941x1672).
"""

import argparse
import json
import math
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

FPS = 25
POP = 0.5  # giây cho một lần bật

LAYOUT = {
    "cover_top": 1066,
    "name": [22, 1076, 654, 1164],
    "box1": [18, 1168, 924, 1374], "box1_text": [305, 1180, 918, 1362],
    "lines": [[312, 1186, 918, 1213], [312, 1212, 918, 1239], [312, 1239, 918, 1266],
              [312, 1266, 918, 1293], [312, 1292, 918, 1319], [312, 1318, 918, 1346]],
    "box2": [18, 1380, 924, 1624], "box2_text": [305, 1390, 918, 1614],
    "logo_cols": [392, 502, 603, 706, 818], "logo_rows": [1430, 1505, 1573], "logo_size": [108, 74],
}


def ease_elastic(p):
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return 2 ** (-9 * p) * math.sin((p * 10 - 0.75) * (2 * math.pi) / 3.2) + 1


def feather(img, r=6):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rectangle([r, r, img.width - r, img.height - r], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(r / 2))
    out = img.copy()
    out.putalpha(m)
    return out


def blur_inside(img, box, r=22):
    """Xoá chữ trong vùng box (toạ độ của img) bằng bản làm mờ, để khung bật lên trước, chữ bật sau."""
    x0, y0, x1, y1 = box
    region = img.crop(box).filter(ImageFilter.GaussianBlur(r))
    out = img.copy()
    out.paste(region, (x0, y0), feather(region, 10).split()[3])
    return out


def build(src, size, lay):
    W, H = size
    sx, sy = W / src.width, H / src.height
    big = src.resize((W, H), Image.LANCZOS).convert("RGBA")

    def bx(b):
        return [round(b[0] * sx), round(b[1] * sy), round(b[2] * sx), round(b[3] * sy)]

    top = round(lay["cover_top"] * sy)
    cover = big.crop((0, top, W, H)).filter(ImageFilter.GaussianBlur(28))
    cover = ImageEnhance.Brightness(cover).enhance(0.8)
    m = Image.new("L", cover.size, 255)
    d = ImageDraw.Draw(m)
    for i in range(40):
        d.line([(0, i), (W, i)], fill=round(255 * i / 40))
    cover.putalpha(m)

    items = []  # (thời điểm, ảnh, (x, y))
    glows = []  # (thời điểm, khung toạ độ video) viền phát sáng

    def add(t, box, img=None, fe=4):
        b = bx(box)
        piece = img if img is not None else big.crop(b)
        items.append((t, feather(piece, fe), (b[0], b[1])))

    t = 0.3
    add(t, lay["name"])
    glows.append((t, bx(lay["name"])))
    b1, b1t = bx(lay["box1"]), lay["box1_text"]
    frame1 = blur_inside(big.crop(b1), [round(b1t[0] * sx) - b1[0], round(b1t[1] * sy) - b1[1],
                                         round(b1t[2] * sx) - b1[0], round(b1t[3] * sy) - b1[1]])
    t += 0.7
    add(t, lay["box1"], frame1)
    glows.append((t, b1))
    t += 0.5
    for ln in lay["lines"]:
        add(t, ln, fe=3)
        t += 0.4
    b2, b2t = bx(lay["box2"]), lay["box2_text"]
    frame2 = blur_inside(big.crop(b2), [round(b2t[0] * sx) - b2[0], round(b2t[1] * sy) - b2[1],
                                         round(b2t[2] * sx) - b2[0], round(b2t[3] * sy) - b2[1]])
    t += 0.2
    add(t, lay["box2"], frame2)
    glows.append((t, b2))
    t += 0.5
    lw, lh = lay["logo_size"]
    for cy in lay["logo_rows"]:
        for cx in lay["logo_cols"]:
            add(t, [cx - lw // 2, cy - lh // 2, cx + lw // 2, cy + lh // 2], fe=8)
            t += 0.16
    return cover, top, items, glows, t + POP


def sparks(seed, n=12):
    rnd = random.Random(seed)
    return [(rnd.uniform(0, 2 * math.pi), rnd.uniform(0.6, 1.3), rnd.uniform(3, 7)) for _ in range(n)]


GLOW = (120, 220, 255)


def glow_layer(W, H, box, strength):
    """Viền neon quanh khung: lớp mờ rộng + lớp sáng mảnh."""
    x0, y0, x1, y1 = box
    pad = 40
    w, h = x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for width, blur, a in ((24, 22, 1.0), (10, 8, 1.0), (4, 2, 1.0)):
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([pad, pad, w - pad, h - pad], radius=22, outline=255, width=width)
        m = m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, round(v * a * strength)))
        out.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (w, h), GLOW).split(), m)))
    core = Image.new("L", (w, h), 0)
    ImageDraw.Draw(core).rounded_rectangle([pad, pad, w - pad, h - pad], radius=22, outline=255, width=2)
    core = core.point(lambda v: round(v * min(1.0, strength)))
    out.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (w, h), (235, 250, 255)).split(), core)))
    return out, (x0 - pad, y0 - pad)


def sweep(W, H, box, p):
    """Vệt sáng chạy dọc viền trên khung sau khi bật."""
    x0, y0, x1, y1 = box
    cx = x0 + (x1 - x0) * p
    out = Image.new("RGBA", (220, 60), (0, 0, 0, 0))
    ImageDraw.Draw(out).ellipse([0, 22, 220, 38], fill=(255, 255, 255, 230))
    return out.filter(ImageFilter.GaussianBlur(8)), (round(cx - 110), y0 - 30)


def frame(t, W, H, cover, top, items, glows=()):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(cover, (0, top))
    fx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fx)
    for k, (t0, img, (x, y)) in enumerate(items):
        p = (t - t0) / POP
        if p <= 0:
            continue
        s = ease_elastic(min(p, 1.0))
        a = min(1.0, p * 4)
        piece = img
        if p < 0.5:  # lóe sáng lúc bật
            piece = ImageEnhance.Brightness(img).enhance(1 + 0.9 * (1 - p / 0.5))
        if abs(s - 1) > 0.004:
            w, h = max(1, round(img.width * s)), max(1, round(img.height * s))
            piece = piece.resize((w, h), Image.BILINEAR)
        if a < 1:
            al = piece.split()[3].point(lambda v: round(v * a))
            piece.putalpha(al)
        cx, cy = x + img.width / 2, y + img.height / 2
        canvas.alpha_composite(piece, (round(cx - piece.width / 2), round(cy - piece.height / 2)))
        if p < 1:  # vòng sóng và tia lửa
            R = max(img.width, img.height) * (0.35 + 0.5 * p)
            al = round(220 * (1 - p))
            ry = R * min(1.0, img.height / img.width * 2.2 + 0.25)
            d.ellipse([cx - R, cy - ry, cx + R, cy + ry], outline=(170, 230, 255, al), width=max(2, round(6 * (1 - p))))
            for ang, sp, r in sparks(k):
                dist = R * sp * (0.6 + 0.6 * p)
                px, py = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist * 0.7
                rr = r * (1 - p) + 1
                d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(255, 245, 200, al))
    for k, (t0, box) in enumerate(glows):
        p = t - t0
        if p <= 0:
            continue
        # bùng sáng mạnh lúc bật, sau đó nhịp thở nhẹ
        strength = 0.85 + 0.3 * math.sin(2 * math.pi * (t - t0) / 1.6 + k) + max(0.0, 1.2 * (1 - p / 0.6))
        g, pos = glow_layer(W, H, box, strength)
        canvas.alpha_composite(g, pos)
        q = (p % 3.2) / 0.9  # vệt sáng chạy qua mỗi 3,2 giây
        if q < 1:
            sw, spos = sweep(W, H, box, q)
            canvas.alpha_composite(sw, (max(0, min(W - sw.width, spos[0])), max(0, spos[1])))
    canvas.alpha_composite(fx)
    return canvas


def ting_track(times, dur, path, sr=48000):
    """Tiếng "ting" (chuông kim loại nhỏ) ở mỗi lần bật, cao dần theo thứ tự."""
    import wave
    import numpy as np
    out = np.zeros(int(dur * sr) + sr)
    for i, t in enumerate(times):
        f0 = 1568 * 2 ** ((i % 8) / 12 * 2)  # G6 lên dần
        n = int(0.9 * sr)
        x = np.arange(n) / sr
        env = np.exp(-x * 7) * np.minimum(1, x * 800)
        tone = (np.sin(2 * np.pi * f0 * x) + 0.45 * np.sin(2 * np.pi * f0 * 2.76 * x) * np.exp(-x * 12)
                + 0.25 * np.sin(2 * np.pi * f0 * 5.4 * x) * np.exp(-x * 20)) * env
        s0 = int(t * sr)
        out[s0:s0 + n] += tone * (0.32 if i < 9 else 0.2)
    out = np.clip(out, -1, 1)
    pcm = (out * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("avatar")
    ap.add_argument("out")
    ap.add_argument("--layout")
    a = ap.parse_args()
    lay = json.loads(Path(a.layout).read_text()) if a.layout else LAYOUT
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", a.avatar], capture_output=True, text=True, check=True).stdout.strip()
    W, H = map(int, probe.split(",")[:2])
    src = Image.open(a.image).convert("RGB")
    cover, top, items, glows, end = build(src, (W, H), lay)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.avatar],
                               capture_output=True, text=True, check=True).stdout)
    tmp = Path(tempfile.mkdtemp())
    n = math.ceil(dur * FPS) + 1
    for i in range(n):  # chỉ vẽ phần dưới (băng chữ) để nhanh
        frame(i / FPS, W, H, cover, top, items, glows).crop((0, top - 60, W, H)).save(tmp / f"{i:04d}.png", compress_level=1)
    ting_track([it[0] for it in items], dur, tmp / "ting.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.avatar, "-framerate", str(FPS), "-i", str(tmp / "%04d.png"),
                    "-i", str(tmp / "ting.wav"),
                    "-filter_complex", f"[0:v]fps={FPS}[b];[b][1:v]overlay=0:{top - 60}:eof_action=repeat:format=auto,format=yuv420p[v];"
                    "[0:a]aresample=48000[va];[2:a]volume=0.55[ta];[va][ta]amix=inputs=2:duration=first:normalize=0[a]",
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", a.out], check=True)
    shutil.rmtree(tmp)
    print(a.out)


if __name__ == "__main__":
    main()
