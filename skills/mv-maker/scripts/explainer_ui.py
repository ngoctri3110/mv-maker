"""Explainer catalog commands. Gallery output is one offline HTML document with two real renders per card."""
from __future__ import annotations

import base64
import hashlib
import html
import json
import math
from pathlib import Path
import re
import tempfile

import yaml

import workspace

import explainer_catalog as catalog
import motion

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MV Maker / Explainer library</title>
<style>
*{box-sizing:border-box}body{background:#121418;color:#f6f4ee;font:16px/1.45 system-ui;margin:auto;max-width:1720px;padding:3vw}
header{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap}
h1{font-size:clamp(32px,4vw,66px);letter-spacing:-.055em;margin:.1em 0 .25em} h2{font-size:21px;margin:8px 0;line-height:1.15}
nav{position:sticky;top:0;display:flex;gap:12px;padding:14px 0;background:#121418;flex-wrap:wrap;border-bottom:1px solid #343941}
input,select,button{background:#252930;border:1px solid #3c444c;padding:11px;color:inherit;border-radius:6px;font:inherit}
input{flex:1;min-width:160px}button{cursor:pointer}button:hover,button:focus{border-color:#96e9cc}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,400px),1fr));gap:38px 24px;margin:24px 0}
article{display:flex;flex-direction:column}article[hidden]{display:none}figure{display:grid;grid-template-columns:3.16fr 1fr;gap:6px;margin:0 0 12px}
img{width:100%;border-radius:5px;background:#090b10}p{margin:2px 0 14px;color:#b9c0cd}
small,a,output{color:#96e9cc}code{overflow-wrap:anywhere;text-align:left;font-size:13px}article .copy{margin-top:auto;text-align:left}
article .play{padding:0;background:none;border:0;text-align:left;position:relative}
.play span{position:absolute;left:10px;bottom:22px;background:#101418e0;padding:6px 12px;border-radius:18px}
dialog{width:94vw;background:#16181e;color:white;border:0;padding:12px}dialog::backdrop{background:#000d}
iframe{border:0;width:100%;height:79vh;display:block;margin-top:8px}pre{white-space:pre-wrap}
</style><header><h1>Explainer library</h1><output></output></header>
<p>MV Maker · Click a poster to play the animation. Copy the command below it to render an MP4.</p>
<nav><input type="search" aria-label="Search" placeholder="Search styles, subjects or IDs">
<select aria-label="Collection"><option value="">All collections</option>"""
END = r"""</main><footer>Templates by Crazy Mei · <a href="https://github.com/doorlessai/explainer-video">Explainer Video</a>
 · MIT · Check each style's source credits before publishing.</footer>
<dialog><header><strong></strong><button>Close</button></header>
<iframe sandbox="allow-scripts" title="Template preview"></iframe></dialog>
<script>
const input=document.querySelector('input'), select=document.querySelector('select'), cards=[...document.querySelectorAll('article')];
function filter(){
 let n=0;
 for(const card of cards){
   card.hidden=(select.value && select.value!==card.dataset.group) || !card.textContent.toLowerCase().includes(input.value.toLowerCase());
   if(!card.hidden) n++;
 }
 document.querySelector('output').textContent=n+' / '+cards.length+' styles';
}
input.oninput=select.onchange=filter; filter();
for(const b of document.querySelectorAll('.copy')) b.onclick=async()=>{
 const label=b.querySelector('code'), value=label.textContent;
 try{await navigator.clipboard.writeText(value); b.querySelector('small').textContent='Copied';}
 catch{const r=document.createRange();r.selectNodeContents(label);getSelection().removeAllRanges();getSelection().addRange(r);}
};
const dialog=document.querySelector('dialog'), viewer=dialog.querySelector('iframe');
dialog.querySelector('button').onclick=()=>dialog.close();
dialog.onclose=()=>viewer.removeAttribute('srcdoc');
const library=JSON.parse(document.getElementById('sources').textContent);
const modules='<script type="importmap">'+JSON.stringify({imports:library.imports})+'<'+ '/script>';
for(const b of document.querySelectorAll('.play')) b.onclick=()=>{
 const id=b.dataset.id;
 dialog.querySelector('strong').textContent=id;
 const code=new TextDecoder().decode(Uint8Array.from(atob(library.templates[id]), c=>c.charCodeAt(0)));
 const policy='<meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; script-src &apos;unsafe-inline&apos; data:; style-src &apos;unsafe-inline&apos;; img-src data: blob:">';
 viewer.srcdoc=code.replace(/<head>|<html[^>]*>(?!\s*<head>)/i, tag=>tag+policy+modules);
 dialog.showModal();
};
</script></html>"""


def player(entries):
    """An offline import map. Only the selected, verified template runs in a sandboxed iframe."""
    index = json.loads(catalog.INDEX.read_text(encoding="utf-8"))
    three = motion.ROOT / "node_modules/three"
    modules, templates = {}, {}

    def encode(source):
        # Data URL modules need bare specifiers instead of relative path imports.
        source = source.replace("/core/runtime/", "ev/").replace("/node_modules/three/", "three/")
        source = re.sub(r"""(from\s+["'])\./([a-z-]+\.js)""", r"\1ev/\2", source)
        return base64.b64encode(source.encode()).decode()

    for rel, expected in index["files"].items():
        name = Path(rel)
        if name.suffix == ".html" and catalog.PREFIX + name.parts[1] not in entries:
            continue
        data = (catalog.ROOT / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("catalog source changed: " + rel)
        code = data.decode()
        if name.suffix == ".js":
            if name.name == "stage.js":
                code = code.replace("!this.captureMode && !this.minimalHud", "!this.captureMode")
            modules["ev/" + name.name] = "data:text/javascript;base64," + encode(code)
        else:
            code = re.sub(r'<script\s+type=["\']importmap["\'].*?</script>', "", code, flags=re.S)
            templates[name.parts[1]] = encode(code)
    for rel in ("build/three.module.js", "examples/jsm/geometries/RoundedBoxGeometry.js",
                "examples/jsm/objects/MarchingCubes.js", "examples/jsm/utils/BufferGeometryUtils.js",
                "examples/jsm/environments/RoomEnvironment.js"):
        modules["three/" + rel] = "data:text/javascript;base64," + encode((three / rel).read_text(encoding="utf-8"))
    modules["three"] = modules["three/build/three.module.js"]
    notices = "\n".join((folder / "LICENSE").read_text(encoding="utf-8") for folder in (catalog.ROOT, three))
    if "explainer:vox-halftone" in entries:
        notices += "\n" + "\n".join(catalog.credits(["explainer:vox-halftone"]))
    sources = json.dumps(dict(imports=modules, templates=templates))
    return (f'<script type="application/json" id="sources">{sources}</script>'
            f'<details><summary>Licenses and source credits</summary><pre>{html.escape(notices)}</pre></details>')


def job(key, aspect, file, *, frames=1, poster=True, inspect=None):
    w, h = (960, 540) if aspect == "16:9" else (540, 960)
    cfg = motion.normalize({"style": key, "mode": "original"})
    return dict(scene=cfg, start=0, lines=[], fps=24, width=w, height=h, frames=frames, poster=poster,
                features=[[0, 0, 0]] * frames, out=str(file), inspect=str(inspect) if inspect else None)


def gallery(entries, folder, dest):
    cards = []
    jobs = []
    for key, row in entries.items():
        for aspect in ("16:9", "9:16"):
            thumb = job(key, aspect, folder / f"{len(jobs)}.jpg")
            thumb.update(width=thumb["width"]//2, height=thumb["height"]//2)
            jobs.append(thumb)
    for i in range(0, len(jobs), 16):
        motion.run(jobs[i:i+16])
        print(f"[mv] gallery: {min(i+16, len(jobs))}/{len(jobs)} frames", flush=True)
    for i, (key, row) in enumerate(entries.items()):
        pictures = ""
        for aspect, spec in zip(("16:9", "9:16"), jobs[2*i:2*i+2]):
            jpg = base64.b64encode(Path(spec["out"]).read_bytes()).decode()
            pictures += f'<img alt="{aspect}" loading="lazy" src="data:image/jpeg;base64,{jpg}">'
        group = row["collection"]
        title, text = html.escape(row["titleEn"]), html.escape(row["taglineEn"])
        cards.append(f'<article data-group="{group}"><button class="play" data-id="{row["id"]}">'
                     f'<figure>{pictures}</figure><span>▶ Play</span></button>'
                     f'<small>{row["order"]:03d} · {html.escape(catalog.COLLECTIONS[group])} · {row["duration"]}s</small>'
                     f'<h2>{title}</h2><p>{text}</p><button class="copy"><small>Copy</small><br>'
                     f'<code>mv styles preview {html.escape(key)}</code></button></article>')
    groups = {row["collection"] for row in entries.values()}
    menu = "".join(f'<option value="{k}">{html.escape(v)}</option>' for k, v in catalog.COLLECTIONS.items() if k in groups)
    staged = folder / "index.html"
    staged.write_text(PAGE + menu + "</select></nav><main>" + "".join(cards)
                      + END.replace("</main>", "</main>" + player(entries)), encoding="utf-8")
    staged.replace(dest)


def styles(a):
    if a.provider == "local":
        raise ValueError("select --provider explainer for external styles")
    entries = catalog.select(a.collection)
    if a.action == "list":
        for key, row in entries.items():
            print(f"{row['order']:03d}  {row['collection']:16} {key:46} {row['duration']:>3}s  {row['titleEn']}")
        print(f"[mv] {len(entries)} Explainer styles")
        return
    if a.action == "recommend":
        if not a.target:
            raise ValueError("supply a project or topic")
        path = Path(a.target) / "storyboard.yaml"
        if path.is_file():
            project = yaml.safe_load(path.read_text(encoding="utf-8"))
            topic = " ".join([str(project.get("title", "")), *(str(s.get("intent", "")) for s in project["shots"])])
        else:
            topic = a.target
        print(", ".join(catalog.rank(topic, a.collection)[:3]))
        return
    if a.action == "gallery":
        default = "gallery-" + (a.collection or "all") + ".html"
    else:
        key = catalog.PREFIX + (a.target or "").removeprefix(catalog.PREFIX)
        if key not in entries:
            raise ValueError("choose an ID from mv styles list --provider explainer")
        row = entries[key]
        default = row["id"] + "-" + a.format.replace(":", "x") + ".mp4"
    if a.action == "inspect":
        with tempfile.TemporaryDirectory() as d:
            labels = Path(d) / "labels.json"
            motion.run([job(key, a.format, Path(d)/"sample.jpg", frames=16, inspect=labels)])
            print(json.dumps({**row, "sampledLabels": json.loads(labels.read_text(encoding="utf-8")),
                              "payload": row["id"] in catalog.PAYLOAD_STYLES}, ensure_ascii=False, indent=2))
        return
    dest = (Path(a.out) if a.out else workspace.location()[0] / "previews" / "explainer" / default).resolve()
    if dest.suffix.lower() != Path(default).suffix or dest.exists() and not a.force:
        raise ValueError(f"choose an unused {Path(default).suffix} output or pass --force")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp)
        if a.action == "gallery":
            gallery(entries, folder, dest)
        else:
            duration = a.duration if a.duration is not None else row["duration"]
            if not math.isfinite(duration) or not 0 < duration <= 600:
                raise ValueError("preview duration must be in (0,600] seconds")
            path = folder / "preview.mp4"
            motion.run([job(key, a.format, path, frames=max(1, round(duration * 24)), poster=False)])
            path.replace(dest)
    print(f"[mv] wrote {dest}")
