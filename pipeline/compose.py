"""Turns a script and its timed narration into the engine's spec: shots, hook, captions, quote cards, the hammer, sound cues."""
import re
from . import art
from .core import CFG, ROOT, load

TAIL = 1.6          # seconds after the last word (brand line, the music's last breath, then the loop)
LEAD = .12          # cut to a line's picture this long before its first word


def _chunks(ws):
    """Captions: 1-3 words at a time, never more than ~15 letters, a new chunk after punctuation."""
    out, cur = [], []
    for w in ws:
        cur.append(w)
        n = sum(len(x["w"]) for x in cur) + len(cur) - 1
        if len(cur) >= 3 or n >= 15 or re.search(r"[.,;:!?…—]$", w["w"]):
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def _clean(w): return re.sub(r"[^\w'’-]", "", w.lower())


def build(script, vo, plan=None):
    """plan: the drawn shots of pipeline/toon.py instead of the paintings. Everything else, sound included, is the same either way."""
    lines, words = script["lines"], [dict(w) for w in vo["words"]]
    bank = load(ROOT / "data/quotes.json", {})
    for w in words:
        em = {_clean(x) for L in [lines[w["li"]]] for x in " ".join(L.get("em", [])).split()}
        w["em"] = _clean(w["w"]) in em
    first, last = {}, {}
    for w in words:
        first.setdefault(w["li"], w["s"]); last[w["li"]] = w["e"]
    dur = round(max(w["e"] for w in words) + TAIL, 2)

    # shots: a line with "art" starts a new picture
    shots, cuts = [], []
    for i, L in enumerate(lines):
        if i > 0 and not L.get("art"): continue
        s = 0.0 if i == 0 else max(0.0, first.get(i, 0) - LEAD)
        cuts.append(round(s, 3))
        if plan: continue
        p = art.prepare(L["art"], L.get("move", "push"), L.get("focus"))
        shots.append({"s": round(s, 3), "img": p["img"], "dep": p["dep"], "move": p["move"], "fx": L.get("fx", "dust"),
                      "grade": L.get("grade", "cold"), "fog": L.get("fog", .35), "tr": L.get("tr", "fade"),
                      "flicker": L.get("flicker", 0), "ref": L["art"]})
    if plan: shots = [dict(x) for x in plan]
    for k, sh in enumerate(shots): sh["e"] = shots[k + 1]["s"] if k + 1 < len(shots) else dur

    # hook: the first line, all on screen from frame 1
    hook = {"words": [{"w": w["w"].upper(), "em": w["em"], "s": w["s"]} for w in words if w["li"] == 0],
            "s": 0, "e": round(last.get(0, 1) + .25, 3), "y": 350}

    # quote cards (consecutive quote lines of one source form one card) and captions for everything else
    quotes_, caps, i = [], [], 1
    while i < len(lines):
        L = lines[i]
        if L.get("kind") in ("quote", "fake"):
            j = i
            while j + 1 < len(lines) and lines[j + 1].get("kind") == L["kind"] and lines[j + 1].get("sid") == L.get("sid"): j += 1
            ws = [w for w in words if i <= w["li"] <= j]
            q = bank.get(L.get("sid"), {})
            fake = L["kind"] == "fake"
            quotes_.append({"s": ws[0]["s"], "e": ws[-1]["e"], "de": "" if fake else (L.get("de") or q.get("german", "")),
                            "cite": "Attributed to Nietzsche. He never wrote it." if fake else q.get("cite", ""), "fake": fake,
                            "words": [{"w": w["w"], "s": w["s"], "em": w["em"], "li": w["li"]} for w in ws], "y": 960})
            i = j + 1; continue
        for c in _chunks([w for w in words if w["li"] == i]):
            caps.append({"s": c[0]["s"], "words": [{"w": w["w"].upper(), "s": w["s"], "em": w["em"], "li": w["li"]} for w in c]})
        i += 1
    for k, c in enumerate(caps):
        li = c["words"][-1]["li"]
        nx = caps[k + 1]["s"] if k + 1 < len(caps) else dur
        same_line = k + 1 < len(caps) and caps[k + 1]["words"][0]["li"] == li
        c["e"] = round(nx if same_line else min(nx, last.get(li, c["s"]) + .45), 3)

    hammer = None
    hli = next((k for k, L in enumerate(lines) if L.get("hammer")), None)
    if hli is not None:
        lw = [w for w in words if w["li"] == hli]
        hw = next((w for w in lw if w["em"]), lw[-1] if lw else None)
        if hw:
            in_quote = lines[hli].get("kind") in ("quote", "fake")
            hammer = {"t": round(hw["s"], 3), "x": 540, "y": 960 if in_quote else 1290}
            for coll in [q["words"] for q in quotes_] + [c["words"] for c in caps]:
                for w in coll:
                    if w["li"] == hli and abs(w["s"] - hw["s"]) < 1e-6: w["hammer"] = True

    spec = {"fps": CFG["video"]["fps"], "duration": dur, "brand": CFG["brand"]["name"], "shots": shots, "hook": hook,
            "caps": caps, "quotes": quotes_, "hammer": hammer, "capY": 1290, "seed": script.get("seed", 0)}
    cues = [{"n": "hit", "t": 0.0, "g": .6}]
    for s in cuts[1:]: cues.append({"n": "whoosh", "t": s - .2, "g": .3})
    for q in quotes_: cues.append({"n": "swell", "t": q["s"] - 1.5, "g": .5})
    if hammer: cues.append({"n": "hammer", "t": hammer["t"], "g": 1.0})
    spans = [(q["s"] - .05, q["e"] + .3) for q in quotes_ if not q.get("fake")]
    for q in quotes_:
        if q.get("fake"): cues.append({"n": "snap", "t": q["e"] + .35, "g": .7})
    return spec, cues, (hammer["t"] if hammer else None), spans
