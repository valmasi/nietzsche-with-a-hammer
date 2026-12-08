"""Named portraits only under narration that names the sitter (the 6-8 Dec 2026 held videos showed Schopenhauer as Nietzsche
and Clara Bruckmann-Böcklin as Franz Overbeck). Run: python -m pytest -q tests/test_portraits.py"""
from pipeline import art, writer

LIB = art.library()
SCHOP, NIETZ, CLARA, SISTER, LANDSCAPE = "ba045253d2", "2e14f4e95e", "80a6a98699", "b50cf9f103", "d7324049c2"


def test_labels():
    cat = {c["id"]: c for c in art.catalogue()}
    assert cat[SCHOP]["nietzsche"] is False and "Schopenhauer" in cat[SCHOP]["who"]
    assert cat[NIETZ]["nietzsche"] is True
    assert "PORTRAIT OF ARTHUR SCHOPENHAUER" in writer._catalogue_text()


def test_names_sitter():
    assert not art.names_sitter(LIB[SCHOP], "Years later, the pastor's son wrote the words that broke Europe.")
    assert art.names_sitter(LIB[SCHOP], "He read Schopenhauer and could not sleep.")
    assert not art.names_sitter(LIB[CLARA], "His friend Franz Overbeck came to Turin.")
    assert art.names_sitter(LIB[SISTER], "His sister took control of his notes.")
    assert art.names_sitter(LIB[NIETZ], "Anything at all.")
    assert art.names_sitter(LIB[LANDSCAPE], "Anything at all.")


def _script(lines):
    return {"lines": lines}


def test_clean_drops_wrong_portrait():
    b = {"format": "life", "quotes": {}}
    lines = [{"say": "One man broke the mind of Europe.", "art": NIETZ},
             {"say": "Years later, the pastor's son wrote the words that broke Europe.", "art": SCHOP},
             {"say": "He read Schopenhauer in a single night.", "art": LANDSCAPE},
             {"say": "Schopenhauer had taught him that the will suffers.", "art": SCHOP + "x"}]
    s, _ = writer.clean(b, _script(lines))
    arts = [L.get("art") for L in s["lines"]]
    assert arts[0] == NIETZ and arts[1] is None and arts[2] == LANDSCAPE


def test_clean_keeps_named_portrait_over_its_span():
    b = {"format": "life", "quotes": {}}
    lines = [{"say": "One man broke the mind of Europe.", "art": NIETZ},
             {"say": "His teacher was a gloomy old man.", "art": SCHOP},
             {"say": "Arthur Schopenhauer said the will only suffers."}]
    s, _ = writer.clean(b, _script(lines))
    assert s["lines"][1].get("art") == SCHOP
