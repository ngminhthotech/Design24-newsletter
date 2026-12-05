"""Đoạn avatar AI chạy trước outro "Bản tin Design24": avatar nhép môi theo giọng clone Vbee.

Lời đọc có 2 câu:
  1. Tóm tắt ý chính của bài (trường "avatar.recap" trong video.json, do người viết kịch bản soạn).
     Không có thì lấy tạm từ cảnh "tips" (câu soát lại cuối bài).
  2. Kêu gọi theo dõi kênh ("avatar.cta", mặc định CTA bên dưới).

Các bước:
  python3 render/avatar.py script <thư mục bài>   # chỉ in lời đọc, số ký tự, thời lượng ước tính (không gọi Vbee)
  python3 render/avatar.py voice  <thư mục bài>   # tạo giọng Vbee -> <thư mục bài>/avatar-giong.mp3 + avatar-loi.txt
Bước Topview (Avatar 4, scriptMode=audio, gửi avatar-giong.mp3) chưa chạy tự động vì tốn credit:
kết quả tải về đặt thành <thư mục bài>/avatar.mp4, render/video.sh sẽ tự chèn trước outro.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import voice as vb  # noqa: E402

CTA = "Muốn thiết kế đẹp hơn? Theo dõi Design24 ngay để học hỏi nhiều kiến thức thú vị mỗi ngày!"  # người dùng chốt 04/12/2026
CHARS_PER_SEC = 17.5          # tốc độ đọc đo được của giọng Hoài Anh bản quảng cáo (04/12/2026)
TOPVIEW_PER_SEC = 0.1         # Avatar 4: khoảng 1,2 credit cho 12 giây (ước tính của Topview ngày 04/12/2026)
MAX_SECONDS = 24              # người dùng muốn khoảng 20 giây (04/12/2026)
PREFIX = re.compile(r"^(trước khi đăng,?\s*(nhớ|soát[^:]*)?|soát trước khi đăng|nhớ nhé|ghi nhớ)\s*:?\s*", re.I)


def recap_from_tips(spec):
    for s in reversed(spec.get("scenes", [])):
        if s.get("type") == "tips" and s.get("say"):
            body = PREFIX.sub("", s["say"].strip())
            body = re.sub(r"\s*(là xong|nhé)\.?$", "", body).rstrip(".")
            return f"Nhớ kỹ nhé: {body}."
    return None


def lines(spec):
    av = spec.get("avatar") or {}
    recap = (av.get("recap") or "").strip() or recap_from_tips(spec)
    if not recap:
        raise SystemExit("Chưa có câu tóm tắt: thêm \"avatar\": {\"recap\": \"...\"} vào video.json")
    cta = (av.get("cta") or "").strip() or CTA
    return recap, cta


def spoken(text):
    return vb.spoken(vb._sub_words(vb._sub_words(text, vb.PRON["dich"]), vb.PRON["doc"]))


def report(folder):
    spec = json.loads((folder / "video.json").read_text(encoding="utf-8"))
    recap, cta = lines(spec)
    text = f"{recap} {cta}"
    sec = len(text) / CHARS_PER_SEC
    src = "video.json" if (spec.get("avatar") or {}).get("recap") else "lấy tạm từ cảnh tips"
    print(f"{folder.name} | {spec.get('topic')}")
    print(f"  Câu 1 ({src}): {recap}")
    print(f"  Câu 2: {cta}")
    print(f"  {len(text)} ký tự, khoảng {sec:.1f} giây, Topview Avatar 4 khoảng {sec * TOPVIEW_PER_SEC:.2f} credit")
    if sec > MAX_SECONDS:
        print(f"  CẢNH BÁO: dài hơn {MAX_SECONDS} giây, nên rút gọn câu tóm tắt")
    return spec, recap, cta


def chunks(text, limit=vb.MAX_CHARS):
    """Vbee nhận tối đa 300 ký tự mỗi lần: cắt theo câu."""
    out, cur = [], ""
    for sent in re.split(r"(?<=[.!?])\s+", text):
        if cur and len(cur) + 1 + len(sent) > limit:
            out.append(cur)
            cur = sent
        else:
            cur = f"{cur} {sent}".strip()
    return out + [cur] if cur else out


def concat(files, out):
    """Nối các đoạn giọng, nghỉ 0,25 giây giữa hai đoạn."""
    if len(files) == 1:
        files[0].replace(out)
        return
    args, f = [], ""
    for i, p in enumerate(files):
        args += ["-i", str(p)]
        f += f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,apad=pad_dur={0.25 if i < len(files) - 1 else 0}[a{i}];"
    f += "".join(f"[a{i}]" for i in range(len(files))) + f"concat=n={len(files)}:v=0:a=1[a]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args, "-filter_complex", f, "-map", "[a]",
                    "-c:a", "libmp3lame", "-b:a", "128k", str(out)], check=True)


def make_voice(folder):
    spec, recap, cta = report(folder)
    code = vb.resolve_voice(vb.DEFAULT_VOICE)
    out = folder / "avatar-giong.mp3"
    parts = chunks(f"{spoken(recap)} {spoken(cta)}")
    files = []
    for i, part in enumerate(parts):
        f = folder / f".avatar-{i}.mp3"
        vb.tts(part, code, f, float(vb.DEFAULT_SPEED))
        files.append(f)
    concat(files, out)
    for f in files:
        f.unlink(missing_ok=True)
    d = vb.duration(out)
    (folder / "avatar-loi.txt").write_text(f"{recap}\n{cta}\n", encoding="utf-8")
    print(f"  Giọng: {out} ({d:.1f} giây, Topview Avatar 4 khoảng {d * TOPVIEW_PER_SEC:.2f} credit)")
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2 or argv[0] not in ("script", "voice"):
        print(__doc__)
        return 2
    for f in argv[1:]:
        folder = Path(f).resolve()
        make_voice(folder) if argv[0] == "voice" else report(folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
