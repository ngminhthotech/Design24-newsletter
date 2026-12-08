"""Chọn bản đọc đúng nhất cho từng câu (bắt buộc trước khi dựng video mẫu Studio).

Người dùng phàn nàn giọng Vbee đọc sai dấu, đọc ngọng (04/12/2026). Whisper (render/nghe_lai.py) hay "tự sửa"
lời nghe cho khớp câu có nghĩa nên bỏ sót lỗi dấu. Lệnh này nghe lại bằng mô hình wav2vec2 tiếng Việt
(nghe theo âm, không đoán chữ) và so từng tiếng: phụ âm đầu, vần và dấu thanh.

Vbee mỗi lần đọc cùng một câu ra một bản hơi khác, có bản đúng dấu, có bản sai. Với mỗi câu, lệnh tạo tối đa
--takes bản (mặc định 4), chấm từng bản, giữ bản ít tiếng sai nhất vào bộ nhớ giọng (video/public/voice/cache),
nên lúc dựng video tự dùng đúng bản đó.

  python3 render/doc_chuan.py <thư mục bài>/video.json [--takes 4]

Câu nào bản tốt nhất vẫn còn tiếng sai thì in "CÒN SAI" kèm tiếng bị đọc lệch: đổi sang từ khác dễ đọc hơn,
rồi chạy lại. Trả về mã 1 nếu còn câu sai.
Giọng miền Nam (giọng clone Hoài Anh) đọc "gi" như "d", "v" như "d", cuối "n" như "ng", cuối "t" như "c":
những chỗ đó không tính là sai.
Hai bộ nghe phải cùng khớp: wav2vec2 (nghe theo âm) và PhoWhisper (Whisper huấn luyện riêng cho tiếng Việt, VinAI).
Lưu ý: cả hai vẫn đoán theo ngữ cảnh nên có thể bỏ sót lỗi dấu thanh (ví dụ "lỗi" đọc thành "lối"):
những từ giọng hay đọc sai được chặn từ kịch bản bằng assets/tu-doc-sai.json (render/kiem_thu.py).
Cần: pip install torch transformers (bản CPU), lần đầu tải mô hình khoảng 1 GB.
"""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "render"))
import voice as V  # noqa: E402

MODEL = "nguyenvulebinh/wav2vec2-base-vietnamese-250h"
MODEL2 = "vinai/PhoWhisper-small"
TONES = {"̀": "huyền", "́": "sắc", "̃": "hỏi", "̉": "hỏi", "̣": "nặng"}  # giọng miền Nam đọc ngã như hỏi
ONSET = [("gi", "d"), ("v", "d"), ("tr", "ch"), ("s", "x"), ("r", "d"), ("qu", "w"), ("ngh", "ng"), ("gh", "g"), ("k", "c")]
CODA = [("nh", "n"), ("ng", "n"), ("ch", "t"), ("c", "t")]
ALIKE = {"t": "tê", "tư": "bốn", "dầy": "dày", "giây": "dây", "giày": "dày", "đì": "đi"}  # "đì" trong "Đì sai" (Design): máy nghe hay ghi "đi"


BRAND_HEARD = re.compile(r"\b(?:vi|ghi)(?:nh)?\s*na\s*m?\s*m+\s*(?:iêu|ieu|iu|io|in|ilk|il|ưu|u|ư)\b")


BRAND_NORM = [(r"\bt[oô]\s*-?\s*mi\s*-?\s*ca\b", "tomica"), (r"\blatin\b", "la tinh")]


def syllable(w):
    """Tách một tiếng thành (phần chữ đã gộp các âm miền Nam đọc giống nhau, dấu thanh)."""
    w = ALIKE.get(w, w)
    d = unicodedata.normalize("NFD", w)
    tone = next((TONES[c] for c in d if c in TONES), "ngang")
    base = unicodedata.normalize("NFC", "".join(c for c in d if c not in TONES))
    for a, b in ONSET:
        if base.startswith(a) and len(base) > len(a):
            base = b + base[len(a):]
            break
    for a, b in CODA:
        if base.endswith(a) and len(base) > len(a):
            base = base[: -len(a)] + b
            break
    return base, tone


def words(t):
    from nghe_lai import num_words

    t = unicodedata.normalize("NFC", t.lower())
    so = "không một hai ba bốn năm sáu bảy tám chín".split()
    t = re.sub(r"\b20(\d)(\d)\b", lambda m: f" hai không {so[int(m.group(1))]} {so[int(m.group(2))]} ", t)
    t = re.sub(r"\b19(\d)(\d)\b", lambda m: f" một chín {so[int(m.group(1))]} {so[int(m.group(2))]} ", t)
    t = re.sub(r"(\d+)\s*cm\b", r"\1 xăng ti mét", t)
    t = re.sub(r"xăng[\s-]*ti[\s-]*mét", "xăng ti mét", t)
    t = re.sub(r"(\d+)\s*m\b", r"\1 mét", t)
    t = re.sub(r"\d+", lambda m: " " + (num_words(m.group()) if len(m.group()) <= 2 else m.group()) + " ", t)
    return re.sub(r"[^\w\s]", " ", t).split()


def diff(want, heard):
    """Các tiếng bị đọc lệch: [(viết, nghe)]."""
    import difflib

    # Tên thương hiệu nước ngoài: máy nghe tách thành nhiều tiếng theo cách đọc Việt ("Vinamilk" -> "vi na miu")
    heard = BRAND_HEARD.sub("vinamilk", unicodedata.normalize("NFC", heard.lower()))
    heard = re.sub(r"\bluego\b", "lô gô", heard)
    # Tên thương hiệu viết tách tiếng trong lời đọc ("Tô mi ca") mà máy nghe ghi liền ("Tomica"): đưa cả hai về một dạng
    for pat, rep in BRAND_NORM:
        want = re.sub(pat, rep, unicodedata.normalize("NFC", want.lower()))
        heard = re.sub(pat, rep, heard)
    a, b = words(want), words(heard)
    sa, sb = [syllable(x) for x in a], [syllable(x) for x in b]
    sm = difflib.SequenceMatcher(a=sa, b=sb, autojunk=False)
    return [(" ".join(a[i1:i2]), " ".join(b[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]


class Ear:
    def __init__(self):
        import torch
        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

        self.torch = torch
        self.proc = Wav2Vec2Processor.from_pretrained(MODEL)
        self.model = Wav2Vec2ForCTC.from_pretrained(MODEL).eval()

        self.asr2 = None

    @staticmethod
    def load(f):
        import numpy as np

        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(f), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

    def hear(self, f):
        a = self.load(f)
        with self.torch.no_grad():
            ids = self.model(self.proc(a, sampling_rate=16000, return_tensors="pt").input_values).logits.argmax(-1)
        return self.proc.batch_decode(ids)[0]

    def hear2(self, f):
        """Bộ nghe thứ hai: PhoWhisper."""
        if self.asr2 is None:
            import warnings

            from transformers import pipeline

            warnings.filterwarnings("ignore")
            self.asr2 = pipeline("automatic-speech-recognition", model=MODEL2, device=-1)
        return self.asr2({"raw": self.load(f), "sampling_rate": 16000})["text"]

    def hear3(self, f):
        """Bộ nghe thứ ba: Whisper medium. Bắt được lỗi dấu thanh mà hai bộ kia bỏ qua
        ("cũ" đọc thành "cẩu", "cả mạng" thành "cảm ơn"), người dùng báo ngày 07/12/2026."""
        if getattr(self, "asr3", None) is None:
            from faster_whisper import WhisperModel

            self.asr3 = WhisperModel(V.os.environ.get("WHISPER_MODEL", "medium"), device="cpu", compute_type="int8")
        segs, _ = self.asr3.transcribe(self.load(f), language="vi", beam_size=5)
        return " ".join(x.text for x in segs).strip()

    def check(self, want, f):
        """Chấm một bản đọc bằng ba bộ nghe: trả về (máy nghe 1, máy nghe 2 + 3, các tiếng lệch)."""
        h1, h2, h3 = self.hear(f), self.hear2(f), self.hear3(f)
        # Whisper (bắt dấu thanh tốt nhất) phải khớp; hai bộ còn lại chỉ cần một bộ khớp
        # (mỗi bộ hay nghe nhầm riêng một kiểu, ví dụ "hộp" thành "hột").
        d1, d2, d3 = diff(want, h1), diff(want, h2), diff(want, h3)
        d = list(d3)
        if d1 and d2:
            d += [x for x in d1 + d2 if x not in d]
        return h1, f"{h2} | {h3}", d


def main(argv=None):
    p = argparse.ArgumentParser(prog="render/doc_chuan.py")
    p.add_argument("json")
    p.add_argument("--takes", type=int, default=6)
    p.add_argument("--voice", default=V.os.environ.get("VBEE_VOICE", V.DEFAULT_VOICE))
    p.add_argument("--speed", type=float, default=float(V.os.environ.get("VBEE_SPEED", V.DEFAULT_SPEED)))
    a = p.parse_args(argv)
    data = json.loads(Path(a.json).read_text(encoding="utf-8"))
    voice = V.resolve_voice(a.voice)
    cache = V.PUBLIC / "voice" / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    ear = Ear()
    bad = 0
    for i, (line, _sub) in enumerate(V.script(data)):
        for x in V._sentences(line):
            key = hashlib.md5(f"{x}|{voice}|{a.speed}".encode()).hexdigest()[:16]
            f, mark = cache / f"{key}.mp3", cache / f"{key}.chuan.json"
            best = json.loads(mark.read_text(encoding="utf-8")) if mark.exists() else None
            if best and best.get("v") != 3:
                # Lần chấm cũ chỉ dùng một bộ nghe: chấm lại bản đã chọn bằng cả hai
                h1, h2, d = ear.check(x, f)
                best = {**best, "heard": h1, "heard2": h2, "diff": d, "v": 3}
                if d:
                    best = None  # bản cũ không qua bộ nghe thứ hai: tạo và chấm lại các bản
            if best and best.get("diff"):
                # Luật so khớp có thể đã nới (tên thương hiệu, cách máy nghe ghi): chấm lại từ lời đã nghe
                hs = [best.get("heard", "")] + best.get("heard2", "").split(" | ")
                if len(hs) == 3:
                    d1, d2, d3 = (diff(x, h) for h in hs)
                    d = list(d3) + ([p for p in d1 + d2 if p not in d3] if d1 and d2 else [])
                else:
                    d = []
                    for h in hs:
                        d += [p for p in diff(x, h) if p not in d]
                best = {**best, "diff": d}
            if best:
                mark.write_text(json.dumps(best, ensure_ascii=False), encoding="utf-8")
            else:
                best = None
                for k in range(a.takes):
                    t = cache / f"{key}.take{k}.mp3"
                    if not t.exists():
                        if k == 0 and f.exists():
                            shutil.copy(f, t)
                        else:
                            V.tts(x, voice, t, a.speed)
                    heard, heard2, d = ear.check(x, t)
                    if best is None or len(d) < len(best["diff"]):
                        best = {"take": k, "heard": heard, "heard2": heard2, "diff": d, "v": 3}
                    if not d:
                        break
                shutil.copy(cache / f"{key}.take{best['take']}.mp3", f)
                mark.write_text(json.dumps(best, ensure_ascii=False), encoding="utf-8")
            status = "ĐÚNG" if not best["diff"] else "CÒN SAI"
            bad += bool(best["diff"])
            print(f"[{i}] {status} (bản {best['take'] + 1}) {x}")
            if best["diff"]:
                print(f"      máy nghe 1: {best['heard']}")
                print(f"      máy nghe 2: {best.get('heard2', '')}")
                for w, h in best["diff"]:
                    print(f"      viết '{w}' -> đọc '{h}'")
    print("Mọi câu đọc đúng từng tiếng." if not bad else f"{bad} câu còn tiếng đọc lệch: đổi từ rồi chạy lại.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
