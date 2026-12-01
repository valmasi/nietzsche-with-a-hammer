"""Engine check without paid calls: a hand script with fake word timings -> spec -> contact sheet."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from pipeline import compose, stage
from pipeline.core import save
script = {"lines": [
  {"say": "He wrote this months before his mind broke.", "em": ["broke"], "art": "2e14f4e95e", "move": "push", "grade": "mono", "fx": "dust"},
  {"say": "Turin, eighteen eighty-eight. A man alone, writing faster than ever.", "art": "0962ed722b", "move": "rise", "fx": "dust"},
  {"say": "What does not kill me makes me stronger.", "kind": "quote", "sid": "GD-Sprueche-8", "em": ["stronger"], "hammer": True,
   "art": "f45f6c938e", "move": "pan_r", "grade": "night", "fog": .5},
  {"say": "Not a slogan. A scar.", "em": ["scar"], "art": "d789331044", "move": "pull", "fx": "embers", "grade": "ember"},
]}
words, t = [], .12
for li, L in enumerate(script["lines"]):
    for w in L["say"].split():
        words.append({"w": w, "s": round(t, 2), "e": round(t + .3, 2), "li": li}); t += .36
    t += .35
spec, cues, climax, spans = compose.build(script, {"words": words})
out = pathlib.Path("out/test"); save(out / "spec.json", spec)
ts = [float(x) for x in sys.argv[1:]] or [0, 1.2, 3.0, 4.5, 6.5, 7.2, 8.0, 8.8, 9.4, 10.5, 12.0, spec["duration"] - .3]
stage.stills(spec, ts, out / "stills", sheet=out / "sheet.jpg", cols=6, scale=.3)
print(out / "sheet.jpg", spec["duration"], climax)
