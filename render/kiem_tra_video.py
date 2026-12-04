"""Kiểm tra video đã dựng trước khi xuất / hẹn giờ (người dùng yêu cầu ngày 04/12/2026).

  python3 render/kiem_tra_video.py <video.mp4> [--json <thư mục bài>/video.json] [--no-asr]

Kiểm tra:
1. Âm thanh: độ to tích hợp gần -14 LUFS, đỉnh không vượt -1 dBTP (không rè), không có đoạn im lặng dài bất thường.
2. Lời đọc trong bản trộn cuối: máy nghe lại cả video (Whisper) và so với lời viết, để chắc nhạc nền không lấn giọng
   và không có câu bị đọc sai (cần faster-whisper, bỏ qua bằng --no-asr).
3. Hình: độ sáng trung bình từng giây (không quá tối, không cháy sáng), không có khung đen, không đứng hình lâu.
4. Ảnh lưới khung hình (in đường dẫn) để người làm xem lại bố cục, chữ tràn, ảnh không hợp.
Trả về mã 1 nếu có lỗi cần sửa; cảnh báo nhẹ chỉ in ra.
"""

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True).stderr


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--json", help="video.json để so lời đọc")
    p.add_argument("--no-asr", action="store_true")
    p.add_argument("--main", type=float, help="số giây phần nội dung chính (bỏ avatar, outro) khi so lời đọc")
    a = p.parse_args(argv)
    v = Path(a.video)
    D = dur(v)
    errors, warns = [], []

    # 1. Âm thanh
    log = ff(["-i", str(v), "-af", "ebur128=peak=true", "-f", "null", "-"])
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    tp = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", log)
    TP = max(float(x) for x in tp if x != "-inf") if tp else -99
    print(f"Âm thanh: độ to {I:.1f} LUFS (chuẩn -14), đỉnh {TP:.1f} dBTP")
    if abs(I + 14) > 2:
        errors.append(f"Độ to {I:.1f} LUFS lệch xa chuẩn -14 LUFS")
    if TP > -0.5:
        errors.append(f"Đỉnh âm {TP:.1f} dBTP, có nguy cơ rè, vỡ tiếng")
    sil = re.findall(r"silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)", ff(["-i", str(v), "-af", "silencedetect=noise=-45dB:d=1.5", "-f", "null", "-"]))
    for s, e in sil:
        warns.append(f"Im lặng {float(e) - float(s):.1f} giây từ {float(s):.1f}s")

    # 3. Hình: độ sáng mỗi giây, khung đen, đứng hình
    log = ff(["-i", str(v), "-vf", "fps=1,scale=270:-2,signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"])
    ys = [float(x) for x in re.findall(r"YAVG=([\d.]+)", log)]
    dark = [i for i, y in enumerate(ys) if y < 50]
    bright = [i for i, y in enumerate(ys) if y > 235]
    print(f"Hình: độ sáng trung bình {sum(ys) / max(1, len(ys)):.0f}/255 (thấp nhất {min(ys):.0f}, cao nhất {max(ys):.0f})")
    if dark:
        warns.append(f"Khung tối (độ sáng < 50) ở giây: {dark}")
    if bright:
        warns.append(f"Khung cháy sáng (> 235) ở giây: {bright}")
    if len(dark) > len(ys) * 0.2:
        errors.append("Hơn 1/5 video quá tối")
    blk = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", ff(["-i", str(v), "-vf", "blackdetect=d=0.3:pix_th=0.08", "-an", "-f", "null", "-"]))
    for s, e in blk:
        errors.append(f"Khung đen {float(e) - float(s):.1f} giây từ {float(s):.1f}s")
    frz = re.findall(r"freeze_start: ([\d.]+)[\s\S]*?freeze_end: ([\d.]+)", ff(["-i", str(v), "-vf", "scale=270:-2,freezedetect=n=0.002:d=4", "-an", "-f", "null", "-"]))
    for s, e in frz:
        warns.append(f"Hình gần như đứng yên {float(e) - float(s):.1f} giây từ {float(s):.1f}s")

    # 4. Ảnh lưới
    sheet = v.with_name(v.stem + "-luoi.jpg")
    n = 24
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(v), "-vf", f"fps={n / D:.4f},scale=270:-2,tile=6x4", "-frames:v", "1", str(sheet)])
    print(f"Ảnh lưới khung hình: {sheet}")

    # 2. Lời đọc trong bản trộn
    if a.json and not a.no_asr:
        from nghe_lai import load, norm
        import voice as V
        from faster_whisper import WhisperModel

        data = json.loads(Path(a.json).read_text(encoding="utf-8"))
        want = norm(" ".join(x for x, _ in V.script(data)))
        clip = Path("/tmp/kiem-tra-chinh.wav")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(v), "-t", str(a.main or D), "-ac", "1", "-ar", "16000", str(clip)], check=True)
        segs, _ = WhisperModel("medium", device="cpu", compute_type="int8").transcribe(load(clip), language="vi", beam_size=5)
        heard = norm(" ".join(s.text for s in segs))
        sm = difflib.SequenceMatcher(a=want, b=heard, autojunk=False)
        diffs = [(" ".join(want[i1:i2]), " ".join(heard[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
        diffs = [(x, y) for x, y in diffs if not (re.fullmatch(r"[\d\s]*", y) or re.fullmatch(r"[\d\s]*", x))]
        print(f"Lời đọc trong bản trộn: khớp {sm.ratio() * 100:.0f}% với lời viết")
        for x, y in diffs:
            warns.append(f"Nghe lệch: '{x}' -> '{y}'")
        if sm.ratio() < 0.9:
            errors.append(f"Lời đọc chỉ khớp {sm.ratio() * 100:.0f}%: nhạc nền lấn giọng hoặc đọc sai nhiều")

    for w in warns:
        print("  cảnh báo:", w)
    for e in errors:
        print("  LỖI:", e)
    print("ĐẠT" if not errors else f"{len(errors)} lỗi cần sửa trước khi xuất")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
