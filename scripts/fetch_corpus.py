"""Downloads Nietzsche's German works from Nietzsche Source (eKGWB, the digital critical edition) and splits them into
numbered sections -> data/corpus/<SIGLUM>.json  {section id: German text}.

The corpus is only used to CHECK quotes word for word (it stays out of git: the edition's reuse licence is unclear).
Nietzsche's German text itself is in the public domain; the channel's English is its own translation.
python scripts/fetch_corpus.py [SIGLA...]"""
import html, json, pathlib, re, sys, time
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data/corpus"
BOOKS = {   # siglum: (English title, year)
    "GT": ("The Birth of Tragedy", 1872), "MA": ("Human, All Too Human", 1878), "VM": ("Assorted Opinions and Maxims", 1879),
    "WS": ("The Wanderer and His Shadow", 1880), "M": ("Daybreak", 1881), "FW": ("The Gay Science", 1882),
    "Za": ("Thus Spoke Zarathustra", 1883), "JGB": ("Beyond Good and Evil", 1886), "GM": ("On the Genealogy of Morals", 1887),
    "WA": ("The Case of Wagner", 1888), "GD": ("Twilight of the Idols", 1888), "AC": ("The Antichrist", 1888),
    "EH": ("Ecce Homo", 1888), "NW": ("Nietzsche contra Wagner", 1888), "DD": ("Dionysian Dithyrambs", 1888),
    "DS": ("Untimely Meditations I", 1873), "HL": ("Untimely Meditations II: On the Use and Abuse of History", 1874),
    "SE": ("Untimely Meditations III: Schopenhauer as Educator", 1874),
}


def clean(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S)
    s = re.sub(r'<div[^>]*class="footnotes".*?</div>', " ", s, flags=re.S)
    s = re.sub(r"<span class=\"[^\"]*hidden[^\"]*\".*?</span>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def fetch(sig):
    for first in (f"{sig}-1", f"{sig}-Vorrede-1", f"{sig}-I-1", f"{sig}"):
        r = requests.get(f"http://www.nietzschesource.org/eKGWB/{first}/print", timeout=120)
        if r.ok and r.text.count('<a name="eKGWB/') > 3: break
    else:
        raise RuntimeError(f"{sig}: no text found")
    r.encoding = "utf-8"
    parts = re.split(r'<a name="eKGWB/([^"]+)"\s*/>', r.text)
    secs = {}
    for k in range(1, len(parts) - 1, 2):
        sid, body = parts[k], clean(parts[k + 1])
        if body: secs[sid] = body
    return secs


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for sig in sys.argv[1:] or BOOKS:
        p = OUT / f"{sig}.json"
        if p.exists(): continue
        try:
            secs = fetch(sig)
            p.write_text(json.dumps(secs, ensure_ascii=False, indent=0), encoding="utf8")
            print(sig, len(secs), "sections", sum(map(len, secs.values())), "chars")
        except Exception as e:
            print(sig, "failed:", e)
        time.sleep(2)                       # be polite to a small academic server
    (OUT / "books.json").write_text(json.dumps(BOOKS, ensure_ascii=False, indent=1), encoding="utf8")
