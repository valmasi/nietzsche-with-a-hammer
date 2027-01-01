# Nietzsche With a Hammer — channel rules (read before changing anything)

Automated YouTube Shorts about Friedrich Nietzsche: his real words, what they mean, the life behind them.
Plan and research: docs/PLAN.md. Script rules (writer + critic read them): docs/SCRIPT_RULES.md.

## Truth (never break)
- Quotes only from data/quotes.json: each is checked word for word against the German critical edition (data/corpus, from
  nietzschesource.org, NOT in git) by `pipeline/quotes.py` and translated by the channel. Add quotes via data/seeds.json +
  `python -m pipeline.quotes build`. Kaufmann/Hollingdale/Ludovici translations are not public domain in the UK: never paste them.
- Fake quotes live in data/fakes.json with sources. Life facts live in data/topics.json with sources. Every script is fact-checked
  with Google Search (writer.fact_check) before rendering.
- Nietzsche gave no interviews and left no recordings: never invent either. No AI "Nietzsche voice", no photoreal AI Nietzsche.

## The drawn look (SWITCHED OFF by the owner 2027-01-01 after 2 public videos; do not use unasked)
- pipeline/toon.py plans one drawn shot per spoken line (a Gemini call, then `clean` enforces the rules); engine/toon.js holds the drawing kit
  and cast, engine/toon_sets.js the sets, props, map, shots and light. Everything is drawn in code: no AI images, no WebGL.
- Style: near-black outlines, flat fill + ONE shadow tone, a mood colour per set, vignette, light grain; every shot moves. Characters are our own.
- Truth: no person, place, year or word on screen that the narration does not say. Nietzsche never moves his mouth: the narrator speaks.
- New set/prop/person: add it in the JS and in the list in toon.py (tests/test_toon.py checks they match). The quote card sits mid-frame:
  keep faces above it (`card`). Test a film: `python -m pipeline.main --dry-run --count 1 --look toon`.

## The look (paintings: every video)
- Moving oil paintings: public-domain works from Wikimedia Commons (data/art.json keeps title, page URL, licence) + up to 3 AI
  oil paintings per video. Engine: engine/paint.js (WebGL depth parallax with Depth Anything V2 Small maps, depth fog, cold/amber
  grade, grain, vignette; particles; text). Small archival photos are shown as a print on a dark table (art.print_card).
- Text: hook in Cinzel at the top from frame 1 (keep it above faces), captions 1-3 words in Cinzel at y≈1290, quote cards in
  Cormorant italic with the German in faint Fraktur and the source in gold. Keep the bottom ~400 px clear of anything important.
- The hammer: once per video, on the heaviest word — shake, zoom punch, flash, molten cracks, signature sound (sound._hammer).
- Nietzsche's own words get a stone-room reverb on the same narrator (sound.quote_voice).
- Music: human-composed Kevin MacLeod tracks (CC BY, credited in each description; no AI music). A Content ID claim blocks any
  Short over 60 s worldwide: after each upload main.guard_claims watches for a block, retires the track (state/music_blocked.json),
  swaps the music (make.remix, no re-render) and re-uploads; the blocked copy stays private. "Hopes" was claimed 2026-12-16.

## Working on it
- Frames without paid calls: `python tests/frames_from_script.py out/<folder>` -> preview.jpg. Look before claiming a visual fix.
- Re-make a video from its folder: `python -m pipeline.make out/<folder>` (narration cached).
- Daily run: `python -m pipeline.main [--dry-run] [--count N] [--format F --topic T]`; all of a day's videos in one run,
  uploaded with YouTube publishAt for the slots in config/channel.yml.
- The Gemini key is shared with SongSpark, Plainly AI Daily and No Friction No Fire: respect the caps in config, never loop paid calls.
- Wikimedia throttles bulk downloads: one request a second, Special:Redirect URLs (scripts/fetch_art.py upgrade).
