"""The faster-opening test: one video a day, every slot in turn, only the opening changes. Run: python -m pytest -q tests/test_opening.py"""
import datetime as dt
import numpy as np
import pytest
from pipeline import learn, main, voice

LINES = ["one two", "three four", "five six", "seven eight"]
WORDS = [{"w": w, "li": i // 2, "s": s, "e": s + .8} for i, (w, s) in enumerate(zip("one two three four five six seven eight".split(), [0, 1, 4, 5, 8, 9, 12, 13]))]
AUDIO = (np.sin(np.arange(14 * voice.SR) * .05) * .3).astype(np.float32)


def test_one_a_day_and_every_slot_in_turn():
    n = main.CFG["publish"]["per_day"]
    days = [[k for k in range(n) if main.opening_speed(dt.date(2026, 12, 29) + dt.timedelta(days=d), k) > 1] for d in range(n)]
    assert all(len(d) == 1 for d in days) and sorted(d[0] for d in days) == list(range(n))


def test_only_the_opening_is_faster():
    a, w, n = voice.quick_opening(AUDIO, WORDS, LINES, 1.2)
    assert n == 2                                                       # line 3 starts at 8 s
    cut = 6.9                                                           # middle of the silence after line 2
    assert len(a) / voice.SR == pytest.approx(14 - cut + cut / 1.2, abs=.05)
    assert w[3]["s"] == pytest.approx(5 / 1.2, abs=.01)
    assert w[5]["e"] - w[4]["s"] == pytest.approx(1.8, abs=.01)         # normal speed after the opening
    assert all(x["s"] <= y["s"] for x, y in zip(w, w[1:]))


def test_nietzsches_words_keep_their_pace():
    assert voice.quick_opening(AUDIO, WORDS, LINES, 1.2, ["line", "quote", "line", "line"])[2] == 1


def test_normal_speed_changes_nothing():
    a, w, n = voice.quick_opening(AUDIO, WORDS, LINES, 1.0)
    assert a is AUDIO and w is WORDS and n == 0


def _report(monkeypatch, tmp_path, n, fast, slow):
    hist, M = [], {}
    for i in range(2 * n):
        sp = 1.2 if i % 2 else 1.0
        hist.append({"id": str(i), "opening_speed": sp, "status": "scheduled"})
        r = (fast if i % 2 else slow) + (i // 2 % 4) * .01
        M[str(i)] = {"ret": {"3": 1.2, "6": 1.0, "12": r}, "yt": {"views": 100, "averageViewPercentage": 60}}
    monkeypatch.setattr(learn, "history", lambda: hist); monkeypatch.setattr(learn, "OPENING", tmp_path / "o.md")
    return learn.opening_test(M)


def test_report(monkeypatch, tmp_path):
    assert _report(monkeypatch, tmp_path, 4, .9, .5).startswith("Too early: 4 faster and 4 normal")
    assert "keeps MORE" in _report(monkeypatch, tmp_path, 12, .9, .5)
    assert _report(monkeypatch, tmp_path, 12, .7, .7).startswith("No clear difference")
    assert _report(monkeypatch, tmp_path, 0, 0, 0).startswith("Too early: 0 faster")
