"""The playbook's evidence is counted in code, and small or noisy groups never become rules. Run: python -m pytest -q tests/test_learn.py"""
from pipeline import learn


def _run(monkeypatch, videos):
    """videos: (format, score) pairs."""
    hist = [{"id": str(i), "format": f, "hook_type": "you", "music_mood": "brooding", "slot": "2026-12-01T16:07:00+00:00", "seconds": 45}
            for i, (f, _) in enumerate(videos)]
    monkeypatch.setattr(learn, "history", lambda: hist)
    ev = learn.evidence({}, {str(i): s for i, (_, s) in enumerate(videos)})
    return {r["group"]: r for r in ev if r["dim"] == "format"}


def test_three_bad_videos_prove_nothing(monkeypatch):
    r = _run(monkeypatch, [("life", .1)] * 3 + [("hammer", .8), ("hammer", .7)] * 5)
    assert r["life"]["verdict"] == "TOO FEW" and r["life"]["n"] == 3


def test_noise_is_not_a_rule(monkeypatch):
    r = _run(monkeypatch, [("life", x / 10) for x in range(1, 9)] + [("hammer", x / 10 + .05) for x in range(1, 9)])
    assert r["life"]["verdict"] == r["hammer"]["verdict"] == "NO CLEAR DIFFERENCE"


def test_real_gap_is_clear(monkeypatch):
    r = _run(monkeypatch, [("life", .8), ("life", .7)] * 5 + [("hammer", .2), ("hammer", .3)] * 5)
    assert r["life"]["verdict"] == "CLEAR better" and r["hammer"]["verdict"] == "CLEAR worse"
