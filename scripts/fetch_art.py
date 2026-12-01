"""Builds the channel's free painting library from Wikimedia Commons (public-domain works only).
  python scripts/fetch_art.py fetch      -> assets/art/lib/<id>.jpg + data/art.json (licence, artist, title, source URL)
  python scripts/fetch_art.py describe   -> Gemini looks at each painting once: subject, mood, themes, focus point, score
  python scripts/fetch_art.py depth      -> assets/art/lib/<id>.depth.png (Depth Anything V2 Small, Apache-2.0, on CPU)
Every file keeps its Commons page URL and licence tag, so the source of any frame can be shown."""
import hashlib, io, json, pathlib, re, sys, time
import requests
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from pipeline.core import ROOT, CFG, ask, load, save, log, S, A, STR, NUM, INT, BOOL, E

LIB = ROOT / "assets/art/lib"
META = ROOT / "data/art.json"
UA = {"User-Agent": "nietzsche-shorts-art-library/0.1 (public-domain art for an educational channel)"}
API = "https://commons.wikimedia.org/w/api.php"
SETS = [  # (Commons category, how many to keep)
    ("Paintings by Caspar David Friedrich", 45), ("Paintings by Arnold Böcklin", 22), ("Paintings by J. M. W. Turner", 25),
    ("Illustrations by Gustave Doré", 30), ("Paintings by John Martin", 12), ("Paintings by Ivan Aivazovsky", 15),
    ("Paintings by Carl Gustav Carus", 10), ("Paintings by Johan Christian Dahl", 10), ("Paintings by Thomas Cole", 10),
    ("Black Paintings", 8), ("Paintings by Arkhip Kuindzhi", 8), ("Paintings by Joseph Wright of Derby", 8),
    ("Paintings by Georges de La Tour", 6), ("Paintings by Edvard Munch", 8), ("Paintings by Ferdinand Hodler", 6),
    ("Paintings by Rembrandt", 8), ("Paintings by Hieronymus Bosch", 6), ("Paintings by Albert Bierstadt", 6),
    ("search:\"Joseph Mallord William Turner\" painting", 22), ("Gustave Doré - Inferno", 12),
    ("Illustrations of Paradise Lost by Gustave Doré", 12), ("Pinturas negras", 8), ("Johan Christian Clausen Dahl", 8),
]
NIETZSCHE = [  # real photographs and portraits of Nietzsche and the people around him (all public domain)
    "File:Nietzsche1882.jpg", "File:Nietzsche187a.jpg", "File:Edvard Munch Friedrich Nietzsche Thielska 292.tif",
    "File:Nietzsche paul-ree lou-von-salome188.jpg", "File:Friedrich Nietzsche-1869.jpg", "File:Nietzsche1861.jpg",
    "File:Nietzsche, Elisabeth Förster-Nietzsche.jpg", "File:RichardWagner.jpg", "File:Lou Andreas-Salome.jpg",
    "File:Arthur Schopenhauer by J Schäfer, 1859b.jpg", "File:Sick Nietzsche, Hans Olde.jpg", "File:Elisabeth förster 1894a.JPG",
    "File:Edvard Munch - Elisabeth Förster-Nietzsche.jpg",
]
BAD = re.compile(r"frame|rahmen|museum|exhibit|installation|gallery view|room|photo of|sign|label|stamp|\bmap\b|letter|signature|detail of frame", re.I)


def q(params):
    for k in range(4):
        r = requests.get(API, params={"format": "json", **params}, headers=UA, timeout=60)
        if r.ok: return r.json()
        time.sleep(5 * (k + 1))
    r.raise_for_status()


def candidates(cat, n):
    out, cont = [], {}
    for _ in range(3):
        d = q({"action": "query", "generator": "search", "gsrnamespace": 6, "gsrlimit": 50,
               "gsrsearch": (cat[7:] if cat.startswith("search:") else f'deepcat:"{cat}"') + " filetype:bitmap", "prop": "imageinfo", "iiprop": "url|size|extmetadata",
               "iiextmetadatafilter": "LicenseShortName|Artist|ObjectName|DateTimeOriginal|ImageDescription", "iiurlwidth": 1600, **cont})
        for p in (d.get("query") or {}).get("pages", {}).values():
            ii = p["imageinfo"][0]; m = ii.get("extmetadata", {})
            lic = m.get("LicenseShortName", {}).get("value", "")
            if not re.search(r"public domain|^pd|cc0", lic, re.I): continue
            if min(ii["width"], ii["height"]) < 1400 or BAD.search(p["title"]): continue
            out.append({"title": p["title"], "w": ii["width"], "h": ii["height"], "thumb": ii.get("thumburl"), "page": ii["descriptionurl"],
                        "licence": lic, "artist": re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", ""))[:80],
                        "name": re.sub(r"<[^>]+>", "", m.get("ObjectName", {}).get("value", ""))[:120],
                        "date": re.sub(r"<[^>]+>", "", m.get("DateTimeOriginal", {}).get("value", ""))[:40], "set": cat})
        if "continue" not in d or len(out) >= n * 2: break
        cont = d["continue"]
    out.sort(key=lambda c: -min(c["w"], c["h"]))
    return out[:n * 2]


def by_titles(titles):
    d = q({"action": "query", "titles": "|".join(titles), "prop": "imageinfo", "iiprop": "url|size|extmetadata",
           "iiextmetadatafilter": "LicenseShortName|Artist|ObjectName|DateTimeOriginal", "iiurlwidth": 1600})
    out = []
    for p in d["query"]["pages"].values():
        if "imageinfo" not in p: log(f"  missing on Commons: {p['title']}"); continue
        ii = p["imageinfo"][0]; m = ii.get("extmetadata", {})
        out.append({"title": p["title"], "w": ii["width"], "h": ii["height"], "thumb": ii.get("thumburl"), "page": ii["descriptionurl"],
                    "licence": m.get("LicenseShortName", {}).get("value", ""), "artist": re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", ""))[:80],
                    "name": re.sub(r"<[^>]+>", "", m.get("ObjectName", {}).get("value", ""))[:120],
                    "date": re.sub(r"<[^>]+>", "", m.get("DateTimeOriginal", {}).get("value", ""))[:40], "set": "Nietzsche and his circle"})
    return out


def dhash(im):
    g = im.convert("L").resize((9, 8)); px = list(g.get_flattened_data()) if hasattr(g, 'get_flattened_data') else list(g.getdata())
    return sum(1 << i for i in range(64) if px[(i // 8) * 9 + i % 8] > px[(i // 8) * 9 + i % 8 + 1])


def download(c):
    """Long edge sized for a 1080x1920 frame with room to move: landscape -> 2400 px tall, portrait -> 1700 px wide."""
    w, h = c["w"], c["h"]
    tw = min(w, round(2400 * w / h)) if w >= h * .75 else min(w, 1700)
    url = c["thumb"].replace("/1600px-", f"/{tw}px-") if tw != 1600 else c["thumb"]
    if url.lower().endswith((".tif", ".tiff")): url += ".jpg"
    for k in range(4):
        r = requests.get(url, headers=UA, timeout=120)
        if r.ok: break
        time.sleep(4 * (k + 1))
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert("RGB")


def fetch():
    LIB.mkdir(parents=True, exist_ok=True)
    meta = load(META, {})
    seen = {m["hash"] for m in meta.values() if "hash" in m}
    sets = [("Nietzsche and his circle", by_titles(NIETZSCHE), len(NIETZSCHE))] + [(cat, None, n) for cat, n in SETS]
    for cat, cands, n in sets:
        have = sum(1 for m in meta.values() if m["set"] == cat)
        if have >= n: continue
        cands = cands if cands is not None else candidates(cat, n)
        log(f"{cat}: {len(cands)} candidates")
        for c in cands:
            if have >= n: break
            iid = hashlib.sha1(c["title"].encode()).hexdigest()[:10]
            if iid in meta: continue
            try: im = download(c)
            except Exception as e: log(f"  skip {c['title'][:60]}: {e}"); continue
            hsh = dhash(im)
            if any(bin(hsh ^ s).count("1") <= 6 for s in seen): continue     # the same painting, another photo
            seen.add(hsh)
            im.save(LIB / f"{iid}.jpg", quality=88, optimize=True)
            meta[iid] = {**{k: c[k] for k in ("title", "page", "licence", "artist", "name", "date", "set")}, "w": im.width, "h": im.height, "hash": hsh}
            save(META, meta)
            have += 1
            time.sleep(.5)
        log(f"  kept {have}")


SCHEMA = S({"subject": STR, "themes": A(STR), "mood": E("dark", "brooding", "stormy", "melancholy", "serene", "hopeful", "ecstatic", "terrifying", "tender"),
            "light": E("night", "dark", "dim", "bright"), "people": E("none", "one", "two", "few", "crowd"), "focus_x": NUM, "focus_y": NUM,
            "vertical_ok": BOOL, "has_text_or_frame": BOOL, "score": INT})
DESCRIBE = """You are curating paintings for a premium YouTube Shorts channel about Friedrich Nietzsche (vertical 9:16 video, dark Romantic look:
moving oil paintings with fog and candlelight). Look at this artwork and return:
- subject: one plain sentence of what is shown (who/what, where, light).
- themes: 3-8 lowercase tags from ideas it could illustrate, e.g. solitude, abyss, mountain, summit, sea, storm, shipwreck, night, moon, dawn, sunset,
  ruins, death, grave, church, god, faith, crowd, herd, madness, suffering, strength, struggle, war, power, pride, love, friendship, betrayal,
  music, wanderer, eternal recurrence, rebirth, fate, decay, fire, hell, angel, demon, myth, greek, portrait, philosopher, youth, old age, winter.
- mood, light, people (how many visible human figures).
- focus_x, focus_y: where the eye goes, as fractions 0-1 of width/height (a vertical crop will be centred near focus_x).
- vertical_ok: does a tall 9:16 slice around focus_x still read as a strong picture?
- has_text_or_frame: visible picture frame, wall, caption, watermark or large lettering?
- score 1-10: how striking it would be on a phone in this dark, cinematic channel (10 = unforgettable; bright cheerful or cluttered works score low)."""


def describe():
    import base64
    meta = load(META, {})
    todo = [k for k, m in meta.items() if "score" not in m]
    log(f"describing {len(todo)} paintings")
    for i, k in enumerate(todo):
        im = Image.open(LIB / f"{k}.jpg"); im.thumbnail((768, 768))
        b = io.BytesIO(); im.save(b, "JPEG", quality=85)
        parts = [{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}},
                 {"text": DESCRIBE + f"\n(Catalogue data, may help: {meta[k]['name'] or meta[k]['title']} by {meta[k]['artist']}, {meta[k]['date']})"}]
        try: d, _ = ask(CFG["models"]["cheap"], parts, SCHEMA, temperature=.2)
        except Exception as e: log(f"  {k}: {e}"); continue
        meta[k].update(d)
        if i % 10 == 0: save(META, meta); log(f"  {i + 1}/{len(todo)}")
    save(META, meta)


_sess = {}
def depth_map(im):
    """Relative depth (1 = nearest) from Depth Anything V2 Small (Apache-2.0) via onnxruntime on the CPU."""
    import numpy as np, onnxruntime as ort
    mp = ROOT / "models/depth_anything_v2_small.onnx"
    if not mp.exists():
        mp.parent.mkdir(exist_ok=True)
        r = requests.get("https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx", timeout=600)
        r.raise_for_status(); mp.write_bytes(r.content)
    if "s" not in _sess: _sess["s"] = ort.InferenceSession(str(mp), providers=["CPUExecutionProvider"])
    s = _sess["s"]
    W0, H0 = im.size
    sc = 518 / min(W0, H0)
    w, h = max(14, round(W0 * sc / 14) * 14), max(14, round(H0 * sc / 14) * 14)
    x = np.asarray(im.convert("RGB").resize((w, h), Image.BICUBIC), np.float32) / 255
    x = (x - [.485, .456, .406]) / [.229, .224, .225]
    x = x.transpose(2, 0, 1)[None].astype(np.float32)
    d = s.run(None, {s.get_inputs()[0].name: x})[0].squeeze()
    lo, hi = np.percentile(d, 1), np.percentile(d, 99)
    d = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1)
    out = Image.fromarray((d * 255).astype(np.uint8)).resize((max(1, W0 // 2), max(1, H0 // 2)), Image.BICUBIC)
    from PIL import ImageFilter
    return out.filter(ImageFilter.GaussianBlur(2))


def depth():
    meta = load(META, {})
    for i, k in enumerate(meta):
        p = LIB / f"{k}.depth.png"
        if p.exists(): continue
        depth_map(Image.open(LIB / f"{k}.jpg")).save(p, optimize=True)
        if i % 20 == 0: log(f"  depth {i + 1}/{len(meta)}")


if __name__ == "__main__":
    if sys.argv[1] != "upgrade": {"fetch": fetch, "describe": describe, "depth": depth}[sys.argv[1]]()


def upgrade():
    """Commons now serves thumbnails only in fixed widths (max 1920), so landscapes came out too small for a sharp 9:16 crop.
    Fetch the original file slowly (one every 2 s) and size it locally: landscape -> 2600 px tall, portrait -> 1500 px wide."""
    meta = load(META, {})
    todo = [k for k, m in meta.items() if (m["w"] >= m["h"] * .75 and m["h"] < 2300) or (m["w"] < m["h"] * .75 and m["w"] < 1350)]
    log(f"upgrading {len(todo)} paintings to full resolution")
    for n, k in enumerate(todo):
        m = meta[k]
        try:
            from urllib.parse import quote
            url = "https://commons.wikimedia.org/w/index.php?title=Special:Redirect/file/" + quote(m["title"][5:].replace(" ", "_")) + "&width=3840"
            for t in range(5):
                r = requests.get(url, headers=UA, timeout=300)
                if r.status_code != 429: break
                time.sleep(30 * (t + 1))
            r.raise_for_status()
            Image.MAX_IMAGE_PIXELS = None
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
            if im.height <= m['h'] + 50 and im.width <= m['w'] + 50: continue
            if im.width >= im.height * .75: im = im.resize((round(im.width * min(1, 2600 / im.height)), min(im.height, 2600)), Image.LANCZOS)
            else: im = im.resize((min(im.width, 1500), round(im.height * min(1, 1500 / im.width))), Image.LANCZOS)
            im.save(LIB / f"{k}.jpg", quality=88, optimize=True)
            (LIB / f"{k}.depth.png").unlink(missing_ok=True)
            m["w"], m["h"] = im.width, im.height
            save(META, meta)
            if n % 10 == 0: log(f"  {n + 1}/{len(todo)} {im.width}x{im.height}")
        except Exception as e:
            log(f"  {k}: {e}")
        time.sleep(1)


if __name__ == "__main__" and sys.argv[1] == "upgrade":
    upgrade()
