"""The faster-opening test: one video a day, every slot in turn, only the opening changes. Run: python -m pytest -q tests/test_opening.py"""
import datetime as dt
import numpy as np
import pytest
from pipeline import learn, main, voice

LINES = ["one two", "three four", "five six", "seven eight"]
WORDS = [{"w": w, "li": i // 2, "s": s, "e": s + .8} for i, (w, s) in enumerate(zip("one two three four five six seven eight".split(), [0, 1, 4, 5, 8, 9, 12, 13]))]
AUDIO = (np.sin(np.arange(14 * voice.SR) * .05) * .3).astype(np.float32)


def test_switched_off_means_only_normal_videos():
    """The owner's choice since 2027-01-01: one normal video a day."""
    assert main.CFG["publish"]["per_day"] == 1
    for d in range(7):
        day = dt.date(2027, 1, 2) + dt.timedelta(days=d)
        assert [s.hour for s in main.slots_for(day)] == [16]
        assert main.opening_speed(day, 0) == 1.0 and main.look(day, 0) == "painting"


def test_one_a_day_and_every_slot_in_turn(monkeypatch):
    n = 3
    monkeypatch.setitem(main.CFG, "experiment", {"enabled": True, "opening_speed": 1.2, "animated": True}); monkeypatch.setitem(main.CFG["publish"], "per_day", n)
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


def _report(monkeypatch, tmp_path, n, fast, slow, drawn=.7):
    hist, M = [], {}
    for i in range(3 * n):
        k = i % 3
        hist.append({"id": str(i), "opening_speed": 1.2 if k == 1 else 1.0, "look": "toon" if k == 2 else "painting", "status": "scheduled"})
        M[str(i)] = {"ret": {"3": 1.2, "6": 1.0, "12": (slow, fast, drawn)[k] + (i // 3 % 4) * .01}, "yt": {"views": 100, "averageViewPercentage": 60 + i // 3 % 5}}
    monkeypatch.setattr(learn, "history", lambda: hist); monkeypatch.setattr(learn, "TEST", tmp_path / "o.md")
    return learn.daily_test(M)


def test_report(monkeypatch, tmp_path):
    assert "Faster opening: too early: 4 videos against 4 normal" in _report(monkeypatch, tmp_path, 4, .9, .5)
    r = _report(monkeypatch, tmp_path, 12, .9, .5, .3)
    assert "Faster opening: at 12 s: CLEAR better" in r and "Drawn cartoon: at 12 s: CLEAR worse" in r and "watched %: no clear difference" in r
    assert "CLEAR" not in _report(monkeypatch, tmp_path, 12, .7, .7, .7)
    assert "too early: 0 videos" in _report(monkeypatch, tmp_path, 0, 0, 0)
