"""Source-aware editorial planning for Dossier. Keep editorial copy separate from speech."""
import subprocess
from pathlib import Path

import yaml

FIELDS = ("core_message", "audience_pain", "hook", "open_loop", "evidence",
          "plot_twist", "payoff", "reflection", "loop_ending")
ROLES = ("hook", "open_loop", "evidence", "plot_twist", "payoff")
LABELS = {
    "en": ("Main idea", "Audience concern", "Hook", "Open question", "Evidence",
           "Turn", "Takeaway", "Viewer question", "Loop"),
    "vi": ("Thông điệp", "Nỗi lo của người xem", "Mở đầu", "Câu hỏi dẫn dắt", "Dẫn chứng",
           "Chuyển góc nhìn", "Điều đọng lại", "Câu hỏi cho bạn", "Nối về đầu"),
}


def initialize(root, kinetic=False):
    file = root / "editorial.yaml"
    template = dict.fromkeys(FIELDS, "")
    template.update(evidence={}, reflection=["", ""], lang="en", seconds=8,
                    source_url="", source_start=0)
    if kinetic:
        template.update(seconds=11, kinetic={"label": "", "at": [3, 5.8]},
                        reflection=["First line\nTakeaway", "Your question?"])
    with file.open("x", encoding="utf8") as stream:
        stream.write("# Write the intent first. Evidence maps document IDs to supported claims.\n"
                     "# Reflection is [premise, question]. Add editorial: editorial.yaml and\n"
                     "# assign beat: hook, open_loop, evidence, plot_twist or payoff to each dossier cut.\n")
        yaml.safe_dump(template, stream, sort_keys=False)
    return file


def prepare(plan, brief):
    """Validate the brief before decoding and turn its final question into a silent cut."""
    if not isinstance(brief, dict):
        raise ValueError("editorial plan must be a mapping")
    for key in FIELDS:
        if key not in ("evidence", "reflection") and not valid_text(brief.get(key)):
            raise ValueError(f"editorial: complete {key}")
    evidence = brief.get("evidence")
    if not isinstance(evidence, dict) or not evidence or not all(valid_text(v) for v in evidence.values()):
        raise ValueError("editorial: map evidence IDs to supported claims")
    parts = brief.get("reflection")
    if not isinstance(parts, list) or len(parts) != 2 or not all(map(valid_text, parts)):
        raise ValueError("reflection requires [premise, question]")
    if any(len(part.splitlines()) > 3 or any(not line.strip() for line in part.splitlines())
           for part in parts):
        raise ValueError("use one to three nonempty lines per reflection paragraph")
    if not parts[1].rstrip().endswith(("?", "？", "؟")):
        raise ValueError("reflection must end with a question")
    if not 5 <= float(brief.get("seconds", 8)) <= 20:
        raise ValueError("use 5 to 20 seconds for the closing card")
    if not 0 <= float(brief.get("source_start", 0)) < 1e7:
        raise ValueError("invalid source_start")
    if brief.get("source_url") and not str(brief["source_url"]).startswith("https://"):
        raise ValueError("use HTTPS for source_url or leave it blank for local footage")
    roles = [cut.get("beat") for cut in plan["cuts"]]
    if roles[0] != "hook" or roles[-1] != "payoff" or any(role not in ROLES for role in roles):
        raise ValueError("assign each cut a beat, opening with hook and ending with payoff")
    if not all(role in roles for role in ROLES):
        raise ValueError("missing editorial beat: " + ", ".join(r for r in ROLES if r not in roles))
    if not roles.index("open_loop") < roles.index("evidence") < roles.index("payoff"):
        raise ValueError("place supporting evidence between the question and payoff")
    if not roles.index("open_loop") < roles.index("plot_twist") < roles.index("payoff"):
        raise ValueError("introduce the question before the turn and payoff")
    if plan["cuts"][0].get("silent"):
        raise ValueError("open on the interview, not a silent insert")
    if any(cue.get("view") == "reflection" for cut in plan["cuts"] for cue in cut["cues"]):
        raise ValueError("the editorial brief supplies the reflection automatically")
    closing = {"beat": "reflection", "speaker": LABELS.get(brief.get("lang"), LABELS["en"])[7],
                         "silent": True, "duration": float(brief.get("seconds", 8)),
                         "cues": [{"at": 0, "view": "reflection", "text": parts}]}
    if "kinetic" in brief:
        import kinetic_close
        closing["cues"] = kinetic_close.cues(brief)
        closing["kinetic"] = brief["kinetic"]
    plan["cuts"].append(closing)
    plan["editorial"] = brief


def valid_text(x):
    return isinstance(x, str) and bool(x.strip())


def audit(plan):
    """Only check evidence links after tag matching has resolved all document IDs."""
    brief = plan["editorial"]
    seen = set()
    for cut in plan["cuts"]:
        ids = {cue["doc"] for cue in cut["cues"] if cue.get("doc")}
        if cut["beat"] == "evidence" and not ids:
            raise ValueError("evidence cuts must show at least one document")
        seen.update(ids)
    if seen != set(brief["evidence"]):
        raise ValueError("evidence does not match displayed documents: " +
                         ", ".join(sorted(str(k) for k in seen.symmetric_difference(brief["evidence"]))))
    warnings = []
    vi = brief.get("lang") == "vi"
    if plan["cuts"][0]["frames"] > 125:
        warnings.append("Đoạn mở dài hơn 5 giây." if vi else "Opening exceeds 5 seconds.")
    if len(" ".join(brief["reflection"])) > 18*(plan["cuts"][-1]["duration"]-.5):
        warnings.append("Câu kết cần thêm thời gian đọc." if vi else "Allow more reading time for the question.")
    for i, cut in enumerate(plan["cuts"]):
        if not cut.get("silent") and not cut.get("speaker", "").strip():
            warnings.append(f"#{i+1}: " + ("Thiếu tên người nói." if vi else "Missing speaker."))
        if not i or cut.get("silent") or plan["cuts"][i-1].get("silent"):
            continue
        prev = plan["cuts"][i-1]
        if "in" in prev and "in" in cut:
            stop = prev["in"] + prev["frames"]/25 - prev.get("tail", 0)
            if prev["in"] <= cut["in"] < stop - .02:
                warnings.append(f"#{i} -> #{i+1}: " + ("Kiểm tra lời bị lặp ở điểm cắt." if vi
                                else "Review repeated source audio at the join."))
    if "kinetic" in brief:
        closing = plan["cuts"][-1]
        stops = [q["at"] for q in closing["cues"][1:]] + [closing["duration"]]
        for i, (cue, stop) in enumerate(zip(closing["cues"], stops), 1):
            if len(cue["text"][0]) > (stop-cue["at"]-.35)*18:
                warnings.append(f"#{i}: " + ("Chữ kết quá nhanh." if vi else "Closing text moves too fast."))
    return warnings


def report(plan, fps):
    brief = plan["editorial"]
    vi = brief.get("lang") == "vi"
    names = dict(zip(FIELDS, LABELS["vi" if vi else "en"]))
    def clock(t):
        return f"{int(t//60):02}:{t%60:05.2f}"
    lead = "Phỏng vấn gốc" if vi else "Source interview"
    src_label = (f"[{lead}]({brief['source_url']})" if brief.get("source_url")
                 else f"{lead} · {plan['video'].name}")
    lines = [f"# {brief['core_message']}", "", src_label, ""]
    for key in FIELDS[1:]:
        lines.extend(["## " + names[key], ""])
        if key == "evidence":
            for doc_id, claim in brief[key].items():
                doc = plan["documents"][doc_id]
                lines.append(f"- {claim} [{doc['label']}]({doc['source']['url']})")
        elif key == "reflection":
            lines.append(" ".join(" ".join(brief[key]).split()))
        else:
            lines.append(brief[key])
        lines.append("")
    lines.extend(["| Bản dựng | Nguồn | Vai trò | Nhân vật / thẻ chữ |" if vi else
                  "| Edit | Source | Beat | Speaker / insert |", "|---|---|---|---|"])
    for cut in plan["cuts"]:
        a = cut["offset"]/fps
        length = cut["frames"]/fps
        src = float(brief.get("source_start", 0)) + cut["in"]
        source = "—" if cut.get("silent") else f"{clock(src)}–{clock(src+length)}"
        lines.append(f"| {clock(a)}–{clock(a+length)} | {source} | {names[cut['beat']]} | {cut['speaker']} |")
    lines.extend(["", "## Kiểm tra lời và phụ đề" if vi else "## Speech and subtitle review", ""])
    for i, cut in enumerate(plan["cuts"], 1):
        if cut.get("silent"):
            for cue in cut["cues"]:
                if cue["view"] == "distribution":
                    lines.append(f"- {clock(cut['offset']/fps)} · " +
                                 ("Minh họa giả định" if vi else "Illustrative example") +
                                 f" · {cue['bins']}")
            continue
        end = float(brief.get("source_start", 0)) + cut["in"] + cut["frames"]/fps - cut.get("tail", 0)
        note = "Nghe đến" if vi else "Listen through"
        lines.append(f"- #{i} · {cut['speaker']} · {note} {clock(end)}")
        for cue in cut["cues"]:
            at = (cut["offset"] + cue["frame"])/fps
            lines.append(f"  - {clock(at)} · " + " ".join(cue["text"]).strip())
    for warning in audit(plan):
        lines.append("\n- " + warning)
    return "\n".join(lines) + "\n"


def reflection(canvas, cut, age, length):
    """Keep the editor's question apart from the interview and close on frame one."""
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw
    from dossier import ease
    u = age / length
    im = Image.new("RGB", (canvas.w, canvas.h), "#0b0d10")
    s = canvas.s
    draw = ImageDraw.Draw(im)
    canvas.text(im, 360, 245, cut["speaker"].upper(), "label", 23)
    line = 48 * ease(u/.14)
    draw.rectangle(((360-line)*s,296*s,(360+line)*s,300*s), fill="#ff394f")
    for j, paragraph in enumerate(cut["cues"][0]["text"]):
        rows = paragraph.splitlines()
        for i, row in enumerate(rows):
            start = (.04 if not j else .34) + i*.11
            if u < start:
                continue
            amt = ease((u-start)/.09)
            yy = (477 if not j else 789) + (i-(len(rows)-1)/2)*(83 if not j else 100)
            target = (165,244,147) if j and i==len(rows)-1 else (247,243,233)
            color = tuple(int(12+(v-12)*amt) for v in target)
            canvas.text(im, 360, yy+22*(1-amt), row, "bold" if j else "serif", 73 if j else 60, color)
    img = np.asarray(im)
    if age < 12:
        a = ease(age/12)
        return cv2.addWeighted(canvas.last_picture, 1-a, img, a, 0)
    remaining = length-age-1
    if remaining < 12:
        a = (1-remaining/12)**2
        return cv2.addWeighted(img, 1-a, canvas.opening, a, 0)
    return img


def command(args):
    import dossier
    root = Path(args.project).resolve()
    try:
        if args.init:
            print(f"[mv] {initialize(root, getattr(args, 'kinetic', False))}")
            return
        if getattr(args, 'kinetic', False):
            raise ValueError("use --kinetic with --init or edit kinetic in editorial.yaml")
        plan = dossier.load(root, Path(args.plan) if args.plan else root/"dossier.yaml")
        if not plan.get("editorial"):
            raise ValueError("add editorial: editorial.yaml to the dossier plan")
        print(report(plan, dossier.FPS))
    except (ValueError, OSError, TypeError, KeyError, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"[mv] editorial: {exc}") from exc
