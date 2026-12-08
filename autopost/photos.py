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

Ảnh đúng chủ đề hơn thì lấy thẳng từ Wikimedia Commons theo tên file: "commons:<Tên file.jpg>".
Xem lưới ảnh của một thể loại Commons để chọn: python3 -m autopost.photos commons "Shops in Hanoi" [trang]
(in tên file kèm số #n; ảnh lưới lưu ở /tmp/xem-anh/commons_<thể loại>_<trang>.jpg).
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
UA = {"User-Agent": "Design24AutoPost/1.0 (+https://design24.vn; video minh hoa)"}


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


COMMONS = "https://commons.wikimedia.org/w/api.php"
OK_LICENSES = ("cc0", "pdm", "by", "by-sa")


def _commons(params):
    import time

    for i in range(6):
        r = requests.get(COMMONS, params={"format": "json", **params}, headers=UA, timeout=60)
        if r.ok and r.headers.get("content-type", "").startswith("application/json"):
            return r.json()
        time.sleep(15 * (i + 1))
    r.raise_for_status()


def _commons_license(ext):
    import re

    short = (ext.get("LicenseShortName", {}).get("value") or "").lower()
    if "public domain" in short or short.startswith("pd"):
        return "pdm", ""
    if "cc0" in short:
        return "cc0", ""
    m = re.match(r"cc[ -](by(?:-sa)?)[ -]?([\d.]+)?", short)
    if m:
        return m.group(1), m.group(2) or ""
    return None, ""


def commons_info(titles, width=1280):
    """Thông tin ảnh Commons: url (đã thu nhỏ), kích thước, giấy phép, tác giả."""
    import re

    d = _commons({"action": "query", "titles": "|".join(titles), "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": width})
    out = {}
    for pg in d["query"]["pages"].values():
        ii = (pg.get("imageinfo") or [{}])[0]
        if not ii:
            continue
        ext = ii.get("extmetadata", {})
        lic, ver = _commons_license(ext)
        who = re.sub(r"<[^>]+>", "", ext.get("Artist", {}).get("value") or "").strip()
        out[pg["title"]] = {"url": (ii.get("thumburl") or ii.get("url")).split("?")[0], "thumb": ii.get("thumburl"), "w": ii.get("width"), "h": ii.get("height"),
                            "license": lic, "license_version": ver, "creator": who, "page": ii.get("descriptionurl")}
    return out


def fetch_commons(name):
    title = name if name.startswith("File:") else "File:" + name
    key = hashlib.md5((title + "|commons|v1").encode()).hexdigest()[:10]
    OUT.mkdir(parents=True, exist_ok=True)
    meta_path = OUT / f"{key}.json"
    if meta_path.exists():
        return f"photos/{key}.jpg", json.loads(meta_path.read_text(encoding="utf-8"))
    info = commons_info([title]).get(title)
    if info and "/thumb/" not in (info["url"] or ""):
        # Ảnh gốc nhỏ hơn 1280 px: Commons chặn tải ảnh gốc hàng loạt, lấy bản thu nhỏ cỡ chuẩn 960 px
        head, _, name = info["url"].rpartition("/")
        info["url"] = f"{head.replace('/commons/', '/commons/thumb/', 1)}/{name}/960px-{name}"
    if not info:
        raise SystemExit(f"Không thấy ảnh Commons '{title}'")
    if info["license"] not in OK_LICENSES:
        raise SystemExit(f"Ảnh '{title}' có giấy phép không dùng được: {info['license']}")
    import subprocess

    import time

    raw = OUT / f"{key}.src"
    for i in range(6):
        r = requests.get(info["url"], headers=UA, timeout=60)
        if r.ok and r.headers.get("content-type", "").startswith("image/"):
            break
        time.sleep(15 * (i + 1))
    r.raise_for_status()
    raw.write_bytes(r.content)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-vf", "scale='if(gt(iw,ih),1600,-2)':'if(gt(iw,ih),-2,1600)'", "-q:v", "3", str(OUT / f"{key}.jpg")], check=True)
    raw.unlink()
    dims = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(OUT / f"{key}.jpg")], capture_output=True, text=True).stdout.strip().split(",")
    meta = {"query": title, "title": title[5:], "creator": info["creator"], "source": "wikimedia", "license": info["license"], "url": info["page"], "w": int(dims[0]), "h": int(dims[1])}
    meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return f"photos/{key}.jpg", meta


def commons_sheet(category, page=0, out_dir="/tmp/xem-anh"):
    """Lưới 12 ảnh (giấy phép dùng được) của một thể loại Commons, in tên file kèm số."""
    import subprocess
    import tempfile

    files, cont = [], {}
    while True:
        d = _commons({"action": "query", "list": "categorymembers", "cmtitle": "Category:" + category, "cmtype": "file", "cmlimit": 200, **cont})
        files += [m["title"] for m in d["query"]["categorymembers"] if m["title"].lower().endswith((".jpg", ".jpeg"))]
        if "continue" not in d or len(files) >= 400:
            break
        cont = d["continue"]
    chunk = files[page * 12:(page + 1) * 12]
    info = {}
    for i in range(0, len(chunk), 12):
        info.update(commons_info(chunk[i:i + 12], width=400))
    tmp = Path(tempfile.mkdtemp())
    n = 0
    for i, t in enumerate(chunk):
        it = info.get(t, {})
        ok = it.get("license") in OK_LICENSES
        print(f"#{i} {'' if ok else '(giấy phép không dùng được) '}{t[5:]}  [{it.get('w')}x{it.get('h')}]")
        try:
            raw = tmp / f"{i}.src"
            raw.write_bytes(requests.get(it["thumb"], headers=UA, timeout=30).content)
            vf = f"scale=400:300:force_original_aspect_ratio=decrease,pad=400:300:(ow-iw)/2:(oh-ih)/2:white,drawbox=x=0:y=0:w=70:h=44:color={'black' if ok else 'red'}@0.8:t=fill,drawtext=text='#{i}':x=10:y=8:fontsize=30:fontcolor=white"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-vf", vf, str(tmp / f"f{n:02d}.png")], check=True)
        except Exception:
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=400x300", "-frames:v", "1", str(tmp / f"f{n:02d}.png")])
        n += 1
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    out = Path(out_dir) / f"commons_{category.replace(' ', '_')[:50]}_{page}.jpg"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp / "f%02d.png"), "-vf", "tile=4x3:padding=6:color=white", "-frames:v", "1", str(out)], check=True)
    print(f"{len(files)} ảnh trong thể loại; lưới: {out}")
    return out


def fetch(spec):
    """'latte coffee#2' -> (đường dẫn trong public, thông tin nguồn)."""
    if spec.startswith("commons:"):
        return fetch_commons(spec[8:])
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
    if isinstance(obj, str) and obj.startswith(("photo:", "stock:", "commons:")):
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
    # Ảnh đặt sẵn trong public (ví dụ ảnh thông cáo báo chí) khai báo tay trong "photoInfo": giữ lại
    credits, info = [], dict(data.pop("photoInfo", None) or {})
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
    elif len(sys.argv) >= 3 and sys.argv[1] == "commons":
        commons_sheet(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    elif len(sys.argv) >= 3 and sys.argv[1] == "resolve":
        d = resolve_file(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
        print(json.dumps(d.get("credits", []), ensure_ascii=False, indent=1))
    else:
        for r in search(" ".join(sys.argv[1:])):
            print(r["source"], r["width"], r["height"], r["url"])
