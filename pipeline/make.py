"""Script -> finished video: AI paintings, narration, timing, picture, sound. Every stage is saved, so a re-run only redoes what changed.
python -m pipeline.make out/<folder>     (the folder holds script.json)"""
import json, pathlib, subprocess, sys
from . import art, compose, sound, stage, toon, voice
from .core import *


def make(out, script=None, workers=None):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    script = script or load(out / "script.json")
    drawn = script.get("look") == "toon"
    if not drawn: script = art.resolve(script, out)      # the drawn look needs no paintings
    save(out / "script.json", script)
    lines = [L["say"].strip() for L in script["lines"]]
    vo = load(out / "voice.json")
    opening = script.get("opening_speed", 1.0)
    if not vo or vo.get("lines") != lines or vo.get("opening", 1.0) != opening:
        log("narration")
        if not vo or vo.get("lines") != lines:              # a new opening speed alone reuses the paid take
            for p in out.glob("voice_raw*.wav"): p.unlink()
        vo = voice.narrate(lines, out, [], voice=script.get("voice"), opening=opening, kinds=[L.get("kind") for L in script["lines"]])
        vo.update(lines=lines, opening=opening)
        save(out / "voice.json", vo)
    voice._model.clear()
    spec, cues, climax, spans = compose.build(script, vo, toon.plan(script, vo, out) if drawn else None)
    save(out / "spec.json", spec)
    save(out / "cues.json", cues)
    log(f"sound ({len(cues)} cues)")
    snd = sound.mix(out / "voice.wav", cues, spec["duration"], out, script.get("music_mood", "brooding"), script.get("seed", 0), climax,
                    script.get("avoid_music", ()), spans)
    log(f"picture ({spec['duration']:.1f}s)")
    stage.frames(spec, out, workers, log)
    sound.mux(out / "silent.mp4", out / "mix.wav", out / "video.mp4")
    (out / "silent.mp4").unlink()
    times = [(s["s"] + s["e"]) / 2 for s in spec["shots"]] + ([spec["hammer"]["t"] + .25] if spec.get("hammer") else [])
    stage.stills(spec, sorted(times), out / "stills", sheet=out / "sheet.jpg", cols=5, scale=.34)
    log(f"done: {out / 'video.mp4'}")
    return {"duration": spec["duration"], "climax": climax, **snd}


def remix(out, script, avoid):
    """New music under the same picture and narration (after a copyright claim): no paid calls, no re-render."""
    out = pathlib.Path(out)
    vo = load(out / "voice.json")
    spec, cues, climax, spans = compose.build(script, vo, toon.plan(script, vo, out) if script.get("look") == "toon" else None)
    snd = sound.mix(out / "voice.wav", cues, spec["duration"], out, script.get("music_mood", "brooding"), script.get("seed", 0), climax,
                    tuple(script.get("avoid_music", ())) + tuple(avoid), spans)
    silent = out / "silent.mp4"
    subprocess.run([voice.FF, "-y", "-loglevel", "error", "-i", str(out / "video.mp4"), "-an", "-c:v", "copy", str(silent)], check=True)
    sound.mux(silent, out / "mix.wav", out / "video.mp4")
    silent.unlink()
    log(f"new music: {snd['music']}")
    return {"duration": spec["duration"], "climax": climax, **snd}


if __name__ == "__main__":
    print(make(sys.argv[1]))
