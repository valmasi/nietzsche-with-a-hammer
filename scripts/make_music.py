"""Builds the channel's own music library with Lyria (instrumental only). One-off, about $0.08 a track.
python scripts/make_music.py [names...]   -> assets/music/<name>.wav (+ a line in assets/music/library.json)"""
import base64, json, pathlib, subprocess, sys, time
import requests, imageio_ffmpeg
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from pipeline.core import CFG, BASE, ROOT, charge_usd, log, load, save
import os

TRACKS = {
    "brooding_cello": ("brooding", "Instrumental only, no vocals, no singing, no choir words. Dark, brooding chamber score about 90 seconds long: a low solo cello "
                       "over a sustained string drone and sparse, heavy piano notes in a cold stone hall; slow and intimate, a quiet pulse, rising "
                       "tension that never fully resolves. 58 BPM, C minor. 19th-century Romantic colour, made to sit under a deep spoken voice."),
    "sublime_summit": ("sublime", "Instrumental only, no vocals, no singing. Sublime Romantic orchestral piece about 90 seconds long: starts with lonely "
                       "horns and misty strings like dawn above a sea of fog, slowly building to a vast, awe-struck swell with timpani rolls, then "
                       "settles into stillness. 66 BPM, D minor turning to D major. Late-Romantic, Wagnerian colour, under a spoken voice."),
    "tragic_piano": ("tragic", "Instrumental only, no vocals, no singing. Tragic solo piano nocturne about 90 seconds long, in the spirit of 1880s "
                     "German Romantic piano music: a slow, aching melody in the left hand's shadow, rubato, lots of space, a distant string pad "
                     "entering halfway. 54 BPM, E minor. Intimate and sorrowful, made to sit under a spoken voice."),
    "tension_pulse": ("tension", "Instrumental only, no vocals, no singing. Dark cinematic tension cue about 90 seconds long: a low heartbeat-like "
                      "timpani pulse, col legno strings ticking like a clock, deep brass swells and dissonant high violin harmonics building "
                      "slowly toward a breaking point. 70 BPM, minor. Sparse enough for a spoken voice on top."),
    "defiant_rise": ("defiant", "Instrumental only, no vocals, no singing. Defiant, powerful orchestral build about 90 seconds long: low strings "
                     "ostinato and war drums rising from darkness, brass entering with a proud, unbreakable theme, a huge cathartic peak after "
                     "the halfway point, then a firm, noble resolution. 80 BPM, B-flat minor. Under a spoken voice."),
    "tender_strings": ("tender", "Instrumental only, no vocals, no singing. Tender, bittersweet string quartet and piano about 90 seconds long, "
                       "like an old letter read by candlelight: warm cello and viola, a fragile violin melody, gentle and nostalgic, slowly "
                       "brightening. 60 BPM, A-flat major. Under a spoken voice."),
}
H = lambda: {"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"}


def generate(name, prompt):
    r = requests.post(f"{BASE}/interactions", headers=H(), timeout=120, json={"model": CFG["models"]["music"], "input": prompt, "background": True})
    if r.status_code == 400 and "background" in r.text:
        r = requests.post(f"{BASE}/interactions", headers=H(), timeout=400, json={"model": CFG["models"]["music"], "input": prompt})
    r.raise_for_status()
    j = r.json()
    for _ in range(90):
        if j.get("status") in ("completed", "failed", "cancelled"): break
        time.sleep(5)
        j = requests.get(f"{BASE}/interactions/{j['id']}", headers=H(), timeout=30).json()
    if j.get("status") != "completed": raise RuntimeError(f"{name}: {j.get('status')} {str(j.get('error'))[:300]}")
    charge_usd(0.08)
    audio = [c for s in j.get("steps", []) for c in s.get("content", []) if c.get("type") == "audio" and c.get("data")]
    if not audio: raise RuntimeError(f"{name}: no audio in the answer")
    raw = base64.b64decode(audio[-1]["data"])
    src = ROOT / f"assets/music/{name}.src"
    src.write_bytes(raw)
    dst = ROOT / f"assets/music/{name}.wav"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(src), "-ar", "48000", "-ac", "2", str(dst)], check=True)
    src.unlink()
    return dst


if __name__ == "__main__":
    names = sys.argv[1:] or list(TRACKS)
    lib = load(ROOT / "assets/music/library.json", {})
    for n in names:
        if (ROOT / f"assets/music/{n}.wav").exists(): continue
        mood, prompt = TRACKS[n]
        try:
            p = generate(n, prompt)
            lib[n] = {"mood": mood, "file": p.name, "prompt": prompt, "source": "Lyria (Google), generated for this channel"}
            save(ROOT / "assets/music/library.json", lib)
            log(f"music: {n} done")
        except Exception as e:
            log(f"music: {n} failed: {e}")
