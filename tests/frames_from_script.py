"""Contact sheet from a real script with fake timings (no paid calls): python tests/frames_from_script.py out/<folder>"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from pipeline import compose, stage
out = pathlib.Path(sys.argv[1]); script = json.load(open(out / "script.json", encoding="utf8"))
words, t = [], .12
for li, L in enumerate(script["lines"]):
    for w in L["say"].split(): words.append({"w": w, "s": round(t, 2), "e": round(t + .3, 2), "li": li}); t += .36
    t += .3
spec, cues, climax, spans = compose.build(script, {"words": words})
ts = [(s["s"] + s["e"]) / 2 for s in spec["shots"]] + [0.0] + ([spec["hammer"]["t"] + .3] if spec["hammer"] else [])
stage.stills(spec, sorted(ts), out / "preview", sheet=out / "preview.jpg", cols=6, scale=.28)
print(out / "preview.jpg")
