"""GPU shader backgrounds (ModernGL / OpenGL 3.3) - procedural, 3D-looking scenes that move with the song.

A source `gen: "<shader>:<colours>"` with one of the kinds in SHADERS renders on the GPU instead of FFmpeg:
every frame gets the song's beat pulse, beat clock, bass / mid / high energy and a 24-band spectrum, so the
background breathes with the music. Optional per-source `shader: {speed, react, seed, ss, motion_blur, file}`;
storyboard `shader_quality: draft|normal|high|ultra` sets supersampling + motion blur for finals.
`gen: "glsl:<colours>"` + `shader: {file: shaders/x.frag}` runs a project's own fragment shader (same uniforms).

Rendered clips are cached in build/<mode>/shader by everything that changes the pixels. Without ModernGL or an
OpenGL context the caller falls back to a similar FFmpeg generator (SHADERS[k]["fallback"]).
"""
from __future__ import annotations

import bisect
import concurrent.futures
import hashlib
import json
import math
import subprocess
import threading
import time
from pathlib import Path

VERSION = "2"
NBANDS = 24
# An OpenGL context belongs to the thread that made it: every GL call runs on this one thread
# (shots render in a thread pool; their shader clips queue here).
_GL = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="mv-gl")
_CTX = None
_CTX_ERR: str | None = None


class Unavailable(RuntimeError):
    """ModernGL missing or no OpenGL 3.3 context - render a fallback instead."""


# ------------------------------------------------------------------------------------------------ GLSL
HEADER = """#version 330
uniform vec2 R;            // render size in pixels
uniform float T;           // song time in seconds (x speed)
uniform float BEAT;        // 1 on each beat, decays to 0 (~0.15 s)
uniform float BAR;         // same on downbeats (~0.35 s)
uniform float BEATS;       // continuous beat clock: beat index + phase (tempo-locked motion)
uniform float DIST;        // travelled distance: grows faster when the song is loud / on beats
uniform float BASS, MID, HIGH, LEVEL;   // smoothed band energies 0..1 (x react)
uniform float SPEC[24];    // log-spaced spectrum 40 Hz - 11 kHz, 0..1
uniform float VOX;         // vocal energy, fast (the vocal stem after mv stems, else the mix's mid band)
uniform float AGO[4];      // seconds since the last 4 beats (99 = none)
uniform vec3 C0, C1, C2;   // palette: base, main, accent
uniform float SEED;
uniform float GAIN;        // motion-blur sample weight (internal)
out vec4 O;
#define PI 3.14159265
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float vnoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+1.),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vnoise(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
float fbm3(vec2 p){float a=.5,s=0.;for(int i=0;i<3;i++){s+=a*vnoise(p);p=mat2(1.6,1.2,-1.2,1.6)*p;a*=.5;}return s;}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
vec3 pal(float t){t=fract(t)*3.;return t<1.?mix(C0,C1,t):t<2.?mix(C1,C2,t-1.):mix(C2,C0,t-2.);}
float aline(float d,float w){float f=fwidth(d)*1.5+1e-5;return 1.-smoothstep(w-f,w+f,d);}  // antialiased line
vec3 scene(vec2 p);
void main(){
  vec2 p=(gl_FragCoord.xy-.5*R)/min(R.x,R.y);   // centred, short side = 1
  O=vec4(max(scene(p),0.)*GAIN,GAIN);
}
"""

RESOLVE = """#version 330
uniform sampler2D ACC; uniform int SS; uniform float FRAME;
out vec4 O;
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){
  ivec2 b=ivec2(gl_FragCoord.xy)*SS; vec3 c=vec3(0.);
  for(int y=0;y<SS;y++)for(int x=0;x<SS;x++)c+=texelFetch(ACC,b+ivec2(x,y),0).rgb;
  c/=float(SS*SS);
  c=c/(1.+max(c-.8,0.));                                         // soft highlight roll-off
  c+=(h21(gl_FragCoord.xy+fract(FRAME*.618)*97.)-.5)/255.;       // dither: no banding in gradients
  O=vec4(c,1.);
}
"""

VERT = "#version 330\nin vec2 P; void main(){gl_Position=vec4(P,0.,1.);}"

SHADERS: dict[str, dict] = {
    "tunnel": dict(cols=["#07060f", "#3fd0ff", "#ff2e88"], fallback="particles", cost=1,
                   about="neon tunnel flying forward; speed surges with the music, rings flash on beats (EDM, synth-pop, drive)",
                   glsl="""
vec3 scene(vec2 p){
  p*=rot(.25*sin(BEATS*PI/8.));
  float r=length(p), a=atan(p.y,p.x);
  float z=.35/(r+.03)+DIST*1.4;
  float ring=abs(fract(z)-.5), rib=abs(fract(a/PI*6.+.15*sin(z*.4))-.5);
  float fog=smoothstep(.0,.55,r);
  float lines=aline(.5-ring,.04)+.55*aline(.5-rib,.035);
  float flash=step(h11(floor(z)+SEED),.3)*BEAT;
  vec3 col=C0*(.5+.5*fog)+C1*lines*fog*(.55+.9*BASS)+C2*flash*aline(.5-ring,.06)*2.2*fog;
  col+=mix(C1,C2,.5)*.35*exp(-r*7.)*(.5+LEVEL+BEAT);
  return col;
}"""),
    "warp": dict(cols=["#03030a", "#9fd8ff", "#ffd27a"], fallback="particles", cost=1,
                 about="hyperspace star streaks rushing out of the centre; they stretch on bass hits (intro, drop, sci-fi, rap)",
                 glsl="""
vec3 scene(vec2 p){
  float a=atan(p.y,p.x), r=length(p);
  vec3 col=C0*(1.-.6*r);
  for(int i=0;i<3;i++){
    float fi=float(i), n=150.+fi*95.;
    float u=a/(2.*PI)*n, id=floor(u);
    float h=h11(id+fi*31.+SEED);
    float z=fract(DIST*(.18+.14*h)+h*7.);
    float pr=z*z*1.25;
    float len=.015+.3*z*z*(.35+BASS+.8*BEAT);
    float ang=abs(fract(u)-.5)/n*2.*PI*r;
    float s=aline(ang,.0012+.002*z)*smoothstep(pr-len,pr,r)*(1.-smoothstep(pr,pr+.004,r));
    col+=mix(C1,C2,h11(id*3.7+fi))*s*(.4+2.2*z)*step(.3,h11(id*1.3+fi*5.));
  }
  col+=C1*.18*exp(-r*9.)*(1.+2.5*BEAT);
  return col;
}"""),
    "grid": dict(cols=["#12002b", "#ff3ecf", "#ffb347"], fallback="crt", cost=1,
                 about="retro horizon: striped sun, mountain line and a scrolling neon floor grid pulsing on beats (synthwave, city-pop, retro)",
                 glsl="""
vec3 scene(vec2 p){
  float hz=-.08;
  vec3 col=mix(C0*1.3, C0*.35+C1*.18, smoothstep(hz,hz+1.,p.y));
  vec2 sp=p-vec2(0.,hz+.2); float sr=.19*(1.+.04*BEAT), sd=length(sp);
  float band=sp.y>0.03?1.:step(.45+.35*(.03-sp.y)*8.,fract(sp.y*38.-T*.6));
  float sun=(1.-smoothstep(sr-.003,sr,sd))*band;
  col=mix(col,mix(C1,C2,clamp(sp.y/sr*.6+.5,0.,1.)),sun);
  col+=C2*.3*exp(-sd*5.)*(.5+LEVEL);
  float m=hz+.07*fbm3(vec2(p.x*3.5,SEED))+.03*fbm3(vec2(p.x*11.,SEED+3.));
  if(p.y<m&&p.y>hz) col=mix(col,C0*.6,.92);
  if(p.y<=hz){
    float d=hz-p.y, z=.22/d;
    vec2 g=vec2(p.x*z,z+DIST*1.8);
    float lw=min(.03,.004*z);   // line width in cells: ~constant on screen, thinner near the camera
    float l=max(aline(.5-abs(fract(g.x)-.5),lw),aline(.5-abs(fract(g.y)-.5),lw));
    float fade=exp(-z*.07);
    col=C0*.5+C1*l*fade*(.7+1.4*BEAT+.4*BASS);
    col+=C1*.25*exp(-d*14.);
  }
  return col;
}"""),
    "aurora": dict(cols=["#020611", "#3dffb5", "#8a5cff"], fallback="smoke", cost=1,
                   about="slow aurora curtains over a starry sky; brightness follows the mids (ballad, indie, lo-fi, intro/outro)",
                   glsl="""
vec3 scene(vec2 p){
  vec3 col=mix(C0*.5,C0,p.y*.5+.5);
  float t=T*.07;
  for(int i=0;i<4;i++){
    float fi=float(i), y=p.y-.16*fi+.18;
    float w=fbm(vec2(p.x*1.4+fi*3.1+t*(1.+fi*.3),fi+t*.5+SEED));
    float cur=exp(-abs(y-(w-.5)*.7)*9.);
    float rays=.55+.45*fbm3(vec2(p.x*14.+fi*7.,t*2.));
    col+=mix(C1,C2,fi/3.)*cur*rays*(.28+.4*MID+.22*BEAT)/(1.+fi*.45);
  }
  vec2 g=floor(gl_FragCoord.xy/max(1.,R.y/900.));
  col+=vec3(step(.9975,h21(g+SEED)))*.7*(.6+.4*sin(T*2.+h21(g)*40.));
  return col;
}"""),
    "liquid": dict(cols=["#0b0221", "#ff4f8b", "#ffd36b"], fallback="gradient", cost=1,
                   about="slow liquid ink / lava swirl; bass pushes the flow, beats brighten it (R&B, pop, dream, fashion)",
                   glsl="""
vec3 scene(vec2 p){
  float t=T*.11;
  vec2 q=vec2(fbm(p*1.4+t+SEED),fbm(p*1.4-t+5.2));
  vec2 r=vec2(fbm(p*1.4+3.*q+vec2(1.7,9.2)+t*.6),fbm(p*1.4+3.*q+vec2(8.3,2.8)-t*.4));
  float f=fbm(p*1.4+3.*r+.5*BASS);
  vec3 col=mix(C0,C1,clamp(f*f*2.2,0.,1.));
  col=mix(col,C2,clamp(length(q)*f*.9,0.,1.)*(.55+.6*BEAT));
  return col*(.75+.45*f+.2*BEAT);
}"""),
    "orbs": dict(cols=["#05040c", "#ffcf8a", "#ff7bb0"], fallback="particles", cost=1,
                 about="bokeh orbs drifting in depth (rack focus on the middle layer), pulsing with highs (dreamy, night, love song)",
                 glsl="""
vec3 scene(vec2 p){
  vec3 col=C0*(1.-.45*length(p));
  for(int L=0;L<4;L++){
    float fl=float(L);
    vec2 q=p*(2.2+fl*1.4);
    q.y-=T*.04*(1.+fl*.6); q.x+=sin(T*.09+fl*2.)*.4;
    vec2 id=floor(q), f=fract(q)-.5;
    vec2 o=(h22(id+fl*13.+SEED)-.5)*.2;
    float h=h21(id+fl*7.+SEED);
    float rad=(.1+.15*h)*(1.+.22*BEAT*step(.6,h));
    float blur=.012+.07*abs(fl-1.);
    float d=length(f-o);
    float b=(1.-smoothstep(rad-blur,rad,d))*step(.42,h);
    float rim=b*smoothstep(rad-blur-.04,rad-blur*.5,d);
    col+=mix(C1,C2,h21(id+3.))*(b*.32+rim*.2)*(.55+.55*HIGH+.2*BEAT)/(1.+fl*.45);
  }
  return col;
}"""),
    "kaleido": dict(cols=["#06030f", "#00e5ff", "#ff00a8"], fallback="gradient", cost=1,
                    about="kaleidoscope that turns on the beat clock and zooms on hits (EDM, psychedelic, dance break)",
                    glsl="""
vec3 scene(vec2 p){
  float n=6.+2.*mod(floor(SEED),3.);
  p*=rot(BEATS*PI/16.);
  float a=atan(p.y,p.x), r=length(p);
  a=mod(a,2.*PI/n); a=abs(a-PI/n);
  vec2 q=vec2(cos(a),sin(a))*r*(1.+.18*BEAT);
  float f=fbm(q*3.-vec2(T*.2,0.)+SEED);
  float g=fbm(q*6.+f*2.+T*.1);
  vec3 col=pal(f*1.5+g*.5+T*.03)*(smoothstep(.0,.6,g)*1.25);
  col=mix(C0,col,smoothstep(1.,.25,r));
  return col+C2*BAR*.35*exp(-r*3.);
}"""),
    "spectrum": dict(cols=["#08060f", "#7cf8ff", "#ff5ea8"], fallback="particles", cost=1,
                     about="circular audio spectrum ring with glow - frames a cover or a title in the centre (lyric video, poster, podcast)",
                     glsl="""
vec3 scene(vec2 p){
  float r=length(p);
  vec3 col=C0*(1.-.4*r);
  float u=abs(atan(p.x,p.y))/PI;
  float fi=u*float(23); int i=int(floor(fi));
  float v=mix(SPEC[i],SPEC[min(i+1,23)],smoothstep(0.,1.,fract(fi)));
  float R0=.24*(1.+.05*BEAT), hgt=.012+.14*v;
  float slot=fract(u*56.), gap=smoothstep(.0,.12,slot)*smoothstep(1.,.88,slot);
  float bar=smoothstep(R0-.003,R0,r)*(1.-smoothstep(R0+hgt,R0+hgt+.003,r))*gap;
  col+=mix(C1,C2,clamp(v*1.3,0.,1.))*bar*1.3;
  col+=C1*.45*exp(-abs(r-R0)*28.)*(.35+LEVEL);
  col+=mix(C1,C2,.5)*.2*exp(-r*4.)*BASS;
  return col;
}"""),
    "shockwave": dict(cols=["#070712", "#7aa7ff", "#ffffff"], fallback="smoke", cost=1,
                      about="every beat sends a ring wave out of the centre that bends the backdrop (hip-hop, trap, punchy pop)",
                      glsl="""
vec3 scene(vec2 p){
  vec2 q=p; float w=0.;
  for(int i=0;i<4;i++){
    float age=AGO[i]; if(age>3.)continue;
    float d=length(p)-age*.85, k=exp(-age*2.2);
    w+=exp(-d*d*500.)*k;
    q+=normalize(p+1e-4)*exp(-d*d*150.)*k*.04;
  }
  float f=fbm(q*3.+vec2(T*.04,-T*.03)+SEED);
  vec3 col=mix(C0,C0*.5+C1*.45,f*f*1.6);
  col+=C1*w*1.1+C2*w*w*.7;
  return col+C2*.25*exp(-length(p)*5.)*BEAT;
}"""),
    "terrain": dict(cols=["#0a0618", "#5b6cff", "#ff8a3d"], fallback="smoke", cost=3,
                    about="raymarched flight over a 3D landscape at dusk with glowing contour lines on the beat (cinematic, epic, intro) - GPU heavy",
                    glsl="""
float hgt(vec2 x){return fbm(x*.32+SEED)*2.4;}
float hgtL(vec2 x){return fbm3(x*.32+SEED)*2.4;}
vec3 scene(vec2 p){
  vec3 ro=vec3(sin(DIST*.15)*1.5,0.,DIST*2.2);
  ro.y=max(hgtL(ro.xz),hgtL(ro.xz+vec2(0.,2.)))+1.05;
  vec3 rd=normalize(vec3(p.x,p.y-.18,1.)); rd.xy*=rot(.06*sin(T*.25));
  vec3 sd=normalize(vec3(.3,.12,1.));
  vec3 sky=mix(C0*1.4,C1*.55,exp(-max(rd.y,0.)*5.))+C2*pow(max(dot(rd,sd),0.),24.)*(1.1+.6*BEAT);
  float t=.05; bool hit=false;
  for(int i=0;i<96;i++){
    vec3 q=ro+rd*t; float d=q.y-hgtL(q.xz);
    if(d<.003*t){hit=true;break;}
    t+=max(d*.55,.01); if(t>45.)break;
  }
  if(!hit) return sky;
  vec3 q=ro+rd*t; vec2 e=vec2(.03,0.);
  vec3 n=normalize(vec3(hgt(q.xz-e.xy)-hgt(q.xz+e.xy),2.*e.x,hgt(q.xz-e.yx)-hgt(q.xz+e.yx)));
  float dif=max(dot(n,sd),0.);
  vec3 col=C0*.6+C1*.55*dif+C2*.35*pow(dif,8.);
  float cl=abs(fract(q.y*3.)-.5);
  col+=C2*aline(.5-cl,.004)*(.25+1.4*BEAT)*exp(-t*.05);   // ~1-2 px contour lines, also on flat ground
  return mix(col,sky,1.-exp(-t*.055));
}"""),
    "chrome": dict(cols=["#0a0a12", "#c9d6ff", "#ff6ad5"], fallback="gradient", cost=2,
                   about="raymarched liquid-chrome blobs merging and splitting, reflecting light strips; bass swells them (fashion, hyperpop, R&B) - GPU heavy",
                   glsl="""
float smin(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}
float map(vec3 q){
  float d=1e9;
  for(int i=0;i<5;i++){
    float fi=float(i);
    vec3 c=vec3(sin(T*.37+fi*1.7+SEED)*.75,cos(T*.29+fi*2.3+SEED)*1.05,sin(T*.23+fi*1.1)*.35);
    d=smin(d,length(q-c)-(.3+.05*sin(fi+T*.7)+.14*BASS*step(fi,1.)+.05*BEAT),.5);
  }
  return d;
}
vec3 env(vec3 r){
  vec3 c=mix(C0*1.5,C1*.8,smoothstep(-.3,.8,r.y));
  float strip=smoothstep(.9,.97,abs(sin(atan(r.x,r.z)*2.+T*.15)));
  return c+C2*strip*smoothstep(-.1,.4,r.y)*1.6+C1*smoothstep(.85,.99,r.y)*.8;
}
vec3 scene(vec2 p){
  vec3 ro=vec3(0.,0.,3.4), rd=normalize(vec3(p,-1.45));
  float t=0.; bool hit=false;
  for(int i=0;i<90;i++){float d=map(ro+rd*t); if(d<.001){hit=true;break;} t+=d; if(t>9.)break;}
  vec3 bg=C0*(1.-.45*length(p))+C2*.06*fbm3(p*3.+T*.05);
  if(!hit) return bg;
  vec3 q=ro+rd*t; vec2 e=vec2(.0015,0.);
  vec3 n=normalize(vec3(map(q+e.xyy)-map(q-e.xyy),map(q+e.yxy)-map(q-e.yxy),map(q+e.yyx)-map(q-e.yyx)));
  float fr=pow(1.-max(dot(n,-rd),0.),3.);
  return env(reflect(rd,n))*(.55+.65*fr)+C2*BEAT*.25*fr;
}"""),
}
KINDS = set(SHADERS) | {"glsl"}
QUALITY = {"draft": (1, 1), "normal": (1, 1), "high": (2, 1), "ultra": (2, 6)}   # (supersample, motion-blur samples)


def is_shader(kind: str) -> bool:
    return kind in KINDS


def defaults(kind: str) -> list[str]:
    return list(SHADERS[kind]["cols"]) if kind in SHADERS else ["#0a0a12", "#7aa7ff", "#ff5ea8"]


def fallback(kind: str) -> str:
    return SHADERS.get(kind, {}).get("fallback", "gradient")


# ------------------------------------------------------------------------------------------------ music
class Music:
    """Per-frame musical drivers on the AUDIO timeline (seconds from the start of the audio file)."""

    def __init__(self, audio: Path | None, beats: list[float], downbeats: list[float], cache: Path,
                 vocals: Path | None = None):
        self.audio = audio if audio and audio.exists() else None
        self.vocals = vocals if vocals and vocals.exists() and self.audio else None
        self.beats = sorted(float(b) for b in beats or [])
        self.downbeats = sorted(float(b) for b in downbeats or []) or self.beats[::4]
        self.cache = cache
        self._feat: dict[int, dict] = {}
        self._lock = threading.Lock()
        if not self.beats:  # no analysis: a steady 120 bpm clock keeps beat-driven shaders alive
            self.synthetic = True
            self.beats = [i * 0.5 for i in range(2400)]
            self.downbeats = self.beats[::4]
        else:
            self.synthetic = False

    def key(self, fps: int) -> str:
        st = self.audio.stat() if self.audio else None
        sv = self.vocals.stat() if self.vocals else None
        blob = json.dumps([str(self.audio), st.st_size if st else 0, st.st_mtime if st else 0, fps,
                           sv.st_size if sv else 0, sv.st_mtime if sv else 0,
                           hashlib.sha1(json.dumps(self.beats[:4000]).encode()).hexdigest()])
        return hashlib.sha1(blob.encode()).hexdigest()[:12]

    def features(self, fps: int) -> dict:
        with self._lock:
            if fps not in self._feat:
                self._feat[fps] = self._compute(fps)
            return self._feat[fps]

    def _compute(self, fps: int) -> dict:
        import numpy as np
        f = self.cache / f"audio_{self.key(fps)}_v{VERSION}.npz"
        if f.exists():
            d = np.load(f)
            return {k: d[k] for k in d.files}
        n_beats_frames = int((self.beats[-1] + 8) * fps) if self.beats else 0
        if self.audio:
            sr = 22050

            def decode(f):
                raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                                     capture_output=True, check=True).stdout
                return np.frombuffer(raw, np.float32)
            y = decode(self.audio)
            win, hop = 2048, sr / fps
            n = int(len(y) / hop) + 1
            yp = np.pad(y, (win // 2, win // 2 + win))
            hann = np.hanning(win).astype(np.float32)
            freqs = np.fft.rfftfreq(win, 1 / sr)
            edges = np.geomspace(40, 11000, NBANDS + 1)
            sel = [(freqs >= a) & (freqs < b) for a, b in zip(edges, edges[1:])]
            bands = {"bass": (20, 150), "mid": (150, 2000), "high": (2000, 10000), "level": (20, 10000)}
            bsel = {k: (freqs >= a) & (freqs < b) for k, (a, b) in bands.items()}
            out = {k: np.zeros(n, np.float32) for k in bands}
            spec = np.zeros((n, NBANDS), np.float32)
            starts = (np.arange(n) * hop).astype(np.int64)
            for c0 in range(0, n, 512):
                idx = starts[c0:c0 + 512]
                fr = np.stack([yp[i:i + win] for i in idx]) * hann
                pw = np.abs(np.fft.rfft(fr, axis=1)) ** 2
                for k, m in bsel.items():
                    out[k][c0:c0 + len(idx)] = np.sqrt(pw[:, m].mean(axis=1))
                for j, m in enumerate(sel):
                    spec[c0:c0 + len(idx), j] = np.sqrt(pw[:, m].mean(axis=1)) if m.any() else 0

            def norm(x):
                x = np.log1p(x * 40)
                top = np.percentile(x, 97) or 1.0
                return np.clip(x / top, 0, 1)

            def env(x, att=0.03, rel=0.25):  # fast attack, slow release: looks musical, never jittery
                a, r = 1 - math.exp(-1 / (fps * att)), 1 - math.exp(-1 / (fps * rel))
                o, v = np.empty_like(x), 0.0
                for i, xi in enumerate(x):
                    v += (a if xi > v else r) * (xi - v)
                    o[i] = v
                return o
            feat = {k: env(norm(v)) for k, v in out.items()}
            sp = np.stack([env(norm(spec[:, j]), 0.02, 0.15) for j in range(NBANDS)], axis=1)
            feat["spec"] = sp
            vox = out["mid"]                       # singing energy for lip-sync: the vocal stem when there is one
            if self.vocals:
                yv = decode(self.vocals)
                vh = 1024
                idx = np.minimum((np.arange(n) * hop).astype(np.int64), max(len(yv) - vh, 0))
                yvp = np.pad(yv, (0, vh))
                vox = np.array([math.sqrt(float(np.mean(yvp[i:i + vh] ** 2))) for i in idx], np.float32)
            feat["vox"] = env(norm(vox), 0.012, 0.07)
        else:
            n = max(n_beats_frames, fps * 600)
            feat = {k: np.zeros(n, np.float32) for k in ("bass", "mid", "high", "level", "vox")}
            feat["spec"] = np.zeros((n, NBANDS), np.float32)
        # travelled distance: integral of a music-driven speed -> continuous across shots
        n = len(feat["level"])
        tt = np.arange(n) / fps
        pulse = np.zeros(n, np.float32)
        if self.beats:
            bi = np.searchsorted(np.asarray(self.beats), tt, side="right") - 1
            ok = bi >= 0
            pulse[ok] = np.exp(-(tt[ok] - np.asarray(self.beats)[bi[ok]]) * 7)
        speed = 0.55 + 0.6 * feat["level"] + 0.35 * feat["bass"] + 0.35 * pulse
        feat["dist"] = np.cumsum(speed) / fps
        self.cache.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(f, **feat)
        return feat

    def at(self, ta: float, fps: int, react: float = 1.0) -> dict:
        """Uniform values at audio time `ta`."""
        ft = self.features(fps)
        n = len(ft["level"])
        k = min(max(int(round(ta * fps)), 0), n - 1)
        b = self.beats
        i = bisect.bisect_right(b, ta) - 1
        if i >= 0:
            dt = ta - b[i]
            nxt = b[i + 1] - b[i] if i + 1 < len(b) else (b[i] - b[i - 1] if i > 0 else 0.5)
            beat, clock = math.exp(-dt * 7), i + min(dt / max(nxt, 1e-3), 1.0)
        else:
            gap = (b[1] - b[0]) if len(b) > 1 else 0.5
            beat, clock = 0.0, ta / gap - (b[0] / gap if b else 0)
        j = bisect.bisect_right(self.downbeats, ta) - 1
        bar = math.exp(-(ta - self.downbeats[j]) * 4) if j >= 0 else 0.0
        ago = [ta - b[i - m] if i - m >= 0 else 99.0 for m in range(4)]
        dist = float(ft["dist"][k]) + (ta * fps - k) / fps * 0.55 if ta * fps > n - 1 else float(ft["dist"][k])
        cl = lambda v: min(1.0, max(0.0, float(v) * react))  # noqa: E731
        return {"BEAT": cl(beat), "BAR": cl(bar), "BEATS": float(clock), "DIST": dist,
                "BASS": cl(ft["bass"][k]), "MID": cl(ft["mid"][k]), "HIGH": cl(ft["high"][k]), "LEVEL": cl(ft["level"][k]),
                "VOX": cl(ft["vox"][k]), "SPEC": [cl(v) for v in ft["spec"][k]], "AGO": ago}


# ------------------------------------------------------------------------------------------------ GL
def context():
    """One shared standalone OpenGL 3.3 context (EGL on headless Linux). Raises Unavailable."""
    global _CTX, _CTX_ERR
    if _CTX is not None:
        return _CTX
    if _CTX_ERR:
        raise Unavailable(_CTX_ERR)
    try:
        import moderngl
    except ImportError:
        _CTX_ERR = "ModernGL is not installed (mv doctor --install shader)"
        raise Unavailable(_CTX_ERR)
    errs = []
    for kw in ({}, {"backend": "egl"}):
        try:
            _CTX = moderngl.create_standalone_context(require=330, **kw)
            return _CTX
        except Exception as e:  # noqa: BLE001 - driver / platform specific
            errs.append(str(e).splitlines()[0][:120])
    _CTX_ERR = "no OpenGL 3.3 context (" + "; ".join(errs) + ") - headless Linux needs libEGL / Mesa"
    raise Unavailable(_CTX_ERR)


def probe() -> dict:
    """For mv doctor: is GPU shader rendering possible here, and on which renderer."""
    def job():
        ctx = context()
        return {"ok": True, "renderer": ctx.info.get("GL_RENDERER", "?"), "version": ctx.version_code}
    try:
        return _GL.submit(job).result()
    except Unavailable as e:
        return {"ok": False, "why": str(e)}


def source_for(kind: str, file: Path | None = None) -> str:
    if kind == "glsl":
        if not file or not file.exists():
            raise ValueError(f"gen glsl needs shader: {{file: <path>}} (not found: {file})")
        return file.read_text(encoding="utf-8")
    return SHADERS[kind]["glsl"]


def render(kind: str, cols: list[str], w: int, h: int, fps: int, need: float, t0: float, music: Music,
           cache: Path, opts: dict | None = None, quality: str = "normal", file: Path | None = None,
           log=print) -> Path:
    """Render `need` seconds starting at audio time `t0` -> cached mp4 (w x h, fps)."""
    o = dict(opts or {})
    ss, mb = QUALITY.get(quality, QUALITY["normal"])
    ss = int(o.get("ss", ss))
    mb = int(o.get("motion_blur", mb))
    ss, mb = max(1, min(ss, 4)), max(1, min(mb, 16))
    speed, react, seed = float(o.get("speed", 1.0)), float(o.get("react", 1.0)), float(o.get("seed", 0))
    src = source_for(kind, file)
    frames = int(math.ceil(need * fps)) + 1
    key = hashlib.sha1(json.dumps([VERSION, kind, cols, w, h, fps, round(t0, 3), frames, music.key(fps), ss, mb,
                                   speed, react, seed, hashlib.sha1(src.encode()).hexdigest()]).encode()).hexdigest()[:16]
    out = cache / f"{kind}_{key}.mp4"
    if out.exists():
        return out
    cache.mkdir(parents=True, exist_ok=True)
    music.features(fps)  # CPU work stays in the caller's thread

    def job():
        if out.exists():
            return
        t_start = time.time()
        _render_gl(src, cols, w, h, fps, frames, t0, music, ss, mb, speed, react, seed,
                   SHADERS.get(kind, {}).get("cost", 2), out)
        dt = time.time() - t_start
        log(f"[mv] shader {kind}: {frames} frames {w}x{h}"
            + (f" ss{ss}" if ss > 1 else "") + (f" mb{mb}" if mb > 1 else "")
            + f" in {dt:.1f}s ({frames / max(dt, 1e-3):.0f} fps)")
    _GL.submit(job).result()
    return out


def _rgb(c: str) -> tuple[float, float, float]:
    h = c.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _render_gl(src, cols, w, h, fps, frames, t0, music, ss, mb, speed, react, seed, cost, out: Path):
    ctx = context()   # first: without ModernGL this raises Unavailable (-> FFmpeg fallback), not ImportError
    import moderngl
    import numpy as np
    try:
        prog = ctx.program(vertex_shader=VERT, fragment_shader=HEADER + src)
    except moderngl.Error as e:
        raise ValueError(f"shader compile error: {str(e)[-600:]}") from e
    res = ctx.program(vertex_shader=VERT, fragment_shader=RESOLVE)
    vbo = ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
    vao = ctx.vertex_array(prog, [(vbo, "2f", "P")])
    vao2 = ctx.vertex_array(res, [(vbo, "2f", "P")])
    RW, RH = w * ss, h * ss
    acc_tex = ctx.texture((RW, RH), 4, dtype="f4")
    acc = ctx.framebuffer(color_attachments=[acc_tex])
    rb = ctx.renderbuffer((w, h), 4)
    dst = ctx.framebuffer(color_attachments=[rb])

    def put(name, val):
        if name not in prog:
            return
        u = prog[name]
        if isinstance(val, (list, tuple)) and getattr(u, "array_length", 1) > 1:
            u.write(np.asarray(val, "f4").tobytes())
        else:
            u.value = val
    put("R", (float(RW), float(RH)))
    for nm, c in zip(("C0", "C1", "C2"), (cols + cols[-1:] * 3)[:3]):
        put(nm, _rgb(c))
    put("SEED", seed)
    res["SS"].value = ss
    # strips keep each GPU submission short (Windows resets the driver after ~2 s on one draw)
    px = RW * RH * mb
    strips = max(1, int(cost * px / 2.5e6)) if cost > 1 else 1
    strips = min(strips, RH // 8 or 1)
    ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf", "vflip", "-c:v", "libx264", "-preset",
                           "veryfast", "-crf", "12", "-pix_fmt", "yuv444p", str(out.with_suffix(".tmp.mp4"))],
                          stdin=subprocess.PIPE)
    try:
        for fi in range(frames):
            acc.use()
            acc.clear(0, 0, 0, 0)
            ctx.enable(moderngl.BLEND)
            ctx.blend_func = moderngl.ONE, moderngl.ONE
            put("GAIN", 1.0 / mb)
            for k in range(mb):  # 180-degree shutter: samples spread over half a frame
                ta = t0 + (fi + ((k + 0.5) / mb - 0.5) * 0.5 if mb > 1 else fi) / fps
                put("T", ta * speed)
                for nm, v in music.at(ta, fps, react).items():
                    put(nm, v)
                if strips == 1:
                    vao.render(moderngl.TRIANGLES)
                else:
                    sh = -(-RH // strips)
                    for y in range(0, RH, sh):
                        acc.scissor = (0, y, RW, min(sh, RH - y))
                        vao.render(moderngl.TRIANGLES)
                        ctx.finish()
                    acc.scissor = None
            ctx.disable(moderngl.BLEND)
            dst.use()
            acc_tex.use(0)
            res["FRAME"].value = float(fi)
            vao2.render(moderngl.TRIANGLES)
            ff.stdin.write(dst.read(components=3, alignment=1))
        ff.stdin.close()
        if ff.wait() != 0:
            raise RuntimeError("ffmpeg failed encoding the shader clip")
        out.with_suffix(".tmp.mp4").replace(out)
    finally:
        if ff.poll() is None:
            ff.kill()
        for obj in (vao, vao2, vbo, acc, acc_tex, dst, rb, prog, res):
            obj.release()
