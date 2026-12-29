"""Last gate before publishing: technical checks on the file, then an AI viewer that watches and listens to the whole short."""
import re, subprocess, time
import requests
from .core import *
from .voice import FF


def technical(mp4, expected):
    bad = []
    r = subprocess.run([FF, "-hide_banner", "-i", str(mp4), "-vf", "fps=6,blackdetect=d=0.8:pix_th=0.05:pic_th=0.9", "-af", "ebur128,silencedetect=n=-48dB:d=2",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf8", errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r)
    dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0
    if abs(dur - expected) > 1.5: bad.append(f"duration {dur:.1f}s, expected {expected:.1f}s")
    if not 12 <= dur <= CFG["video"]["seconds_max"] + 1: bad.append(f"length {dur:.0f}s is outside 12-{CFG['video']['seconds_max']}s")
    if "1080x1920" not in r: bad.append("not 1080x1920")
    for b0, bd in re.findall(r"black_start:([\d.]+) black_end:[\d.]+ black_duration:([\d.]+)", r):
        if float(b0) < 3 or float(bd) > 2.5: bad.append(f"mostly black picture at {float(b0):.1f}s for {float(bd):.1f}s")
    s = re.search(r"silence_start: ([\d.]+)", r)
    if s and float(s[1]) < dur - 3: bad.append(f"silence at {float(s[1]):.1f}s")
    lu = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    if not lu or not -16.5 <= float(lu[-1]) <= -11.5: bad.append(f"loudness {lu[-1] if lu else '?'} LUFS")
    return bad, round(dur, 2)


VIEW = S({"problems": A(S({"time": STR, "severity": E("blocker", "minor"), "issue": STR})),
          "hook": INT, "clarity": INT, "sync": INT, "audio": INT, "emotion": INT, "score": INT,
          "voice_too_quiet_vs_music": BOOL, "summary": STR, "engine_ideas": A(STR)})


def upload(path, mime="video/mp4"):
    data = path.read_bytes()
    k = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
    r = requests.post("https://generativelanguage.googleapis.com/upload/v1beta/files", timeout=60, json={"file": {"display_name": path.stem}},
                      headers={**k, "X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
                               "X-Goog-Upload-Header-Content-Length": str(len(data)), "X-Goog-Upload-Header-Content-Type": mime})
    r.raise_for_status()
    f = requests.post(r.headers["X-Goog-Upload-URL"], data=data, timeout=600, headers={"X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"}).json()["file"]
    for _ in range(60):
        if f.get("state") == "ACTIVE": return f
        if f.get("state") == "FAILED": raise RuntimeError("video could not be processed for review")
        time.sleep(4)
        f = requests.get(f"{BASE}/{f['name']}", headers=k, timeout=30).json()
    raise RuntimeError("video review upload timed out")


PAINTED = ("moving Romantic oil paintings and old photographs", "dark paintings with slow 3D camera moves and fog")
DRAWN = ("a dark, detailed 2D cartoon with thick outlines and moody lit sets", "original cartoon characters with calm faces who breathe, blink and "
         "move but never speak (the narrator speaks), stylised simple figures, hard cuts, night scenes, film grain, props on a table, a stylised old map")


def viewer(mp4, script):
    """Gemini watches (2 frames a second) and listens, like a first-time viewer on their phone."""
    f = upload(mp4)
    look, style = DRAWN if script.get("look") == "toon" else PAINTED
    try:
        lines = "\n".join(f"{i}. {L['say']}" for i, L in enumerate(script["lines"]))
        v, _ = ask(CFG["models"]["review"], [{"fileData": {"fileUri": f["uri"], "mimeType": "video/mp4"}, "videoMetadata": {"fps": 2}},
            {"text": f"""This is a 9:16 philosophy short about Friedrich Nietzsche ({look},
a deep narrator, quote cards showing his German original, the English and the source, and one "hammer" moment where glowing cracks
split the picture) about to be published on YouTube Shorts. The intended narration is:
{lines}

Watch and listen as a first-time viewer on a phone. Report real defects only, with times:
BLOCKER = text cut off, unreadable or covering a face for more than a second; a broken, blank or ugly-looking frame (stretched,
smeared, warped picture); narration missing, garbled, mispronounced names, or different from the script; a picture that contradicts
what is said (e.g. a woman shown while the line is about a man); a quote card that does not match what is spoken; anything offensive;
music or effects drowning the voice; distorted or clipping audio.
minor = anything else worth fixing. Intentional style: {style}, word-by-word captions, the German
line in faint Fraktur, glowing cracks at the hammer moment, a brand line at the very end. An empty problems list is normal.
Scores 0-10: hook (would you stop scrolling in the first 2 seconds?), clarity (do the pictures make the words clearer?),
sync (do pictures, captions and sounds land with the words?), audio (balance of voice, music and effects), emotion (does it move you?).
score 0-100: overall, would you watch to the end and share it?
engine_ideas: up to 3 concrete ideas to make the visuals or sound better next time."""}], VIEW, system=UNTRUSTED, temperature=.1, think="low")
    finally:
        requests.delete(f"{BASE}/{f['name']}", headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=30)
    return v


def gate(out, script, expected):
    bad, dur = technical(out / "video.mp4", expected)
    v = viewer(out / "video.mp4", script)
    for x in v["problems"]: log(f"   viewer {x['severity']} {x['time']}: {x['issue'][:150]}")
    bad += [f"{x['time']}: {x['issue']}" for x in v["problems"] if x["severity"] == "blocker"]
    if v["score"] < 60: bad.append(f"viewer score {v['score']}: {v['summary']}")
    if v.get("voice_too_quiet_vs_music"): bad.append("voice too quiet against the music")
    return bad, v
