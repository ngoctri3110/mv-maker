"""Dossier: vertical interview edits with timed type and verified document crops."""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import yaml
import editorial

FONTS = Path(__file__).resolve().parents[1] / "fonts"
FPS = 25
STYLES = {"close", "punch", "split", "behind", "rack", "paper", "negative", "number", "wide", "distribution"}
INK, CREAM, RED = "#11151a", "#f7f3e9", "#ff394f"


def starter(root, clip, shots, offset):
    """Offer the hook from mv auto as a new editable plan. Never replace manual work."""
    path = root/"dossier.yaml"
    if path.exists() or not clip.resolve().is_relative_to(root.resolve()) or not shots:
        return
    cues = []
    for shot in shots:
        words = str(shot.get("lyric") or "").split()
        if not words:
            continue
        groups = min(max(1, int((shot["end"]-shot["start"])/1.2)), (len(words)+6)//7)
        for i in range(groups):
            part = words[len(words)*i//groups:len(words)*(i+1)//groups]
            split = len(part)//2
            at = shot["start"]+(shot["end"]-shot["start"])*i/groups
            cues.append({"at": round(at,3) if cues else 0, "view": "punch" if len(cues)%2 else "close",
                         "text": [" ".join(part[:split]), " ".join(part[split:])]})
    if not cues:
        return
    data = {"slug":"dossier", "video":clip.resolve().relative_to(root.resolve()).as_posix(),
            "cuts":[{"speaker":"", "in":offset, "duration":shots[-1]["end"], "cues":cues}]}
    with path.open("x",encoding="utf8") as stream:
        yaml.safe_dump(data,stream,allow_unicode=True,sort_keys=False)
    print(f"[mv] new hook plan: {path} - preview with mv dossier \"{root}\"")


def number(x, lo, hi):
    x = float(x)
    if not lo <= x <= hi:
        raise ValueError(f"expected {lo}..{hi}, got {x}")
    return x


def asset(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"missing or external project asset: {name}")
    return path


def resolve_cue(cue, documents):
    """Match a translated keyword only to an explicitly indexed, local excerpt."""
    if cue.get("doc") == "auto":
        line = " ".join(cue["text"]).casefold()
        cue["doc"] = index_match(line,documents)
    if cue["view"] in ("paper", "negative", "rack", "number") and cue.get("doc") not in documents:
        raise ValueError("this view requires an indexed document")


def index_match(text, library):
    """Deterministic, auditable mapping from subtitle phrases to local B-roll."""
    hits = [(len(tag), key) for key, item in library.items()
            for tag in item.get("tags", []) if tag and tag.casefold() in text.casefold()]
    if not hits:
        raise ValueError(f"no indexed material matches {text!r}")
    return max(hits)[1]


def load(root, file):
    plan = yaml.safe_load(file.read_text(encoding="utf8"))
    if not isinstance(plan, dict) or not plan.get("cuts"):
        raise ValueError("a nonempty cuts list is required")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", plan["slug"]):
        raise ValueError("use a simple slug")
    for key in ("video", "music", "effect"):
        if plan.get(key):
            plan[key] = asset(root, plan[key])
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height:format=duration", "-of", "json", str(plan["video"])])
    meta = json.loads(probe)
    streams = {st["codec_type"]: st for st in meta["streams"]}
    if not {"audio", "video"} <= streams.keys():
        raise ValueError("a video with original audio is required")
    plan["size"] = tuple(streams["video"][k] for k in ("width", "height"))
    limit = float(meta["format"]["duration"])
    docs = plan.get("documents", {})
    for doc in docs.values():
        doc["image"] = asset(root, doc["image"])
        source = asset(root, doc["image"].with_suffix(".source.json"))
        info = json.loads(source.read_text(encoding="utf8"))
        if not info["lines"] or not info["quote"] or not info["url"].startswith("https://"):
            raise ValueError(f"missing provenance: {source}")
        doc["source"] = info
    if "editorial" in plan:
        brief = asset(root, plan["editorial"])
        editorial.prepare(plan, yaml.safe_load(brief.read_text(encoding="utf8")))
    clock = 0
    for cut in plan["cuts"]:
        cut["in"] = number(cut.get("in", 0), 0, limit)
        cut["frames"] = round(number(cut["duration"], 0.12, 300) * FPS)
        if not cut.get("silent") and cut["in"] + cut["frames"]/FPS > limit + .001:
            raise ValueError("cut outside source")
        cut["tail"] = number(cut.get("tail", 0), 0, cut["frames"]/FPS - .06)
        cut["fade"] = number(cut.get("fade", .016), .005, cut["frames"]/FPS - cut["tail"])
        if not isinstance(cut.get("speaker"),str):
            raise ValueError("speaker must be text")
        cut["offset"] = clock
        clock += cut["frames"]
        last = -1
        for cue in cut["cues"]:
            cue["frame"] = round(number(cue["at"], 0, 300)*FPS)
            closing = cue["view"] == "reflection" and plan.get("editorial") and cut is plan["cuts"][-1]
            if (cue["frame"] <= last or cue["frame"] >= cut["frames"]
                    or (last < 0 and cue["frame"] != 0) or (cue["view"] not in STYLES and not closing)):
                raise ValueError(f"invalid view or cue order: {cue}")
            last = cue["frame"]
            if not isinstance(cue["text"], list) or len(cue["text"]) != 2 or not all(
                    isinstance(s, str) for s in cue["text"]):
                raise ValueError("text needs [lead, emphasis]")
            if cut.get("silent") and not closing and cue["view"] not in ("paper", "negative", "number", "distribution"):
                raise ValueError("silent inserts require document, number or distribution views")
            if cue["view"] == "distribution":
                import distribution
                distribution.validate(cut, cue)
            focus = cue.get("focus", cut.get("focus", [.5,.5]))
            if not isinstance(focus,list) or len(focus)!=2:
                raise ValueError("focus requires two coordinates")
            cue["focus"] = [number(x,0,1) for x in focus]
            cue["zoom"] = number(cue.get("zoom", 1), .6, 3)
            if cue["view"]=="number" and not isinstance(cue.get("value"),str):
                raise ValueError("number requires a display value")
            if "count" in cue:
                cue["count"] = number(cue["count"],0,1e12)
            if "color" in cue and not re.fullmatch(r"#[0-9a-fA-F]{6}",cue["color"]):
                raise ValueError("color must be a six-digit hex color")
            if cue["view"]=="behind" and not isinstance(cue.get("back"),str):
                raise ValueError("behind requires background text")
            if cue.get("side","center") not in ("left","right","center"):
                raise ValueError("unknown caption side")
            if "beats" in cue:
                times = [number(t,0,300) for t in cue["beats"]]
                if len(times)!=len(cue["text"][1].split()) or sorted(times)!=times:
                    raise ValueError("supply one ordered offset per emphasized word")
                cue["beats"] = times
            resolve_cue(cue, docs)
        if last < 0:
            raise ValueError("missing cue")
    plan["frames"] = clock
    library = plan.get("broll", {})
    for item in library.values():
        item["path"] = asset(root, item["path"])
        info = subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
            "-show_entries","stream=width,height:format=duration","-of","json",str(item["path"])])
        info = json.loads(info)
        item["duration"] = float(info["format"]["duration"])
        if not info["streams"]:
            raise ValueError("B-roll must contain video")
    for _,cue,a,b in timeline(plan):
        if cue["view"] == "distribution" and b-a < FPS*5:
            raise ValueError("allow at least five seconds for a distribution")
        if "broll" in cue:
            if cue["view"] not in ("close","punch","wide"):
                raise ValueError("B-roll supports close, punch or wide")
            if cue["broll"]=="auto":
                cue["broll"] = index_match(" ".join(cue["text"]), library)
            clip = library[cue["broll"]]
            cue["from"] = number(cue.get("from",0),0,clip["duration"]-(b-a)/FPS+.001)
        if cue.get("beats") and cue["beats"][-1] > (b-a-1)/FPS:
            raise ValueError("word onset falls outside the cue")
        if "delay" in cue:
            cue["delay"] = number(cue["delay"],0,(b-a-1)/FPS)
    for start, end in plan.get("duck", []):
        number(start, 0, clock/FPS)
        number(end, start+.1, clock/FPS)
    if plan.get("editorial"):
        for warning in editorial.audit(plan):
            print(f"[mv] {warning}")
    return plan


def stamp(frame):
    ms = round(1000*frame/FPS)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def timeline(plan):
    for cut in plan["cuts"]:
        for idx, cue in enumerate(cut["cues"]):
            end = cut["cues"][idx+1]["frame"] if idx+1 < len(cut["cues"]) else cut["frames"]
            yield cut, cue, cut["offset"] + cue["frame"], cut["offset"] + end


def ease(t):
    return 1-(1-min(1, max(t, 0)))**3


@lru_cache(160)
def font(style, size):
    from PIL import ImageFont
    name = {"bold": "BeVietnamPro-ExtraBold.ttf", "label": "BeVietnamPro-SemiBold.ttf",
            "serif": "PlayfairDisplay[wght].ttf", "display": "Anton-Regular.ttf"}[style]
    return ImageFont.truetype(str(FONTS/name), size)


class Canvas:
    """Coordinates use a 720 x 1280 design grid. All typography renders at output resolution."""
    def __init__(self, plan, width):
        import cv2
        import numpy as np
        from PIL import Image
        self.p = plan
        self.w, self.h, self.s = width, width*16//9, width/720
        self.segment = None
        self.prev_mask = None
        self.docs = {}
        self.rng = np.random.default_rng(98)
        self.noise = self.rng.normal(0, 1.7, (self.h,self.w)).astype(np.int16)
        self.ramp = np.clip((np.arange(self.h)/self.s-612)/340, 0, 1).astype('float32')
        self.fade = np.broadcast_to(((1-self.ramp)*255).astype('uint8')[:,None,None], (self.h,self.w,3)).copy()
        self.lut = np.clip((np.arange(256)-18)*1.20+11,0,255).astype('uint8')
        for key, item in plan.get("documents", {}).items():
            with Image.open(item["image"]) as im:
                if max(im.size)>3600:
                    raise ValueError("use excerpt images no larger than 3600 pixels per side")
                page = np.array(im.convert("RGB"))
            boxes = []
            base = cv2.GaussianBlur(page, (0,0), 9)
            for line in item["source"]["lines"]:
                x,y,w,h = map(round,line)
                if min(x,y)<0 or min(w,h)<2 or x+w>page.shape[1]+1 or y+h>page.shape[0]+1:
                    raise ValueError(f"bad highlight bounds for {key}")
                base[y:y+h,x:x+w] = page[y:y+h,x:x+w]
                boxes.append((x,y,w,h))
            self.docs[key] = base, boxes, item["label"]
        if any(c["view"] in ("behind","rack") for _,c,_,_ in timeline(plan)):
            import footage
            try:
                self.segment = footage._segmenter()
            except RuntimeError as exc:
                print(f"[mv] {exc}. Using normal close-ups.")

    def text(self, im, x, y, value, style, size, color=CREAM, limit=620, anchor="mm"):
        from PIL import ImageDraw
        if not value:
            return
        f = font(style,max(1,round(size*self.s)))
        length = f.getlength(value)
        if length > limit*self.s:
            f = font(style,max(1,int(f.size*limit*self.s/length)))
        ImageDraw.Draw(im).text((round(x*self.s),round(y*self.s)),value,font=f,
                                fill=color,anchor=anchor,stroke_width=0)

    def document(self, cue, u, progress):
        import cv2
        import numpy as np
        from PIL import Image
        page, boxes, credit = self.docs[cue["doc"]]
        x0,y0 = min(b[0] for b in boxes),min(b[1] for b in boxes)
        rw = max(x+w for x,y,w,h in boxes)-x0
        rh = max(y+h for x,y,w,h in boxes)-y0
        # Establish the page before punching in to the selected line.
        settle = ease(u/.31)
        k = (.46+.49*settle+.05*progress)*min(609/rw,290/rh)*self.s
        a = cv2.getRotationMatrix2D((x0+rw/2,y0+rh/2),-1.8+2.4*progress,k)
        center = 366 if cue["view"]=="number" else 535
        a[:,2] += [self.w/2-x0-rw/2,(center+94*(1-settle))*self.s-y0-rh/2]
        neg = cue["view"]=="negative"
        arr = cv2.warpAffine(page,a,(self.w,self.h),borderValue=(255,255,255))
        if neg:
            arr = cv2.subtract(255,arr)
        for i,(x,y,w,h) in enumerate(boxes):
            frac = min(1,max(0,(progress-.12)*2.45*len(boxes)-i))
            if frac<=0:
                continue
            corners = cv2.transform(np.float32([[[x-3,y],[x+w*frac,y],[x+w*frac,y+h],[x-3,y+h]]]),a)
            mask = np.zeros((self.h,self.w),np.uint8)
            cv2.fillConvexPoly(mask,np.int32(corners[0]),255)
            area = arr[mask>0]
            arr[mask>0] = (255-area if neg else area)*np.float32([.62,.96,.51])
        arr[::3] = (arr[::3]*.96).astype('uint8')
        im = Image.fromarray(arr)
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        s = self.s
        d.rectangle((0,0,self.w,135*s), fill=INK if neg else "#f4f2ea")
        d.rectangle((116*s,165*s,604*s,225*s),fill=CREAM if neg else INK)
        self.text(im,360,195,credit,"label",24,INK if neg else CREAM,468)
        if cue["view"]=="number":
            d.rectangle((0,463*s,self.w,810*s),fill="#f4f2ea")
        return im

    def crop(self, frame, center, y, height, out_h):
        import cv2
        fh,fw = frame.shape[:2]
        h = max(2,min(fh,int(height*fh),int(fw*out_h/self.w)))
        w = round(h*self.w/out_h)
        x = max(0,min(fw-w,round(center*fw-w/2)))
        y = max(0,min(fh-h,round(y*fh-h/2)))
        return cv2.resize(frame[y:y+h,x:x+w],(self.w,out_h))

    def speaker(self, frame, cut, cue, u, progress):
        import cv2
        import numpy as np
        from PIL import Image
        bg = np.full((self.h,self.w,3),12,np.uint8)
        focus = cue.get("focus",cut.get("focus",[.5,.5]))
        view = cue["view"]
        h = round(self.s*955)
        if view=="split":
            sh = round(394*self.s)
            for j,cx in enumerate(focus[:2]):
                top = round((76+399*j)*self.s)
                bg[top:top+sh] = self.crop(frame,cx,.24,.39-.02*progress,sh)
        elif view=="wide":
            hh = round(self.w*frame.shape[0]/frame.shape[1])
            if hh>self.h:
                raise ValueError("wide view requires landscape footage")
            top = (self.h-hh)//2-round(141*self.s)
            top = max(0,top)
            bg[top:top+hh] = cv2.resize(frame,(self.w,hh))
        else:
            zoom = cue.get("zoom",1)*((1+.16*ease(u/.16)) if view=="punch" else 1)
            offset = round(240*self.s) if view=="behind" and self.segment else 0
            bg[offset:h] = self.crop(frame,focus[0],focus[1] if len(focus)>1 else .5,
                                     (1-.045*progress)/zoom,h-offset)
        bg = cv2.LUT(bg,self.lut)
        if self.segment and view in ("behind","rack"):
            small = cv2.resize(bg[:h],(288,382))
            mask = self.segment(small)
            if self.prev_mask is not None:
                mask = cv2.addWeighted(mask,.8,self.prev_mask,.2,0)
            self.prev_mask = mask
            alpha = cv2.resize(np.clip((mask-.25)*2,0,1),(self.w,h))
            alpha = cv2.GaussianBlur(alpha,(0,0),1.7)
            if view=="behind":
                layer = Image.new("RGB",(self.w,self.h),INK)
                self.text(layer,360,241,cue["back"],"display",int(215+28*ease(u/.24)),RED,665)
                self.text(layer,360,515,cue["back"],"display",246,"#383942",668)
                alpha[:offset] = 0
                back = np.array(layer)[:h]
            else:
                back = np.array(self.document(cue,u,progress))[:h]
                v = ease((progress-.23)/.48)
                if v<.95:
                    back = cv2.GaussianBlur(back,(0,0),max(1,8*(1-v)))
                if .05<v<1:
                    bg[:h] = cv2.GaussianBlur(bg[:h],(0,0),max(1,7*v))
                alpha *= 1-v
            bg[:h] = cv2.blendLinear(bg[:h],back,alpha,1-alpha)
        bg = cv2.multiply(bg,self.fade,scale=1/255)
        return Image.fromarray(bg)

    def frame(self, raw, cut, cue, age, length):
        import cv2
        import numpy as np
        from PIL import ImageDraw
        progress, u = age/length, age/FPS
        if not age:
            self.prev_mask = None
        style = cue["view"]
        if style == "reflection":
            if "kinetic" in cut:
                import kinetic_close
                return kinetic_close.render(self, cut, cue, age, length)
            return editorial.reflection(self,cut,age,length)
        doc = style in ("paper","negative","number")
        light = style in ("paper","number")
        if style == "distribution":
            import distribution
            im = distribution.picture(self, cue, progress, self.p.get("editorial", {}).get("lang"))
        elif doc:
            im = self.document(cue,u,progress)
        else:
            im = self.speaker(raw,cut,cue,u,progress)
        ink = INK if light else CREAM
        accent = cue.get("color","#b11a32" if light else RED)
        tag = cut["speaker"]
        lead,hit = cue["text"]
        d = ImageDraw.Draw(im)
        s = self.s
        d.rectangle((52*s,96*s,666*s,98*s),fill=ink)
        self.text(im,53,67,tag,"label",21,ink,352,"lm")
        self.text(im,666,67,cut.get("tag",""),"label",19,ink,234,"rm")
        if style=="number":
            value = cue["value"]
            if cue.get("count") and u<.62:
                value = str(round(cue["count"]*ease(u/.65)))
            self.text(im,360,623,value,"display",222*min(1,.74+.26*ease(u/.21)),accent,600)
        if style=="wide":
            self.text(im,360,185,cue.get("back",""),"display",96,accent)
        # A short lead, then word groups appearing on stress. Explicit offsets can
        # be set from the source transcript, independent of the camera changes.
        side = cue.get("side","center")
        x,anchor = {"left":(50,"lm"),"right":(670,"rm"),"center":(360,"mm")}[side]
        if doc:
            d.rectangle((0,795*s,self.w,self.h),fill="#f4f2ea" if light else "#10151a")
            d.rectangle((54*s,844*s,143*s,850*s),fill=accent)
        if cue.get("hold"):
            u += length/FPS + 1
        self.text(im,x,903+22*(1-ease(u/.22)),lead,"serif",63,ink,612,anchor)
        tokens = hit.split()
        delay = cue.get("delay",min(.23,length/FPS*.22))
        offsets = cue.get("beats") or [delay + j*min(.1,length/FPS*.32/max(1,len(tokens))) for j in range(len(tokens))]
        if offsets and u>=offsets[0]:
            count = sum(u>=v for v in offsets)
            text = " ".join(tokens[:count])
            size = (115 if hit.isupper() else 76)
            f = font("bold",round(size*s))
            size *= min(1,615*s/max(1,f.getlength(hit)))
            tint = accent if hit.isupper() or doc or "color" in cue else ink
            self.text(im,x,1001,text,"bold",size*(.84+.16*ease((u-offsets[0])/.15)),tint,615,anchor)
        if cue.get("note"):
            self.text(im,360,1120,cue["note"],"label",30,ink)
        arr = np.array(im)
        grain = np.roll(self.noise,int(u*603),axis=0)
        return cv2.add(arr,cv2.merge([grain]*3),dtype=cv2.CV_8U)


def video(plan, canvas, dest, sheet):
    import cv2
    import numpy as np
    fps = FPS
    sw,sh = plan["size"]
    thumbs = []
    encoder = None
    if not sheet:
        encoder = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24",
            "-s",f"{canvas.w}x{canvas.h}","-r",str(fps),"-i","-","-an","-c:v","libx264",
            "-preset","veryfast","-crf","19","-pix_fmt","yuv420p",str(dest)],stdin=subprocess.PIPE)
    try:
        for cut in plan["cuts"]:
            stream = None
            if not cut.get("silent"):
                stream = subprocess.Popen(["ffmpeg","-v","error","-ss",str(cut["in"]),"-i",str(plan["video"]),
                    "-vf",f"fps={fps}","-frames:v",str(cut["frames"]),"-pix_fmt","rgb24","-f","rawvideo","-"],
                    stdout=subprocess.PIPE)
            try:
                for owner, cue, start, end in timeline(plan):
                    if owner is not cut:
                        continue
                    extra = None
                    if cue.get("broll"):
                        extra = cv2.VideoCapture(str(plan["broll"][cue["broll"]]["path"]))
                        if not extra.isOpened():
                            raise ValueError("B-roll decode failed")
                        extra.set(cv2.CAP_PROP_POS_MSEC,1000*cue["from"])
                        source_fps = extra.get(cv2.CAP_PROP_FPS)
                        last = -1
                    for age in range(end-start):
                        raw = None
                        if stream:
                            raw = np.frombuffer(stream.stdout.read(sw*sh*3),np.uint8).reshape(sh,sw,3)
                        sample = age == int((end-start)*.73)
                        if sheet and not sample:
                            continue
                        if extra is not None:
                            target = int(age*source_fps/FPS)
                            while last<target:
                                ok, picture = extra.read()
                                if not ok:
                                    extra.release()
                                    raise ValueError("B-roll ended early")
                                last += 1
                            raw = cv2.cvtColor(picture,cv2.COLOR_BGR2RGB)
                        img = canvas.frame(raw,cut,cue,age,end-start)
                        if plan.get("editorial") and cue["view"] != "reflection":
                            if not hasattr(canvas,"opening"):
                                canvas.opening = img
                            canvas.last_picture = img
                        if sample:
                            thumbs.append(cv2.resize(img,(144,256),interpolation=cv2.INTER_AREA))
                        if encoder:
                            encoder.stdin.write(img.tobytes())
                    if extra is not None:
                        extra.release()
                if stream and stream.wait():
                    raise RuntimeError("video decode failed")
            finally:
                if stream and stream.poll() is None:
                    stream.kill()
                    stream.wait()
                if stream:
                    stream.stdout.close()
    finally:
        if encoder:
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("video encode failed")
    cols = min(len(thumbs),6)
    thumbs += [np.zeros_like(thumbs[0])]*(-len(thumbs)%cols)
    grid = np.vstack([np.hstack(thumbs[i:i+cols]) for i in range(0,len(thumbs),cols)])
    return cv2.imencode(".jpg",grid[:,:,::-1])[1].tobytes()


def mux(plan, picture, out):
    """Keep source speech in sync with the same frame counts as the visual cuts."""
    args = ["ffmpeg","-v","error","-y","-i",str(picture),"-i",str(plan["video"])]
    graph, mix = [], ["[speech]"]
    length = plan["frames"]/FPS
    for i,cut in enumerate(plan["cuts"]):
        dur = cut["frames"]/FPS
        take = dur-cut.get("tail",0)
        fade = cut.get("fade", .016)
        if cut.get("silent"):
            graph.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={dur}[s{i}]")
        else:
            graph.append(f'[1:a]atrim=start={cut["in"]}:duration={take},asetpts=PTS-STARTPTS,'
                         f'aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=0.009,'
                         f'afade=t=out:st={take-fade}:d={fade},apad,atrim=duration={dur}[s{i}]')
    count = len(plan["cuts"])
    graph.append("".join(f"[s{i}]" for i in range(count))+f"concat=n={count}:v=0:a=1,"
                 "highpass=f=80,equalizer=f=2500:t=q:w=1:g=1.5,loudnorm=I=-15:TP=-2:LRA=6,aresample=48000[speech]")
    idx = 2
    if plan.get("music"):
        args += ["-stream_loop","-1","-i",str(plan["music"])]
        gain = number(plan.get("music_db",0),-60,12)
        duck = "".join(f",volume=0.13:enable='between(t,{float(a)},{float(b)})'" for a,b in plan.get("duck",[]))
        graph.append(f"[{idx}:a]atrim=duration={length},asetpts=PTS-STARTPTS,volume={gain}dB{duck},"
                     f"afade=t=out:st={max(0,length-1.3)}:d=1.3[bed]")
        mix.append("[bed]")
        idx += 1
    if plan.get("effect"):
        args += ["-i",str(plan["effect"])]
        for j,(_,cue,start,_) in enumerate(timeline(plan)):
            if cue.get("hit"):
                delay = round(1000*start/FPS)
                gain = number(cue["hit"],-60,12)
                graph.append(f"[{idx}:a]atrim=duration=0.68,asetpts=PTS-STARTPTS,volume={gain}dB,"
                             f"afade=t=out:st=0.48:d=0.19,adelay={delay}:all=1[hit{j}]")
                mix.append(f"[hit{j}]")
    graph.append("".join(mix)+f"amix=inputs={len(mix)}:duration=first:normalize=0,"
                 f"alimiter=limit=0.91:level=false:latency=1,atrim=duration={length}[master]")
    subprocess.run(args+["-filter_complex",";".join(graph),"-map","0:v","-map","[master]",
                         "-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(out)],check=True)


def status(root):
    root = root.resolve()
    try:
        plan = load(root, root/"dossier.yaml")
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError, yaml.YAMLError) as exc:
        raise SystemExit(f"[mv] dossier: {exc}") from exc
    print(f"# {root.name} / Dossier: {len(plan['cuts'])} cuts, {plan['frames']/FPS:.2f}s")
    print(f"Source: {plan['video'].name} | Evidence: {len(plan.get('documents', {}))}")
    folder = root/"out"
    renders = list(folder.glob(plan["slug"]+"_*.mp4"))
    renders.extend((folder/"releases").glob(plan["slug"]+"-*/*.mp4"))
    for item in sorted(renders):
        print("Render:", item.relative_to(root))
    print(f'NEXT: review sources and cuts, then preview with mv dossier "{root}" --listen')


def command(args):
    root = Path(args.project).resolve()
    try:
        plan = load(root, Path(args.plan) if args.plan else root/"dossier.yaml")
        import dossier_delivery
        bundle = dossier_delivery.options(root, plan, args, FPS)
        rows = list(timeline(plan))
        print(f"[mv] {len(plan['cuts'])} cuts / {len(rows)} cues / {plan['frames']/FPS:.2f}s")
        if args.check:
            for key, doc in plan.get("documents", {}).items():
                print(f"{key}: {doc['label']} - {doc['source']['url']}")
            return
        import cv2
        cv2.setNumThreads(3)
        canvas = Canvas(plan,540 if args.mode=="proxy" or args.sheet else 1080)
        folder = root/"out"
        folder.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            work = Path(tmp)
            stage = work/"delivery"
            stage.mkdir()
            if bundle:
                destination, post, cover = bundle
                stem = destination.name
            else:
                destination = folder
                stem = plan["slug"]+"_"+("sheet" if args.sheet else args.mode)
            name = stage/stem
            target = name.with_suffix(".jpg" if args.sheet else ".mp4")
            if not bundle and (folder/target.name).exists() and not args.force:
                raise ValueError(f"{folder/target.name} exists, pass --force to replace")
            picture = work/"pictures.mp4"
            grid = video(plan,canvas,picture,args.sheet)
            if not args.sheet:
                mux(plan,picture,target)
                if getattr(args, "listen", False):
                    dossier_delivery.listen(target, plan, FPS, work)
            name.with_suffix(".jpg").write_bytes(grid)
            captions = subtitles(rows)
            name.with_suffix(".srt").write_text("\n\n".join(captions)+"\n",encoding="utf-8-sig")
            if plan.get("editorial"):
                name.with_suffix(".md").write_text(editorial.report(plan,FPS),encoding="utf8")
            if bundle:
                dossier_delivery.verify(target, plan, FPS, post, cover)
                destination.parent.mkdir(exist_ok=True)
                stage.rename(destination)
            else:
                for item in stage.iterdir():
                    item.replace(destination/item.name)
            target = destination/target.name
        print(f"[mv] {target}")
    except (ImportError, ValueError, KeyError, TypeError, OSError, RuntimeError,
            subprocess.CalledProcessError, yaml.YAMLError) as error:
        raise SystemExit(f"[mv] dossier: {error}") from error


def subtitles(rows):
    blocks = []
    for cut, cue, start, end in rows:
        if cue.get("view") == "reflection":
            if "kinetic" in cut:
                blocks.append([start + (12 if not cue["frame"] else 0), end, cue["text"][0]])
                continue
            middle = start + round(.34*(end-start))
            blocks.append([start+12,middle,cue["text"][0]])
            blocks.append([middle,end-12,cue["text"][1]])
            continue
        text = "\n".join(x for x in [cue.get("value"), *cue["text"], cue.get("note")] if x)
        if cue.get("view") == "distribution" and cue.get("beats") and all(cue["text"]):
            import math
            reveal = start + math.ceil(cue["beats"][0]*FPS)
            if start < reveal < end:
                blocks.append([start, reveal, cue["text"][0]])
                answer = [cue["text"][1], cue.get("note")]
                blocks.append([reveal, end, "\n".join(filter(None, answer))])
                continue
        if blocks and blocks[-1][2] == text:
            blocks[-1][1] = end
        else:
            blocks.append([start,end,text])
    return [f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}" for i,(a,b,text) in enumerate(blocks,1)]
