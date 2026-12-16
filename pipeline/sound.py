"""Sound design: synthesised effects (deterministic, no samples to license), music bed, ducking and the final mix."""
import json, pathlib, subprocess, wave
import numpy as np
from scipy import signal
from .core import ROOT, STATE, load, log
from .voice import read_wav, FF

R = 48000


def _rng(s): return np.random.default_rng(s)
def _t(n): return np.arange(n) / R
def _sos(kind, f, order=2): return signal.butter(order, f, kind, fs=R, output="sos")
def lp(x, f, o=2): return signal.sosfilt(_sos("lowpass", f, o), x)
def hp(x, f, o=2): return signal.sosfilt(_sos("highpass", f, o), x)
def bp(x, lo, hi, o=2): return signal.sosfilt(_sos("bandpass", [lo, hi], o), x)
def dec(n, tau): return np.exp(-_t(n) / tau)
def norm(x, peak=.9): m = np.abs(x).max(); return x * (peak / m) if m > 0 else x


def sweep_lp(x, f0, f1, f2=None):
    """Low-pass whose cut-off moves f0 -> f1 (-> f2): one-pole filter, sample by sample."""
    n = len(x)
    f = np.interp(np.linspace(0, 1, n), [0, .6, 1] if f2 else [0, 1], [f0, f1, f2] if f2 else [f0, f1])
    a = np.exp(-2 * np.pi * f / R)
    y = np.empty(n); s = 0.0
    for i in range(n):
        s = (1 - a[i]) * x[i] + a[i] * s; y[i] = s
    return y


def thump(f0, f1, dur, tau):
    n = int(dur * R); f = np.geomspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / R) * dec(n, tau)


def bell(freq, dur=.7, tau=.25):
    n = int(dur * R); t = _t(n)
    return sum(a * np.sin(2 * np.pi * freq * k * t) * np.exp(-t / (tau / (1 + k * .6))) for k, a in [(1, 1), (2.76, .5), (5.4, .25)])


def crackle(dur, rate, seed, tau=None):
    n = int(dur * R); r = _rng(seed); x = np.zeros(n)
    k = int(rate * dur)
    for i in r.integers(0, n - 200, k): x[i:i + 120] += r.uniform(.3, 1) * r.standard_normal(120) * dec(120, .0008)
    x = hp(x, 1500)
    return x * (dec(n, tau) if tau else 1)


def _whoosh(seed=1, d=.5):
    n = int(d * R); x = _rng(seed).standard_normal(n)
    y = sweep_lp(x, 300, 4200, 700) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.6
    return norm(y, .7)


def _hit(seed=2):
    n = int(.9 * R)
    y = np.zeros(n); y += thump(140, 42, .9, .28)
    y[:2400] += lp(_rng(seed).standard_normal(2400), 2500) * dec(2400, .012) * .8
    return norm(y)


def _boom(seed=3):
    n = int(2.6 * R)
    y = thump(80, 26, 2.6, .9) * 1.0 + lp(_rng(seed).standard_normal(n), 220) * dec(n, .7) * 1.6
    y[:3000] += hp(_rng(seed + 1).standard_normal(3000), 800) * dec(3000, .01) * .6
    return norm(y)


def _ignite(seed=4):
    n = int(1.8 * R); y = np.zeros(n); r = _rng(seed)
    sc = int(.11 * R)                                                    # the scratch
    y[:sc] += hp(r.standard_normal(sc), 2200) * (r.random(sc) > .55) * np.linspace(.4, 1, sc) * .9
    st = int(.07 * R); m = n - st                                       # the fwoomp
    body = sweep_lp(r.standard_normal(m), 250, 3500, 600)
    envl = np.minimum(1, _t(m) / .09) * dec(m, .45)
    y[st:] += body * envl * 1.4 + thump(95, 55, m / R, .3)[:m] * .9
    y += crackle(1.8, 70, seed + 3, .6) * .5                         # crackle as it settles
    return norm(y)


def _scratch(seed=5):
    n = int(.75 * R); y = np.zeros(n); r = _rng(seed)
    for k in range(3):
        a, l = int(k * .22 * R), int(.15 * R)
        g = bp(r.standard_normal(l), 900, 6500) * (r.random(l) > .4) * np.sin(np.pi * np.linspace(0, 1, l))
        y[a:a + l] += g
    return norm(y, .6)


def _thud(seed=6):
    n = int(.6 * R); y = thump(110, 48, .6, .14)
    y[:3000] += lp(_rng(seed).standard_normal(3000), 900) * dec(3000, .02)
    return norm(y)


def _step(seed=7): return norm(thump(160, 90, .18, .03) + lp(_rng(seed).standard_normal(int(.18 * R)), 1200) * dec(int(.18 * R), .01) * .5, .35)


def _swell(seed=8):
    n = int(1.6 * R); t = _t(n)
    noise = hp(_rng(seed).standard_normal(n), 3500) * (t / t[-1]) ** 3 * .6
    pad = sum(np.sin(2 * np.pi * f * t) for f in (110, 165, 220.5, 277)) * (t / t[-1]) ** 2 * .25
    y = noise + pad; y[-600:] *= np.linspace(1, 0, 600)
    return norm(y, .7)


def _riser(seed=9, d=1.3):
    n = int(d * R); t = _t(n); f = np.geomspace(180, 900, n)
    y = np.sin(2 * np.pi * np.cumsum(f) / R) * .4 + hp(_rng(seed).standard_normal(n), 2000) * .5
    y *= (t / t[-1]) ** 2.2
    y[-400:] *= np.linspace(1, 0, 400)
    return norm(y, .6)


def _sparkle(seed=10):
    n = int(1.2 * R); y = np.zeros(n); r = _rng(seed)
    for k, f in enumerate(r.choice([1568, 1760, 2093, 2349, 2637, 3136], 5)):
        a = int(k * .07 * R); b = bell(f, 1.2 - k * .07, .3); y[a:a + len(b)] += b[:n - a] * .5
    return norm(y, .45)


def _crack(seed=11):
    n = int(.5 * R); y = crackle(.5, 400, seed, .12)
    y[:300] += _rng(seed).standard_normal(300) * .9
    return norm(y, .8)


def _crumble(seed=12):
    n = int(1.4 * R); y = np.zeros(n); r = _rng(seed)
    for k in range(7):
        a = int(r.uniform(0, 1) * R); b = thump(r.uniform(90, 160), 50, .4, .08) * r.uniform(.4, 1)
        y[a:a + len(b)] += b[:n - a]
    y += crackle(1.4, 160, seed, .5) * .7
    return norm(y)


def _clank(seed=13):
    n = int(.7 * R); t = _t(n)
    y = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / tau) for f, tau in [(523, .4), (1127, .3), (1790, .22), (2633, .15), (3710, .1)])
    y[:400] += _rng(seed).standard_normal(400) * .8
    return norm(y, .6)


def _chain(seed=14, d=1.0):
    n = int(d * R); y = np.zeros(n); r = _rng(seed)
    for a in np.sort(r.uniform(0, d - .2, 7)):
        t = _t(int(.2 * R)); c = sum(np.sin(2 * np.pi * f * r.uniform(.95, 1.05) * t) * np.exp(-t / .05) for f in (2900, 4100, 5300))
        i = int(a * R); y[i:i + len(c)] += c * r.uniform(.4, 1)
    return norm(y, .45)


def _hammer(seed=21):
    """The channel's signature: an iron hammer on stone. Sharp strike, deep body, the crack running, grit settling."""
    n = int(3.2 * R); r = _rng(seed); y = np.zeros(n)
    strike = int(.012 * R)
    y[:strike] += hp(r.standard_normal(strike), 1800) * np.linspace(1, 0, strike) * 1.4
    t = _t(int(.35 * R))
    ring = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / tau) for f, a, tau in [(1260, .35, .05), (2310, .2, .035), (3480, .12, .025)])
    y[:len(ring)] += ring
    y += np.pad(thump(120, 34, 1.6, .38), (0, n - int(1.6 * R))) * 1.3
    y += lp(r.standard_normal(n), 160) * dec(n, .9) * 1.1
    c = crackle(1.1, 900, seed + 2, .25) * .9
    i = int(.03 * R); y[i:i + len(c)] += c[:n - i]
    g = _crumble(seed + 5) * .45
    i = int(.25 * R); y[i:i + len(g)] += g[:n - i]
    return norm(y)


def _snap(seed=15): return norm(_mixs([(_clank(seed), 0), (_crack(seed), 0)]), .8)


def _mixs(parts):
    n = max(int(t * R) + len(x) for x, t in parts); y = np.zeros(n)
    for x, t in parts: i = int(t * R); y[i:i + len(x)] += x
    return y


def _page(seed=16):
    n = int(.09 * R); return norm(bp(_rng(seed).standard_normal(n), 1500, 6000) * dec(n, .02), .4)


def _pop(seed=17):
    n = int(.08 * R); f = np.linspace(500, 950, n); return norm(np.sin(2 * np.pi * np.cumsum(f) / R) * dec(n, .03), .4)


def _sizzle(seed=18):
    n = int(1.2 * R); return norm(hp(_rng(seed).standard_normal(n), 4000) * dec(n, .35) + crackle(1.2, 50, seed, .3) * .4, .5)


def _door(seed=19):
    n = int(.8 * R); t = _t(n); f = 85 + 25 * np.sin(2 * np.pi * 7 * t) + 40 * t
    saw = signal.sawtooth(2 * np.pi * np.cumsum(f) / R)
    return norm(bp(saw, 300, 2200) * np.sin(np.pi * t / t[-1]) * .7, .45)


def _strain(seed=20, d=1.5):
    n = int(d * R); return norm(lp(_rng(seed).standard_normal(n), 140) * np.sin(np.pi * np.linspace(0, 1, n)), .35)


# ---- loops: made to the length the scene needs
def loop(name, d, seed=30):
    n = int(d * R); r = _rng(seed + sum(map(ord, name))); t = _t(n)
    if name == "rain":
        y = bp(r.standard_normal(n), 500, 6000) * .35 + crackle(d, 140, seed, None) * .5
    elif name == "wind":
        am = .5 + .5 * np.interp(t, np.linspace(0, d, 8), r.random(8))
        y = lp(r.standard_normal(n), 500) * am
    elif name == "crowd":
        y = sum(bp(r.standard_normal(n), lo, lo * 3) * (.5 + .5 * np.sin(2 * np.pi * r.uniform(3, 6) * t + r.uniform(0, 6))) for lo in (250, 400, 700, 900)) * .5
    elif name == "tick":
        y = np.zeros(n)
        for k, a in enumerate(np.arange(0, d, .5)):
            c = bell(2300 if k % 2 else 1900, .06, .012) + np.concatenate([r.standard_normal(80) * .5, np.zeros(int(.06 * R) - 80)])
            i = int(a * R); y[i:i + len(c)] += c[:n - i]
    elif name == "keys":
        y = np.zeros(n)
        for a in np.cumsum(r.uniform(.06, .2, int(d * 9))):
            if a >= d - .05: break
            c = hp(r.standard_normal(500), 2500) * dec(500, .002); i = int(a * R); y[i:i + 500] += c * r.uniform(.3, 1)
    elif name == "rumble":
        y = lp(r.standard_normal(n), 200) * (.6 + .4 * np.sin(2 * np.pi * 5 * t)) * np.exp(-t / max(.5, d))
    elif name == "heartbeat":
        y = np.zeros(n)
        for a in np.arange(0, d, 1.0):
            for dt, f in ((0, 55), (.16, 48)):
                b = thump(f, 35, .2, .06); i = int((a + dt) * R); y[i:i + len(b)] += b[:max(0, n - i)]
    elif name == "chain": y = _chain(seed, d)
    elif name == "strain": y = _strain(seed, d)
    else: return None
    y = y[:n]
    f = min(n // 4, int(.25 * R))
    if f: y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    return norm(y, .5)


ONE = {"whoosh": _whoosh, "hit": _hit, "boom": _boom, "ignite": _ignite, "scratch": _scratch, "thud": _thud, "step": _step,
       "swell": _swell, "riser": _riser, "sparkle": _sparkle, "crack": _crack, "crumble": _crumble, "clank": _clank, "snap": _snap,
       "page": _page, "pop": _pop, "sizzle": _sizzle, "door": _door, "hammer": _hammer}
LOOPS = {"rain", "wind", "crowd", "tick", "keys", "rumble", "heartbeat", "chain", "strain"}
LEVEL = {"whoosh": .32, "hit": .55, "boom": .7, "ignite": .75, "scratch": .5, "thud": .55, "step": .3, "swell": .45, "riser": .45,
         "sparkle": .35, "crack": .5, "crumble": .55, "clank": .4, "snap": .6, "page": .25, "pop": .3, "sizzle": .4, "door": .4,
         "hammer": .95, "rain": .22, "wind": .2, "crowd": .16, "tick": .3, "keys": .2, "rumble": .35, "heartbeat": .5, "chain": .3, "strain": .2}
_cache = {}


def sfx_track(cues, n):
    """Place every cue. Riser cues end on their time (they build into it)."""
    y = np.zeros(n)
    for c in cues:
        name, t, g = c["n"], c["t"], c.get("g", 1)
        if name in LOOPS:
            x = loop(name, max(.4, c.get("d", 2.5)))
        else:
            if name not in _cache: _cache[name] = ONE[name]() if name in ONE else None
            x = _cache[name]
        if x is None: continue
        if name == "riser": t = t + 1.2 - len(x) / R
        i = int(max(0, t) * R)
        if i >= n: continue
        m = min(len(x), n - i)
        y[i:i + m] += x[:m] * g * LEVEL.get(name, .4)
    return y


def reverb(x, secs=1.4, mix=.18, seed=40):
    n = int(secs * R); ir = _rng(seed).standard_normal(n) * np.exp(-_t(n) / (secs / 5))
    ir = lp(ir, 5000); ir /= np.sqrt(np.sum(ir ** 2))
    wet = signal.fftconvolve(x, ir)[:len(x)]
    return x * (1 - mix) + wet * mix


def read_music(name):
    """Decode a library track (mp3 or wav) to float stereo at 48 kHz."""
    r = subprocess.run([FF, "-loglevel", "error", "-i", str(ROOT / "assets/music" / name), "-f", "f32le", "-ac", "2", "-ar", str(R), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2).copy()


COMPAT = {"brooding": ["brooding", "tension", "tragic"], "sublime": ["sublime", "defiant", "brooding"], "tragic": ["tragic", "tender", "brooding"],
          "tension": ["tension", "brooding", "defiant"], "defiant": ["defiant", "sublime", "tension"], "tender": ["tender", "tragic", "sublime"]}


def pick_music(mood, seed, climax, dur, avoid=()):
    """The best-fitting track the channel has used least recently (same mood first, then compatible moods)."""
    blocked = load(STATE / "music_blocked.json", {})                # tracks a copyright claim blocked (see main.guard_claims)
    lib = {k: v for k, v in load(ROOT / "assets/music/library.json", {}).items() if v.get("ok", True) and k not in blocked}
    lib = {k: v for k, v in lib.items() if k not in avoid} or lib      # avoided tracks only if nothing else is left
    from .core import history
    recent = [h.get("music") for h in history()][::-1] + list(avoid)
    def last_used(k): return recent.index(k) if k in recent else 999
    cands = []
    for rank, m in enumerate(COMPAT.get(mood, [mood])):
        for k, v in lib.items():
            if v.get("mood") == m: cands.append((-(last_used(k) >= 2), rank, -last_used(k), (sum(map(ord, k)) + seed) % 7, k))
    name = sorted(cands)[0][-1] if cands else sorted(lib)[seed % len(lib)]
    a = read_music(lib[name]["file"])
    env = np.array([np.sqrt(np.mean(a[i:i + R // 2] ** 2)) for i in range(0, len(a) - R // 2, R // 2)])
    rise = np.array([env[i + 4:i + 8].mean() - env[max(0, i - 4):i].mean() if i >= 1 else 0 for i in range(len(env) - 8)])
    peak = (int(np.argmax(rise)) + 4) * .5 if len(rise) else climax
    off = float(np.clip(peak - climax, 0, max(0, len(a) / R - dur - .5)))
    return name, a, off


def quote_voice(v, spans):
    """Nietzsche's own words sound different: a stone room around the voice, a little darker. Same narrator, no fake Nietzsche."""
    if not spans: return v
    wet = lp(reverb(v, 2.2, .42, seed=77), 6500) * 1.05
    m = np.zeros(len(v)); f = int(.08 * R)
    for a, b in spans:
        i, j = int(max(0, a) * R), int(min(len(v) / R, b) * R)
        if j <= i: continue
        m[i:j] = 1
        m[max(0, i - f):i] = np.linspace(0, 1, i - max(0, i - f))
        m[j:j + f] = np.linspace(1, 0, len(m[j:j + f]))
    return v * (1 - m) + wet * m


def mix(voice_wav, cues, dur, out, mood="brooding", seed=0, climax=None, avoid=(), spans=()):
    """voice + music + effects -> out/mix.wav (48 kHz stereo, not yet loudness-normalised)."""
    n = int(dur * R)
    v = read_wav(voice_wav, R)
    v = np.pad(v, (0, max(0, n - len(v))))[:n]
    v = quote_voice(v, spans)
    name, m, off = pick_music(mood, seed, climax if climax is not None else dur * .5, dur, avoid)
    i0 = int(off * R)
    m = m[i0:i0 + n]
    if len(m) < n: m = np.concatenate([m, m[:n - len(m)]]) if len(m) else np.zeros((n, 2))
    m = m[:n]
    k = R // 6                                                   # duck the music under the voice
    c = np.cumsum(np.insert(np.abs(v), 0, 0))
    lv = np.pad((c[k:] - c[:-k]) / k, (k // 2, k - k // 2), mode="edge")[:n]
    lv = lp(lv, 3)
    duck = 1 - np.clip(lv / .04, 0, 1) * .45
    lift = np.ones(n)
    if climax is not None:                                       # after the turn, the music opens up
        tt = np.arange(n) / R - climax                          # the hammer: music drops out so the blow rings, then swells back
        lift = 1 + .45 * np.clip((tt - 1.2) / 1.0, 0, 1)
        lift *= np.where((tt > -.05) & (tt < 1.2), .12 + .88 * np.clip((tt - .55) / .65, 0, 1), 1)
    fade = np.ones(n); f = int(1.6 * R); fade[-f:] = np.linspace(1, 0, f) ** 1.5
    m = m / (np.sqrt(np.mean(m ** 2)) + 1e-6) * .065
    fx = sfx_track(cues, n)
    fx = reverb(fx, 1.6, .24)
    fx += loop("wind", dur, seed) * .05 if n > R else 0      # a cold wind under everything
    left = v + m[:, 0] * duck * lift * fade + fx * .9
    right = v + m[:, 1] * duck * lift * fade + fx * .9
    y = np.stack([left, right], 1)
    y = np.tanh(y * 1.1) / np.tanh(1.1)                          # gentle safety limiter
    with wave.open(str(out / "mix.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    return {"music": name, "music_offset": round(off, 2)}


def mux(silent_mp4, mix_wav, out_mp4):
    """Join picture and sound; loudness to -14 LUFS (what YouTube and Instagram play at)."""
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(silent_mp4), "-i", str(mix_wav), "-c:v", "copy",
                    "-af", "highpass=f=40,acompressor=threshold=-18dB:ratio=2.2:attack=10:release=180,loudnorm=I=-14:TP=-1.5:LRA=8",
                    "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4)], check=True)
