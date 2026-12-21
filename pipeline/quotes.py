"""The quote bank: only words Nietzsche really wrote, checked against the German critical edition, in the channel's own translation.
python -m pipeline.quotes build      -> data/quotes.json from data/seeds.json (adds what is missing)
python -m pipeline.quotes check "German text" SECTION-ID"""
import difflib, json, re, sys, unicodedata
import concurrent.futures as cf
from .core import *

CORPUS = ROOT / "data/corpus"
QUOTES = ROOT / "data/quotes.json"
FAKES = ROOT / "data/fakes.json"
BOOKS = {"GT": ("The Birth of Tragedy", 1872), "MA": ("Human, All Too Human", 1878), "VM": ("Assorted Opinions and Maxims", 1879),
         "WS": ("The Wanderer and His Shadow", 1880), "M": ("Daybreak", 1881), "FW": ("The Gay Science", 1882),
         "Za": ("Thus Spoke Zarathustra", 1883), "JGB": ("Beyond Good and Evil", 1886), "GM": ("On the Genealogy of Morals", 1887),
         "WA": ("The Case of Wagner", 1888), "GD": ("Twilight of the Idols", 1888), "AC": ("The Antichrist", 1888),
         "EH": ("Ecce Homo", 1888), "NW": ("Nietzsche contra Wagner", 1888), "DD": ("Dionysian Dithyrambs", 1888),
         "DS": ("Untimely Meditations I", 1873), "HL": ("On the Use and Abuse of History for Life", 1874), "SE": ("Schopenhauer as Educator", 1874)}
_C = {}


def corpus():
    if not _C:
        for p in CORPUS.glob("*.json"):
            if p.name != "books.json": _C.update(load(p))
    return _C


def book(sid):
    return BOOKS.get(sid.split("-")[0], (sid.split("-")[0], None))


def fold(s):
    """Spelling-tolerant form: Nietzsche's 1880s spelling (Thür, nöthig, giebt) vs modern; quotes, dashes, case."""
    s = unicodedata.normalize("NFKC", s).lower()
    s = s.replace("ß", "ss").replace("th", "t").replace("ie", "i").replace("ae", "ä").replace("oe", "ö").replace("ue", "ü")
    s = re.sub(r"[^a-zäöü0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def found(german, sid):
    """How much of the German quote is in that section, word for word (1.0 = all of it, in order)."""
    sec = corpus().get(sid)
    if not sec: return 0.0
    a, b = fold(german).split(), fold(sec).split()
    if not a: return 0.0
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    blocks = sm.get_matching_blocks()
    return sum(n for _, _, n in blocks) / len(a)


SCHEMA = S({"german": STR, "english": STR, "cite": STR, "short": STR, "themes": A(STR), "context": STR,
            "translation_notes": STR})
BUILD = """You prepare one quotation for a channel that quotes Nietzsche ACCURATELY. Below is one section of his German text
(critical edition, original 1880s spelling) and a hint of the famous line people know from it.

1. german: copy the famous passage EXACTLY, character for character, from the section (one to three sentences, keep his spelling and punctuation;
   you may drop words only with an ellipsis …). Never modernise or paraphrase the German.
2. english: your own faithful, modern, powerful English translation of exactly that German (do not copy any published translation word for word;
   keep his meaning, his images and his punch; no added ideas).
3. short: the strongest 4-14 words of your English (for on-screen hooks), still faithful.
4. cite: English citation, e.g. "Twilight of the Idols (1888), Maxims and Arrows §8" or "Thus Spoke Zarathustra (1883), Prologue §5"
   or "Thus Spoke Zarathustra (1883), Part I, On Reading and Writing".
5. themes: 3-8 lowercase tags. 6. context: one sentence on where this sits in the book and what he meant (no invented facts).
7. translation_notes: any word that is hard to translate (e.g. Übermensch, Ressentiment) and the choice you made.

Book: {book}. Section id: {sid}. Hint: {hint}

SECTION TEXT:
{text}"""


def build():
    bank, todo = load(QUOTES, {}), []
    for sid, hint in load(ROOT / "data/seeds.json"):
        if sid in bank: continue
        if corpus().get(sid): todo.append((sid, hint))
        else: log(f"  no section {sid} in the corpus")

    def one(job):
        sid, hint = job
        title, year = book(sid)
        try:
            return ask(CFG["models"]["think"], BUILD.format(book=f"{title} ({year})", sid=sid, hint=hint, text=corpus()[sid][:12000]), SCHEMA, temperature=.3)[0]
        except Exception as e: log(f"  {sid}: {e}")

    with cf.ThreadPoolExecutor(6) as ex: answers = list(ex.map(one, todo))
    for (sid, _), d in zip(todo, answers):
        if not d: continue
        title, year = book(sid)
        score = found(d["german"], sid)
        if score < .97: log(f"  {sid}: German not found word for word ({score:.0%}), skipped"); continue
        d.update(sid=sid, book=title, year=year, verified=round(score, 3))
        bank[sid] = d
        save(QUOTES, bank)
        log(f"  {sid}: {d['short']}")
    log(f"quote bank: {len(bank)} verified quotes")
    return bank


def fakes(): return load(FAKES, [])


if __name__ == "__main__":
    if sys.argv[1] == "build": build()
    elif sys.argv[1] == "check": print(found(sys.argv[2], sys.argv[3]))
