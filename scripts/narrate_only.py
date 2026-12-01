import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from pipeline import voice
from pipeline.core import load, save, log
out = pathlib.Path(sys.argv[1]); s = load(out / "script.json")
lines = [L["say"].strip() for L in s["lines"]]
vo = voice.narrate(lines, out, [], voice=s.get("voice")); vo["lines"] = lines; save(out / "voice.json", vo)
log(f"{out.name}: {vo['duration']:.1f}s, match {vo['match']:.0%}")
