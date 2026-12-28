"""The script: pick a format and topic (rotating, learning what works), draft three, a critic picks and sharpens,
the rules are checked in code (real quotes word for word, one hammer, valid paintings), then every fact is checked with Google Search."""
import json, random, re
import concurrent.futures as cf
from .core import *
from . import art

TOPICS = ROOT / "data/topics.json"
LEARN = STATE / "learn.json"
FORMATS = {
    "hammer": "THE HAMMER: one real quote, delivered like a blow. Hook -> why it matters -> the quote (German + source on screen) -> "
              "what most people get wrong about it -> what it means for the viewer tonight -> a line they will remember.",
    "never_said": "HE NEVER SAID THAT: open with a famous quote everyone shares as Nietzsche's (read it, kind 'fake'), break the myth with "
                  "where it really comes from, then give the REAL Nietzsche line that says something better, and why it hits harder.",
    "life": "THE LIFE: a true story from his life told like a short film, with suspense and one turn, ending in the real quote it led to "
            "and what it means for the viewer. Only the facts given.",
    "read_when": "READ THIS WHEN...: speak straight to someone in one specific painful situation; one real quote answers it; then "
                 "interpret it gently and powerfully for them. Second person, intimate, like a friend at 2 a.m.",
    "misunderstood": "MISUNDERSTOOD: the idea everyone gets wrong. Hook with the popular misreading, then what he actually wrote "
                     "(real quote), what it really means, why it is more dangerous or more beautiful than the cliché, and the test it sets you.",
}
HOOKS = {"contradiction": "a contradiction or paradox that cannot be true at first sight",
         "shock_fact": "a shocking but true detail from the facts or the quote's context",
         "you": "a direct challenge that names a belief the viewer holds and is about to lose ('You think...', 'You were told...'); "
                "never a diagnosis of the viewer ('You are...', 'You keep...')",
         "myth": "a myth or famous belief about to be broken",
         "question": "a question the viewer cannot leave unanswered"}


def _pick(arms, stats, recent, k=1):
    """Each option's average score plus uncertainty; recently used options wait their turn."""
    rnd, scored = random.Random(), []
    for a in arms:
        s = stats.get(a, {"n": 0, "sum": 0.0})
        mean = (s["sum"] + .5 * 2) / (s["n"] + 2)
        draw = rnd.gauss(mean, .25 / (1 + s["n"]) ** .5) - (.6 if a in recent else 0)
        scored.append((draw, a))
    return [a for _, a in sorted(scored, reverse=True)[:k]]


def _fresh(ids, hist):
    """Never-used options first, otherwise the ones that have waited longest (a third of them, so the order is not fixed).
    A small library must not repeat a story within days just because a random draw landed on it (2026-12-19: 'war' again after 10 days)."""
    last = {}
    for i, h in enumerate(hist):
        for x in [h.get("topic_id"), *h.get("sids", [])]: last[x] = i
    new = [x for x in ids if x not in last]
    return random.choice(new or sorted(ids, key=lambda x: last[x])[:max(1, len(ids) // 3)])


# never drawn on their own as a bare Hammer quote: JGB-157 is on suicide (SCRIPT_RULES: avoid it), MA-71 calls hope an evil
# and needs the careful frame of the "hope" concept in data/topics.json; GM-I-13 (lambs and birds of prey) reads as praise of
# predators without context; JGB-22 is about physicists and only supports the "interpretation_power" myth
AVOID = {"JGB-157", "MA-71", "GM-I-13", "JGB-22"}


def _next(items, topic, hist):
    by = {x["id"]: x for x in items}
    return by.get(topic) or by[_fresh(list(by), hist)]


def bank(): return load(ROOT / "data/quotes.json", {})
def fakes(): return load(ROOT / "data/fakes.json", [])


def brief(fmt=None, topic=None):
    L, hist = load(LEARN, {}), history()
    fmt = fmt or _pick(list(FORMATS), L.get("format", {}), {h.get("format") for h in hist[-2:]})[0]
    T = load(TOPICS)
    b = {"format": fmt, "hooks": _pick(list(HOOKS), L.get("hook", {}), {h.get("hook_type") for h in hist[-3:]}, 3)}
    B = bank()
    if fmt == "life":
        t = _next(T["life"], topic, hist)
        b.update(topic_id=t["id"], topic=t["title"], facts=t["facts"], sources=t["sources"], sids=[s for s in t["quotes"] if s in B])
    elif fmt == "misunderstood":
        t = _next(T["concepts"], topic, hist)
        b.update(topic_id=t["id"], topic=t["title"], angle=t["angle"], sids=[s for s in t["sids"] if s in B])
    elif fmt == "read_when":
        t = _next(T["situations"], topic, hist)
        b.update(topic_id=t["id"], topic="Read this when " + t["when"], sids=[s for s in t["sids"] if s in B])
    elif fmt == "never_said":
        t = _next(fakes(), topic, hist)
        b.update(topic_id=t["id"], topic="He never said: " + t["fake"][:60], fake=t, sids=[s for s in t["related"] if s in B] or ["GD-Sprueche-8"])
    else:
        sid = topic if topic in B else _fresh([s for s in B if s not in AVOID], hist)
        b.update(topic_id=sid, topic=B[sid]["short"], sids=[sid])
    b["quotes"] = {s: {k: B[s][k] for k in ("english", "german", "cite", "context", "short")} for s in b["sids"]}
    return b


def _schema():
    line = S({"say": STR, "kind": E("line", "quote", "fake"), "sid": STR, "em": A(STR), "hammer": BOOL,
              "art": STR, "ai_prompt": STR, "move": E(*art.MOVES), "fx": E("dust", "embers", "snow", "ash", "rain", "none"),
              "grade": E("cold", "night", "warm", "ember", "mono", "neutral")}, ["say", "kind", "art", "move"])
    return S({"topic": STR, "angle": STR, "hook_type": E(*HOOKS), "music_mood": E("brooding", "sublime", "tragic", "tension", "defiant", "tender"),
              "lines": A(line), "title": STR, "description": STR, "tags": A(STR), "pinned_comment": STR})


def _catalogue_text():
    def tag(c):
        if c["nietzsche"]: return "NIETZSCHE/real photo | "
        if c["who"]: return f"PORTRAIT OF {c['who'].upper()}: only on a line that names them | "
        return ""
    return "\n".join(f"{c['id']} | {tag(c)}{c['what']} | {', '.join(c['themes'])} | {c['mood']}, {c['light']}"
                     for c in art.catalogue())


def system_prompt():
    rules = (ROOT / "docs/SCRIPT_RULES.md").read_text(encoding="utf8")
    play = (STATE / "playbook.md").read_text(encoding="utf8") if (STATE / "playbook.md").exists() else "(no data yet: these are the first videos)"
    return f"""You are the head writer of "{CFG['brand']['name']}", a YouTube Shorts channel about Friedrich Nietzsche: his real words,
what they really mean, and the life behind them. Each film is 30-100 seconds of moving Romantic oil paintings, a deep narrator, the quote
shown in German and English with its source, and one hammer blow that cracks the painting on the heaviest word.
Your bar: the most gripping philosophy short anyone has seen — people stop scrolling in the first second, watch to the end, replay it,
and leave knowing something TRUE about Nietzsche. Never generic motivational filler; never a quote slideshow.

{rules}

## What our own numbers have taught us so far
{play}

## Painting catalogue (use the id in "art")
{_catalogue_text()}

## Output fields
topic: 3-6 words. angle: the one insight in one sentence. title: Shorts title, max 60 characters, curiosity without lying, no hashtags, no emoji.
description: 2-3 sentences: the full quote(s) with book and section, one line of context, "Translated from the German by the channel."
tags: 8 lowercase search phrases. pinned_comment: one short question that invites real discussion (shown under the video, not spoken)."""


def recent_block():
    hs = history()[-20:]
    out = "\n".join(f"- {h.get('date')}: [{h.get('format')}] {h.get('title')} | hook: {h.get('hook')}" for h in hs) or "None yet."
    used = sorted({p for h in history()[-6:] for p in h.get("paintings", []) if p and not str(p).startswith("ai")})
    if used: out += "\nPaintings used in the last 6 videos (do NOT use them again yet): " + ", ".join(used)
    return out


def _brief_text(b):
    q = "\n".join(f"- sid {s}: \"{v['english']}\"  (German: {v['german']}) — {v['cite']}. Context: {v['context']}" for s, v in b["quotes"].items())
    x = [f"Format: {FORMATS[b['format']]}", f"Topic: {b['topic']}"]
    if b.get("facts"): x.append("Facts you may use (and ONLY these facts about his life):\n" + "\n".join("- " + f for f in b["facts"]))
    if b.get("angle"): x.append(f"Angle: {b['angle']}")
    if b.get("fake"):
        f = b["fake"]
        x.append(f"The fake quote (read it as kind 'fake', word for word): \"{f['fake']}\"\nThe truth about it: {f['truth']}")
    x.append("Real quotes you may use (kind 'quote', say = the English word for word or a contiguous part of at least 4 words, sid as given):\n" + q)
    return "\n\n".join(x)


def word_range(fmt):
    return CFG["formats"][fmt]["words"]


def draft(b, hook):
    lo, hi = word_range(b["format"])
    prompt = f"""Write one script.
{_brief_text(b)}

Hook type: {hook} ({HOOKS[hook]}).
Length: {lo}-{hi} spoken words in total, {max(6, lo // 11)}-{hi // 7} lines.
Do NOT repeat the hook, angle or ending of a recent video:
{recent_block()}
Return JSON only."""
    s, _ = ask(CFG["models"]["write"], prompt, _schema(), system=system_prompt(), temperature=1.0, think="low")
    return s


CRIT = S({"scores": A(S({"i": INT, "hook": INT, "retention": INT, "insight": INT, "punch": INT, "spoken": INT, "visuals": INT, "ending": INT,
                          "faithful": BOOL, "why": STR})), "best": INT, "edits": A(S({"line": INT, "change": STR})), "verdict": STR})


def critique(b, cands):
    txt = "\n\n".join(f"### Candidate {i}\n" + json.dumps({"hook_type": c.get("hook_type"), "lines": [{k: L.get(k) for k in ("say", "kind", "sid", "em", "hammer", "art", "move")} for L in c["lines"]]}, ensure_ascii=False)
                      for i, c in enumerate(cands))
    prompt = f"""You are the toughest short-form editor alive AND a Nietzsche scholar. Judge these {len(cands)} scripts as a tired 22-year-old
scrolling at 1 a.m. would, and as a professor would.
Score 0-10: hook (stops me in 1.5 s with the sound off?), retention (does every line earn the next? any dead line?), insight (do I learn
something true and surprising about Nietzsche, beyond the cliché?), punch (goosebumps?), spoken (natural aloud, short breaths, no
poster-slogans?), visuals (do the chosen paintings SHOW each line? any repeated painting?), ending (quotable, closes the loop?).
faithful: false if ANY invented fact, fake quote presented as real, paraphrase of Nietzsche presented as his words, distortion of his
meaning, or anything outside the facts given.
Pick the best and give up to 6 concrete edits (rewrite a weak line, swap a painting id, cut a line, sharpen the hook). Keep the rules.

THE BRIEF:
{_brief_text(b)}

THE RULES:
{(ROOT / 'docs/SCRIPT_RULES.md').read_text(encoding='utf8')}

{txt}"""
    c, _ = ask(CFG["models"]["review"], prompt, CRIT, temperature=.3, think="medium")
    return c


def polish(b, script, crit):
    if not crit.get("edits"): return script
    prompt = f"""Here is the chosen script and the editor's notes. Apply the notes (use judgement where a note would break the rules),
keep everything else, return the complete final script in the same JSON format.

{_brief_text(b)}

Editor's verdict: {crit.get('verdict', '')}
Edits:
""" + "\n".join(f"- line {e['line']}: {e['change']}" for e in crit["edits"]) + "\n\nScript:\n" + json.dumps(script, ensure_ascii=False)
    s, _ = ask(CFG["models"]["write"], prompt, _schema(), system=system_prompt(), temperature=.5, think="low")
    return s


def _norm(s): return re.sub(r"[^a-z0-9']+", " ", s.lower().replace("’", "'").replace("‘", "'")).strip()


def clean(b, s):
    """Enforce the rules in code. Returns (script, problems that block it)."""
    bad, lines, used = [], [], set()
    B, lib = bank(), art.library()
    cat = {c["id"] for c in art.catalogue()}
    for L in s.get("lines", []):
        say = re.sub(r"\s+", " ", L.get("say", "")).strip().strip('"“”')
        if not say: continue
        kind = L.get("kind", "line")
        x = {"say": say, "kind": kind, "em": [e for e in (L.get("em") or []) if e][:2], "hammer": bool(L.get("hammer")),
             "move": L.get("move") if L.get("move") in art.MOVES else "push", "fx": L.get("fx") or "dust", "grade": L.get("grade") or "cold"}
        if kind == "quote":
            sid = L.get("sid", "")
            if sid not in B: bad.append(f"quote with unknown sid {sid}"); continue
            if _norm(say) not in _norm(B[sid]["english"]) or len(_norm(say).split()) < 4:
                bad.append(f"quote line is not the bank translation word for word: {say[:60]}")
            x["sid"] = sid
        if kind == "fake":
            f = b.get("fake") or {}
            if not f or _norm(say) not in _norm(f["fake"]): bad.append("fake quote line does not match the listed fake quote")
            x["fake_note"] = "Attributed to Nietzsche. He never wrote it."
        a = (L.get("art") or "").strip()
        if a == "ai" and L.get("ai_prompt"):
            x["art"] = "ai"; x["ai_prompt"] = L["ai_prompt"]
        elif a in cat or (a in lib and lib[a].get("set") == "Nietzsche and his circle"):
            if a in used: a = ""
            if a: x["art"] = a; used.add(a)
        elif a: bad.append(f"unknown painting {a}") if not lines else None
        lines.append(x)
    if not lines: return s, ["no lines"]
    # a portrait of a named person (Schopenhauer, his sister, a painter's sitter...) only under narration that names them:
    # the picture holds until the next one, so check every line it sits under. A wrong one is dropped, not shown.
    for i, L in enumerate(lines):
        a = L.get("art")
        if not a or a == "ai" or a not in lib: continue
        j = i + 1
        while j < len(lines) and not lines[j].get("art"): j += 1
        if not art.names_sitter(lib[a], " ".join(M["say"] for M in lines[i:j])):
            log(f"  dropped {a} ({lib[a]['who']}): the narration under it does not name them")
            L.pop("art")
    if "art" not in lines[0]: bad.append("first line has no painting")
    if sum(1 for L in lines if L.get("art") == "ai") > CFG["art"]["ai_images_max"]:
        n = 0
        for L in lines:
            if L.get("art") == "ai":
                n += 1
                if n > CFG["art"]["ai_images_max"]: L.pop("art"); L.pop("ai_prompt", None)
    hams = [i for i, L in enumerate(lines) if L["hammer"]]
    for i in hams[1:]: lines[i]["hammer"] = False
    if not hams: bad.append("no hammer line")
    elif not lines[hams[0]]["em"]:
        lines[hams[0]]["em"] = [lines[hams[0]]["say"].split()[-1]]
    if not any(L["kind"] == "quote" for L in lines): bad.append("no real quote")
    lo, hi = word_range(b["format"])
    n_words = sum(len(L["say"].split()) for L in lines)
    if not lo - 12 <= n_words <= hi + 15: bad.append(f"{n_words} words (want {lo}-{hi})")
    if len(lines[0]["say"].split()) > 12: bad.append("hook longer than 12 words")
    if lines[0]["kind"] == "quote" and b["format"] != "never_said": pass
    # never more than ~2 lines on one painting
    run = 0
    for L in lines:
        run = 0 if L.get("art") else run + 1
        if run >= 3: bad.append("one painting held for more than 3 lines"); break
    return dict(s, lines=lines), bad


# "He said... <words>": the narrator announcing Nietzsche's own words. "He never said" and "he did not say" do not match, and a pause
# after "wrote" is usually just drama ("Nietzsche wrote... and nobody read"), so other verbs count only before a colon or a quote mark.
_WHO = r"\b(?:he|nietzsche|zarathustra)(?:\s+(?:once|also|later|then|simply|actually|really|even))?\s+"
SPEECH = re.compile(_WHO + r"(?:(?:said|says)\s*(?:\.\.\.|[…:,—“\"])|(?:wrote|writes|asked|asks|warned|warns|told us|tells us|answered|answers|called it|calls it)\s*[:“\"])"
                    r"[\s.…:,—“\"]*(.*)$", re.I)


def misquotes(lines):
    """Narrator lines that put words in Nietzsche's mouth which are not in the quote bank (2026-12-21: "He said... be delivered from it,
    for your own sake" passed the critic and the fact check). Same shape as fact-check problems, so fix_facts rewrites them."""
    real, out = [f" {_norm(q['english'])} " for q in bank().values()], []
    for i, L in enumerate(lines):
        if L["kind"] != "line": continue
        m = SPEECH.search(L["say"])
        if not m: continue
        said, where = m[1], L["say"]
        if len(_norm(said).split()) < 2:                  # "He said..." and the words come in the next line
            nxt = lines[i + 1] if i + 1 < len(lines) else None
            if not nxt or nxt["kind"] != "line": continue
            said, where = nxt["say"], where + " / " + nxt["say"]
        if _norm(said) and not any(f" {_norm(said)} " in q for q in real):
            out.append({"claim": where, "verdict": "misquote", "note": "presents words Nietzsche did not write as his own"})
    return out


BLOCKING = ("wrong", "unsupported", "misquote")

FACT = S({"claims": A(S({"claim": STR, "verdict": E("supported", "unsupported", "wrong", "misquote", "interpretation"), "note": STR})), "pass": BOOL, "fixes": A(STR)})


def fact_check(b, s):
    """Every factual claim about Nietzsche, his life or a quote's origin, checked with Google Search."""
    text = "\n".join(f"{i}: [{L['kind']}{' ' + L.get('sid', '') if L.get('sid') else ''}] {L['say']}" for i, L in enumerate(s["lines"]))
    prompt = f"""Fact-check this narration script about Friedrich Nietzsche. Use Google Search. Lines marked [quote SID] are verified
translations of his German text: do not check their wording, only whether the narration around them describes them correctly.
For every other line, list each factual claim (dates, places, people, events, what he wrote or believed, where a quote comes from) and
judge it: supported (reliable sources agree), unsupported (no good source), wrong (sources contradict it), or interpretation (an opinion
clearly framed as reading/meaning, acceptable if it is a fair reading that scholars would recognise), or misquote.
misquote: a line NOT marked [quote] that gives listeners words as something Nietzsche said, wrote, asked or told us, when those words are
neither in a [quote] line of this script nor in the background facts (e.g. "He said... do it for your own sake"). Explaining is fine
("He meant...", "In other words...", "Read it again..."), so are "he never said that", naming what he wrote about, and a line that
introduces the next [quote] line.
pass = true only if nothing is wrong, unsupported or a misquote. fixes: for each problem, the corrected wording.
Return JSON only, in this shape: {{"claims": [{{"claim": "...", "verdict": "...", "note": "..."}}], "pass": true, "fixes": ["..."]}}

SCRIPT:
{text}

Background facts the writer was given (from the Stanford Encyclopedia of Philosophy and similar): {json.dumps(b.get('facts', []), ensure_ascii=False)}"""
    raw, _ = ask(CFG["models"]["review"], prompt, search=True, temperature=.1, think="medium")
    m = re.search(r"\{.*\}", raw, re.S)
    try: return json.loads(m[0])
    except Exception: return {"claims": [], "pass": False, "fixes": ["fact check returned no JSON"], "raw": raw[:500]}


def fix_facts(b, s, fc):
    prompt = f"""This script failed the fact check. Rewrite ONLY the lines with problems, using the fixes (or cutting the claim), keep
everything else identical, and return the complete script in the same JSON format. A "misquote" puts our words in Nietzsche's mouth:
rewrite it openly as our reading ("He meant...", "Read it this way...", or simply state the thought), never with "he said" or "he wrote".

Problems: {json.dumps([c for c in fc.get('claims', []) if c.get('verdict') in BLOCKING], ensure_ascii=False)}
Fixes: {json.dumps(fc.get('fixes', []), ensure_ascii=False)}

{_brief_text(b)}

Script:
{json.dumps(s, ensure_ascii=False)}"""
    out, _ = ask(CFG["models"]["write"], prompt, _schema(), system=system_prompt(), temperature=.3, think="low")
    return out


def write(fmt=None, topic=None):
    b = brief(fmt, topic)
    log(f"brief: {b['format']} / {b['topic']} / hooks {b['hooks']}")
    cands = []
    with cf.ThreadPoolExecutor(3) as ex:
        for f in [ex.submit(draft, b, h) for h in b["hooks"]]:
            try: cands.append(f.result())
            except Hold: raise
            except Exception as e: log(f"  draft failed: {str(e)[:160]}")
    if not cands: raise RuntimeError("no draft came back")
    crit = critique(b, cands)
    for sc in crit["scores"]:
        log(f"  candidate {sc['i']}: hook {sc['hook']} ret {sc['retention']} insight {sc['insight']} punch {sc['punch']} spoken {sc['spoken']} "
            f"vis {sc['visuals']} end {sc['ending']} faithful {sc['faithful']}")
    ok = [sc for sc in crit["scores"] if sc["faithful"] and 0 <= sc["i"] < len(cands)]
    if not ok: raise Hold("no candidate passed the faithfulness check")
    rank = sorted(ok, key=lambda x: -(x["hook"] * 2 + x["retention"] + x["insight"] + x["punch"] + x["ending"]))
    best = crit["best"] if any(sc["i"] == crit["best"] for sc in ok) else rank[0]["i"]
    tries = [("polished", lambda: polish(b, cands[best], crit))] + [(f"draft {sc['i']}", lambda i=sc["i"]: cands[i]) for sc in ([x for x in rank if x["i"] == best] + [x for x in rank if x["i"] != best])]
    script = None
    for name, get in tries:
        s, bad = clean(b, get())
        if not bad: script = s; log(f"  using the {name} script"); break
        log(f"  {name} script rejected: {bad}")
    if not script: raise Hold("no script passed the rules")
    for attempt in range(3):
        fc = fact_check(b, script)
        fc["claims"] = fc.get("claims", []) + misquotes(script["lines"])
        probs = [c for c in fc["claims"] if c.get("verdict") in BLOCKING]
        log(f"  fact check: {len(fc.get('claims', []))} claims, {len(probs)} problems")
        if fc.get("pass") and not probs: break
        for c in probs: log(f"    {c['verdict']}: {c['claim'][:140]}")
        if attempt == 2: raise Hold("fact check failed three times: " + "; ".join(c["claim"][:80] for c in probs[:3]))
        s2, bad = clean(b, fix_facts(b, script, fc))
        if bad: raise Hold(f"fact fix broke the rules: {bad}")
        script = s2
    script.update(format=b["format"], topic_id=b["topic_id"], hook=script["lines"][0]["say"], sids=b["sids"], fact_check=fc,
                  critic={"verdict": crit.get("verdict"), "scores": crit["scores"]})
    return script
