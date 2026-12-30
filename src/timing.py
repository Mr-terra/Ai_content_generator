"""Word timings for engines that do not return them (Chatterbox).

faster-whisper (MIT code, MIT Whisper weights) transcribes the audio with word timestamps,
then the heard words are mapped back onto the script's own words.
"""
import difflib
import re

import numpy as np

_whisper = None


def _norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def _atoms(words):
    """[(word index, normalized piece)]: "eighty-one" counts as two pieces, digits are written out."""
    from src.spoken import spoken
    return [(i, _norm(p)) for i, w in enumerate(words) for p in re.split(r"[\s-]+", spoken(w)) if _norm(p)]


def _spoken_times(says, heard):
    """Time of each written word, matched through its spoken form (whisper may write "1981" or
    "nineteen eighty-one"): None when nothing was matched."""
    a, b = _atoms(says), _atoms([h[0] for h in heard])
    count = {}
    for i, _ in b:
        count[i] = count.get(i, 0) + 1
    spans, seen = [], {}
    for i, _ in b:  # pieces of one heard word share its duration
        k, (_, s, e) = seen.get(i, 0), heard[i]
        seen[i] = k + 1
        spans.append((s + (e - s) * k / count[i], s + (e - s) * (k + 1) / count[i]))
    times = [None] * len(says)
    sm = difflib.SequenceMatcher(a=[x[1] for x in a], b=[x[1] for x in b], autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            i, (s, e) = a[blk.a + k][0], spans[blk.b + k]
            times[i] = (min(s, times[i][0]), max(e, times[i][1])) if times[i] else (s, e)
    return times


def word_timestamps(audio, sr, text, lang, says=None):
    """Word timings with faster-whisper, mapped back onto the script's own words.
    says: what the voice was given for each word, when it differs (src/spoken.py)."""
    global _whisper
    from faster_whisper import WhisperModel  # MIT, Whisper weights MIT

    if _whisper is None:
        _whisper = WhisperModel("small", device="cpu", compute_type="int8")
    mono = audio if audio.ndim == 1 else audio.mean(axis=1)
    if sr != 16000:
        x = np.linspace(0, len(mono) - 1, int(len(mono) * 16000 / sr))
        mono = np.interp(x, np.arange(len(mono)), mono)
    segs, _ = _whisper.transcribe(mono.astype(np.float32), language=lang, word_timestamps=True)
    heard = [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or [])]

    script = text.split()
    times = [None] * len(script)
    sm = difflib.SequenceMatcher(a=[_norm(w) for w in script], b=[_norm(h[0]) for h in heard],
                                 autojunk=False)
    if says:
        times = _spoken_times(says, heard)
    for blk in sm.get_matching_blocks() if not says else ():
        for k in range(blk.size):
            times[blk.a + k] = heard[blk.b + k][1:]
    # Fill words whisper misheard by interpolating between known neighbours
    total = len(mono) / 16000
    known = [i for i, t in enumerate(times) if t]
    for i, t in enumerate(times):
        if t:
            continue
        prev = max((k for k in known if k < i), default=None)
        nxt = min((k for k in known if k > i), default=None)
        a = times[prev][1] if prev is not None else 0.0
        b = times[nxt][0] if nxt is not None else total
        lo = prev if prev is not None else -1
        hi = nxt if nxt is not None else len(script)
        step = (b - a) / (hi - lo)
        times[i] = (a + step * (i - lo - 1), a + step * (i - lo))
    return [(w, s, e) for w, (s, e) in zip(script, times)]
