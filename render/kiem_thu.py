"""Bộ kiểm thử trước khi xuất bản video (người dùng yêu cầu 05/12/2026 sau lỗi "lỗi" đọc thành "lối").

Video chỉ được đăng khi qua đủ các bước. autopost/run.py tự chạy bộ này: bước 1-3 trước khi dựng,
bước 4 sau khi dựng. Không đạt thì dừng, không tải lên, không hẹn giờ.

  1. Soát kịch bản (không tốn gì):
     - Lời đọc không chứa từ trong assets/tu-doc-sai.json (từ giọng hay đọc sai, máy nghe không bắt được).
     - Không có từ tiếng Anh chưa có cách đọc, không có chữ cái đứng riêng (A, B), không có số quá 2 chữ số.
     - Câu không quá dài (giọng dễ đọc dính chữ).
  2. Nghe từng câu (render/doc_chuan.py): mỗi câu tạo tới 4 bản đọc, giữ bản mà cả hai bộ nghe máy
     (wav2vec2 và PhoWhisper) đều khớp từng tiếng.
  3. Đoạn avatar: giọng avatar-giong.mp3 cũng phải qua hai bộ nghe.
  4. Soát video thành phẩm (render/kiem_tra_video.py): âm lượng, khoảng lặng, khung đen, hình đứng yên,
     độ sáng, lời đọc trong bản trộn.
  Đạt cả 4 bước thì ghi kiem-thu.json (có mã băm của video) cạnh video.json.

Máy nghe vẫn có thể bỏ sót lỗi dấu thanh, nên bộ này còn tạo file nghe duyệt: nghe-duyet.mp3 ghép lần lượt từng câu,
trước mỗi câu có tiếng bíp, và nghe-duyet.txt ghi số câu, giây bắt đầu và lời câu đó. Người duyệt nghe một lượt,
báo số câu đọc sai; thêm từ sai vào assets/tu-doc-sai.json rồi viết lại câu.

  python3 render/kiem_thu.py <thư mục bài>                      # bước 1-3 (trước khi dựng)
  python3 render/kiem_thu.py <thư mục bài> --video video.mp4    # thêm bước 4 và ghi kiem-thu.json
  python3 render/kiem_thu.py <thư mục bài> --chi-soat           # chỉ bước 1
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "render"))
import voice as V  # noqa: E402

BAD = json.loads((ROOT / "assets" / "tu-doc-sai.json").read_text(encoding="utf-8"))["tu"]
MAX_SENT = 110  # ký tự mỗi câu
# Câu nhử kiểu văn viết, người dùng không thích (05/12/2026): ưu tiên văn nói tự nhiên
TEASER = re.compile(r"(ít (ai|người) (để ý|biết|chú ý))|(hay bị bỏ qua)|(bị bỏ qua nhất)|(cuối cùng (ít|hay))", re.I)
VI = set("aăâbcdđeêghiklmnoôơpqrstuưvxy")


def _norm(t):
    return unicodedata.normalize("NFC", t.lower())


def soat_kich_ban(spec):
    """Bước 1: trả về danh sách lỗi kịch bản."""
    out = []
    texts = [(f"cảnh {i + 1}", s.get("say", "")) for i, s in enumerate(spec.get("scenes", []))]
    av = spec.get("avatar") or {}
    if av.get("recap"):
        texts.append(("avatar", av["recap"]))
    for where, say in texts:
        low = _norm(say)
        for w, info in BAD.items():
            if re.search(rf"(?<!\w){re.escape(_norm(w))}(?!\w)", low):
                out.append(f"{where}: có từ '{w}' ({info['ly_do']}), thay bằng: {info['thay']}")
        spoken = _norm(V.spoken(V._sub_words(V._sub_words(say, V.PRON["dich"]), V.PRON["doc"])))
        for tok in re.findall(r"\w+", spoken):
            if re.fullmatch(r"\d{3,}", tok):
                out.append(f"{where}: số '{tok}' dài, viết bằng chữ")
            elif len(tok) == 1 and tok.isascii() and tok.isalpha():
                out.append(f"{where}: chữ cái đứng riêng '{tok}' (giọng đọc thành 'bê', 'xê'...), viết lại câu")
            elif tok.isascii() and tok.isalpha() and len(tok) > 2 and re.search(r"[fjwz]|[^aeiouy]{3}", tok):
                out.append(f"{where}: từ '{tok}' có vẻ là tiếng Anh, thay bằng từ Việt hoặc thêm vào assets/phat-am.json")
        m = TEASER.search(say)
        if m:
            out.append(f"{where}: câu nhử kiểu văn viết '{m.group(0)}', người dùng không thích: nói thẳng bằng văn nói")
        for x in V._sentences(say):
            if len(x) > MAX_SENT:
                out.append(f"{where}: câu dài {len(x)} ký tự (tối đa {MAX_SENT}), tách đôi: {x[:60]}...")
    return out


def nghe_avatar(folder, ear):
    f = folder / "avatar-giong.mp3"
    loi = folder / "avatar-loi.txt"
    if not f.exists() or not loi.exists():
        return []
    want = " ".join(V.spoken(V._sub_words(V._sub_words(x, V.PRON["dich"]), V.PRON["doc"])) for x in loi.read_text(encoding="utf-8").splitlines())
    _h1, _h2, d = ear.check(want, f)
    return [f"đoạn avatar: viết '{w}' -> đọc '{h}'" for w, h in d]


def nghe_duyet(spec, folder):
    """File nghe duyệt: tiếng bíp rồi từng câu, kèm bảng số câu và giây bắt đầu."""
    voice = V.DEFAULT_VOICE
    cache = V.PUBLIC / "voice" / "cache"
    tmp = Path(tempfile.mkdtemp())
    beep = tmp / "beep.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=1200:duration=0.18", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-filter_complex", "[0]aresample=24000,volume=0.3[b];[1]atrim=0:0.5[s];[b][s]concat=n=2:v=0:a=1", "-ac", "1", str(beep)], check=True)
    parts, rows, t, n = [], [], 0.0, 0
    for i, (line, sub) in enumerate(V.script(spec)):
        for x, y in zip(V._sentences(line), V._sentences(sub)) if len(V._sentences(line)) == len(V._sentences(sub)) else [(line, sub)]:
            key = hashlib.md5(f"{x}|{voice}|{float(V.DEFAULT_SPEED)}".encode()).hexdigest()[:16]
            f = cache / f"{key}.mp3"
            if not f.exists():
                continue
            n += 1
            wav = tmp / f"{n:03d}.wav"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(f), "-ar", "24000", "-ac", "1", str(wav)], check=True)
            parts += [beep, wav]
            t += 0.68
            rows.append(f"Câu {n:2d}  {int(t // 60)}:{t % 60:04.1f}  (cảnh {i + 1})  {y}")
            t += V.duration(wav)
    if (folder / "avatar-giong.mp3").exists():
        n += 1
        wav = tmp / "avatar.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(folder / "avatar-giong.mp3"), "-ar", "24000", "-ac", "1", str(wav)], check=True)
        parts += [beep, wav]
        t += 0.68
        rows.append(f"Câu {n:2d}  {int(t // 60)}:{t % 60:04.1f}  (avatar)  " + (folder / "avatar-loi.txt").read_text(encoding="utf-8").replace("\n", " ").strip())
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    out = folder / "nghe-duyet.mp3"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-b:a", "128k", str(out)], check=True)
    (folder / "nghe-duyet.txt").write_text("Nghe nghe-duyet.mp3, mỗi câu bắt đầu sau một tiếng bíp. Báo số câu nào đọc sai, ngọng, khó nghe.\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="render/kiem_thu.py")
    p.add_argument("folder")
    p.add_argument("--video")
    p.add_argument("--chi-soat", action="store_true")
    p.add_argument("--json", help="video.json khác (mặc định <thư mục>/video.json)")
    a = p.parse_args(argv)
    folder = Path(a.folder).resolve()
    src = Path(a.json) if a.json else folder / "video.json"
    spec = json.loads(src.read_text(encoding="utf-8"))
    report = {"bai": folder.name, "buoc": {}}

    print("== Bước 1: soát kịch bản")
    loi = soat_kich_ban(spec)
    for x in loi:
        print("  ✗", x)
    report["buoc"]["kich_ban"] = loi
    if loi:
        print(f"KHÔNG ĐẠT: {len(loi)} lỗi kịch bản. Sửa video.json rồi chạy lại.")
        return 1
    print("  ✓ đạt")
    if a.chi_soat:
        return 0

    print("== Bước 2: nghe từng câu (hai bộ nghe)")
    import doc_chuan

    if doc_chuan.main([str(src)]) != 0:
        print("KHÔNG ĐẠT: còn câu đọc lệch. Đổi từ rồi chạy lại.")
        return 1
    print("== Bước 2b: nghe cả bài liền một mạch")
    import nghe_ca_bai

    if nghe_ca_bai.main([str(src)]) != 0:
        print("KHÔNG ĐẠT: nghe liền mạch còn tiếng lệch. Đổi từ rồi chạy lại.")
        return 1

    print("== Bước 3: đoạn avatar")
    loi = nghe_avatar(folder, doc_chuan.Ear())
    for x in loi:
        print("  ✗", x)
    report["buoc"]["avatar"] = loi
    if loi:
        print("KHÔNG ĐẠT: giọng avatar đọc lệch. Tạo lại giọng (render/avatar.py voice) trước khi gửi Topview.")
        return 1
    print("  ✓ đạt" if (folder / "avatar-giong.mp3").exists() else "  (bài không có đoạn avatar)")

    duyet = nghe_duyet(spec, folder)
    print(f"File nghe duyệt: {duyet} (bảng câu: {folder / 'nghe-duyet.txt'})")

    if not a.video:
        print("ĐẠT bước 1-3. Dựng video rồi chạy lại với --video để soát video thành phẩm.")
        return 0

    print("== Bước 4: soát video thành phẩm")
    props = Path(tempfile.mkdtemp()) / "props.json"
    subprocess.run([sys.executable, str(ROOT / "render" / "voice.py"), str(src), "--out", str(props)], check=True, stdout=subprocess.DEVNULL)
    # Chỉ so lời đọc ở phần nội dung chính: đoạn avatar (đã soát ở bước 3) và outro không có trong kịch bản
    total = V.duration(Path(a.video))
    # Đoạn avatar/outro chỉ trừ khi video có ghép (NO_AVATAR=1 / NO_OUTRO=1 giống render/video.sh)
    parts = ([] if os.environ.get("NO_AVATAR") else [folder / "avatar.mp4"]) + ([] if os.environ.get("NO_OUTRO") else [ROOT / "assets" / "outro-d24.mp4"])
    tail = sum(V.duration(x) for x in parts if x.exists())
    r = subprocess.run([sys.executable, str(ROOT / "render" / "kiem_tra_video.py"), a.video, "--json", str(props), "--main", f"{total - tail:.2f}"], text=True, capture_output=True)
    print(r.stdout[-3000:])
    if r.returncode != 0:
        print("KHÔNG ĐẠT: video thành phẩm có lỗi.")
        return 1
    report["video"] = str(Path(a.video).resolve())
    report["md5"] = hashlib.md5(Path(a.video).read_bytes()).hexdigest()
    (folder / "kiem-thu.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"ĐẠT cả 4 bước. Đã ghi {folder / 'kiem-thu.json'}.")
    return 0


def da_dat(folder, video):
    """autopost/run.py gọi trước khi tải lên: video phải đúng bản đã qua kiểm thử."""
    f = Path(folder) / "kiem-thu.json"
    if not f.exists():
        return False
    return json.loads(f.read_text(encoding="utf-8")).get("md5") == hashlib.md5(Path(video).read_bytes()).hexdigest()


if __name__ == "__main__":
    sys.exit(main())
