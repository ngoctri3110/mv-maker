"""Editing policies shared by automatic storyboards and portable style plans."""
from pathlib import Path
from statistics import median
import re
import tempfile

import yaml


SPEECH = {"triangle", "dossier", "blockbuster", "heatmap"}


def transcript(segments):
    lines = []
    for seg in segments:
        line = {k: seg[k] for k in ("start", "end", "text")}
        if seg.get("words"):
            line["words"] = [[w["w"], w["s"], w["e"]] for w in seg["words"]]
        lines.append(line)
    return lines


def hook(lines, duration):
    """Pick a continuous excerpt so a podcast's original audio stays in sync."""
    def score(line):
        text = line["text"].strip()
        return (3 * bool(re.search(r"[?!]", text)) + 2 * bool(re.search(r"\d", text))
                + 2 * bool(re.search(r"\b(why|never|but|secret|how|tại sao|bí mật|nhưng|đừng)\b", text, re.I))
                + min(len(text.split()), 12) / 12)

    valid = [l for l in lines if 0 <= l["start"] < l["end"] <= duration + 0.1 and l["text"].strip()]
    if not valid:
        raise ValueError("dossier needs timed speech inside the audio")
    best = max(valid, key=score)
    start = float(best["start"])
    end = min(duration, start + 20, best["end"])
    for line in valid:
        if line["start"] <= start:
            continue
        if line["end"] > start + 20 or line["start"] > end + 1.5 or end - start >= 10:
            break
        end = min(duration, line["end"])
    return start, end


def boundaries(style, lines, beats, duration):
    if style == "fight-edits":
        times = beats[::2] if beats else range(1, int(duration) + 1)
    elif style in SPEECH and lines:
        times = [l["start"] for l in lines]
    else:
        return None
    cuts = [0.0]
    for t in times:
        if cuts[-1] + 0.32 <= t <= duration - 0.32:
            cuts.append(float(t))
    return cuts + [duration]


def decorate(style, shot, index, total, offset, clip, beats):
    start, end = shot["start"], shot["end"]
    if style == "heatmap":
        shot.pop("look_for", None)
        shot.pop("layers", None)
    elif style == "blockbuster" and shot.get("lyric"):
        shot["look_for"] = shot["lyric"]
        shot["role"] = "narrative"
    elif clip:
        shot["layers"] = [{"src": "main_clip", "in": round(offset + start, 3)}]
        shot.pop("look_for", None)
        if style in ("learned", "fight-edits", "dossier") and index % 2:
            shot["camera"] = {"from": [0.5, 0.5, 1.14], "to": [0.5, 0.5, 1.14]}
    if style == "triangle":
        shot["transition"] = ("slideleft", "slideright", "slideup")[index % 3] + ":0.2"
        if index % 2:
            shot["camera"] = "pull"
    if style == "fight-edits" and ((index + 1) % 4 == 0 or index == total - 1):
        if shot["layers"] == "auto":
            shot["layers"] = [{"src": "auto"}]
        impact = next((b for b in beats if start + 0.16 <= b <= end - 0.18), (start + end) / 2)
        shot["layers"][0]["freeze"] = [round(impact - start, 3), round(min(0.45, end - impact), 3)]
        shot["transition"] = "flash:0.08"


def mosaic(w, h, seconds):
    """Uncover a moving frame in diagonal waves of approximately square tiles."""
    cols, rows = (4, 7) if w < h else ((7, 4) if w > h else (5, 5))
    for row in range(rows):
        for col in range(cols):
            x, y = col * w // cols, row * h // rows
            tw, th = (col + 1) * w // cols - x, (row + 1) * h // rows - y
            delay = seconds * (col + row + (col * 3 + row) % 3) / (rows + cols)
            color = ("101924", "1D3441", "315665")[(col + 2 * row) % 3]
            yield (f"drawbox=x={x}:y={y}:w={tw}:h={th}:color=0x{color}:t=fill:"
                   f"enable='lt(t,{delay:.4f})'")


def learn(paths, output, force=False):
    import trend

    if output.suffix.lower() not in {".yaml", ".yml"}:
        raise ValueError("choose a .yaml output file")
    if output.exists() and not force:
        raise ValueError(f"{output} exists; choose another name or pass --force")
    with tempfile.TemporaryDirectory() as temp:
        reports = []
        for path in paths:
            if not path.is_file() or path.resolve() == output.resolve():
                raise ValueError(f"expected a local reference video: {path}")
            reports.append(trend.analyze(path.resolve(), Path(temp)))
    result = trend.recipe(reports, None)
    plan = result["plan"]
    settings = plan["sections"]["chorus"]
    band = result["trend"]["text"]["band"]
    if settings.get("lyric_style") and band:
        center = {"top": 0.22, "middle": 0.50, "bottom": 0.72}[band]
        plan["lyric_area"] = [0.09, round(center - 0.07, 2), 0.91, round(center + 0.07, 2)]
    elif not settings.get("lyric_style"):
        settings["lyric_style"] = "none"
    settings["shot_len"] = max(0.32, median(r["shot_sec"]["median"] for r in reports))
    beat_lengths = [r["shot_beats"] for r in reports if r["tempo"] and r.get("cut_on_beat", 0) >= 0.6]
    if len(beat_lengths) > len(reports) / 2:
        settings["shot_beats"] = median(beat_lengths)
    plan.update(preset="learned", sections={"*": settings})
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w" if force else "x", encoding="utf-8") as f:
        f.write(f"# MV Maker style from {len(reports)} reference(s), up to {trend.MAX_SEC}s each.\n")
        yaml.safe_dump(plan, f, sort_keys=False)
    print(f"[mv] saved {output} - reuse with mv auto <project> --plan \"{output}\"")
    print(f"  median shot: {settings['shot_len']}s, beat target: {settings.get('shot_beats', 'none')}")
    for note in result["trend"]["notes"][1:]:
        print("  " + note)
