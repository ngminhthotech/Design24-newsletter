"""Nghe lại giọng đọc bằng máy (nhận dạng tiếng nói Whisper) để bắt chữ Vbee đọc sai, đọc ngọng trước khi dựng.

Người dùng phàn nàn video đọc sai, đọc ngọng nhiều (04/12/2026). Chạy lệnh này cho mọi bài trước khi hẹn giờ:

  python3 render/nghe_lai.py <thư mục bài>/video.json

Lệnh tạo giọng Vbee từng câu (lưu sẵn trong video/public/voice/cache, lúc dựng dùng lại, không tốn thêm),
cho máy nghe lại rồi so với lời viết. Câu nào máy nghe khác lời viết thì in ra kèm các từ bị lệch:
- Đổi từ khó đọc sang từ thuần Việt dễ đọc (shop -> cửa hàng, sticker -> hình dán, font -> kiểu chữ),
  hoặc thêm cách đọc vào assets/phat-am.json.
- Máy nghe cũng có lúc sai: nghe file mp3 được in ra để chắc trước khi sửa.
Cần: pip install faster-whisper (lần đầu tải mô hình khoảng 1,5 GB). Đổi mô hình: WHISPER_MODEL=small.
Trả về mã 1 nếu có câu lệch.
"""

import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "video" / "public"


def norm(t):
    t = unicodedata.normalize("NFC", t.lower())
    t = re.sub(r"[^\w\s]", " ", t)
    return t.split()


def load(f):
    import numpy as np

    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(f), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print(__doc__)
        return 2
    src = Path(argv[0])
    out = Path(tempfile.mkdtemp()) / "props.json"
    subprocess.run([sys.executable, str(ROOT / "render" / "voice.py"), str(src), "--out", str(out)], check=True, stdout=subprocess.DEVNULL)
    data = json.loads(out.read_text(encoding="utf-8"))
    from faster_whisper import WhisperModel

    model = WhisperModel(os.environ.get("WHISPER_MODEL", "medium"), device="cpu", compute_type="int8")
    bad = 0
    for i, v in enumerate(data.get("voice", [])):
        for k, pt in enumerate(v.get("parts") or [{"src": v["src"], "text": v["text"], "say": v["text"]}]):
            segs, _ = model.transcribe(load(PUBLIC / pt["src"]), language="vi", beam_size=5)
            heard = " ".join(s.text.strip() for s in segs)
            want = pt.get("say") or pt["text"]
            a, b = norm(want), norm(heard)
            sm = difflib.SequenceMatcher(a=a, b=b)
            diffs = [(" ".join(a[i1:i2]), " ".join(b[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
            # bỏ qua lệch chỉ do số viết bằng chữ / chữ số
            diffs = [(x, y) for x, y in diffs if not (re.fullmatch(r"[\d\s]*", y) or re.fullmatch(r"[\d\s]*", x))]
            mark = "OK " if not diffs else "LỆCH"
            print(f"[{mark}] cảnh {i + 1} câu {k + 1}: {pt['text']}")
            if diffs:
                bad += 1
                print(f"       máy nghe: {heard}")
                print("       từ lệch: " + "; ".join(f"'{x}' -> '{y}'" for x, y in diffs))
                print(f"       nghe file: {PUBLIC / pt['src']}")
    print(f"\n{bad} câu cần nghe lại." if bad else "\nMọi câu máy nghe khớp lời viết.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
