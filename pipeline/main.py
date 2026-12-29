"""The daily run: learn from the numbers -> for each of today's slots: write -> make -> check -> upload to YouTube with a scheduled
publish time (all of a day's videos come from one run, so one timer start is enough).
python -m pipeline.main [--dry-run] [--scheduled] [--count N] [--format F --topic T]"""
import argparse, datetime as dt, json, sys, time, traceback
from .core import *
from . import learn, writer, make, qa, youtube, seo

HELD = STATE / "held_on.txt"


def slots_for(day):
    """The publish times (UTC) for a day: the first per_day of slots_utc . Hours before the
    daily run (it starts at 12:19 UTC) belong to the next morning: 0 is that midnight, 12 is noon the day after."""
    P = CFG["publish"]
    out = []
    for h in P["slots_utc"][:P["per_day"]]:
        d = day + dt.timedelta(days=1) if h <= 12 else day
        out.append(dt.datetime(d.year, d.month, d.day, h, 7, tzinfo=dt.timezone.utc))
    return out


def made_for(day):
    return [h for h in history() if h.get("for_day") == str(day)]


def open_slots(day, slots):
    """The slots still without a public video. A slot is filled by its publish time, never by counting videos: a held video
    (no entry, or uploaded private) leaves its own slot open, so a spare run fills that slot and not the next one."""
    filled = {h.get("slot") for h in made_for(day) if h.get("status") == "scheduled"}
    return [(k, w) for k, w in enumerate(slots) if w.isoformat() not in filled]


def video_id(day, k):
    """day-N, then day-Nb, day-Nc... if a video with that id is already in the history (e.g. a held one that went up private).
    An id with no history entry is reused, so a crashed attempt resumes from its folder."""
    taken = {h.get("id") for h in history()}
    base = f"{day}-{k + 1}"
    for suffix in [""] + list("bcdefgh"):
        if base + suffix not in taken: return base + suffix
    return f"{base}-{dt.datetime.now(dt.timezone.utc):%H%M%S}"


def music_credit(track):
    """The licence line a library track needs in the description (CC BY: title, author, source, licence)."""
    v = load(ROOT / "assets/music/library.json", {}).get(track or "", {})
    return f"Music: {v['credit']}\n\n" if v.get("credit") else ""


def meta(s, music=None):
    """Title (+ its best topic hashtag), description ending in hashtags earned by this video's content, and search tags (seo.py)."""
    desc = (f"{s.get('description', '').strip()}\n\n{CFG['brand']['name']}: Nietzsche's real words, checked against the German original, "
            f"in our own translation, with the story behind them. "
            + ("Animation: original drawings by the channel, made in code.\n\n" if s.get("look") == "toon" else "Paintings: public-domain works of the Romantic era.\n\n")
            + music_credit(music) + " ".join("#" + t for t in seo.hashtags(s)))
    return {"title": seo.title(s), "description": desc, "tags": seo.tags(s)}


def block_track(track, vid):
    """Never use this music again: a copyright claim blocked a video that used it."""
    if not track: return
    b = load(STATE / "music_blocked.json", {})
    if track not in b:
        b[track] = {"video": vid, "date": str(today())}
        save(STATE / "music_blocked.json", b)
        log(f"music {track} blocked by a copyright claim on {vid}: removed from the library")


def guard_claims(entry, out, script, m, when, public):
    """YouTube checks every upload against Content ID within minutes, before it is public. If a claim blocks the video,
    swap the music (same picture, same narration), upload again for the same slot and keep the blocked copy private."""
    C = CFG["publish"]
    wait, tries = C.get("claim_check_minutes", 12), C.get("claim_retries", 2)
    for attempt in range(tries + 1):
        vid, hit = entry["youtube"], []
        for _ in range(max(1, wait)):
            time.sleep(60)
            hit = youtube.blocked(vid)
            if hit: break
        if not hit: return m
        log(f"copyright claim: {vid} blocked in {len(hit)} countries (music {entry.get('music')})")
        block_track(entry.get("music"), vid)
        youtube.unschedule(vid)
        entry.setdefault("claimed", []).append(vid)
        if attempt == tries: raise Hold(f"video {entry['id']}: copyright claims blocked every music track tried ({', '.join(entry['claimed'])}); kept private")
        info = make.remix(out, script, avoid=[entry.get("music")])
        entry["music"] = info.get("music")
        m = meta(script, entry["music"]); save(out / "meta.json", m)
        entry["youtube"] = youtube.upload(out / "video.mp4", m, public, publish_at=when if public else None)
        log(f"re-uploaded with {entry['music']}: https://youtube.com/shorts/{entry['youtube']}")
    return m


def sweep_claims():
    """Recent videos a claim blocked after the fact: retire their music, so the mistake is made only once."""
    recent = [h for h in history() if h.get("youtube") and h.get("status") == "scheduled"][-30:]
    if not recent: return
    ids = {h["youtube"]: h for h in recent}
    items = youtube.call("GET", youtube.API + "/videos", params=dict(part="contentDetails", id=",".join(ids))).json().get("items", [])
    for it in items:
        if (it["contentDetails"].get("regionRestriction") or {}).get("blocked"):
            h = ids[it["id"]]
            log(f"BLOCKED by a copyright claim: {h['id']} https://youtube.com/shorts/{it['id']} (music {h.get('music')})")
            block_track(h.get("music"), it["id"])


def opening_speed(day, k):
    """The opening-speed test (config experiment): one of the day's videos gets a faster opening. The slot moves on every day,
    so after three days each publish time has had one and the slot cannot explain a difference."""
    E = CFG.get("experiment") or {}
    n = CFG["publish"]["per_day"]
    return float(E.get("opening_speed", 1.0)) if E.get("enabled") and k == day.toordinal() % n else 1.0


def look(day, k):
    """The drawn-look test (config experiment.animated): one video a day, always the slot after the faster-opening one, so the three
    videos of a day are one plain painting video, one with a faster opening and one drawn, and each slot gets each kind in turn."""
    E, n = CFG.get("experiment") or {}, CFG["publish"]["per_day"]
    return "toon" if E.get("animated") and n > 1 and k == (day.toordinal() + 1) % n else "painting"


def one(args, day, k, when):
    vid_id = video_id(day, k)
    out = ROOT / "out" / vid_id
    out.mkdir(parents=True, exist_ok=True)
    script = load(out / "script.json")
    if not script or not script.get("lines"):
        log(f"writing video {k + 1}")
        script = writer.write(args.format, args.topic)
        script["seed"] = k * 13 + day.toordinal() % 11
        save(out / "script.json", script)
    script["opening_speed"] = opening_speed(day, k)
    script["look"] = args.look or look(day, k)
    log(f"script: [{script['format']}] {script['title']} | {script['lines'][0]['say']}")
    info = make.make(out, script)
    bad, view = qa.gate(out, script, info["duration"])
    save(out / "review.json", view)
    log(f"viewer score {view['score']} (hook {view['hook']}, audio {view['audio']}); blockers: {bad or 'none'}")
    m = meta(script, info.get("music")); save(out / "meta.json", m)
    entry = {"id": vid_id, "date": str(today()), "for_day": str(day), "slot": when.isoformat(), "title": m["title"], "format": script["format"],
             "topic_id": script.get("topic_id"), "hook": script["lines"][0]["say"], "hook_type": script.get("hook_type"),
             "sids": script.get("sids", []), "music_mood": script.get("music_mood"), "music": info.get("music"), "seconds": info["duration"],
             "paintings": [L.get("art") for L in script["lines"] if L.get("art")] if script["look"] != "toon" else [], "look": script["look"], "critic": script.get("critic", {}).get("scores"),
             "opening_speed": script["opening_speed"], "viewer_score": view["score"], "cost_usd": round(spent["usd"], 3)}
    if args.dry_run:
        log(f"DRY RUN: {out / 'video.mp4'}  gate: {'PASS' if not bad else bad}")
        return entry
    public = not bad and CFG["publish"]["mode"] == "auto"
    if youtube.connected():
        entry["youtube"] = youtube.upload(out / "video.mp4", m, public, publish_at=when if public else None)
        log(f"YouTube {'SCHEDULED ' + when.isoformat() if public else 'PRIVATE'}: https://youtube.com/shorts/{entry['youtube']}")
        try: m = guard_claims(entry, out, script, m, when, public)
        except Hold:
            entry["status"] = "private"
            with open(HISTORY, "a", encoding="utf8") as f: f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            raise
    entry["status"] = "scheduled" if public else "private"
    with open(HISTORY, "a", encoding="utf8") as f: f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if bad: raise Hold(f"video {vid_id} uploaded as PRIVATE for review:\n- " + "\n- ".join(bad))
    return entry


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--dry-run", action="store_true"); a.add_argument("--scheduled", action="store_true")
    a.add_argument("--count", type=int); a.add_argument("--format"); a.add_argument("--topic")
    a.add_argument("--look", choices=["painting", "toon"])          # for test runs; normally the day decides
    args = a.parse_args()
    (STATE / "last_error.md").unlink(missing_ok=True)
    if (ROOT / "PAUSE").exists(): return log("PAUSE file present: nothing done")
    day = today()
    slots = slots_for(day)
    todo = open_slots(day, slots)[: args.count or len(slots)]
    if not todo: return log("today's videos are already made")
    if not args.dry_run and youtube.connected():
        cid, name = youtube.my_channel()
        want = os.environ.get("YT_CHANNEL_ID")
        if not cid or (want and want != cid): sys.exit(f"Signed in to the wrong YouTube channel ({name}); expected {want}")
    try: learn.update()
    except Exception as e: log(f"learning skipped: {str(e)[:200]}")
    if not args.dry_run and youtube.connected():
        try: sweep_claims()
        except Exception as e: log(f"claim sweep skipped: {str(e)[:200]}")
    errors = []
    for k, when in todo:
        if day_spent() > day_cap() - .6: errors.append(f"budget: stopped before video {k + 1} (${day_spent():.2f} spent today)"); break
        spent["usd"] = 0.0
        try: one(args, day, k, when)
        except Hold as e: errors.append(str(e)); log(f"HELD: {e}")
        except Exception as e: errors.append(f"video {k + 1} failed: {type(e).__name__}: {str(e)[:500]}"); traceback.print_exc()
    if errors:
        (STATE / "last_error.md").write_text("**Some of today's videos need attention.**\n\n- " + "\n- ".join(errors) + "\n", encoding="utf8")
        sys.exit(2)


if __name__ == "__main__": main()
