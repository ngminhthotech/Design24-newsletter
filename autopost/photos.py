"""Tìm và tải ảnh minh họa cho video qua Openverse (không cần khóa API).

Mặc định ưu tiên **ảnh chụp ngoài đời thật** (Flickr, Wikimedia...) cho chân thực, sinh động:
chỉ lấy ảnh chụp (không lấy tranh vẽ, ảnh tách nền), giấy phép cho phép dùng thương mại
(CC0, Public Domain, CC BY, CC BY-SA). Ảnh CC BY / BY-SA phải ghi tên tác giả: video tự hiện
dòng "Ảnh: tác giả · giấy phép" nhỏ ở góc ảnh, danh sách đầy đủ nằm trong trường "credits".

Ví dụ:
  python3 -m autopost.photos "latte coffee"                 # in URL các ảnh tìm được
  python3 -m autopost.photos xem "bubble tea shop" "cafe menu board"   # ảnh lưới 8 ảnh đầu, đánh số #0..#7 để chọn
  python3 -m autopost.photos resolve <video.json>           # tải mọi ảnh "photo:..." trong kịch bản vào video/public/photos/

Trong kịch bản, mọi chuỗi bắt đầu bằng "photo:" (ví dụ "photo:latte coffee" hoặc "photo:latte coffee#2" để lấy ảnh thứ 3)
được thay bằng đường dẫn file ảnh đã tải. "stock:<từ khóa>" lấy ảnh kiểu stock CC0 (rawpixel) như trước,
hợp với ảnh sản phẩm nền trơn đặt trong mẫu thiết kế.
"""

import hashlib
import json
import os
import sys
from pathlib import Path

import requests

API = "https://api.openverse.org/v1/images/"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "video" / "public" / "photos"
UA = {"User-Agent": "Design24AutoPost/1.0 (+https://design24.vn)"}


def _get(params):
    import time

    for i in range(6):
        try:
            r = requests.get(API, params=params, headers=UA, timeout=60)
            r.raise_for_status()
            return r.json()["results"]
        except requests.RequestException:
            if i == 5:
                raise
            time.sleep(10 * (i + 1))


def search(query, n=10, orientation=None, stock=False):
    """Ảnh chụp thật (mặc định) hoặc ảnh stock CC0 (stock=True), lọc ảnh nhỏ, ảnh tách nền, ảnh toàn cảnh quá dẹt."""
    if stock:
        params = {"q": query, "license": "cc0,pdm", "source": "rawpixel,wordpress", "page_size": 20, "size": "large", "mature": "false"}
    else:
        params = {"q": query, "license": "cc0,pdm,by,by-sa", "category": "photograph", "page_size": 20, "mature": "false"}
    if orientation:
        params["aspect_ratio"] = orientation  # tall | wide | square

    def ok(x):
        w, h = x.get("width") or 0, x.get("height") or 0
        if (x.get("filetype") or "").lower() in ("png", "gif", "svg"):
            return False
        if stock:
            return w >= 1000
        return max(w, h) >= 1000 and h and 0.5 <= w / h <= 2.0

    res = [x for x in _get(params) if ok(x)]
    if not res and orientation:
        return search(query, n, stock=stock)
    if not res and not stock:
        words = query.split()
        # Từ khóa quá hẹp: bớt từ cuối rồi tìm lại, cuối cùng mới quay về ảnh stock
        return search(" ".join(words[:-1]), n) if len(words) > 2 else search(query, n, stock=True)
    return res[:n]


# Nhật ký ảnh đã dùng (PHOTO_LOG, mỗi dòng "<bài>\t<url>"): ảnh đã dùng ở bài khác thì bỏ qua, để các video không lặp ảnh.
LOG = os.environ.get("PHOTO_LOG")
TAG = os.environ.get("PHOTO_TAG", "")


def _used_elsewhere():
    if not LOG or not Path(LOG).exists():
        return set()
    return {ln.split("\t", 1)[1].strip() for ln in Path(LOG).read_text(encoding="utf-8").splitlines() if "\t" in ln and ln.split("\t", 1)[0] != TAG}


def _log(url):
    if LOG and url:
        Path(LOG).parent.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{TAG}\t{url}\n")


def fetch(spec):
    """'latte coffee#2' -> (đường dẫn trong public, thông tin nguồn)."""
    stock = spec.startswith("stock:")
    query, _, idx = spec.split(":", 1)[1].partition("#") if stock else spec.partition("#")
    idx = int(idx or 0)
    key = hashlib.md5((spec + "|" + TAG + "|v2").encode()).hexdigest()[:10]
    OUT.mkdir(parents=True, exist_ok=True)
    meta_path = OUT / f"{key}.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return f"photos/{key}.jpg", meta
    res = search(query.strip(), stock=stock)
    used = _used_elsewhere()
    res = [x for x in res if x.get("foreign_landing_url") not in used] or res
    if not res:
        raise SystemExit(f"Không tìm thấy ảnh cho '{query}'")
    pick = res[min(idx, len(res) - 1)]
    img = requests.get(pick["url"], headers=UA, timeout=60)
    img.raise_for_status()
    raw = OUT / f"{key}.src"
    raw.write_bytes(img.content)
    # Chuẩn hoá về JPEG cạnh dài 1600 px cho nhẹ
    import subprocess

    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-vf", "scale='if(gt(iw,ih),1600,-2)':'if(gt(iw,ih),-2,1600)'", "-q:v", "3", str(OUT / f"{key}.jpg")], check=True)
    raw.unlink()
    dims = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(OUT / f"{key}.jpg")], capture_output=True, text=True).stdout.strip().split(",")
    meta = {"query": query, "title": pick.get("title"), "creator": pick.get("creator"), "source": pick.get("source"), "license": pick.get("license"), "url": pick.get("foreign_landing_url"), "w": int(dims[0]), "h": int(dims[1])}
    meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    _log(meta["url"])
    return f"photos/{key}.jpg", meta


def credit_line(meta):
    """Dòng ghi công ngắn hiện trên video (bắt buộc với CC BY / BY-SA)."""
    lic = (meta.get("license") or "").lower()
    if lic in ("cc0", "pdm", ""):
        return ""
    who = (meta.get("creator") or "").strip()[:40] or "không rõ tác giả"
    src = {"flickr": "Flickr", "wikimedia": "Wikimedia"}.get(meta.get("source"), meta.get("source") or "")
    return f"Ảnh: {who} · {src} · CC {lic.upper()}"


def resolve(obj, credits, info=None):
    if isinstance(obj, str) and obj.startswith(("photo:", "stock:")):
        path, meta = fetch(obj[6:] if obj.startswith("photo:") else obj)
        credits.append(meta)
        if info is not None:
            info[path] = {"w": meta.get("w"), "h": meta.get("h"), "credit": credit_line(meta)}
        return path
    if isinstance(obj, list):
        return [resolve(x, credits, info) for x in obj]
    if isinstance(obj, dict):
        return {k: resolve(v, credits, info) for k, v in obj.items()}
    return obj


def resolve_file(path, out=None):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    credits, info = [], {}
    data = resolve(data, credits, info)
    data["photoInfo"] = info
    seen = set()
    data["credits"] = [c for c in credits if not (c["url"] in seen or seen.add(c["url"]))]
    Path(out or path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def contact_sheet(query, out_dir="/tmp/xem-anh"):
    """Ảnh lưới 8 ảnh đầu tiên cho một từ khóa, mỗi ảnh ghi số #n (dùng "photo:<từ khóa>#n" để chọn đúng ảnh đó).
    Openverse xếp ảnh theo độ liên quan khá lỏng: luôn xem lưới này trước khi chọn ảnh cho kịch bản."""
    import subprocess
    import tempfile

    stock = query.startswith("stock:")
    q = query.split(":", 1)[1] if stock else query
    used = _used_elsewhere()
    res = search(q, n=8, stock=stock)
    res = [x for x in res if x.get("foreign_landing_url") not in used] or res
    tmp = Path(tempfile.mkdtemp())
    n = 0
    for i, r in enumerate(res[:8]):
        try:
            raw = tmp / f"{i}.src"
            raw.write_bytes(requests.get(r.get("thumbnail") or r["url"], headers=UA, timeout=30).content)
            vf = f"scale=400:300:force_original_aspect_ratio=decrease,pad=400:300:(ow-iw)/2:(oh-ih)/2:white,drawbox=x=0:y=0:w=70:h=44:color=black@0.8:t=fill,drawtext=text='#{i}':x=10:y=8:fontsize=30:fontcolor=white"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-vf", vf, str(tmp / f"f{n:02d}.png")], check=True)
            n += 1
        except Exception:
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=400x300", "-frames:v", "1", str(tmp / f"f{n:02d}.png")])
            n += 1
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    out = Path(out_dir) / (q.replace(" ", "_")[:60] + ".jpg")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp / "f%02d.png"), "-vf", "tile=4x2:padding=6:color=white", "-frames:v", "1", str(out)], check=True)
    return out


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "xem":
        for q in sys.argv[2:]:
            print(contact_sheet(q))
    elif len(sys.argv) >= 3 and sys.argv[1] == "resolve":
        d = resolve_file(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
        print(json.dumps(d.get("credits", []), ensure_ascii=False, indent=1))
    else:
        for r in search(" ".join(sys.argv[1:])):
            print(r["source"], r["width"], r["height"], r["url"])
