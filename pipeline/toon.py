"""The drawn look ("Detailed Animation", owner 2026-12-29): plans one drawn shot for every few seconds of narration. The engine draws it
(engine/toon.js, toon_sets.js); script, voice, captions, quote cards, hammer and sound stay exactly those of a painting video.
Nothing on screen may add a fact: people, places, years and words are dropped unless the script itself names them."""
import hashlib, json, re, unicodedata
from .core import *

TYPES = ("bust", "wide", "silhouette", "insert", "hands", "map", "slam")
SETS = {"study": "Nietzsche's lamplit room at night: books, desk, moon over the Alps", "parlour": "warm 1850s family living room with a fire",
        "bedroom": "a modern bedroom at night", "street": "rainy night street of brick houses, 1800s", "alps": "sunny lake and snow peaks (Sils Maria)",
        "summit": "a rock summit above the clouds at sunset", "church": "church nave with stained glass", "hall": "theatre stage with a dark audience",
        "void": "darkness and one cone of light", "fire": "a burning town", "desert": "sunset desert", "sea": "a small ship in a storm (no person)",
        "battlefield": "1870 war field with a hospital tent (only if a war is mentioned)", "piazza": "sunny Italian square (Turin, Genoa)", "cell": "prison cell with tally marks",
        "forest": "tall forest with a path", "graveyard": "snowy churchyard under the moon", "city": "a modern city crossing at dusk",
        "rope": "a person balancing on a tightrope over an abyss", "mirror": "a person facing a mirror; who[1] is the reflection (shadow = the dark side)",
        "crossroads": "seen from behind at a fork: village one way, mountain the other", "cage": "a golden cage whose door stands open",
        "stairs": "climbing a long stair towards a bright door",
        "horse": "the Turin square with a tired cab horse; the person reaches out to it", "bookshop": "an old bookshop, shelves to the ceiling",
        "cart": "the famous 1882 studio photo: Nietzsche and Rée harnessed to a small cart, Lou standing in it (the people are already in it)",
        "rock": "the great pyramid-shaped rock by the lake near Sils (where eternal recurrence came to him)"}
# scenes with their own figures or built around one figure: never a close-up in front of them
STAGED = ("sea", "rope", "mirror", "crossroads", "cage", "stairs", "horse", "cart")
# scenes that state a fact: only when the narration does
FACT_SETS = {"horse": r"\bhorse|\bcab\b|\bcoach", "cart": r"\bcart\b", "rock": r"\brock\b|boulder|\bsils|surlej|silvaplana", "battlefield": r"\bwar\b|soldier|army|battle|trench|wounded"}
PROPS = ("letter", "book", "manuscript", "newspaper", "photo", "hammer", "hourglass", "candle", "watch", "mask", "chains", "snake", "scales", "key",
         "typewriter", "phone", "skull", "lantern", "bottle", "coins", "crown", "flower", "music")
HANDS = ("pen", "hammer", "letter", "phone", "reach")
CAST = {"nietzsche": "adult Nietzsche, walrus moustache", "professor": "Nietzsche in his twenties, a young professor", "boy": "Nietzsche as a small child",
        "you": "a young man of today (the viewer)", "you_woman": "a young woman of today (the viewer)", "friend": "another young man of today",
        "lou": "Lou Salomé", "sister": "his sister Elisabeth", "mother": "his mother", "wagner": "Richard Wagner", "schopenhauer": "Arthur Schopenhauer",
        "zarathustra": "Zarathustra", "priest": "a priest", "soldier": "a Prussian soldier", "man": "a man of the 1800s", "woman": "a woman of the 1800s",
        "shadow": "a hooded figure with ember eyes: a demon, a fear, the dark side"}
# who may be drawn only when the narration speaks of them, and who stands in otherwise
NAMED = {"lou": (r"\blou\b|salom", "woman"), "sister": (r"\bsister|elisabeth", "woman"), "mother": (r"\bmother", "woman"), "wagner": (r"wagner", "man"),
         "schopenhauer": (r"schopenhauer", "man"), "boy": (r"\bboy|\bchild|\bborn\b|\bschool|\bfather|years old|\byoung", "nietzsche"),
         "professor": (r"professor|basel|twenty-four|\byoung", "nietzsche"), "soldier": (r"soldier|\bwar\b|army|orderl|nurse|wounded|trench|battle", "man"),
         "zarathustra": (r"zarathustra", "nietzsche")}
PLACES = ("Röcken", "Naumburg", "Leipzig", "Weimar", "Bonn", "Bayreuth", "Basel", "Strasbourg", "Lucerne", "Zurich", "Sils Maria", "Turin", "Genoa", "Nice",
          "Venice", "Rome", "Sorrento", "Messina", "Copenhagen", "Berlin", "Paris", "Vienna", "Metz")
MOODS = ("calm", "sad", "angry", "afraid", "tired", "wonder", "proud", "smile", "stern")
POSES = ("stand", "walk", "think", "arms_up", "reach", "hold", "slump", "despair", "kneel", "sit", "strike")
HOLD = ("none", "lantern", "hammer", "book", "phone", "candle", "letter", "staff", "mask")
CAMS = ("push", "pull", "pan_l", "pan_r", "rise", "punch")
GRADES = ("none", "warm", "night", "cold", "memory", "tense", "sunset")
MODERN, OLD = {"you", "you_woman", "friend"}, {"street", "battlefield", "parlour", "horse", "cart"}

_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()


def _n(n): return _ONES[n] if n < 20 else _TENS[n // 10] + (f" {_ONES[n % 10]}" if n % 10 else "")
def fold(s):
    s = unicodedata.normalize("NFKD", str(s).lower()).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", s))


def said(text, allowed):
    """True if this on-screen text only repeats words (or years, spoken as words) of the allowed text."""
    a = f" {fold(allowed)} "
    for w in fold(text).split():
        if f" {w} " in a: continue
        if re.fullmatch(r"1[0-9]\d\d|20\d\d", w) and f" {_n(int(w[:2]))} {_n(int(w[2:])) if int(w[2:]) else 'hundred'} " in a: continue
        return False
    return bool(fold(text))


def slots(script, vo):
    """Cut points: one shot per spoken line, very short lines stay on the shot before, long lines get a second shot at a pause."""
    by = {}
    for w in vo["words"]: by.setdefault(w["li"], []).append(w)
    out, keys = [], sorted(by)
    for n, li in enumerate(keys):
        ws = by[li]; kind = script["lines"][li].get("kind", "line")
        nxt = by[keys[n + 1]][0]["s"] if n + 1 < len(keys) else ws[-1]["e"]
        s, d = ws[0]["s"], nxt - ws[0]["s"]
        x = {"s": s, "li": li, "kind": kind, "say": " ".join(w["w"] for w in ws)}
        if out and d < 1.5 and out[-1]["kind"] == kind and s - out[-1]["s"] < 3.4:
            out[-1]["say"] += " " + x["say"]; continue
        out.append(x)
        if d > (7 if kind != "line" else 5.2) and len(ws) > 5:
            mid = s + d / 2
            i = min(range(2, len(ws) - 1), key=lambda j: abs(ws[j]["s"] - mid) - (.7 if re.search(r"[.,;:!?…—]$", ws[j - 1]["w"]) else 0))
            out[-1]["say"] = " ".join(w["w"] for w in ws[:i])
            out.append({**x, "s": ws[i]["s"], "say": " ".join(w["w"] for w in ws[i:])})
    out[0]["s"] = 0.0
    for a, b in zip(out, out[1:]): a["e"] = b["s"]
    out[-1]["e"] = max(w["e"] for w in vo["words"]) + 2
    return out


SHOT = S({"i": INT, "type": E(*TYPES), "set": E(*SETS), "who": A(E(*CAST)), "mood": E(*MOODS), "mood2": E(*MOODS), "pose": E(*POSES), "hold": E(*HOLD),
          "view": E("front", "back"), "cam": E(*CAMS), "grade": E(*GRADES), "prop": STR, "places": A(E(*PLACES)), "text": STR, "label": STR,
          "chibi": BOOL, "crowd": BOOL}, ["i", "type", "set", "who", "mood", "pose", "cam", "grade"])


def ask_director(script, sl):
    lines = "\n".join(f"{i} | {x['e'] - x['s']:.1f}s | {x['kind']}{' + HAMMER' if script['lines'][x['li']].get('hammer') else ''} | {x['say']}" for i, x in enumerate(sl))
    prompt = f"""You are the storyboard director of a dark, detailed 2D cartoon (thick outlines, moody lit sets) for a vertical short about Friedrich
Nietzsche. The narration is finished. Choose ONE drawn shot for every slot so that a viewer with the sound off still follows the story.

SLOTS (number | length | kind | words spoken):
{lines}

SHOT TYPES
- bust: one or two people chest-up in front of a set. The strongest shot for feeling. mood = first person's face, mood2 = second's.
- wide: whole set with 1-3 small full figures. pose for the first person; hold = a thing in the hand (needs pose "hold", or "strike" with hammer).
- silhouette: like wide, but the people are black against the light. For dread, awe, loss. Good on fire, summit, desert, void.
- insert: one object, close, on a table. prop: {', '.join(PROPS)}. (photo shows the people in who; typewriter = his real 1882 writing ball.)
- hands: close-up of hands. prop: pen (writing), hammer (striking stone), letter, phone, reach (open hands rising to light).
- map: 1-3 places named in the narration, joined by a dotted route: places.
- slam: one huge year, number or word (1-2 words, max 14 letters) from the narration itself: text.
SETS: {'; '.join(f'{k} = {v}' for k, v in SETS.items())}
PEOPLE: {'; '.join(f'{k} = {v}' for k, v in CAST.items())}
CAMERA: push (default), pull (reveal), pan_l, pan_r, rise (awe), punch (fast push on a shock).
GRADE: none, warm, night, cold, memory (sepia: the past), tense, sunset.

RULES
- The picture must SHOW what is being said, concretely. Turn ideas into things: a lie = mask; freedom = cage or chains; a choice = crossroads; time =
  hourglass or watch; growth or danger = rope, stairs, summit; the old self = snake or mirror; a crowd = hall; modern life = phone, city, bedroom.
- When the narrator says "you", show today's viewer (you or you_woman, the same one all through) in bedroom, city, mirror, crossroads, cage, stairs, rope...
  When he tells of Nietzsche's life, show Nietzsche in the 1800s. Keep the two worlds apart unless that meeting is the point (mirror).
- Never two slots in a row with the same type and set. No prop twice. Alternate close and wide. At most half busts. At least one insert or hands.
- If a slot names a thing or scene we can draw (cart, horse, rock, photo, book, mirror, church...), draw exactly that, above all in slot 0.
- Slot 0 is the hook: a bust or wide with a strong face or a striking image, never map, slam or void.
- "quote" and "fake" slots carry a text card: use a calm bust, wide or silhouette, never map, slam or newspaper.
- The HAMMER slot is the heaviest moment: hands with hammer, chains, fire, summit or a bust with a hard face.
- People, places, years and words must come from the narration. label (optional, at most twice): "PLACE · YEAR", only if both are spoken.
- chibi: true draws small round childlike figures: only for childhood or a comic beat. crowd: true adds dark heads in front.
- Moods must fit the words; do not leave everyone calm. Never show self-harm, weapons used on people, or gore.
Return {len(sl)} shots, i = 0 to {len(sl) - 1}, in order."""
    r, _ = ask(CFG["models"]["think"], prompt, S({"shots": A(SHOT)}), temperature=.9, think="low")
    return r["shots"]


def _default(i, x, viewer):
    """A plain, always valid shot, for a slot the director missed or got wrong."""
    you = bool(re.search(r"\byou", x["say"], re.I))
    ring = ([("bust", "bedroom"), ("wide", "city"), ("wide", "crossroads"), ("bust", "city"), ("wide", "stairs")] if you
            else [("bust", "study"), ("wide", "alps"), ("silhouette", "summit"), ("bust", "piazza"), ("wide", "forest")])
    t, s = ring[i % 5]
    return {"type": t, "set": s, "who": [viewer if you else "nietzsche"], "mood": "stern", "mood2": "calm", "pose": "stand", "cam": CAMS[i % 4], "grade": "none"}


def clean(raw, script, sl):
    """The rules in code: valid values only, nothing on screen that the script does not say, no repeats."""
    narr = " ".join(L["say"] for L in script["lines"])
    low = fold(narr)
    by = {x.get("i"): x for x in raw if isinstance(x, dict)}
    viewer = "you_woman" if sum(x.get("who", []).count("you_woman") for x in by.values()) > sum(x.get("who", []).count("you") for x in by.values()) else "you"
    out, props, labels, sets = [], set(), 0, {}
    for i, x in enumerate(sl):
        r, card = by.get(i) or {}, x["kind"] in ("quote", "fake")
        d = _default(i, x, viewer)
        pick = lambda k, ok: r[k] if r.get(k) in ok else d.get(k)
        sh = {"type": pick("type", TYPES), "set": pick("set", SETS), "mood": pick("mood", MOODS) or "calm", "mood2": pick("mood2", MOODS) or "calm",
              "pose": pick("pose", POSES), "cam": pick("cam", CAMS), "grade": pick("grade", GRADES), "view": "back" if r.get("view") == "back" else "front"}
        who = []
        for w in r.get("who") or d["who"]:
            if w not in CAST: continue
            if w in ("you", "you_woman"): w = viewer
            if w in NAMED and not re.search(NAMED[w][0], narr, re.I): w = NAMED[w][1]
            if w not in who: who.append(w)
        sh["who"] = who[:3] or d["who"]
        if sh["type"] in ("insert", "hands"):
            ok = PROPS if sh["type"] == "insert" else HANDS
            sh["prop"], key = r.get("prop"), (sh["type"], r.get("prop"))
            if sh["prop"] not in ok or key in props or (card and sh["prop"] == "newspaper") or (sh["prop"] == "typewriter" and not re.search(r"typ|writing ball|machine|sphere|keys", low)):
                sh.update(type="bust", prop=None)
            else: props.add(key)
        if sh["type"] == "map":
            sh["places"] = [p for p in r.get("places") or [] if p in PLACES and f" {fold(p)} " in f" {low} "][:3]
            if not sh["places"] or card or i == 0: sh["type"] = "wide"
        if sh["type"] == "slam":
            t = re.sub(r"\s+", " ", str(r.get("text") or "")).strip()
            if card or i == 0 or len(t) > 14 or len(t.split()) > 2 or not said(t, x["say"]): sh["type"] = "bust"
            else: sh["text"] = t
        if sh.get("prop") == "newspaper" and i and len(str(r.get("text") or "")) < 40 and said(r.get("text") or "", narr): sh["text"] = r["text"]
        if sh["type"] in ("bust", "wide", "silhouette"):
            if i == 0 and sh["set"] == "void": sh["set"] = d["set"]
            if set(sh["who"]) & MODERN and sh["set"] in OLD: sh["set"] = "city"
            if not set(sh["who"]) & MODERN and sh["set"] in ("bedroom", "city"): sh["set"] = "study"
            if sh["set"] in FACT_SETS and not re.search(FACT_SETS[sh["set"]], narr, re.I): sh["set"] = "city" if set(sh["who"]) & MODERN else "alps"
            if sh["type"] != "wide" and sh["set"] in STAGED and not (sh["type"] == "silhouette" and sh["set"] not in ("mirror", "horse", "cart", "sea")): sh["type"] = "wide"
            prev = out[-1] if out else {}
            if (prev.get("type"), prev.get("set")) == (sh["type"], sh["set"]) or sets.get((sh["type"], sh["set"]), 0) >= 2:
                sh["type"] = "wide" if sh["type"] == "bust" else "bust"                 # same place, other distance: a real cut
                if (prev.get("type"), prev.get("set")) == (sh["type"], sh["set"]) or sh["set"] in STAGED:
                    ring = ["bedroom", "city", "forest", "void"] if set(sh["who"]) & MODERN else ["study", "alps", "forest", "piazza", "void"]
                    sh["set"] = next(s for s in ring[i % len(ring):] + ring if s != prev.get("set") and sets.get((sh["type"], s), 0) < 2)
            sets[(sh["type"], sh["set"])] = sets.get((sh["type"], sh["set"]), 0) + 1
            if sh["type"] == "bust": sh["who"] = sh["who"][:2]
            if sh["type"] == "silhouette": sh["sil"] = True
            h = r.get("hold")
            if h in HOLD and h != "none" and sh["pose"] in ("hold", "strike", "reach"): sh["hold"] = h
            elif sh["pose"] in ("hold", "strike"): sh["hold"] = "hammer" if sh["pose"] == "strike" else "lantern"
            sh["chibi"], sh["crowd"] = bool(r.get("chibi")) and sh["type"] == "wide", bool(r.get("crowd")) and sh["type"] == "bust" and not card
            t = str(r.get("label") or "").strip()
            if t and labels < 2 and i and not card and len(t) <= 26 and said(t, narr): sh["label"] = t; labels += 1
        if card and i:                                          # the quote card sits mid-frame: the face goes above it, a long quote gets the place alone
            sh["card"] = True
            if sh["type"] != "insert" and len(script["lines"][x["li"]]["say"].split()) > 18: sh.update(type="wide", empty=True, who=["nietzsche"], sil=None, label=None)
            elif sh["type"] == "insert" or sh["type"] == "hands": sh.update(type="silhouette", sil=True, prop=None, pose="stand", set="summit" if out[-1]["set"] != "summit" else "desert")
        sh.update(s=round(x["s"] if i == 0 else max(0, x["s"] - .1), 3), mood3=sh.pop("grade"), tr="cut")
        if out and (sh["mood3"] == "memory") != (out[-1]["mood3"] == "memory"): sh["tr"] = "fade"
        out.append({k: v for k, v in sh.items() if not (v is None or v is False or v == [] or v == "")})
    for a, b in zip(out, out[1:]): a["e"] = b["s"]
    return out


def plan(script, vo, out=None):
    """The shot list for this narration; saved, so a re-run or a music swap draws the same film."""
    sl = slots(script, vo)
    key = hashlib.md5(json.dumps([sl, "v2"]).encode()).hexdigest()
    old = load(out / "toon.json") if out else None
    if old and old.get("key") == key: return old["shots"]
    raw = []
    try: raw = ask_director(script, sl)
    except Hold: raise
    except Exception as e: log(f"  storyboard: director failed, plain shots used ({str(e)[:140]})")
    shots = clean(raw, script, sl)
    log(f"  storyboard: {len(shots)} drawn shots: " + ", ".join(f"{s['type']}/{s.get('prop') or s.get('text') or s['set']}" for s in shots))
    if out: save(out / "toon.json", {"key": key, "slots": sl, "raw": raw, "shots": shots})
    return shots
