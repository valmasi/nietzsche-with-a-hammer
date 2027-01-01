"""The daily learning loop: read every recent video's numbers, score it against the channel's own average,
update what the writer should favour (themes, hooks, shapes, music), and rewrite the playbook in plain words."""
import datetime as dt, json, math, statistics
from .core import *
from . import youtube

METRICS = STATE / "metrics.json"
LEARN = STATE / "learn.json"
PLAYBOOK = STATE / "playbook.md"
TEST = STATE / "daily_test.md"
MATURE_DAYS = 2            # a short's numbers settle after about two days


def collect():
    """Refresh the numbers of videos published in the last 30 days."""
    hist = [h for h in history() if h.get("youtube")]
    since = str(today() - dt.timedelta(days=30))
    recent = [h for h in hist if h["date"] >= since]
    M = load(METRICS, {})
    yt_ids = [h["youtube"] for h in recent if h.get("youtube")]
    if yt_ids and youtube.connected():
        try:
            pub = youtube.stats(yt_ids)
            ana = youtube.analytics(yt_ids, min(h["date"] for h in recent))
            for h in recent:
                v = h.get("youtube")
                if v: M.setdefault(h["id"], {})["yt"] = {**pub.get(v, {}), **ana.get(v, {})}
        except Exception as e: log(f"  YouTube numbers unavailable: {str(e)[:160]}")
        for h in recent:                                    # who is still watching at 3, 6 and 12 s, for the opening-speed test
            if "opening_speed" not in h or not h.get("seconds"): continue
            try: r = youtube.retention(h["youtube"], h["seconds"], h["date"])
            except Exception as e: log(f"  retention unavailable: {str(e)[:120]}"); break
            if r: M.setdefault(h["id"], {})["ret"] = r
    for h in recent: M.setdefault(h["id"], {})["checked"] = str(today())
    save(METRICS, M)
    return M


def _rank(vals):
    """Each value's percentile among the others (0..1); robust to a few viral outliers."""
    s = sorted(vals)
    return [(sum(x < v for x in s) + .5 * sum(x == v for x in s)) / len(s) for v in vals] if len(s) > 1 else [.5] * len(s)


def scores(M):
    """One score per mature video: reach (views), holding power (watch %), and how much people act (likes, shares, saves, follows)."""
    hist = {h["id"]: h for h in history()}
    rows = []
    for vid, m in M.items():
        h = hist.get(vid)
        if not h: continue
        aired = dt.date.fromisoformat((h.get("slot") or h["date"])[:10])
        if (today() - aired).days < MATURE_DAYS: continue
        yt, ig = m.get("yt", {}), m.get("ig", {})
        views = (yt.get("views") or yt.get("viewCount") or 0) + (ig.get("views") or ig.get("reach") or 0)
        hold = yt.get("averageViewPercentage")
        if hold is None and ig.get("ig_reels_avg_watch_time") and h.get("seconds"): hold = 100 * ig["ig_reels_avg_watch_time"] / 1000 / h["seconds"]
        # YouTube Analytics lags 2-3 days behind the public counters: a video with no watch % yet is not scored,
        # or it would rank last on holding power (and on follows) and teach the learner a false lesson.
        if hold is None: continue
        act = (yt.get("likes") or yt.get("likeCount") or 0) + 3 * (yt.get("shares") or 0) + 5 * (yt.get("subscribersGained") or 0) \
            + (ig.get("likes") or 0) + 3 * (ig.get("shares") or 0) + 3 * (ig.get("saved") or 0)
        rows.append({"id": vid, "views": views, "hold": hold or 0, "act": act / max(1, views)})
    if not rows: return {}
    rv, rh, ra = _rank([math.log1p(r["views"]) for r in rows]), _rank([r["hold"] for r in rows]), _rank([r["act"] for r in rows])
    return {r["id"]: round(.45 * a + .35 * b + .2 * c, 3) for r, a, b, c in zip(rows, rv, rh, ra)}


def update_bandits(sc):
    hist = {h["id"]: h for h in history()}
    L = {}
    for vid, s in sc.items():
        h = hist[vid]
        for dim, key in (("format", "format"), ("hook", "hook_type"), ("mood", "music_mood"), ("topic", "topic_id")):
            if h.get(key):
                d = L.setdefault(dim, {}).setdefault(h[key], {"n": 0, "sum": 0.0})
                d["n"] += 1; d["sum"] = round(d["sum"] + s, 3)
    L["updated"] = str(today())
    save(LEARN, L)
    return L


MIN_GROUP = 6              # fewer scored videos than this can never prove anything about a group


def _bucket(seconds):
    return "?" if not seconds else "under 48 s" if seconds < 48 else "48-60 s" if seconds < 60 else "60-77 s" if seconds < 77 else "77 s or more"


def evidence(M, sc):
    """Every group against all the other videos, counted in code: the analyst used to count by eye and called midnight "the weakest slot"
    after 3 videos, just before two midnight videos passed 1,000 views (2026-12-28). CLEAR = the gap is over twice its standard error."""
    rows = [h for h in history() if h["id"] in sc]
    dims = {"format": lambda h: h.get("format"), "hook": lambda h: h.get("hook_type"), "mood": lambda h: h.get("music_mood"),
            "slot": lambda h: (h.get("slot") or "")[11:16] + " UTC", "length": lambda h: _bucket(h.get("seconds"))}
    out = []
    for dim, key in dims.items():
        groups = {}
        for h in rows: groups.setdefault(key(h), []).append(h)
        for name, g in sorted(groups.items(), key=lambda kv: str(kv[0])):
            a = [sc[h["id"]] for h in g]
            b = [sc[h["id"]] for h in rows if key(h) != name]
            views = [M.get(h["id"], {}).get("yt", {}) for h in g]
            views = [v.get("views") or v.get("viewCount") or 0 for v in views]
            gap = statistics.mean(a) - statistics.mean(b) if b else 0.0
            verdict = "TOO FEW"
            if len(a) >= MIN_GROUP and len(b) >= MIN_GROUP:
                se = (statistics.variance(a) / len(a) + statistics.variance(b) / len(b)) ** .5
                verdict = ("CLEAR " + ("better" if gap > 0 else "worse")) if abs(gap) > 2 * se else "NO CLEAR DIFFERENCE"
            out.append({"dim": dim, "group": name, "n": len(a), "mean_score": round(statistics.mean(a), 3), "gap": round(gap, 3),
                        "median_views": round(statistics.median(views)), "verdict": verdict})
    return out


ARMS = {"normal": "Normal (paintings)", "faster": "Faster opening", "drawn": "Drawn cartoon"}


def arm(h):
    """Which of the day's three kinds a video is; None = made before the test."""
    if "opening_speed" not in h or h.get("status") != "scheduled": return None
    return "drawn" if h.get("look") == "toon" else "faster" if h["opening_speed"] > 1 else "normal"


def daily_test(M):
    """The day's three kinds of video side by side: normal, faster opening, drawn cartoon. Two numbers decide: still watching at 12 s
    (most viewers leave between 6 and 12 s) and the share of the video watched. Videos under 50 views are left out: their curves are a handful of people."""
    arms = {k: [] for k in ARMS}
    for h in history():
        m = M.get(h["id"], {}); yt = m.get("yt", {})
        views, k = yt.get("views") or 0, arm(h)
        if not k or not m.get("ret") or views < 50: continue
        arms[k].append({**{f"at {t} s": m["ret"].get(t) for t in ("3", "6", "12")}, "watched %": yt.get("averageViewPercentage"),
                        "subs per 1000": 1000 * (yt.get("subscribersGained") or 0) / views, "views": views})
    keys = ["at 3 s", "at 6 s", "at 12 s", "watched %", "subs per 1000", "views"]
    cell = lambda g, k: "-" if not g else str(round(statistics.median(x[k] for x in g))) if k == "views" else str(round(statistics.mean(x[k] for x in g), 2 if k[:2] == "at" else 1))

    def verdict(name):
        a, b = arms[name], arms["normal"]
        if min(len(a), len(b)) < 10: return f"too early: {len(a)} videos against {len(b)} normal ones, at least 10 of each needed"
        said = []
        for k in ("at 12 s", "watched %"):
            x, y = [v[k] for v in a], [v[k] for v in b]
            gap, noise = statistics.mean(x) - statistics.mean(y), 2 * (statistics.variance(x) / len(x) + statistics.variance(y) / len(y)) ** .5
            r = 2 if k == "at 12 s" else 1
            said.append(f"{k}: " + (f"CLEAR {'better' if gap > 0 else 'worse'} ({gap:+.{r}f})" if abs(gap) > noise else f"no clear difference ({gap:+.{r}f}; chance alone gives up to {noise:.{r}f})"))
        return "; ".join(said)
    lines = [f"{ARMS[k]}: {verdict(k)}" for k in ("faster", "drawn")]
    text = "\n".join([f"# The daily three-way test ({today()})", "", *["- " + x for x in lines], "", "| | videos | " + " | ".join(keys) + " |", "|---" * (len(keys) + 2) + "|"]
                     + [f"| {ARMS[k]} | {len(g)} | " + " | ".join(cell(g, c) for c in keys) + " |" for k, g in arms.items()]
                     + ["", "at 3/6/12 s = average share of views still watching (1.0 = all; replays count again). views = median. Only videos with 50 views or more."])
    TEST.write_text(text + "\n", encoding="utf8")
    return " | ".join(lines)


def rewrite_playbook(M, sc):
    """Ask the analyst to turn the numbers into short, testable lessons for the writer."""
    hist = [h for h in history() if h["id"] in sc]
    if len(hist) < 4: return False
    table = []
    for h in sorted(hist, key=lambda x: x["date"])[-40:]:
        m = M.get(h["id"], {}); yt, ig = m.get("yt", {}), m.get("ig", {})
        table.append({"date": h["date"], "slot": h.get("slot"), "score": sc[h["id"]], "format": h.get("format"), "topic": h.get("topic_id"),
                      "hook": h.get("hook"), "hook_type": h.get("hook_type"), "mood": h.get("music_mood"), "seconds": h.get("seconds"),
                      "yt_views": yt.get("views") or yt.get("viewCount"), "yt_avg_view_pct": yt.get("averageViewPercentage"),
                      "yt_subs": yt.get("subscribersGained"), "yt_shares": yt.get("shares"), "ig_views": ig.get("views"), "ig_saves": ig.get("saved"),
                      "ig_shares": ig.get("shares"), "ig_avg_watch_ms": ig.get("ig_reels_avg_watch_time"), "viewer_score": h.get("viewer_score")})
    old = PLAYBOOK.read_text(encoding="utf8") if PLAYBOOK.exists() else "(empty)"
    lengths = "; ".join(f"{k} {v['words'][0]}-{v['words'][1]}" for k, v in CFG["formats"].items())
    prompt = f"""You run analytics for a YouTube Shorts channel about Nietzsche (moving oil paintings, real quotes, his life). Each row is one video;
score = 0..1 versus the channel's own other videos (45% reach, 35% watch %, 20% likes/shares/saves/follows per view).

Write the new playbook the script writer will read before writing tomorrow's video. Rules:
- At most 12 bullets, under 220 words in total, plain English.
- Only lessons the data supports; say how strong the evidence is (e.g. "3 of 3 top videos..."). Keep an old lesson only if the data still backs it.
- The EVIDENCE table is counted in code over all scored videos: use its numbers, never your own counts. Only a row marked CLEAR may be
  written as a rule. NO CLEAR DIFFERENCE or TOO FEW: say "not proven, keep testing", never "best", "weakest", "avoid" or "dead zone",
  even if the current playbook does. With this many groups, one or two CLEAR rows can still be luck: word them as strong leans.
- Cover: hooks that stop the scroll, formats and topics that work, length and pacing, endings, music mood, publish slot.
- End with "Next experiments:" and 2 concrete things to test (one bold, one small), so the channel keeps learning. Each must be
  possible with today's format lengths (spoken words, about 3 a second): {lengths}. If an experiment in the current playbook does not
  fit these lengths (e.g. a 42-second "life" video), replace it with one the writer can actually make.
- Never recommend clickbait, lies, misquoting Nietzsche, shaming or copying another creator.

Current playbook:
{old}

EVIDENCE (gap = the group's mean score minus everyone else's):
{chr(10).join(json.dumps(r, ensure_ascii=False) for r in evidence(M, sc))}

Data (the last {len(table)} scored videos):
{json.dumps(table, ensure_ascii=False)}"""
    text, _ = ask(CFG["models"]["think"], prompt, temperature=.3, think="medium")
    PLAYBOOK.write_text(text.strip() + "\n", encoding="utf8")
    with open(STATE / "playbook_log.md", "a", encoding="utf8") as f: f.write(f"\n## {today()}\n{text.strip()}\n")
    return True


def update():
    """Run before writing: never blocks the day's video."""
    try:
        M = collect()
        try:
            if (CFG.get("experiment") or {}).get("enabled"): log("daily test: " + daily_test(M))
        except Exception as e: log(f"daily test report skipped: {str(e)[:160]}")
        sc = scores(M)
        if sc:
            update_bandits(sc)
            rewrite_playbook(M, sc)
            log(f"learning: {len(sc)} mature videos scored")
        else: log("learning: no mature videos yet")
    except Hold: raise
    except Exception as e: log(f"learning skipped: {str(e)[:200]}")
