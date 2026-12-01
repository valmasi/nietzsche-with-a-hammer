"""Channel artwork: brand/avatar.png (800x800) and brand/banner.png (2560x1440, text inside the 1546x423 safe area)."""
import pathlib, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageEnhance
ROOT = pathlib.Path(__file__).resolve().parent.parent
LIB, F, OUT = ROOT / "assets/art/lib", ROOT / "engine/fonts", ROOT / "brand"
OUT.mkdir(exist_ok=True)
GOLD, IVORY = (224, 172, 79), (239, 230, 210)


def cinzel(px, wt=700):
    f = ImageFont.truetype(str(F / "Cinzel.ttf"), px)
    try: f.set_variation_by_axes([wt])
    except Exception: pass
    return f


def avatar():
    im = Image.open(LIB / "c18a2ef223.jpg").convert("RGB")          # Munch's 1906 portrait of Nietzsche (public domain)
    w, h = im.size
    s = int(w * .42); cx, cy = int(w * .55), int(h * .31)
    face = im.crop((cx - s // 2, max(0, cy - s // 2), cx + s // 2, max(0, cy - s // 2) + s))
    face = ImageOps.fit(face, (800, 800), Image.LANCZOS)
    face = ImageEnhance.Contrast(face).enhance(1.12)
    vg = Image.new("L", (800, 800), 0); ImageDraw.Draw(vg).ellipse((40, 40, 760, 760), fill=255)
    vg = vg.filter(ImageFilter.GaussianBlur(90))
    dark = Image.new("RGB", (800, 800), (10, 8, 6))
    a = Image.composite(face, dark, vg)
    d = ImageDraw.Draw(a)
    d.ellipse((18, 18, 782, 782), outline=GOLD, width=10)
    a.save(OUT / "avatar.png")


def banner():
    im = Image.open(LIB / "0962ed722b.jpg").convert("RGB")          # Friedrich, Wanderer above the Sea of Fog
    bg = ImageOps.fit(im, (2560, 1440), Image.LANCZOS, centering=(.5, .28))
    bg = ImageEnhance.Brightness(bg).enhance(.55)
    band = Image.new("L", (2560, 1440), 0); ImageDraw.Draw(band).rectangle((0, 470, 2560, 970), fill=200)
    bg.paste((8, 7, 6), (0, 0), band.filter(ImageFilter.GaussianBlur(80)))
    d = ImageDraw.Draw(bg)
    def centre(text, y, font, fill, spacing=0):
        tw = d.textlength(text, font=font) + spacing * (len(text) - 1)
        x = (2560 - tw) / 2
        for ch in text:
            d.text((x, y), ch, font=font, fill=fill); x += d.textlength(ch, font=font) + spacing
    centre("NIETZSCHE WITH A HAMMER", 560, cinzel(118, 800), IVORY, 6)
    d.rectangle((1230, 715, 1330, 719), fill=GOLD)
    centre("HIS REAL WORDS  ·  WHAT THEY MEAN  ·  THE LIFE BEHIND THEM", 750, cinzel(40, 600), GOLD, 4)
    bg.save(OUT / "banner.png")


avatar(); banner(); print("brand/avatar.png, brand/banner.png")
