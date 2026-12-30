"""Text-to-speech front end. Engine chosen by config.json "tts":
- "kokoro"   : Kokoro-82M in-process (default, Apache-2.0, word timestamps included)
- "chatterbox": Chatterbox in-process (MIT), expressive voice cloned from a reference clip,
               word timestamps recovered with faster-whisper (src/tts_chatterbox.py)
"""
import re

import numpy as np
import soundfile as sf

SR = 24000
PAUSE = 0.25  # silence after each scene (seconds), config "scene_pause" overrides it
# "[pause]" or "[pause=1.2]" inside a narration inserts a silence (default: config "pause_marker").
PAUSE_RE = re.compile(r"\[pause(?:=([\d.]+))?\]", re.I)
# End of sentence (. ! ? …) followed by a new sentence: gets an automatic micro pause
# (config "sentence_pause", seconds). Engines alone barely breathe between short sentences.
SENTENCE_END_RE = re.compile(r"(\S+[.!?…]+[\"'”’)]*)\s+(?=[\"“‘(]?[A-Z0-9])")
ABBREVIATIONS = {"mr.", "mrs.", "ms.", "dr.", "st.", "vs.", "no.", "jr.", "sr.", "prof.", "e.g.", "i.e."}
_pipelines = {}


def _kokoro(text, cfg):
    from kokoro import KPipeline

    lang = cfg["lang_code"]
    if lang not in _pipelines:
        _pipelines[lang] = KPipeline(lang_code=lang)
    parts, words, offset = [], [], 0.0
    for r in _pipelines[lang](text, voice=cfg["voice"], speed=cfg["speed"]):
        if r.audio is None:
            continue
        a = r.audio.cpu().numpy() if hasattr(r.audio, "cpu") else np.asarray(r.audio)
        for t in r.tokens or []:
            if t.start_ts is None or t.end_ts is None:
                continue
            start, end = offset + t.start_ts, offset + t.end_ts
            # Punctuation sticks to the previous word ("4th" + "," -> "4th,")
            if words and (not t.text.strip() or all(not c.isalnum() for c in t.text)):
                w, s, _ = words[-1]
                words[-1] = (w + t.text, s, end)
            else:
                words.append((t.text, start, end))
        parts.append(a)
        offset += len(a) / SR
    return np.concatenate(parts), SR, words


def strip_markers(text):
    """Narration text without [pause] markers (for subtitles fallback and word counts)."""
    return " ".join(PAUSE_RE.sub(" ", text).split())


def add_sentence_pauses(text, cfg):
    """Insert "[pause=X]" between sentences (X = config "sentence_pause"; 0 or missing = off).

    Between two very short sentences (both under "sentence_pause_min_words", default 3) there is
    no pause, to keep rapid-fire beats like "Then again. And again!" in rhythm; the pause comes
    after the last one.
    """
    gap = cfg.get("sentence_pause", 0)
    if not gap:
        return text
    min_words = cfg.get("sentence_pause_min_words", 3)
    cuts = [m for m in SENTENCE_END_RE.finditer(text)
            if m.group(1).lower().lstrip("\"'“‘(") not in ABBREVIATIONS]
    bounds = [0] + [m.end() for m in cuts]
    ends = [m.end(1) for m in cuts] + [len(text)]
    # word count of each sentence, ignoring text before a [pause] marker inside it
    sizes = [len(PAUSE_RE.split(text[a:b])[-1].split()) for a, b in zip(bounds, ends)]
    out = []
    for i, m in enumerate(cuts):
        out.append(text[bounds[i]:m.end(1)])
        short_pair = sizes[i] < min_words and sizes[i + 1] < min_words
        out.append(" " if short_pair else f" [pause={gap}] ")
    out.append(text[bounds[-1]:])
    return "".join(out)


# Per-block / per-scene voice settings ("voice": {"exaggeration": 0.7, "cfg_weight": 0.3}) -> config keys.
# Chatterbox: higher exaggeration = more intense delivery (tension); pair it with a lower cfg_weight
# (about 0.3) so the pace stays natural.
# "spoken": true writes the digits out for the voice ("1981" -> "nineteen eighty-one", src/spoken.py), "say":
# {"GPC": "G P C"} does it for a name; captions keep the written form. Set it on the whole script ("voice").
VOICE_OVERRIDES = {"exaggeration": "chatterbox_exaggeration", "cfg_weight": "chatterbox_cfg_weight",
                   "seed": "chatterbox_seed", "speed": "speed", "spoken": "spoken", "say": "say"}


def with_overrides(cfg, ov):
    """Copy of cfg with a block's "voice" settings applied (unknown keys are refused)."""
    if not ov:
        return cfg
    bad = set(ov) - set(VOICE_OVERRIDES)
    if bad:
        raise ValueError(f'Unknown "voice" setting(s): {", ".join(sorted(bad))} (use: {", ".join(VOICE_OVERRIDES)})')
    return {**cfg, **{VOICE_OVERRIDES[k]: v for k, v in ov.items()}}


def _engine(cfg):
    engine = cfg.get("tts", "kokoro")
    if engine == "kokoro":
        return _kokoro
    if engine == "chatterbox":
        from src import tts_chatterbox
        return tts_chatterbox.synth
    raise ValueError(f'Unknown "tts" engine in config.json: {engine}')


def _resample(audio, sr):
    if sr == SR:
        return audio
    x = np.linspace(0, len(audio) - 1, int(len(audio) * SR / sr))
    return np.interp(x, np.arange(len(audio)), audio).astype(np.float32)


def _trim(audio, words, keep=0.06, threshold=0.01):
    """Cut the engine's own leading/trailing silence (Kokoro pads ~0.35 s / ~0.55 s per call),
    so pauses come only from [pause] markers and sentence_pause. Word times are shifted."""
    loud = np.where(np.abs(audio) > threshold)[0]
    if not len(loud):
        return audio, words
    a = max(0, loud[0] - int(keep * SR))
    b = min(len(audio), loud[-1] + int(keep * SR))
    shift, end = a / SR, (b - a) / SR
    words = [(t, max(0.0, s - shift), min(end, e - shift)) for t, s, e in words]
    return audio[a:b], words


def _tighten(audio, words, cfg):
    """Shorten the silences the engine leaves inside a sentence, so that a comma never lasts longer than a full
    stop. Longest silence kept, in seconds: config "comma_pause" (after , ; :) and "word_pause" (no punctuation).
    Both missing = off."""
    comma, plain = cfg.get("comma_pause"), cfg.get("word_pause")
    if comma is None and plain is None or len(words) < 2:
        return audio, words
    h = SR // 100  # 10 ms steps
    e = np.sqrt((audio[:len(audio) // h * h].reshape(-1, h) ** 2).mean(axis=1))
    quiet = np.concatenate([[False], e < np.percentile(e, 95) * 0.04, [False]])
    edges = np.flatnonzero(np.diff(quiet.astype(int)))
    cuts = []  # (first sample, last sample) removed
    for a, b in zip(edges[::2] * h, edges[1::2] * h):
        if a == 0 or b >= len(e) * h:
            continue
        mid = (a + b) / 2 / SR
        i = min(range(len(words) - 1), key=lambda k: abs((words[k][2] + words[k + 1][1]) / 2 - mid))
        end = words[i][0].rstrip("\"'”’)")[-1:]
        keep = None if end in ".!?…" else comma if end in ",;:" else plain
        if keep is not None and b - a > keep * SR:
            half = int(keep * SR / 2)
            cuts.append((a + half, b - half))
    fade = np.linspace(0, 1, SR // 200, dtype=np.float32)
    for a, b in reversed(cuts):
        left, right = audio[:a].copy(), audio[b:].copy()
        left[-len(fade):] *= 1 - fade
        right[:len(fade)] *= fade
        audio = np.concatenate([left, right])

    def moved(t):
        return t - sum(min(max(t - a / SR, 0), (b - a) / SR) for a, b in cuts)
    return audio, [(w, moved(s), moved(e)) for w, s, e in words]


def synth(text, cfg, out_path):
    """Generate the voice for one scene and write a .wav.

    Returns (duration_s, words) where words is a list of (text, start_s, end_s)
    timed from the start of the scene.
    """
    fn = _engine(cfg)
    text = add_sentence_pauses(text, cfg)
    # Split on [pause] markers: parts are spoken separately, with a silence in between
    pieces, pauses, last = [], [], 0
    for m in PAUSE_RE.finditer(text):
        pieces.append(text[last:m.start()])
        pauses.append(float(m.group(1)) if m.group(1) else cfg.get("pause_marker", 0.9))
        last = m.end()
    pieces.append(text[last:])

    chunks, words, offset = [], [], 0.0
    for i, piece in enumerate(pieces):
        if piece.strip():
            audio, sr, w = fn(piece.strip(), cfg)
            audio, w = _trim(_resample(audio.astype(np.float32), sr), w)
            audio, w = _tighten(audio, w, cfg)
            words += [(t, s + offset, e + offset) for t, s, e in w]
            chunks.append(audio)
            offset += len(audio) / SR
        gap = pauses[i] if i < len(pauses) else cfg.get("scene_pause", PAUSE)
        if i == len(pauses) and re.search(r"(?<!\.)[.!?][\"'”’)]*$", text.strip()):
            gap = max(gap, cfg.get("sentence_pause", 0))  # a full stop is a full stop, even when the picture changes
        chunks.append(np.zeros(int(gap * SR), dtype=np.float32))
        offset += gap
    audio = np.concatenate(chunks)
    sf.write(out_path, audio, SR)
    return len(audio) / SR, words
