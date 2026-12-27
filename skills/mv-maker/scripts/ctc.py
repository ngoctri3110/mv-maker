"""Whole-song forced alignment of KNOWN lyrics with a wav2vec2 CTC model (mv align --ctc).

Learned on the first full MV: Whisper word times on sung vocals run 0.1-1 s off, and on repeated choruses it can
put a line on the wrong repeat. Aligning the known text over the whole song in ONE monotonic pass is frame-accurate
(20 ms) and cannot overlap two lines. Run it on a vocal stem (mv stems) - the mix confuses the acoustic model.

Weak spots: words the acoustic model does not know (an English word in a Vietnamese song, "Supercar") get a low
score. Lines whose mean log-prob is low and that repeat a confidently aligned line elsewhere are moved to keep that
line's spacing from its neighbour (choruses repeat with the same timing). Heavy imports stay inside functions.
"""
from __future__ import annotations

import re
import unicodedata
import warnings
from pathlib import Path

MODELS = {"vi": "nguyenvulebinh/wav2vec2-base-vietnamese-250h",
          "en": "facebook/wav2vec2-base-960h"}
CHUNK = 20.0           # seconds per acoustic-model pass; log-probs are concatenated
WEAK = -2.5            # mean log-prob below this = unreliable line


def _norm(text: str) -> list[str]:
    t = unicodedata.normalize("NFC", text.lower())
    return re.sub(r"[^\w\s]", " ", t).split()


def align(vocals: Path, lines: list[dict], lang: str = "vi", model: str | None = None) -> tuple[list[dict], dict]:
    """-> (lines with start/end/words, {line index: mean log-prob}). `lines` = [{text}, ...] in sung order."""
    try:
        import librosa
        import torch
        import torchaudio.functional as AF
        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    except ImportError as e:  # pragma: no cover - machine dependent
        raise RuntimeError("CTC alignment needs torch + torchaudio + transformers: `mv doctor --install match` and "
                           f"`pip install torchaudio` (matching the torch build) - {e}") from e
    mid = model or MODELS.get(lang)
    if not mid:
        raise RuntimeError(f"no default CTC model for language '{lang}' - pass --ctc-model <hugging face wav2vec2 id>")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[mv] CTC model {mid} on {dev} (first run downloads it) ...")
    with warnings.catch_warnings():   # the published model config carries a training-only field; harmless here
        warnings.filterwarnings("ignore", message="Passing `gradient_checkpointing`")
        proc = Wav2Vec2Processor.from_pretrained(mid)
        net = Wav2Vec2ForCTC.from_pretrained(mid).to(dev).eval()
    vocab = proc.tokenizer.get_vocab()
    blank = proc.tokenizer.pad_token_id
    sep = vocab.get("|", vocab.get(" "))

    y, sr = librosa.load(str(vocals), sr=16000, mono=True)
    dur = len(y) / sr
    parts, step = [], int(CHUNK * sr)
    with torch.inference_mode():
        for a in range(0, len(y), step):
            seg = y[a:a + step]
            if len(seg) < 400:
                continue
            inp = proc(seg, sampling_rate=16000, return_tensors="pt").input_values.to(dev)
            parts.append(torch.log_softmax(net(inp).logits, dim=-1)[0].cpu())
    logp = torch.cat(parts)
    stride = dur / logp.shape[0]

    toks, owner = [], []
    for li, ln in enumerate(lines):
        for wi, w in enumerate(_norm(ln["text"])):
            for ch in w:   # the English model's vocabulary is upper case, the Vietnamese one lower case
                c = ch if ch in vocab else ch.upper()
                if c in vocab:
                    toks.append(vocab[c]); owner.append((li, wi))
            toks.append(sep); owner.append(None)
    ali, scores = AF.forced_align(logp.unsqueeze(0), torch.tensor([toks], dtype=torch.int32), blank=blank)
    ali, scores = ali[0].numpy(), scores[0].numpy()

    spans, t, prev = [], -1, blank            # frame path -> span of each token, in order
    for f, a in enumerate(ali):
        if a != blank and (a != prev or t < 0) and t + 1 < len(toks) and a == toks[t + 1]:
            t += 1
            spans.append([f, f, float(scores[f])])
        elif a != blank and t >= 0 and a == toks[t]:
            spans[t][1] = f
        prev = a
    if len(spans) != len(toks):
        raise RuntimeError(f"CTC path covered {len(spans)} of {len(toks)} tokens - check lyrics.txt against the song")

    words: dict = {}
    for (f0, f1, sc), own in zip(spans, owner):
        if own is None:
            continue
        a0, a1 = f0 * stride, (f1 + 1) * stride
        w = words.setdefault(own, [a0, a1, []])
        w[0], w[1] = min(w[0], a0), max(w[1], a1)
        w[2].append(sc)

    out, conf = [], {}
    for li, ln in enumerate(lines):
        keys = [(li, wi) for wi in range(len(_norm(ln["text"]))) if (li, wi) in words]
        if not keys:
            out.append(dict(ln)); continue
        # each written word keeps its spelling ("we’ll", "feelin'") and spans the pieces it normalises to
        wl, wi = [], 0
        for r in str(ln["text"]).split():
            ks = [(li, i) for i in range(wi, wi + len(_norm(r))) if (li, i) in words]
            wi += len(_norm(r))
            wl.append([r, round(min(words[k][0] for k in ks), 3), round(max(words[k][1] for k in ks), 3)] if ks
                      else [r, None, None])
        _fill_gaps(wl)
        conf[li] = sum(s for k in keys for s in words[k][2]) / max(1, sum(len(words[k][2]) for k in keys))
        out.append(dict(ln, start=wl[0][1], end=wl[-1][2], words=wl))
    return out, conf


def _fill_gaps(wl: list[list]) -> None:
    """Written words the model has no letters for ("đê" with the English model) keep their place in the line: they
    share the gap between their timed neighbours (or follow / precede the line's timed words). In place."""
    n = len(wl)
    i = 0
    while i < n:
        if wl[i][1] is not None:
            i += 1
            continue
        j = i
        while j < n and wl[j][1] is None:
            j += 1
        prev = wl[i - 1][2] if i > 0 else None
        nxt = wl[j][1] if j < n else None
        if prev is None and nxt is None:
            return
        a = prev if prev is not None else nxt - 0.3 * (j - i)
        b = nxt if nxt is not None else prev + 0.3 * (j - i)
        if b - a < 0.06 * (j - i):          # no room between the neighbours: stand just after the previous word
            b = a + 0.06 * (j - i)
        step = (b - a) / (j - i)
        for k in range(i, j):
            wl[k][1], wl[k][2] = round(a + (k - i) * step, 3), round(a + (k - i + 1) * step, 3)
        i = j


def fix_repeats(lines: list[dict], conf: dict, weak: float = WEAK) -> list[str]:
    """Weak lines that repeat a confidently aligned line: keep that line's offset from the previous line.
    Moves lines in place; -> human-readable notes."""
    notes = []
    best: dict = {}                                    # (prev text, text) -> offset from the previous line start
    for li in range(1, len(lines)):
        k = (lines[li - 1]["text"], lines[li]["text"])
        c = min(conf.get(li, weak - 1), conf.get(li - 1, weak - 1))
        if c > weak and (k not in best or c > best[k][1]):
            best[k] = (float(lines[li]["start"]) - float(lines[li - 1]["start"]), c)
    nxt: dict = {}                                     # (text, next text) -> offset to the next line start
    for li in range(len(lines) - 1):
        k = (lines[li]["text"], lines[li + 1]["text"])
        c = min(conf.get(li, weak - 1), conf.get(li + 1, weak - 1))
        if c > weak and (k not in nxt or c > nxt[k][1]):
            nxt[k] = (float(lines[li + 1]["start"]) - float(lines[li]["start"]), c)

    def shift(li: int, d: float, why: str):
        ln = lines[li]
        if ln.get("words"):
            ln["words"] = [[w, round(a + d, 3), round(b + d, 3)] for w, a, b in ln["words"]]
        ln["start"], ln["end"] = round(float(ln["start"]) + d, 3), round(float(ln["end"]) + d, 3)
        notes.append(f"line {li} moved {d:+.2f} s to the spacing of its confident repeat ({why}): {ln['text']}")

    for li in range(len(lines)):
        if conf.get(li, 0) >= weak:
            continue
        target = None
        if li > 0 and (lines[li - 1]["text"], lines[li]["text"]) in best and conf.get(li - 1, weak - 1) > weak:
            target = float(lines[li - 1]["start"]) + best[(lines[li - 1]["text"], lines[li]["text"])][0]
            why = "after the previous line"
        elif li + 1 < len(lines) and (lines[li]["text"], lines[li + 1]["text"]) in nxt and conf.get(li + 1, weak - 1) > weak:
            target = float(lines[li + 1]["start"]) - nxt[(lines[li]["text"], lines[li + 1]["text"])][0]
            why = "before the next line"
        if target is not None and abs(target - float(lines[li]["start"])) >= 0.15:
            shift(li, target - float(lines[li]["start"]), why)
    return notes
