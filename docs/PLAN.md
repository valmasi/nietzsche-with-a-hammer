# Nietzsche Shorts channel: research, design and plan

**Owner decisions (1 Dec 2026):**
- Name: **Nietzsche With a Hammer** (handle still to be checked)
- Look: **moving oil paintings**
- Pace: **2 a day for 2 weeks, then 4**
- Runs on a **public GitHub repo**

Written 1 Dec 2026 from three research passes: free assets on GitHub and the web, what works in philosophy Shorts, and voice and API prices. Labels: **[fact]** means checked on a source page; **[view]** means my judgement.

---

## 0. Four facts that shape everything

1. **Nietzsche never gave an interview, and no recording of his voice exists** (he collapsed in 1889 and died in 1900). Our material is his books, letters and notebooks, plus what people who knew him wrote down. We will never invent "Nietzsche said in an interview".
2. **About half the "Nietzsche quotes" online are fake or mistranslated.** For example, "those who were seen dancing were thought to be insane" is not his. Every quote must carry a book and section number and must be checked against the German original. A blocklist of known fakes comes from Wikiquote's "Misattributed" list and Quote Investigator. Getting the quotes right is our edge, and the "He Never Said That" format is built on it.
3. **Translation copyright [fact]:**
   - The Kaufmann and Hollingdale translations are still in copyright.
   - In the UK, these translations are public domain:
     - Common: *Zarathustra*, *Joyful Wisdom*.
     - Zimmern: *Beyond Good and Evil*, *Human, All Too Human*.
     - Samuel: *Genealogy*.
   - Ludovici (*Twilight*, *Antichrist*, *Ecce Homo*, *Letters*) is **not** public domain in the UK.
   - We will translate from the German ourselves (the German text is public domain). The German line also goes on screen, which adds authenticity.
4. **YouTube's "inauthentic content" rule [fact].** An AI slideshow of quotes read aloud over music is exactly what YouTube demonetises: "readings of other materials" and "template" content. Every video therefore needs:
   - **original interpretation or a story**
   - **rotating formats**
   - **one consistent narrator**
   - **sources on screen**
   - **no photoreal fake Nietzsche**
   - **no fake "Nietzsche voice"**

The opportunity [fact]: no Nietzsche-only channel dominates. Nietzsche is the top topic of the big essay channels (Academy of Ideas' most-viewed video is about him), but on Shorts there are only small, low-effort quote pages.

---

## 1. Free assets we will use (all licences checked)

| Need | Choice | Licence / catch |
|---|---|---|
| Texts | German originals (Gutenberg, de.wikisource) + our own translation; UK-PD Common/Zimmern/Samuel as a cross-check | PD; eKGWB (nietzschesource.org) for checking only, reuse licence unclear |
| Fake-quote filter | Wikiquote "Misattributed/Disputed" + Quote Investigator | CC BY-SA (facts only) |
| Paintings | Art Institute of Chicago API (CC0), Met Open Access (CC0, new v1.1 search), Wikimedia Commons PD-Art (Caspar David Friedrich, Böcklin, Turner, Doré) | AIC images max ~1,686 px wide, so we upscale |
| Nietzsche himself | Real PD photos: Schultze 1882, Hartmann c.1875, Munch's 1906 portrait | PD |
| 2.5D camera | Depth Anything V2 **Small** (CPU, seconds per image) + our own displacement shader | Apache-2.0 (the larger models are non-commercial, so we avoid them) |
| Fonts | Cormorant Garamond (quotes), Cinzel (titles), UnifrakturMaguntia (German line), Anton/Inter (captions) | OFL |
| Music | Human-composed Kevin MacLeod tracks (incompetech.com, CC BY 4.0; assets/music/library.json), credited in every description. No AI music since 2026-12-14 (owner): YouTube stopped paying subscription royalties on fully AI-generated music on 4 Dec 2026 | Avoid PD classical *recordings*: Content ID makes false claims, and a claimed Short over 60 s is blocked |
| Sound effects | Synthesised in code (as in No Friction No Fire) + Freesound CC0 only; Sonniss GDC kept out of public repos | |
| Film look | Generated: ffmpeg grain, own .cube LUT (cold shadows, amber highlights), canvas dust/fog/embers | No licence risk |
| Word timing | faster-whisper / forced alignment (script text is known) | MIT |
| Borrowed ideas | MoneyPrinterTurbo (word-pop captions, batch manifest), ShortGPT (structured JSON edits) | MIT. Our own HTML/canvas renderer (from No Friction No Fire) is a better base than any of them. |

The renderer, upload code, learning loop, Cloudflare timer and YouTube OAuth app all come from the No Friction No Fire and Plainly AI Daily pipelines, so we do not build from zero.

---

## 2. Design: "Moving Oil Paintings"

**World:** dark Romantic oil paintings by Friedrich, Böcklin, Turner and Doré, slowly brought to life:
- a 2.5D depth camera push
- fog drifting between the depth layers
- embers or snow
- candle-flicker light
- film grain and a cold/amber grade

**Nietzsche himself:** appears only through his real photos and Munch's portrait, given depth and light, never as photoreal AI. Scenes no painting covers (Turin square, his room in Sils-Maria, the piano) are made as AI oil paintings in the same style (2–3 per video), so every video looks like one hand painted it.

**Signature, "philosophising with a hammer":** the subtitle of *Twilight of the Idols*.
- At the key line of every video, a hammer blow lands: a deep stone thud, a crack spreading across the painting, and the key word turning gold.
- It is the channel's brand moment, the way the ignite is for No Friction No Fire.

**The quote moment:**
- The German original fades in, in faint Fraktur, behind the English.
- The English appears in Cormorant italic ivory with one gold word.
- The source shows as a lower-third, e.g. *Twilight of the Idols (1888), Maxims §8*.
- Viewers see that it is real.

**Captions:** 1–3 words at a time, bold, in the upper-middle third. The top ~250 px and bottom ~400 px stay clear for the YouTube buttons.

**Retention rules:**
- Frame 1 is already moving and shows a 3–6 word hook. The first word is spoken at 0.0 s, with no logo or intro.
- The visual changes every 1.5–3 s using slow camera moves, not frantic cuts. This niche rewards a contemplative pace.
- A curiosity loop: ask in the hook, answer late.
- The last line runs into the first, so the Short loops.
- No "like and subscribe".
- [fact] Shorts under 60% viewed-vs-swiped rarely take off; the winners sit at 70–90%. That is our main number.

**Voice:**
- One consistent narrator: a deep, gravelly, intimate baritone. It is the channel's identity.
- Engine: Gemini 3.8 Flash TTS, either a prebuilt voice (Algenib, Charon, Orus, Alnilam) or a custom **Voice Design** voice from a description. Style goes in the style field and breaths/pauses as tags.
- I will send you 6 auditions to choose from.
- Nietzsche's own words get a different treatment: slower delivery, a touch of stone-room reverb and a low music drop, so the quote feels like a voice from 1888 without faking his voice.
- Optional upgrade if you prefer it after hearing both: ElevenLabs Creator ($22/month, ~£0.60/day). Blind tests put Gemini 3.8 TTS level with or ahead of ElevenLabs, so I don't expect we will need it.

---

## 3. Five formats in rotation (counters the "template" risk)

| Format | Length | Example hook |
|---|---|---|
| **The Hammer**: one real quote, what it really means, what it means for you | 35–55 s | "He wrote this months before his mind broke for good." |
| **He Never Said That**: myth-busting a viral fake quote, then the real one | 30–45 s | "Nietzsche never said the most-shared Nietzsche quote on the internet." |
| **The Life**: a true story | 60–100 s | "Lou Salomé said no. Within months he wrote Zarathustra." / "Hitler stood at his door. Nietzsche had been dead for 34 years." |
| **Read This When…**: a situation (betrayal, loneliness, failure) answered with a real quote | 30–45 s | "If you had to live today again, forever, would you curse it or bless it?" |
| **Misunderstood**: a big idea, explained (God is dead, Übermensch, eternal recurrence, will to power, ressentiment, amor fati, the abyss) | 60–110 s | "The man who wrote 'God is dead' was a pastor's son, and he wasn't celebrating." |

**Every script goes through:**
1. 3 drafts
2. a critic that scores hook, payoff, loop and originality
3. a fact gate: the quote matches the German text, the source is named, and life facts come from a cited source (SEP, Klassik Stiftung Weimar, a biography)
4. an AI viewer that watches the finished render and blocks defects

**Description:** the full quote, book, section and "translated from the German by the channel", then one line of context and 3 hashtags (#nietzsche #philosophy #shorts).

**About page:** explains the fact-check process, which signals originality to YouTube's reviewers.

---

## 4. Four a day on £2

**Schedule:** one daily run makes all 4 videos and uploads them with YouTube's scheduled publish time. The existing Cloudflare timer starts it, so no new cron is needed. Proposed slots (UTC):

| Slot | UK | US East |
|---|---|---|
| 12:00 | lunch | — |
| 16:00 | — | — |
| 20:00 | evening | afternoon |
| 00:00 | — | 7 pm |

**Cost per day for 4 videos (list prices, checked today):**

| Item | Now | From 1 Jan 2027* |
|---|---|---|
| Scripts: 3 drafts + critic + fact gate | $0.32 | $0.32 |
| Translation check against the German | $0.04 | $0.04 |
| Narration: 3.8 Flash TTS, 2 takes | $0.16 | $0.32 |
| 2–3 AI oil paintings per video (Nano Banana 2.1, 1K) | $0.40 | $0.40 |
| AI viewer QA | $0.12 | $0.12 |
| Music (CC BY library) | $0 | $0 |
| **Total** | **≈ $1.04 (£0.82)** | **≈ $1.20 (£0.95)** |

\* Google doubles the 3.8 TTS and Flash prices on 1 Jan.

- Everything else is free: museum art, fonts, depth model, effects, rendering.
- Headroom (~£1/day) goes to experiments, e.g. one 4–6 s AI video clip (Gemini Omni, ~$0.35) as the hook of one video a day, kept only if retention proves it is worth it.
- Hard cap in config: **$2.50/day** (£2). The pipeline stops before going over.
- Watch the dates: the old Gemini 2.5 TTS models shut down on 18 Dec 2026, so we start on 3.8 directly.

---

## 5. Constant improvement

**Pace: 3 a day (owner, 22 Dec 2026).** The 4-a-day trial ended early because the 4th video did not fit the $2.50 day cap, so its
4 Jan verdict no longer applies. For comparison, the 2-a-day baseline: 34 videos, first-3-days views mean 400, median 202.

**Length check (due 4 Jan 2027).** On 28 Dec, 12 videos of 48-60 s had median 94 views against 211 for 15 videos under 48 s: the only
clear gaps among 22 groups, so possibly luck. If `learn.evidence` still says CLEAR worse on 4 Jan, lower the top word count of
hammer / never_said / read_when so they end under 48 s.

**The daily three-way test (owner, 28-29 Dec 2026).** Each day's 3 videos are of three kinds, and every slot gets each kind in turn:
1. **Normal:** oil paintings, normal voice. The yardstick, so do not change it.
2. **Faster opening:** the same, but the opening is spoken 1.2x faster (first one 29 Dec).
3. **Drawn cartoon:** the same kind of script, voice, captions, quote cards, hammer and sound, but the picture is a drawn 2D cartoon with moving
   characters ("Detailed Animation", pipeline/toon.py + engine/toon*.js; first one 30 Dec).

Result: state/daily_test.md, rewritten daily. Two numbers decide: still watching at 12 s, and the share of the video watched.
- Do not judge before 10 counted videos of a kind AND 10 normal ones (about mid-January). With the spread seen so far (sd 0.20 at 12 s),
  14 of each can show a gap of about 0.15 and 35 of each a gap of about 0.10.
- CLEAR better: recommend it to the owner for more videos (then test both together). CLEAR worse: turn it off (config `experiment`).
  Still unclear after 35 of each: the effect is small; tell the owner and stop.
- Fixing defects in the drawn look is fine at any time; note the date here if the look changes a lot.

**Every video (automatic):**
- The fact gate and AI viewer must pass before anything is public; otherwise the video is uploaded private and you get a note.

**Every day (automatic, in the pipeline):**
- Pull YouTube Analytics for each video once it is 48 h old: views, average % viewed, retention curve, subscribers gained, swipe-away where available.
- Score each video. A learner, like No Friction No Fire's, shifts the mix toward winners across format, hook type, opening image, length, music mood, slot and voice style, while still exploring.
- **Needs one click from you:** the YouTube Analytics API is currently *disabled* in the shared Google Cloud project, so No Friction No Fire is also learning blind.

**Every week (Claude scheduled task, Monday 09:00 UK, outside the peak-hours warning):**
- Top 3 vs bottom 3 videos: what differed in the first 3 seconds?
- Competitor scan: the week's most-viewed Nietzsche and philosophy Shorts (YouTube API), checking hooks and lengths without copying.
- Comment mining: viewer questions and requests become topic ideas.
- Rewrite the playbook the script-writer reads, implement 1–2 engine or script improvements, and report to you in a short note.

**Every month:**
- Refresh the research: YouTube policy changes, new models and prices, new free assets.
- Review the quote bank and the fake-quote list.

**Targets:**

| By | Viewed vs swiped | Average % viewed |
|---|---|---|
| Week 2 | 60% | 70% |
| Week 6 | 70% | 85% |

**Monetisation, honestly:**
- From **1 Feb 2027**, new channels need **1,000 subscribers + 20M Shorts views in 90 days** (or 8,000 watch hours).
- Shorts alone are a slow path to income.
- Phase 3 adds one 8–12 min long-form essay a week, built from the best-performing Shorts. That counts toward watch hours and earns far more per view.

---

## 6. Build phases

1. **Days 1–2:** repo, quote bank (German + our translation + fake-quote list), art fetcher, depth parallax, hammer moment, voice auditions → **3 sample videos for you to judge**.
2. **Day 3:** you pick voice, name and style; Claude creates the channel and branding (avatar = Munch portrait treatment, banner), OAuth, first public videos, timer.
3. **Week 1–2:** daily run + learning loop + weekly improvement task.
4. **Later:** Instagram/Facebook Reels (after the Instagram processing error on No Friction No Fire is fixed), then long-form.
