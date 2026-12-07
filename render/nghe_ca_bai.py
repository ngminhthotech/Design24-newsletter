"""Nghe cả bài liền một mạch (giọng các câu đã chọn nối nhau, có khoảng nghỉ, không nhạc) bằng Whisper medium.

Nghe liền mạch bắt được lỗi mà nghe từng câu bỏ sót (07/12/2026: "bao bì" thành "báo bì", "bên" thành "bình").
Dùng: python3 render/nghe_ca_bai.py <video.json>   (mã thoát 1 nếu còn tiếng lệch)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "render"))
import doc_chuan as D  # noqa: E402


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    src = Path(argv[0])
    tmp = Path(tempfile.mkdtemp())
    subprocess.run([sys.executable, str(ROOT / "render" / "voice.py"), str(src), "--out", str(tmp / "props.json")], check=True, capture_output=True)
    p = json.loads((tmp / "props.json").read_text(encoding="utf-8"))
    parts = [pt for v in p["voice"] for pt in v["parts"]]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.45", "-q:a", "2", str(tmp / "sil.mp3")], check=True)
    (tmp / "list.txt").write_text("".join(f"file '{ROOT / 'video' / 'public' / pt['src']}'\nfile '{tmp / 'sil.mp3'}'\n" for pt in parts), encoding="utf-8")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-ac", "1", "-ar", "16000", str(tmp / "all.wav")], check=True)
    from faster_whisper import WhisperModel

    m = WhisperModel(D.V.os.environ.get("WHISPER_MODEL", "medium"), device="cpu", compute_type="int8")
    bad = 0
    for pt in parts:
        pass
    segs, _ = m.transcribe(D.Ear.load(tmp / "all.wav"), language="vi", beam_size=5)
    heard = " ".join(s.text for s in segs)
    d = D.diff(" ".join(pt["say"] for pt in parts), heard)
    print("Nghe liền mạch:", heard.strip())
    for w, h in d:
        bad += 1
        print(f"  LỆCH: viết '{w}' -> nghe '{h}'")
    print("ĐẠT nghe liền mạch" if not bad else f"KHÔNG ĐẠT: {bad} chỗ lệch khi nghe liền mạch")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
