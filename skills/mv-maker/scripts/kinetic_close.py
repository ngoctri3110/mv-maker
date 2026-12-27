"""Music-only Dossier outro. The same three cues drive the picture, proof and SRT."""
import math
import re


def cues(brief):
    config = brief["kinetic"]
    if not isinstance(config, dict) or set(config) - {"label", "pivot", "at"}:
        raise ValueError("kinetic accepts label, pivot and at")
    label = config.get("label", "")
    if not isinstance(label, str) or "\n" in label or len(label) > 42:
        raise ValueError("use a short single-line kinetic label")
    premise, question = brief["reflection"]
    rows = premise.splitlines()
    if len(rows) != 2:
        raise ValueError("kinetic needs two lines in the premise: setup and takeaway")
    duration = float(brief.get("seconds", 8))
    times = config.get("at", [duration * .27, duration * .53])
    if not isinstance(times, list) or len(times) != 2:
        raise ValueError("kinetic.at requires two cue times")
    a, b = map(float, times)
    if not (1 <= a <= b - 1 and b <= duration - 2):
        raise ValueError("allow at least 1, 1 and 2 seconds for the three kinetic beats")
    result = []
    for start, text in zip([0, a, b], [*rows, question]):
        result.append(dict(at=start, view="reflection", text=[text, ""]))
    if "pivot" in config:
        pair = config["pivot"]
        if not isinstance(pair, list) or len(pair) != 2 or pair[0] == pair[1]:
            raise ValueError("kinetic.pivot requires two quoted numbers")
        for cue, token in zip(result[1:], pair):
            if not isinstance(token, str) or not re.fullmatch(r"[0-9]{1,4}", token):
                raise ValueError("quote each pivot number (1-4 digits)")
            line = " ".join(cue["text"][0].split())
            matches = list(re.finditer(r"(?<!\w)" + token + r"(?!\w)", line))
            if len(matches) != 1:
                raise ValueError(f"expected one standalone {token} in {line!r}")
            match = matches[0]
            suffix = line[match.end():].strip()
            if suffix in (".", "!", "。"):
                suffix = ""
            cue["pivot_parts"] = (line[:match.start()].strip(), token, suffix)
    return result


def balance(line, threshold):
    """Break a long phrase near its centre, preferring a natural clause boundary."""
    if len(line) <= threshold:
        return [line]
    spaces = [j for j, ch in enumerate(line) if ch.isspace()]
    if not spaces:
        return [line]
    mid = min(spaces, key=lambda j: abs(j-len(line)/2) - (4 if line[j-1] in ",.!?" else 0))
    return [line[:mid], line[mid+1:]]


def render(canvas, cut, cue, age, length):
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw
    from dossier import ease, font

    s = canvas.s
    index = cut["cues"].index(cue)
    t = age / length
    bg, ivory, gold, mint = (8, 19, 22), (249, 245, 230), (255, 202, 127), (137, 246, 202)
    image = Image.new("RGB", (canvas.w, canvas.h), bg)
    draw = ImageDraw.Draw(image)
    label = cut["kinetic"].get("label") or cut["speaker"].upper()
    canvas.text(image, 344, 178, label, "label", 25, mint, 556)
    fade = ease((1-t)/.15) if index == 2 else ease((1-t)/.1)

    def show(text, y, size, color, start, style="bold", x=344, keep=False):
        amount = ease((t-start)/.14)
        level = amount * (1 if keep else fade)
        tint = tuple(round(a+(b-a)*level) for a, b in zip(bg, color))
        canvas.text(image, x, y + 30*(1-amount), text, style, size, tint, 564)

    if "pivot_parts" in cue:
        before, token, after = cue["pivot_parts"]
        top = balance(before, 20)
        for j, row in enumerate(top):
            show(row, 347-(len(top)-1-j)*77, 59, ivory, .02+j*.05,
                 "serif" if j == 0 else "bold")
        for j in range(60):
            theta = j*math.pi/30
            def point(radius):
                return (round((344+radius*math.sin(theta))*s),
                        round((651-radius*math.cos(theta))*s))
            color = gold if j % 3 == 0 and j < t*120 else "#345450"
            draw.line([point(224), point(238 if j % 3 == 0 else 230)], fill=color, width=max(1, round(2*s)))
        previous = cut["cues"][1]["pivot_parts"][1]
        grows = len(previous) == 1 and len(token) == 2 and token.endswith(previous)
        if index == 2 and grows:
            # Keep the first number on screen while a new leading digit slides in.
            size = 258
            face = font("bold", round(size*s))
            shift_right = face.getlength(token[0])/(2*s)
            shift_left = face.getlength(previous)/(2*s)
            move = ease(t/.16)
            show(previous, 651, 310+(size-310)*move, mint, -.2, x=344+shift_right*move)
            show(token[0], 651, size, mint, .12, x=344-shift_left)
        else:
            following = cut["cues"][2]["pivot_parts"][1]
            carry = index == 1 and len(token) == 1 and len(following) == 2 and following.endswith(token)
            show(token, 651, min(310, 520/len(token)), mint, .13, keep=carry)
        for j, row in enumerate(balance(after, 18)):
            show(row, 944+j*84, 74, gold, .24+j*.04)
    else:
        lines = cue["text"][0].splitlines()
        if len(lines) == 1:
            lines = balance(lines[0], 14)
        for j, line in enumerate(lines):
            y = 620+(j-(len(lines)-1)/2)*120
            if j == 0 and len(lines) > 1:
                show(line, y, 70, ivory, .07, "serif")
            else:
                show(line, y, 94 if index == 0 else 76, gold if index == 0 else mint, .07+j*.08)
        radius = round(157*s*ease((t-.21)/.26)*fade)
        draw.line([round(344*s)-radius, round(862*s), round(344*s)+radius, round(862*s)],
                  fill=gold, width=max(1, round(4*s)))
    arr = np.asarray(image)
    if index == 0 and age < 12:
        a = ease(age/12)
        return cv2.addWeighted(canvas.last_picture, 1-a, arr, a, 0)
    if index == 2 and length-age <= 12:
        return cv2.addWeighted(arr, (length-age-1)/11, np.full_like(arr, bg), (12-length+age)/11, 0)
    return arr

