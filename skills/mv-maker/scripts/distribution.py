"""Small ordered samples for an explicitly hypothetical editorial insert."""


def validate(cut, cue):
    if not cut.get("silent") or "doc" in cue or cut.get("beat") == "evidence":
        raise ValueError("distribution is a silent illustration, never a document or evidence")
    bins = cue.get("bins")
    if not isinstance(bins, list) or not 2 <= len(bins) <= 5:
        raise ValueError("bins must list two to five ordered counts")
    if any(type(n) is not int or n < 0 or n > 6 for n in bins) or not 3 <= sum(bins) <= 12:
        raise ValueError("use 0..6 per bin, 3..12 items in total")
    if bins.count(max(bins)) != 1:
        raise ValueError("illustration requires one most frequent category")
    if not cut.get("speaker", "").strip():
        raise ValueError("credit the editorial insert")


def picture(canvas, cue, t, lang):
    from PIL import Image, ImageDraw
    from dossier import ease

    counts = cue["bins"]
    n = sum(counts)
    peak = counts.index(max(counts))
    middle = {(n-1)//2, n//2}
    gold, mint, cream = "#ffca80", "#80f5c6", "#fff7ed"
    bg = "#0b171d"
    im = Image.new("RGB", (canvas.w, canvas.h), bg)
    draw = ImageDraw.Draw(im)
    s = canvas.s
    mix = ease((t-.44)/.23)
    vi = lang == "vi"
    canvas.text(im, 356, 167, "VÍ DỤ GIẢ ĐỊNH" if vi else "ILLUSTRATIVE EXAMPLE", "label", 24, cream)
    phase = 0 if t < .23 else 1 if t < .44 else 2
    titles = (["Mỗi ô là một kết quả", "Cột cao nhất", "Vị trí giữa dãy"] if vi else
              ["One result per tile", "Most frequent", "Middle of the sequence"])
    canvas.text(im, 356, 251, titles[phase], "bold", 46, [cream, gold, mint][phase])
    step = 586 / len(counts)
    stride = min(76, 586/n)
    k = 0
    for j, count in enumerate(counts):
        x = 350 + (j-(len(counts)-1)/2)*step
        letter = chr(65+j)
        if mix < .5:
            canvas.text(im, x, 735, letter, "bold", 30, gold if phase == 1 and j == peak else cream)
        for row in range(count):
            f = ease((t-.14*k/n)/.07)
            xx = x*(1-mix)+(350+(k-(n-1)/2)*stride)*mix
            yy = (657-58*row)*(1-mix)+518*mix+22*(1-f)
            w = ((1-mix)*min(101,step-15)+mix*(stride-6))*.5
            tint = "#28434f"
            if j == peak and phase == 1:
                tint = gold
            elif mix > .92 and k in middle:
                tint = mint
            if f:
                draw.rounded_rectangle(((xx-w)*s, (yy-24)*s, (xx+w)*s, (yy+24)*s),
                                       radius=6*s, fill=tint)
                canvas.text(im, xx, yy, str(k+1), "bold", 25, bg if tint in (mint, gold) else cream)
                if mix > .92:
                    canvas.text(im, xx, 588, letter, "label", 23, mint if k in middle else cream)
            k += 1
    return im

