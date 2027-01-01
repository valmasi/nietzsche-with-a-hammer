"""The drawn look: valid shots only, nothing on screen that the script does not say, and the day's three kinds never overlap.
Run: python -m pytest -q tests/test_toon.py"""
import datetime as dt, re
from pipeline import compose, main, toon
from pipeline.core import ROOT

SCRIPT = {"look": "toon", "lines": [
    {"say": "You think you are free.", "kind": "line", "em": ["free"]},
    {"say": "In eighteen eighty-nine, in Turin, Nietzsche broke down.", "kind": "line"},
    {"say": "What does not kill me makes me stronger.", "kind": "quote", "sid": "GD-Sprueche-8", "hammer": True},
    {"say": "He had carried that sentence through ten long years of pain, alone, and almost nobody had ever read it.", "kind": "line"},
    {"say": "So what are you free for?", "kind": "line"}]}


def _vo():
    words, t = [], .12
    for li, L in enumerate(SCRIPT["lines"]):
        for w in L["say"].split(): words.append({"w": w, "s": round(t, 2), "e": round(t + .3, 2), "li": li}); t += .4
        t += .3
    return {"words": words}


def _clean(*raw): return toon.clean([dict(r, i=i) for i, r in enumerate(raw)], SCRIPT, toon.slots(SCRIPT, _vo()))


def test_slots_cover_everything_and_split_long_lines():
    sl = toon.slots(SCRIPT, _vo())
    assert sl[0]["s"] == 0 and all(a["e"] == b["s"] for a, b in zip(sl, sl[1:]))
    assert [x["li"] for x in sl] == [0, 1, 2, 3, 3, 4]


def test_nothing_unsaid_reaches_the_screen():
    s = _clean({"type": "map", "places": ["Turin"]}, {"type": "map", "places": ["Rome", "Turin"], "set": "piazza"}, {"type": "slam", "text": "1889"},
               {"type": "bust", "set": "hall", "who": ["wagner"], "label": "Basel · 1869"}, {"type": "slam", "text": "FREEDOM"}, {"type": "slam", "text": "FREE"})
    assert s[0]["type"] == "wide"                                        # no map under the hook
    assert s[1]["places"] == ["Turin"]                                   # Rome is never mentioned
    assert "text" not in s[2] and "text" not in s[4]                     # no big text under a quote card, no words he does not say
    assert s[3]["who"] == ["man"] and "label" not in s[3]                # Wagner and Basel are not in this story
    assert s[5]["text"] == "FREE"


def test_years_spoken_as_words():
    assert toon.said("Turin · 1889", "in eighteen eighty-nine, in Turin") and not toon.said("1888", "in eighteen eighty-nine")
    assert toon.said("1900", "nineteen hundred")


def test_worlds_stay_apart_and_shots_change():
    s = _clean(*[{"type": "bust", "set": "street", "who": ["you"]}] * 6)
    assert all(x["set"] not in toon.OLD for x in s)
    assert all((a["type"], a["set"]) != (b["type"], b["set"]) for a, b in zip(s, s[1:]))


def test_a_silent_director_still_gives_a_film():
    s = toon.clean([], SCRIPT, toon.slots(SCRIPT, _vo()))
    spec, cues, *_ = compose.build(SCRIPT, _vo(), s)
    assert spec["shots"][0]["s"] == 0 and all("s" in x and "e" in x for x in spec["shots"])
    assert len(spec["shots"]) == 6 and spec["shots"][-1]["e"] == spec["duration"] and not any("img" in x for x in spec["shots"])


def test_engine_knows_every_name():
    js = (ROOT / "engine/toon.js").read_text(encoding="utf8") + (ROOT / "engine/toon_sets.js").read_text(encoding="utf8")
    for names, at in ((toon.SETS, "SETS = {"), (toon.PROPS, "const PROPS = {"), (toon.CAST, "const CAST = {"), (toon.HANDS, "const HANDS = {"), (toon.POSES, "const POSE = {"),
                      (toon.MOODS, "const MOOD = {"), (toon.CAMS, "const CAM = {"), ([h for h in toon.HOLD if h != "none"], "const PROPMINI = {")):
        block = js[js.index(at):]; block = block[:block.index("\n};")] if "\n};" in block else block
        for n in names: assert re.search(rf"\b{n}: [\{{\[(c]", block), f"{n} is missing in {at}"
    for p in toon.PLACES: assert f"'{p}': [" in js


def test_three_kinds_a_day_every_slot_in_turn(monkeypatch):
    monkeypatch.setitem(main.CFG, "experiment", {"enabled": True, "opening_speed": 1.2, "animated": True}); monkeypatch.setitem(main.CFG["publish"], "per_day", 3)
    seen = set()
    for d in range(3):
        day = dt.date(2026, 12, 30) + dt.timedelta(days=d)
        kinds = ["fast" if main.opening_speed(day, k) > 1 else main.look(day, k) for k in range(3)]
        assert sorted(kinds) == ["fast", "painting", "toon"]
        assert all(main.look(day, k) == "painting" for k in range(3) if main.opening_speed(day, k) > 1)
        seen |= {(k, x) for k, x in enumerate(kinds)}
    assert len(seen) == 9
