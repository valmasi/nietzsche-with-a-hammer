"""Write one script without rendering: python scripts/write_one.py <format> <topic id> <out folder>"""
import pathlib, sys, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from pipeline import writer
from pipeline.core import save, log, spent
fmt, topic, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
s = writer.write(fmt, topic)
s["seed"] = abs(hash(out.name)) % 97
save(out / "script.json", s)
for i, L in enumerate(s["lines"]):
    print(f"{i:2} [{L['kind']:5}] {'H ' if L['hammer'] else '  '}{L['say']}  | {L.get('art', '-')} {L.get('move')} em={L['em']}")
print("TITLE:", s["title"]); print("cost this run: $%.3f" % spent["usd"])
