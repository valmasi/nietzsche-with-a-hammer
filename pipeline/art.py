"""Pictures for each shot: library paintings (public domain) or AI oil paintings, cropped to 9:16 around their focus,
with a depth map for the 2.5D camera. Returns what the engine needs (data URLs + camera move)."""
import base64, io, json, pathlib, re, unicodedata
import numpy as np
from PIL import Image
from .core import *

LIB = ROOT / "assets/art/lib"
META = ROOT / "data/art.json"
TW, TH = 1458, 2592                 # texture size: room for a 1.35x camera move at 1080x1920
MOVES = ["push", "pull", "pan_r", "pan_l", "rise", "drift"]


def library():
    return load(META, {})


def catalogue(min_score=6):
    """Compact list the writer chooses from."""
    out = []
    for k, m in library().items():
        if m.get("score", 0) < min_score and m.get("set") != "Nietzsche and his circle": continue
        if m.get("has_text_or_frame"): continue
        out.append({"id": k, "what": m.get("subject", "")[:140], "themes": m.get("themes", [])[:6], "mood": m.get("mood"),
                    "light": m.get("light"), "people": m.get("people"), "by": (m.get("artist") or "")[:40],
                    "who": m.get("who", ""), "nietzsche": is_nietzsche(m)})
    return out


def is_nietzsche(m):
    """A real picture of Nietzsche himself (not just one from the 'Nietzsche and his circle' set)."""
    return m.get("set") == "Nietzsche and his circle" and (m.get("who") or "").startswith("Friedrich Nietzsche")


def _fold(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


def names_sitter(m, text):
    """True if a picture may sit under this narration: anonymous pictures and Nietzsche's own always may; a portrait of
    another named person (Schopenhauer, his sister, a Böcklin sitter...) only when the narration names that person."""
    keys = m.get("who_keys") or []
    if not m.get("who") or not keys: return True
    t = _fold(text)
    return any(re.search(r"\b" + re.escape(_fold(k)), t) for k in keys)


def _paths(ref):
    if ref.startswith("ai:"):
        p = pathlib.Path(ref[3:])
        return p, p.with_suffix(".depth.png")
    return LIB / f"{ref}.jpg", LIB / f"{ref}.depth.png"


def _crop_box(w, h, fx, fy):
    """Largest 9:16 box around the focus point."""
    a = 9 / 16
    if w / h > a: cw, ch = h * a, h
    else: cw, ch = w, w / a
    x0 = min(max(0, fx * w - cw / 2), w - cw)
    y0 = min(max(0, fy * h - ch / 2), h - ch)
    return x0, y0, x0 + cw, y0 + ch


def _url(im, q=90, fmt="JPEG"):
    b = io.BytesIO(); im.save(b, fmt, quality=q) if fmt == "JPEG" else im.save(b, fmt)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(b.getvalue()).decode()


def move(kind):
    """Camera move: zoom z0->z1, view centre (x0,y0)->(x1,y1) in texture units, parallax px/py (texture units per unit of depth)."""
    M = {"push": dict(z0=1.06, z1=1.24, x0=.5, x1=.5, y0=.5, y1=.49, px=.022, py=.004),
         "pull": dict(z0=1.26, z1=1.06, x0=.5, x1=.5, y0=.49, y1=.5, px=-.02, py=.0),
         "pan_r": dict(z0=1.3, z1=1.32, x0=.415, x1=.585, y0=.5, y1=.5, px=.028, py=0),
         "pan_l": dict(z0=1.3, z1=1.32, x0=.585, x1=.415, y0=.5, y1=.5, px=-.028, py=0),
         "rise": dict(z0=1.28, z1=1.3, x0=.5, x1=.5, y0=.6, y1=.4, px=.0, py=-.026),
         "drift": dict(z0=1.12, z1=1.18, x0=.47, x1=.53, y0=.5, y1=.5, px=.03, py=.006)}
    return dict(M.get(kind, M["push"]))


def print_card(im):
    """A small archival photo cannot fill a phone screen sharply: show it as an old print lying on a dark table
    (its own blurred, darkened enlargement behind it). Depth: the print floats above the table."""
    from PIL import ImageFilter, ImageDraw, ImageOps
    bg = ImageOps.fit(im, (TW, TH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (12, 10, 8)), .62)
    pw = int(TW * .74); ph = int(pw * im.height / im.width)
    if ph > TH * .62: ph = int(TH * .62); pw = int(ph * im.width / im.height)
    photo = im.resize((pw, ph), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
    b = int(pw * .045)
    card = Image.new("RGB", (pw + 2 * b, ph + 2 * b), (226, 214, 190)); card.paste(photo, (b, b))
    sh = Image.new("L", (card.width + 120, card.height + 120), 0)
    ImageDraw.Draw(sh).rectangle((60, 75, card.width + 60, card.height + 75), fill=210)
    sh = sh.filter(ImageFilter.GaussianBlur(26))
    x, y = (TW - card.width) // 2, int(TH * .6 - card.height / 2)        # low: the hook headline sits above it
    bg.paste((0, 0, 0), (x - 60, y - 60), sh)
    bg.paste(card, (x, y))
    dep = Image.new("L", (TW, TH), 40)
    ImageDraw.Draw(dep).rectangle((x, y, x + card.width, y + card.height), fill=215)
    dep = dep.filter(ImageFilter.GaussianBlur(6))
    return bg, dep, (x + card.width / 2) / TW, (y + card.height / 2) / TH


def prepare(ref, kind="push", focus=None):
    """-> {img, dep, move} for the engine."""
    ip, dp = _paths(ref)
    im = Image.open(ip).convert("RGB")
    if not dp.exists(): depth_map(im).save(dp)
    m = library().get(ref, {})
    if min(im.width, im.height) < 900:
        tex, dfull, lx, ly = print_card(im)
        dtex = dfull.resize((TW // 3, TH // 3), Image.BICUBIC)
        mv = move(kind); mv["f"] = .84            # the print stays put; the table moves behind it
        mv["px"] *= 1.4; mv["py"] *= 1.4
        return {"img": _url(tex, 90), "dep": _url(dtex, fmt="PNG"), "move": mv}
    fx, fy = focus or (m.get("focus_x", .5), m.get("focus_y", .45))
    fx, fy = float(np.clip(fx or .5, 0, 1)), float(np.clip(fy or .45, 0, 1))
    box = _crop_box(im.width, im.height, fx, fy)
    tex = im.crop(tuple(round(v) for v in box)).resize((TW, TH), Image.LANCZOS)
    dm = Image.open(dp).convert("L")
    sx, sy = dm.width / im.width, dm.height / im.height
    dbox = (box[0] * sx, box[1] * sy, box[2] * sx, box[3] * sy)
    dtex = dm.crop(tuple(round(v) for v in dbox)).resize((TW // 3, TH // 3), Image.BICUBIC)
    mv = move(kind)
    # the parallax pivots on the subject: it stays put, the world around it moves
    lx = (fx * im.width - box[0]) / (box[2] - box[0]); ly = (fy * im.height - box[1]) / (box[3] - box[1])
    d = np.asarray(dtex, np.float32) / 255
    mv["f"] = round(float(d[int(np.clip(ly, 0, .999) * d.shape[0]), int(np.clip(lx, 0, .999) * d.shape[1])]), 3)
    # keep the subject in view when zoomed: start/end centres lean toward it
    for a, b in (("x0", lx), ("x1", lx)):
        mv[a] = round(mv[a] * .7 + b * .3, 3)
    for z, key in (("z0", "x0"), ("z1", "x1")):
        lim = .5 - .5 / mv[z]
        mv[key] = round(float(np.clip(mv[key], .5 - lim, .5 + lim)), 3)
    for z, key in (("z0", "y0"), ("z1", "y1")):
        lim = .5 - .5 / mv[z]
        mv[key] = round(float(np.clip(mv[key], .5 - lim, .5 + lim)), 3)
    return {"img": _url(tex, 90), "dep": _url(dtex, fmt="PNG"), "move": mv}


_sess = {}
def depth_map(im):
    """Relative depth (1 = nearest) from Depth Anything V2 Small (Apache-2.0) via onnxruntime on the CPU."""
    import onnxruntime as ort, requests
    from PIL import ImageFilter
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
    x = ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    d = s.run(None, {s.get_inputs()[0].name: x})[0].squeeze()
    lo, hi = np.percentile(d, 1), np.percentile(d, 99)
    d = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1)
    out = Image.fromarray((d * 255).astype(np.uint8)).resize((max(1, W0 // 2), max(1, H0 // 2)), Image.BICUBIC)
    return out.filter(ImageFilter.GaussianBlur(2))


def generate(prompt, path):
    """One AI oil painting (9:16, 2K) in the channel's style -> path (+ its depth map). About $0.05."""
    path = pathlib.Path(path)
    if path.exists() and path.with_suffix(".depth.png").exists(): return path
    style = CFG["art"]["ai_style"]
    body = {"contents": [{"role": "user", "parts": [{"text": f"{prompt}\n\nStyle: {style}\nVertical composition, the subject in the middle third."}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "9:16", "imageSize": "2K"}}}
    from .core import _post, charge_usd
    d = _post(f"{BASE}/models/{CFG['models']['image']}:generateContent", body, timeout=240)
    charge_usd(0.0504)
    parts = [p for c in d.get("candidates", []) for p in c.get("content", {}).get("parts", []) if p.get("inlineData") or p.get("inline_data")]
    if not parts: raise RuntimeError("image model returned no picture: " + str(d)[:300])
    data = (parts[-1].get("inlineData") or parts[-1].get("inline_data"))["data"]
    im = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, quality=92)
    depth_map(im).save(path.with_suffix(".depth.png"))
    return path


def resolve(script, out):
    """Make the AI paintings a script asks for; their lines then point at the files."""
    k = 0
    for L in script["lines"]:
        if L.get("art") == "ai":
            k += 1
            p = generate(L["ai_prompt"], pathlib.Path(out) / f"ai{k}.jpg")
            L["art"] = f"ai:{p.as_posix()}"
    return script
