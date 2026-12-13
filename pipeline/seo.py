"""Search hashtags and tags for a video, chosen from what the video is actually about (so people searching #psychology,
#existentialism, #selfimprovement... land on it). Free and deterministic: a curated list of hashtags people really search,
each earned only by words in the title, description, tags, spoken lines or the quotes' themes. Never a hashtag the video
doesn't deserve (no #stoicism: Nietzsche mocked the Stoics; no #mentalhealth: this is philosophy, not advice).

YouTube: the first 3 hashtags of the description show above the title; more than 15 and YouTube ignores them all."""
import json, re
from .core import ROOT

# hashtag -> words that earn it (matched as whole words / phrases, lowercase). Order = priority when scores tie.
TAGS = {
    "psychology":      ["psychology", "psychological", "mind", "ego", "resentment", "ressentiment", "guilt", "shame", "envy", "fear",
                        "self-deception", "deceive", "human nature", "instinct", "instincts", "emotion", "emotions", "belief", "beliefs",
                        "conviction", "convictions", "pity", "revenge", "habit", "habits", "subconscious", "motives", "vanity"],
    "selfimprovement": ["self-overcoming", "overcoming", "overcome", "growth", "grow", "become", "becoming", "discipline", "change",
                        "better", "transformation", "potential", "comfortable", "comfort", "improve", "fix yourself", "self-help", "yourself"],
    "existentialism":  ["existentialism", "existential", "existence", "meaning", "meaningless", "absurd", "nihilism", "god is dead",
                        "death of god", "authenticity", "abyss", "eternal recurrence", "void", "emptiness"],
    "mindset":         ["strength", "strong", "resilience", "courage", "adversity", "stronger", "will to power", "hardship", "struggle"],
    "nihilism":        ["nihilism", "nihilist", "meaningless", "nothing matters", "emptiness", "void", "last man"],
    "meaningoflife":   ["meaning", "purpose", "why live", "reason to live", "no reason", "meaning of life"],
    "overthinking":    ["overthinking", "overthink", "rumination", "ruminate", "worry", "worrying", "anxiety", "anxious"],
    "happiness":       ["happy", "happiness", "contentment", "content", "pleasure", "joy", "last man"],
    "wisdom":          ["wisdom", "wise", "lesson", "lessons", "read this when", "advice"],
    "morality":        ["morality", "moral", "morals", "good and evil", "ethics", "ethical", "values", "revaluation", "slave morality",
                        "master morality", "moral facts", "sin", "guilt"],
    "religion":        ["god", "christianity", "christian", "faith", "religion", "church", "pastor", "priest", "jesus", "sin"],
    "loneliness":      ["alone", "lonely", "loneliness", "solitude", "isolation", "isolated"],
    "suffering":       ["suffering", "suffer", "pain", "painful", "hurt", "tragedy"],
    "amorfati":        ["amor fati", "love your fate", "fate"],
    "ubermensch":      ["overman", "übermensch", "ubermensch", "superman", "zarathustra"],
    "truth":           ["truth", "lies", "lie", "lying", "honesty", "honest", "facts", "interpretations"],
    "forgiveness":     ["forgive", "forgiveness", "forgiving", "regret"],
    "history":         ["1844", "1869", "1870", "1879", "1889", "1900", "war", "professor", "basel", "turin", "nazis", "nazi", "sister",
                        "elisabeth", "wagner", "lou", "salomé", "salome", "nurse", "madness", "collapse"],
    "books":           ["book", "books", "reading", "read slowly", "reader", "readers", "writing", "write", "author"],
    "music":           ["music", "dance", "dancing", "wagner", "song"],
    "creativity":      ["art", "artist", "artists", "creativity", "creative", "creator", "chaos"],
    "darkpsychology":  [],   # never earned automatically: it promises manipulation tricks this channel does not teach
}
NEVER = {"darkpsychology", "stoicism", "mentalhealth", "therapy"}
FORMAT_TAGS = {"never_said": ["philosophyquotes", "fakequotes"], "read_when": ["philosophyquotes", "lifelessons"],
               "hammer": ["philosophyquotes"], "life": ["history", "history"], "misunderstood": []}
SPOKEN = {"selfimprovement": "self improvement", "meaningoflife": "meaning of life", "amorfati": "amor fati", "philosophyquotes": "philosophy quotes",
          "fakequotes": "fake quotes", "lifelessons": "life lessons"}
ALWAYS_FIRST, ALWAYS_LAST = ["nietzsche"], ["philosophy", "shorts"]
BASE_TAGS = ["nietzsche", "friedrich nietzsche", "nietzsche quotes", "philosophy", "philosophy shorts"]


def _themes(sids):
    try: bank = json.load(open(ROOT / "data" / "quotes.json", encoding="utf8"))
    except Exception: return []
    return [t for s in sids or [] for t in bank.get(s, {}).get("themes", [])]


def _text(s):
    lines = " ".join(L.get("say", "") for L in s.get("lines", []))
    parts = [s.get("title", ""), s.get("description", ""), " ".join(s.get("tags", [])), lines,
             str(s.get("topic", "")), str(s.get("topic_id", "")).replace("_", " ")]
    clean = lambda x: " " + re.sub(r"[^a-zäöüéß0-9\- ]", " ", x.lower()) + " "
    return clean(" ".join(parts)), clean(" | ".join(_themes(s.get("sids"))))


def pick(s, n=5):
    """The best n topic hashtags for a script/video dict (title, description, tags, lines, sids, format, topic_id)."""
    (text, themes), title = _text(s), " " + re.sub(r"[^a-z0-9\- ]", " ", s.get("title", "").lower()) + " "
    score = {}
    for tag, words in TAGS.items():
        if tag in NEVER: continue
        sc = 0.0
        for w in words:
            hits = len(re.findall(rf"(?<![a-z]){re.escape(w)}(?![a-z])", text))
            if hits: sc += 1 + min(hits - 1, 3) * .3 + (2.5 if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", title) else 0)
            if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", themes): sc += .5
        if sc: score[tag] = sc
    for t in FORMAT_TAGS.get(s.get("format"), []): score[t] = score.get(t, 0) + 1.2
    order = list(TAGS) + [t for v in FORMAT_TAGS.values() for t in v]
    best = sorted(score, key=lambda t: (-score[t], order.index(t) if t in order else 99))
    return best[:n]


def hashtags(s):
    """Description hashtag line: #nietzsche + the two most relevant first (YouTube shows the first 3 above the title)."""
    top = pick(s)
    seen, out = set(), []
    for t in ALWAYS_FIRST + top[:2] + ["philosophy"] + top[2:] + ["shorts"]:
        if t not in seen: seen.add(t); out.append(t)
    return out[:10]


def title(s, limit=70):
    """The title with the single most relevant topic hashtag added when it fits (a clickable hashtag search lands on it)."""
    t = s["title"].strip()
    if "#" in t: return t[:95]
    top = pick(s, 1)
    tag = f" #{top[0]}" if top else ""
    return (t + tag) if tag and len(t + tag) <= limit else t[:95]


def tags(s):
    """YouTube tags (search keywords): the writer's phrases + the base + the chosen topics spelled out. Under 450 chars."""
    out, seen = [], set()
    topics = [SPOKEN.get(t, t) for t in pick(s)]
    for t in BASE_TAGS + [x.strip().lower() for x in s.get("tags", []) if x.strip()] + topics + [f"nietzsche {t}" for t in topics[:3]]:
        if t and t not in seen and sum(len(x) + 1 for x in out) + len(t) < 450: seen.add(t); out.append(t)
    return out[:20]
