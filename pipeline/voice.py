"""Narration: one TTS take for the whole script, exact word times from faster-whisper, pauses shaped between lines."""
import difflib, os, re, subprocess, wave
import numpy as np
import imageio_ffmpeg
from .core import *

SR = 24000
FF = imageio_ffmpeg.get_ffmpeg_exe()


def read_wav(p, sr=SR):
    with wave.open(str(p)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        ch, fr = w.getnchannels(), w.getframerate()
    if ch == 2: a = a.reshape(-1, 2).mean(1)
    if fr != sr: a = np.interp(np.arange(0, len(a), fr / sr), np.arange(len(a)), a).astype(np.float32)
    return a


def write_wav(p, a, sr=SR):
    a = np.clip(a, -1, 1)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1 if a.ndim == 1 else a.shape[1]); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


def trim(a, pad=.05):
    on = np.where(np.abs(a) > .01)[0]
    if not len(on): return a
    return a[max(0, on[0] - int(pad * SR)):on[-1] + int(.25 * SR)]


def faster(a, speed):
    if abs(speed - 1) < .01: return a
    r = subprocess.run([FF, "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={speed}", "-f", "f32le", "-"],
                       input=a.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


_model = {}
def whisper():
    if "m" not in _model:
        from faster_whisper import WhisperModel
        _model["m"] = WhisperModel(os.environ.get("WHISPER_MODEL", "small.en"), device="cpu", compute_type="int8",
                                   download_root=str(ROOT / "models"))
    return _model["m"]


def heard_words(wav_path):
    a16 = read_wav(wav_path, 16000)          # pass samples, not a path: avoids PyAV version problems
    segs, _ = whisper().transcribe(a16, word_timestamps=True, language="en", beam_size=5, vad_filter=False,
                                   condition_on_previous_text=False)
    return [{"w": w.word.strip(), "s": float(w.start), "e": float(w.end)} for s in segs for w in s.words]


def norm(t):
    t = t.lower().replace("’", "'")
    return re.sub(r"[^a-z0-9']", "", t)


def align(lines, heard):
    """Give every script word a start/end time. lines: list of str. Returns (words, match ratio)."""
    sw = [(norm(tok), li, tok) for li, line in enumerate(lines) for tok in line.split() if norm(tok)]
    hw = [norm(h["w"]) for h in heard]
    sm = difflib.SequenceMatcher(a=[x[0] for x in sw], b=hw, autojunk=False)
    tm = [None] * len(sw)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n): tm[a + k] = (heard[b + k]["s"], heard[b + k]["e"])
    ok = sum(t is not None for t in tm) / max(1, len(sw))
    # fill gaps: spread unmatched words evenly between their matched neighbours
    i = 0
    while i < len(tm):
        if tm[i] is not None: i += 1; continue
        j = i
        while j < len(tm) and tm[j] is None: j += 1
        t0 = tm[i - 1][1] if i > 0 else 0.0
        t1 = tm[j][0] if j < len(tm) else (heard[-1]["e"] if heard else t0 + .3 * (j - i))
        n = j - i
        for k in range(n): tm[i + k] = (t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n)
        i = j
    words = [{"w": tok, "s": round(s, 3), "e": round(e, 3), "li": li} for (_, li, tok), (s, e) in zip(sw, tm)]
    return words, ok


def shape_pauses(a, words, nlines, pauses):
    """Set the silence between lines: normal lines get ~0.3 s, lines marked for a dramatic pause get ~0.85 s.
    Returns the new audio and the shifted word times."""
    starts = {}
    for w in words: starts.setdefault(w["li"], w["s"])
    ends = {}
    for w in words: ends[w["li"]] = w["e"]
    edits = []                   # (time in old audio, seconds to add (+) or remove (-))
    for li in range(nlines - 1):
        if li not in ends or li + 1 not in starts: continue
        gap = starts[li + 1] - ends[li]
        want = .85 if li in pauses else .32
        if gap < want - .05 or gap > want + .25: edits.append(((ends[li] + starts[li + 1]) / 2, want - gap))
    out, last, shift = [], 0, []
    for t, d in edits:
        i = int(t * SR)
        if d > 0: out += [a[last:i], np.zeros(int(d * SR), np.float32)]
        else:
            cut = int(-d * SR) // 2
            out += [a[last:max(last, i - cut)]]; i = i + cut
        last = i
        shift.append((t, d))
    out.append(a[last:])
    b = np.concatenate(out) if out else a

    def moved(x):
        return x + sum(d for t, d in shift if t <= x)
    nw = [dict(w, s=round(moved(w["s"]), 3), e=round(moved(w["e"]), 3)) for w in words]
    return b, nw


def quick_opening(a, words, lines, speed, kinds=(), upto=6.0):
    """Speed up only the opening: the hook and every line that starts within the first `upto` seconds, stopping before Nietzsche's own
    words, which keep their slow delivery. Same take and same pitch, cut in the silence between two lines, so nothing else changes.
    Returns (audio, words, how many lines were sped up)."""
    if abs(speed - 1) < .01: return a, words, 0
    starts, ends = {}, {}
    for w in words: starts.setdefault(w["li"], w["s"]); ends[w["li"]] = w["e"]
    n = 1
    while n < len(lines) and starts.get(n, 1e9) < upto and not (n < len(kinds) and kinds[n] == "quote"): n += 1
    if n - 1 not in ends: return a, words, 0
    cut = (ends[n - 1] + starts[n]) / 2 if n in starts else len(a) / SR
    i = int(cut * SR)
    head = faster(a[:i], speed)
    gain = cut - len(head) / SR
    nw = [dict(w, s=round(w["s"] / speed, 3), e=round(w["e"] / speed, 3)) if w["li"] < n else
          dict(w, s=round(w["s"] - gain, 3), e=round(w["e"] - gain, 3)) for w in words]
    return np.concatenate([head, a[i:]]), nw, n


def narrate(lines, out, pauses=(), voice=None, tries=3, opening=1.0, kinds=()):
    """TTS the whole script once (consistent delivery), check every word was said, time every word."""
    text = " ".join(lines)
    best = None
    for k in range(tries):
        p = out / f"voice_raw{k}.wav"
        if not p.exists(): speak(text, p, voice=voice)
        a = trim(read_wav(p))
        a = faster(a, CFG["brand"].get("speed", 1))
        write_wav(out / "voice_trim.wav", a)
        heard = heard_words(out / "voice_trim.wav")
        words, ok = align(lines, heard)
        said = " ".join(h["w"] for h in heard)
        log(f"  voice take {k + 1}: {len(a) / SR:.1f}s, {ok:.0%} of words matched")
        if best is None or ok > best[0]: best = (ok, a, words, said)
        if ok >= .93: break
    ok, a, words, said = best
    if ok < .85: raise Hold(f"narration does not match the script ({ok:.0%} of words heard): {said[:200]}")
    a, words = shape_pauses(a, words, len(lines), set(pauses))
    a, words, quick = quick_opening(a, words, lines, opening, kinds)
    if quick: log(f"  opening at {opening}x: {quick} lines")
    lead = .12                                   # the first word starts almost at once: the hook cannot wait
    a = np.concatenate([np.zeros(int(lead * SR), np.float32), a])
    words = [dict(w, s=round(w["s"] + lead, 3), e=round(w["e"] + lead, 3)) for w in words]
    a = a * (.16 / (np.sqrt(np.mean(a[np.abs(a) > .02] ** 2)) + 1e-6))
    write_wav(out / "voice.wav", a)
    return {"duration": len(a) / SR, "words": words, "match": ok, "heard": said}
