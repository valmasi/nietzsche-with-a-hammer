import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from pipeline import qa
from pipeline.core import load, save, log
for d in sys.argv[1:]:
    out = pathlib.Path(d); s = load(out / "script.json"); spec = load(out / "spec.json")
    bad, v = qa.gate(out, s, spec["duration"])
    save(out / "review.json", {"blockers": bad, **v})
    log(f"{out.name}: viewer {v['score']} hook {v['hook']} clarity {v['clarity']} sync {v['sync']} audio {v['audio']} emotion {v['emotion']} | blockers {bad}")
    for x in v["problems"]: log(f"   {x['severity']} {x['time']}: {x['issue'][:160]}")
    for x in v.get("engine_ideas", []): log(f"   idea: {x[:160]}")
